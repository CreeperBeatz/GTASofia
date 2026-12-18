"""c39_14 - Geo Milev North: courtyards, kindergarten playground, garage gardens.

What the generic modules leave empty here:
- worn dirt paths across the block courtyards (people's own shortcuts),
- a sand playground by DG 55 "Veselina" on the grass west of the building,
- a fenced vegetable garden + clothes lines by the garage rows,
- benches under the trees and near the bus stop.
lod 0 only; lod 1 gets nothing (seen from far the details vanish)."""
import math
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_HW = 0.8          # half width of a worn path
PATH_DZ = 0.075        # just over the grass surface (0.06)
FENCE_H = 1.05         # garden wire fence height
POST_STEP = 2.4        # fence post spacing
CLOTH_H = 1.9          # clothes line height
POST_W = 0.07          # wooden post section
WIRE_R = 0.012

# worn paths: polyline -> buffer, clipped to yard+grass so they never cross a road
PATHS = [
    ([(6019, 1326), (6028, 1330), (6036, 1331)], PATH_HW),        # west garden -> playground
    ([(6050, 1258), (6060, 1264), (6071, 1268)], PATH_HW),        # court between Minchev 38B and SV 10
    ([(6094, 1240), (6102, 1246), (6110, 1250)], PATH_HW),        # court Popova shapka 47/49
    ([(6079, 1299), (6086, 1301), (6093, 1300)], PATH_HW),        # south of bl. 225, past the garage
    ([(6153, 1306), (6161, 1310), (6169, 1313)], PATH_HW),        # court east of bl. 225
    ([(6085, 1388), (6093, 1390), (6101, 1392)], PATH_HW),        # south end, Kaymakchalan 81/83
    ([(6117, 1392), (6125, 1394), (6133, 1396)], PATH_HW),
    ([(6076, 1272), (6066, 1268), (6057, 1265)], PATH_HW * 0.8),  # bus stop -> Minchev court
]

# fenced kitchen garden by the garages: ring, gate edge index, beds inside
GARDEN = {
    "ring": [(6079.5, 1298.5), (6088.5, 1299.5), (6087.5, 1305.5), (6078.5, 1304.5)],
    "gate": 3,
    "beds": [((6081.0, 1300.5), (6086.5, 1301.6)), ((6080.6, 1303.0), (6086.0, 1304.1))],
}

# clothes lines between the two arms of the garage row
LINES = [((6088.5, 1332.0), (6093.5, 1336.5)), ((6089.5, 1330.5), (6094.5, 1335.0))]

# props: module/name, x, y, rot_deg   (z comes from the ground below)
ITEMS = [
    # playground west of the kindergarten
    ("furniture/slide", 6034.5, 1329.5, 150),
    ("furniture/swing", 6038.5, 1332.0, 200),
    ("furniture/climbing_frame", 6033.5, 1333.0, 20),
    ("furniture/bench", 6030.5, 1327.0, 300),
    # benches under trees and by the stop
    ("furniture/bench_iron", 6076.5, 1271.0, 120),        # bus stop, Stoyv Voyvoda
    ("furniture/bench", 6041.5, 1352.5, 20),              # under the big tree
    ("furniture/bench_iron", 6026.0, 1349.0, 310),
    ("furniture/picnic_table", 6023.0, 1355.5, 15),
    ("furniture/bench", 6084.5, 1383.5, 250),             # Kaymakchalan pavement
    ("furniture/bench", 6090.5, 1388.5, 260),
    ("furniture/bench_iron", 6124.0, 1394.0, 90),         # south court
    ("furniture/bench", 6088.0, 1302.0, 350),             # by the garage garden gate
    ("furniture/bench_iron", 6161.0, 1311.0, 200),        # court east of bl. 225
    ("furniture/bench", 6101.0, 1244.0, 30),              # court Popova shapka 47/49
    ("furniture/bin_steel", 6126.0, 1300.5, 0),           # by the entrance of bl. 225
]


