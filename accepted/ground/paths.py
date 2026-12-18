"""Paths: pavements in square slabs with tint patchwork, park paths, unpaved tracks,
faded brick-red clinker cycleways with pale edge lines and worn bike stencils, tree pits
with soil and a little kerb, tactile strips at crossings and real steps with risers,
cheek walls with cap stones, handrails, and concrete ramps in jointed tinted slabs."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
import ground.terrain as T

T.DONE |= {"pavement", "path_paved", "path_unpaved", "cycleway", "steps"}

PAVE_Z = 0.13          # pavement, path_paved, cycleway and step landings above terrain
UNPAVE_Z = 0.02        # unpaved paths
STEP = 8               # drape grid on flat ground (2 would follow every bump, 8 is enough here)
CHUNK = 14.0           # side of a tint patch: the slab colour varies from patch to patch
KERB_W = 0.18          # thin kerb towards grass
KERB_UP = 0.16         # its top above terrain (3 cm over the pavement)
KERB_COL = "#93949a"   # granite grey, the carriageway module's kerb tint: the kerb
                       # material alone is a pale warm white and glows along every edge
KERB_VAR = 0.12        # share of weathered, darker kerb stones
PIT = 1.2              # square hole in the pavement at a tree standing in it
PIT_RING = 1.6         # outer square of the little kerb around the pit
STAIR_T = 0.32         # target tread depth
RISER = 0.15           # target riser height
RAIL_H = 0.95          # handrail above the nosing line
WALL_UP = 0.35         # cheek wall above the nosing line
CONCRETE = "#a09c94"   # weathered grey concrete (the material base is white!)
PAD_Z = 0.06           # steps pad sits this far below terrain: no flicker with the ground mesh
TACTILE = "#a8905e"    # worn ochre, not a fresh safety stripe
STAIR_TINTS = ("#a6a29a", "#9c9890", "#928e86", "#aba79f")   # per-tread concrete tones
CAP = "#bdb9b1"        # lighter cap stone on top of cheek walls and parapets
JOINT = "#7b776f"      # expansion joint line between concrete slabs
PALE = "#d9d5cb"       # worn pale line, never a fresh white
RAMP_SEG = 2.5         # ramp slabs: one tinted pour every this many metres
PAR_T = 0.16           # ramp parapet thickness
PAR_H = 0.30           # ramp parapet height above the deck
SLAB_D = 0.55          # ramp slab depth under the deck, at least

SLAB_TINTS = ("#dedad2", "#cdc9c1", "#bcb8b0", "#e6e2da", "#aca8a0", "#c4c0b6")
COBBLE_TINTS = ("#b6b2aa", "#a09c94", "#c8c4bc", "#949088")
OLDASP_TINTS = ("#c8c4bc", "#b4b0a8", "#a4a098")
GRAVEL_TINTS = ("#dcd8d0", "#c8c4bc", "#b8b4ac")
BROKEN = ("#918d85", "#9b978f", "#878379")     # cracked, patched slabs: a tone or two darker, not holes
CYCLE_TINTS = ("#d9a595", "#d3a294", "#dfac9d", "#cf9c8e")   # pale greyer brick dust (clinker is multiplied, never darker)


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = {k: g.intersection(bx) for k, g in surfaces(cell).items() if g is not None}
    if lod == 0:
        _near(cell, m, sf)
    else:
        _far(cell, m, sf)


# ---------------------------------------------------------------- lod 0
def _near(cell, m, sf):
    r = rng(cell, "paths")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    pits = {}
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is None:
            continue
        holes = []
        for t in trees:
            q = sbox(t["x"] - PIT / 2, t["y"] - PIT / 2, t["x"] + PIT / 2, t["y"] + PIT / 2)
            if g.intersection(q).area > PIT * PIT * 0.4:      # tree stands (mostly) in this pavement
                holes.append(q)
        pits[k] = holes
        g = g.difference(unary_union(holes)) if holes else g
        if k == "pavement":
            mat = "paving" if r.random() < 0.2 else "paving_slab"
            _patched(m, mat, g, PAVE_Z, cell, k, SLAB_TINTS if mat == "paving_slab" else COBBLE_TINTS, broken=mat == "paving_slab")
        else:
            mat = "asphalt_old" if r.random() < 0.4 else "paving"
            _patched(m, mat, g, PAVE_Z, cell, k, OLDASP_TINTS if mat == "asphalt_old" else COBBLE_TINTS)
        for q in pits[k]:
            _tree_pit(m, q, sf[k])
    g = sf.get("path_unpaved")
    if g is not None:
        _patched(m, "gravel" if r.random() < 0.6 else "soil", g, UNPAVE_Z, cell, "unpaved", GRAVEL_TINTS)
    g = sf.get("cycleway")
    if g is not None:
        _cycleway(m, g, cell)
    _steps(cell, m, sf)
    _tactile(cell, m, sf)
    _grass_kerb(cell, m, sf)


def _patched(m, mat, g, dz, cell, key, tints, broken=False, chunk=CHUNK):
    """Drape an area in patch-sized pieces, each with its own tint; broken darker slabs on top."""
    r = rng(cell, key)
    x0, y0, x1, y1 = g.bounds
    cx = math.floor(x0 / chunk); cy = math.floor(y0 / chunk)
    while cx * chunk < x1:
        cy = math.floor(y0 / chunk)
        while cy * chunk < y1:
            piece = g.intersection(sbox(cx * chunk, cy * chunk, (cx + 1) * chunk, (cy + 1) * chunk))
            if piece.is_empty or piece.area < 0.5:
                cy += 1; continue
            piece = shapely.make_valid(piece)
            parts = [piece] if piece.geom_type == "Polygon" else list(piece.geoms)
            for q in parts:
                if q.geom_type != "Polygon" or q.area < 0.5:
                    continue
                tint = rng((cell, cx, cy), "tint").choice(tints)
                m.drape(mat, q, dz, STEP, tint)
                if broken:
                    _broken_slabs(m, q, dz, rng((cell, cx, cy), "broken"))
            cy += 1
        cx += 1


def _broken_slabs(m, q, dz, r):
    x0, y0, x1, y1 = q.bounds
    for _ in range(r.randint(0, 2)):
        x = r.uniform(x0, x1 - 1.0); y = r.uniform(y0, y1 - 1.0)
        s = sbox(x, y, x + 1.0, y + 1.0)
        if not q.covers(s):
            continue
        m.polygon("paving_slab", list(s.exterior.coords)[:-1], lambda xs, ys: ground(xs, ys) + dz + 0.02, color=r.choice(BROKEN))


def _tree_pit(m, q, g):
    """Soil in the hole and a little kerb ring around it (only where the pavement is)."""
    x, y = q.bounds[0] + PIT / 2, q.bounds[1] + PIT / 2
    z = ground(x, y)
    m.polygon("soil", list(q.exterior.coords)[:-1], z + 0.03)
    col = _kerb_tint(rng((x, y), "pitzerb"))
    outer = sbox(x - PIT_RING / 2, y - PIT_RING / 2, x + PIT_RING / 2, y + PIT_RING / 2)
    inner = sbox(x - PIT / 2, y - PIT / 2, x + PIT / 2, y + PIT / 2)
    band = outer.difference(inner).intersection(g.buffer(0.05))
    pieces = [band] if band.geom_type == "Polygon" else list(getattr(band, "geoms", []))
    for piece in pieces:
        if piece.is_empty or piece.geom_type != "Polygon" or piece.area < 0.03:
            continue
        m.prism("kerb", list(piece.exterior.coords)[:-1], z - 0.08, z + PAVE_Z + 0.03, color=col)


def _cycleway(m, g, cell):
    """Faded brick-red clinker tiles in patchy tints, thin pale edge lines, worn bike stencils."""
    r = rng(cell, "cycle")
    _patched(m, "clinker", g, PAVE_Z, cell, "cyclebase", CYCLE_TINTS, chunk=40.0)
    line, w = _centreline(g)
    if line is None:
        return
    zs = lambda xs, ys: ground(xs, ys) + PAVE_Z + 0.02
    for s in (1, -1):
        m.ribbon("marking", line, 0.07, zs, PALE, offset=s * (w / 2 - 0.22))
    tot = _length(line)
    s = r.uniform(8, 16)
    while s < tot - 3:
        p, t = _at(line, s)
        _bike(m, p, t, ground(p[0], p[1]) + PAVE_Z + 0.02)
        s += r.uniform(22, 34)


def _centreline(g):
    """Mid-line of a strip-shaped area and its median width."""
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    ring = np.asarray(g.exterior.coords)[:-1]
    if len(ring) < 4:
        return None, 0
    d = np.roll(ring, -1, 0) - ring
    L = np.hypot(*d.T)
    i = int(L.argmax())
    if L[i] < 4:
        return None, 0
    t = d[i] / L[i]
    n = np.array([-t[1], t[0]])
    a = ring[i]
    s = (ring - a) @ t
    h = (ring - a) @ n
    lo, hi = s.min(), s.max()
    pts, ws = [], []
    for u in np.arange(lo + 1.0, hi - 1.0, 1.5):
        cut = g.intersection(LineString([a + t * u - n * 50, a + t * u + n * 50]))
        if cut.is_empty:
            continue
        pieces = [cut] if cut.geom_type in ("LineString",) else list(getattr(cut, "geoms", []))
        pieces = [p for p in pieces if p.geom_type == "LineString"]
        if not pieces:
            continue
        p = max(pieces, key=lambda p: p.length)
        if p.length < 0.5:
            continue
        pts.append(np.asarray(p.interpolate(0.5, normalized=True).coords)[0])
        ws.append(p.length)
    if len(pts) < 2:
        return None, 0
    return np.array(pts), float(np.median(ws))


def _length(line):
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def _at(line, s):
    """Point and unit tangent at arclength s along a polyline."""
    seg = np.hypot(*np.diff(line, axis=0).T)
    acc = np.r_[0, np.cumsum(seg)]
    i = int(np.searchsorted(acc, s, "right")) - 1
    i = min(max(i, 0), len(seg) - 1)
    f = min(max((s - acc[i]) / seg[i] if seg[i] else 0, 0), 1)
    return line[i] + (line[i + 1] - line[i]) * f, (line[i + 1] - line[i]) / seg[i]


def _bike(m, p, t, z):
    """Bike stencil from above: two wheel rings, frame bars, saddle and handlebar."""
    n = np.array([-t[1], t[0]])
    P = lambda u, v: [p[0] + u * t[0] + v * n[0], p[1] + u * t[1] + v * n[1], z]
    for cu in (-0.42, 0.42):
        ring = [(cu + 0.30 * math.cos(a), 0.30 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
        for j in range(8):
            a, b = ring[j], ring[(j + 1) % 8]
            m.quad("marking", P(*a), P(*b), P(cu + 0.22 * math.cos(np.linspace(0, 2 * math.pi, 9)[j + 1]), 0.22 * math.sin(np.linspace(0, 2 * math.pi, 9)[j + 1])),
                   P(cu + 0.22 * math.cos(np.linspace(0, 2 * math.pi, 9)[j]), 0.22 * math.sin(np.linspace(0, 2 * math.pi, 9)[j])), color=PALE)
    for u0, v0, u1, v1 in ((-0.42, 0, -0.05, 0), (-0.05, 0, 0.18, 0.22), (0.18, 0.22, 0.42, 0), (-0.05, 0, -0.22, 0.22)):
        _bar(m, P(u0, v0), P(u1, v1), 0.06)
    _bar(m, P(-0.30, 0.26), P(-0.12, 0.26), 0.09)
    _bar(m, P(0.20, 0.14), P(0.20, 0.34), 0.07)


def _bar(m, a, b, w):
    a, b = np.asarray(a), np.asarray(b)
    d = b - a
    d = d / (np.hypot(d[0], d[1]) or 1)
    n = np.array([-d[1], d[0], 0.0]) * w / 2
    m.quad("marking", a - n, b - n, b + n, a + n, color=PALE)


def _tint(col, f):
    """'#rrggbb' multiplied by f (0..1) - vertex colours may only darken the material."""
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (max(0, min(255, round(r * f))), max(0, min(255, round(g * f))), max(0, min(255, round(b * f))))


def _kerb_tint(rg):
    """Granite grey kerb stone, a share of them weathered a shade darker than the rest."""
    return _tint(KERB_COL, 1.0 - (rg.uniform(0.0, KERB_VAR) if rg.random() < 0.45 else 0.0))


def _tactile(cell, m, sf):
    """Ochre tactile strips where pedestrians cross, one on each pavement side."""
    pave = unary_union([sf[k] for k in ("pavement", "path_paved") if k in sf]) if any(k in sf for k in ("pavement", "path_paved")) else None
    if pave is None:
        return
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    for p in D.points.get("crossing", []):
        if p["cell"] != cell:
            continue
        rad = math.radians(p.get("road_dir") or 0.0)
        t = np.array([math.cos(rad), math.sin(rad)])
        n = np.array([-t[1], t[0]])
        for s in (1, -1):
            for off in np.arange(2.0, 9.0, 0.5):
                q = np.array([p["x"], p["y"]]) + n * s * off
                if not pave.covers(Point(q)):
                    continue
                c = q + n * s * 0.55
                w = n * 0.28
                corners = [c - t * 1.5 - w, c + t * 1.5 - w, c + t * 1.5 + w, c - t * 1.5 + w]
                if any(not (bx0 < q0 < bx1 and by0 < q1 < by1) for q0, q1 in corners):
                    break
                _strip(m, c, t, ground(q[0], q[1]) + PAVE_Z + 0.02)
                break


def _strip(m, c, t, z):
    n = np.array([-t[1], t[0]])
    a = np.array([c[0] - t[0] * 1.5, c[1] - t[1] * 1.5])
    b = np.array([c[0] + t[0] * 1.5, c[1] + t[1] * 1.5])
    w = n * 0.28
    m.polygon("concrete", [a - w, b - w, b + w, a + w], lambda xs, ys: ground(xs, ys) + PAVE_Z + 0.02, color=TACTILE)


def _grass_kerb(cell, m, sf):
    """A thin kerb along every pavement edge that meets grass or wood."""
    soft = [sf[k] for k in ("grass", "wood") if k in sf]
    if not soft:
        return
    soft = unary_union(soft).buffer(0.06)
    rg = rng(cell, "grasskerb")
    for k in ("pavement", "path_paved", "cycleway", "path_unpaved"):
        g = sf.get(k)
        if g is None:
            continue
        contact = g.boundary.intersection(soft)
        pieces = [contact] if contact.geom_type in ("LineString",) else list(getattr(contact, "geoms", []))
        for q in pieces:
            if q.geom_type != "LineString" or q.length < 0.6:
                continue
            col = _kerb_tint(rg)
            p = np.asarray(q.coords)
            for a, b in zip(p[:-1], p[1:]):
                L = math.dist(a, b)
                if L < 0.1:
                    continue
                n = max(1, math.ceil(L / 8)); nx, ny = -(b[1] - a[1]) / L * KERB_W / 2, (b[0] - a[0]) / L * KERB_W / 2
                for i in range(n):                                    # follows the slope; heights are absolute, never mix them with offsets
                    u, v = a + (b - a) * (i / n), a + (b - a) * ((i + 1) / n); gu, gv = ground(*u), ground(*v); T = PAVE_Z + 0.03
                    ul, ur, vl, vr = (u[0] + nx, u[1] + ny), (u[0] - nx, u[1] - ny), (v[0] + nx, v[1] + ny), (v[0] - nx, v[1] - ny)
                    m.quad("kerb", (*ur, gu + T), (*vr, gv + T), (*vl, gv + T), (*ul, gu + T), color=col)
                    m.quad("kerb", (*ur, gu - .06), (*vr, gv - .06), (*vr, gv + T), (*ur, gu + T), color=col)
                    m.quad("kerb", (*vl, gv - .06), (*ul, gu - .06), (*ul, gu + T), (*vl, gv + T), color=col)


# ---------------------------------------------------------------- steps
def _steps(cell, m, sf):
    g = sf.get("steps")
    if g is not None:
        m.drape("concrete", g, -PAD_Z, STEP, CONCRETE)          # pad under the flight so no hole shows
    for r in D.in_cell("roads", cell):
        if r["kind"] != "steps":
            continue
        _flight(m, r, cell)


def _flight(m, r, cell):
    """Real steps: tread boxes, cheek walls with caps, handrail; a ramp where the flight is long."""
    tags = r.get("tags") or {}
    if tags.get("tunnel") or tags.get("indoor"):
        return                                   # stairs inside a building: the building module models those
    pts = np.asarray([p[:2] for p in r["pts"]], float)
    if len(pts) > 1:
        pts = pts[np.r_[True, np.hypot(*np.diff(pts, axis=0).T) > 1e-4]]
    if len(pts) < 2:
        return
    bx0, by0, bx1, by1 = cell_box(cell).bounds          # a flight may cross the cell edge: keep it inside
    pts = np.clip(pts, (bx0 + 0.25, by0 + 0.25), (bx1 - 0.25, by1 - 0.25))
    if len(pts) > 1:
        pts = pts[np.r_[True, np.hypot(*np.diff(pts, axis=0).T) > 1e-4]]
    if len(pts) < 2:
        return
    seg = np.hypot(*np.diff(pts, axis=0).T)
    L = float(seg.sum())
    w = float(r.get("width") or 2.0)
    n = int(tags.get("step_count") or 0) or max(2, round(L / STAIR_T))
    zd = float(r["z"][0]) - float(r["z"][-1]) if len(r["z"]) > 1 else 0.0
    d0 = (pts[1] - pts[0]) / seg[0]
    d1 = (pts[-1] - pts[-2]) / seg[-1]
    slope = ground(*(pts[0] - d0 * 2.5)) - ground(*(pts[-1] + d1 * 2.5))
    up = tags.get("incline") == "up"
    if abs(zd) >= 0.25:
        za, zb = float(r["z"][0]), float(r["z"][-1])
    elif abs(slope) >= 0.25:
        za, zb = ground(*pts[0]) + PAVE_Z, ground(*pts[-1]) + PAVE_Z
    else:
        n = min(n, 4)                                   # flat ground claiming many steps: a threshold or a ramp, not a 2 m wall
        rise = max(n * RISER, 0.3)
        za = (ground(*pts[0]) + ground(*pts[-1])) / 2 + PAVE_Z + (rise / 2 if not up else -rise / 2)
        zb = za - (rise if not up else -rise)
    rise = za - zb
    if L / n > 0.7:                                  # too long for steps: a ramp with rails
        _ramp(m, pts, w, za, zb, tags, cell)
        return
    rt = rng((cell, tuple(pts[0].tolist()), tuple(pts[-1].tolist())), "steps")
    acc = np.r_[0, np.cumsum(seg)]
    t = L / n
    for i in range(n):
        s0 = i * t
        top = za - rise * (i + 1) / n
        a, ta = _at_poly(pts, acc, s0 + t / 2)          # centre of this tread and its direction
        bot = min(ground(*a) - 0.35, top - 0.25)
        ang = math.degrees(math.atan2(ta[1], ta[0]))
        m.box("concrete", (a[0], a[1], (top + bot) / 2), (t + 0.02, w, top - bot), rot=ang,
              color=rt.choice(STAIR_TINTS))
        for s in (1, -1):                            # cheek walls stepping down with the flight
            off = np.array([-ta[1], ta[0]]) * s * (w / 2 + 0.07)
            c = np.array([a[0], a[1]]) + off
            zt = za - rise * (i + 0.5) / n + WALL_UP
            zb2 = min(ground(*c) - 0.35, zt - 0.3)
            m.box("concrete", (c[0], c[1], (zt + zb2) / 2), (t + 0.02, 0.14, zt - zb2), rot=ang, color=CONCRETE)
            m.box("concrete", (c[0], c[1], zt + 0.03), (t + 0.02, 0.20, 0.06), rot=ang, color=CAP, bottom=False)   # cap stone
    if (tags.get("handrail") or "yes") != "no":
        for s in (1, -1):
            _rail(m, pts, acc, L, w, za, rise, s)


def _at_poly(pts, acc, s):
    i = int(np.searchsorted(acc, s, "right")) - 1
    i = min(max(i, 0), len(pts) - 2)
    f = (s - acc[i]) / (acc[i + 1] - acc[i]) if acc[i + 1] > acc[i] else 0
    p = pts[i] + (pts[i + 1] - pts[i]) * f
    d = (pts[i + 1] - pts[i]) / (acc[i + 1] - acc[i])
    return p, d


def _rail(m, pts, acc, L, w, za, rise, s):
    """Handrail on posts along the cheek wall."""
    n = int(max(2, round(L / 1.4)))
    top, bot = [], []
    for k in range(n + 1):
        u = L * k / n
        p, d = _at_poly(pts, acc, u)
        c = p + np.array([-d[1], d[0]]) * s * (w / 2 + 0.07)
        zt = za - rise * u / L + RAIL_H
        top.append([c[0], c[1], zt])
        bot.append([c[0], c[1], za - rise * u / L + WALL_UP - 0.05])
    m.tube("metal", top, 0.028, sides=6)
    for a, b in zip(bot, top):
        m.tube("metal", [b, a], 0.022, sides=5, caps=False)


def _ramp(m, pts, w, za, zb, tags, cell):
    """Concrete ramp: slabs pour by pour with tints, expansion joints and stains; the slab
    reaches below the ground; a parapet with a cap stone and a metal railing on it."""
    seg = np.hypot(*np.diff(pts, axis=0).T)
    acc = np.r_[0, np.cumsum(seg)]
    tot = float(acc[-1])
    r = rng((cell, tuple(pts[0].tolist()), tuple(pts[-1].tolist())), "ramp")
    nseg = max(1, int(math.ceil(tot / RAMP_SEG)))
    us = np.linspace(0, tot, nseg + 1)
    P = np.array([_at_poly(pts, acc, u)[0] for u in us])
    Z = za + (zb - za) * us / tot
    depth = max(SLAB_D, min(za, zb) - min(ground(*p) for p in P) + 0.45)
    prof = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, -depth), (-w / 2, -depth)]
    for i in range(nseg):
        a, b = P[i], P[i + 1]
        d = b - a
        d = d / (np.hypot(*d) or 1)
        m.sweep("concrete", prof, [a - d * 0.02, b + d * 0.02], z=[Z[i], Z[i + 1]], color=r.choice(STAIR_TINTS))
        if i:
            _joint(m, a, d, w, Z[i])
        if r.random() < 0.55:
            _stain(m, a, b, w, Z[i], Z[i + 1], r)
    if (tags.get("handrail") or "yes") != "no":
        for s in (1, -1):
            _parapet(m, P, Z, w, s)
            rail = []
            for i in range(len(P)):
                d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
                d = d / (np.hypot(*d) or 1)
                c = P[i] + np.array([-d[1], d[0]]) * s * (w / 2 - PAR_T / 2)
                rail.append([c[0], c[1], Z[i] + RAIL_H])
            m.tube("metal", rail, 0.028, sides=6)
            for i in range(len(P)):
                m.tube("metal", [[rail[i][0], rail[i][1], Z[i] + PAR_H - 0.04], rail[i]], 0.022, sides=5, caps=False)


def _parapet(m, P, Z, w, s):
    """Low concrete parapet along one ramp edge, with a lighter cap stone on top."""
    prof = [(w / 2, PAR_H), (w / 2, 0.02), (w / 2 - PAR_T, 0.02), (w / 2 - PAR_T, PAR_H), (w / 2, PAR_H)]
    if s < 0:
        prof = [(-a, b) for a, b in reversed(prof)]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        d = b - a
        d = d / (np.hypot(*d) or 1)
        m.sweep("concrete", prof, [a - d * 0.02, b + d * 0.02], z=[Z[i], Z[i + 1]], color=CONCRETE, caps=False)
        off = s * (w / 2 - PAR_T / 2)
        m.ribbon("concrete", [a - d * 0.02, b + d * 0.02], PAR_T + 0.04,
                 [Z[i] + PAR_H + 0.01, Z[i + 1] + PAR_H + 0.01], color=CAP, offset=off)


def _joint(m, a, d, w, z):
    """Dark 5 cm expansion joint across a ramp slab."""
    n = np.array([-d[1], d[0]])
    p0, p1 = a - n * (w / 2 - 0.01), a + n * (w / 2 - 0.01)
    p2, p3 = p1 + d * 0.05, p0 + d * 0.05
    m.quad("marking", (*p0, z + 0.02), (*p1, z + 0.02), (*p3, z + 0.02), (*p2, z + 0.02), color=JOINT)


def _stain(m, a, b, w, za, zb, r):
    """A darker damp stain on one ramp slab."""
    u0 = r.uniform(0.15, 0.65)
    u1 = min(u0 + r.uniform(0.3, 1.3) / max(np.hypot(*(b - a)), 0.1), 0.98)
    lat = r.uniform(-w / 2 + 0.35, w / 2 - 0.35)
    wid = r.uniform(0.3, 0.8)
    d = b - a
    L = float(np.hypot(*d))
    d = d / L
    n = np.array([-d[1], d[0]])
    za2, zb2 = za + (zb - za) * u0, za + (zb - za) * u1
    q = [a + d * L * u + n * lat + n * v for u, v in ((u0, -wid / 2), (u1, -wid / 2), (u1, wid / 2), (u0, wid / 2))]
    zz = (za2 + 0.02, za2 + 0.02, zb2 + 0.02, zb2 + 0.02)
    m.quad("concrete", (*q[0], zz[0]), (*q[1], zz[1]), (*q[2], zz[2]), (*q[3], zz[3]),
           color=r.choice(("#847f77", "#7b766e", "#8a857c")))


# ---------------------------------------------------------------- lod 1
def _far(cell, m, sf):
    for k, mat, dz, col in (("pavement", "paving_slab", PAVE_Z, "#cdc9c1"),
                            ("path_paved", "paving", PAVE_Z, "#b6b2aa"),
                            ("path_unpaved", "gravel", UNPAVE_Z, "#dcd8d0"),
                            ("cycleway", "clinker", PAVE_Z, "#d9a595"),
                            ("steps", "concrete", -PAD_Z, CONCRETE)):
        g = sf.get(k)
        if g is not None:
            m.drape(mat, g, dz, 16, col)
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    for r in D.in_cell("roads", cell):
        tags = r.get("tags") or {}
        if r["kind"] == "steps" and not (tags.get("tunnel") or tags.get("indoor")):
            pts = [tuple(np.clip(p[:2], (bx0 + 0.25, by0 + 0.25), (bx1 - 0.25, by1 - 0.25))) for p in r["pts"]]
            if len(pts) > 1 and math.dist(pts[0], pts[-1]) > 0.5:
                m.ribbon("concrete", pts, float(r.get("width") or 2.0), lambda xs, ys: ground(xs, ys) + PAVE_Z, color=CONCRETE)