"""c12_18: бул. Константин Величков with its tram stops, the Зайчар flats, the
garage yards and the old town along Добри Желязков.

Worn gravel paths through the garage yards and the old-town lanes, benches on
the pavement by the tram stops. Nothing in a traffic lane, nothing inside a
building.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as RO

WORN = ("#b3a68f", "#aa9d88", "#bcae97")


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
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1, quad_segs=2)
    r = rng(pts[0][0], pts[0][1], "worn")
    m.drape("gravel", g, .085, 8 if lod else 4, r.choice(WORN))


def build(cell, m, lod):
    B = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- the garage yards: doors to the roads, and a path between the two rows
    _worn(m, [_door(B["w312322914"], 684, 2128), (686, 2140), (689, 2154)])
    _worn(m, [(691, 2163), (694, 2176), (697, 2189)])
    _worn(m, [_door(B["w312324543"], 630, 2040), (627, 2047)])

    # ---- the old town lane: from the service road past the houses to the south
    _worn(m, [(703, 2128), (702, 2142), (701, 2150), (709, 2158), (720, 2166), (731, 2174)])
    _worn(m, [(731, 2174), (742, 2180), (751, 2186)])

    # ---- Зайчар 252 and its neighbours to the service road
    _worn(m, [_door(B["w312324570"], 696, 2021), (699, 2021)])
    _worn(m, [_door(B["w312324556"], 692, 2048), (697, 2050)])


def place(cell):
    """Benches and a bin on the pavement by the tram stops; clutter by the garages."""
    r = rng("c12_18", "place")
    # ---- the east pavement along KV, between the two tram stops
    for bx, by in ((650, 2128.5), (663, 2127.0)):
        yield "furniture/bench", bx, by, ground(bx, by) + .13, 255 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", 656.5, 2127.5, ground(656.5, 2127.5) + .13, r.uniform(0, 360), 1.0
    # ---- a bike rack at бл. 6 (Зона Б-19), by the service road
    yield "furniture/bike_rack", 718.0, 2093.5, ground(718, 2093) + .13, 100 + r.uniform(-5, 5), 1.0
    # ---- the garage yard: bags that did not fit into the containers
    for bx, by in ((682.5, 2155.0), (683.0, 2158.0), (691.0, 2189.0)):
        yield "furniture/trashbag", bx, by, ground(bx, by) + .06, r.uniform(0, 360), .8 + .35 * r.random()
    # ---- one more bin where the old-town lane meets the service road
    yield "furniture/bin_stone", 703.5, 2131.0, ground(703.5, 2131) + .06, r.uniform(0, 360), 1.0
    # ---- the long empty stretch of pavement north of the stops: iron bench,
    #      postbox, drinking fountain, and a bench facing the Зайчар service road
    for bx, by, rot in ((652.0, 2158.0, 250), (661.0, 2196.0, 252)):
        yield "furniture/bench_iron", bx, by, ground(bx, by) + .13, rot + r.uniform(-6, 6), 1.0
    yield "furniture/postbox", 655.0, 2150.0, ground(655, 2150) + .13, 250 + r.uniform(-8, 8), 1.0
    yield "furniture/drinking_fountain", 648.5, 2136.0, ground(648.5, 2136) + .13, 70 + r.uniform(-6, 6), 1.0
    yield "furniture/bench", 704.3, 2031.5, ground(704.3, 2031.5) + .06, 243 + r.uniform(-8, 8), 1.0
    yield "furniture/bin_steel", 706.0, 2033.0, ground(706, 2033) + .06, r.uniform(0, 360), 1.0
    yield "furniture/container_green", 688.0, 2170.0, ground(688, 2170) + .06, 200 + r.uniform(-5, 5), 1.0