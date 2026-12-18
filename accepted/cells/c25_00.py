"""c25_00: the forest edge at the south of the quarter - two park service halls
behind a dirt track, two footpaths into the trees. What the modules leave empty
here is the trailhead: a board with a map, a bench and a bin where the track
ends, a rest point on the north path, a gravel pull-in for the track and one
small fenced garden by the halls.
"""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng, surfaces

HALL = (3237.7, -1429.7)          # the long hall, its yard side is south
TRAIL_HEAD = (3234, -1439)
NORTH_PATH_END = (3359, -1450)
GARDEN = [(3246, -1449), (3256, -1449), (3256, -1441), (3246, -1441)]   # fenced plot


def build(cell, m, lod):
    if lod > 0:
        return
    # gravel pull-in at the east end of the service track, draped on the ground
    cx, cy = 3328.0, -1405.5
    ring = [(cx + 5.5 * math.cos(a), cy + 3.2 * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
    m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + 0.05, color="#b7ac97")
    # worn widening where the two footpaths meet the track (0.045: 2.5 cm over the 0.02 gravel path)
    for pts in ([(3375, -1567), (3362, -1500), (3359, -1452)], [(3275, -1600), (3277, -1560), (3280, -1520)]):
        m.ribbon("soil", pts, 1.6, lambda xs, ys: ground(xs, ys) + 0.045, color="#98876c")
    # the little fenced garden: posts and two strands of wire
    z0 = ground(*GARDEN[0])
    for i in range(len(GARDEN)):
        p, q = GARDEN[i], GARDEN[(i + 1) % len(GARDEN)]
        n = max(2, int(math.dist(p, q) / 2.2))
        for k in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
            m.tube("wood", [(x, y, ground(x, y) - 0.1), (x, y, ground(x, y) + 1.0)], .035, 5, "#6b4a33")
        for h in (0.5, 0.9):
            m.tube("metal_dark", [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)], .008, 4, "#8b8f8c")


def place(cell):
    r = rng(cell, "c25_00p")
    x, y = TRAIL_HEAD
    yield "furniture/info_board", x + 2.0, y - 3.5, ground(x, y) + 0.06, 90, 1.0
    yield "furniture/bench", x + 5.0, y - 4.0, ground(x, y) + 0.06, 0, 1.0
    yield "furniture/bin_steel", x + 3.5, y - 4.5, ground(x, y) + 0.06, 0, 1.0
    yield "furniture/trashbag", x + 4.4, y - 5.0, ground(x, y) + 0.06, 30, 1.0
    x, y = NORTH_PATH_END
    yield "furniture/bench", x - 2.0, y + 1.0, ground(x, y) + 0.06, 200, 1.0
    yield "furniture/bin_steel", x - 1.0, y + 1.6, ground(x, y) + 0.06, 0, 1.0
    for i in range(4):                                  # shrubs in the fenced garden
        x, y = 3248 + r.uniform(0, 6), -1447 + r.uniform(0, 4)
        yield "trees/shrub", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(.9, 1.3)