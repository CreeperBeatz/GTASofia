"""c49_15 - Hristo Botev NW, the village-edge plots between Iztochna tangenta and Ivan Nedelkov Shablin.
One-storey houses of the 1957-85 village era on big grass plots, a car-repair and a vehicle-inspection
workshop on Shablin, sheds and garages. The generic ground gives grass, pavements and two dirt tracks;
what is missing is the wear of daily life: worn paths from the gates to the pavements, concrete
driveways to the sheds, wire-yard fences, a clothes line, a transformer hut, the auto-service yard
(canopy, tyres, drums, АВТОСЕРВИЗ sign) and a bench or two under the trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box, Polygon
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c49_15"
X0, Y0, X1, Y1 = 8000.0, 1400.0, 8200.0, 1600.0
CACHE = {}


# ---------------------------------------------------------------- shared shapes
def _lanes():
    """drivable road ribbons near the cell (carriageway + kerb, what cars drive on)"""
    if "lanes" not in CACHE:
        g = [R.line(r).buffer(r["width"] / 2, cap_style=2) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(box(X0 - 60, Y0 - 60, X1 + 60, Y1 + 60))]
        CACHE["lanes"] = shapely.union_all(g) if g else Polygon()
    return CACHE["lanes"]


def _blds():
    if "blds" not in CACHE:
        g = [b.poly() for b in D.buildings if b.poly().intersects(box(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30))]
        CACHE["blds"] = shapely.union_all(g) if g else Polygon()
    return CACHE["blds"]


def _in(x, y):
    return X0 + 1 < x < X1 - 1 and Y0 + 1 < y < Y1 - 1


def _free(g, lane_gap=.3, bld_gap=.25):
    """clip a shape out of the traffic and off the building footprints"""
    g = g.difference(_lanes().buffer(lane_gap)).difference(_blds().buffer(bld_gap))
    return g.intersection(box(X0, Y0, X1, Y1))


def _path(m, pts, w, dz=.09, mat="gravel", color="#d8d4cc"):
    """worn footpath: a soft ribbon laid just above the grass"""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    g = _free(g)
    if g.is_empty: return
    m.drape(mat, g, dz, 4, color)


def _drive(m, a, b, w=3.0):
    """concrete driveway from a building towards the street, stopping at the road edge"""
    g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(_blds().buffer(.2)).intersection(box(X0, Y0, X1, Y1))
    if g.is_empty: return
    m.drape("concrete", g, .15, 4, "#b7b3aa")


# ---------------------------------------------------------------- small builders
def _post(m, x, y, h, s=.07, mat="concrete", color="#a5a199"):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2), (s, s, h), 0, color)


def _wire_fence(m, p, q, h=1.05, step=2.6, wires=(.4, .72, 1.0)):
    """concrete posts + stretched wire: the usual yard fence of the village plots"""
    p = np.asarray(p, float); q = np.asarray(q, float)
    L = float(np.hypot(*(q - p)))
    if L < 1.2: return
    n = max(2, int(L / step) + 1)
    for i in range(n):
        t = i / (n - 1); x, y = p + (q - p) * t
        if _in(x, y) and not R.in_lane(x, y, .4): _post(m, x, y, h)
    for wh in wires:
        pts = []
        for i in range(9):
            t = i / 8; x, y = p + (q - p) * t
            pts.append((x, y, ground(x, y) + wh))
        m.tube("rail", pts, .012, 4, "#70747a")


def _tyre(m, x, y, z, r=.34, color="#2b2d2f"):
    pts = [(x + r * math.cos(t), y + r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)]
    m.tube("rubber", pts, .10, 5, color)


def _tyre_stack(m, x, y, n=3, r=None):
    r = r or rng(x, y, "tyre")
    z = ground(x, y)
    for i in range(n):
        _tyre(m, x + r.uniform(-.02, .02), y + r.uniform(-.02, .02), z + .1 + i * .19, color="#2b2d2f" if i % 2 == 0 else "#33352f")


def _drum(m, x, y, color):
    z = ground(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + .85)], .29, 10, color)
    m.tube("metal_dark", [(x, y, z + .85), (x, y, z + .88)], .30, 10, "#5a5e60")


def _transformer(m, x, y):
    """the grey-green concrete hut with the little door and a warning plate"""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .95), (1.5, 1.0, 1.9), 12, "#9aa096")
    m.box("concrete", (x, y, z + 1.93), (1.6, 1.1, .08), 12, "#8b9187")
    m.quad("metal_dark", (x - .35, y - .505, z + .15), (x + .35, y - .505, z + .15),
           (x + .35, y - .505, z + 1.55), (x - .35, y - .505, z + 1.55), "#6e7469")
    m.quad("flat", (x + .42, y - .51, z + 1.15), (x + .72, y - .51, z + 1.15),
           (x + .72, y - .51, z + 1.45), (x + .42, y - .51, z + 1.45), color="#d8c23a")


def _clothesline(m, a, b):
    """two poles, a sagging line and a couple of cloths"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = ground(*a), ground(*b)
    m.tube("metal", [(a[0], a[1], za), (a[0], a[1], za + 2.0)], .03, 5, "#8a8f92")
    m.tube("metal", [(b[0], b[1], zb), (b[0], b[1], zb + 2.0)], .03, 5, "#8a8f92")
    mid = (a + b) / 2
    m.tube("rail", [(a[0], a[1], za + 1.95), (mid[0], mid[1], (za + zb) / 2 + 1.8), (b[0], b[1], zb + 1.95)], .014, 4, "#54585c")
    r = rng(a[0], a[1], "cloth")
    for i, col in enumerate(("#a55748", "#5a6f85", "#d8d4c6")):
        if r.random() < .3: continue
        t = .3 + .4 * i / 2
        x, y = a + (b - a) * t
        z = (za + zb) / 2 + 1.82
        m.quad("fabric", (x - .36, y, z), (x + .36, y, z), (x + .33, y + .02, z - .78), (x - .33, y + .02, z - .78), col)


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod > 0:
        return                                     # far away the village reads as grass and roofs
    r = rng(cell, "yard")

    # ---- worn paths: gates to pavements, the track between the houses
    _path(m, [(8108, 1564.0), (8110, 1554), (8114, 1550), (8120.6, 1548.6)], 1.2)          # Shablin -> 1508 gate
    _path(m, [(8114, 1550), (8126, 1549), (8136, 1546), (8146, 1542), (8155, 1540), (8166.5, 1535.3)], 1.0)   # along the houses east
    _path(m, [(8067.5, 1563.6), (8069, 1558), (8070, 1552), (8068, 1546)], 1.2)                             # auto-service yard loop
    _path(m, [(8091.5, 1484.3), (8089.5, 1488.3)], 1.2)                                                     # tangenta -> 1511
    _path(m, [(8032, 1406.6), (8032.5, 1411), (8034, 1418), (8038, 1424), (8040, 1428)], 1.1)               # 530-ta -> old houses
    _path(m, [(8034, 1418), (8028, 1424), (8027, 1428)], .9)

    # ---- concrete driveways to the sheds and the workshop
    _drive(m, (8067.3, 1563.0), (8067.6, 1571.2), 3.4)      # auto-service gate
    _drive(m, (8127.0, 1577.3), (8128, 1567.6), 3.0)        # shed north of Shablin
    _drive(m, (8174, 1548.2), (8174, 1552.8), 3.0)          # shed 1512
    _drive(m, (8197, 1543.4), (8197, 1549.4), 3.0)          # m2819721540

    # ---- yard fences, wire on concrete posts, with a gate where the path lands
    _wire_fence(m, (8115.5, 1547.5), (8119.6, 1547.9), 1.0)
    _wire_fence(m, (8121.6, 1548.0), (8125.5, 1548.2), 1.0)
    _wire_fence(m, (8115.5, 1547.5), (8115.3, 1540.0), 1.0)
    _wire_fence(m, (8125.5, 1548.2), (8125.7, 1540.5), 1.0)
    _wire_fence(m, (8164.5, 1527.5), (8164.7, 1534.0), 1.0)
    _wire_fence(m, (8164.7, 1536.6), (8164.9, 1543.5), 1.0)
    _wire_fence(m, (8150.5, 1545.0), (8164.5, 1544.6), .95)

    # ---- the auto-service yard: canopy, tyres, drums, sign on the wall
    _autoservice(m)

    # ---- transformer huts at the edge of two clusters
    _transformer(m, 8060.0, 1436.0)
    _transformer(m, 8084.0, 1492.0)

    # ---- clothes lines in the open yards
    _clothesline(m, (8020.0, 1418.0), (8025.0, 1417.2))
    _clothesline(m, (8102.5, 1505.5), (8106.5, 1503.5))

    # ---- a few tyre stacks by the sheds (planters and hammer marks)
    _tyre_stack(m, 8134.0, 1578.0, 3)
    _tyre_stack(m, 8183.0, 1546.5, 2)


