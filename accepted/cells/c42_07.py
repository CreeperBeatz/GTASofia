"""c42_07: institutes on bul. Shipchenski prokhod, village streets Vladovo / 592-ra.
Worn footpaths along the village lanes, gravel by the garages; benches, a postbox,
hydrant and shrubs on the village side, cars parked off the carriageway."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

BX = (6600, -200, 6800, 0)


def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def build(cell, m, lod):
    r = rng(cell, "village")
    step = 2 if lod == 0 else 8
    # worn footway along 592-ra and the Vladovo lane between the houses
    for pts, w in (
        ([(6744, -30), (6746, -20), (6750, 0)], 0.9),
        ([(6790, -140), (6795, -128), (6798, -118)], 0.7),
        ([(6730, -118), (6726, -114), (6722, -108)], 0.8),
    ):
        m.drape("soil", LineString(pts).buffer(w, cap_style=2, join_style=2), 0.03, step)
    # gravel by the garage row and the switchgear yard
    for c, rad in (((6790, -80), 2.4), ((6776, -66), 2.0)):
        m.drape("gravel", Point(c).buffer(rad, resolution=8), 0.02, step)
    # worn crossing of the yard in front of the hotel
    m.drape("soil", Point((6760, -160)).buffer(1.8, resolution=8), 0.03, step)
    if lod == 0:
        for a, b in (((6746, -20), (6750, 0)), ((6795, -128), (6798, -118))):
            g = LineString([a, b])
            p = g.interpolate(0.5)
            m.box("kerb", (p.x, p.y, ground(p.x, p.y) + 0.10), (0.9, 0.25, 0.14),
                  rot=r.uniform(0, 180), color="#a9a49a")


def place(cell):
    yield "furniture/bench_iron", 6786, -134, _z(cell, 6786, -134), 300, 1.0
    yield "furniture/bench_iron", 6752, -17, _z(cell, 6752, -17), 90, 1.0
    yield "furniture/bench_iron", 6730, -118, _z(cell, 6730, -118), 250, 1.0
    yield "furniture/bin_stone", 6784, -136, _z(cell, 6784, -136), 0, 1.0
    yield "furniture/bin_steel", 6753, -13, _z(cell, 6753, -13), 0, 1.0
    yield "furniture/postbox", 6786, -140, _z(cell, 6786, -140), 270, 1.0
    yield "furniture/hydrant", 6795, -145, _z(cell, 6795, -145), 0, 1.0
    yield "furniture/bollard", 6741, -13, _z(cell, 6741, -13), 0, 1.0
    yield "trees/shrub", 6786, -140, _z(cell, 6786, -140), 0, 1.0
    yield "trees/shrub", 6787, -138, _z(cell, 6787, -138), 0, 0.8
    yield "trees/thuja", 6788, -132, _z(cell, 6788, -132), 0, 0.8
    yield "vehicles/taxi", 6760, -60, _z(cell, 6760, -60), 70, 1.0
    yield "vehicles/saloon", 6770, -66, _z(cell, 6770, -66), 70, 1.0