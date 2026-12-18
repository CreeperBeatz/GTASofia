"""c08_30 - Захарна фабрика quarter, west cell: the two 1980s towers (бл.59, бл.60),
the pink-brick бл.61 and the бл.37 slab along бул. Кукуш, the shop pavilion and the
МВР warehouse row to the north.

Cell details added here (the shared modules place none of these):
  * waste-container groups on concrete pads beside the tower and slab entrances
  * МКТП transformer huts at the courtyard edges
  * entrance flowerbeds with kerbs, soil and leaf twigs
  * benches / bins / bike racks / wheelie bins / recycling bells via place()
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, kit
from ks import roads

# ---- helpers (copied, cell files stand alone) ---------------------------------
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


def _face(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _free(sf, x, y, margin=.3):
    """a standing spot off the roadway, out of the traffic lane and clear of walls"""
    if _cls(sf, x, y) in _BLOCK:
        return False
    if roads.in_lane(x, y, margin):
        return False
    for b in D.buildings:
        if b.poly().distance(Point(x, y)) < 1.2:
            return False
    return True


# ---- customs: container group, МКТП hut, flowerbed ----------------------------
_CONT = ("#5d7060", "#4a5d70", "#6d6259", "#556b52", "#5f6a72")


def _shade(hexc, d):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(hexc[j:j + 2], 16) + d)) for j in (1, 3, 5))


def _containers(m, x, y, rot, r):
    """the group of big steel waste containers every Sofia block has at its entrance:
    2-3 faded containers in a row on a concrete pad, lids slightly ajar-coloured"""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * cr - v * sr, y + u * sr + v * cr)

    g = float(ground(x, y))
    m.box("concrete", (x, y, g + .06), (8.0, 3.4, .12), rot, "#9d988c")
    n = r.choice((2, 2, 3))
    for i in range(n):
        u = (i - (n - 1) / 2) * 2.8
        cx, cy = P(u, 0)
        col = r.choice(_CONT)
        m.box("metal", (cx, cy, g + .12 + .62), (2.5, 1.5, 1.24), rot, col)          # body
        m.box("metal_dark", (cx, cy, g + .12 + 1.27), (2.56, 1.56, .07), rot,
              _shade(col, -35))                                                      # rim
        m.box("metal", (cx, cy, g + .12 + 1.34), (2.3, 1.3, .06), rot,
              _shade(col, 25))                                                       # lid
        for s in (-1, 1):                                                             # side ribs
            rx, ry = P(u, s * .78)
            m.box("metal_dark", (rx, ry, g + .7), (2.3, .04, 1.1), rot, "#4c5148")
        bx, by = P(u + 1.28, 0)                                                       # dump chute hint
        m.box("metal_dark", (bx, by, g + 1.0), (.05, 1.1, .5), rot, "#3f443c")


def _mktP(m, x, y, rot):
    """МКТП: the grey-green transformer hut with twin doors and a danger sign"""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * cr - v * sr, y + u * sr + v * cr)

    g = float(ground(x, y))
    m.box("concrete", (x, y, g + .09), (2.7, 1.9, .18), rot, "#9d988c")
    m.box("metal", (x, y, g + .18 + 1.05), (2.3, 1.5, 2.1), rot, "#757b6e")
    dx, dy = P(1.17, 0)
    m.box("metal", (dx, dy, g + 1.1), (.06, 1.15, 1.75), rot, "#646b5e")             # twin doors
    for s in (-.28, .28):
        hx, hy = P(1.22, s)
        m.box("metal_dark", (hx, hy, g + 1.1), (.03, .05, .3), rot, "#4a4f46")       # handles
    sx, sy = P(1.21, 0)
    m.box("plastic", (sx, sy, g + 1.72), (.03, .24, .24), rot, "#b3973f")              # danger sign
    rx, ry = P(0, 0)
    m.box("roof_metal", (rx, ry, g + .18 + 2.1 + .07), (2.6, 1.8, .14), rot, "#7c8177")


def _flowerbed(m, x, y, rot, r, L=3.2, W=1.3):
    """entrance flowerbed: concrete kerb ring, dark soil, a scatter of leaf twigs"""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * cr - v * sr, y + u * sr + v * cr)

    g = float(ground(x, y)) + .06
    for u, v, su, sv in ((0, W / 2 - .07, L, .14), (0, -W / 2 + .07, L, .14),
                         (L / 2 - .07, 0, .14, W - .28), (-L / 2 + .07, 0, .14, W - .28)):
        kx, ky = P(u, v)
        m.box("concrete", (kx, ky, g + .1), (su, sv, .32), rot, "#a5a094")
    sx, sy = P(0, 0)
    m.box("soil", (sx, sy, g + .1), (L - .3, W - .3, .22), rot, "#5d4b39")
    kinds = ("small0", "small1", "small2", "isl0", "isl1")
    pos, nrm, up = [], [], []
    for i in range(9):
        u, v = r.uniform(-L / 2 + .5, L / 2 - .5), r.uniform(-W / 2 + .35, W / 2 - .35)
        px, py = P(u, v)
        a = r.uniform(0, 2 * math.pi)
        pos.append((px, py, g + .32)); nrm.append((math.cos(a), math.sin(a), 0)); up.append((0, 0, 1))
    kit.twigs(m, pos, nrm, up, r.uniform(.45, .6), list(kinds), r,
              tuple(r.uniform(.8, 1.05) for _ in range(3)))


# ---- build ---------------------------------------------------------------------
def build(cell, m, lod):
    if lod >= 1:
        return                                                        # nothing at distance
    sf = surfaces(cell)
    r = rng(cell, "details")
    # waste-container groups: tower entrances, бл.61 corner, бл.37 back
    for x, y, rot in ((-118, 4434, 28), (-74, 4453, 28), (-30, 4478, 28), (-31, 4404, 28)):
        if _free(sf, x, y, .5):
            _containers(m, x, y, rot, rng(cell, "cont", x, y))
    # МКТП huts at the courtyard edges
    for x, y, rot in ((-126, 4431, 28), (-50, 4546, -60)):
        if _free(sf, x, y, .5):
            _mktP(m, x, y, rot)
    # entrance flowerbeds
    for x, y, rot, L in ((-122, 4431, 28, 3.4), (-85, 4477, 28, 3.0), (-18, 4424, 28, 2.6)):
        if _free(sf, x, y, .5):
            _flowerbed(m, x, y, rot, rng(cell, "bed", x, y), L)


# ---- place ---------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)

    def ok(x, y):
        return _free(sf, x, y, .35)

    def out(name, x, y, tx, ty, k=1.0):
        if not ok(x, y) or roads.prop_blocks_lane("furniture/" + name, x, y, _face(x, y, tx, ty), k):
            return
        yield "furniture/" + name, x, y, _z(x, y, _cls(sf, x, y)), _face(x, y, tx, ty), k

    # playground edge: benches looking at the sand, bins beside them
    yield from out("bench", -55, 4451, -47, 4455)
    yield from out("bench", -45, 4462, -50, 4456)
    yield from out("bench", -40, 4449, -48, 4454)
    yield from out("bin_steel", -52, 4449, 0, 0)
    yield from out("bin_steel", -42, 4459, 0, 0)
    # tower and slab entrances
    yield from out("bike_rack", -119, 4432, -125, 4440)
    yield from out("bike_rack", -78, 4454, -84, 4462)
    yield from out("bin_steel", -121, 4433, 0, 0)
    yield from out("bin_steel", -77, 4452, 0, 0)
    yield from out("bin_steel", -32, 4478, 0, 0)
    yield from out("container", -33, 4477, -38, 4484)
    yield from out("container", -22, 4423, -27, 4417)
    # recycling bells beside the container groups
    yield from out("bell_blue", -115, 4434, 0, 0)
    yield from out("bell_green", -71, 4453, 0, 0)
    yield from out("bell_yellow", -27, 4478, 0, 0)
    # warehouse row service yard
    yield from out("bin_steel", -138, 4495, 0, 0)
    yield from out("bench", -18, 4425, -24, 4418)