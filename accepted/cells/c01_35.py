"""c01_35 - Moderno Predgradie, north-west quarter (Krasno Selo, Sofia).

Low brick houses with small garden yards, four rows of garages along the
service roads, a primary school with a paved court on its south side, a
small asphalt playground in the north-east and a wooded corner in the
north-west where residents have worn dirt shortcuts through the grass.

Details added on top of the map data (build): worn footpaths, the
playground fence with its gate, three clotheslines in the garden yards
and the school entrance apron with flagpole and flag.  Standing objects
(place): park and playground benches, a bin by the playground gate,
dumpsters with trash bags, the school bike rack and notice board, and
cars parked in the garage yards.
"""

import math

import numpy as np
from shapely.geometry import Point, Polygon

from ks import D, ground, rng
from ks import roads as R

CELL = "c01_35"

# ---------------------------------------------------------------- constants

# worn dirt footpaths through the wooded park corner (start at the pavement)
PATH_A = [(-1546.0, 5561.0), (-1558.0, 5567.0), (-1570.0, 5562.0), (-1580.0, 5550.0), (-1586.0, 5538.0)]
PATH_B = [(-1558.0, 5567.0), (-1568.0, 5575.0), (-1578.0, 5580.0)]
PATH_W = 1.3                       # worn strip width, m
PATH_DZ = 0.07                     # above the terrain
PATH_COL_A = "#b0a48c"
PATH_COL_B = "#b8ac94"

# playground (asphalt, north-east): fence along its two south edges
PG_P2 = (-1455.07, 5589.37)
PG_P3 = (-1465.75, 5573.51)
PG_P4 = (-1477.81, 5583.65)
FENCE_H = 2.0                      # post height, m
FENCE_STEP = 2.3                   # post spacing, m
GATE_U0, GATE_U1 = 7.6, 10.4       # gate gap along P2->P3, metres from P2
RAIL_HS = (0.30, 1.10, 1.90)       # rail heights, m
FENCE_COL = "#5d6b62"              # dusty green metal
GATE_OPEN_DEG = 38.0               # gate leaf swung open

# clotheslines: (end a, end b); guarded against lanes and buildings
CLOTHESLINES = [
    ((-1587.0, 5406.0), (-1584.2, 5408.8)),
    ((-1563.0, 5586.0), (-1559.0, 5586.0)),
    ((-1557.2, 5477.9), (-1553.0, 5476.7)),
]
CL_POST_H = 1.55
CL_SAG = 0.22
CL_SHEET_COLS = ["#c9c2b2", "#aab6bd", "#d6cfc0", "#9fb0a8", "#c2a89e", "#b9c4cf", "#cbb9a8"]

# school entrance: w166920429, main edge i = 7, porch at its middle
SCH_MID = np.array([-1450.385, 5450.17])
SCH_U = np.array([-0.84232, 0.53898])       # facade direction
SCH_N = np.array([0.53898, 0.84232])        # outward normal
APRON_U, APRON_N0, APRON_N1 = 6.5, 0.15, 4.6
FLAG_U = -7.0
FLAG_H = 8.8
FLAG_LEN = 1.55
FLAG_BANDS = [("#e9e7e0", 0.00, 0.55), ("#2c7a52", 0.55, 1.10), ("#b23a30", 1.10, 1.65)]
SCH_BENCH_ROTL = math.degrees(math.atan2(SCH_N[1], SCH_N[0]))     # 57.4 deg

# standing objects: (prop, x, y, dz, rot_deg)
BENCHES = [                                            # park, under the trees
    ("furniture/bench_iron", -1563.8, 5566.2, 0.06, 200.0),
    ("furniture/bench_iron", -1584.2, 5549.3, 0.06, 275.0),
    ("furniture/bench_iron", -1570.0, 5576.5, 0.06, 320.0),
    ("furniture/bench_iron", -1476.0, 5589.0, 0.06, 215.0),    # playground
    ("furniture/bench_iron", *(SCH_MID + SCH_N * 2.0 + SCH_U * 3.5), 0.06, SCH_BENCH_ROTL),   # school
    ("furniture/bench_iron", *(SCH_MID + SCH_N * 2.0 - SCH_U * 3.5), 0.06, SCH_BENCH_ROTL),
]
STANDS = [                                            # (prop, x, y, dz, rot)
    ("furniture/bin_steel", -1459.3, 5579.5, 0.06, 130.0),     # by the playground gate
    ("furniture/container", -1578.5, 5436.0, 0.02, 15.0),      # dumpster pair, yard
    ("furniture/container_green", -1576.8, 5436.8, 0.02, -10.0),
    ("furniture/trashbag", -1577.9, 5435.2, 0.02, 0.0),
    ("furniture/trashbag", -1576.2, 5437.9, 0.02, 40.0),
    ("furniture/bin_steel", -1420.0, 5517.0, 0.06, 250.0),     # east garages
    ("furniture/bike_rack", *(SCH_MID + SCH_N * 1.6 + SCH_U * 8.0), 0.06, 147.3),
    ("furniture/info_board", *(SCH_MID + SCH_N * 1.6 - SCH_U * 11.0), 0.06, SCH_BENCH_ROTL),
]