def _autoservice(m):
    """workshop of w178279042 (shop=car_repair): steel canopy, a sign, tyres, drums"""
    b = D.by_id["w178279042"]
    p = np.asarray(b["ring"][0], float)          # (8062.0, 1563.5)
    q = np.asarray(b["ring"][3], float)          # (8072.7, 1561.6)
    d = (q - p) / np.linalg.norm(q - p)
    n = np.array([d[1], -d[0]])                  # outward (0.17, 0.98)
    if n[1] < 0: n = -n
    ang = math.degrees(math.atan2(d[1], d[0]))
    L = float(np.hypot(*(q - p)))
    P = lambda u, v, z: (p[0] + d[0] * u + n[0] * v, p[1] + d[1] * u + n[1] * v, z)
    zg = b.zg
    # canopy: four posts and a pale metal deck, 2.9 m high
    for u, v in ((1.0, .5), (7.0, .5), (1.0, 2.5), (7.0, 2.5)):
        x, y, _ = P(u, v, 0)
        m.tube("metal_dark", [(x, y, ground(x, y)), (x, y, zg + 2.9)], .065, 6, "#4c5053")
    cx, cy, _ = P(4.0, 1.5, 0)
    m.box("metal", (cx, cy, zg + 2.96), (6.6, 2.4, .12), ang, "#a7abac")
    # АВТОСЕРВИЗ sign on the canopy fascia, facing the street (outward normal, no mirroring)
    from signs import sign_uv
    uv = sign_uv("shop=car_repair")
    su0, su1 = 2.4, 5.6                     # along the wall
    sv = 2.74                               # just in front of the fascia edge (v 0.3..2.7)
    # the street is to the north: the camera faces south, so wall-u (east) reads right-to-left;
    # corner order below keeps the outward normal AND puts the atlas left on the viewer's left
    a = P(su1, sv, zg + 2.41); bb = P(su0, sv, zg + 2.41)
    c = P(su0, sv, zg + 3.11); dd = P(su1, sv, zg + 3.11)
    m.quad("sign", a, bb, c, dd, uv=uv)
    # tyres and drums at the sides of the canopy
    _tyre_stack(m, *P(8.6, 1.4, 0)[:2], 4)
    _drum(m, *P(-.9, 1.1, 0)[:2], "#7c4a35")
    _drum(m, *P(-.9, 1.9, 0)[:2], "#41586b")


