"""c41_15: the Robov dol park (worn desire lines across the grass, benches under the
trees, bins), the courtyard between blk 39 and blk 42, and a fenced garden with a
clothes line behind the old Marko Bochar houses."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, Mesh, Wall
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}


def _sf(cell, x, y):
    sf = surfaces(cell)
    p = Point(x, y)
    for k, dz in _DZ.items():
        g = sf.get(k)
        if g is not None and g.contains(p):
            return dz
    return 0.06


def _free(hs, x, y):
    return not hs.contains(Point(x, y)) and not R.in_lane(x, y, margin=.4)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    if not (bx[0] <= 6400 and bx[2] >= 6600):
        return
    step = 2 if lod == 0 else 4
    worn = [  # desire lines through the park and the block courtyard
        [(6409, 1520), (6416, 1540), (6420, 1560)],
        [(6420, 1560), (6426, 1568)],
        [(6413, 1478), (6409, 1492), (6409, 1508)],
        [(6450, 1526), (6460, 1518), (6470, 1510)],
        [(6586, 1448), (6594, 1448)],
    ]
    for pts in worn:
        g = shapely.LineString(pts).buffer(.65, cap_style=2, join_style=1)
        g = g.intersection(shapely.box(bx[0], bx[1], bx[2], bx[3]))
        m.drape("soil", g, dz=.02, step=step)
    if lod == 1:
        return
    # low wire fence + clothes line in the yard behind the Marko Bochar houses
    x0, y0, x1, y1 = 6584.5, 1442.0, 6596.0, 1456.0
    posts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2),
             ((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)]
    for (x, y) in posts:
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + 1.0)], .025, 5)
    for h in (.95, .6, .25):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            m.tube("metal", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .006, 4)
    a, b = (6586, 1448), (6594, 1448)
    for h in (1.75, 1.55):
        m.tube("metal", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .006, 4)


def place(cell):
    bx = D.cells[cell]["bounds"]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    out = []
    # benches in the park, 2-3 m from real trees so they stand under crowns
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell
             and 6402 < p["x"] < 6428 and 1470 < p["y"] < 1596]
    r = rng(cell, "park")
    for p in sorted(trees, key=lambda q: q["y"]):
        if len(out) >= 5:
            break
        x, y = p["x"] + 2.2, p["y"] + 1.0
        if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]) or not _free(hs, x, y):
            continue
        out.append(("furniture/bench", x, y, ground(x, y) + _sf(cell, x, y), 90 + r.random() * 40 - 20, 1.0))
    for n, x, y, rot in (("furniture/bin_steel", 6416, 1545, 0), ("furniture/bin_steel", 6460, 1514, 0),
                         ("furniture/bench", 6462, 1516, 180), ("furniture/bench", 6418, 1490, 90),
                         ("trees/shrub", 6424, 1524, 0), ("trees/shrub", 6425.5, 1526, 0),
                         ("trees/shrub", 6406, 1512, 0), ("trees/shrub_b", 6407.5, 1514, 0),
                         ("trees/shrub", 6588, 1452, 0), ("trees/shrub", 6590.5, 1454, 0)):
        if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]) or not _free(hs, x, y):
            continue
        out.append((n, x, y, ground(x, y) + _sf(cell, x, y), rot, 1.0))
    yield from out