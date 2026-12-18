"""Courtyard life in c56_-8 (zh.k Druzhba 2, blocks 268 / 271 / 305):
worn gravel paths people really take between the blocks, the playground, the bus stop,
a clothes line in the courtyard, low garden walls at the houses, benches under the trees,
concrete pads under the waste containers, small beds at the crossings."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5          # worn path width
WALK_Z = 0.03         # drape height of the worn path over the terrain
PAD_H = 0.08          # concrete pad under the containers
WALL_H = 0.55         # low garden wall
LINE_H = 2.0          # clothes line wire height

# worn paths: (points, width)
PATHS = [
    [(9471, -3193), (9458, -3186), (9449, -3170), (9446, -3152), (9438, -3138), (9428, -3131)],   # crossing -> around block 271 -> playground
    [(9428, -3131), (9425, -3122), (9429, -3112)],                                 # playground -> along the retail row
    [(9455, -3095), (9468, -3090), (9479, -3086)],                                 # courtyard trees -> service yard
    [(9511, -3189), (9521, -3181), (9531, -3177)],                                 # bus stop -> block 305 entrance
    [(9428, -3131), (9424, -3114), (9418, -3100)],                                 # playground -> along block 268
]
# concrete pads under the mapped waste containers
PADS = [(9539, -3151, 0), (9580, -3036, 90), (9462, -3122, 0)]
# clothes lines (posts + wire), lod 0 only
LINES = [[(9437, -3106), (9445, -3106)], [(9441, -3090), (9449, -3090)]]
# low garden walls around the little house gardens: list of wall segments (x0,y0,x1,y1)
WALLS = [
    (9470, -3128, 9488, -3128), (9470, -3128, 9470, -3123), (9488, -3128, 9488, -3123), (9482, -3123, 9488, -3123),
    (9470, -3123, 9476, -3123),   # gate gap between 9476 and 9482
]
# sand box by the playground
SANDBOX = (9421, -3136, 2.6)
# flower beds at the crossing corners (draped soil, shrubs planted by place())
BEDS = [(9525, -3148, 2.2), (9468, -3196, 2.0)]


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
    r = rng(cell, "courtyard")
    # worn paths on the terrain, both lods (cheap)
    for pts in PATHS:
        w = PATH_W
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2)
        m.drape("gravel", g, WALK_Z, step=2.0, color="#b9ad99")
    # flower beds: dark soil, a ring of shrubs comes from place()
    for x, y, rad in BEDS:
        m.drape("soil", Point(x, y).buffer(rad, 12), 0.05, step=2.0, color="#a5705c")
    if lod > 0:
        return
    # container pads
    for x, y, rot in PADS:
        z = ground(x, y)
        m.box("concrete", (x, y, z), (3.8, 2.4, PAD_H), rot, color="#b6b2aa")
    # clothes lines
    for p, q in LINES:
        z = ground(*p)
        for a in (p, q):
            m.tube("metal", [(a[0], a[1], ground(*a) - .1), (a[0], a[1], ground(*a) + LINE_H)], .03, 5)
        m.tube("metal_dark", [(p[0], p[1], z + LINE_H), (q[0], q[1], z + LINE_H - .12)], .007, 4)
        m.tube("metal_dark", [(p[0], p[1], z + LINE_H - .45), (q[0], q[1], z + LINE_H - .55)], .007, 4)
    # low garden walls
    for x0, y0, x1, y1 in WALLS:
        L = math.dist((x0, y0), (x1, y1))
        if L < .1: continue
        z = ground((x0 + x1) / 2, (y0 + y1) / 2)
        m.box("plaster", ((x0 + x1) / 2, (y0 + y1) / 2, z + WALL_H / 2 - .05), (L + .12, .12, WALL_H + .1),
              math.degrees(math.atan2(y1 - y0, x1 - x0)), color="#cfc6b4")
    # sand box: timber rim, sand inside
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
    # benches: under the courtyard trees and by the paths
    for x, y, rot in [(9424, -3128, 90), (9447, -3093, 0), (9517, -3179, 200), (9463, -3119, 0)]:
        if _free(x, y, bld, lane): out.append(("furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0))
    # bike racks at the two block entrances
    for x, y, rot in [(9444, -3142, 90), (9528, -3173, 200)]:
        if _free(x, y, bld, lane): out.append(("furniture/bike_rack", x, y, ground(x, y) + .13, rot, 1.0))
    # cafe terrace of the two restaurants on the corner (Сарай / Ta Fu Hao)
    for x, y in [(9516, -3029), (9521, -3028), (9518, -3026)]:
        if _free(x, y, bld, lane): out.append(("furniture/picnic_table", x, y, ground(x, y) + .13, 0, 1.0))
    # shrubs edging the flower beds
    for bx, by, rad in BEDS:
        for i in range(6):
            a = i / 6 * 2 * math.pi
            x, y = bx + math.cos(a) * (rad + .3), by + math.sin(a) * (rad + .3)
            if _free(x, y, bld, lane): out.append(("trees/shrub", x, y, ground(x, y) + .06, a * 57.3, .8))
    return out