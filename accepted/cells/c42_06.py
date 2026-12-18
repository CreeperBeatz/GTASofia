"""c42_06: institute courtyards off Acad. Georgi Bonchev + service road.
Worn dirt desire-lines between the sheds and the institute doors, gravel aprons,
an oil-stained service yard; furniture and parked cars in the courts."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import ground, rng, surfaces

BX = (6600, -400, 6800, -200)


def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def build(cell, m, lod):
    r = rng(cell, "court")
    step = 2 if lod == 0 else 8
    # desire-lines: dirt worn by feet between service road and the shed / institute doors
    for pts, w in (
        ([(6654, -324), (6650, -320), (6644, -316)], 1.1),
        ([(6690, -278), (6696, -283), (6702, -288)], 0.9),
        ([(6767, -229), (6772, -224), (6778, -218)], 0.9),
    ):
        m.drape("soil", LineString(pts).buffer(w, cap_style=2, join_style=2), 0.03, step)
    # gravel aprons round the sheds and the transformer hut
    for c, rad in (((6738, -367), 3.0), ((6775, -358), 2.4), ((6660, -345), 2.2)):
        m.drape("gravel", Point(c).buffer(rad, resolution=8), 0.02, step)
    # oil stains on the service yard
    for c, rad in (((6700, -286), 1.4), ((6736, -360), 1.0)):
        m.drape("asphalt_old", Point(c).buffer(rad, resolution=8), 0.015, step, color="#8b8b86")
    if lod == 0:
        # kerb stones edging the desire-lines where they meet the paving
        for a, b in (((6650, -320), (6644, -316)), ((6696, -283), (6702, -288))):
            g = LineString([a, b])
            for t in (0.3, 0.7):
                p = g.interpolate(t)
                m.box("kerb", (p.x, p.y, ground(p.x, p.y) + 0.10), (0.9, 0.25, 0.14),
                      rot=r.uniform(0, 180), color="#a9a49a")


def place(cell):
    r = rng(cell, "courtprops")
    yield "furniture/bench_iron", 6656, -322, _z(cell, 6656, -322), 250, 1.0
    yield "furniture/bench_iron", 6672, -327, _z(cell, 6672, -327), 200, 1.0
    yield "furniture/bin_steel", 6644, -318, _z(cell, 6644, -318), 0, 1.0
    yield "furniture/bin_steel", 6700, -283, _z(cell, 6700, -283), 0, 1.0
    yield "furniture/bin_steel", 6766, -222, _z(cell, 6766, -222), 0, 1.0
    yield "furniture/cabinet", 6660, -345, _z(cell, 6660, -345), 20, 1.0
    yield "furniture/cabinet", 6742, -352, _z(cell, 6742, -352), 70, 1.0
    yield "furniture/container_green", 6752, -360, _z(cell, 6752, -360), 35, 1.0
    for x, y in ((6674, -333), (6668, -330), (6652, -331)):
        yield "furniture/bollard", x, y, _z(cell, x, y), 0, 1.0
    yield "trees/shrub", 6630, -310, _z(cell, 6630, -310), 0, 1.1
    yield "trees/shrub", 6636, -316, _z(cell, 6636, -316), 0, 0.9
    yield "vehicles/hatch", 6688, -280, _z(cell, 6688, -280), 115, 1.0
    yield "vehicles/saloon", 6700, -290, _z(cell, 6700, -290), 115, 1.0