"""c16_13 - park "Suho ezero": the dry lake bed, worn footpaths through the grass,
community garden plots, clothes lines between the blocks and the walkway along the
rear facade of block 9.  Only ground-level details; roads, paths and buildings come
from the data pipeline."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points

from ks import ground, rng, surfaces
from ks import roads as R
from ks.data import D

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "bare", "yard", "path_unpaved")            # where dirt may lie
ANY = SOFT + ("pavement", "path_paved", "playground", "pitch", "parking",
              "flowerbed", "wood", "industrial", "cycleway")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}

_S = {}


def _site(cell):
    s = _S.get(cell)
    if s is None:
        sf = surfaces(cell)
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable()
                                  if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
        uni = lambda keys: shapely.union_all([sf[k] for k in keys
                                              if sf.get(k) is not None and not sf[k].is_empty]
                                             or [shapely.Point(1e7, 1e7)])
        s = _S[cell] = dict(sf=sf, lane=lane, hs=hs, soft=uni(SOFT), anyg=uni(ANY),
                            roads=[R.line(r) for r in R.drivable() if R.line(r).intersects(near)])
        for k in ("lane", "hs", "soft", "anyg"):
            shapely.prepare(s[k])
    return s


def _cls(s, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = s["sf"].get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in s["sf"].items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(s, x, y, allow=ANY):
    if s["lane"].contains(Point(x, y)) or s["hs"].contains(Point(x, y)):
        return False
    return _cls(s, x, y) in allow


def _z(s, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(s, x, y) or "", 0.0)


def _face(s, x, y):
    """rotation (deg) so the prop's +x points at the nearest walking surface"""
    best, bd = None, 1e18
    for g in (s["sf"].get("path_paved"), s["sf"].get("path_unpaved"), s["soft"]):
        if g is None or g.is_empty:
            continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, q
    if best is None or bd > 400:
        return 0.0
    return math.degrees(math.atan2(best.y - y, best.x - x))


def _worn(m, s, pts, width, mat="soil", dz=0.08, g=None):
    """a worn dirt (or gravel) strip, trimmed to the surfaces it may lie on"""
    strip = shapely.intersection(LineString(pts).buffer(width / 2), s["soft"] if g is None else g)
    if strip.is_empty or strip.area < 0.5:
        return
    m.drape(mat, strip, dz=dz, step=2)


def _disc(m, g, x, y, r, mat, dz):
    d = shapely.intersection(shapely.Point(x, y).buffer(r, quad_segs=10), g)
    if not d.is_empty and d.area > 0.5:
        m.drape(mat, d, dz=dz, step=2)


# ---------------------------------------------------------------- the dry lake bed
def _lake(m, s):
    cx, cy, rx, ry = 1456.0, 1138.0, 10.0, 14.0
    t = np.linspace(0, 2 * math.pi, 25)
    ell = shapely.Polygon(np.column_stack([cx + rx * np.cos(t), cy + ry * np.sin(t)]))
    bed = shapely.intersection(ell, s["soft"])
    rim = shapely.intersection(ell.buffer(1.6, quad_segs=6).difference(ell), s["soft"])
    if not bed.is_empty and bed.area > 1:
        m.drape("sand", bed, dz=0.07, step=2, color="#b0a288")
    if not rim.is_empty and rim.area > 1:
        m.drape("gravel", rim, dz=0.09, step=2)


# ---------------------------------------------------------------- community gardens
def _gardens(m, s):
    r = rng("gardens")
    # each plot a slightly different tilled colour, so the field reads as plots
    for i in range(4):
        for j in range(3):
            p = shapely.intersection(
                sbox(1421 + 5.0 * i, 1089 + 7.5 * j, 1425.2 + 5.0 * i, 1095.5 + 7.5 * j),
                s["soft"])
            if p.is_empty or p.area < 1:
                continue
            t = r.random()
            tint = ("#84694c", "#8f7757", "#77604a", "#95805f")[int(t * 4) % 4]
            m.drape("soil", p, dz=0.08, step=2, color=tint)
    _worn(m, s, [(1419.5, 1087.6), (1441.5, 1087.6)], 1.2, dz=0.10)


