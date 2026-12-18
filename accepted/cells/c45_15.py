"""c45_15 - a garden colony on the edge of the neighbourhood.

Village houses line 507-ma street; behind them a second row with back yards and a worn
back path; to the south-east a scatter of garden sheds and small houses with dirt drives
up to 514-ta; the Slatinska canal crosses the west with a gravel towpath along its east
bank; an old railway cuts the south-west corner. What the generic modules leave empty:
the worn dirt of the paths people actually walk, front-garden hedges and wire fences,
clothes lines between the rows, two small fenced vegetable plots, garage aprons,
a couple of cars in the yards and benches on the towpath.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, Point, box as SBox
from ks import D, ground, rng, surfaces, Wall, kit
from ks import roads as R

CELL = "c45_15"
BOX = SBox(7200, 1400, 7400, 1600)

ROAD_507 = LineString([(7308, 1551), (7395, 1567), (7407, 1567), (7415, 1566)])
ROAD_514 = LineString([(7326, 1482), (7367, 1466), (7436, 1440)])

# the canal inside the cell (from the mapped water area) and the towpath along its east bank
WATER = Polygon([(7269.1, 1516.2), (7304.5, 1446.8), (7329.3, 1400.0), (7316.2, 1400.0),
                 (7273.4, 1483.1), (7212.4, 1600.0), (7224.6, 1600.0)])
TOWPATH = LineString([(7226.0, 1600.0), (7272.0, 1518.0), (7308.0, 1448.0), (7332.0, 1400.0)])

# worn dirt paths: back alley between the two house rows, the drives up from the shed
# cluster to 514-ta, and short links between the sheds
PATHS = [
    (LineString([(7300, 1586), (7322, 1587), (7345, 1588), (7368, 1586)]), 1.6),          # back alley
    (LineString([(7352, 1476), (7353, 1492), (7360, 1505), (7372, 1509)]), 2.2),          # drive to 514-ta
    (LineString([(7353, 1492), (7341, 1497), (7330, 1500), (7317, 1506)]), 1.8),          # link west
    (LineString([(7330, 1500), (7326, 1512), (7316, 1519)]), 1.4),                        # link to the west sheds
    (LineString([(7360, 1505), (7374, 1500), (7384, 1494)]), 1.4),                        # link east
    (LineString([(7349, 1476), (7350, 1490), (7350, 1506)]), 2.2),                        # drive by w473892944
    (LineString([(7391, 1478), (7391, 1488)]), 1.8),                                      # drive by w473892869
]

# front gardens of the 507-ma row: hedge and low wire fence 5.5 m north of the road
FRONT_HEDGE = [(7309.0, 7323.0), (7363.0, 7376.0)]          # x-ranges along the street
FRONT_WIRE = [(7325.0, 7334.0), (7347.0, 7361.0)]

# small fenced vegetable plots: (x0, y0, x1, y1); the second sits behind the towpath by the canal
PLOTS = [(7353.5, 1492.5, 7361.5, 1500.5), (7265.0, 1533.0, 7272.0, 1541.0)]

CLOTHES = [((7316.0, 1585.0), (7323.0, 1585.6)), ((7329.0, 1586.4), (7336.0, 1587.0)),
           ((7341.0, 1587.2), (7347.5, 1587.6)), ((7346.0, 1503.5), (7352.0, 1504.5))]


def _clip(g):
    return g.intersection(BOX)


def _avoid(g, sf, mats=("building", "carriageway", "water")):
    for k in mats:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q.buffer(.15))
    return shapely.make_valid(g)


def _wire_fence(m, pts, h=1.05, posts=True):
    """Low farm fence: concrete posts and two thin wires along pts [(x, y), ...]."""
    P = np.asarray(pts, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    if posts:
        s = np.r_[0, np.cumsum(seg)]
        n = max(2, int(s[-1] / 2.6) + 1)
        for a in np.linspace(0, s[-1], n):
            x = float(np.interp(a, s, P[:, 0])); y = float(np.interp(a, s, P[:, 1]))
            m.box("concrete", (x, y, ground(x, y) + h / 2 - .05), (.08, .08, h), 0, "#98938a", bottom=False)
    for zz in (.45, .95):
        for i in range(len(P) - 1):
            x0, y0, x1, y1 = P[i, 0], P[i, 1], P[i + 1, 0], P[i + 1, 1]
            m.tube("rail", [(x0, y0, ground(x0, y0) + zz), (x1, y1, ground(x1, y1) + zz)], .014, 4, "#63666a")


def _front_line(x0, x1, d=5.5):
    """Polyline parallel to 507-ma at distance d to the north, between x0 and x1."""
    ln = ROAD_507; pts = []
    for x in np.arange(x0, x1 + .01, 1.5):
        u = ln.project(Point(min(max(x, ln.bounds[0]), ln.bounds[2]), 1560))
        p = np.array(ln.interpolate(u).coords[0])
        a = np.array(ln.interpolate(min(ln.length, u + .5)).coords[0]); b = np.array(ln.interpolate(max(0., u - .5)).coords[0])
        t = a - b; t /= (np.hypot(*t) + 1e-9)
        n = np.array([-t[1], t[0]])                       # left of the travel direction = north here
        if n[1] < 0: n = -n
        pts.append(tuple(p + n * d))
    return pts


def _clothes_line(m, a, b):
    """Two wooden posts and a sagging line with a sheet or two hanging."""
    r = rng(round(a[0]), round(a[1]), "line")
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    za, zb = ground(ax, ay), ground(bx, by)
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.box("wood", (x, y, z + .9), (.07, .07, 1.8), 0, r.choice(["#8a7a68", "#7a6a56", "#94897b"]), bottom=False)
    t = np.linspace(0, 1, 5)
    pts = [(ax + (bx - ax) * s, ay + (by - ay) * s, za + (zb - za) * s + 1.72 - .18 * math.sin(math.pi * s)) for s in t]
    m.tube("rail", pts, .011, 4, "#8f8c86")
    L = math.hypot(bx - ax, by - ay); u = np.array([(bx - ax) / L, (by - ay) / L]); nv = np.array([-u[1], u[0]])
    col = r.choice(["#ccd2d4", "#d6d0c2", "#c2ccd2", "#dcd8cc", "#b8c4cc"])
    for _ in range(2 if r.random() < .45 else 1):        # a sheet or two, folded along the middle so it hangs like cloth
        s0 = r.uniform(.2, .62); w = r.uniform(.75, 1.15); drop = r.uniform(.62, .85)
        p0 = np.array([ax, ay]) + u * (s0 * L); p1 = p0 + u * w; pm = (p0 + p1) / 2 + nv * r.uniform(.05, .12)
        zt = za + (zb - za) * s0 + 1.7; zm = zt - drop * .92; z1 = zt - drop
        for q0, q1, zq in ((p0, pm, zm), (pm, p1, zm)):
            m.quad("fabric", (*q0, zt - .03), (*q1, zq), (*q1, z1 - r.uniform(0, .06)), (*q0, z1), col)


def build(cell, m, lod):
    sf = surfaces(cell)
    far = lod > 0
    # ---- gravel towpath along the canal's east bank
    tp = _clip(TOWPATH.buffer(1.2, cap_style=2).difference(WATER.buffer(.3)))
    if not tp.is_empty:
        m.drape("gravel", tp, .10, 1 if not far else 8)
    # ---- worn dirt paths
    for ln, w in PATHS:
        g = _clip(ln.buffer(w / 2, cap_style=2, join_style=2))
        g = _avoid(g, sf)
        if not g.is_empty:
            m.drape("soil", g, .075, 1 if not far else 8, "#9c8d76" if not far else None)
    # ---- front gardens of the 507-ma row
    for x0, x1 in FRONT_HEDGE:
        pts = _front_line(x0, x1, 5.6)
        if far:
            kit.hedge(m, pts, [ground(x, y) for x, y in pts], .95, lod, rng(x0, x1, "hedge"), half=.3)
        else:
            kit.hedge(m, pts, [ground(x, y) for x, y in pts], .95, 0, rng(x0, x1, "hedge"), half=.3)
    if not far:
        for x0, x1 in FRONT_WIRE:
            pts = _front_line(x0, x1, 5.6)
            _wire_fence(m, pts, h=1.0)
    # ---- garage aprons in front of the two long garage rows
    if not far:
        for (cx, cy, ln, d) in ((7386, 1480, 26., 1), (7380, 1403, 16., 1)):
            g = _clip(SBox(cx - ln / 2, cy + 2.2, cx + ln / 2, cy + 6.5).difference(sf.get("building") or SBox(0, 0, 0, 0)))
            m.drape("gravel", g, .075, 2)
    # ---- vegetable plots: wire fence + dug soil
    for i, (x0, y0, x1, y1) in enumerate(PLOTS):
        r = rng(x0, y0, "plot")
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0 + .8)]     # gap at the west end = gate
        if not far:
            _wire_fence(m, ring, h=r.uniform(.85, 1.0))
        g = _clip(SBox(x0 + .3, y0 + .3, x1 - .3, y1 - .3))
        m.drape("soil", g, .085, 1 if not far else 8, "#7d6a52")
        if not far and r.random() < .8:                                    # a few rows of low plants
            for yy in np.arange(y0 + .9, y1 - .5, 1.0):
                m.box("leaf", ((x0 + x1) / 2, yy, ground((x0 + x1) / 2, yy) + .22), (x1 - x0 - 1.2, .45, .22), 0, "#556640", bottom=False)
    # ---- clothes lines in the back yards
    if not far:
        for a, b in CLOTHES:
            _clothes_line(m, a, b)


def place(cell):
    sf = surfaces(cell)
    g = ground
    # cars parked in the yards, as people do here - never in a lane
    for name, x, y, rot in (("vehicles/hatch", 7351, 1487, 95), ("vehicles/wagon", 7326, 1585, 4),
                            ("vehicles/compact", 7386, 1474, 2), ("vehicles/punto", 7303, 1561, 12),
                            ("vehicles/suzuki", 7359, 1502, 130)):
        if R.in_lane(x, y, 1.2):
            q = R.push_out(x, y, 1.0)
            if q is None: continue
            x, y = q
        bld = sf.get("building")
        if bld is not None and bld.contains(Point(x, y)): continue
        yield name, x, y, g(x, y) + .02, rot, 1.0
    # two benches on the towpath, facing the water
    for (x, y, rot) in ((7288, 1484, 145), (7311, 1441, 150)):
        if not R.in_lane(x, y, .5):
            yield "furniture/bench_iron", x, y, g(x, y) + .10, rot, 1.0
    # a pair of waste containers at the west end of 507-ma, on the pavement
    x, y = 7310.5, 1556.5
    if not R.in_lane(x, y, .8):
        for i, nm in enumerate(("furniture/container", "furniture/container_green")):
            yield nm, x + 1.7 * i, y + .3 * i, g(x, y) + .13, 10.0, 1.0