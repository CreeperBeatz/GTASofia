"""c40_15: kv. Poduyane block courtyards, the basketball court dead-end, Okolchitsa
courtyard between the 1970s blocks and the small Bratovan yard. Worn paths, benches,
bins and one clothes line - what the generic modules leave empty."""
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


def build(cell, m, lod, ):
    bx = D.cells[cell]["bounds"]
    if not (bx[0] <= 6200 and bx[2] >= 6400):
        return
    step = 2 if lod == 0 else 4
    worn = [  # desire lines: [block entrances] -> [court / junction], metres
        [(6256, 1508), (6260, 1516), (6264, 1532), (6263, 1545), (6268, 1556)],
        [(6332, 1510), (6330, 1518), (6326, 1524)],
        [(6240, 1562), (6248, 1570), (6254, 1578)],
        [(6286, 1462), (6292, 1472), (6294, 1486), (6290, 1498)],
    ]
    for pts in worn:
        g = shapely.LineString(pts).buffer(.7, cap_style=2, join_style=1)
        g = g.intersection(shapely.box(bx[0], bx[1], bx[2], bx[3]))
        m.drape("soil", g, dz=.02, step=step)
    if lod == 1:
        return
    # clothes line in the Bratovan yard, east of the service road
    a, b = (6290, 1478), (6297, 1477)
    for (x, y) in (a, b):
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + 1.8)], .025, 5)
    for h in (1.75, 1.55):
        m.tube("metal", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .012, 4)
    # a few scattered flat stones at the court dead end
    r = rng(cell, "stones")
    for _ in range(6):
        x, y = 6326 + r.random() * 8, 1518 + r.random() * 10
        m.drape("concrete", Point(x, y).buffer(.35, resolution=1), dz=.025, step=1)


def place(cell):
    bx = D.cells[cell]["bounds"]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    sf = None
    spots = [  # bench, x, y, rot  - courtyards and court, under or near trees where there are any
        ("furniture/bench", 6256, 1520, 0), ("furniture/bench", 6256, 1540, 180),
        ("furniture/bench", 6325, 1531, 0), ("furniture/bench", 6336, 1531, 180),
        ("furniture/bench", 6246, 1556, 90), ("furniture/bench", 6288, 1560, 180),
        ("furniture/bench", 6287, 1464, 90),
        ("furniture/bin_steel", 6262, 1496, 0), ("furniture/bin_steel", 6330, 1516, 0),
        ("furniture/bin_steel", 6288, 1496, 0), ("furniture/bin_steel", 6246, 1573, 0),
    ]
    for n, x, y, rot in spots:
        if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]):
            continue
        if not _free(hs, x, y):
            continue
        yield n, x, y, ground(x, y) + _sf(cell, x, y), rot, 1.0