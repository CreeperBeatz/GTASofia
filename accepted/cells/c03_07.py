"""c03_07 - the Slavia ice rink quarter: a real playground where the map only has a
point (sand pad + kerb + equipment), worn paths from the footway to the gate and to
the rink, benches for waiting parents, bins and bike racks. The eight brick blocks,
the kindergarten and the pavements are the shared arch / ground modules."""
import math
from shapely.geometry import Point
from ks import D, ground, rng

PLAY = (-1092.0, -122.0)      # the mapped playground point
PLAY_R = 6.5                  # sand pad radius, m
KERB_H = .18
PLAY_DZ = .06


def _playground(m, lod):
    x, y = PLAY
    g = Point(x, y).buffer(PLAY_R, resolution=16)
    m.drape("sand", g, PLAY_DZ, 4, "#c09a66")
    if lod:
        return
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)],
            list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)


def _path(m, pts, w=1.1, tint="#d8d2c6"):
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .02, color=tint)


def build(cell, m, lod):
    _playground(m, lod)
    if lod:
        return
    # worn continuation of the footway that stops 5 m short of the playground
    _path(m, [(-1094, -111), (-1093.5, -114), (-1092.5, -116.5)])
    # trodden line from the rink gate down to the street footway
    _path(m, [(-1106, -56), (-1105, -60), (-1104, -64)], w=.9)
    # shortcut between the blocks along Хайдушко изворче
    _path(m, [(-1075, -148), (-1078, -140), (-1082, -132)], w=.8, tint="#e2ddd2")


def place(cell):
    from ks import ground as g
    x0, y0 = PLAY
    # a full small set on the sand, spread around the middle
    for name, dx, dy, rot in [("swing", -2.4, 1.4, 15), ("slide", 2.4, -1.0, 195),
                              ("climbing_frame", -.4, -3.8, 90), ("seesaw", -1.9, -2.4, 50),
                              ("spring_rider", 3.4, 2.4, 225)]:
        x, y = x0 + dx, y0 + dy
        yield f"furniture/{name}", x, y, float(g(x, y)) + PLAY_DZ, rot, 1.0
    # parents' benches at the edge of the pad, facing in
    for x, y, rot in [(-1086.5, -126.5, 315), (-1096.5, -117.0, 130)]:
        yield "furniture/bench", x, y, float(g(x, y)) + .05, rot, .95
    yield "furniture/bin_steel", -1095.5, -118.0, float(g(-1095.5, -118.0)) + .05, 40, 1.0
    # by the rink gate: bench, rack, bin
    yield "furniture/bench", -1103.0, -58.5, float(g(-1103.0, -58.5)) + .05, 150, .95
    yield "furniture/bike_rack", -1109.5, -58.0, float(g(-1109.5, -58.0)) + .05, 100, 1.0
    yield "furniture/bin_steel", -1108.0, -57.0, float(g(-1108.0, -57.0)) + .05, 320, 1.0