def _free(cell):
    """Ground where an outdoor object may stand: yard + grass, minus buildings and lanes."""
    S = surfaces(cell)
    g = [S[k] for k in ("yard", "grass") if S.get(k) is not None and not S[k].is_empty]
    return unary_union(g) if g else None


def _z(x, y, S):
    """Standing height: the surface dz of the spot (0.06 yard/grass, 0.13 pavement)."""
    from shapely.geometry import Point as _P
    p = _P(x, y)
    for k, dz in (("pavement", 0.13), ("path_paved", 0.13), ("yard", 0.06), ("grass", 0.06), ("path_unpaved", 0.02)):
        v = S.get(k)
        if v is not None and not v.is_empty and v.contains(p):
            return ground(x, y) + dz
    return ground(x, y) + 0.06


def _post(m, x, y, z, h, w=POST_W, color="#8a6f52"):
    m.box("wood", (x, y, z + h / 2), (w, w, h), color=color)


def _wire(m, a, b, sag=0.06, n=3):
    """A slightly sagging wire from a to b ((x, y, z) each)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    a[2] + (b[2] - a[2]) * t - sag * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, WIRE_R, 4)


def build(cell, m, lod):
    if lod > 0:
        return
    free = _free(cell)
    if free is None:
        return

    # worn paths: pale gravel like the city's own unpaved paths, tinted dusty
    for pts, hw in PATHS:
        g = LineString(pts).buffer(hw, cap_style=2).intersection(free)
        if g.is_empty or g.area < 2:
            continue
        m.drape("gravel", g, PATH_DZ, 2, color="#cfc6b4")

    # sand under the kindergarten playground (west of the building, on free ground)
    pg = Point(6036.0, 1331.0).buffer(3.5).intersection(free)
    if not pg.is_empty:
        m.drape("sand", pg, 0.05, 2)

    # fenced kitchen garden by the garages
    ring = GARDEN["ring"]
    zs = [ground(x, y) for x, y in ring]
    for i in range(len(ring)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        z0, z1 = zs[i], zs[(i + 1) % len(ring)]
        ln = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(ln / POST_STEP))
        gate = (i == GARDEN["gate"])
        for k in range(n + (0 if gate else 1)):
            t = k / n
            _post(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, ground(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), FENCE_H)
        if not gate:
            for h in (0.5, 0.95):
                _wire(m, (x0, y0, z0 + h), (x1, y1, z1 + h), sag=0.05, n=4)
    # soil beds with a low wooden edge
    for (a, b) in GARDEN["beds"]:
        g = LineString([a, b]).buffer(0.35, cap_style=2).intersection(free)
        if g.is_empty:
            continue
        z = ground(*a)
        m.drape("soil", g, 0.15, 2)
        for (ex, ey), (fx, fy) in ((( a[0] - .4, a[1] - .4), (b[0] + .4, a[1] - .4)),
                                   ((a[0] - .4, b[1] + .4), (b[0] + .4, b[1] + .4)),
                                   ((a[0] - .4, a[1] - .4), (a[0] - .4, b[1] + .4)),
                                   ((b[0] + .4, a[1] - .4), (b[0] + .4, b[1] + .4))):
            m.box("wood", ((ex + fx) / 2, (ey + fy) / 2, z + 0.09), (max(abs(fx - ex), .06), max(abs(fy - ey), .06), 0.18), color="#6e5844")

    # clothes lines between the garage arms
    for a, b in LINES:
        za, zb = ground(*a), ground(*b)
        _post(m, a[0], a[1], za, CLOTH_H + 0.15, w=0.08)
        _post(m, b[0], b[1], zb, CLOTH_H + 0.15, w=0.08)
        for h in (CLOTH_H, CLOTH_H - 0.45):
            _wire(m, (a[0], a[1], za + h), (b[0], b[1], zb + h), sag=0.10, n=4)


def place(cell):
    S = surfaces(cell)
    for name, x, y, rot in ITEMS:
        if R.in_lane(x, y, 0.4):
            continue
        yield name, x, y, _z(x, y, S), rot, 1.0