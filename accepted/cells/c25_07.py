"""c25_07 - the park quarter "Славейковите дъбове" (Slaveykov oaks).

The park itself is mapped (grass area, benches, the memorial plaque, two sculptures,
the "Малък Пенчо" playground point). What the data has no surfaces for:
  - a gravel plaza under the memorial plaque and under the "Майка с дете" sculpture
  - worn dirt paths linking plaque - sculptures - playground - the bench rows
  - a sand pad under the playground (there is no leisure=playground area, so the
    shared props place no equipment there; this cell places the small set itself)
Everything else (trees, lamps, benches, bins) comes from the shared props.
"""
import math
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng
import ks.roads as R

# ---- sizes, metres ----------------------------------------------------------
PATH_W = 1.8          # worn footpath through the grass
PLAZA_R = 4.2         # gravel plaza around the memorial plaque
SCT_R = 3.2           # gravel plaza around the sculpture
SAND_W, SAND_L = 8.0, 11.0   # playground sand pad (across / along)
DZ = 0.09             # ground dressings sit 3 cm above the 0.06 grass drape (no flicker)

# the bench rows and landmarks, from the map data (fixed)
PLAQUE = (3290, -81)
SCULPT = (3317, -44)
PLAY = (3316, -99)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    # gravel plazas under the two landmarks
    m.drape("gravel", Point(*PLAQUE).buffer(PLAZA_R, quad_segs=12), DZ, 4, "#c9c4ba")
    m.drape("gravel", Point(*SCULPT).buffer(SCT_R, quad_segs=10), DZ, 4, "#c9c4ba")
    # sand under the playground
    x, y = PLAY
    m.drape("sand", sbox(x - SAND_W / 2, y - SAND_L / 2, x + SAND_W / 2, y + SAND_L / 2), DZ, 4, "#d8cfb8")
    if lod > 0:
        return
    # worn dirt paths: plaque -> playground, plaque -> sculpture -> east bench row,
    # south bench row, north walk into the park
    paths = [
        [PLAQUE, (3298, -88), (3307, -95), PLAY],
        [PLAQUE, (3299, -66), (3308, -53), SCULPT],
        [SCULPT, (3330, -39), (3345, -36), (3352, -35)],
        [(3304, -114), (3318, -108), (3332, -104)],
        [(3325, -30), (3321, -37), SCULPT],
    ]
    for p in paths:
        g = LineString(p).buffer(PATH_W / 2, cap_style=1, join_style=1, quad_segs=3)
        m.drape("soil", g, DZ, 4, "#b3a88f" if r.random() < .5 else "#a89d87")


def _ok(x, y):
    """nothing in a traffic lane"""
    return not R.in_lane(x, y, 0.3)


def place(cell):
    x, y = PLAY
    r = rng(cell, "play")
    # the small playground set, standing on the sand pad
    for name, px, py, rot in (("swing", x - 2.6, y + 1.2, 15 + r.uniform(-8, 8)),
                              ("slide", x + 2.4, y - 1.0, 195 + r.uniform(-8, 8)),
                              ("spring_rider", x + 0.4, y + 3.2, 160 + r.uniform(-15, 15))):
        if _ok(px, py):
            yield "furniture/" + name, px, py, ground(px, py) + DZ, rot, 0.8
    # benches the map has none of: at the plaque, at the playground, at the sculpture
    bx, by = PLAQUE[0] + 3.4, PLAQUE[1] - 2.6
    if _ok(bx, by):
        yield "furniture/bench", bx, by, ground(bx, by) + DZ, math.degrees(math.atan2(PLAQUE[1] - by, PLAQUE[0] - bx)), 1.0
    bx, by = 3311.0, -102.5                       # parents watch the playground
    if _ok(bx, by):
        yield "furniture/bench", bx, by, ground(bx, by) + DZ, math.degrees(math.atan2(PLAY[1] - by, PLAY[0] - bx)), 1.0
    bx, by = SCULPT[0] + 4.2, SCULPT[1] - 2.0     # face the sculpture from the path
    if _ok(bx, by):
        yield "furniture/bench_iron", bx, by, ground(bx, by) + DZ, math.degrees(math.atan2(SCULPT[1] - by, SCULPT[0] - bx)), 1.0
    # a couple of concrete blocks as extra seats by the sand
    for bx, by in ((3308.5, -98.0), (3322.5, -96.5)):
        if _ok(bx, by):
            yield "furniture/block", bx, by, ground(bx, by) + DZ, rng(bx, by, "blk").uniform(0, 180), 1.0
    # what the oaks are about: an info board at the plaque plaza
    bx, by = 3287.0, -84.0
    if _ok(bx, by):
        yield "furniture/info_board", bx, by, ground(bx, by) + DZ, math.degrees(math.atan2(PLAQUE[1] - by, PLAQUE[0] - bx)), 1.0