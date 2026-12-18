"""c42_10 - Kosta Lulchev / zh.k. Hristo Smirnenski: the church of Sveta Velikomuchenik
Mina gets flowerbeds flanking its entry walk and two benches on the grass; bl.47 gets
a bench and bin in its yard; the bakery row gets a bench, a bin and bike racks.

Stands alone (no imports from other gen/cells files).
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, roads

_G = lambda x, y: float(ground(x, y))

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

SOIL = "#8a7a68"            # turned earth of a church flowerbed
FLOWERS = ("#8a4a42", "#b09040", "#9aa268", "#6a7a4a", "#7a8a5a", "#a86848", "#6f8455")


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


def _clump(m, x, y, z, w, h, color):
    """two crossed double-sided quads: a coloured flower clump"""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _blob(cx, cy, rx, ry, r, n=12, wob=.15):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * math.cos(a) * f, cy + ry * math.sin(a) * f))
    return pts


def _bed(m, r, cx, cy, rx, ry):
    """an oval soil bed with low plants, laid over the grass: mostly green foliage,
    a few dull flowers on top, so it reads as planted beds not confetti"""
    g = shapely.Polygon(_blob(cx, cy, rx, ry, r))
    m.drape("soil", g, .125, 4, SOIL)
    for _ in range(26):
        a = r.uniform(0, 2 * math.pi)
        f = math.sqrt(r.uniform(0, 1)) * .88
        x, y = cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)
        if not shapely.covers(g, Point(x, y)): continue
        green = r.random() < .65
        col = r.choice(FLOWERS) if not green else r.choice(("#6a7a4a", "#7a8a5a", "#5f7046"))
        w = r.uniform(.28, .46); h = r.uniform(.16, .28) if green else r.uniform(.2, .3)
        _clump(m, x, y, _G(x, y) + .125, w, h, col)


def build(cell, m, lod):
    r = rng("c42_10", "cells")
    # flowerbeds flanking the church entry walk (the walk itself is already drawn)
    _bed(m, r, 6670.8, 505.5, 1.5, 1.0)
    _bed(m, r, 6670.8, 513.5, 1.5, 1.0)


_ITEMS = [                                              # name, x, y, rot
    ("bench_iron", 6667.0, 505.0,   0),
    ("bench_iron", 6667.0, 512.0,   0),
    ("bench",      6748.5, 506.0, 180),
    ("bin_steel",  6748.5, 512.0,   0),
    ("bench",      6678.0, 446.0, 270),
    ("bin_steel",  6680.0, 446.0,   0),
    ("bike_rack",  6692.0, 446.0,   0),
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