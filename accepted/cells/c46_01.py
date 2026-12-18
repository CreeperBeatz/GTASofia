"""кв. Полигона, cell c46_01: the renovated 1968-83 side - бл. 11 and 4 towers, бл. 13
with its ground-floor shops (post office, cafe), the old 4- and 5-floor brick blocks and
the warehouse row. Hand details: the cafe's terrace on the pavement, worn desire lines
from the two private car parks and the playground to the pavements, a dirt path through
the mapped wood, a clothes line in the brick blocks' yard, and the street furniture
(nobody mapped a single bench or bin here)."""
import json
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks.data import D, DATA, ground, surfaces
from ks import roads as R

CAFE = ("w158919886", 6, 3.88)  # amenity=cafe on the panel block with the shops
POST = ("w158919886", 7, 12.28)  # amenity=post_office Gabco
YARD_LINES = (((7510, -1245), (7522, -1242)), ((7500, -1235), (7512, -1232)))   # clothes lines in the brick blocks' yards

_cache = {}


def _lanes(cell, grow=0.0):
    key = (cell, grow)
    if key not in _cache:
        _cache[key] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1 + grow, cap_style=2)
                                         for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    return _cache[key]


def _built(cell):
    if (cell, "b") not in _cache:
        _cache[(cell, "b")] = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    return _cache[(cell, "b")]


def _free(cell, x, y, gap=.4):
    if R.in_lane(x, y, .3):
        return False
    return not _built(cell).buffer(-gap).contains(Point(x, y))


def _open_segment(cell, a, b, clear=1.6):
    """True when nothing is built or driven between a and b."""
    if not _free(cell, *a) or not _free(cell, *b):
        return False
    line = LineString([a, b])
    if line.intersects(_built(cell).buffer(clear)):
        return False
    return not line.intersects(_lanes(cell))


def _path(m, cell, a, b, w=1.1, mat="soil", dz=.05, tint="#e8e6e2"):
    g = LineString([a, b]).buffer(w, cap_style=2).difference(_lanes(cell)).difference(_built(cell).buffer(.2))
    if g.is_empty or g.area < 1:
        return
    m.drape(mat, g, dz, 4, tint)


def _edge_point(cell, bid, edge, at):
    """Point `at` m along `edge` of the building ring, plus direction u and outward normal n."""
    b = next(bb for bb in D.in_cell("buildings", cell) if bb["id"] == bid)
    ring = b["ring"]; p, q = ring[edge % len(ring)], ring[(edge + 1) % len(ring)]
    L = math.dist(p, q); t = min(max(at / L, 0), 1)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    x, y = p[0] + ux * at, p[1] + uy * at
    return (x, y), (ux, uy), (uy, -ux)


def _door(cell, bid, out=3.0):
    """A point `out` m in front of the most street-facing non-party wall."""
    b = next(bb for bb in D.in_cell("buildings", cell) if bb["id"] == bid)
    edges = b["edges"]
    cands = [e for e in edges if (e.get("party") or 0) < .5 and e["len"] > 4]
    e = min(cands or edges, key=lambda e: e.get("road_dist") or 99)
    ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    n = e.get("normal") or (0, -1)
    return (p[0] + q[0]) / 2 + n[0] * out, (p[1] + q[1]) / 2 + n[1] * out


def _clothesline(m, cell, a, b):
    """Two steel poles, a wire and a few pieces of laundry - the yard of the old blocks."""
    if not _open_segment(cell, a, b, 1.2):
        return
    L = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for p in (a, b):
        m.box("metal_dark", (p[0], p[1], ground(*p) + 1.15), (.07, .07, 2.3))
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    m.box("metal_dark", (mx, my, ground(mx, my) + 2.24), (L, .03, .03), ang)
    for s, col, h in ((.22, "#a8483a", .78), (.48, "#e8e4da", .95), (.71, "#4a6a8c", .7)):
        x, y = a[0] + ux * L * s, a[1] + uy * L * s
        zt = ground(mx, my) + 2.22
        m.quad("fabric", (x, y, zt), (x + ux * .68, y + uy * .68, zt),
               (x + ux * .68, y + uy * .68, zt - h), (x, y, zt - h), color=col)


