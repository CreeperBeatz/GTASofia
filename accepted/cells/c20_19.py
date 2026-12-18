"""Cell c20_19 — centre of Krasno Selo (region r2_1), the block between бул. Христо Ботев,
бул. Тодор Александров, бул. А. Стамболийски and ул. Братя Миладинови.

The block interior is a school yard (ОУ „Уилям Сароян"), a small school in the south corner,
worn pedestrian paths between gate / square / courtyards, a low metal fence round the school
ground, a clothesline in the south court and a paved square (пл. Тел Авив-Яфо) at the north-west.

build(cell, m, lod): hand-made ground details (lod 0 only).
place(cell): benches, bins, drinking fountains, picnic tables, a few extra trees, shrubs.
"""
import math
import shapely
from ks import D, ground, rng, surfaces

# ---------------------------------------------------------------- constants (metres)
PATH_DZ = 0.10            # worn gravel paths sit a hand's breadth above the yard
SOIL_DZ = 0.12
PAV_DZ = 0.12

# worn paths: polyline, half width
PATHS = [
    ([(2296, 2343.2), (2301, 2341.5), (2304, 2336), (2305.5, 2328), (2306, 2318), (2306, 2306), (2307, 2296), (2308, 2286)], 1.1),
    ([(2296, 2343.2), (2292, 2343.4), (2288, 2343.8), (2286, 2344.2)], .75),          # strip along the school front
    ([(2307, 2294), (2305.2, 2292.6)], .7),                                            # spur to the small school
    ([(2308, 2286), (2306, 2278), (2300, 2272), (2292, 2269), (2284, 2270), (2278, 2272)], .8),   # south court
    ([(2330, 2268), (2332, 2286), (2333, 2306), (2333.5, 2326), (2335, 2344)], .9),    # east court
]
SOIL_PATCHES = [((2300, 2342), 2.2), ((2282, 2272), 3.5), ((2306, 2310), 1.6), ((2333, 2316), 1.6), ((2270, 2310), 1.6)]

# clotheslines in the south court: (post a, post b)
LINES = [((2277, 2272.5), (2285, 2275.5)), ((2279, 2268.5), (2287, 2271.5))]
CLOTH = ["#d9d5cc", "#c9c2b4", "#8fa0ac", "#a5a08c", "#cfc8bd", "#b9b3a6"]   # sun-faded sheets

NOM_H = {"lime": 16.2, "chestnut": 15.4}     # nominal tree heights, copied from props/trees.py

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod >= 1:
        return
    _paths(m)
    _clotheslines(m)


def _paths(m):
    for pts, hw in PATHS:
        g = shapely.LineString(pts).buffer(hw, cap_style=2, join_style=2)
        m.drape("gravel", g, PATH_DZ, 2)
    for (x, y), r in SOIL_PATCHES:
        m.drape("soil", shapely.Point(x, y).buffer(r), SOIL_DZ, 2)
    # paved apron at the school gate, aligned with the fence line
    a = math.radians(-13)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(2291.5 + u * ca - v * sa, 2342.0 + u * sa + v * ca) for u, v in ((-3, -1.4), (3, -1.4), (3, 1.4), (-3, 1.4))]
    m.drape("paving_slab", shapely.Polygon(ring), PAV_DZ, 2)


def _clotheslines(m):
    r = rng("c20_19", "laundry")
    for (a, b) in LINES:
        for (x, y) in (a, b):
            z0 = float(ground(x, y)) - .1
            m.box("metal_dark", (x, y, z0 + .95), (.07, .07, 1.9), rot=0)
        za, zb = float(ground(*a)) + 1.78, float(ground(*b)) + 1.78
        m.tube("metal_dark", [(a[0], a[1], za), (b[0], b[1], zb)], .012, sides=4)
        L = math.dist(a, b)
        for t in (.18, .42, .66, .88):
            if r.random() < .25:
                continue
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            w = r.uniform(.8, 1.3)
            h = r.uniform(.75, 1.05)
            ang = math.atan2(b[1] - a[1], b[0] - a[0]) + r.uniform(-.12, .12)
            nx, ny = -math.sin(ang), math.cos(ang)
            col = r.choice(CLOTH)
            zt = float(ground(x, y)) + 1.75
            ca, sa = math.cos(ang), math.sin(ang)
            p0 = (x - ca * w / 2, y - sa * w / 2, zt)
            p1 = (x + ca * w / 2, y + sa * w / 2, zt)
            p2 = (x + ca * w / 2 + nx * .06, y + sa * w / 2 + ny * .06, zt - h)
            p3 = (x - ca * w / 2 + nx * .06, y - sa * w / 2 + ny * .06, zt - h)
            m.quad("fabric", p0, p1, p2, p3, color=col)


# ---------------------------------------------------------------- place
def _site(cell):
    """lane / building masks exactly as the checker uses them, plus surface lookup"""
    sf = surfaces(cell)
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    from ks import roads as RO
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
                              and RO.line(r).intersects(bx)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane)
    shapely.prepare(hs)
    return sf, lane, hs


def _z(sf, x, y):
    pt = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + .13
    for k in ("yard", "grass", "bare", "grass_dry"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + .06
    return float(ground(x, y))


def place(cell):
    sf, lane, hs = _site(cell)

    def ok(x, y):
        pt = shapely.Point(x, y)
        return not lane.contains(pt) and not hs.contains(pt)

    r = rng(cell, "details")
    out = []

    # ---- benches: square, bus stops, school yard, lawn
    BENCH = [
        (2258, 2385, 20), (2264, 2391, 300), (2272, 2389, 190),          # square, toward the middle
        (2253.5, 2357.5, 180),                                           # stop buл. Христо Ботев, faces the road
        (2287.5, 2233, 90), (2231.5, 2230, 90),                          # stops пл. Възраждане, faces the road
        (2304.2, 2318, 180), (2305.6, 2299, 200),                        # along the east path
        (2331, 2377, 250),                                               # lawn
    ]
    for (x, y, rot) in BENCH:
        if not ok(x, y):
            continue
        name = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
        out.append((name, x, y, _z(sf, x, y), rot + r.uniform(-5, 5), r.uniform(.95, 1.08)))

    # ---- bins
    for (x, y) in [(2299, 2340.6), (2261, 2387), (2252.5, 2359), (2306.5, 2312)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0))

    # ---- drinking fountains: square and school yard
    for (x, y) in [(2265.5, 2386.5), (2304.5, 2308)]:
        if ok(x, y):
            out.append(("furniture/drinking_fountain", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0))

    # ---- picnic tables: community lawn and the corner restaurant
    for (x, y, rot) in [(2330, 2376, 20), (2334, 2380, 20), (2330.5, 2261, 150), (2331.5, 2264.5, 150)]:
        if ok(x, y):
            out.append(("furniture/picnic_table", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0))

    # ---- extra trees: school-yard path, lawn (the square already has five)
    for (name, x, y, h) in [("lime", 2303.5, 2322, 13), ("lime", 2308, 2298, 12),
                            ("chestnut", 2328, 2381, 14), ("chestnut", 2336, 2375, 13)]:
        if not ok(x, y):
            continue
        k = h / NOM_H[name]
        out.append((("trees/" + name), x, y, _z(sf, x, y), r.uniform(0, 360), k * r.uniform(.95, 1.05)))


    return out