"""Cell c36_12 (Geo Milev north, Sofia): the hand-made details of one sloping quarter.

What the generic modules leave empty, filled here:
  - the memorial wedge where 22-ri septemvri meets Geo Milev: a small paved plaza
    (gravel margin + square slabs) under the "22 Септември 1908" marker;
  - worn paths in the front courtyard of bl.219/221 and GM 14 (people walk from
    the pavement to the stairwell doors, never in a straight mapped line);
  - a small playground on the meadow west of the kindergarten (sandbox with a
    timber edge; slide, swing and climbing frame come as props), a worn link from
    the stair footway to it;
  - clothes lines in the side courtyards (bl.221, GM 17), benches, bins and
    shrub rows where the blocks meet the lawns;
  - a bench, bike rack and bin by the kindergarten gate on Hristo Maksimov.
Sizes in metres, everything follows the terrain (ground(x, y)).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- named sizes (m) ----------------------------------------------------------
PATH_W = 1.4          # worn courtyard path
PATH_DZ = 0.16        # over terrain grass (0.06) and over mapped-area lawns (~0.115)
PATH_COL = "#c2bbb0"
DIRT_W = 1.2
DIRT_COL = "#c7bba0"
PLAZA_L, PLAZA_W = 7.6, 4.4      # memorial plaza, long axis along Geo Milev
PLAZA_ANG = -28.6                # degrees, the boulevard runs this way here
PLAZA_DZ = 0.12
GRAVEL_DZ = 0.09
SANDBOX = (4.6, 3.2)             # length x width, timber edge 0.12 thick, 0.24 high
CL_H = 2.0                       # clothes-line post height
FENCE_PROBE = 0.9

MEMORIAL = (5492.6, 884.0)


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _rot(p, ang_deg):
    a = math.radians(ang_deg); c, s = math.cos(a), math.sin(a)
    return np.array([[p[0] * c - p[1] * s, p[0] * s + p[1] * c]])


def _plaza(cell, m, lod):
    """Gravel margin + slab paving under the memorial, long axis along the boulevard."""
    cx, cy = MEMORIAL
    z = ground(cx, cy)
    for (L, W, dz, mat, col) in ((PLAZA_L + 2.2, PLAZA_W + 2.0, GRAVEL_DZ, "gravel", "#cfc4ab"),
                                 (PLAZA_L, PLAZA_W, PLAZA_DZ, "paving_slab", "#b9b3a7")):
        ring = []
        for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)):
            x, y = _rot((u, v), PLAZA_ANG)[0]
            ring.append((cx + x, cy + y))
        a = sum(ring[i][0] * ring[(i + 1) % 4][1] - ring[(i + 1) % 4][0] * ring[i][1] for i in range(4))
        if a < 0: ring.reverse()
        m.drape(mat, Polygon(ring), dz, 2.0, col)
    # two low kerb stones at the two ends, where people step off
    for s in (-1, 1):
        x, y = _rot((s * (PLAZA_L / 2 + .5), 0), PLAZA_ANG)[0]
        x, y = cx + x, cy + y
        if R.in_lane(x, y, 0.0): continue
        m.box("kerb", (x, y, ground(x, y) + .16), (.5, .18, .32), PLAZA_ANG, "#a9a49a", bottom=False)


def _worn(cell, m, pts, w=PATH_W, dz=PATH_DZ, col=PATH_COL):
    """One worn path: a ribbon of quads that follows the terrain."""
    pts = [p for p in pts]
    # never let it run into a traffic lane
    if any(R.in_lane(x, y, 0.1) for x, y in pts):
        keep = [p for p in pts if not R.in_lane(p[0], p[1], 0.1)]
        if len(keep) < 2: return
        pts = keep
    m.ribbon("paving", pts, w, lambda xs, ys: ground(xs, ys) + dz, color=col)


def _clothes_line(m, p, q, r):
    """Two posts and two slightly sagging wires across a courtyard."""
    p = np.array(p, float); q = np.array(q, float)
    zp, zq = ground(*p), ground(*q)
    for (pt, zz) in ((p, zp), (q, zq)):
        m.tube("wood", [(pt[0], pt[1], zz - .05), (pt[0], pt[1], zz + CL_H)], .045, sides=5,
               color=r.choice(("#8b765e", "#7d8388", "#9a8f7a")))
    mid = (p + q) / 2
    zm = ground(*mid)
    for h in (CL_H - .15, CL_H - .55):
        sag = .06
        m.tube("metal_dark", [(p[0], p[1], zp + h), (mid[0], mid[1], zm + h - sag), (q[0], q[1], zq + h)],
               .009, sides=4, color="#565a5e")


def _sandbox(m, cx, cy, r):
    """Sand pit with a low timber edge."""
    L, W = SANDBOX
    z0 = ground(cx, cy)
    ring = [(cx - L / 2, cy - W / 2), (cx + L / 2, cy - W / 2), (cx + L / 2, cy + W / 2), (cx - L / 2, cy + W / 2)]
    m.drape("sand", Polygon(ring), .13, 1.5, "#d8c9a4")
    t = .14; h = .28
    for (a, b) in zip(ring, ring[1:] + ring[:1]):
        a = np.array(a); b = np.array(b)
        mid = (a + b) / 2
        za, zb = ground(*a), ground(*b)
        zm = ground(*mid)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box("wood", (mid[0], mid[1], zm + h / 2 - .04), (float(np.hypot(*(b - a)) + t), t, h), ang,
              r.choice(("#9a8468", "#8b765e", "#a08a6c")), bottom=False)


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    _plaza(cell, m, lod)
    # worn paths, front courtyard of bl.219 / bl.221 / GM 14 (south of 22-ri septemvri)
    _worn(cell, m, [(5489.5, 881.5), (5486.0, 874.0), (5484.0, 868.5)])          # plaza -> bl.221 door
    _worn(cell, m, [(5495.5, 880.5), (5503.0, 877.0), (5509.0, 873.5), (5513.0, 869.0)])   # plaza -> GM 14
    _worn(cell, m, [(5455.0, 876.0), (5452.0, 869.0), (5450.0, 862.5)])          # 22-ri pavement -> bl.219
    _worn(cell, m, [(5504.0, 858.0), (5508.0, 852.0), (5510.0, 846.0)], DIRT_W, .15, DIRT_COL)  # into the side yard
    # meadow west of the kindergarten: link from the stair footway to the playground
    _worn(cell, m, [(5473.5, 979.0), (5478.0, 977.0), (5482.5, 974.5)], DIRT_W, .15, DIRT_COL)
    _sandbox(m, 5486.5, 969.0, r)
    # clothes lines in the side courtyards
    _clothes_line(m, (5503.0, 852.0), (5509.0, 848.0), r)
    _clothes_line(m, (5549.0, 921.0), (5556.0, 919.0), r)
    _clothes_line(m, (5551.0, 928.0), (5558.0, 926.0), r)
    m.cover(cell)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Benches, bins, playground kit, shrubs; everything checked against lanes and buildings."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.5) for b in D.in_cell("buildings", cell)]
    OK = ("pavement", "yard", "grass", "path_paved", "path_unpaved")
    def ok(x, y):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in OK
    out = []
    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y): return
        s = _surf_at(sf, x, y)
        z = ground(x, y) + (0.13 if s == "pavement" else 0.0)
        out.append((name, x, y, round(z, 2), rot, scale))
    r = rng(cell, "place")
    # ---- playground on the meadow west of the kindergarten
    put("furniture/slide", 5479.0, 976.0, 200)
    put("furniture/swing", 5490.0, 972.0, 160)
    put("furniture/climbing_frame", 5487.5, 979.5, 20)
    put("furniture/bench", 5481.5, 981.0, 205)
    put("furniture/bin_steel", 5483.5, 979.5, 0)
    put("trees/fruit", 5476.0, 984.0, r.uniform(0, 360), 0.95)
    # ---- front courtyard of bl.221 / GM 14 (south strip)
    put("furniture/bench", 5505.0, 866.0, 75)
    put("furniture/bin_steel", 5507.5, 865.0, 0)
    for x in (5501.0, 5507.0, 5513.0, 5519.0):
        put("trees/shrub", x, 861.5, r.uniform(0, 360), r.uniform(.7, 1.0))
    put("trees/shrub_b", 5498.5, 856.0, 0, 1.1)
    # ---- back court of GM 17 (north-east wedge)
    put("furniture/bench", 5552.0, 923.0, 340)
    put("furniture/bin_steel", 5555.0, 925.0, 0)
    for (x, y) in ((5548.0, 930.0), (5560.0, 917.0), (5564.0, 928.0)):
        put("trees/shrub", x, y, r.uniform(0, 360), r.uniform(.7, 1.0))
    # ---- kindergarten gate on Hristo Maksimov
    put("furniture/bike_rack", 5514.0, 977.0, 90)
    put("furniture/bench", 5521.0, 978.0, 90)
    put("furniture/bin_steel", 5524.5, 977.0, 0)
    # ---- memorial wedge: two thujas flanking the plaza, on the grass
    put("trees/thuja", 5488.6, 886.8, 0, 0.72)
    put("trees/thuja", 5496.6, 881.2, 0, 0.66)
    # ---- bench and bin on the grass beside the memorial plaza (the NE pavement
    #      strip is behind the yard wall and would hide them)
    put("furniture/bench", 5497.3, 890.2, 235)
    put("furniture/bin_steel", 5498.6, 890.9, 0)
    return out