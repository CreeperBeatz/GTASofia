"""Courtyard details for c56_-9 (blocks 308/309/310/310A/308A, Kaiaka restaurant, the two playgrounds):
worn gravel paths between the blocks and to the playgrounds, benches, a clothes line, a sand box,
low garden walls at block 278B, the Kaiaka terrace tables, concrete pad under the containers."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5
WALK_Z = 0.03
PAD_H = 0.08
WALL_H = 0.55
LINE_H = 2.0

PATHS = [
    [(9500, -3296), (9515, -3300), (9530, -3296), (9545, -3288), (9553, -3283)],   # south of block 308 -> playground
    [(9500, -3296), (9490, -3288), (9480, -3289)],                                 # court -> west footway
    [(9460, -3228), (9446, -3222), (9432, -3218)],                                 # bus stop -> Kaiaka
    [(9500, -3324), (9516, -3318), (9530, -3314)],                                 # 308A court -> towards the service hut
]
PADS = [(9498, -3234, 0)]
LINES = [[(9510, -3299), (9518, -3299)]]
WALLS = [
    (9406, -3280, 9420, -3280), (9406, -3280, 9406, -3275), (9420, -3280, 9420, -3275),
    (9414, -3275, 9420, -3275), (9406, -3275, 9410, -3275),
]
SANDBOX = (9556, -3288, 2.6)
BEDS = [(9494, -3212, 1.8), (9437, -3294, 2.0)]
BENCHES = [(9549, -3281, 90), (9522, -3294, 0), (9477, -3351, 0), (9462, -3231, 90)]
PICNIC = [(9417, -3230), (9421, -3229), (9419, -3227)]
BIKE = [(9577, -3246, 90), (9500, -3326, 0)]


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
    if lod > 0:
        return
    for x, y, rot in PADS:
        z = ground(x, y)
        m.box("concrete", (x, y, z), (3.8, 2.4, PAD_H), rot, color="#b6b2aa")
    for p, q in LINES:
        z = ground(*p)
        for a in (p, q):
            m.tube("metal", [(a[0], a[1], ground(*a) - .1), (a[0], a[1], ground(*a) + LINE_H)], .03, 5)
        m.tube("metal_dark", [(p[0], p[1], z + LINE_H), (q[0], q[1], z + LINE_H - .12)], .007, 4)
        m.tube("metal_dark", [(p[0], p[1], z + LINE_H - .45), (q[0], q[1], z + LINE_H - .55)], .007, 4)
    for x0, y0, x1, y1 in WALLS:
        L = math.dist((x0, y0), (x1, y1))
        if L < .1: continue
        z = ground((x0 + x1) / 2, (y0 + y1) / 2)
        m.box("plaster", ((x0 + x1) / 2, (y0 + y1) / 2, z + WALL_H / 2 - .05), (L + .12, .12, WALL_H + .1),
              math.degrees(math.atan2(y1 - y0, x1 - x0)), color="#cfc6b4")
    x, y, s = SANDBOX
    z = ground(x, y)
    t = .12
    m.box("wood", (x, y - s / 2 + t / 2, z + .14), (s, t, .28), color="#8a6f52")
    m.box("wood", (x, y + s / 2 - t / 2, z + .14), (s, t, .28), color="#8a6f52")
    m.box("wood", (x - s / 2 + t / 2, y, z + .14), (t, s - 2 * t, .28), color="#8a6f52")
    m.box("wood", (x + s / 2 - t / 2, y, z + .14), (t, s - 2 * t, .28), color="#8a6f52")
    m.quad("sand", (x - s / 2 + t, y - s / 2 + t, z + .22), (x + s / 2 - t, y - s / 2 + t, z + .22),
           (x + s / 2 - t, y + s / 2 - t, z + .22), (x - s / 2 + t, y + s / 2 - t, z + .22))


def place(cell):
    sf, bld, lane = _site(cell)
    out = []
    for x, y, rot in BENCHES:
        if _free(x, y, bld, lane): out.append(("furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0))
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