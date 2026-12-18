"""c26_02: the corner where the city meets the forest - a round retail block by
the car park, a shop kiosk, service halls, a two-storey house at the tree line
and the lake with its footway. What the modules leave empty: benches on the
lake shore looking at the water, a wooden platform at the west end of the lake,
bollards between the car park and the footway, bins, and a small fenced yard
with shrubs behind the house.
"""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng, surfaces

LAKE_BENCHES = [(3440, -1134, 60), (3455, -1128, 70), (3470, -1122, 45), (3483, -1112, 20)]
DECK = (3428.5, -1118.5)                 # viewing platform at the west end of the lake
# a line of bollards on the parking side of the service road, 3.3 m south of its centre line
BOLLARDS = [(3440.7, -1016.9), (3452.9, -1011.6), (3465.2, -1006.4), (3477.4, -1001.1)]
YARD = [(3522.5, -1058), (3526.5, -1058), (3526.5, -1052), (3522.5, -1052)]   # fenced plot east of the house
KIOSK_BENCH = (3458.0, -1138.0, 150)     # bench SW of the kiosk, looking at the lake
KIOSK_SHRUBS = [(3455.0, -1141.0), (3457.5, -1143.0), (3454.5, -1140.5)]


def build(cell, m, lod):
    if lod > 0:
        return
    # wooden platform over the water at the west end of the lake
    x, y = DECK
    zg = ground(x, y)
    m.box("wood", (x, y, zg - 0.15), (3.4, 2.2, 0.12), rot=15, color="#86643f")
    for dx, dy in ((-1.5, -0.9), (1.5, -0.9), (-1.5, 0.9), (1.5, 0.9)):
        px, py = x + dx * math.cos(math.radians(15)) - dy * math.sin(math.radians(15)), \
                 y + dx * math.sin(math.radians(15)) + dy * math.cos(math.radians(15))
        m.tube("wood", [(px, py, zg - 1.6), (px, py, zg - 0.15)], .07, 6, "#6b4a33")
    m.tube("wood", [(x - 1.6, y - 1.0, zg + 0.55), (x + 1.6, y + 0.6, zg + 0.75)], .03, 5, "#6b4a33")
    # fenced yard behind the house: posts and two strands of wire
    for i in range(len(YARD)):
        p, q = YARD[i], YARD[(i + 1) % len(YARD)]
        n = max(2, int(math.dist(p, q) / 2.2))
        for k in range(n + 1):
            xx, yy = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
            m.tube("wood", [(xx, yy, ground(xx, yy) - 0.1), (xx, yy, ground(xx, yy) + 1.0)], .035, 5, "#6b4a33")
        for h in (0.5, 0.9):
            m.tube("metal_dark", [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)], .008, 4, "#8b8f8c")


def place(cell):
    r = rng(cell, "c26_02p")
    for x, y, rot in LAKE_BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, ground(x, y) + 0.13, 0, 1.0
    yield "furniture/bin_steel", 3469, -1040, ground(3469, -1040) + 0.06, 0, 1.0
    yield "furniture/bin_steel", 3432, -1101, ground(3432, -1101) + 0.06, 0, 1.0
    yield "furniture/bike_rack", 3447, -1082, ground(3447, -1082) + 0.06, 90, 1.0
    x, y, rot = KIOSK_BENCH
    yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0
    yield "furniture/trashbag", 3452, -1044, ground(3452, -1044) + 0.06, 40, 1.0
    yield "furniture/trashbag", 3503, -1030, ground(3503, -1030) + 0.06, 120, 1.0
    for i in range(5):                                  # shrubs in the house yard
        x, y = 3523 + r.uniform(0, 3), -1057 + r.uniform(0, 4)
        yield "trees/shrub", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(.9, 1.3)
    for bx, by in KIOSK_SHRUBS:                        # a few shrubs by the kiosk
        x, y = bx + r.uniform(-.35, .35), by + r.uniform(-.35, .35)
        yield "trees/shrub", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(.8, 1.1)