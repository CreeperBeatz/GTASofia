"""c44_00 - the old end of Mladost 1 along bul. Tsarigradsko shose: three low 1950s blocks
(bl. 121, 124, 125) with a shop row on bl. 124, a playground by bl. 121 and wide grass yards
between the blocks and the boulevard.

This file adds what the generic modules leave empty:
  build(cell, m, lod)  - worn dirt desire-lines the residents actually walk: shop doors to the
                         pavement, the playground gate to the service road, the post-office door
                         and the zebra by bl. 125 to their streets. lod 1 gets nothing.
  place(cell)          - the few pieces of street furniture this stretch never got mapped:
                         benches by the playground and on the boulevard pavement, a bin by the
                         shops, and a post box for PS Sofia 50 (the post office is in bl. 124).
Nothing is placed in traffic lanes or inside buildings; heights come from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
try:
    from ks import roads as R
except Exception:                                             # roads may be absent in some checks
    R = None

# ------------------------------------------------------------------ geometry of the place
# bl. 124 (w224202529): the long shop wall, edge 5, from (7078.5, -1564.8) to (7030.6, -1519.8),
# outward normal (0.685, 0.729) towards the boulevard; shops mapped at 20.0 / 31.7 / 57.9 m.
_SHOP_WALL = ((7078.5, -1564.8), (7030.6, -1519.8))
_SHOP_N = (0.685, 0.729)
_SHOPS_AT = (19.99, 31.69, 57.89)                             # Fantastiko, Sarai, Dobrev pharmacy
# post office PS Sofia 50 on edge 11, from (7027.6, -1537.3) to (7059.7, -1567.5), 9.0 m along,
# outward normal (-0.685, -0.728) towards the service road.
_POST_AT = (7034.1, -1543.4)
_POST_N = (-0.685, -0.728)
# bl. 125 (w166110893): medical centre "Harmonia", corner near (7083.3, -1583.4); zebra at
# (7091.3, -1565.7) on the pavement across the service entrance.
_PLAY = ((6995.54, -1559.04), (7006.65, -1569.12), (7012.79, -1562.38), (7001.68, -1552.32))

# the footway that runs along the boulevard side of the blocks: (7091, -1566) -> (7028, -1505)
_FOOT = ((7091.0, -1566.0), (7028.0, -1505.0))


def _door(at, wall, n, out=0.6):
    """A shop/office door point `at` metres along `wall`, stepped `out` m out of the facade."""
    (x0, y0), (x1, y1) = wall
    L = math.hypot(x1 - x0, y1 - y0)
    return (x0 + (x1 - x0) * at / L + n[0] * out, y0 + (y1 - y0) * at / L + n[1] * out)


def _desire_lines():
    """LineStrings of the paths people wear into the grass."""
    ls = []
    # shop doors -> across the grass and the parking strip to the pavement
    for at in _SHOPS_AT:
        a = _door(at, _SHOP_WALL, _SHOP_N, 0.8)
        b = (a[0] + _SHOP_N[0] * 13.0, a[1] + _SHOP_N[1] * 13.0)
        ls.append(LineString([a, b]))
    # post office door -> towards the service road
    ls.append(LineString([_POST_AT, (_POST_AT[0] + _POST_N[0] * 11.0, _POST_AT[1] + _POST_N[1] * 11.0)]))
    # playground gate (NE corner) -> the service road / residential street
    ls.append(LineString([(7011.5, -1560.5), (7003.5, -1545.0)]))
    # zebra by bl. 125 -> the corner entrance of the medical centre
    ls.append(LineString([(7090.5, -1566.5), (7084.0, -1581.0)]))
    return ls


# surface classes the paths may wear into, and the ones they must not cross
_WEAR = ("grass", "yard", "bare", "industrial", "parking")
_KEEP_OFF = ("pavement", "path_paved", "path_unpaved", "cycleway", "playground", "carriageway",
             "tram_bed", "water", "building", "cut", "steps", "pitch", "flowerbed", "wood")


def build(cell, m, lod):
    if lod > 0:                                                # far away: the terrain reads fine
        return
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    free = None
    for k in _WEAR:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            free = g if free is None else free.union(g)
    if free is None or free.is_empty:
        return
    busy = None
    for k in _KEEP_OFF:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            busy = g if busy is None else busy.union(g)
    room = sbox(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5)
    r = rng(cell, "desire")
    for i, ln in enumerate(_desire_lines()):
        q = ln.buffer(r.uniform(.8, 1.15), cap_style=2, resolution=4)
        q = q.intersection(free)
        if busy is not None and not q.is_empty:
            q = q.difference(busy)
        q = q.intersection(room)
        if q.is_empty or q.area < 2.5:
            continue
        # worn gravel, a touch lighter where the most feet pass
        tint = "#d9d3c6" if i % 2 else "#cfc9bb"
        m.drape("gravel", q, .10, 4, tint)
        if r.random() < .6 and lod == 0:                       # a darker mud patch at one end
            p = q.representative_point()
            m.drape("soil", p.buffer(r.uniform(1.0, 1.8)), .115, 3, "#e8e6e2")


def place(cell):
    """Benches, bins and the post box - only where a person would actually stand."""
    sf = surfaces(cell)
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    r = rng(cell, "furniture")

    def z_at(x, y):
        for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                      ("grass", .06), ("yard", .06), ("wood", .06), ("flowerbed", .06)):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return float(ground(x, y)) + dz
        return float(ground(x, y)) + .06

    def ok(x, y):
        if not (bx0 + 1 < x < bx1 - 1 and by0 + 1 < y < by1 - 1):
            return False
        if R is not None and R.in_lane(x, y, .25):
            return False
        for b in D.in_cell("buildings", cell):
            if b.poly().buffer(.4).contains(Point(x, y)):
                return False
        return True

    # bench at the playground gate, facing the swings
    x, y = 7004.2, -1553.6
    if ok(x, y):
        yield "furniture/bench_iron", x, y, z_at(x, y), math.degrees(math.atan2(-1560.7 - y, 7001.7 - x)), 1.0
        yield "furniture/bin_steel", x + 1.6, y + .9, z_at(x + 1.6, y + .9), r.uniform(0, 360), 1.0
    # two benches on the boulevard pavement in front of bl. 124 and by the zebra
    for (x, y, face) in ((7060.2, -1536.2, math.degrees(math.atan2(_SHOP_N[1], _SHOP_N[0]))),
                         (7088.0, -1563.2, -37.0)):
        if ok(x, y):
            yield "furniture/bench", x, y, z_at(x, y), face + r.uniform(-4, 4), .95 + .1 * r.random()
    # bin by the shop door of Fantastiko
    a = _door(_SHOPS_AT[0], _SHOP_WALL, _SHOP_N, 3.5)
    x, y = a
    if ok(x, y):
        yield "furniture/bin_steel", x, y, z_at(x, y), r.uniform(0, 360), 1.0
    # post box for PS Sofia 50, front towards the street
    x = _POST_AT[0] + _POST_N[0] * 2.0
    y = _POST_AT[1] + _POST_N[1] * 2.0
    if ok(x, y):
        yield "furniture/postbox", x, y, z_at(x, y), math.degrees(math.atan2(_POST_N[1], _POST_N[0])), 1.0