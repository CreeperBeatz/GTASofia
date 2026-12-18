"""Cell c40_19 (Suhata reka, west end): the yard of blk. 3, the village lanes to the south,
the playground and the garage row behind.  What the shared modules leave empty: the worn
paths people actually cut, benches under the trees, clothes lines and vegetable plots in
the old gardens, a bed of gravel in front of the garages.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import ground, rng, surfaces, cell_box
from ks import roads as R

# ground classes the ground modules drape at these heights (docs/CONTRACT.md)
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
    """True where nothing of ours may stand: out of the traffic lane, out of the buildings."""
    if R.in_lane(x, y, .3):
        return False
    p = Point(x, y)
    for k in ("building", "cut", "water"):
        g = sf.get(k)
        if g is not None and g.buffer(pad).contains(p):
            return False
    return _cls_at(sf, x, y) is not None


def _strip(pts, width):
    """Polygon of a worn path: centerline points, offset by width/2 on both sides."""
    L = Polygon(pts)
    left, right = [], []
    n = len(pts)
    for i in range(n):
        p, q = np.array(pts[i], float), np.array(pts[(i + 1) % n], float)
        d = q - p
        d = d / (np.hypot(*d) or 1)
        nv = np.array([-d[1], d[0]]) * width / 2
        left.append(tuple(p + nv)); right.append(tuple(p - nv))
    return Polygon(left + right[::-1])


def _path(m, sf, pts, width, mat="gravel", tint=None, r=None):
    """One worn path, laid 2 cm over whatever class it crosses; skipped where it is not free."""
    for x, y in pts:
        if not _free(sf, x, y):
            return
    poly = _strip(pts, width)
    cls = _cls_at(sf, *pts[0])
    dz = _DZ.get(cls, .02) + .025
    m.drape(mat, poly, dz=dz, step=1.5, color=tint)


def _clothes_line(m, sf, x, y, ang, L, r):
    """Two wooden posts and a wire, a couple of sheets on it: the village drys here."""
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
    """A raised vegetable bed: soil 10 cm over the yard, a few rows of something."""
    if not all(_free(sf, x + dx, y + dy) for dx in (-w / 2, w / 2) for dy in (-d / 2, d / 2)):
        return
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape("soil", Polygon(ring), dz=_DZ.get(_cls_at(sf, x, y), .06) + .045, step=1.0)
    for k in range(r.randint(3, 5)):                                   # rows of leaves
        u = r.uniform(-w / 2 + .4, w / 2 - .4)
        v = r.uniform(-d / 2 + .3, d / 2 - .3)
        px, py = x + ca * u - sa * v, y + sa * u + ca * v
        m.drape("grass_dry", Polygon([(px - .3, py - .3), (px + .3, py - .3), (px + .3, py + .3), (px - .3, py + .3)]),
                dz=_DZ.get(_cls_at(sf, x, y), .06) + .07, step=1.0, color=r.choice(("#8aa06a", "#7c9464", "#96a878")))


# ------------------------------------------------------------------ placeables
_BENCHES = [                                                       # x, y, rot (faces)
    (6286, 2321, 270), (6304, 2321, 270), (6317, 2322, 270),       # yard of blk. 3, under the trees
    (6361, 2216, 90), (6378, 2224, 180),                           # edges of the playground
    (6243, 2380, 90), (6251, 2385, 0),                             # grass block by the steps
    (6331, 2304, 180),                                             # by the garage row
]
_BINS = [(6296, 2320), (6364, 2218), (6246, 2382), (6329, 2303)]
_LINES = [                                                         # x, y, ang, len, in gardens
    (6238, 2291, 0, 6), (6256, 2292, 90, 5), (6309, 2294, 0, 6),
    (6368, 2297, 90, 5), (6345, 2310, 0, 5),
]
_PLOTS = [(6243, 2288, 4, 3, 0), (6258, 2289, 3, 3, 90), (6312, 2291, 4, 3, 0),
          (6370, 2294, 3, 3, 90), (6345, 2307, 4, 2.5, 0)]
_PATHS = [
    [(6292, 2321), (6296, 2321), (6296, 2323.4), (6292, 2323.4)],            # worn stub at the blk. 3 door
    [(6334, 2328), (6342, 2327), (6342, 2330), (6334, 2331)],                # east door towards Bogoridi
    [(6318, 2303), (6330, 2301), (6331, 2305), (6319, 2307)],                # in front of the garages
    [(6300, 2277), (6328, 2278), (6328, 2281), (6300, 2280)],                # village lane, worn west
    [(6338, 2279), (6350, 2280), (6350, 2283), (6338, 2282)],                # ... east of the crossing
]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot in _BENCHES:
        if _free(sf, x, y, .2):
            yield "furniture/bench_iron", x, y, ground(x, y) + _DZ.get(_cls_at(sf, x, y), .06), rot, 1.0
    for x, y in _BINS:
        if _free(sf, x, y, .2):
            yield "furniture/bin_steel", x, y, ground(x, y) + _DZ.get(_cls_at(sf, x, y), .06), rng(x, y).uniform(0, 360), 1.0


def build(cell, m, lod):
    if lod:
        return                                    # far away: the props say enough
    sf = surfaces(cell)
    r = rng(cell, "details")
    for pts in _PATHS:
        _path(m, sf, pts, 1.6)
    for x, y, ang, L in _LINES:
        _clothes_line(m, sf, x, y, ang, L, r)
    for x, y, w, d, ang in _PLOTS:
        _plot(m, sf, x, y, w, d, ang, r)