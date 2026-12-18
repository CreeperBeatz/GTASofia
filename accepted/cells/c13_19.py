"""c13_19: Царибродска, Димитър Петков and Три уши — the 2000s flats, the old
town houses, the ДГ №120 yard and the little park at the north-east corner.

Worn gravel paths connect the doorways to the pavements and cross the yard of
the kindergarten; the mapped playground point gets a small set of equipment,
a bench and a bin. Nothing in a traffic lane, nothing inside a building.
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

    # ---- the kindergarten yard: three doors and the gate to Димитър Петков
    _worn(m, [_door(B["w167325229"], 900, 2360), (898, 2358), (897, 2370), _door(B["w167325230"], 896, 2378)])
    _worn(m, [(898, 2358), (905, 2361), _door(B["w312327620"], 908, 2363)])
    _worn(m, [_door(B["w312327620"], 924, 2366), (930, 2366), (936, 2365)])

    # ---- Царибродска: the tower, the gym and the 2000s row face the road
    _worn(m, [_door(B["w743559230"], 830, 2235), (827, 2235)])
    _worn(m, [_door(B["w1174427735"], 845, 2352), (848, 2352)])
    _worn(m, [_door(B["w312322982"], 826, 2256), (829, 2257)])
    _worn(m, [_door(B["w1174427731"], 832, 2279), (835, 2280)])

    # ---- Зона Б-19 бл. 13-14 and Димитър Петков 111-113 to their pavements
    _worn(m, [_door(B["w167325258"], 977, 2228), (981, 2225)])
    _worn(m, [_door(B["w312322910"], 950, 2361), (947, 2362)])

    # ---- the old town: a few doorsteps to Три уши
    _worn(m, [_door(B["w312324575"], 866, 2306), (864, 2310)])
    _worn(m, [_door(B["w312324540"], 906, 2299), (908, 2302)])

    # ---- the little park at the corner: a step from the pavement to the benches
    _worn(m, [(948, 2392), (944, 2390)])
    # ---- the mapped playground point, off the service road by the parking
    _worn(m, [(931, 2223), (932, 2228), (933, 2231)])


def place(cell):
    """A small playground set at the mapped point, benches, bins, a board at the ДГ."""
    r = rng("c13_19", "place")
    px, py = 933, 2232                                   # the mapped playground
    z = ground(px, py) + .06
    yield "furniture/swing", px - 1.2, py - .6, z, 15 + r.uniform(-8, 8), .82
    yield "furniture/slide", px + 1.6, py + .8, z, 200 + r.uniform(-8, 8), .82
    yield "furniture/seesaw", px - .4, py + 2.2, z, 95 + r.uniform(-8, 8), .82
    yield "furniture/bench", px - 2.8, py + 1.2, z, 60 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", px + 2.6, py - 1.6, ground(px + 2.6, py - 1.6) + .06, r.uniform(0, 360), 1.0
    # ---- the corner park: two benches and a bin
    for bx, by, rot in ((944.5, 2389.5, 120), (944.0, 2391.5, 130)):
        yield "furniture/bench_iron", bx, by, ground(bx, by) + .06, rot + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", 945.5, 2392.0, ground(945.5, 2392) + .06, r.uniform(0, 360), 1.0
    # ---- the kindergarten gate: an info board and two bollards
    yield "furniture/info_board", 928.5, 2364.0, ground(928.5, 2364) + .13, 250 + r.uniform(-5, 5), 1.0
    for i in range(2):
        bx, by = 927.5 + i * 2.2, 2362.5
        if not RO.in_lane(bx, by, .3):
            yield "furniture/bollard", bx, by, ground(bx, by) + .13, 0, 1.0