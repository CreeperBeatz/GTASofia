"""c18_10 - residential: worn soil paths through the old-house gardens on Милосърдна,
gravel paths and benches in the modern-block yard, a footpath and bench in the
north-west green, flowerbeds at two block entrances."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ground.areas import clump, FLOWERS

PATHS = [                             # worn shortcuts, house gardens first
    [(1852, 496), (1860, 500), (1868, 503)],
    [(1866, 497), (1874, 501), (1882, 504)],
    [(1884, 499), (1890, 503), (1897, 506)],
    [(1905, 522), (1913, 524), (1922, 527)],          # modern-block yard
    [(1913, 524), (1918, 530), (1921, 537)],
    [(1815, 505), (1822, 511), (1828, 517)],          # north-west green
]
BEDS = [sbox(1917.5, 525.5, 1922.5, 527.5), sbox(1908.0, 528.5, 1913.0, 530.5)]
BENCHES = [(1868.0, 503.0, -90.0), (1882.0, 504.5, -95.0),      # house row, towards the street
           (1913.0, 527.0, 90.0), (1922.0, 528.0, 75.0),        # modern-block yard
           (1826.0, 513.0, 15.0)]                               # north-west green
RACK = (1975.0, 500.0, 90.0)                                    # by the office on бул. Витоша


def _guards(cell):
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    from ks import roads as RO
    lanes = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    lane = shapely.union_all(lanes or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.cell == cell and b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "yard")
    step = 2.0 if lod == 0 else 4.0
    lane, hs = _guards(cell)
    keep = lane.union(hs)

    # worn paths: soil on grass/yard, gravel in the block yard
    for pts in PATHS:
        poly = LineString(pts).buffer(.8 if lod == 0 else .65, cap_style=2, join_style=2)
        for k, mat, dz in (("grass", "soil", .08), ("yard", "soil", .02), ("wood", "soil", .08)):
            g = sf.get(k)
            if g is None or g.is_empty: continue
            q = poly.intersection(g).difference(keep)
            if not q.is_empty and q.area > .5: m.drape(mat, q, dz, step)

    # flowerbeds at two modern-block entrances (only where the ground is soft)
    for bed in BEDS:
        q = bed.intersection(shapely.union_all([sf[k] for k in ("grass", "yard")
                                               if sf.get(k) is not None and not sf[k].is_empty]))
        q = q.difference(keep)
        if q.is_empty or q.area < 2: continue
        m.drape("soil", q, .10, step)
        if lod == 0:
            x0, y0, x1, y1 = q.bounds
            for i in range(max(4, int(q.area * 1.2))):
                x = r.uniform(x0 + .4, x1 - .4); y = r.uniform(y0 + .3, y1 - .3)
                if not q.contains(Point(x, y)): continue
                clump(m, x, y, ground(x, y) + .10, r.uniform(.45, .8), r.uniform(.2, .38), r.choice(FLOWERS))


def place(cell):
    lane, hs = _guards(cell)
    sf = surfaces(cell)
    BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
    DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": 0.0,
          "wood": .06, "path_unpaved": .02, "parking": 0.0}

    def cls(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.covers(Point(x, y)): return k
        return None

    def ok(x, y):
        p = Point(x, y)
        return not lane.contains(p) and not hs.contains(p) and cls(x, y) not in BLOCK

    for x, y, rot in BENCHES:
        if not ok(x, y): continue
        yield "furniture/bench", x, y, ground(x, y) + DZ.get(cls(x, y), 0.0), rot, .95 + .1 * rng(x, y, "b").random()
    x, y, rot = RACK
    if ok(x, y): yield "furniture/bike_rack", x, y, ground(x, y) + DZ.get(cls(x, y), 0.0), rot, 1.0