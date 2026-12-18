"""Cell c41_19 (Suhata reka, the old village of Batunnya + the two new blocks to the north):
the park fringe along the south, the brownfield to the east and the parking corner.
What the shared modules leave empty: the worn paths into the park and across the brownfield,
rubble heaps on the brownfield, benches and a picnic table on the park fringe, clothes lines
and vegetable beds in the village gardens, aprons at the block entrances.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06,
       "flowerbed": .06, "path_unpaved": .02, "bare": .0, "carriageway": .0,
       "parking": .0, "industrial": .0, "tram_bed": .0, "water": -.6}
_ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved",
          "path_unpaved", "cycleway", "steps", "parking", "playground", "pitch",
          "flowerbed", "grass", "yard", "wood", "bare", "industrial")


def _cls_at(sf, x, y):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _free(sf, x, y, pad=.5):
    if R.in_lane(x, y, .3):
        return False
    p = Point(x, y)
    for k in ("building", "cut", "water"):
        g = sf.get(k)
        if g is not None and g.buffer(pad).contains(p):
            return False
    return _cls_at(sf, x, y) is not None


def _strip(pts, width):
    left, right = [], []
    n = len(pts)
    for i in range(n):
        p, q = np.array(pts[i], float), np.array(pts[(i + 1) % n], float)
        d = q - p
        d = d / (np.hypot(*d) or 1)
        nv = np.array([-d[1], d[0]]) * width / 2
        left.append(tuple(p + nv)); right.append(tuple(p - nv))
    return Polygon(left + right[::-1])


def _path(m, sf, pts, width, mat="gravel", tint=None):
    for x, y in pts:
        if not _free(sf, x, y):
            return
    poly = _strip(pts, width)
    dz = _DZ.get(_cls_at(sf, *pts[0]), .02) + .025
    m.drape(mat, poly, dz=dz, step=1.5, color=tint)


def _mound(m, x, y, rad, h, mat, r, tint=None):
    """A heap on the brownfield: irregular ring, sitting on the ground."""
    z = ground(x, y)
    ring = []
    for i in range(7):
        a = 2 * math.pi * i / 7
        rr = rad * r.uniform(.7, 1.2)
        ring.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    m.prism(mat, ring, z - .05, z + h, color=tint)


def _clothes_line(m, sf, x, y, ang, L, r):
    if not all(_free(sf, x + math.cos(math.radians(ang)) * L * t,
                    y + math.sin(math.radians(ang)) * L * t) for t in (0, .5, 1)):
        return
    z = ground(x, y)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (0.0, L):
        px, py = x + ca * s, y + sa * s
        m.tube("wood", [(px, py, z - .1), (px, py, z + 2.15)], .045, 5)
    m.tube("metal_dark", [(x, y, z + 2.05), (x + ca * L, y + sa * L, z + 2.05)], .007, 4)
    for k in range(r.randint(2, 3)):
        t = (k + 1) / 4.0 + r.uniform(-.04, .04)
        cx, cy = x + ca * L * t, y + sa * L * t
        w, h = r.uniform(.55, .85), r.uniform(.7, 1.1)
        col = r.choice(("#d8d4cc", "#a8483a", "#4a6f8e", "#e6e0d2", "#7c8a6a"))
        m.quad("fabric", (cx - w / 2, cy, z + 2.02 - h), (cx + w / 2, cy, z + 2.02 - h),
               (cx + w / 2, cy, z + 2.02), (cx - w / 2, cy, z + 2.02), color=col)


def _plot(m, sf, x, y, w, d, ang, r):
    if not all(_free(sf, x + dx, y + dy) for dx in (-w / 2, w / 2) for dy in (-d / 2, d / 2)):
        return
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    base = _DZ.get(_cls_at(sf, x, y), .06)
    m.drape("soil", Polygon(ring), dz=base + .045, step=1.0)
    for k in range(r.randint(3, 5)):
        u = r.uniform(-w / 2 + .4, w / 2 - .4)
        v = r.uniform(-d / 2 + .3, d / 2 - .3)
        px, py = x + ca * u - sa * v, y + sa * u + ca * v
        m.drape("grass_dry", Polygon([(px - .3, py - .3), (px + .3, py - .3), (px + .3, py + .3), (px - .3, py + .3)]),
                dz=base + .07, step=1.0, color=r.choice(("#8aa06a", "#7c9464", "#96a878")))


# ------------------------------------------------------------------ placeables
_BENCHES = [                                                       # x, y, rot (faces)
    (6407, 2213, 270), (6413, 2217, 270), (6404, 2220, 270),        # park fringe, under the trees
    (6470, 2212, 90),                                               # village lane by the tree
    (6410, 2384, 270), (6442, 2384, 270),                           # blk. 4 entrance apron
    (6560, 2387, 270), (6580, 2387, 270),                           # blk. 5 entrance apron
]
_BINS = [(6409, 2214), (6424, 2384), (6556, 2388), (6466, 2213)]
_TABLE = [(6412, 2211, 0)]                                          # picnic table on the park fringe
_LINES = [
    (6455, 2260, 0, 5), (6478, 2236, 90, 5), (6520, 2246, 0, 6),
    (6560, 2262, 0, 5), (6412, 2262, 90, 5), (6436, 2300, 0, 5),
]
_PLOTS = [(6452, 2262, 4, 3, 0), (6478, 2230, 3, 3, 90), (6524, 2242, 4, 3, 0),
          (6558, 2266, 3, 3, 90), (6414, 2266, 3, 3, 90), (6440, 2306, 4, 3, 0)]
_PATHS = [
    [(6402, 2247), (6440, 2245), (6470, 2244), (6492, 2243)],        # along the park fringe
    [(6410, 2216), (6411, 2230), (6412, 2244)],                      # spur from the village lane
    [(6504, 2296), (6522, 2306), (6540, 2322), (6548, 2334)],        # track across the brownfield
    [(6420, 2385), (6432, 2385), (6432, 2389), (6420, 2389)],        # blk. 4 door apron
    [(6566, 2388), (6576, 2388), (6576, 2392), (6566, 2392)],        # blk. 5 door apron
]
_MOUNDS = [(6516, 2282, 2.5, .7, "soil", None), (6534, 2302, 2.0, .5, "concrete", "#a8a49a"),
           (6522, 2352, 3.0, .8, "soil", None)]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot in _BENCHES:
        if _free(sf, x, y, .2):
            yield "furniture/bench_iron", x, y, ground(x, y) + _DZ.get(_cls_at(sf, x, y), .06), rot, 1.0
    for x, y in _BINS:
        if _free(sf, x, y, .2):
            yield "furniture/bin_steel", x, y, ground(x, y) + _DZ.get(_cls_at(sf, x, y), .06), rng(x, y).uniform(0, 360), 1.0
    for x, y, rot in _TABLE:
        if _free(sf, x, y, .2):
            yield "furniture/picnic_table", x, y, ground(x, y) + _DZ.get(_cls_at(sf, x, y), .06), rot, 1.0


def build(cell, m, lod):
    if lod:
        return                                    # far away: the props say enough
    sf = surfaces(cell)
    r = rng(cell, "details")
    for pts in _PATHS:
        _path(m, sf, pts, 1.8)
    for x, y, rad, h, mat, tint in _MOUNDS:
        if _free(sf, x, y, 0):
            _mound(m, x, y, rad, h, mat, r, tint)
    for x, y, ang, L in _LINES:
        _clothes_line(m, sf, x, y, ang, L, r)
    for x, y, w, d, ang in _PLOTS:
        _plot(m, sf, x, y, w, d, ang, r)