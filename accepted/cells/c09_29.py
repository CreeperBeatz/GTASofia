"""c09_29: the dense middle of Zaharna fabrika - four staggered rows of 4-5fl brick blocks,
the two 8fl panel points (blk 44, 46) at the east, ДГ №158 „Зора" at the north-east corner.
Own geometry: worn gravel footpaths along the row gaps (where the grass is actually dead),
two clothes lines in the courtyards, the mapped playground at (107,4383) gets a worn spur.
Props: playground equipment (swing, slide, climbing frame), benches and waste containers
at the stair entrances of every row, bins by the kindergarten."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.3
CLOTH_H = 2.25
POST_COL = "#8a8f94"
WIRE_COL = "#c9c9c9"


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
    """One worn gravel path segment a->b, draped on the terrain."""
    line = LineString([a, b])
    strip = line.buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", strip, .035, 2)


def _cloth(m, a, b):
    """Two-post clothes line with two wires, as strung across every courtyard."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + CLOTH_H + .05)], .03, 5, POST_COL)
    for h in (CLOTH_H, CLOTH_H - .55):
        m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .006, 3, WIRE_COL)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(*bx)

    # ---- worn footpaths along the gaps between the staggered rows.
    # The rows sit at y~4211/4265/4306/4350 with the access road diagonal (Божана)
    # crossing at x~113/91/71, so the paths stop short of it.
    if cellbox.contains(Point(5, 4243)):
        _worn(m, (5, 4243), (65, 4243))          # gap between row 1 and row 2
    _worn(m, (25, 4298), (85, 4298))             # gap between row 2 and row 3
    _worn(m, (20, 4350), (65, 4350))             # gap north of row 3
    _worn(m, (13, 4198), (13, 4206), w=1.1)      # blk 9 entrance from the south road
    _worn(m, (51, 4198), (51, 4206), w=1.1)      # blk 10 entrance
    # spur to the mapped playground north-east of blk 41
    _worn(m, (100, 4378), (107, 4383), w=1.1)

    if lod > 0:
        return

    # ---- clothes lines in the courtyards (checked: clear of lanes and buildings)
    _cloth(m, (30, 4300), (50, 4300))            # between blk 26 and blk 27
    _cloth(m, (60, 4246), (75, 4248))            # between blk 10 and blk 18

    # ---- a few tyre-edged flower beds by the row-3 entrances, like the real yards
    r = rng(cell, "beds")
    for (fx, fy, ang) in [(24, 4296, 8), (62, 4346, -6)]:
        n = 6
        for i in range(n):
            t = i / (n - 1)
            x = fx + 7 * t * math.cos(math.radians(ang)) + r.uniform(-.2, .2)
            y = fy + 7 * t * math.sin(math.radians(ang)) + r.uniform(-.2, .2)
            m.revolve("rubber", [(.30, 0), (.34, .05), (.34, .16), (.30, .21)],
                      (x, y, ground(x, y) + .04), 8, "#3a3a3c")
        fb = shapely.geometry.Polygon([
            (fx - .5, fy - .5), (fx + 7 * math.cos(math.radians(ang)), fy + 7 * math.sin(math.radians(ang)) - .5),
            (fx + 7 * math.cos(math.radians(ang)) + .5, fy + 7 * math.sin(math.radians(ang)) + .5), (fx + .5, fy + .5)])
        m.drape("soil", fb, .10, 2)


def place(cell):
    r = rng(cell, "place")

    # ---- playground mapped at (107,4383): swing, slide, climbing frame + shade
    yield "furniture/swing", 104.3, 4378.4, surf_z(cell, 104.3, 4378.4), 35 + r.uniform(-4, 4), 1.0
    yield "furniture/slide", 109.2, 4385.2, surf_z(cell, 109.2, 4385.2), 210 + r.uniform(-4, 4), 1.0
    yield "furniture/climbing_frame", 106.2, 4389.6, surf_z(cell, 106.2, 4389.6), 120 + r.uniform(-6, 6), 1.0
    yield "furniture/bench", 101.6, 4381.0, surf_z(cell, 101.6, 4381.0), 60, .95 + .1 * r.random()
    yield "furniture/bin_steel", 111.8, 4382.6, surf_z(cell, 111.8, 4382.6), r.uniform(0, 360), 1.0

    # ---- waste container groups at the stair entrances (two per spot, as always)
    for (x, y, rot) in [(13, 4202, 90), (35, 4255, 0), (19, 4297, 90), (146, 4231, 0),
                        (140, 4352, 180), (160, 4325, 0), (2, 4338, 0), (95, 4330, -90), (189, 4200, 180)]:
        for i in range(2):
            xx, yy = x + 1.7 * i * math.cos(math.radians(rot + 90)), y + 1.7 * i * math.sin(math.radians(rot + 90))
            yield "furniture/container" if i else "furniture/container_green", \
                xx, yy, surf_z(cell, xx, yy), rot + r.uniform(-3, 3), 1.0

    # ---- benches: one per row, facing the yards
    for (x, y, rot) in [(73, 4271, 180), (45, 4285, 90), (78, 4300, 0), (80, 4348, 0),
                        (57, 4311, 270), (193, 4266, 180)]:
        yield "furniture/bench_iron", x, y, surf_z(cell, x, y), rot + r.uniform(-8, 8), .95 + .1 * r.random()

    # ---- stray bins
    for (x, y) in [(51, 4215), (13, 4204.5), (107, 4376.5)]:
        yield "furniture/bin_steel", x, y, surf_z(cell, x, y), r.uniform(0, 360), 1.0