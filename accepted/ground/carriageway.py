"""Road surfaces: asphalt / asphalt_old / cobble per OSM tags, granite-grey kerbs with a
joint every metre and lowered sections at driveways and crossings, darker repair patches,
hairline bitumen-sealed cracks, manhole covers, drain grates at the kerb and a faint dirty
gutter strip.

Material per road: surface sett/cobblestone or name "Гоце Делчев" -> cobble (granite sett,
sunlit mid grey as in the survey photos); paving_stones -> paving (light granite cubes);
kind service -> asphalt_old; gravel surfaces -> gravel with a dusty grey-brown tint (the raw
web is fresh sand, too bright next to asphalt); everything else asphalt.
Bridge roads and the "cut" class belong to structures.py and are skipped; the rest of
the carriageway class is split by buffering the road centre lines (junction areas first,
with the material of their most important arm, then cobbled roads) and intersecting.
Ks tools drive the shapes: R.junctions() for rounded junction corners, R.lanes() for
where manholes sit, R.crossings() for the lowered kerb strips.

Params: none."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely import STRtree
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

import ground.terrain as T
T.DONE |= {"carriageway"}

DRIVE = ("primary", "secondary", "tertiary", "residential", "service")
SIDE = ("pavement", "path_paved", "cycleway", "grass", "yard", "bare", "wood")   # classes a kerb runs against

KERB_W = 0.15        # kerb top strip width (m): a real kerb stone is 12-15 cm wide
KERB_TOP = 0.138     # kerb top z: pavement is 0.13, +8 mm so the two never fight
KERB_LOW = 0.03      # lowered kerb at driveways and crossings: max 3 cm, a car must pass
KERB_BOT = -0.35     # bottom of the vertical kerb face, below the terrain
KERB_COL = "#93949a"     # granite grey: the kerb material alone is a pale warm white
KERB_VAR = 0.12       # per-run share of darker, weathered kerb stones
JOINT_W = 0.014      # width of the dark joint line between kerb stones (m)
JOINT_STEP = 1.05    # average distance between joints: granite kerbs come in ~1 m stones
JOINT_COL = "#5e5f63"     # shadowed joint: dark, but not a black line
DENS = 2.0           # densify kerb / gutter polylines to this (m): corners stay round
GUT_W = 0.30         # dirty gutter strip width along the kerb (narrow: it is a stain, not a lane)
GUT_SKIP = 0.55      # share of kerb runs without a gutter strip: real dirt is intermittent
# Multiply tints on the textures: the raw webs are mid-grey (lum 0.44-0.50) and the sun
# brightens them to concrete; real Sofia asphalt is worn dark grey. The sett cobble web is
# already a mid-grey granite (lum ~0.49): the survey photos of bul. Gotse Delchev measure
# lum 0.55-0.60 in the sun, so the tint stays light - a dark tint renders as charcoal.
ASP_COL, OLD_COL = "#a8a6a2", "#9c9995"
COB_COL = "#c0bec5"          # weathered granite sett, cool sunlit mid grey (photo-calibrated)
PAVE_COL = "#c8d2dc"         # paving_stones side streets: light cool granite cubes (web is warm)
GUT_COL = "#8f8c86"          # dirty gutter: a faint dust stain a shade under the road, not a trench
GRAVEL_COL = "#9da0a2"       # dirt / gravel village streets: dusty grey-brown, never fresh sand
GRATE_STEP = 34.0    # average distance between drain grates (m)
# dz stack: terrain lays a flat base coat at 0.00 (it is built before this module is
# imported, so it never sees T.DONE); the carriageway sits ROAD_Z above it, details a
# couple of quantisation steps (glTF 16-bit: ~3 mm per step on a 200 m cell) higher,
# and the paint module keeps 0.015 clearly on top.
ROAD_Z = 0.006       # asphalt / cobble / gravel surface
DET_Z = 0.0125       # patches, cracks, gutters, manholes, grates
PATCH_COLS = ("#76746f", "#807e79", "#8a8883")     # repairs: only tones a shade DARKER than the road
# Sealed cracks: hairlines a shade under the worn road (#474747 read as black pen strokes),
# 1.8-3 cm wide, in short runs near the kerb instead of zigzags across the lane.
CRACK_COL = "#5a5751"
CRACK_W = (0.018, 0.030)
COB_PATCH_COLS = ("#9a9690", "#dedad2", "#b7b3ac")  # sett panels: a tone around the light base
PAVE_PATCH_COLS = ("#c9c5bd", "#ece8e0")            # replacement cubes on a paving_stones road

COBBLE_SURF = ("sett", "cobblestone", "cobble", "paving_stones:sett")
PAVE_SURF = ("paving_stones",)
GRAVEL_SURF = ("fine_gravel", "gravel", "dirt", "ground", "earth", "sand")


def material_of(r):
    t = r.get("tags") or {}
    surf = (t.get("surface") or "").lower()
    name = (t.get("name") or "").lower()
    if surf in COBBLE_SURF or "гоце делчев" in name:
        return "cobble"
    if surf in PAVE_SURF:
        return "paving"
    if surf in GRAVEL_SURF:
        return "gravel"
    if r["kind"] == "service":
        return "asphalt_old"
    return "asphalt"


# ---------------------------------------------------------------- road data, cached per process
_ALL = _TREE = _FW = _FWTREE = None
_RC = {}


def all_roads():
    """(LineString, record) of every drivable surface road; bridges are structures.py's.
    Built once per process."""
    global _ALL, _TREE, _FW, _FWTREE
    if _ALL is None:
        _ALL = [(LineString(r["pts"]), r) for r in D.roads
                if r["kind"] in DRIVE and not r.get("tunnel") and len(r["pts"]) > 1
                and R.kind(r) != "bridge"]
        _TREE = STRtree([ln for ln, _ in _ALL])
        _FW = [(LineString(r["pts"]), r) for r in D.roads
               if r["kind"] in ("footway", "path") and not r.get("tunnel") and len(r["pts"]) > 1]
        _FWTREE = STRtree([ln for ln, _ in _FW])
    return _ALL


def cell_roads(cell):
    """Drivable roads whose centre line comes within 25 m of the cell: [(line, mat, rec)]."""
    rs = _RC.get(cell)
    if rs is None:
        cb = cell_box(cell).buffer(25)
        all_roads()
        rs = []
        for i in _TREE.query(cb):
            ln, r = _ALL[i]
            if ln.intersects(cb):
                rs.append((ln, material_of(r), r))
        _RC[cell] = rs
    return rs


def footways(cell):
    all_roads()
    cb = cell_box(cell).buffer(10)
    return [ln for i in _FWTREE.query(cb) if (ln := _FW[i][0]).intersects(cb)]


_JC = {}


def junctions(cell):
    """Junction areas near the cell: [(rank, polygon, material)], highest rank first.
    The material is that of the most important arm, so a cobbled side street does not
    turn a whole crossing to asphalt. Rounded corners come from R.junction_polygon."""
    out = _JC.get(cell)
    if out is None:
        cb = cell_box(cell).buffer(30)
        out = []
        for j in R.junctions():
            poly = R.junction_polygon(j)
            if poly.is_empty or not poly.intersects(cb):
                continue
            top = max(R.RANK.get(a["kind"], 0) for a in j["arms"])
            mat = "asphalt"
            for a in j["arms"]:
                if R.RANK.get(a["kind"], 0) == top and (r := R.by_id().get(a["road"])) is not None:
                    mat = material_of(r)
                    break
            out.append((top, poly, mat))
        out.sort(key=lambda t: -t[0])
        _JC[cell] = out
    return out


# ---------------------------------------------------------------- small helpers
def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _union_buf(roads, mat):
    gs = [ln.buffer((r.get("width") or 5.0) / 2 + 0.35) for ln, mm, r in roads if mm == mat]
    return unary_union(gs) if gs else None


def _dstep(cell, sf, lod):
    """Drape step identical to the one terrain.py picks for its flat base coat, so both
    surfaces share the same grid nodes and the road stays exactly ROAD_Z above it."""
    mine = [g for k, g in sf.items() if k in T.MINE]
    return T._step(T._rough(cell, mine), lod)


def _densify(ls, step):
    n = max(1, int(ls.length / step))
    return np.array([ls.interpolate(t).coords[0] for t in np.linspace(0, ls.length, n + 1)])


def _tangent(ln, s):
    a = np.array(ln.interpolate(max(0.0, s - 0.5)).coords[0])
    b = np.array(ln.interpolate(min(ln.length, s + 0.5)).coords[0])
    d = b - a
    return d / (np.linalg.norm(d) or 1.0)


def _rect(p, a, l, w, off=0.0):
    """Rectangle of length l along unit vector a, width w, centre offset `off` to the LEFT of p."""
    n = np.array([-a[1], a[0]])
    c = np.asarray(p) + n * off
    return Polygon([c + a * (-l / 2) + n * (-w / 2), c + a * (l / 2) + n * (-w / 2),
                    c + a * (l / 2) + n * (w / 2), c + a * (-l / 2) + n * (w / 2)])


def _circle(p, rad):
    return Polygon([(p[0] + rad * math.cos(t), p[1] + rad * math.sin(t))
                    for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)])


def _blob(p, a, l, w, rr):
    """Irregular mended patch: an ellipse of uneven radius, never a clean rectangle."""
    n = np.array([-a[1], a[0]])
    pts = [p + a * (math.cos(t) * l / 2 * rr.uniform(0.78, 1.12))
           + n * (math.sin(t) * w / 2 * rr.uniform(0.78, 1.12))
           for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
    return Polygon(pts)


def _parts(g):
    return getattr(g, "geoms", [g])


def _tint(col, f):
    """'#rrggbb' multiplied by f (0..1+) - vertex colours may only darken the material."""
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (max(0, min(255, round(r * f))), max(0, min(255, round(g * f))), max(0, min(255, round(b * f))))


def _joints(rp, zz, rg):
    """Points ~JOINT_STEP apart along the chord polyline rp, on the chords themselves so a
    joint always sits exactly in the swept face plane. Returns [(pos 2D, tangent, z at chord)]."""
    seg = np.diff(rp, axis=0)
    sl = np.hypot(*seg.T)
    cum = np.r_[0.0, np.cumsum(sl)]
    total = cum[-1]
    out, s = [], rg.uniform(0.4, 0.8)
    while s < total - 0.25:
        i = int(np.searchsorted(cum, s, side="right")) - 1
        i = min(max(i, 0), len(seg) - 1)
        t = (s - cum[i]) / (sl[i] or 1.0)
        out.append((rp[i] + seg[i] * t, seg[i] / (sl[i] or 1.0), zz[i] + (zz[i + 1] - zz[i]) * t))
        s += JOINT_STEP * rg.uniform(0.85, 1.15)
    return out


def _kerb_joint(m, q, a, z, col):
    """One dark joint between two kerb stones: a line on the road-side face and one across
    the top. Both sit 2-4 mm proud of the stone so they never fight with it."""
    n = np.array([-a[1], a[0]])                  # left normal = road side
    hw, off = JOINT_W / 2, 0.002
    f0 = q + n * off - a * hw
    f1 = q + n * off + a * hw
    z0, z1 = z + 0.016, z + KERB_TOP + 0.003     # face joint: from just above the road to the top
    m.quad("kerb", (*f0, z0), (*f0, z1), (*f1, z1), (*f1, z0), col)
    t0, t1 = q + n * 0.002, q - n * (KERB_W + 0.004)
    m.quad("kerb", (*t0 - a * hw, z1), (*t1 - a * hw, z1), (*t1 + a * hw, z1), (*t0 + a * hw, z1), col)


# ---------------------------------------------------------------- kerbs
def _lower_zones(cell, roads, curb):
    """Where the kerb drops: zebra crossings, footway crossings, driveway stubs, gates."""
    cb = cell_box(cell)
    zs = []
    for x, y, ang, w, _rid in R.crossings():          # strip across the road, both kerbs
        pt = Point(x, y)
        if cb.contains(pt):
            a = math.radians(ang) + math.pi / 2       # across the road line
            zs.append(_rect(np.array([x, y]), np.array([math.cos(a), math.sin(a)]), w + 8.0, 6.0))
    drv = unary_union([ln for ln, _, _ in roads])
    for ln in footways(cell):                       # a footway crossing the road = crossing
        for g in _parts(ln.intersection(drv)):
            if g.geom_type == "Point":
                zs.append(g.buffer(3.5))
    for ln, mm, r in roads:                         # short service road = driveway
        if r["kind"] == "service" and ln.length <= 32:
            zs.append(ln.buffer(max(3.5, (r.get("width") or 5.0) / 2 + 2.0)))
    for kind in ("gate", "lift_gate", "parking_entrance"):
        for p in D.points.get(kind, []):
            if cb.contains(pt := Point(p["x"], p["y"])) and curb.distance(pt) < 2.5:
                zs.append(pt.buffer(2.5))
    return unary_union(zs) if zs else None


def _kerbs(m, cell, cw, sf, roads):
    sides = [sf[k] for k in SIDE if k in sf and not sf[k].is_empty]
    if not sides:
        return
    side = unary_union(sides)
    lines = cw.boundary.intersection(side.buffer(0.3)).intersection(cell_box(cell))
    segs = [g for g in _parts(lines) if g.geom_type == "LineString" and g.length > 1.0]
    if not segs:
        return
    zone = _lower_zones(cell, roads, unary_union(segs))
    rg = rng(cell, "grate")
    for ls in segs:
        pts = _densify(ls, DENS)
        mid = pts[len(pts) // 2]
        d = pts[-1] - pts[0]
        d = d / (np.linalg.norm(d) or 1.0)
        if side.contains(Point(mid + np.array([-d[1], d[0]]) * 0.4)):
            pts = pts[::-1]                        # pavement on the left -> turn so the road is on the left
        # split into raised / lowered runs
        flags = [zone is not None and zone.contains(Point(p)) for p in pts]
        runs, cur, cf = [], [pts[0]], flags[0]
        for p, f in zip(pts[1:], flags[1:]):
            if f == cf:
                cur.append(p)
            else:
                runs.append((np.array(cur), cf))
                cur, cf = [p], f
        runs.append((np.array(cur), cf))
        for rp, low in runs:
            if math.dist(rp[0], rp[-1]) < 1.0:
                continue
            top = KERB_LOW if low else KERB_TOP
            # granite kerb stones, a share of them weathered a shade darker than the rest
            col = _tint(KERB_COL, 1.0 - (rg.uniform(0.0, KERB_VAR) if rg.random() < 0.45 else 0.0))
            m.sweep("kerb", [(0, KERB_BOT), (0, top), (-KERB_W, top)] + ([(-KERB_W - .01, KERB_TOP)] if low else []), rp,      # lowered kerb: close the step up to the pavement behind it
                    z=_gz(0.0), color=col)
            if low:
                continue
            zz = ground(rp[:, 0], rp[:, 1])      # terrain z under the run, for the joints
            for q, a, z in _joints(rp, zz, rg):
                _kerb_joint(m, q, a, z, JOINT_COL)
            if rg.random() >= GUT_SKIP:              # dirt strip only along part of the kerb
                m.ribbon("asphalt", rp, GUT_W, _gz(DET_Z), color=GUT_COL, offset=0.26)
            for i in range(1, len(rp) - 1, max(1, int(GRATE_STEP / DENS))):
                if rg.random() < 0.25:
                    continue
                a = rp[i + 1] - rp[i - 1]
                a = a / (np.linalg.norm(a) or 1.0)
                poly = _rect(rp[i], a, 0.72, 0.45, 0.65).intersection(cw)   # 0.65: fully inside the gutter strip, no coplanar fight
                if not poly.is_empty and poly.area > 0.15:
                    m.drape("metal_dark", poly, DET_Z, 2, color="#42403d")


# ---------------------------------------------------------------- patches, cracks, manholes
def _details(m, cell, cw, roads):
    cb = cell_box(cell)
    inner = cb.buffer(-0.6)
    panel_zone = cw.buffer(-0.5)     # detail surfaces stay off the gutter strip (same DET_Z)
    crack_zone = cw.buffer(-0.65)    # crack hairlines keep a wider margin from the kerb
    for p in D.points.get("manhole", []):           # manholes mapped in OSM
        if inner.contains(pt := Point(p["x"], p["y"])) and cw.contains(pt):
            m.drape("metal_dark", _circle((pt.x, pt.y), 0.33), DET_Z, 2, color="#57534e")
    for ln, mm, r in roads:
        if not cb.intersects(ln):
            continue
        rr = rng(r["id"], "road")
        L = ln.length
        w = r.get("width") or 6.0
        if mm in ("asphalt", "asphalt_old"):
            for _ in range(max(1, min(5, int(L / 50)))):      # repair patches, worn grey asphalt
                s = rr.uniform(0.08, 0.92) * L
                p0 = np.array(ln.interpolate(s).coords[0])
                nrm = np.array([-_tangent(ln, s)[1], _tangent(ln, s)[0]])
                poly = _blob(p0 + nrm * rr.uniform(-1, 1) * max(0.0, w / 2 - 2.0),
                             _tangent(ln, s), rr.uniform(1.5, 3.5), rr.uniform(1.0, 2.0), rr)
                poly = poly.buffer(rr.uniform(-0.6, 0.9)).intersection(panel_zone)
                if not poly.is_empty and poly.area > 1.0:
                    m.drape("asphalt", poly, DET_Z, 4, color=rr.choice(PATCH_COLS))
            for _ in range(min(3, int(L / 100))):             # cracks sealed with bitumen:
                s = rr.uniform(0.08, 0.92) * L                # sparse (<= 1 per 100 m), hairline
                tg = _tangent(ln, s)
                nrm = np.array([-tg[1], tg[0]])
                p = np.array(ln.interpolate(s).coords[0]) + \
                    nrm * (1 if rr.random() < 0.5 else -1) * max(0.0, w / 2 - rr.uniform(0.9, 1.8))
                ang = math.atan2(tg[1], tg[0]) + rr.uniform(-0.35, 0.35)   # mostly along the road
                q = [p]
                for _ in range(rr.randint(1, 4)):             # 1-3 short segments of 0.6-1.2 m
                    ang += rr.uniform(-0.45, 0.45)
                    p = p + rr.uniform(0.6, 1.2) * np.array([math.cos(ang), math.sin(ang)])
                    q.append(p.copy())
                # clip to a corridor 0.65 m inside the carriageway: keeps the hairline
                # clear of the gutter strip (same DET_Z -> z-fight) and of the kerb
                for g in _parts(LineString(q).intersection(crack_zone)):
                    if g.geom_type == "LineString" and g.length > 0.5:
                        m.ribbon("asphalt", np.array(g.coords), rr.uniform(*CRACK_W), _gz(DET_Z), color=CRACK_COL)
        elif mm == "cobble":
            for _ in range(rr.randint(1, 2)):               # sett replacement panels: new tonal patches
                s = rr.uniform(0.1, 0.9) * L
                poly = _rect(ln.interpolate(s).coords[0], _tangent(ln, s),
                             rr.uniform(3.0, 7.0), rr.uniform(2.5, 5.0),
                             rr.uniform(-1, 1) * max(0.0, w / 2 - 3.0))
                poly = poly.intersection(panel_zone)
                if not poly.is_empty and poly.area > 2.0:
                    m.drape("cobble", poly, DET_Z, 4, color=rr.choice(COB_PATCH_COLS))
        elif mm == "paving":
            for _ in range(rr.randint(1, 2)):               # replacement granite cube panels
                s = rr.uniform(0.1, 0.9) * L
                poly = _rect(ln.interpolate(s).coords[0], _tangent(ln, s),
                             rr.uniform(3.0, 6.0), rr.uniform(2.5, 4.5),
                             rr.uniform(-1, 1) * max(0.0, w / 2 - 2.5))
                poly = poly.intersection(panel_zone)
                if not poly.is_empty and poly.area > 2.0:
                    m.drape("paving", poly, DET_Z, 4, color=rr.choice(PAVE_PATCH_COLS))
        n = max(1, int(L / 35)) if L >= 25 else 0     # manhole covers along the road
        offs = [o for o, _ in R.lanes(r)] or [0.0]   # covers sit in a lane wheel path
        for _ in range(n):
            s = rr.uniform(0.05, 0.95) * L
            o = rr.choice(offs) + rr.uniform(-0.5, 0.5)
            o = max(-w / 2 + 0.7, min(w / 2 - 0.7, o))
            q = np.array(ln.interpolate(s).coords[0]) + \
                np.array([-_tangent(ln, s)[1], _tangent(ln, s)[0]]) * o
            if inner.contains(Point(q)) and cw.contains(Point(q)):
                m.drape("metal_dark", _circle(q, 0.33), DET_Z, 2, color="#57534e")


# ---------------------------------------------------------------- entry point
def build(cell, m, lod):
    sf = surfaces(cell)
    cw = sf.get("carriageway")
    if cw is None or cw.is_empty:
        return
    cb = cell_box(cell)
    cw = cw.intersection(cb)
    cut = sf.get("cut")                               # structures.py drapes the cut floor
    if cut is not None and not cut.is_empty:
        cw = cw.difference(cut)                       # its own asphalt: nothing of mine there
    if cw.is_empty:
        return
    roads = cell_roads(cell)
    dst = _dstep(cell, sf, lod)

    # junction areas first: rounded corners, material of the most important arm;
    # overlapping junctions hand their overlap to the higher rank (no double surface)
    jp, done = [], None
    for _rank, poly, mat in junctions(cell):
        if cut is not None and not cut.is_empty:
            poly = poly.difference(cut)
        part = poly.intersection(cw)
        if done is not None:
            part = part.difference(done)
        if part.is_empty or part.area <= 0.5:
            continue
        if lod >= 1 and mat != "cobble":
            mat = "asphalt"
        jp.append((part, mat))
        done = part if done is None else done.union(part)
    rest = cw if not jp else cw.difference(unary_union([g for g, _ in jp]))

    COLS = {"cobble": COB_COL, "paving": PAVE_COL, "asphalt_old": OLD_COL, "gravel": GRAVEL_COL,
            "asphalt": ASP_COL}
    for g, mat in jp:
        m.drape(mat, g, ROAD_Z, dst, color=COLS.get(mat))

    if lod >= 1:                                     # far: two materials, coarse, no kerbs or small parts
        cob = _union_buf(roads, "cobble")
        if cob is not None and not rest.is_empty:
            part = rest.intersection(cob)
            if not part.is_empty:
                m.drape("cobble", part, ROAD_Z, dst, color=COB_COL)
            rest = rest.difference(cob)
        if not rest.is_empty and rest.area > 0.5:
            m.drape("asphalt", rest, ROAD_Z, dst, color=ASP_COL)
        return

    # ---- near: split what is left by material (setts first), then paving / asphalt_old / gravel
    for mat in ("cobble", "paving", "asphalt_old", "gravel"):
        g = _union_buf(roads, mat)
        if g is None:
            continue
        part = rest.intersection(g)
        if not part.is_empty and part.area > 0.5:
            m.drape(mat, part, ROAD_Z, dst, color=COLS.get(mat))
        rest = rest.difference(g)
    if not rest.is_empty and rest.area > 0.5:
        m.drape("asphalt", rest, ROAD_Z, dst, color=ASP_COL)

    _details(m, cell, cw, roads)
    _kerbs(m, cell, cw, sf, roads)