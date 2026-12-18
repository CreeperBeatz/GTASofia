"""c19_12 (Krasno Selo south, Цар Асен side): the little park and playground in the
south-east corner gets its sand bed, play equipment and benches (the map carries only a
playground point, the shared furniture module needs an area), plus worn paths and resting
places by the waste containers around the settlement."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c19_12"
BX = D.cells[CELL]["bounds"]
BOX = box(*BX)

PG = (2159.2, 871.0)             # the playground point from the map
SAND = box(2157.5, 869.0, 2167.5, 878.5)


def _lane():
    """Drivable-lane buffer around this cell, to keep surfaces and props out of traffic."""
    near = BOX.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _houses():
    return shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL])


def _path(m, pts, w, mat="gravel", dz=.04, lane=None, houses=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if lane is not None:
        g = g.difference(lane)
    if houses is not None:
        g = g.difference(houses)
    if not g.is_empty:
        m.drape(mat, g.intersection(BOX), dz, step=2)


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: the ground modules carry the distance view
    lane = _lane()
    hs = _houses()

    # ---- playground sand bed under the equipment
    sand = SAND.intersection(BOX).difference(lane).difference(hs)
    if not sand.is_empty:
        m.drape("sand", sand, .08, step=2)

    # ---- worn footpath from the park's west edge to the playground, and on past it
    _path(m, [(2143.0, 872.0), (2150.0, 873.0), (2156.5, 873.5), (2162.0, 874.0), (2167.0, 872.0)], 1.6, lane=lane, houses=hs)
    _path(m, [(2156.5, 873.5), (2153.0, 866.0), (2148.0, 858.0)], 1.4, lane=lane, houses=hs)

    # ---- garage w692377578: worn apron in front of the doors
    _path(m, [(2068, 836), (2080, 835.5), (2091, 836)], 4.0, mat="gravel", dz=.03, lane=lane, houses=hs)


def place(cell):
    lane = _lane()
    hs = _houses()

    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))

    def put(name, x, y, rot, sc=1.0, dz=.06):
        if ok(x, y):
            yield name, x, y, float(ground(x, y)) + dz, rot, sc

    # ---- playground set on the sand (tree at 2158.4, 871.7 stays clear)
    yield from put("furniture/slide", 2165.3, 872.3, 190, dz=.08)
    yield from put("furniture/swing", 2161.0, 876.8, 20, dz=.08)
    yield from put("furniture/spring_rider", 2165.0, 877.2, 250, dz=.08)
    yield from put("furniture/seesaw", 2159.6, 875.4, 60, dz=.08)

    # ---- park benches: one by the path, one at the south edge looking over the playground
    yield from put("furniture/bench_iron", 2151.5, 874.5, 95)
    yield from put("furniture/bench_iron", 2163.5, 864.0, 160)
    yield from put("furniture/bin_steel", 2153.5, 873.0, 0)

    # ---- resting places by the waste containers around the settlement
    yield from put("furniture/bench", 2045.2, 944.0, 200)
    yield from put("furniture/bench", 2124.6, 951.6, 20)
    yield from put("furniture/bench", 2090.6, 991.2, 310)
    yield from put("furniture/bench", 2190.0, 995.0, 130)