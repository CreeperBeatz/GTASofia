"""c19_05 - the old village core: Кожух планина, Милевска планина, Цветна градина, Бунтовник, Болград.

Two-floor houses from 1926-1989 with fruit-tree yards, 1957-1987 brick co-op blocks, one 1975
tower and a few 2000s flats. What the generic modules leave empty: dirt drives from the narrow
sett streets to the house gates, worn paths through the block courtyards, a gravel apron in the
garage colonies and clothes lines between the brick blocks.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces

PATH_DZ = 0.09
GRAVEL_DZ = 0.05


def _open(cell):
    sf = surfaces(cell)
    g = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _strip(m, pts, width, cell, mat="soil", dz=PATH_DZ):
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style=2) for p in [pts] if len(p) > 1] or [])
    g = g.intersection(_open(cell))
    from ks import roads as R
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .3, cap_style=2) for r in R.drivable() if not r["bridge"] and R.line(r).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(5))] or [shapely.Point(1e9, 1e9)])
    g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g, dz, 2)


def _clothesline(m, x, y, z, ang, length=6.0):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for t in (-length / 2, length / 2):
        px, py = x + t * c, y + t * s
        m.tube("metal", [(px, py, z), (px, py, z + 1.9)], .03, 5, "#8d9094")
    m.tube("metal", [(x - length / 2 * c, y - length / 2 * s, z + 1.85), (x + length / 2 * c, y + length / 2 * s, z + 1.85)], .008, 4, "#3c4045")
    r = rng(x, y, "laundry")
    for i in range(r.randint(2, 4)):
        t = r.uniform(-.35, .35) * length
        px, py = x + t * c, y + t * s
        wd = r.uniform(.5, .9); hh = r.uniform(.6, 1.1)
        col = r.choice(["#c8c2b4", "#7f96b2", "#b06a5a", "#d9d2c0", "#5f7355"])
        m.quad("fabric", (px - wd / 2 * s, py + wd / 2 * s, z + 1.8), (px + wd / 2 * s, py - wd / 2 * s, z + 1.8),
               (px + wd / 2 * s, py - wd / 2 * s, z + 1.8 - hh), (px - wd / 2 * s, py + wd / 2 * s, z + 1.8 - hh), color=col)


def build(cell, m, lod):
    if lod: return
    z = lambda x, y: ground(x, y)
    O = _open(cell)
    # ---- dirt drives to the house gates along the village streets
    for a, b in (
        ((2148, -529), (2152, -524)),      # Цветна градина 67 -> gate
        ((2152, -534), (2146, -538)),      # Цветна градина 67А
        ((2163, -497), (2158, -502)),      # Цветна градина 58
        ((2170, -556), (2164, -558)),      # Бунтовник 58
        ((2168, -590), (2162, -592)),      # Бунтовник 53
        ((2183, -561), (2178, -560)),      # Бунтовник 54-56
        ((2166, -437), (2160, -441)),      # Милевска планина 12
        ((2106, -458), (2110, -452)),      # Кожух планина 8
    ):
        if shapely.Point(*a).within(O) and shapely.Point(*b).within(O):
            _strip(m, [a, b], 2.2, cell)
    # ---- worn paths through the courtyards of the brick blocks
    _strip(m, [(2118, -462), (2126, -452), (2134, -442)], 1.6, cell)
    _strip(m, [(2126, -452), (2138, -455), (2148, -462)], 1.3, cell)
    _strip(m, [(2108, -488), (2118, -480), (2128, -478)], 1.4, cell)
    _strip(m, [(2100, -520), (2112, -512), (2124, -506)], 1.4, cell)
    # ---- school front (Откривател, Болград 6)
    _strip(m, [(2015, -414), (2018, -406), (2020, -400)], 2.0, cell, mat="paving", dz=.16)
    # ---- gravel aprons in the garage colonies
    for x, y, w, h in ((2184, -519, 24, 16), (2149, -420, 12, 8)):
        g = sbox(x - w / 2, y - h / 2, x + w / 2, y + h / 2).intersection(O)
        if not g.is_empty:
            m.drape("gravel", g, GRAVEL_DZ, 2)
    # ---- clothes lines between the brick blocks
    for x, y, a in ((2124, -456, 15), (2140, -447, 95), (2112, -484, 60), (2120, -470, 130)):
        if shapely.Point(x, y).within(O):
            _clothesline(m, x, y, z(x, y), a)


def place(cell):
    """Benches by the footpath steps, bins at the block corners, bike rack at the school."""
    O = _open(cell)
    sf = surfaces(cell)
    from ks import roads as R
    r = rng(cell, "place19")

    def ok(x, y, gap=.4):
        if not shapely.Point(x, y).within(O): return False
        if R.in_lane(x, y, gap): return False
        for b in D.in_cell("buildings", cell):
            if shapely.Point(x, y).within(b.poly().buffer(-.2)): return False
        return True

    def zc(x, y):
        g = ground(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02), ("steps", .13)):
            q = sf.get(k)
            if q is not None and q.contains(shapely.Point(x, y)): return g + dz
        return g + .06

    out = []
    # benches near the footpath/steps on the east edge and in the courtyards
    for x, y, rot in ((2178, -492, 90), (2180, -468, 90), (2122, -455, 200), (2142, -444, 20), (2110, -486, 120), (2126, -508, 300)):
        if ok(x, y):
            out.append(("furniture/bench_iron" if r.random() < .7 else "furniture/bench", x, y, zc(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()))
    # bins: block corners, the restaurant, the school
    for x, y in ((2100, -524), (2126, -452), (2190, -476), (2013, -412), (2058, -449)):
        if ok(x, y): out.append(("furniture/bin_steel", x, y, zc(x, y), r.uniform(0, 360), 1.0))
    # one waste container where the garage colony meets the street
    for x, y in ((2178, -512), (2146, -424)):
        if ok(x, y, 1.2): out.append(("furniture/container_green", x, y, zc(x, y), r.uniform(0, 180), 1.0))
    # bike rack + post box by the school
    for n, x, y, a in (("furniture/bike_rack", 2012, -412, 0), ("furniture/postbox", 2019, -407, 90)):
        if ok(x, y, .8): out.append((n, x, y, zc(x, y), a, 1.0))
    return out