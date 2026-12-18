"""c09_02: the Bulgaria Blvd side of Борово - office, tower, shops and the big car park.
Cafe terraces on the two mapped outdoor-seating areas (planters, tables), community
garden plots with low wood frames, a vending machine and a worn path to the tower gate."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "flowerbed": .06, "pitch": .06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k in _BLOCK or g is None: continue
        if shapely.covers(g, pt): return k
    return None


def _free(sf, x, y):
    if R.in_lane(x, y, .25): return False
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK


def _z(sf, x, y): return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _circle(cx, cy, r, n=8):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _path(m, sf, pts, width=1.4, mat="gravel"):
    line = LineString(pts)
    runs, cur = [], []
    n = max(2, int(line.length))
    for i in range(n + 1):
        x, y = line.interpolate(min(i * 1.0, line.length)).coords[0]
        if _free(sf, x, y) and _cls(sf, x, y) not in ("path_paved", "pavement", "parking"):
            cur.append((x, y))
        else:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    import numpy as np
    def zf(xs, ys, sf=sf):
        return np.array([float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0) + .045
                         for x, y in zip(np.atleast_1d(xs), np.atleast_1d(ys))])
    for run in runs:
        if LineString(run).length < 2.5: continue
        m.ribbon(mat, run, width, zf)


def _planter(m, sf, x, y, s=.65, h=.55):
    """Concrete planter box with soil and a low shrub."""
    c = _cls(sf, x, y)
    if c is None or c in _BLOCK or R.in_lane(x, y, .45): return
    z = float(ground(x, y))
    ring = [(x - s / 2, y - s / 2), (x + s / 2, y - s / 2), (x + s / 2, y + s / 2), (x - s / 2, y + s / 2)]
    inner = [(x - s / 2 + .08, y - s / 2 + .08), (x + s / 2 - .08, y - s / 2 + .08), (x + s / 2 - .08, y + s / 2 - .08), (x - s / 2 + .08, y + s / 2 - .08)]
    m.prism("concrete", ring, z - .05, z + h, holes=[inner], top=False)
    m.prism("soil", inner, z - .05, z + h - .12)
    m.shape("hedge", shapely.buffer(Point(x, y), .3, 4), z + h - .1, up=True)


def _table(m, sf, x, y, z):
    """Cafe table with two stools; skipped where a car drives through."""
    c = _cls(sf, x, y)
    if c is None or c in _BLOCK or R.in_lane(x, y, .45): return
    m.tube("metal", [(x, y, z), (x, y, z + .72)], .035, 6, "#4a4d4f")
    m.polygon("plastic", _circle(x, y, .4, 10), z + .74, color="#c8bda2")
    for a in (.6, 2.7):
        sx, sy = x + .8 * math.cos(a), y + .8 * math.sin(a)
        m.tube("plastic", [(sx, sy, z), (sx, sy, z + .44)], .17, 8, color="#7e8a80")


def _parasol(m, sf, x, y, color="#a85740"):
    c = _cls(sf, x, y)
    if c is None or c in _BLOCK or R.in_lane(x, y, .45): return
    z = float(ground(x, y)) + _DZ.get(c, 0.0)
    m.tube("metal", [(x, y, z), (x, y, z + 2.4)], .03, 6, "#4a4d4f")
    m.revolve("fabric", [(1.3, z + 2.0), (0.0, z + 2.45)], (x, y, 0), sides=8, color=color, smooth=False)


def _garden(m, ring):
    """Community plot: low wood frame, soil, a few rows."""
    z = float(ground(sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)))
    m.prism("wood", ring, z - .05, z + .3, holes=[_shrink(ring, .12)], top=False)
    m.prism("soil", _shrink(ring, .12), z - .05, z + .2)


def _shrink(ring, d):
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    return [(cx + (x - cx) * .92, cy + (y - cy) * .92) for x, y in ring]


def build(cell, m, lod):
    sf = surfaces(cell)
    # worn path: from the Невестина скала gate towards the tower entrance and the car park
    _path(m, sf, [(12, -1097), (22, -1093), (34, -1090), (44, -1092)])
    _path(m, sf, [(10, -1101), (16, -1110), (24, -1114), (34, -1112)])
    # community garden plots mapped east of the office
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=garden":
            poly = shapely.Polygon(a["ring"])
            if poly.is_empty or poly.area < 5: continue
            _garden(m, a["ring"])
    if lod == 0:
        # cafe terrace 1: beside the shop on Невестина скала (183, -1083)
        for x, y in ((184, -1087), (186, -1083), (183, -1080), (187, -1077)):
            _table(m, sf, x, y, _z(sf, x, y))
        _planter(m, sf, 181, -1090); _planter(m, sf, 180, -1085); _planter(m, sf, 189.5, -1077)
        _parasol(m, sf, 185, -1083)
        # cafe terrace 2: plaza south of the office; a service road cuts it diagonally,
        # the tables follow the free strip on its west side
        for x, y in ((111, -1178), (113, -1171), (116, -1164), (120, -1157)):
            _table(m, sf, x, y, _z(sf, x, y))
        _planter(m, sf, 109, -1182); _planter(m, sf, 123, -1152); _planter(m, sf, 108, -1167)
        _parasol(m, sf, 114.5, -1171)
        # vending machine (mapped, no shelter) by the office corner
        if _free(sf, 184, -1076):
            z = float(ground(184, -1076))
            m.box("flat", (184, -1076, z + .95), (.85, .8, 1.9), rot=180, color="#5d6f63")
            m.box("glass_shop", (184, -1076.42, z + 1.15), (.6, .04, 1.1), rot=180)
    else:
        _planter(m, sf, 179.5, -1090); _planter(m, sf, 189.5, -1077)


def place(cell):
    sf = surfaces(cell)
    r = rng("c09_02", "furn")
    for x, y, rot in [(113, -1166, 0), (127, -1164, 180), (177, -1085, 90), (188, -1084, -90),
                      (60, -1112, 0), (36, -1094, 0)]:
        if not _free(sf, x, y): continue
        yield "furniture/bench_iron_flat", x, y, _z(sf, x, y), rot + r.uniform(-10, 10), 1.0
    for x, y in [(112, -1176), (130, -1152), (181, -1077)]:
        if _free(sf, x, y): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0
    for x, y in [(181, -1090), (180, -1085), (189.5, -1077), (109, -1182), (123, -1152), (108, -1167)]:
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK or R.in_lane(x, y, .45): continue
        yield "trees/shrub", x, y, float(ground(x, y)) + .3, r.uniform(0, 180), .32