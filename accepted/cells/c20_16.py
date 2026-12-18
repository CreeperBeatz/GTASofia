"""c20_16: streets and courtyards of the old centre block (Цар Самуил / Уилям Гладстон /
Ивайло / Солунска). Four enclosed yards between the 4-7 floor blocks, the yard of the 41th
school (ОУ "Св. Патриарх Евтимий") between the school and Gladstone, a chapel corner.
The generic modules give the yards bare dirt: here the worn paths people actually walk,
slab court and flag pole at the school, clothes lines and benches under the trees.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# yards of the neighbourhood, by where their centroids sit (surfaces 'yard')
CY = {"cy1": (2235, 1671), "cy2": (2239, 1743), "cy3": (2272, 1786), "sg1": (2237, 1608)}


def _yards(cell):
    """yard geometry split in the pieces of interest, keyed like CY"""
    sf = surfaces(cell)
    yd = sf.get("yard")
    out = {}
    if yd is None or yd.is_empty:
        return out
    for k, (x, y) in CY.items():
        near = [g for g in getattr(yd, "geoms", [yd]) if g.contains(Point(x, y)) or g.distance(Point(x, y)) < 1.0]
        if near:
            g = shapely.union_all(near)
            if g.contains(Point(x, y)):
                out[k] = g
    return out


def _path(m, pts, yards, w=1.3, mat="gravel", dz=.09):
    """a worn path along pts, clipped to the yard it belongs to, laid 3 cm above the dirt"""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    for poly in getattr(line, "geoms", [line]):
        if poly.is_empty:
            continue
        hit = None
        for g in yards.values():
            q = poly.intersection(g)
            if not q.is_empty and q.area > .5:
                hit = q if hit is None else shapely.union_all([hit, q])
        if hit is None:
            continue
        m.drape(mat, hit, dz, 2.0)


def _slab(m, poly, dz=.12, mat="paving_slab"):
    m.drape(mat, poly, dz, 2.0)


def _line(m, a, b, w=.06, dz=.15, mat="marking"):
    """a faded painted line on the school court, draped like the court itself"""
    q = LineString([a, b]).buffer(w / 2, cap_style=2)
    m.drape(mat, q, dz, 2.0)


def _pole(m, x, y, h, wdt=.1, mat="metal", z0=None):
    z0 = float(ground(x, y)) if z0 is None else z0
    m.box(mat, (x, y, z0 + h / 2), (wdt, wdt, h), 0)


def build(cell, m, lod):
    yards = _yards(cell)
    r = rng(cell, "cell")

    # ---- worn paths through the four yards (dirt, where the doors are not)
    if "cy1" in yards:
        _path(m, [(2221, 1666), (2230, 1669), (2240, 1668), (2249, 1672)], yards)
        _path(m, [(2230, 1669), (2228, 1676), (2231, 1682)], yards)          # north to the Ivaylo gate
    if "cy2" in yards:
        _path(m, [(2228, 1731), (2236, 1740), (2244, 1749), (2252, 1755)], yards)
        _path(m, [(2236, 1740), (2244, 1736), (2253, 1737)], yards)          # east to the Solunska gate
    if "cy3" in yards:
        _path(m, [(2266, 1779), (2272, 1785), (2278, 1792)], yards)
    if "sg1" in yards:
        _path(m, [(2230, 1611), (2238, 1608), (2245, 1605)], yards, w=1.1)

    # ---- the school yard: slab court in front of the entrance, flag pole, faded game lines
    sch = [a for a in D.in_cell("areas", cell) if a.get("kind") == "amenity=school"]
    if sch and lod == 0:
        area = Polygon(sch[0]["ring"])
        court = area.difference(Polygon(D.by_id["w166219009"]["ring"]).buffer(.4))
        # keep clear of the traffic lane along Gladstone
        lanes = shapely.union_all([R.line(rd).buffer(rd["width"] / 2 + .4, cap_style=2)
                                   for rd in R.drivable() if R.line(rd).intersects(area.buffer(60))])
        court = court.difference(lanes)
        parts = [g for g in getattr(court, "geoms", [court]) if g.geom_type == "Polygon" and g.area > 30]
        court = shapely.union_all(parts) if parts else None
        if court is not None and not court.is_empty:
            _slab(m, court)
            # faded handball rectangle, parallel to the school front (SW-NE street grid)
            c = court.convex_hull
            x0, y0, x1, y1 = court.bounds
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            a = math.radians(12)                                                # street runs ~12 deg
            ca, sa = math.cos(a), math.sin(a)
            def P_(u, v): return (cx + u * ca - v * sa, cy + u * sa + v * ca)
            L, Wd = 16.0, 9.0
            if court.buffer(-1).contains(Point(P_(L / 2, Wd / 2))) and court.buffer(-1).contains(Point(P_(-L / 2, -Wd / 2))):
                for (p, q) in [((L / 2, Wd / 2), (-L / 2, Wd / 2)), ((-L / 2, Wd / 2), (-L / 2, -Wd / 2)),
                               ((-L / 2, -Wd / 2), (L / 2, -Wd / 2)), ((L / 2, -Wd / 2), (L / 2, Wd / 2))]:
                    _line(m, P_(*p), P_(*q), dz=.145)
            # flag pole near the entrance corner
            fx, fy = 2298.5, 1645.5
            if not R.in_lane(fx, fy, .5):
                z = float(ground(fx, fy))
                _pole(m, fx, fy, 8.0, .09)
                m.box("metal_dark", (fx, fy, z + 8.05), (.16, .16, .12), 0)
                if lod == 0:                                                    # the tricolor, still
                    for i, col in enumerate(("#f2efe7", "#3f9e5a", "#d0342c")):
                        m.quad("fabric", (fx + .05, fy, z + 7.9 - i * .28), (fx + .05, fy + 1.15, z + 7.9 - i * .28),
                               (fx + .05, fy + 1.15, z + 7.62 - i * .28), (fx + .05, fy, z + 7.62 - i * .28), color=col)

    # ---- clothes lines in the big yard between Ivaylo and Solunska
    if "cy2" in yards and lod == 0:
        ax, ay, bx, by = 2237.5, 1742.0, 2243.5, 1745.0
        za, zb = float(ground(ax, ay)), float(ground(bx, by))
        for (px, py, pz) in ((ax, ay, za), (bx, by, zb)):
            m.box("wood", (px, py, pz + 1.15), (.07, .07, 2.3), 0, color="#6b4a33")
        for k in range(3):
            v = 2.15 - k * .18
            m.box("metal", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + v), (math.dist((ax, ay), (bx, by)), .04, .04),
                  math.degrees(math.atan2(by - ay, bx - ax)), color="#565c61")

    # ---- small fenced kitchen-garden corner behind the Gladstone houses (tyre posts + wire)
    if "sg1" in yards and lod == 0:
        g = yards["sg1"]
        x0, y0, x1, y1 = g.bounds
        fx0, fy0 = max(x0 + 1, 2201), max(y0 + 1, 1601)
        fx1, fy1 = min(x1 - 1, 2399), min(y1 - 1, 1799)
        if fx1 - fx0 > 4 and fy1 - fy0 > 3:
            posts = [(px, py) for (px, py) in [(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)] if g.contains(Point(px, py))]
            for (px, py) in posts:
                z = float(ground(px, py))
                m.prism("clinker", [(px - .22, py - .22), (px + .22, py - .22), (px + .22, py + .22), (px - .22, py + .22)], z, z + .55, color="#a3624c")
            for i in range(len(posts) - 1):                                     # two wires between the posts
                (ax, ay), (bx, by) = posts[i], posts[i + 1]
                za, zb = float(ground(ax, ay)), float(ground(bx, by))
                L = math.dist((ax, ay), (bx, by))
                for h in (.3, .5):
                    m.box("metal", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + h), (L, .025, .025),
                          math.degrees(math.atan2(by - ay, bx - ax)), color="#565c61")


def place(cell):
    """benches, bins and trees of the yards; the school gets boards and bike racks"""
    sf = surfaces(cell)

    def z_at(x, y):
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)):
                return float(ground(x, y)) + .13
        for k in ("path_unpaved",):
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)):
                return float(ground(x, y)) + .02
        return float(ground(x, y)) + .06

    def ok(x, y):
        return not R.in_lane(x, y, .4) and all(g is None or not g.contains(Point(x, y)) for g in (sf.get("building"),))

    # benches: at the yard gates and under the trees
    for x, y, rot in [(2232, 1674, 200), (2243, 1665, 20), (2237, 1747, 110), (2250, 1750, 200),
                      (2271, 1789, 40), (2299, 1643, 90), (2307, 1642, 90), (2240, 1607, 250)]:
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z_at(x, y), rot, 1.0
    # a pair of steel bins where people linger (the mapped containers are at the kerbs)
    for x, y in [(2234, 1672), (2242, 1748)]:
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z_at(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # trees of the enclosed yards: limes and chestnuts, the shade trees of centre Sofia
    for x, y, nm, sc in [(2226, 1673, "trees/chestnut", .62), (2246, 1670, "trees/lime", .55),
                         (2233, 1745, "trees/lime", .6), (2247, 1743, "trees/maple", .5), (2252, 1750, "trees/chestnut", .55),
                         (2270, 1786, "trees/lime", .5), (2234, 1607, "trees/fruit", .5), (2313, 1638, "trees/lime", .5)]:
        if ok(x, y):
            yield nm, x, y, z_at(x, y), rng(x, y, "tree").uniform(0, 360), sc
    # school: bike racks by the fence, an information board by the door
    for x, y in [(2295.5, 1646.5), (2296.5, 1646.0)]:
        if ok(x, y):
            yield "furniture/bike_rack", x, y, z_at(x, y), 12, 1.0
    if ok(2293.5, 1647.5):
        yield "furniture/info_board", 2293.5, 1647.5, z_at(2293.5, 1647.5), 200, 1.0