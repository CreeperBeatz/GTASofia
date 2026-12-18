"""c08_29: the heart of Zaharna fabrika - the staggered rows of brick co-op blocks, the two-floor
house row (blk 48-55), ДГ №158... no: ДГ №179 at the west with its mapped fence loop and yard,
and the paved square "пл. Степан Радич" where the road cuts straight through.
Own geometry: the kindergarten fence (clipped to this cell, gate at the road head), a sandbox
in the kindergarten yard, worn gravel paths in the courtyards, one clothes line by blk 49.
Props: playground equipment in the kindergarten yard, benches on the square and at the
culture house, waste container groups at every stair entrance."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_H = 2.0           # kindergarten railing fence
POST_STEP = 2.6
RAIL_H = (.35, .95, 1.55)
FENCE_COL = "#5a6a5e"   # faded green
GATE_W = 3.0
PATH_W = 1.3
WOOD = "#8a6a48"


def _sf(cell):
    try:
        return surfaces(cell)
    except Exception:
        return {}


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "playground": .06, "pitch": .06, "path_unpaved": .02,
       "parking": 0.0, "bare": 0.0}


def surf_z(cell, x, y):
    for k, g in _sf(cell).items():
        if k in _DZ and g.contains(Point(x, y)):
            return ground(x, y) + _DZ[k]
    return ground(x, y) + .06


def _worn(m, a, b, w=PATH_W):
    line = LineString([a, b])
    m.drape("gravel", line.buffer(w / 2, cap_style=2, join_style=2), .035, 2)


def _sandbox(m, cx, cy):
    """Low timber frame with sand inside, as in every Soviet yard."""
    h = 1.5                        # half size
    bh = .22                       # board height
    z = ground(cx, cy) + .05
    m.box("wood", (cx, cy - h, z + bh / 2), (2 * h + .06, .06, bh), 0, WOOD)
    m.box("wood", (cx, cy + h, z + bh / 2), (2 * h + .06, .06, bh), 0, WOOD)
    m.box("wood", (cx - h, cy, z + bh / 2), (.06, 2 * h, bh), 0, WOOD)
    m.box("wood", (cx + h, cy, z + bh / 2), (.06, 2 * h, bh), 0, WOOD)
    m.drape("sand", shapely.geometry.box(cx - h + .08, cy - h + .08, cx + h - .08, cy + h - .08), .10, 2)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(*bx)

    # NOTE: the kindergarten loop fence w865671033 and the allotment fence
    # w865671032 are drawn by the shared gen/ground/barriers.py pass (they are
    # mapped barrier=fence lines); drawing them again here would double the wall.

    # ---- worn paths: kindergarten gate into the yard, the blk 15/23/24 courtyard lane,
    # and the short stretch by the culture house
    _worn(m, (-155, 4294), (-150, 4288), w=1.2)
    _worn(m, (-100, 4245), (-60, 4245))
    _worn(m, (-100, 4245), (-88, 4246), w=1.1)
    _worn(m, (-60, 4340), (-50, 4340), w=1.1)

    if lod > 0:
        return

    # ---- sandbox in the kindergarten yard
    _sandbox(m, -175, 4281)

    # ---- clothes line in the blk 24 / blk 49 courtyard (checked clear of lanes)
    a, b = (-88, 4246), (-75, 4244)
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + 2.3)], .03, 5, "#8a8f94")
    for h in (2.2, 1.65):
        m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .006, 3, "#c9c9c9")


def place(cell):
    r = rng(cell, "place")

    # ---- kindergarten yard playground (all spots checked clear)
    yield "furniture/swing", -180, 4280, surf_z(cell, -180, 4280), 115 + r.uniform(-5, 5), 1.0
    yield "furniture/slide", -177, 4277, surf_z(cell, -177, 4277), 300 + r.uniform(-5, 5), 1.0
    yield "furniture/climbing_frame", -183, 4283, surf_z(cell, -183, 4283), 25 + r.uniform(-6, 6), 1.0
    yield "furniture/bench", -178, 4284, surf_z(cell, -178, 4284), 200, .95 + .1 * r.random()
    yield "furniture/bin_steel", -184, 4278, surf_z(cell, -184, 4278), r.uniform(0, 360), 1.0

    # ---- the square: benches facing the culture house, and one by the blk 31 corner
    yield "furniture/bench_iron", -45, 4300, surf_z(cell, -45, 4300), 90 + r.uniform(-8, 8), .95 + .1 * r.random()
    yield "furniture/bench_iron", -71, 4336, surf_z(cell, -71, 4336), 0 + r.uniform(-8, 8), .95 + .1 * r.random()
    yield "furniture/bench_iron", -95, 4300, surf_z(cell, -95, 4300), 270 + r.uniform(-8, 8), .95 + .1 * r.random()
    yield "furniture/bench_iron", -125, 4288, surf_z(cell, -125, 4288), 90 + r.uniform(-8, 8), .95 + .1 * r.random()
    yield "furniture/bin_steel", -43, 4298, surf_z(cell, -43, 4298), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -69, 4334, surf_z(cell, -69, 4334), r.uniform(0, 360), 1.0

    # ---- waste container groups at the stair entrances (two per spot)
    for (x, y, rot) in [(-60, 4218, 0), (-77, 4260, 90), (-130, 4286, 0), (-138, 4348, 180),
                        (-55, 4243, 90), (-98, 4204, 180), (-3, 4242, 90)]:
        for i in range(2):
            xx, yy = x + 1.7 * i * math.cos(math.radians(rot + 90)), y + 1.7 * i * math.sin(math.radians(rot + 90))
            yield "furniture/container" if i else "furniture/container_green", \
                xx, yy, surf_z(cell, xx, yy), rot + r.uniform(-3, 3), 1.0
    yield "furniture/bin_steel", -58, 4220, surf_z(cell, -58, 4220), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -75, 4262, surf_z(cell, -75, 4262), r.uniform(0, 360), 1.0