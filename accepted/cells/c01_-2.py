"""Place details of c01_-2 (Buxton South): the green wedge between Ген. Суворов,
Витошко лале and Симеон Радев is a neighbourhood park fragment - it gets more
benches along its path, bins at the entrances, picnic tables in the trees and a
small flower bed; the fenced car park by the garage row gets a booth with a
barrier arm and bollards."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _cls(x, y, sf):
    p = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, p):
            return k
    return None


def _ok(x, y, sf, bp):
    if R.in_lane(x, y, -.2):
        return False
    if _cls(x, y, sf) in BLOCK:
        return False
    p = Point(x, y)
    return not any(g.contains(p) for g in bp)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "park")

    # worn dirt path from the pavement down to the car park / garage row
    pts = [(-1494, -1852), (-1490, -1860), (-1486, -1868), (-1484, -1874)]
    m.drape("soil", LineString(pts).buffer(.7, cap_style=2, join_style=2), .09, 1.5)

    # small flower bed at the wedge entrance
    m.drape("soil", SBox(-1500.5, -1860, -1494.5, -1857).buffer(1.4, join_style=1), .12, 1.5)

    # car park booth with a barrier arm across the entrance (SE corner of the lot,
    # clear of the service road along its north side)
    bx, by = -1487.5, -1849.5
    z = ground(bx, by)
    m.box("concrete", (bx, by, z + 1.2), (1.7, 1.7, 2.4), color="#c9c2b2", bottom=False)
    m.box("flat", (bx, by, z + 2.45), (2.1, 2.1, .12), color="#8b8a86")
    for s in (1, -1):
        a = (bx + s * .86, by - s * .6, z + 1.1); b = (bx + s * .86, by + s * .6, z + 1.1)
        c = (bx + s * .86, by + s * .6, z + 1.9); d = (bx + s * .86, by - s * .6, z + 1.9)
        m.quad("glass_shop", a, b, c, d)
        m.quad("glass_shop", d, c, b, a)
    # barrier arm: white tube with red bands and a counterweight, across the entrance to the south
    m.box("metal_dark", (bx, by - .8, z + .95), (.3, .5, .5), color="#3c3c3c")
    m.tube("flat", [(bx, by - .8, z + .9), (bx, by - 5.3, z + 1.02)], .075, 6, color="#d8d6cf")
    for t0, t1 in ((1.5, 2.5), (3.5, 4.5)):
        m.tube("flat", [(bx, by - t0, z + .9 + t0 * .024), (bx, by - t1, z + .9 + t1 * .024)], .085, 6, color="#b03a30")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    bp = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]

    # benches along the paved path of the green wedge
    for x, y in ((-1496, -1886), (-1487, -1902), (-1480, -1918), (-1490, -1932)):
        if _ok(x, y, sf, bp):
            a = r.uniform(0, 360)
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, ground(x, y) + .06, a, 1.0

    # picnic tables in the trees of the wedge
    for x, y in ((-1502, -1902), (-1494, -1926)):
        if _ok(x, y, sf, bp):
            yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0

    # bins at the two entrances of the wedge
    for x, y in ((-1512, -1866), (-1476, -1876)):
        if _ok(x, y, sf, bp):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0

    # shrubs around the flower bed
    for i in range(6):
        a = i / 6 * 2 * math.pi + r.uniform(-.2, .2)
        x, y = -1497.5 + math.cos(a) * 3.6, -1858.5 + math.sin(a) * 2.2
        if _ok(x, y, sf, bp):
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .4 * r.random()

    # bollards closing the car park to through traffic
    for x, y in ((-1500.5, -1846), (-1499.5, -1841), (-1486, -1838)):
        if _ok(x, y, sf, bp):
            yield "furniture/bollard", x, y, ground(x, y) + .06, 0, 1.0

    # a notice board and a bike rack where the wedge meets the garage row
    for prop, x, y in (("furniture/info_board", -1489.5, -1873.5), ("furniture/bike_rack", -1494, -1876)):
        if _ok(x, y, sf, bp) and not any(Polygon(SBox(x - 1, y - 1, x + 1, y + 1)).intersects(g) for g in bp):
            yield prop, x, y, ground(x, y) + .06, r.uniform(-25, 25), 1.0

    # waste group by the garage row
    if _ok(-1489, -1866, sf, bp):
        yield "furniture/container", -1489, -1866, ground(-1489, -1866) + .06, 20, 1.0
        for j in range(2):
            yield "furniture/trashbag", -1489 + r.uniform(-1.4, 1.4), -1866 + r.uniform(-.7, 1), ground(-1489, -1866) + .06, 0, .9