# cars parked in the garage yards: (vehicle, x, y, garage-centroid for facing)
CARS = [
    ("vehicles/vaz", -1587.0, 5428.0, (-1581.0, 5425.5)),
    ("vehicles/logan", -1574.0, 5423.0, (-1581.0, 5425.5)),
    ("vehicles/punto", -1588.0, 5493.0, (-1592.5, 5495.0)),
    ("vehicles/compact", -1415.0, 5520.0, (-1411.5, 5527.0)),
    ("vehicles/hatch", -1431.0, 5536.0, (-1423.5, 5533.5)),
]

# ---------------------------------------------------------------- helpers

_bpolys = []


def _buildings():
    """cached building polygons of the region"""
    if not _bpolys:
        _bpolys.extend(b.poly() for b in D.buildings)
    return _bpolys


def _rect(x, y, rot, hl, hw):
    """rotated rectangle footprint of a parked object"""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(x + ca * u - sa * v, y + sa * u + ca * v)
                    for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))])


def _clear(g):
    """True where a footprint stands out of the traffic lanes and any building"""
    if R.in_lane(g.centroid.x, g.centroid.y, .3):
        return False
    for part in getattr(g, "geoms", [g]):
        if any(R.in_lane(px, py, .3) for px, py in part.exterior.coords):
            return False
    return not any(p.intersects(g) for p in _buildings())


def _ccw(ring):
    """counter-clockwise ring"""
    a = np.asarray(ring, float)
    d1 = a[1] - a[0]; d2 = a[2] - a[0]
    if d1[0] * d2[1] - d1[1] * d2[0] < 0:
        return list(reversed(ring))
    return ring


# ---------------------------------------------------------------- build

def build(cell, m, lod):
    if lod != 0:
        return                                        # far views: nothing extra
    _paths(m)
    _playground_fence(m)
    _clotheslines(m)
    _school_entrance(m)


def _paths(m):
    """worn dirt shortcuts through the park grass, pressed down by feet"""
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    m.ribbon("gravel", PATH_A, PATH_W, z, PATH_COL_A)
    m.ribbon("gravel", PATH_B, PATH_W * .92, z, PATH_COL_B)
    # trodden centre, a little darker and higher than the flanks
    z2 = lambda xs, ys: ground(xs, ys) + PATH_DZ + .03
    m.ribbon("soil", PATH_A, PATH_W * .5, z2, "#a29377")
    m.ribbon("soil", PATH_B, PATH_W * .46, z2, "#a89a7e")


def _playground_fence(m):
    """metal fence along the two south edges of the playground, one open gate"""
    runs = [(PG_P2, PG_P3, (GATE_U0, GATE_U1)), (PG_P3, PG_P4, None)]
    posts = {}                                        # dedupe the shared P3 corner
    for a, b, gap in runs:
        a = np.asarray(a, float); b = np.asarray(b, float)
        d = b - a; L = float(np.hypot(*d)); u = d / L
        us = np.arange(0.0, L + .01, FENCE_STEP)
        if us[-1] < L - .3:
            us = np.r_[us, L]
        for s in us:
            if gap and gap[0] - .15 < s < gap[1] + .15:
                continue
            p = a + u * s
            posts[(round(p[0], 2), round(p[1], 2))] = (p[0], p[1])
        if gap:                                       # gate posts at the gap ends
            for s in gap:
                p = a + u * s
                posts[(round(p[0], 2), round(p[1], 2))] = (p[0], p[1], True)
    for key, v in posts.items():
        gate = len(v) > 2
        x, y = v[0], v[1]
        gz = float(ground(x, y))
        m.tube("metal", [(x, y, gz - .05), (x, y, gz + FENCE_H + (.05 if gate else 0.0))],
               .055 if gate else .045, 6, FENCE_COL)
    # rails, split around the gate gap
    for a, b, gap in runs:
        a = np.asarray(a, float); b = np.asarray(b, float)
        d = b - a; L = float(np.hypot(*d)); u = d / L
        spans = [(0.0, L)] if not gap else [(0.0, gap[0]), (gap[1], L)]
        for s0, s1 in spans:
            if s1 - s0 < .3:
                continue
            for h in RAIL_HS:
                p0 = a + u * s0; p1 = a + u * s1
                m.tube("metal", [(p0[0], p0[1], float(ground(*p0)) + h),
                                 (p1[0], p1[1], float(ground(*p1)) + h)],
                       .024, 6, FENCE_COL)
    # the gate leaf, swung open towards the street
    a = np.asarray(PG_P2, float); b = np.asarray(PG_P3, float)
    d = b - a; L = float(np.hypot(*d)); u = d / L
    out = np.array([u[1], -u[0]])                     # east of the edge: outward
    if out.dot(np.array([-1.0, 0.0])) < 0:
        out = -out
    t = math.radians(GATE_OPEN_DEG)
    leaf = u * math.cos(t) + out * math.sin(t)        # open leaf direction
    h0 = a + u * GATE_U0
    h1 = h0 + leaf * (GATE_U1 - GATE_U0)
    gz0 = float(ground(*h0)); gz1 = float(ground(*h1))
    for h in (0.35, 1.80):
        m.tube("metal", [(h0[0], h0[1], gz0 + h), (h1[0], h1[1], gz1 + h)], .024, 6, FENCE_COL)
    for p, gz in ((h0, gz0), (h1, gz1)):
        m.tube("metal", [(p[0], p[1], gz + .35), (p[0], p[1], gz + 1.80)], .024, 6, FENCE_COL)