def place(cell):
    """furniture and cars the map data does not carry: benches under the trees, bins by the
    path, the waste containers where the track meets the pavement, cars in the workshop yard"""
    g = ground
    yield "furniture/bench", 8112.8, 1552.5, g(8112.8, 1552.5) + .02, 210, 1.0
    yield "furniture/bench_iron", 8127.5, 1532.5, g(8127.5, 1532.5) + .02, 140, 1.0
    yield "furniture/picnic_table", 8125.5, 1530.5, g(8125.5, 1530.5) + .02, 20, 1.0
    yield "furniture/bin_steel", 8108.3, 1553.5, g(8108.3, 1553.5) + .02, 30, 1.0
    yield "furniture/container", 8099.0, 1563.0, g(8099, 1563) + .13, -9, 1.0
    yield "furniture/container_green", 8100.9, 1563.5, g(8100.9, 1563.5) + .13, -9, 1.0
    yield "furniture/bollard", 8062.6, 1566.6, g(8062.6, 1566.6) + .02, 0, 1.0
    yield "furniture/bollard", 8072.4, 1565.4, g(8072.4, 1565.4) + .02, 0, 1.0
    yield "vehicles/hatch", 8066.0, 1544.0, g(8066, 1544), 90, 1.0
    yield "vehicles/compact", 8119.0, 1537.0, g(8119, 1537), 70, 1.0