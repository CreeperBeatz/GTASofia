"""Cell c22_23, west end of Krasno Selo: the shop row on Knyaz Boris I, the pond and
park in the middle, the market yards by Slivnica and the slab cluster in the east.

build()  - lod0 only: concrete waste pads in the back yards and two clotheslines,
           the things a Sofia yard actually has between the blocks.
place()  - street furniture and one small playground, every spot checked to stand
           on yard / pavement / parking, off the drivable lanes and outside the
           building footprints.
"""
import math
import shapely
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class _Site:
    """surface lookup + standing z for one cell (same rules as gen/props/furniture.py)"""

    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = shapely.Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y, c):
        return float(ground(x, y)) + _DZ.get(c, 0.0)


# concrete waste pads: x, y, angle deg, length, width
_PADS = [(2781, 3147, 90, 5.0, 3.0), (2669, 3132, 90, 4.6, 2.8),
         (2672, 3181, 0, 4.6, 2.8), (2694, 3004, 0, 5.0, 3.0)]
# clotheslines: two poles with one taut line between them
_LINES = [((2666.8, 3130.6), (2670.6, 3132.4)), ((2670.4, 3180.2), (2673.6, 3181.8))]


def build(cell, m, lod):
    if lod > 0: return                      # yard details are close-up stuff
    r = rng("c22_23", "yard")
    for x, y, ang, L, W in _PADS:
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + 0.075), (L, W, 0.05), ang,
              color=r.choice(["#a9a49a", "#b0aba1", "#a29d93"]))
    for (ax, ay), (bx, by) in _LINES:
        za, zb = float(ground(ax, ay)), float(ground(bx, by))
        for (px, py), pz in (((ax, ay), za), ((bx, by), zb)):
            m.box("metal_dark", (px, py, pz + 1.1), (0.07, 0.07, 2.2), 0)
        L = math.dist((ax, ay), (bx, by))
        ang = math.degrees(math.atan2(by - ay, bx - ax))
        m.box("metal_dark", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + 2.05),
              (L, 0.025, 0.025), ang)


# name, x, y, rotation deg: nothing here stands in a lane or inside a building
_ITEMS = [
    ("furniture/shelter", 2690, 3167, -90),          # bus shelter, open side to the road
    ("furniture/postbox", 2694, 3167.5, 180),
    ("furniture/bench", 2624, 3166.5, -90),          # shop-row benches face the street
    ("furniture/bench_iron", 2660, 3166.5, -90),
    ("furniture/bin_steel", 2652, 3167.5, 20),
    ("furniture/bike_rack", 2702, 3168, 0),
    ("furniture/bike_rack", 2655.5, 3167, 0),
    ("furniture/hydrant", 2665, 3165, 0),
    ("furniture/container", 2781, 3147, 90),         # east yard, on a concrete pad
    ("furniture/trashbag", 2782.4, 3147.6, 0),
    ("furniture/container_green", 2775, 3155, 0),
    ("furniture/bench", 2770, 3130, 180),
    ("furniture/picnic_table", 2775, 3144, 20),
    ("furniture/bench_iron", 2718, 3148, 90),
    ("furniture/bell_green", 2622, 3142, 0),
    ("furniture/cabinet", 2620, 3140, 0),
    ("furniture/cabinet_s", 2726, 3010, 90),
    ("furniture/bell_blue", 2729, 3012, 0),
    ("furniture/container_green", 2669, 3132, 90),   # west yard, on a concrete pad
    ("furniture/container", 2672, 3181, 0),          # north yard, on a concrete pad
    ("trees/shrub", 2672, 3129, 0),
    ("trees/shrub_b", 2664, 3134, 0),
    ("furniture/bin_steel", 2688, 3002, 0),          # market yards by Slivnica
    ("furniture/container", 2694, 3004, 0),
    ("furniture/trashbag", 2695.3, 3004.6, 0),
    ("furniture/slide", 2745, 3140, 180),            # small playground by the slabs
    ("furniture/swing", 2743.5, 3142.5, 90),
    ("furniture/bench", 2742, 3145, 90),
    ("furniture/bin_steel", 2744, 3144, 0),
    ("furniture/spring_rider", 2740, 3142, 0),
]


def place(cell):
    S = _Site(cell)
    for name, x, y, rot in _ITEMS:
        c = S.cls(x, y)
        if c in _BLOCK: continue
        if roads.in_lane(x, y, .25):                  # nothing stands in a traffic lane
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        c = S.cls(x, y)
        if c in _BLOCK: continue
        if not roads.prop_blocks_lane(name, x, y, rot, 1.0):
            yield name, x, y, S.z(x, y, c), rot, 0.92 + 0.16 * rng(round(x), round(y), "c22_23").random()