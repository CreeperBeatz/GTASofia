"""c20_15: the worn ground of the centre blocks (Хан Аспарух / Цар Самуил / Неофит Рилски /
Петър Парчевич / Княз Борис I). Eight enclosed perimeter-block yards between the 3-9 floor
plaster blocks: the generic modules leave them bare dirt, here the gravel paths people
actually walk from the gate to the back door, a ring of gravel around the lawn of the big
south yard, a slab washing court in the middle yard, clothes lines and a tyre-post
kitchen garden. Benches and steel bins under the yard trees come from place()."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# the eight big yards, keyed by where their centroid sits (surfaces 'yard', area > 250 m2)
CY = {"cyS": (2273, 1444), "cyNE": (2381, 1555), "cySE": (2366, 1424), "cyN": (2317, 1564),
      "cyC": (2284, 1519), "cyNW": (2280, 1578), "cyW1": (2212, 1452), "cyW2": (2213, 1524)}
PATH_W, PATH_DZ = 1.3, .08          # worn gravel path, a step above the dirt
SLAB_DZ = .12


def _gates(poly, pav, n=3):
    """up to n boundary points of poly within 2.5 m of the pavement, nearest the centroid first"""
    if pav is None or pav.is_empty: return []
    bnd = poly.boundary; c = poly.representative_point(); out = []
    for t in [i / 90 for i in range(90)]:
        pt = bnd.interpolate(t, normalized=True)
        if pav.distance(pt) < 2.5 and all(math.dist((pt.x, pt.y), g) > 5 for g in out):
            out.append((pt.x, pt.y))
    out.sort(key=lambda g: math.dist(g, (c.x, c.y)))
    return out[:n]


def _clip_path(m, pts, poly, mat="gravel", dz=PATH_DZ, w=PATH_W, step=2.0):
    """a worn path along pts, clipped to the yard it belongs to, laid dz above the dirt"""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    hit = line.intersection(poly)
    if hit.is_empty or hit.area < .5: return
    m.drape(mat, hit, dz, step)


def _yard_near(parts, x, y, amin):
    """the yard part whose centroid is nearest (x, y), for the hand-placed details"""
    best, bd = None, 1e9
    for p in parts:
        if p.area < amin: continue
        d = math.dist((p.centroid.x, p.centroid.y), (x, y))
        if d < bd: best, bd = p, d
    return best if bd < 12 else None


def _pole(m, x, y, h, wdt=.07, mat="wood", color="#6b4a33"):
    z0 = float(ground(x, y))
    m.box(mat, (x, y, z0 + h / 2), (wdt, wdt, h), 0, color=color)


def _clothesline(m, a, b, yd):
    """two posts and three sagging wires between them, both ends inside the yard"""
    if not (yd.contains(Point(*a)) and yd.contains(Point(*b))): return
    za, zb = float(ground(*a)), float(ground(*b))
    for (px, py, pz) in ((a[0], a[1], za), (b[0], b[1], zb)):
        _pole(m, px, py, 2.3)
    for k in range(3):
        v = 2.15 - k * .18
        m.box("metal", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + v),
              (math.dist(a, b), .04, .04), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), color="#565c61")


def _kitchen_garden(m, yd, r):
    """a small fenced plot with soil beds, tyre posts and wire, in a corner of the yard"""
    x0, y0, x1, y1 = yd.bounds
    for (fx0, fy0) in [(x0 + 1.5, y0 + 1.5), (x0 + 1.5, y1 - 5.5), (x1 - 6.5, y0 + 1.5), (x1 - 6.5, y1 - 5.5)]:
        fx1, fy1 = fx0 + 5.0, fy0 + 4.0
        corners = [(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)]
        if not all(yd.contains(Point(*c)) for c in corners): continue
        for (px, py) in corners:                                        # corner posts, painted concrete
            z = float(ground(px, py))
            m.prism("clinker", [(px - .11, py - .11), (px + .11, py - .11), (px + .11, py + .11), (px - .11, py + .11)],
                    z, z + .62, color="#8f8a80")
        for i in range(4):                                              # two wires around the plot
            (ax, ay), (bx, by) = corners[i], corners[(i + 1) % 4]
            za, zb = float(ground(ax, ay)), float(ground(bx, by)); L = math.dist((ax, ay), (bx, by))
            for h in (.32, .54):
                m.box("metal", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + h), (L, .025, .025),
                      math.degrees(math.atan2(by - ay, bx - ax)), color="#565c61")
        for k in range(3):                                              # the beds themselves
            q = shapely.geometry.box(fx0 + .5, fy0 + .55 + k * 1.15, fx1 - .5, fy0 + 1.35 + k * 1.15).intersection(yd)
            if not q.is_empty and q.area > 2: m.drape("soil", q, .10, 2.0)
        return                                                          # one garden per cell is enough


def build(cell, m, lod):
    sf = surfaces(cell)
    yd = sf.get("yard")
    if yd is None or yd.is_empty: return
    r = rng(cell, "cell")
    step = 2.0 if lod == 0 else 8.0                                     # the far view gets the paths, coarser
    pav = sf.get("pavement")
    for p in getattr(yd, "geoms", [yd]):
        if p.area < 250: continue
        c = p.representative_point()
        for g in _gates(p, pav):                                        # gate -> the middle of the yard
            _clip_path(m, [(c.x, c.y), g], p, step=step)
    parts = list(getattr(yd, "geoms", [yd]))
    if lod == 0:
        # the big south yard keeps a lawn: a gravel ring around it instead of a straight path
        grass = sf.get("grass")
        cyS = _yard_near(parts, *CY["cyS"], 2000)
        if cyS is not None and grass is not None:
            for g in getattr(grass, "geoms", [grass]):
                if g.area < 300 or not cyS.bounds[0] < g.centroid.x < cyS.bounds[2]: continue
                ring = g.buffer(1.1, join_style=2).difference(g).intersection(cyS)
                if not ring.is_empty and ring.area > 15: m.drape("gravel", ring, PATH_DZ, 2.0)
        # clothes lines in the two biggest yards, between the back doors
        if cyS is not None: _clothesline(m, (2269, 1440), (2276, 1443), cyS)
        cyN = _yard_near(parts, *CY["cyN"], 600)
        if cyN is not None: _clothesline(m, (2313, 1561), (2320, 1564), cyN)
        # slab washing court in the middle yard, where the stairwell doors meet
        cyC = _yard_near(parts, *CY["cyC"], 500)
        if cyC is not None:
            c = cyC.representative_point()
            q = shapely.geometry.box(c.x - 2.6, c.y - 2.0, c.x + 2.6, c.y + 2.0).intersection(cyC)
            if not q.is_empty and q.area > 8: m.drape("paving_slab", q, SLAB_DZ, 2.0)
        # kitchen garden behind the Tsar Samuil houses
        cyW1 = _yard_near(parts, *CY["cyW1"], 400)
        if cyW1 is not None: _kitchen_garden(m, cyW1, r)


def place(cell):
    """benches and bins of the yards; nothing in a traffic lane or inside a block"""
    sf = surfaces(cell)

    def z_at(x, y):
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)):
                return float(ground(x, y)) + .13
        g = sf.get("path_unpaved")
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + .02
        return float(ground(x, y)) + .06

    def ok(x, y):
        g = sf.get("building")
        return not R.in_lane(x, y, .4) and (g is None or not g.contains(Point(x, y)))

    # benches under the yard trees, turned towards the path or the gate they face
    for x, y, rot, nm in [(2274.5, 1427.5, 130, "bench_iron"), (2282.0, 1441.5, 250, "bench"),
                          (2279.0, 1452.0, 20, "bench_iron"), (2316.0, 1573.5, 200, "bench_iron"),
                          (2372.5, 1423.0, 320, "bench"), (2274.0, 1517.0, 90, "bench_iron"),
                          (2213.5, 1474.0, 160, "bench")]:
        if ok(x, y):
            yield "furniture/" + nm, x, y, z_at(x, y), rot + rng(x, y, "bench").uniform(-4, 4), .95 + .1 * rng(x, y, "bsc").random()
    # steel bins where the yard gates meet the pavement
    for x, y in [(2262.0, 1406.0), (2383.0, 1522.0), (2294.0, 1530.0)]:
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z_at(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # one post box by the west gate of the big south yard
    if ok(2226.5, 1420.5):
        yield "furniture/postbox", 2226.5, 1420.5, z_at(2226.5, 1420.5), 270, 1.0