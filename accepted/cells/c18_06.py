"""c18_06 - the sports corner: open-air pool, two football pitches, the big market hall on
бул. Арсеналски 4 and the 1964 panel slab above them, all inside a wooded slope.

Adds what the map leaves bare: a rail fence and gate around the pool deck, benches and bins
on the pitch side line, a worn path from the wood down to the market, benches and a bike
rack along the shop front, bollards guarding the small car park.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces

PATH_DZ = 0.09


def _open(cell):
    sf = surfaces(cell)
    g = [sf[k] for k in ("grass", "wood", "yard", "path_unpaved", "parking") if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _strip(m, pts, width, cell, mat="soil", dz=PATH_DZ):
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style=2) for p in [pts] if len(p) > 1] or [])
    g = g.intersection(_open(cell))
    from ks import roads as R
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .3, cap_style=2) for r in R.drivable() if not r["bridge"] and R.line(r).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(5))] or [shapely.Point(1e9, 1e9)])
    g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g, dz, 2)


def _rail_fence(m, ring, z, gate=None, h=1.15, keepout=None):
    """Metal tube fence around a polygon: posts every 2.5 m, two rails. gate = point left open;
    keepout = geometry (e.g. a building) whose stretch of fence is skipped."""
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        L = math.dist(a, b)
        if L < .3: continue
        if gate and shapely.LineString([a, b]).intersects(shapely.Point(gate).buffer(2.2)): continue
        if keepout is not None:
            seg = shapely.LineString([a, b])
            if keepout.intersects(seg): continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        k = max(1, round(L / 2.5))
        for j in range(k + 1):
            t = j / k
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.tube("metal", [(px, py, z(px, py)), (px, py, z(px, py) + h)], .025, 5, "#6a7075")
        for v in (h * .5, h * .95):
            m.tube("metal", [(a[0], a[1], z(*a) + v), (b[0], b[1], z(*b) + v)], .016, 4, "#6a7075")


def build(cell, m, lod):
    if lod: return
    z = lambda x, y: ground(x, y)
    # ---- pool deck fence (pool 1928..1963, -308..-275; deck 2.5 m around)
    sf = surfaces(cell)
    pool = sf.get("water")
    if pool is not None and not pool.is_empty:
        g = pool if pool.geom_type == "Polygon" else pool.geoms[0]
        deck = g.buffer(2.6)
        ring = list(deck.exterior.coords)[:-1]
        # simplify a lot: the deck follows the pool shape
        step = max(1, len(ring) // 14)
        ring = ring[::step] + [ring[0]]
        bld = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)] or [shapely.Polygon()])
        _rail_fence(m, ring, z, gate=(1929, -291), keepout=bld)
    # ---- pitch side line: gravel path + the wood footpath down to the market
    _strip(m, [(1852, -252), (1868, -246), (1884, -242)], 1.8, cell, mat="gravel", dz=.05)
    _strip(m, [(1900, -368), (1916, -352), (1930, -338), (1936, -322)], 1.6, cell)
    _strip(m, [(1870, -380), (1890, -372), (1900, -368)], 1.3, cell)
    # ---- bollards at the car park mouth (1890..1914, -349..-322)
    for x, y in ((1893, -347), (1898, -347), (1903, -347)):
        if shapely.Point(x, y).within(_open(cell)):
            m.tube("metal_dark", [(x, y, z(x, y)), (x, y, z(x, y) + .9)], .06, 6, "#4a4e52")


def place(cell):
    """Benches by pool and pitches, bins and a bike rack at the market row."""
    O = _open(cell)
    sf = surfaces(cell)
    from ks import roads as R
    r = rng(cell, "place6")

    def ok(x, y, gap=.4):
        if not shapely.Point(x, y).within(O): return False
        if R.in_lane(x, y, gap): return False
        for b in D.in_cell("buildings", cell):
            if shapely.Point(x, y).within(b.poly().buffer(-.2)): return False
        return True

    def zc(x, y):
        g = ground(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02)):
            q = sf.get(k)
            if q is not None and q.contains(shapely.Point(x, y)): return g + dz
        return g + .06

    out = []
    # pool: benches on the deck, a drinking fountain by the gate
    for x, y, rot in ((1926, -300, 0), (1927, -283, 0), (1944, -272, 180), (1957, -292, 90)):
        if ok(x, y): out.append(("furniture/bench_iron", x, y, zc(x, y), rot + r.uniform(-5, 5), 1.0))
    if ok(1928.5, -291, .8): out.append(("furniture/drinking_fountain", 1928.5, -291, zc(1928.5, -291), 180, 1.0))
    # pitches: two benches and a bin on the side line
    for x, y, rot in ((1858, -249, 90), (1876, -244, 90)):
        if ok(x, y): out.append(("furniture/bench", x, y, zc(x, y), rot, 1.0))
    if ok(1868, -246): out.append(("furniture/bin_steel", 1868, -246, zc(1868, -246), 0, 1.0))
    # market row along бул. Арсеналски 4: bins, bike rack, bench by the fish&grill
    for x, y in ((1948, -278), (1962, -288), (1976, -326)):
        if ok(x, y, .6): out.append(("furniture/bin_steel", x, y, zc(x, y), r.uniform(0, 360), 1.0))
    if ok(1952, -276, .8): out.append(("furniture/bike_rack", 1952, -276, zc(1952, -276), 20, 1.0))
    if ok(1972, -330, .6): out.append(("furniture/bench_iron", 1972, -330, zc(1972, -330), 200, 1.0))
    # one green container by the hall's loading corner
    if ok(1902, -334, 1.2): out.append(("furniture/container_green", 1902, -334, zc(1902, -334), 90, 1.0))
    return out