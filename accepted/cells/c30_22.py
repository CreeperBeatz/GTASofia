"""c30_22: the railway sidings north of the warehouse - a brick chimney by the long shed,
worn gravel between the sheds and the warehouse, skips and bags where the sheds dump,
and the four steel/concrete lamp poles the generic lights skip (they stand on the rail
corridor, a surface class it does not accept).

The chimney is real map data (a point at 4329,2872): a tapered brick stack ~22 m on a
concrete plinth, standing just south of the long shed w166922128.
Colours stay muted: faded brick, dusty gravel, galvanised steel.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

BRICK = "#876052"              # sun-faded brick, greyed towards the dust, not new red
BRICK_D = "#725243"
CONC = "#a5a199"
DARK = "#3a3d40"
GRAVEL_TINT = "#c6c2b6"        # worn gravel between the sheds
Z = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
     "yard": .06, "bare": .05, "industrial": .05, "parking": .0}
OK = ("industrial", "yard", "bare", "pavement", "path_paved", "grass", "path_unpaved")

CHIMNEY = (4329.0, 2870.6)     # the mapped stack point, 1 m clear of the shed wall
POLES = ((4273.87, 2849.98, 8.0, 2, 90.1, "steel"),
         (4264.71, 2851.27, 5.0, 2, 86.7, "steel"),
         (4217.62, 2891.07, 8.0, 2, 66.5, "conc"),
         (4240.27, 2871.72, 9.0, 2, 78.6, "steel"))
SHED_A = "m2427522966"         # the small shed at 4266-4283, 2956-2973
SHED_B = "m2427722984"         # and the two at 4268-4289, 2975-2999
WAREHOUSE = "w166920797"       # the warehouse at 4207-4247, 2972-3013


def _ctx(cell):
    bx = D.cells[cell]["bounds"]
    near = SBox(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                             if Polygon(b["ring"]).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)
    return bx, lane, bld, surfaces(cell)


def _open(sf, lane, bld, x, y, m_lane=.4, m_bld=.5):
    """a standing spot: out of the lane, out of the buildings, on an open surface"""
    pt = Point(x, y)
    if lane.buffer(m_lane).contains(pt) or bld.buffer(m_bld).contains(pt): return None
    for k in OK:
        g = sf.get(k)
        if g is not None and g.contains(pt): return k
    return None


def _parts(g, min_area=6):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area >= min_area]


def _bezier(a, m, b, n=9):
    return [((1 - t / n) ** 2 * a[0] + 2 * (1 - t / n) * (t / n) * m[0] + (t / n) ** 2 * b[0],
             (1 - t / n) ** 2 * a[1] + 2 * (1 - t / n) * (t / n) * m[1] + (t / n) ** 2 * b[1])
            for t in range(n + 1)]


def _ribbon(pts, w):
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        left.append((p[0] - d[1] * w / 2, p[1] + d[0] * w / 2)); right.append((p[0] + d[1] * w / 2, p[1] - d[0] * w / 2))
    return Polygon(left + right[::-1])


def _ring_spots(ring, off, step):
    """points `off` metres outside the ring, `step` apart along the walls (CCW ring:
    the outward normal of edge a->b is (dy, -dx))"""
    cs = list(Polygon(ring).exterior.coords)[:-1]
    out = []
    for i in range(len(cs)):
        a = np.array(cs[i]); b = np.array(cs[(i + 1) % len(cs)])
        d = b - a; L = float(np.hypot(*d))
        if L < 3: continue
        u = d / L; n = np.array([u[1], -u[0]])
        for s in np.arange(1.5, L - 1.0, step):
            p = a + u * s + n * off
            out.append((float(p[0]), float(p[1])))
    return out


# ------------------------------------------------------------------ the chimney
def _chimney(m, lod):
    cx, cy = CHIMNEY
    z = ground(cx, cy)
    m.box("concrete", (cx, cy, z + .25), (3.0, 3.0, .5), 0, CONC)          # plinth, top at +.50
    sides = 8 if lod else 14
    prof = [(1.55, .3), (1.5, 2.0), (1.28, 9.0), (1.05, 16.0), (.92, 20.5), (1.0, 21.2), (1.02, 21.9)]
    m.revolve("brick", prof, (cx, cy, z), sides, BRICK)
    if not lod:
        m.revolve("brick", [(1.05, 20.2), (1.13, 20.55), (1.05, 20.9)], (cx, cy, z), sides, BRICK_D)  # corbel
    m.revolve("metal_dark", [(.98, 21.85), (.98, 22.1), (.0, 22.12)], (cx, cy, z), sides, DARK)       # dark top


# ------------------------------------------------------------------ worn ground
def _worn(m, cell, sf, lane, bld, lod):
    """gravel where the sheds and the warehouse see foot and cart traffic"""
    clip = lane.buffer(.2).union(bld.buffer(.3))
    rr = rng(cell, "worn")
    paths = []
    # shed A west side -> the warehouse south-east corner
    a = Polygon(D.by_id[SHED_A]["ring"]); w = Polygon(D.by_id[WAREHOUSE]["ring"])
    pa = a.exterior.coords; pw = w.exterior.coords
    ca = (min(p[0] for p in pa), 2964.0); cw = (max(p[0] for p in pw), min(p[1] for p in pw))
    mid = ((ca[0] + cw[0]) / 2 + rr.uniform(-1.5, 1.5), (ca[1] + cw[1]) / 2 + rr.uniform(-1.5, 1.5))
    paths.append(_ribbon(_bezier(ca, mid, cw), 2.2))
    # a worn fan in front of shed A's south door
    paths.append(Point(4274, 2951).buffer(rr.uniform(3.2, 4.0)))
    # shed B south side, where the two sheds meet the path
    paths.append(_ribbon(_bezier((4277, 2974), (4274, 2966), (4272, 2958)), 1.8))
    for g in paths:
        g = g.difference(clip)
        for q in _parts(g, 5):
            m.drape("gravel", q, .08, 2.0 if not lod else 8.0, GRAVEL_TINT)


# ------------------------------------------------------------------ module entry
def build(cell, m, lod):
    _chimney(m, lod)
    _bx, lane, bld, sf = _ctx(cell)
    _worn(m, cell, sf, lane, bld, lod)


def place(cell):
    """the four lamp poles the generic lights skip (they stand on the rail corridor),
    plus skips, bags and a bin where the sheds and the warehouse dump"""
    bx, lane, bld, sf = _ctx(cell)
    rr = rng(cell, "place")
    out = []

    for x, y, h, arms, rot, kind in POLES:
        c = None
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.contains(pt): c = k; break
        if c is None or lane.buffer(.3).contains(pt) or bld.buffer(.4).contains(pt): continue
        z = ground(x, y) + Z.get(c, 0.0)
        if kind == "conc":
            out.append(("lights/lamp_conc", x, y, z, rot, min(max(h / 7.4, .62), 1.3)))
        else:
            nm = "lights/lamp_steel2" if arms >= 2 else "lights/lamp_steel"
            out.append((nm, x, y, z, rot, min(max(h / 7.2, .62), 1.45)))

    # skips and bags: one group at shed A's west wall, one at the warehouse, one by shed B
    groups = []
    for bid, side in ((SHED_A, "w"), (WAREHOUSE, "s"), (SHED_B, "e")):
        ring = D.by_id[bid]["ring"]
        for x, y in _ring_spots(ring, 2.2 if bid != WAREHOUSE else 2.6, 4.0):
            c = _open(sf, lane, bld, x, y)
            if c is None: continue
            if any(math.hypot(x - g[0], y - g[1]) < 8 for g in groups): continue
            groups.append((x, y))
            break
    for x, y in groups:
        ang = rr.uniform(0, 180)
        for i in range(rr.choice((1, 2, 2, 3))):
            xx = x + math.cos(math.radians(ang)) * 1.7 * i; yy = y + math.sin(math.radians(ang)) * 1.7 * i
            c = _open(sf, lane, bld, xx, yy)
            if c is None: continue
            nm = "furniture/container_green" if rr.random() < .2 else "furniture/container"
            out.append((nm, xx, yy, ground(xx, yy) + Z.get(c, 0.0), ang + rr.uniform(-6, 6), 1.0))
        for i in range(rr.choice((1, 2, 3))):
            xx = x + rr.uniform(-1.6, 1.6); yy = y + rr.uniform(-1.6, 1.6)
            c = _open(sf, lane, bld, xx, yy)
            if c is None: continue
            out.append(("furniture/trashbag", xx, yy, ground(xx, yy) + Z.get(c, 0.0), rr.uniform(0, 360), rr.uniform(.8, 1.15)))

    for o in out: yield o