"""c42_15: the Camay Beach plaza (benches and bins around the pool, drinking fountain),
the Business Center Slatina front (bench, bin), the garage row apron (gravel, bin) and
a small fenced yard with a clothes line between the old Slatinska houses."""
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
    if not (bx[0] <= 6600 and bx[2] >= 6800):
        return
    step = 2 if lod == 0 else 4
    # gravel apron in front of the garage row
    g = shapely.LineString([(6714, 1464), (6730, 1458), (6746, 1452)]).buffer(2.0, cap_style=2, join_style=1)
    g = g.intersection(shapely.box(bx[0], bx[1], bx[2], bx[3]))
    m.drape("gravel", g, dz=.01, step=step)
    if lod == 1:
        return
    # small fenced yard with clothes line between the old houses and the garages
    x0, y0, x1, y1 = 6709.5, 1438.0, 6716.5, 1447.0
    posts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)]
    for (x, y) in posts:
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + 1.0)], .025, 5)
    for h in (.95, .6, .25):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            m.tube("metal", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .006, 4)
    a, b = (6710, 1443), (6716, 1443)
    for h in (1.75, 1.55):
        m.tube("metal", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .006, 4)


def place(cell):
    bx = D.cells[cell]["bounds"]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    spots = [
        # Camay Beach plaza, around the pool
        ("furniture/bench", 6648, 1548, 90), ("furniture/bench", 6660, 1538, 180),
        ("furniture/bench", 6678, 1548, 270), ("furniture/bench", 6662, 1572, 0),
        ("furniture/bin_steel", 6644, 1560, 0), ("furniture/bin_steel", 6682, 1566, 0),
        ("furniture/drinking_fountain", 6668, 1562, 0),
        # Business Center front, east side
        ("furniture/bench", 6652, 1580, 90), ("furniture/bin_steel", 6652, 1590, 0),
        # garage apron
        ("furniture/bin_steel", 6720, 1462, 0),
    ]
    for n, x, y, rot in spots:
        if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]):
            continue
        if not _free(hs, x, y):
            continue
        yield n, x, y, ground(x, y) + _sf(cell, x, y), rot, 1.0