"""c13_18: the Сердика courtyard, the Зона Б-19 towers and the Vladayska bank.

Hand-made details on top of the ground modules: worn gravel paths where the
residents actually walk (slab doors across the lawn to the footways, the
playground and basketball courts, the parking to the courts), and a row of
benches on the canal bank. Everything is draped on the terrain; nothing stands
in a traffic lane or inside a building.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as RO

WORN = ("#b3a68f", "#aa9d88", "#bcae97")      # trodden gravel tints, never fresh


def _door(b, x, y):
    """Point on the building outline nearest (x, y): where its door faces."""
    ring = list(b["ring"])
    best = None
    for a, c in zip(ring, ring[1:] + ring[:1]):
        L = LineString([a, c])
        q = L.interpolate(L.project(Point(x, y)))
        d = q.distance(Point(x, y))
        if best is None or d < best[0]:
            best = (d, (q.x, q.y))
    return best[1]


def _worn(m, pts, w=1.3, lod=0):
    """A worn path: gravel draping just above the grass, slightly tinted per run."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1, quad_segs=2)
    r = rng(pts[0][0], pts[0][1], "worn")
    m.drape("gravel", g, .085, 8 if lod else 4, r.choice(WORN))


def build(cell, m, lod):
    B = {b["id"]: b for b in D.in_cell("buildings", cell)}
    park = (935, 2051)                                   # the Сердика courtyard lawn

    # ---- Сердика courtyard: slab doors across the grass to the footways
    _worn(m, [_door(B["w23056562"], *park), (928, 2062), park, (912, 2046), (893, 2028)])
    _worn(m, [_door(B["w23056543"], *park), (952, 2040), (938, 2046), park, (920, 2055)])
    _worn(m, [_door(B["w23056573"], 866, 2045), (868, 2032), (866, 2044), (864, 2056)])

    # ---- playground, basketball courts and the private parking (west side)
    _worn(m, [(801, 2131), (810, 2122), (816, 2114), (818, 2110)])
    _worn(m, [(818, 2110), (826, 2101), (834, 2103), (837, 2107)])
    _worn(m, [(828, 2165), (829, 2145), (830, 2128), (830, 2120)])

    # ---- the towers: doors to the footway and the service road
    _worn(m, [_door(B["w167325332"], 840, 2150), (838, 2148)])
    _worn(m, [_door(B["w312328782"], 908, 2160), (916, 2156), (921, 2153)])


def place(cell):
    """Benches along the canal bank, a bin and racks at the slabs, one at the playground."""
    r = rng("c13_18", "place")
    river = LineString([(740, 2012), (784, 2044), (842, 2080), (954, 2147)])
    # ---- benches on the north-west bank, facing the water
    for t in (.28, .42, .56, .70, .84):
        x, y = river.interpolate(t, normalized=True).coords[0]
        bx, by = x - 1.9, y + 3.1                        # 3.6 m back from the water edge
        if RO.in_lane(bx, by, .3):
            continue
        rot = math.degrees(math.atan2(y - by, x - bx))   # front towards the river
        yield "furniture/bench", bx, by, ground(bx, by) + .06, rot + r.uniform(-5, 5), .95 + .1 * r.random()
    # ---- the courtyard: one more bin where the paths meet, racks at 18А
    yield "furniture/bin_steel", 929, 2054, ground(929, 2054) + .06, r.uniform(0, 360), 1.0
    for i in range(2):
        yield "furniture/bike_rack", 919 + i * 1.6, 2065.5, ground(919, 2065) + .13, 90 + r.uniform(-4, 4), 1.0
    # ---- the playground: a bench for the parents and a bin at the gate
    yield "furniture/bench", 816.0, 2109.0, ground(816, 2109) + .06, 250 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", 817.5, 2112.5, ground(817.5, 2112) + .06, r.uniform(0, 360), 1.0