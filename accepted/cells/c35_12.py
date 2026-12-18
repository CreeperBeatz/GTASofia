"""c35_12 — Geo Milev / Sirak Skitnik / Suedinenie blocks, the Sitnyakovo market
back court and the two old houses on 22-ri Septemvri.

Hand-made details: a worn footway along the yard lane east of the Sirak Skitnik
row, a clothes line in the yard of the old house at 22-ri Septemvri 4, a fenced
garden plot by 22-ri Septemvri 1, a concrete garbage pad in the market back
court, and benches / bins / a bike rack where people stand.
Standalone file: helpers below are copied, not imported from other cells.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces

# ---- copied helpers (standalone) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PATH_DZ = .10        # worn dirt: 4 cm over the lawn (0.06), 2 cm over the building apron (0.08)
PAD_DZ = .16         # concrete pad top on the paved court (pavement is .13)
SOIL_T = "#a4bcd0"   # cool tint, same family as ground/terrain's yard soil patches
GRAVEL_T = "#d2d0ca"
CLOTH = ("#8f9a94", "#a89a8c", "#7d8894", "#b0a494", "#96827a")   # sun-faded sheets


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _path(m, pts, w, mat, dz, step, color=None):
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, color)


def _patch(m, cx, cy, w, d, rot, mat, dz, color=None):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    ring = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape(mat, Polygon(ring), dz, 2, color)


def _clothesline(m, p, q, r, h=2.0, sag=.16):
    """Two wooden poles, a sagging wire and a few faded sheets hung on it."""
    z0, z1 = float(ground(*p)), float(ground(*q))
    for (x, y), z in ((p, z0), (q, z1)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + h)], .045, sides=6)
    a = np.array([p[0], p[1], z0 + h - .04]); b = np.array([q[0], q[1], z1 + h - .04])
    mid = (a + b) / 2; mid[2] -= sag
    m.tube("metal_dark", [a, mid, b], .012, sides=4, caps=False)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for t in (r.uniform(.2, .4), r.uniform(.45, .6), r.uniform(.65, .85)):
        c = a + (b - a) * t; c[2] -= sag * math.sin(math.pi * t) + .02
        w = r.uniform(.55, .85); hgt = r.uniform(.55, .85)
        m.box("flat", (c[0], c[1], c[2] - hgt / 2 - .02), (w, .03, hgt), rot=ang,
              color=r.choice(CLOTH))


def _plot(m, x0, y0, x1, y1):
    """A small fenced garden plot: soil, low wooden fence, three rows of greens."""
    m.drape("soil", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), .08, 2, SOIL_T)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(2, round(math.dist(p, q) / 1.8))
        for k in range(n + 1):
            x = p[0] + (q[0] - p[0]) * k / n; y = p[1] + (q[1] - p[1]) * k / n
            m.box("wood", (x, y, float(ground(x, y)) + .55), (.07, .07, 1.1))
        zp, zq = float(ground(*p)), float(ground(*q))
        for h in (.55, .95):
            m.tube("wood", [(p[0], p[1], zp + h), (q[0], q[1], zq + h)], .03, sides=4, caps=False)
    for k in range(3):
        yy = y0 + (y1 - y0) * (k + 1) / 4
        m.box("flat", ((x0 + x1) / 2, yy, float(ground((x0 + x1) / 2, yy)) + .15),
              (x1 - x0 - .6, .35, .22), color="#5f7a45")


# ---- the lane footway and the yard details, probed against surfaces() ----
LANE = [(5360, 880), (5360, 900), (5360, 918)]     # yard lane east of Sirak Skitnik 3/5
LINE = ((5372, 850), (5380, 850))                  # yard of 22-ri Septemvri 4
PLOT = (5343, 872, 5349, 878)                      # garden by 22-ri Septemvri 1
PAD = (5277, 847, 3.2, 2.0, 12)                    # garbage pad in the market back court


def build(cell, m, lod):
    r = rng(cell, "details")
    step = 2 if lod == 0 else 8
    _path(m, LANE, 1.8, "soil", PATH_DZ, step, SOIL_T)
    if lod == 0:
        for cx, cy, rot in ((5360.6, 886.0, 88), (5359.4, 902.0, 88), (5360.8, 914.0, 88)):
            _patch(m, cx + r.uniform(-.3, .3), cy + r.uniform(-.3, .3),
                   r.uniform(1.2, 2.2), r.uniform(.7, 1.1), rot + r.uniform(-12, 12),
                   "gravel", PATH_DZ, GRAVEL_T)
        _clothesline(m, *LINE, r)
        _plot(m, *PLOT)
        x, y, w, d, rot = PAD
        m.box("concrete", (x, y, float(ground(x, y)) + .10), (w, d, .12), rot=rot,
              color="#a8a49c")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot, dz in (
            ("furniture/bench_iron", 5358.5, 890.0, 0, None),    # west of the lane, facing it
            ("furniture/bin_steel", 5361.5, 905.0, 0, None),
            ("furniture/bench", 5345.0, 871.0, 90, None),        # garden plot side
            ("furniture/bike_rack", 5316.0, 975.0, 90, None),
            ("furniture/container_green", 5276.5, 847.0, 12, PAD_DZ),   # on the pad
            ("furniture/trashbag", 5278.0, 846.5, 0, PAD_DZ),
    ):
        z = float(ground(x, y)) + (dz if dz is not None else _DZ.get(_cls(sf, x, y), 0.0))
        yield name, x, y, z, rot + r.uniform(-4, 4), 1.0