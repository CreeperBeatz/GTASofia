"""c56_04: workshops and warehouses off Podporuchik Yordan Todorov / the service road.
Details: worn gravel paths between the shops of the yard, a fenced little garden with a
clothes line at the old house, an MTP transformer box by the big hall, bins and containers
by the workshop doors."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "flowerbed": .06, "yard": .06, "industrial": .02, "bare": .0, "parking": .0}


def _site(cell):
    sf = surfaces(cell)
    blocks = [b.poly() for b in D.buildings if b.cell == cell]
    lanes = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("service", "secondary", "primary", "residential", "unclassified", "pedestrian")]

    def cls(x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, p): return k
        return None

    def ok(x, y):
        c = cls(x, y)
        if c is None or c in _BLOCK or R.in_lane(x, y, .35): return False
        p = Point(x, y)
        return not any(shapely.covers(b, p) for b in blocks)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y) or "", 0.0)

    return cls, ok, z, blocks, lanes


def _path(m, pts, blocks, lanes, w=1.2):
    g = LineString(pts).buffer(w, cap_style=2, join_style=2)
    for b in list(blocks) + lanes:
        g = g.difference(b)
    parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 2]
    if parts:
        m.drape("gravel", shapely.union_all(parts), dz=.085, step=2.0, color="#b0a48c")


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "c56")

    # ---- worn gravel paths through the yard: road -> office -> between the blocks -> workshop 764
    _path(m, [(9503, -758), (9505, -746), (9508, -734)], blocks, lanes)
    _path(m, [(9508, -734), (9518, -729), (9530, -727)], blocks, lanes)
    _path(m, [(9506, -706), (9508, -716), (9508, -734)], blocks, lanes, w=1.0)   # house door to the yard

    # ---- low fence + clothes line at the old house (9501..9514, -706..-694), yard to the south
    fx0, fx1, fy = 9499.5, 9516.5, -690.5
    zg = z(9508, fy)
    posts = []
    x = fx0
    while x <= fx1 + .01:
        posts.append(x); x += 1.7
    for px in posts:
        if ok(px, fy):
            m.box("wood", (px, fy, zg + .55), (.09, .09, 1.1), 0, "#7a6248")
    for (a, b) in zip(posts, posts[1:]):
        if a == fx0: continue                                    # gate gap at the west end
        for h in (.45, .95):
            m.box("wood", ((a + b) / 2, fy, zg + h), (b - a, .05, .05), 0, "#8a7258")
    # clothes line: two steel posts, one wire (north yard, behind the house)
    for cx in (9504.0, 9508.5):
        if ok(cx, -687.5):
            m.tube("metal_dark", [(cx, -687.5, zg + .55), (cx, -687.5, zg + 2.75)], .03, 5, "#6d7276")
    if ok(9504, -687.5) and ok(9508.5, -687.5):
        m.tube("metal", [(9504, -687.5, zg + 2.7), (9508.5, -687.5, zg + 2.7)], .012, 4, "#9aa0a2")

    # ---- raised flower bed by the house, north side
    bed = sbox(9505.5, -693.6, 9511.5, -691.8)
    zb = z(9508, -692.5)
    m.prism("kerb", list(bed.exterior.coords)[:-1], zb, zb + .3, [], color="#a9a49a")
    m.drape("soil", bed, dz=.32, step=1.0, color="#5d5346")

    # ---- MTP transformer box south of the big hall, door to the road
    tx, ty = 9508.0, -774.0
    if ok(tx, ty):
        zt = z(tx, ty)
        m.box("concrete", (tx, ty, zt + 1.15), (2.4, 1.7, 2.3), 0, "#b3aea2")
        m.quad("metal_dark", (tx - .45, ty - .86, zt + .05), (tx + .45, ty - .86, zt + .05), (tx + .45, ty - .86, zt + 1.85), (tx - .45, ty - .86, zt + 1.85), "#565b5e")
        m.tube("concrete", [(tx + .8, ty + .5, zt + 2.3), (tx + .8, ty + .5, zt + 3.1)], .09, 6, "#9b978d")


def place(cell):
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "prop")

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y):
            found = None
            for rad in (1.5, 3.0, 4.5):
                for k in range(8):
                    a = math.radians(k * 45)
                    xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                    if ok(xx, yy): found = (xx, yy); break
                if found: break
            if not found: return
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # grey waste containers by the workshop doors, long side to the building
    for (x, y, rot) in ((9533, -731, 0), (9536.5, -731, 0), (9549, -799, 0), (9552.5, -799, 0)):
        yield from put("furniture/container_green", x, y, rot + r.uniform(-3, 3))
    for (x, y) in ((9541, -799),):
        yield from put("furniture/container", x, y, r.uniform(-3, 3))

    # bins and a bench at the office entrance
    for (x, y) in ((9509, -752), (9503, -752)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))
    yield from put("furniture/bench_iron", 9506, -754, 180 + r.uniform(-6, 6), .97)

    # shrubs: the house bed, the second house, a couple loose in the yard
    for (x, y, s) in ((9507, -702.6, .8), (9509.5, -702.6, .7), (9575, -767, .9), (9520, -742, .8), (9546, -735, .7)):
        yield from put("trees/shrub", x, y, r.uniform(0, 360), s)

    # a trashbag by the containers - collection day
    yield from put("furniture/trashbag", 9534.6, -729.6, r.uniform(0, 360), .9)