# ---------------------------------------------------------------- clothes lines
def _clothes(m, s, a, b, n=3):
    za, zb = float(ground(*a)), float(ground(*b))
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal", [(x, y, z - .05), (x, y, z + 1.7)], .045, sides=6)
    r = rng(a, b, "line")
    wire = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
             za + (zb - za) * t - .14 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
    m.tube("metal_dark", wire, .012, sides=4)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for t in r.sample([.25, .4, .55, .7], min(n, 4)):
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t - .14 * math.sin(math.pi * t)
        m.box("fabric", (x, y, z - .45), (.72, .03, .86), rot=ang + r.uniform(-6, 6))


# ---------------------------------------------------------------- block 9 walkway
def _walkway(m, s):
    # the three staircase doors of w166219295 on its north-west facade, pushed 1.7 m out
    doors = [(1439.0, 1080.5), (1420.2, 1073.9), (1400.5, 1066.9)]
    n = (-0.3326, 0.9423)
    walk = [(x + 1.7 * n[0], y + 1.7 * n[1]) for x, y in doors][::-1]
    _worn(m, s, walk, 1.8, mat="paving", dz=0.08, g=s["anyg"])
    for (x, y) in doors:                       # short spurs from each door
        _worn(m, s, [(x, y), (x + 2.1 * n[0], y + 2.1 * n[1])], 1.0,
              mat="paving", dz=0.08, g=s["anyg"])


def build(cell, m, lod):
    s = _site(cell)
    if lod == 0:
        _lake(m, s)
        _gardens(m, s)
        _walkway(m, s)
        for a, b in (((1405, 1047), (1419, 1050)), ((1408, 1053.5), (1422, 1056.5))):
            if _free(s, *a) and _free(s, *b):
                _clothes(m, s, a, b, n=3)
    # worn footpaths through the park (both lods)
    _worn(m, s, [(1512, 1155), (1502, 1147), (1490, 1138), (1480, 1128), (1474, 1122)], 2.2)
    _worn(m, s, [(1473, 1120), (1466, 1112), (1458, 1105), (1451, 1100)], 2.2)
    _worn(m, s, [(1550, 1157), (1558, 1160), (1564, 1163)], 1.8)


def place(cell):
    s = _site(cell)
    tr = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    def far(x, y, d):
        return all(math.hypot(x - a, y - b) > d for a, b in tr)

    r = rng(cell, "details")
    n = 0
    for x, y in ((1483.5, 1120.5), (1512, 1151), (1489, 1167), (1449, 1146), (1467, 1105.5)):
        if n >= 4:
            break
        if not _free(s, x, y) or not far(x, y, 5.5):
            continue
        n += 1
        yield "furniture/bench", x, y, _z(s, x, y), _face(s, x, y) + r.uniform(-5, 5), 1.0
    n = 0
    for x, y in ((1465.5, 1147.5), (1449.5, 1127.5)):
        if n >= 2:
            break
        if not _free(s, x, y, ("grass",)) or not far(x, y, 7):
            continue
        n += 1
        yield "furniture/picnic_table", x, y, _z(s, x, y), r.uniform(0, 360), 1.0
    for x, y in ((1484.5, 1117.5),):
        if _free(s, x, y) and far(x, y, 4):
            yield "furniture/bin_steel", x, y, _z(s, x, y), r.uniform(0, 360), 1.0
    # ---- plantings in the garden plots: a bush or a small fruit tree, not every plot
    rg = rng(cell, "plots")
    k = 0
    for i in range(4):
        for j in range(3):
            if k % 2:
                continue
            x = 1423.1 + 5.0 * i + rg.uniform(-.8, .8)
            y = 1092.2 + 7.5 * j + rg.uniform(-1.0, 1.0)
            if not _free(s, x, y, ("grass", "bare", "yard", "path_unpaved")):
                continue
            k += 1
            yield "trees/" + ("fruit", "shrub")[int(rg.random() * 2) % 2], x, y, \
                float(ground(x, y)), rg.uniform(0, 360), rg.uniform(.8, 1.15)
    # a few shrubs softening the lake rim
    n = 0
    for t in np.linspace(0, 2 * math.pi, 9, endpoint=False):
        if n >= 3:
            break
        x, y = 1456 + 12.5 * math.cos(t), 1138 + 16.5 * math.sin(t)
        if not _free(s, x, y, ("grass", "bare", "wood")) or not far(x, y, 6):
            continue
        n += 1
        yield "trees/" + ("shrub", "shrub_b")[n % 2], x, y, float(ground(x, y)), r.uniform(0, 360), 1.0