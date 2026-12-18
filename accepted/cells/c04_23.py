"""Cell c04_23 (school quarter): the paved walk around the school yard (south strip
and east strip of the school plot, plus the walk along the north facade), two small
goals on the south strip, worn paths in the courts of бл.102/103 and between
бл.90/91, bins at the gates. Nothing tall in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths

# school yard walk + block courts: polyline, width, material, base tint
PATHS = [
    # school: gate from Найчо Цанов, along the south strip, up the east strip,
    # then west along the north facade of the school
    ([(-925, 3013), (-905, 3013), (-880, 3016), (-862, 3019), (-845, 3026),
      (-840, 3045), (-841, 3075), (-841, 3105), (-840, 3135), (-844, 3148),
      (-872, 3146), (-900, 3145), (-924, 3143)], 2.0, "paving_slab", "#c6c2b8"),
    # school: short walk down the west side of the building
    ([(-924, 3143), (-932, 3138), (-937, 3122), (-938, 3104), (-936, 3090)], 1.6, "paving_slab", "#c9c5bb"),
    # court between blk.103 and blk.102, link to the north-south street
    ([(-967, 3085), (-966, 3100), (-967, 3114)], 1.8, "paving_slab", "#c4c0b6"),
    ([(-966, 3100), (-958, 3102), (-953, 3104)], 1.6, "paving_slab", "#c6c2b8"),
    # court between blk.90 and blk.91, from the street north
    ([(-935, 3152), (-935, 3162), (-937, 3176), (-939, 3188)], 1.8, "paving_slab", "#c9c5bb"),
]

# small goals on the school's south strip, facing each other north-south
GOALS = [(-895.0, 3030.0), (-895.0, 3056.0)]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
GOAL_WHITE = "#dcdcd4"


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _goal(m, x, y, r):
    """A small school goal: two posts, a crossbar, two back stays. Faces north-south."""
    gz = ground(x, y)
    hw, h, back = 1.7, 1.5, 0.9
    for sx in (-1, 1):
        m.tube("metal", [(x + sx * hw, y, gz - 0.03), (x + sx * hw, y, gz + h)], 0.045, 6, GOAL_WHITE)
        m.tube("metal", [(x + sx * hw, y, gz + h), (x + sx * hw, y + back, gz - 0.03)], 0.03, 5, GOAL_WHITE)
    m.tube("metal", [(x - hw, y, gz + h), (x + hw, y, gz + h)], 0.045, 6, GOAL_WHITE)
    # a hint of net: three slack lines across the back
    for t in (0.33, 0.66):
        z = gz + h * (1 - t) - 0.08
        m.tube("metal_dark", [(x - hw + 0.1, y + back * t, z), (x + hw - 0.1, y + back * t, z)], 0.008, 4, "#8f8f88")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for x, y in GOALS:
            _goal(m, x, y, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -900.0, 3017.0, 180),         # school south walk, facing the pitch
        ("furniture/bin_steel", -880.0, 3019.0, 0),
        ("furniture/bin_steel", -862.0, 3022.0, 0),       # mid south strip
        ("furniture/bench", -837.0, 3092.0, 270),         # east strip walk, facing blk.53
        ("furniture/bin_steel", -845.0, 3145.0, 0),       # north-east corner of the school walk
        ("furniture/bike_rack", -843.0, 3033.0, 90),      # east strip gate
        ("furniture/bench", -967.0, 3098.0, 0),           # court blk.103 / blk.102
        ("furniture/bin_steel", -964.0, 3104.0, 40),
        ("furniture/bench_iron", -936.0, 3182.0, 0),      # court blk.90 / blk.91
        ("furniture/bin_steel", -933.0, 3176.0, 0),
        ("furniture/bike_rack", -938.0, 3170.0, 90),
        ("furniture/bin_steel", -983.0, 3015.0, 0),       # corner shop w312411929
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()