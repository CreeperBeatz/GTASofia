"""Cell c-3_18 (village edge, Mahala Konovitsa): the street-facing houses get their
front-yard fences of the village mix - metal bars on a concrete base, corrugated
sheet, concrete panel, painted palissade, plaster wall, clipped hedge - with a gate
and a gravel drive that crosses the footway on a concrete slab; the plots behind
the houses keep tool sheds, carports, chicken coops, clothes lines and vegetable
beds on the open ground.  Nothing stands in a traffic lane or inside a building.

lod 0: posts, bars, boards, roofs, beds.   lod 1: one flat strip per fence run,
drives as ribbons, hedges coarse.   lod 2: nothing (too far to read)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, kit
from ks.mesh import Mesh
from ks.build import arch_of
from ground import barriers as BR

# ------------------------------------------------------------------ sizes (m)
GATE_W = 3.0                    # gate opening in the front fence
FENCE_EXT = 1.0                 # fence runs past the house corner
DRIVE_W = 2.6                   # gravel drive width
PAD_DZ = 0.16                   # concrete slab over the footway (3 cm above it)
GRAVEL_DZ = 0.05
SHED = (2.8, 2.0, 2.2)          # tool shed: length, width, eave
SHED_RISE = 0.75                # gable rise
CARPORT = (5.0, 3.0, 2.2)       # posts height, roof slab
BED = (1.2, 4.5)                # vegetable bed width, length
LINE_H = 1.6                    # clothes line posts
KINDS = (("bars", .30, 1.70), ("hedge", .18, 1.15), ("picket", .17, 1.45),
         ("sheet", .13, 1.80), ("wall", .12, 1.50), ("panel", .10, 1.90))
SHEET_COL = ("#787f85", "#6f7a70", "#7d6b55", "#828a8f")
WOOD_COL = ("#98826a", "#8b765e", "#a18d73", "#7b6a54")
FABRIC = ("#d8d5cc", "#8a97a0", "#b0564a", "#7d8894")
SOIL = "#5f4c39"


def _lane(cell):
    """The traffic lanes exactly as the checker sees them."""
    from ks import roads as RO
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)


def _xy(g):
    """(x, y) of a shapely point -- shapely 2 geometries are not iterable."""
    return (g.x, g.y)


_GC = {}


def _shared_pts(cell):
    """Vertices of the fences ground/barriers._gardens already builds in this cell,
    so this file never puts a second fence on the same line (coplanar flicker)."""
    if cell not in _GC:
        xs = []
        try:
            gm = Mesh()
            BR._gardens(cell, gm, 0)
            for v in gm.b.values():
                for (p, n, u, c) in v:
                    xs.append(np.asarray(p).reshape(-1, 3)[:, :2])
        except Exception:
            pass
        _GC[cell] = np.vstack(xs) if xs else np.zeros((0, 2))
    return _GC[cell]


def _clash(ln, G, clr):
    """True when this run lands on a fence the shared garden generator already built."""
    if not len(G):
        return False
    n = max(2, int(ln.length / .6) + 1)
    S = np.array([_xy(ln.interpolate(ln.length * k / n)) for k in range(n + 1)])
    d = np.hypot(S[:, 0][:, None] - G[:, 0][None, :], S[:, 1][:, None] - G[:, 1][None, :])
    return d.min() < clr


def _front(b, roads):
    """(edge p, q, outward normal, along-edge unit, nearest road line, record, depth beyond carriageway)."""
    poly = b.poly()
    rl, r = min(roads, key=lambda t: t[0].distance(poly))
    R = list(b.ring)
    best = None
    for e in b.edges:
        i = e["i"]; p, q = R[i], R[(i + 1) % len(R)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        t = rl.project(Point(mx, my)); rp = rl.interpolate(t)
        dx, dy = rp.x - mx, rp.y - my; L = math.hypot(dx, dy) or 1
        s = e["normal"][0] * dx / L + e["normal"][1] * dy / L
        if best is None or s > best[0]: best = (s, e, p, q, rp, L)
    _, e, p, q, rp, L = best
    u = np.array([q[0] - p[0], q[1] - p[1]]); u /= np.linalg.norm(u) or 1
    n = np.array(e["normal"], float); n /= np.linalg.norm(n) or 1
    return np.array(p, float), np.array(q, float), n, u, rl, r, L - r["width"] / 2


def _sheet_fix(m, P, z, h, r, col=None):
    """Sheet fence, look of barriers._sheet_fence - but that helper's seam strips
    extrapolate y one segment past the line (shared-module bug, in review.json);
    here every strip is interpolated on the line."""
    col = col or "#787f85"
    BR._faces(m, "metal", P, z, -0.15, h, col)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in np.arange(2.0, s[-1], 2.0):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.015
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        BR._ds(m, "metal", (x - nx, y - ny, zz - 0.1), (x + nx, y + ny, zz - 0.1),
               (x + nx, y + ny, zz + h), (x - nx, y - ny, zz + h), "#666d73")


def _picket_fix(m, P, z, h, r, palisade=True, color=None):
    """Picket fence / palissade, look of barriers._picket_fence (same y bug there)."""
    col = color or (r.choice(BR.PALISSADE) if palisade else r.choice(BR.WOOD))
    BR._faces(m, "wood", P, z, -0.15, 0.12, BR.CONCRETE)
    L = LineString(P).length
    pitch = 0.15 if L < 25 else 0.24 if L < 80 else 0.34 if L < 150 else 0.45
    n = max(1, int(L / pitch))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in range(n + 1):
        u = s[-1] * k / n
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.062
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        hh = h + (0.0 if palisade else r.uniform(-0.05, 0.05))
        BR._ds(m, "wood", (x - nx, y - ny, zz + 0.1), (x + nx, y + ny, zz + 0.1),
               (x + nx, y + ny, zz + hh), (x - nx, y - ny, zz + hh), col)
    BR._faces(m, "wood", P, z, h * 0.35, h * 0.35 + 0.09, "#6f5f4c")
    BR._faces(m, "wood", P, z, h * 0.8, h * 0.8 + 0.09, "#6f5f4c")


def _panel_fix(m, P, z, h, color=None):
    """Panel wall, look of barriers._panel_wall (same y bug in its pilasters)."""
    col = color or BR.PANEL
    BR._faces(m, "concrete_panel", P, z, -0.25, h, col)
    BR._faces(m, "concrete", P, z, h, h + 0.06, BR.CAP)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(1, int(round(s[-1] / 2.5)))
    for k in np.linspace(0, s[-1], n + 1):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        m.box("concrete", (x, y, zz + h / 2 - 0.1), (0.16, 0.16, h + 0.2),
              math.degrees(math.atan2(dy, dx)), "#a9a59b", bottom=False)


def _fence(m, line, kind, h, lod, r, col=None):
    """One fence run on the terrain; flat strip at lod 1."""
    n = max(2, int(line.length / (BR.STEP if not lod else BR.STEP_FAR)))
    P = np.array([[line.interpolate(line.length * k / n).x, line.interpolate(line.length * k / n).y]
                  for k in range(n + 1)])
    z = BR._gz(P)
    if lod:
        mat = {"bars": "metal", "sheet": "metal", "panel": "concrete_panel",
               "picket": "wood", "wall": "plaster", "hedge": "kit_hedge"}[kind]
        c = {"bars": "#84898e", "sheet": "#787f85", "panel": "#b7b3a9", "picket": "#8fae94",
             "wall": "#cfc9ba", "hedge": "#4a6b33"}[kind]
        BR._faces(m, mat, P, z, 0, h, c)
        return
    if kind == "bars": BR._bar_fence(m, P, z, h, lod, r)
    elif kind == "sheet": _sheet_fix(m, P, z, h, r, col or r.choice(SHEET_COL))
    elif kind == "panel": _panel_fix(m, P, z, h)
    elif kind == "picket": _picket_fix(m, P, z, h, r, palisade=r.random() < .55)
    elif kind == "wall": BR._plaster_wall(m, P, z, h, lod, r, brick=r.random() < .3)
    else: kit.hedge(m, P, z, h, lod, r)


def _drive(m, inner, gate, outer, pav, lod):
    """Gravel drive wall -> gate -> road shoulder, concrete slab where it crosses the footway."""
    pts = BR._resample([tuple(inner), tuple(gate), tuple(outer)], 1.2)
    m.ribbon("gravel", pts, DRIVE_W, lambda xs, ys: ground(xs, ys) + GRAVEL_DZ)
    if lod or pav is None or pav.is_empty: return
    pad = LineString(pts).buffer(DRIVE_W / 2 + .1).intersection(pav)
    if not pad.is_empty and pad.area > .4:
        m.drape("concrete", pad, PAD_DZ, 1.0, "#b1aca3")


def _shed(m, x, y, ang, lod, r):
    if lod: return
    z = float(ground(x, y)); L, W, H = SHED
    ca, sa = math.cos(ang), math.sin(ang)
    pt = lambda u, v, w=0.0: (x + u * ca - v * sa, y + u * sa + v * ca, z + w)
    mat, col = ("brick", "#a87e64") if r.random() < .3 else ("wood", r.choice(WOOD_COL))
    rc = r.choice(("#6f7a80", "#7d8288", "#8d5a45"))
    corners = [pt(-L / 2, -W / 2), pt(L / 2, -W / 2), pt(L / 2, W / 2), pt(-L / 2, W / 2)]
    for i in range(4):                                          # four walls, double sided
        a, b = corners[i], corners[(i + 1) % 4]
        BR._ds(m, mat, (a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + H), (a[0], a[1], z + H), col)
    BR._ds(m, "door", pt(-.5, W / 2 + .02, .02), pt(.5, W / 2 + .02, .02),
           pt(.5, W / 2 + .02, 1.9), pt(-.5, W / 2 + .02, 1.9), "#5c4433")
    # gable roof, ridge along the length
    e1, e2 = pt(-L / 2 - .15, -W / 2 - .15, H), pt(L / 2 + .15, -W / 2 - .15, H)
    e3, e4 = pt(L / 2 + .15, W / 2 + .15, H), pt(-L / 2 - .15, W / 2 + .15, H)
    r1, r2 = pt(-L / 2 - .15, 0, H + SHED_RISE), pt(L / 2 + .15, 0, H + SHED_RISE)
    BR._ds(m, "roof_metal", e1, e2, r2, r1, rc); BR._ds(m, "roof_metal", e4, e3, r2, r1, rc)
    for g in ((e2, e3, r2), (e4, e1, r1)):
        m.tri(mat, list(g), None, col)


def _carport(m, x, y, ang, lod, r):
    if lod: return
    z = float(ground(x, y)); L, W, H = CARPORT
    ca, sa = math.cos(ang), math.sin(ang)
    pt = lambda u, v, w=0.0: (x + u * ca - v * sa, y + u * sa + v * ca, z + w)
    col = r.choice(("#6f7a80", "#7d8288"))
    for u in (-L / 2 + .15, L / 2 - .15):
        for v in (-W / 2 + .15, W / 2 - .15):
            q = pt(u, v)
            m.box("metal", (q[0], q[1], z + H / 2), (.1, .1, H), math.degrees(ang), col, bottom=False)
    e1, e2 = pt(-L / 2, -W / 2, H), pt(L / 2, -W / 2, H)
    e3, e4 = pt(L / 2, W / 2, H), pt(-L / 2, W / 2, H)
    r1, r2 = pt(-L / 2, 0, H + .3), pt(L / 2, 0, H + .3)
    BR._ds(m, "roof_metal", e1, e2, r2, r1, col); BR._ds(m, "roof_metal", e4, e3, r2, r1, col)


def _line(m, x, y, ang, lod, r):
    if lod: return
    z = float(ground(x, y)); L = 4.4
    ca, sa = math.cos(ang), math.sin(ang)
    pt = lambda u, w=0.0: (x + u * ca, y + u * sa, z + w)
    for u in (-L / 2, L / 2):
        q = pt(u)
        m.box("wood", (q[0], q[1], z + LINE_H / 2), (.08, .08, LINE_H), math.degrees(ang), "#8b765e", bottom=False)
    m.tube("metal", [pt(-L / 2, LINE_H), pt(L / 2, LINE_H)], .012, 4, "#9aa0a4")
    for u in (-1.1, .3):
        col = r.choice(FABRIC)
        BR._ds(m, "fabric", pt(u, LINE_H - .02), pt(u + .8, LINE_H - .02),
               pt(u + .8, LINE_H - 1.0), pt(u, LINE_H - 1.0), col)


def _beds(m, x, y, ang, lod, r, nb):
    """Vegetable beds: soil on the ground with a low brick edge (below the 0.2 m band)."""
    if lod: return
    L, W = BED
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(nb):
        ox, oy = -sa * (k - (nb - 1) / 2) * (W + .5), ca * (k - (nb - 1) / 2) * (W + .5)
        cx, cy = x + ox, y + oy
        c = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in
             ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
        m.drape("soil", shapely.Polygon(c), .05, 1.0, SOIL)
        for i in range(4):
            a, b = c[i], c[(i + 1) % 4]
            BR._faces(m, "brick", np.array([a, b]), np.array([ground(*a), ground(*b)]), -.04, .14, "#9e755c")


def _coop(m, x, y, ang, lod, r):
    if lod: return
    z = float(ground(x, y)); L, W, H = .9, .7, .6
    ca, sa = math.cos(ang), math.sin(ang)
    pt = lambda u, v, w=0.0: (x + u * ca - v * sa, y + u * sa + v * ca, z + w)
    col = r.choice(WOOD_COL)
    for u in (-L / 2 + .08, L / 2 - .08):
        for v in (-W / 2 + .08, W / 2 - .08):
            q = pt(u, v)
            m.box("wood", (q[0], q[1], z + .15), (.06, .06, .3), math.degrees(ang), "#7b6a54", bottom=False)
    corners = [pt(-L / 2, -W / 2, .3), pt(L / 2, -W / 2, .3), pt(L / 2, W / 2, .3), pt(-L / 2, W / 2, .3)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        BR._ds(m, "wood", a, b, (b[0], b[1], b[2] + H), (a[0], a[1], a[2] + H), col)
    BR._ds(m, "roof_metal", pt(-L / 2 - .08, -W / 2 - .08, .3 + H), pt(L / 2 + .08, -W / 2 - .08, .3 + H),
           pt(L / 2 + .08, 0, .3 + H + .25), pt(-L / 2 - .08, 0, .3 + H + .25), "#6f7a80")
    BR._ds(m, "roof_metal", pt(-L / 2 - .08, 0, .3 + H + .25), pt(L / 2 + .08, 0, .3 + H + .25),
           pt(L / 2 + .08, W / 2 + .08, .3 + H), pt(-L / 2 - .08, W / 2 + .08, .3 + H), "#6f7a80")


def _free(x, y, rad, lane, hs, box):
    """Is there open ground for a detail of this radius: in the box, out of lanes and buildings?"""
    if not box.contains(Point(x, y)): return False
    d = Point(x, y).buffer(rad)
    return d.intersection(lane).is_empty and d.intersection(hs).is_empty


# ------------------------------------------------------------------ entry point
def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "yards")
    sf = surfaces(cell)
    pav = sf.get("pavement")
    bx = D.cells[cell]["bounds"]
    fencebox = sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
    yardbox = sbox(bx[0] + 3.2, bx[1] + 3.2, bx[2] - 3.2, bx[3] - 3.2)
    lane = _lane(cell)
    near = sbox(*bx).buffer(30)
    houses = [b for b in D.buildings if b["cell"] == cell and arch_of(b) == "house"]
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    from ks import roads as RO
    roads = [(RO.line(ro), ro) for ro in RO.drivable() if RO.line(ro).intersects(near)]
    shapely.prepare(lane)
    G = _shared_pts(cell)
    for b in houses:
        try:
            _house(m, b, lod, r, lane, hs, fencebox, yardbox, pav, roads, G)
        except Exception as e:
            m.notes.append(f"{cell}: {b['id']}: {type(e).__name__}: {e}")


def _house(m, b, lod, r, lane, hs, fencebox, yardbox, pav, roads, G):
    p, q, n, u, rl, road, depth = _front(b, roads)
    c = b.poly().centroid
    cx, cy = c.x, c.y
    # ---- front yard fence + gate + drive (only where a real yard fronts the street)
    if 1.5 <= depth <= 25:
        off = min(5.5, max(1.2, depth - 1.0))
        kind = r.choice([k[0] for k in KINDS])
        h = dict((k[0], k[2]) for k in KINDS)[kind] * r.uniform(.94, 1.06)
        clr = .45 if kind == "hedge" else .25   # hedge foliage spreads ~0.41 m off the line
        cth = .9 if kind == "hedge" else .55    # keep clear of a fence _gardens already built
        line = None
        for k in (1.0, .7, .5, .4, .34):
            o = max(1.05, off * k)
            for ext in (FENCE_EXT, .4, 0.0):
                A = p + n * o - u * ext; Bq = q + n * o + u * ext
                ln = LineString([tuple(A), tuple(Bq)])
                if (not ln.buffer(clr).intersects(lane) and not ln.buffer(clr).intersects(hs)
                        and not _clash(ln, G, cth)
                        and fencebox.contains(Point(A[0], A[1])) and fencebox.contains(Point(Bq[0], Bq[1]))):
                    line = ln; off = o; break
            if line is not None: break
        if line is not None:
            # gate: clamped onto the fence run, whole span tested like the fence itself
            t = line.project(Point(cx, cy))
            gc = None
            if line.length >= GATE_W + .7:
                t = min(max(t, GATE_W / 2 + .2), line.length - GATE_W / 2 - .2)
                span = LineString([_xy(line.interpolate(max(0., t - GATE_W / 2 - .12))),
                                   _xy(line.interpolate(min(line.length, t + GATE_W / 2 + .12)))])
                if not span.buffer(.2).intersects(lane) and not span.buffer(.2).intersects(hs):
                    gc = line.interpolate(t)
            if gc is not None:
                gap = Point(gc.x, gc.y).buffer(GATE_W / 2)
                for piece in (line.difference(gap).geoms if hasattr(line.difference(gap), "geoms") else [line.difference(gap)]):
                    if piece.geom_type == "LineString" and piece.length > .6:
                        _fence(m, piece, kind, h, lod, r)
                if not lod:
                    gk = r.choices(("metal", "wood", "open"), (.45, .35, .2))[0]
                    p0 = line.interpolate(max(0, t - .8)); p1 = line.interpolate(min(line.length, t + .8))
                    ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
                    if gk != "open":
                        BR._gate_leaf(m, gc.x, gc.y, float(ground(gc.x, gc.y)), ang, GATE_W - .1, gk, r, 0)
                    else:
                        for s in (-1, 1):
                            xx, yy = gc.x + s * GATE_W / 2 * math.cos(ang), gc.y + s * GATE_W / 2 * math.sin(ang)
                            BR._post(m, "concrete", xx, yy, ground(xx, yy) - .1, h + .1, .1, BR.CONCRETE)
            else:
                _fence(m, line, kind, h, lod, r)          # no room for a gate: closed fence
            # side returns towards the house when the plot is deep enough
            if off >= 2.0 and not lod:
                for corner in (p, q):
                    A = corner + n * .4; Bq = corner + n * off
                    ln = LineString([tuple(A), tuple(Bq)])
                    if (not ln.buffer(clr).intersects(lane) and not ln.buffer(clr).intersects(hs)
                            and not _clash(ln, G, cth)
                            and fencebox.contains(Point(A[0], A[1])) and fencebox.contains(Point(Bq[0], Bq[1]))):
                        _fence(m, ln, kind, h, lod, r)
            # gravel drive: wall -> gate -> road shoulder (only with a gate and room to spare)
            if gc is not None:
                gcp = Point(gc.x, gc.y)
                d = rl.distance(gcp)
                if d > road["width"] / 2 + 2.2:
                    rp = rl.interpolate(rl.project(gcp))
                    vx, vy = rp.x - gc.x, rp.y - gc.y; vl = math.hypot(vx, vy) or 1
                    outer = np.array([gc.x, gc.y]) + np.array([vx, vy]) / vl * (d - road["width"] / 2 - .9)
                    inner = (p + q) / 2 + n * .45
                    if yardbox.contains(Point(outer[0], outer[1])):
                        probe = BR._resample([tuple(inner), (gc.x, gc.y), tuple(outer)], 1.2)
                        if not LineString(probe).buffer(DRIVE_W / 2 + .15).intersects(lane):
                            _drive(m, inner, (gc.x, gc.y), outer, pav, lod)
    # ---- back yard: sheds, carports, lines, beds on the open ground behind the house
    d_c = float((np.array([cx, cy]) - (p + q) / 2) @ n)
    ang = math.atan2(u[1], u[0])
    spot = None
    for t in (d_c + 3.5, d_c + 6.5, d_c + 10.0):
        for s in (-4.0, 0.0, 4.0):
            x = cx - n[0] * (t - d_c) - u[0] * s; y = cy - n[1] * (t - d_c) - u[1] * s
            if _free(x, y, 3.0, lane, hs, yardbox):
                spot = (x, y); break
        if spot: break
    if spot:
        x, y = spot
        if r.random() < .62: _shed(m, x, y, ang, lod, r)
        cq = (x - n[0] * 3.2 - u[0] * 3.4, y - n[1] * 3.2 - u[1] * 3.4)
        if r.random() < .25 and _free(cq[0], cq[1], 3.0, lane, hs, yardbox):
            _carport(m, cq[0], cq[1], ang, lod, r)
        lq = (x + u[0] * 3.6, y + u[1] * 3.6)
        if r.random() < .5 and _free(lq[0], lq[1], 2.4, lane, hs, yardbox):
            _line(m, lq[0], lq[1], ang, lod, r)
        bq = (x - u[0] * 3.8, y - u[1] * 3.8)
        if r.random() < .7 and _free(bq[0], bq[1], 2.6, lane, hs, yardbox):
            _beds(m, bq[0], bq[1], ang, lod, r, r.choice((2, 3)))
        gq = (x - u[0] * 2.2 + n[0] * 1.5, y - u[1] * 2.2 + n[1] * 1.5)
        if r.random() < .3 and _free(gq[0], gq[1], 1.0, lane, hs, yardbox):
            _coop(m, gq[0], gq[1], ang, lod, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -2326.4, 2014.6, 15),     # by the Konovitsa bus stop
        ("furniture/bin_steel", -2306.7, 2010.2, 190),    # by the second stop
        ("furniture/bench", -2324.4, 2014.0, 205),        # by the shelter
    ):
        yield n, x, y, float(ground(x, y)) + .13, rot + r.uniform(-6, 6), .95 + .1 * r.random()