def _clotheslines(m):
    """wooden poles, a sagging wire and a few sheets of laundry in the yards"""
    for i, (pa, pb) in enumerate(CLOTHESLINES):
        if not _clear(Point(*pa).buffer(.6).union(Point(*pb).buffer(.6))):
            continue
        r = rng(CELL, "cl", i)
        a = np.asarray(pa, float); b = np.asarray(pb, float)
        za, zb = float(ground(*a)), float(ground(*b))
        for p, gz in ((a, za), (b, zb)):
            m.tube("wood", [(p[0], p[1], gz - .05), (p[0], p[1], gz + CL_POST_H)], .05, 6, "#8a6f52")
        top_a = np.array([a[0], a[1], za + CL_POST_H])
        top_b = np.array([b[0], b[1], zb + CL_POST_H])
        ts = np.linspace(0.0, 1.0, 5)
        wire = [tuple(top_a + (top_b - top_a) * t - np.array([0, 0, CL_SAG * 4 * t * (1 - t)])) for t in ts]
        m.tube("metal", wire, .012, 5, "#6a6a68")
        # sheets of laundry hanging from the wire
        d = b - a; L = float(np.hypot(*d)); u = d / L
        perp = np.array([u[1], -u[0]]) * .07          # hang clear of the wire
        n = r.randint(2, 4)
        for k in range(n):
            t = (k + .5) / n + r.uniform(-.06, .06)
            t = min(max(t, .12), .88)
            w = r.uniform(.85, 1.30)
            drop = r.uniform(.70, 1.05)
            c = top_a + (top_b - top_a) * t - np.array([0, 0, CL_SAG * 4 * t * (1 - t)])
            p0 = np.array([c[0], c[1], c[2]])
            p1 = p0 + np.array([u[0], u[1], 0]) * w
            q0 = np.array([p0[0] + perp[0], p0[1] + perp[1], p0[2] - drop])
            q1 = np.array([p1[0] + perp[0], p1[1] + perp[1], p1[2] - drop * r.uniform(.88, 1.0)])
            m.quad("fabric", q0, q1, p1, p0, color=r.choice(CL_SHEET_COLS))


def _school_entrance(m):
    """paved apron in front of the porch, flagpole with the tricolour"""
    u, n = SCH_U, SCH_N
    ring = [SCH_MID - u * APRON_U + n * APRON_N0, SCH_MID + u * APRON_U + n * APRON_N0,
            SCH_MID + u * APRON_U + n * APRON_N1, SCH_MID - u * APRON_U + n * APRON_N1]
    m.drape("paving_slab", Polygon(_ccw([(p[0], p[1]) for p in ring])), .13, 4.0, "#b5b1a6")
    # flagpole
    fp = SCH_MID + n * 2.2 + u * FLAG_U
    gz = float(ground(*fp))
    m.tube("metal", [(fp[0], fp[1], gz - .05), (fp[0], fp[1], gz + FLAG_H)], .05, 8, "#9a9c9e")
    # flag at the top, three bands, hanging slightly along the facade
    fd = n + u * .4
    fd = fd / np.hypot(*fd)
    top = np.array([fp[0], fp[1], gz + FLAG_H - .10])
    for col, z0, z1 in FLAG_BANDS:
        a0 = top + np.array([fd[0] * .06, fd[1] * .06, -z0])
        a1 = top + np.array([fd[0] * FLAG_LEN, fd[1] * FLAG_LEN, -z0 - .10])
        b0 = top + np.array([fd[0] * .06, fd[1] * .06, -z1])
        b1 = top + np.array([fd[0] * FLAG_LEN, fd[1] * FLAG_LEN, -z1 - .10])
        m.quad("fabric", a0, a1, b1, b0, color=col)


# ---------------------------------------------------------------- place

def place(cell):
    """standing objects; skipped where a lane or a building is in the way"""
    for name, x, y, dz, rot in BENCHES + STANDS:
        x, y = float(x), float(y)
        if not _clear(Point(x, y).buffer(.55)):
            continue
        yield name, x, y, float(ground(x, y)) + dz, rot, 1.0
    for name, x, y, gc in CARS:
        rot = math.degrees(math.atan2(gc[1] - y, gc[0] - x))
        if not _clear(_rect(x, y, rot, 2.15, .95)):
            continue
        yield name, x, y, float(ground(x, y)), rot, 1.0