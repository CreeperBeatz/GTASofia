"""Street and courtyard details for c57_-8 (towers 301/302, slab 306, Fantastico on bul. Prof. Tsvetan Lazarov):
worn paths from the crossings to the shop and the tower entrances, benches in the tower court,
concrete blocks as spare seating, a bike rack, the Kemper restaurant terrace, one flower bed."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5
WALK_Z = 0.03

PATHS = [
    [(9726, -3015), (9730, -3032), (9736, -3048), (9744, -3054)],   # crossing -> Fantastico front door
    [(9662, -3128), (9682, -3132), (9702, -3136)],                  # between towers 301/302 and the slabs
    [(9724, -3040), (9736, -3042)],                                 # towards Kemper
    [(9650, -3060), (9665, -3062), (9678, -3060)],                  # tower court, under the trees
    [(9780, -3066), (9768, -3062), (9756, -3058)],                  # crossing -> Fantastico parking
]
BEDS = [(9722, -3010, 2.0)]
BENCHES = [(9680, -3057, 0), (9705, -3133, 0), (9641, -3112, 0)]
BLOCKS = [(9672, -3060, 15), (9685, -3059, -10)]                    # concrete blocks, spare seats
PICNIC = [(9717, -3046), (9721, -3045)]
BIKE = [(9742, -3056, 90), (9676, -3062, 0)]


def _site(cell):
    import shapely
    sf = surfaces(cell)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    bld = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r.get("tunnel") and not r.get("bridge")
                              and R.line(r).intersects(near)]) or shapely.Point(1e9, 1e9)
    return sf, bld, lane


def _free(x, y, bld, lane):
    p = Point(x, y)
    return not lane.contains(p) and all(not g.contains(p) for g in bld)


def build(cell, m, lod):
    sf, bld, lane = _site(cell)
    for pts in PATHS:
        w = PATH_W
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2)
        m.drape("gravel", g, WALK_Z, step=2.0, color="#b9ad99")
    for x, y, rad in BEDS:
        m.drape("soil", Point(x, y).buffer(rad, 12), 0.05, step=2.0, color="#a5705c")


def place(cell):
    sf, bld, lane = _site(cell)
    out = []
    for x, y, rot in BENCHES:
        if _free(x, y, bld, lane): out.append(("furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0))
    for x, y, rot in BLOCKS:
        if _free(x, y, bld, lane): out.append(("furniture/block", x, y, ground(x, y) + .06, rot, 1.0))
    for x, y in PICNIC:
        if _free(x, y, bld, lane): out.append(("furniture/picnic_table", x, y, ground(x, y) + .13, 0, 1.0))
    for x, y, rot in BIKE:
        if _free(x, y, bld, lane): out.append(("furniture/bike_rack", x, y, ground(x, y) + .13, rot, 1.0))
    for bx, by, rad in BEDS:
        for i in range(6):
            a = i / 6 * 2 * math.pi
            x, y = bx + math.cos(a) * (rad + .3), by + math.sin(a) * (rad + .3)
            if _free(x, y, bld, lane): out.append(("trees/shrub", x, y, ground(x, y) + .06, a * 57.3, .8))
    return out