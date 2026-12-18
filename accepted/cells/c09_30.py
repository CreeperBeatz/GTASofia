"""c09_30 - Захарна фабрика quarter, east cell: the renovated panel slabs бл.62/63/69/40
running diagonally along бул. Кукуш, two 1970s brick blocks to the south, the park strip
with its benches, the warehouses at the north edge and the little house with its garden
plot at the south-east corner.

Cell details added here (the shared modules place none of these):
  * waste-container groups on concrete pads at the slab entrances
  * МКТП transformer huts between the blocks
  * entrance flowerbeds with kerbs, soil and leaf twigs
  * the house garden: plank-free iron post fence, soil beds, clothesline with laundry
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


# ---- customs: container group, МКТП hut, flowerbed, house garden --------------
_CONT = ("#5d7060", "#4a5d70", "#6d6259", "#556b52", "#5f6a72")


def _shade(hexc, d):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(hexc[j:j + 2], 16) + d)) for j in (1, 3, 5))


def _containers(m, x, y, rot, r):
    """the group of big steel waste containers every Sofia block has at its entrance:
    2-3 faded containers in a row on a concrete pad"""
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


def _garden(m, r):
    """the little house at the south-east corner keeps a vegetable plot: iron post fence,
    three raised soil beds and a clothesline with a couple of cloths on it"""
    x0, x1, y0, y1 = 177.8, 183.8, 4401.5, 4411.5
    g = lambda px, py: float(ground(px, py))
    # fence: posts every ~1.8 m with two wire rows
    posts = []
    for px in (x0, x0 + 2.1, x0 + 4.3, x1):
        posts.append((px, y0))
        posts.append((px, y1))
    for py in (y0 + 2.5, y0 + 5.0, y0 + 7.5):
        posts.append((x0, py)); posts.append((x1, py))
    for px, py in posts:
        m.tube("metal_dark", [(px, py, g(px, py) - .05), (px, py, g(px, py) + 1.15)], .035, 5, "#565b52")
    for h in (.55, 1.05):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        pts = []
        for i in range(len(ring) - 1):
            ax, ay = ring[i]; bx, by = ring[i + 1]
            n = max(2, int(math.hypot(bx - ax, by - ay) / 2.1) + 1)
            for k in range(n):
                t = k / (n - 1)
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                if not pts or math.dist(pts[-1][:2], (px, py)) > .05:
                    pts.append((px, py, g(px, py) + h))
        m.tube("metal_dark", pts, .012, 4, "#4c5148", caps=False)
    # three soil beds along the house wall side
    for i, (by, bl) in enumerate(((y0 + 2.2, 4.6), (y0 + 5.2, 4.6), (y0 + 8.2, 4.0))):
        bx = x1 - 1.3
        bz = g(bx, by)
        m.box("soil", (bx, by, bz + .12), (1.5, bl, .3), 0, "#5d4b39")
        for s in (-1, 1):
            m.box("wood", (bx + s * .8, by, bz + .16), (.1, bl + .2, .38), 0, "#7d6845")
        m.box("wood", (bx, by - bl / 2 - .05, bz + .16), (1.7, .1, .38), 0, "#7d6845")
        m.box("wood", (bx, by + bl / 2 + .05, bz + .16), (1.7, .1, .38), 0, "#7d6845")
    # clothesline: two poles, wire, two cloths
    ax, ay, bx2, by2 = x0 + 1.6, y0 + 2.0, x0 + 1.6, y0 + 7.5
    za, zb = g(ax, ay), g(bx2, by2)
    m.tube("metal_dark", [(ax, ay, za - .05), (ax, ay, za + 2.1)], .04, 5, "#6a7066")
    m.tube("metal_dark", [(bx2, by2, zb - .05), (bx2, by2, zb + 2.1)], .04, 5, "#6a7066")
    m.tube("metal_dark", [(ax, ay, za + 2.05), (bx2, by2, zb + 2.05)], .01, 4, "#8a8f88", caps=False)
    for i, t in enumerate((.3, .55)):
        cx = ax + (bx2 - ax) * t; cy = ay + (by2 - ay) * t
        cz = za + (zb - za) * t + 2.0
        col = ("#b9c4cc", "#c9c0ae")[i]
        m.box("pvc", (cx, cy, cz - .45), (.03, .65, .95), 0, col)


# ---- build ---------------------------------------------------------------------
def build(cell, m, lod):
    if lod >= 1:
        return                                                        # nothing at distance
    sf = surfaces(cell)
    # waste-container groups at the slab and brick-block entrances
    for x, y, rot in ((17, 4531, 28), (92, 4531, 28), (134, 4474, 28), (100, 4453, 28), (24, 4592, 0)):
        if _free(sf, x, y, .5):
            _containers(m, x, y, rot, rng(cell, "cont", x, y))
    # МКТП huts between the blocks
    for x, y, rot in ((23, 4534, 28), (106, 4469, -60), (173, 4402, 180)):
        if _free(sf, x, y, .5):
            _mktP(m, x, y, rot)
    # entrance flowerbeds
    for x, y, rot, L in ((147, 4497, 28, 3.4), (29, 4537, 28, 3.0), (124, 4476, 28, 2.6)):
        if _free(sf, x, y, .5):
            _flowerbed(m, x, y, rot, rng(cell, "bed", x, y), L)
    _garden(m, rng(cell, "garden"))


# ---- place ---------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)

    def out(name, x, y, tx, ty, k=1.0):
        if not _free(sf, x, y, .35) or roads.prop_blocks_lane("furniture/" + name, x, y, _face(x, y, tx, ty), k):
            return
        yield "furniture/" + name, x, y, _z(x, y, _cls(sf, x, y)), _face(x, y, tx, ty), k

    # the park strip: benches around the lawn, bins at the ends
    yield from out("bench", 48, 4508, 55, 4512)
    yield from out("bench", 60, 4514, 53, 4510)
    yield from out("bench", 54, 4519, 54, 4511)
    yield from out("bin_steel", 50, 4509, 0, 0)
    yield from out("bin_steel", 58, 4513, 0, 0)
    # slab entrances: benches, bikes, wheelie bins
    yield from out("bench", 141, 4490, 150, 4484)
    yield from out("bike_rack", 140, 4492, 147, 4487)
    yield from out("bike_rack", 19, 4532, 25, 4538)
    yield from out("bike_rack", 110, 4452, 116, 4458)
    yield from out("container", 133, 4487, 140, 4484)
    yield from out("container", 21, 4533, 27, 4539)
    yield from out("container", 94, 4530, 100, 4536)
    yield from out("container", 102, 4452, 108, 4457)
    # recycling bells beside the container groups
    yield from out("bell_blue", 20, 4528, 0, 0)
    yield from out("bell_green", 95, 4531, 0, 0)
    yield from out("bell_yellow", 131, 4474, 0, 0)
    yield from out("bin_steel", 126, 4475, 0, 0)
    # warehouse row, north edge
    yield from out("bin_steel", 30, 4594, 0, 0)
    yield from out("bench", 184, 4413, 190, 4411)