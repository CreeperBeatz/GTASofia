"""c18_05 - Бяла / Котел / Попово / Д. Хаджикоцев quarter south-west of бул. Арсеналски.

Old village houses + 1960s-70s brick and panel blocks, surrounded by 1993-2007 new flats.
The generic modules leave the courtyards and the park strip bare: this adds the worn dirt
paths people actually walk, a couple of clothes lines and garden fences in the old yards,
benches under the trees of the Арсеналски park and bins where the blocks meet the paths.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces

PATH_DZ = 0.09          # worn dirt path above yard/grass (which stands at 0.06)
PAVE_DZ = 0.16          # new paving above pavement (0.13)


def _open(cell):
    """Ground where a person may walk: not a road, not a building, not water."""
    sf = surfaces(cell)
    g = [sf[k] for k in ("grass", "wood", "yard", "bare", "path_unpaved", "parking") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(g) if g else shapely.Polygon()
    return g


def _strip(m, pts, width, cell, mat="soil", dz=PATH_DZ):
    """A worn path along pts, clipped to walkable ground; drops pieces that run into roads."""
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style=2) for p in [pts] if len(p) > 1] or [])
    g = g.intersection(_open(cell))
    from ks import roads as R
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .3, cap_style=2) for r in R.drivable() if not r["bridge"] and R.line(r).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(5))] or [shapely.Point(1e9, 1e9)])
    g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g, dz, 2)


def _fence(m, a, b, z, h=1.1, kind="wire"):
    """Low garden fence: posts every 2.4 m and two thin rails (wire or plank)."""
    L = math.dist(a, b)
    if L < .5: return
    n = max(2, round(L / 2.4))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        m.box("wood" if kind == "plank" else "metal_dark", (x, y, z + h / 2), (.09, .09, h), rot=ang, color="#6b5844" if kind == "plank" else "#565a5c")
    for v in (h * .45, h * .85):
        m.box("metal_dark" if kind == "wire" else "wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + v), (L, .04, .05), rot=ang,
              color="#565a5c" if kind == "wire" else "#7a6248")


def _clothesline(m, x, y, z, ang, length=7.0):
    """Two steel poles with a wire between them - standard in the yards between the blocks."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for t in (-length / 2, length / 2):
        px, py = x + t * c, y + t * s
        m.tube("metal", [(px, py, z), (px, py, z + 1.9)], .03, 5, "#8d9094")
    m.tube("metal", [(x - length / 2 * c, y - length / 2 * s, z + 1.85), (x + length / 2 * c, y + length / 2 * s, z + 1.85)], .008, 4, "#3c4045")
    r = rng(x, y, "laundry")
    for i in range(r.randint(2, 4)):                    # a few things hanging
        t = r.uniform(-.35, .35) * length
        px, py = x + t * c, y + t * s
        wd = r.uniform(.5, .9); hh = r.uniform(.6, 1.1)
        col = r.choice(["#c8c2b4", "#7f96b2", "#b06a5a", "#d9d2c0", "#5f7355"])
        m.quad("fabric", (px - wd / 2 * s, py + wd / 2 * s, z + 1.8), (px + wd / 2 * s, py - wd / 2 * s, z + 1.8),
               (px + wd / 2 * s, py - wd / 2 * s, z + 1.8 - hh), (px - wd / 2 * s, py + wd / 2 * s, z + 1.8 - hh), color=col)


def build(cell, m, lod):
    if lod: return
    z = lambda x, y: ground(x, y)
    # ---- park strip north-east of бул. Арсеналски: worn paths into the wood
    _strip(m, [(1846, -452), (1836, -443), (1826, -436), (1815, -430)], 1.6, cell)
    _strip(m, [(1873, -432), (1862, -441), (1852, -448), (1846, -452)], 1.4, cell)
    _strip(m, [(1868, -472), (1858, -462), (1852, -448)], 1.2, cell)
    # ---- courtyard between the 1990s-2000s blocks (Котел / Д. Хаджикоцев 92-94 / Попово)
    _strip(m, [(1906, -518), (1914, -524), (1922, -529)], 1.8, cell)
    _strip(m, [(1914, -524), (1910, -533), (1912, -540)], 1.4, cell)
    _strip(m, [(1898, -521), (1906, -518), (1917, -512), (1926, -505)], 1.6, cell)
    # ---- school front (ЧОУ Р. Лаудер, Кожух планина 18)
    _strip(m, [(1986, -576), (1990, -568), (1992, -560)], 2.0, cell, mat="paving", dz=PAVE_DZ)
    # ---- clothes lines in the courtyard of the older blocks
    for x, y, a in ((1911, -521, 20), (1919, -534, 100), (1905, -536, 60)):
        if not shapely.Point(x, y).within(_open(cell)): continue
        _clothesline(m, x, y, z(x, y), a)
    # ---- small fenced gardens beside the old houses (Котел 3, Бяла corner)
    for a, b in (((1889, -509), (1897, -509)), ((1897, -509), (1897, -516)), ((1840, -511), (1847, -511)), ((1847, -511), (1847, -517))):
        if shapely.Point(*a).within(_open(cell)) and shapely.Point(*b).within(_open(cell)):
            _fence(m, a, b, z(*a), h=1.0, kind="wire")


def place(cell):
    """Benches under the park trees, bins at the courtyard paths, bike racks at the school."""
    O = _open(cell)
    sf = surfaces(cell)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    from ks import roads as R

    def ok(x, y, gap=.4):
        if not shapely.Point(x, y).within(O): return False
        if R.in_lane(x, y, gap): return False
        for b in D.in_cell("buildings", cell):
            if shapely.Point(x, y).within(b.poly().buffer(-.2)): return False
        return True

    def zc(x, y):
        g = ground(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02), ("parking", .0)):
            q = sf.get(k)
            if q is not None and q.contains(shapely.Point(x, y)): return g + dz
        return g + .06

    out = []
    r = rng(cell, "place5")
    # park benches: 2.5 m from a tree, turned towards the nearest path point
    park = [(1846, -452), (1836, -443), (1826, -436), (1815, -430), (1873, -432), (1862, -441), (1852, -448), (1868, -472)]
    for t in trees:
        if not (1802 < t["x"] < 1885 and -500 < t["y"] < -418): continue
        x, y = t["x"] + r.uniform(-2.6, 2.6), t["y"] + r.uniform(-2.6, 2.6)
        if len(out) > 40 or r.random() > .18: continue
        if not ok(x, y): continue
        near = min(park, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
        rot = math.degrees(math.atan2(near[1] - y, near[0] - x))
        out.append(("furniture/bench_iron" if r.random() < .6 else "furniture/bench", x, y, zc(x, y), rot, .95 + .1 * r.random()))
    # a couple of picnic tables where the wood is wide
    for x, y in ((1823, -445), (1866, -437), (1856, -468)):
        if ok(x, y): out.append(("furniture/picnic_table", x, y, zc(x, y), r.uniform(0, 180), 1.0))
    # bins at the ends of the courtyard paths and by the park
    for x, y in ((1926, -505), (1912, -540), (1846, -452), (1873, -432), (1990, -568)):
        if ok(x, y): out.append(("furniture/bin_steel", x, y, zc(x, y), r.uniform(0, 360), 1.0))
    # bike racks: school and the Бяла 10 ground-floor shops
    for x, y, a in ((1984, -574, 0), (1834, -588, 90)):
        if ok(x, y, .8): out.append(("furniture/bike_rack", x, y, zc(x, y), a, 1.0))
    return out