def build(cell, m, lod):
    if lod:
        return                                  # far tiles keep the clean mapped ground
    S = surfaces(cell)
    pav = S.get("pavement")
    built = _built(cell)

    # ---- the cafe terrace on the pavement in front of бл. 13, clear of any wheel
    danger = _lanes(cell, .8)
    (cx, cy), (ux, uy), (nx, ny) = _edge_point(cell, *CAFE)
    quad = lambda s, d: (cx + ux * (s - 3.5) + nx * d, cy + uy * (s - 3.5) + ny * d)
    poly = Polygon([quad(0, 0), quad(7, 0), quad(7, 3), quad(0, 3)])
    poly = poly.difference(danger).difference(built.buffer(.15))
    if not poly.is_empty and poly.area > 2:
        m.drape("paving", poly, .14, 4, "#d8d2c4")
        for s in (1.2, 3.5, 5.8):                       # wooden planters along the outer edge
            x, y = quad(s, 2.5)
            ang = math.degrees(math.atan2(uy, ux))
            foot = shapely.affinity.rotate(shapely.box(x - .43, y - .23, x + .43, y + .23), ang, (x, y))
            if poly.covers(foot) and not foot.intersects(danger) and _free(cell, x, y, .2):
                m.box("wood", (x, y, ground(x, y) + .14 + .26), (.85, .45, .52), ang, color="#8a6a48")

    # ---- desire lines where the ground is bare: the shops' door to the waste corner,
    #      the dirt track through the wood (the car parks and playground meet the pavement already)
    wood = S.get("wood")
    if wood is not None and not wood.is_empty:
        a, b = (7404, -1240), (7430, -1240)
        if wood.contains(Point(*a)) and wood.contains(Point(*b)):
            _path(m, cell, a, b, 1.0, tint="#eceae6")   # the dirt through the wood
    d = _door(cell, "w158919886", 3.0)
    q = R.push_out(*d, 1.0)
    if q:
        _path(m, cell, q, (7543.04, -1273.73), 1.0)     # shops door -> waste corner

    # ---- clothes lines in the yards of the old brick blocks
    for a, b in YARD_LINES:
        _clothesline(m, cell, a, b)


def place(cell):
    """Street furniture the map data does not contain for this cell."""
    S = surfaces(cell)
    pav = S.get("pavement")
    z = lambda x, y: ground(x, y) + (.13 if pav and pav.contains(Point(x, y)) else .02)

    # benches and a table in the wood
    wood = S.get("wood")
    if wood is not None and not wood.is_empty:
        for x, y, rot in ((7420, -1230, 200), (7425, -1250, 320)):
            if wood.contains(Point(x, y)) and _free(cell, x, y):
                yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
        x, y = 7430, -1240
        if wood.contains(Point(x, y)) and _free(cell, x, y):
            yield "furniture/picnic_table", x, y, z(x, y), 15, 1.0

    # benches by the playground
    pg = S.get("playground")
    if pg is not None and not pg.is_empty:
        c = pg.representative_point()
        for dx, dy, rot in ((-7, 1, 0), (1, -7.5, 90)):
            x, y = c.x + dx, c.y + dy
            if _free(cell, x, y):
                yield "furniture/bench", x, y, z(x, y), rot, .95

    # bins at the doors of the four occupied blocks (pushed out of the lane when the door faces the road)
    for bid in ("w158919886", "w363480899", "w224214653", "w1123181655"):
        x, y = _door(cell, bid, 5.0)
        q = R.push_out(x, y, 1.0) or (x, y)
        if _free(cell, *q):
            yield "furniture/bin_steel", q[0], q[1], z(*q), 0, 1.0

    # post box by the mapped post office, bike racks by the panel block's door
    (px, py), (ux, uy), (nx, ny) = _edge_point(cell, *POST)
    x, y = px + nx * 2.5, py + ny * 2.5
    q = R.push_out(x, y, .8) or (x, y)
    if _free(cell, *q):
        yield "furniture/postbox", q[0], q[1], z(*q), math.degrees(math.atan2(uy, ux)), 1.0
    x, y = _door(cell, "w158919886", 4.5)
    q = R.push_out(x, y, 1.0)
    if q and _free(cell, *q):
        yield "furniture/bike_rack", q[0], q[1], z(*q), 0, 1.0
        x2, y2 = q[0] + 1.4, q[1] + .3
        if _free(cell, x2, y2):
            yield "furniture/bike_rack", x2, y2, z(x2, y2), 0, 1.0

    # benches and a bin along the west pavement, facing the bare lawn
    for x, y, rot in ((7462, -1342, 300), (7440, -1360, 320)):
        if _free(cell, x, y):
            yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    x, y = 7471, -1331
    if _free(cell, x, y):
        yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # one bench facing the cafe terrace
    (cx, cy), (ux, uy), (nx, ny) = _edge_point(cell, *CAFE)
    x, y = cx + nx * 4.2, cy + ny * 4.2
    if _free(cell, x, y) and not _lanes(cell, .5).contains(Point(x, y)):
        yield "furniture/bench_iron", x, y, z(x, y), math.degrees(math.atan2(-ny, -nx)), 1.0