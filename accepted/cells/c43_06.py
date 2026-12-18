"""c43_06: hotel + sports halls off bul. Shipchenski prokhod.
Worn path along the hall fence, gravel round the huts, a crossing worn into the
lawn strip; benches and bins on the boulevard side, cars in the service court."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

BX = (6800, -400, 7000, -200)


def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def build(cell, m, lod):
    r = rng(cell, "hall")
    step = 2 if lod == 0 else 8
    # desire-lines: hall door to the boulevard pavement, hut to the service road
    for pts, w in (
        ([(6902, -220), (6916, -244), (6932, -268)], 1.0),
        ([(6836, -306), (6842, -318), (6846, -330)], 0.8),
        ([(6860, -208), (6872, -206), (6884, -206)], 0.7),
    ):
        m.drape("soil", LineString(pts).buffer(w, cap_style=2, join_style=2), 0.03, step)
    # gravel aprons round the switchgear huts and the container
    for c, rad in (((6950, -290), 2.6), ((6836, -306), 2.2), ((6846, -330), 2.4)):
        m.drape("gravel", Point(c).buffer(rad, resolution=8), 0.02, step)
    # old bitumen patch in the service court
    m.drape("asphalt_old", Point((6816, -293)).buffer(1.6, resolution=8), 0.015, step, color="#8b8b86")
    if lod == 0:
        for a, b in (((6916, -244), (6932, -268)), ((6842, -318), (6846, -330))):
            g = LineString([a, b])
            for t in (0.4,):
                p = g.interpolate(t)
                m.box("kerb", (p.x, p.y, ground(p.x, p.y) + 0.10), (0.9, 0.25, 0.14),
                      rot=r.uniform(0, 180), color="#a9a49a")


def place(cell):
    yield "furniture/bench_iron", 6872, -206, _z(cell, 6872, -206), 20, 1.0
    yield "furniture/bench_iron", 6902, -220, _z(cell, 6902, -220), 60, 1.0
    yield "furniture/bin_steel", 6876, -208, _z(cell, 6876, -208), 0, 1.0
    yield "furniture/bin_steel", 6933, -207, _z(cell, 6933, -207), 0, 1.0
    yield "furniture/cabinet", 6836, -306, _z(cell, 6836, -306), 45, 1.0
    yield "furniture/cabinet", 6950, -290, _z(cell, 6950, -290), 15, 1.0
    yield "furniture/container_green", 6846, -330, _z(cell, 6846, -330), 40, 1.0
    for x, y in ((6894, -203), (6898, -205), (6902, -215)):
        yield "furniture/bollard", x, y, _z(cell, x, y), 0, 1.0
    yield "trees/shrub", 6860, -215, _z(cell, 6860, -215), 0, 1.0
    yield "trees/shrub", 6896, -222, _z(cell, 6896, -222), 0, 1.1
    yield "vehicles/hatch", 6812, -290, _z(cell, 6812, -290), 45, 1.0
    yield "vehicles/punto", 6820, -296, _z(cell, 6820, -296), 45, 1.0