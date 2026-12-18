"""c55_-2: the courtyard of the Druzhba 1 towers and bl. 80 between the service roads.
The shared modules leave the ground between the stairwells bare concrete and the
mapped playground point empty; here: worn gravel footpaths from the two mapped
staircase entrances towards the service road, a sand pad with the playground set
the point names, benches by the stairwells and at the playground, shrubs edging
the pad, and the little transformer hut every panel yard has at its corner."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "flowerbed": .06, "yard": .06, "industrial": .02, "bare": .0, "parking": .0}

# staircases of bl. 124 (w167327028), mapped on edge 3 at 12.44 m and 38.86 m;
# the wall's outward normal is (-0.84, +0.54)
_TOWER_DOORS = ((9292.2, -1923.2), (9277.9, -1945.4))
_TOWER_N = (-0.84, 0.543)
_PLAY = (9249.33, -1914.41)                      # D.points leisure=playground
_PAD_R = 5.0                                     # sand pad radius, m


def _site(cell):
    sf = surfaces(cell)
    blocks = [b.poly() for b in D.buildings if b.cell == cell]
    lanes = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("service", "secondary", "primary",
                                                                "residential", "unclassified", "pedestrian", "track")]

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


def _hut(m, x, y, rot, r):
    """one flat's worth of concrete: a 2.6 x 2.0 x 2.4 m substation box with a door"""
    zg = float(ground(x, y))
    m.box("concrete", (x, y, zg + 1.2), (2.6, 2.0, 2.4), rot, "#b0aca0")
    m.box("concrete", (x, y, zg + 2.47), (2.8, 2.2, .14), rot, "#9d9a92")          # drip cap
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = -sa * 1.01, ca * 1.01                                                   # door side, 1 cm clear
    m.quad("metal_dark", (x + dx - ca * .45, y + dy - sa * .45, zg + .1),
           (x + dx + ca * .45, y + dy + sa * .45, zg + .1),
           (x + dx + ca * .45, y + dy + sa * .45, zg + 1.9),
           (x + dx - ca * .45, y + dy - sa * .45, zg + 1.9), color="#77857b")
    m.box("metal", (x - dx * .2, y - dy * .2, zg + 2.62), (1.6, 1.2, .18), rot, "#84705a")   # vent box


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "c55_-2")

    # ---- worn gravel from the two staircase doors towards the service road
    for (dx, dy) in _TOWER_DOORS:
        ex, ey = dx + _TOWER_N[0] * 1.2, dy + _TOWER_N[1] * 1.2          # start at the plinth
        gx, gy = dx + _TOWER_N[0] * 7.5, dy + _TOWER_N[1] * 7.5
        path = LineString([(ex, ey), (gx, gy)]).buffer(1.05, cap_style=2, join_style=2)
        for g in list(blocks) + lanes:
            path = path.difference(g)
        path = shapely.union_all([p for p in getattr(path, "geoms", [path])
                                  if p.geom_type == "Polygon" and p.area > 1.0])
        if not path.is_empty:
            m.drape("gravel", path, dz=.085, step=1.6, color="#b0a48c")

    # ---- the mapped playground: sand pad, worn crossing from the west
    if ok(*_PLAY):
        pad = Point(_PLAY).buffer(_PAD_R, resolution=24)
        for g in blocks + lanes:
            pad = pad.difference(g)
        pad = shapely.union_all([p for p in getattr(pad, "geoms", [pad])
                                 if p.geom_type == "Polygon" and p.area > 4])
        if not pad.is_empty:
            m.drape("sand", pad, dz=.07, step=2.0, color="#cbb894")
        wx, wy = _PLAY[0] - _PAD_R - 4.0, _PLAY[1] + 1.0
        if ok(wx, wy):
            cross = LineString([(wx, wy), (_PLAY[0] - _PAD_R + .5, _PLAY[1] + .2)]).buffer(.8, cap_style=2)
            m.drape("gravel", cross, dz=.08, step=1.6, color="#b0a48c")

    # ---- transformer hut at the corner of the towers, on the yard side
    hx, hy = 9302.0, -1926.0
    if ok(hx, hy):
        _hut(m, hx, hy, 32.0, r)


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
            if not found:
                q = R.push_out(x, y, .6)
                if q is None or not ok(*q): return
                found = q
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # benches by the two staircases of bl. 124 and at the playground edge
    for (x, y, rot) in ((9290.4, -1924.6, 235), (9276.1, -1946.8, 235), (9245.5, -1910.5, 20)):
        yield from put("furniture/bench_iron", x, y, rot + r.uniform(-6, 6), .95 + .1 * r.random())

    # the playground set the point names, spread over the sand pad
    px, py = _PLAY
    for (nm, ox, oy, rot) in (("furniture/swing", -2.6, .4, 90), ("furniture/slide", .6, 2.4, 200),
                              ("furniture/climbing_frame", 2.2, -1.6, 20)):
        if ok(px + ox, py + oy):
            yield nm, px + ox, py + oy, z(px + ox, py + oy) + .04, rot + r.uniform(-8, 8), .95

    # shrubs edging the pad on the south and east
    for (ox, oy) in ((-1.5, -4.6), (2.0, -4.2), (4.6, -1.0), (4.4, 2.2)):
        if ok(px + ox, py + oy):
            yield "trees/shrub", px + ox, py + oy, z(px + ox, py + oy) + .02, r.uniform(0, 360), .7 + .25 * r.random()