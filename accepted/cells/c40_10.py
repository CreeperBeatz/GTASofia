"""c40_10 - Slatina courts off Geo Milev / Lidice: worn gravel footpaths between the
blocks, a sand playground bed in the park corner, clotheslines in the back yards,
a handful of benches, bins and waste containers.

Nothing here is new architecture: the blocks come from gen/build; this file only
gives the empty courtyards a lived-in floor. Stands alone (no imports from other
gen/cells files).
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, roads

_G = lambda x, y: float(ground(x, y))

# surface classes and their z-offset above terrain (kept in sync with gen/ground)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

GRAVEL = "#a89e8e"          # worn gravel, a touch darker than fresh chippings
SAND = "#d6ccb8"            # playground sand bed
CLOTH = ("#d8d3c8", "#8a9ab0", "#b04a3a", "#c8c2b4", "#5a6a7a", "#a8b0a0", "#c9a13b")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _dbl(m, mat, A, B, C, D, color=None):
    """double-sided quad: A, B, C, D counter-clockwise from one side"""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _blob(cx, cy, rx, ry, r, n=14, wob=.12):
    """one wobbly ellipse, CCW"""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * math.cos(a) * f, cy + ry * math.sin(a) * f))
    return pts


def _clothesline(m, a, b, r):
    """two steel posts with a sagging wire and a few sheets of laundry"""
    za, zb = _G(*a), _G(*b)
    H = 1.9
    for p, z0 in ((a, za), (b, zb)):
        m.box("metal_dark", (p[0], p[1], z0 + H / 2), (.07, .07, H), color="#6f6d66")
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    sag = .16
    def top(t):
        return za + (zb - za) * t + H - sag * math.sin(math.pi * t)
    pts = [(a[0] + dx * t, a[1] + dy * t, top(t)) for t in (0, .25, .5, .75, 1)]
    m.tube("metal_dark", pts, .012, 4, color="#55534e")
    for i in range(3):                                   # sheets of laundry
        t = .22 + .28 * i + r.uniform(-.04, .04)
        px, py = a[0] + dx * t, a[1] + dy * t
        z = top(t) - .02
        w, h = r.uniform(.45, .7), r.uniform(.5, .8)
        col = r.choice(CLOTH)
        for ax, ay in ((ux, uy), (-uy, ux)):             # crossed pair: visible both sides
            _dbl(m, "plastic", (px - ax * w / 2, py - ay * w / 2, z),
                 (px + ax * w / 2, py + ay * w / 2, z),
                 (px + ax * w / 2, py + ay * w / 2, z - h),
                 (px - ax * w / 2, py - ay * w / 2, z - h), col)


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    r = rng("c40_10", "cells")

    # worn gravel footpaths: block doors -> park, and past bl.257
    m.ribbon("gravel", [(6297, 512), (6310, 520), (6322, 530), (6334, 538), (6342, 544)],
             1.6, lambda xs, ys: ground(xs, ys) + .125, GRAVEL)
    m.ribbon("gravel", [(6216, 502), (6226, 488), (6236, 472), (6244, 458)],
             1.6, lambda xs, ys: ground(xs, ys) + .125, GRAVEL)

    if lod: return

    # sand playground bed in the park corner (the map's 30 m2 surface belongs to c41)
    m.drape("sand", shapely.Polygon(_blob(6368, 544, 5.0, 3.5, r)), .125, 4, SAND)

    # clotheslines in the back yards
    _clothesline(m, (6314, 434), (6328, 432), r)
    _clothesline(m, (6205, 556), (6213, 555), r)


# ---------------------------------------------------------------- props
_ITEMS = [                                              # name, x, y, rot
    ("bench",       6298.5, 512.5,  20),
    ("bench",       6270.0, 530.0,  35),
    ("bench_iron",  6237.0, 553.0, 215),
    ("bench_iron",  6347.0, 547.0, 250),
    ("bin_steel",   6300.5, 510.5,   0),
    ("bin_steel",   6272.0, 532.0,   0),
    ("bin_steel",   6239.0, 551.5,   0),
    ("bin_steel",   6349.5, 545.5,   0),
    ("container",   6295.5, 514.8,  15),
    ("container_green", 6297.2, 516.2, 15),
    ("swing",       6366.5, 545.0,   0),
    ("slide",       6370.0, 544.5, 180),
]


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in _ITEMS:
        c = _cls(sf, x, y)
        if c in _BLOCK: continue
        if roads.in_lane(x, y, .3):
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
            c = _cls(sf, x, y)
            if c in _BLOCK: continue
        yield "furniture/" + name, x, y, _G(x, y) + _DZ.get(c, .08), rot, 1.0