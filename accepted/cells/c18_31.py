"""Cell c18_31: the Илиянци / Рожен junction corner - the old warehouse on the service
road, the small restaurant with the OldSkulls club inside, and the "бул. Илиянци-подлеза"
bus stop on the pavement between them.

The bridges, the tram siding and its catenary come from the shared modules; the restaurant
box, its canopy and terrace tables from the retail module. This adds the club's street
door under the canopy (between two canopy posts), a notice board by its corner, the mapped
bus shelter with its bin, and a bollard line in front of the warehouse on the service
road."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads, Wall, cell_box

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

SHELTER = (1880.3, 4627.8, -32.0)          # mapped bus stop, open side toward the road
SHELTER_BIN = (1882.0, 4629.2)
BOARDS = [(1889.3, 4623.2, 305)]           # by the restaurant corner, facing the yard gate


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _guards(cid):
    bx = cell_box(cid).bounds
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"]
                              and roads.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _club_door(m):
    """The street door of the club: frame, glass and handle standing a few centimetres
    proud of the plaster wall (no opening is cut), between two canopy posts."""
    b = D.by_id["w259138526"]
    w = Wall(b.ring[1], b.ring[2], b.z0, b.z1)          # the road side, under the terrace canopy
    v0 = b.zg - b.z0
    u = 9.1
    m.panel("glass_shop", w, u - .82, v0 + .02, 1.64, 2.18, .04, "#5d6d76")
    for su in (u - .92, u + .83):                        # stiles
        m.block("metal_dark", w, su, v0, .09, 2.32, .05, .09, "#3a3e42")
    m.block("metal_dark", w, u - .92, v0 + 2.23, 1.84, .09, .05, .09, "#3a3e42")   # head
    x, y, _ = w.at(u - .55, 0, 0)
    m.tube("metal", [(x, y, b.zg + .75), (x, y, b.zg + 1.45)], .022, 6, "#8e9094")  # pull handle


def build(cell, m, lod):
    _club_door(m)


def place(cell):
    sf = surfaces(cell)
    lane, hs = _guards(cell)
    r = rng(cell, "place")
    bx = cell_box(cell).bounds

    def ok(x, y, no_lane=True):
        if not (bx[0] - 2 <= x <= bx[2] + 2 and bx[1] - 2 <= y <= bx[3] + 2):
            return False
        p = Point(x, y)
        if hs.contains(p):
            return False
        if no_lane and lane.contains(p):
            return False
        return _cls(sf, x, y) not in _BLOCK

    def z(x, y):
        return ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0)

    x, y, rot = SHELTER
    if ok(x, y):
        yield "furniture/shelter", x, y, z(x, y), rot, 1.0
    x, y = SHELTER_BIN
    if ok(x, y):
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    for x, y, rot in BOARDS:
        if ok(x, y):
            yield "furniture/info_board", x, y, z(x, y), rot + r.uniform(-5, 5), 1.0

    # bollards in front of the warehouse on the service road (edge 0)
    b = D.by_id["w1279123185"]
    w = Wall(b.ring[0], b.ring[1], b.z0, b.z1)
    for u in (5, 11, 17, 23, 28):
        x, y, _ = w.at(u, 0, 0)
        x += w.n[0] * 1.7; y += w.n[1] * 1.7
        if ok(x, y):
            yield "furniture/bollard", x, y, ground(x, y) + .02, r.uniform(0, 90), 1.0
    # waste container at the east corner of the warehouse
    x, y = 1966.0, 4603.0
    if ok(x, y):
        yield "furniture/container_green", x, y, ground(x, y), 122 + r.uniform(-5, 5), 1.0