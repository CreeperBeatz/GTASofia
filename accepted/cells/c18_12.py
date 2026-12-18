"""c18_12 (УМБАЛ „Св. Екатерина“ + Княз Борис I west end): hospital campus details.
Worn paved walkways between the hospital blocks and their entrances, small planted
beds by the main entrance, benches and bins where people queue and wait.  The
sawtooth hall's helipad area is inside the hall outline, so no pad is drawn here."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c18_12"
BX = D.cells[CELL]["bounds"]
BOX = box(*BX)

PAV = "#c9c4b8"                # light concrete paving for the campus walkways


def _lane():
    """Drivable-lane buffer around this cell, to keep surfaces and props out of traffic."""
    near = BOX.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _houses():
    return shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL])


def _path(m, pts, w, mat="paving", dz=.05, lane=None, houses=None, color=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if lane is not None:
        g = g.difference(lane)
    if houses is not None:
        g = g.difference(houses)
    if not g.is_empty:
        m.drape(mat, g.intersection(BOX), dz, step=2, color=color)


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: the ground modules carry the distance view
    lane = _lane()
    hs = _houses()

    # ---- campus walkways: the two entrances of the first surgical block and the
    #      sawtooth hall's north door, linked along the building fronts
    _path(m, [(1974.4, 826.8), (1970, 834), (1966.7, 841.6)], 2.5, lane=lane, houses=hs)
    _path(m, [(1865.8, 842.2), (1880, 845), (1895, 850), (1910, 856), (1922, 862), (1929, 867.4)], 2.5, lane=lane, houses=hs)
    # north from the main entrance toward the second block / bus stop side
    _path(m, [(1929, 867.4), (1930, 880), (1930.5, 893), (1930, 901.7)], 2.2, lane=lane, houses=hs)
    # hall west door down to the little buildings and the parking side
    _path(m, [(1865.8, 842.2), (1866, 850), (1868, 858)], 2.0, lane=lane, houses=hs)
    # second surgical block: from the parking edge to its entrance
    _path(m, [(1846, 968), (1838, 974), (1830.1, 979.5)], 2.2, lane=lane, houses=hs)

    # ---- planted beds flanking the main entrance (1929, 867.4)
    r = rng(CELL, "beds")
    for sx, sy in [(-4.5, 1.5), (4.5, 1.5)]:
        bed = box(1929 + sx - 2.2, 867.4 + sy - 1.1, 1929 + sx + 2.2, 867.4 + sy + 1.1)
        bed = bed.intersection(BOX).difference(lane).difference(hs)
        if not bed.is_empty:
            m.drape("soil", bed, .1, step=2)


def place(cell):
    lane = _lane()
    hs = _houses()

    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))

    def put(name, x, y, rot, sc=1.0, dz=.05):
        if ok(x, y):
            yield name, x, y, float(ground(x, y)) + dz, rot, sc

    # ---- main entrance: two benches and a bin, facing the doors
    yield from put("furniture/bench", 1932.5, 869.5, 250)
    yield from put("furniture/bench", 1925.5, 869.5, 290)
    yield from put("furniture/bin_steel", 1931.0, 866.0, 0)

    # ---- hall north door: a bench for waiting relatives
    yield from put("furniture/bench", 1868.5, 844.0, 20)

    # ---- bus stop side (1929, 901.7): bench and bin at the pavement
    yield from put("furniture/bench", 1932.5, 900.0, 250)
    yield from put("furniture/bin_steel", 1926.0, 899.5, 0)

    # ---- shrubs in the entrance beds
    for x, y in [(1924.5, 868.9), (1927.0, 869.3), (1931.0, 868.9), (1933.5, 869.3)]:
        yield from put("trees/shrub", x, y, rng(x, y, "shrub").uniform(0, 360), rng(x, y, "shrsc").uniform(.8, 1.1), dz=.1)