"""c16_19 — east part of ж.к. Зона Б-5: бл. 7, 8, 12, the school yard of СУ „Братя Миладинови“,
the brick front along бул. Александър Стамболийски and the tram line at the north edge.

Filled here (lod 0 only):
  - worn dirt paths from entrances and gates to the paved school-yard walks
  - benches on the school-yard paths and beside the basketball court
  - clothes lines in the grass between бл. 12 and the small houses
  - an ATM kiosk at its mapped point on the open corner
"""
import math
import numpy as np
import shapely
from shapely.ops import nearest_points
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0., "bare": 0.}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_WALK = ("grass", "yard", "parking", "path_paved", "pavement", "path_unpaved",
         "flowerbed", "playground", "pitch", "wood", "bare")

LINES = [(1428, 2344, 10, 8), (1436, 2338, 100, 6), (1425, 2300, -6, 7), (1452, 2268, 14, 7)]
FURN = [(1494, 2318, 90, "furniture/bench_iron"), (1490, 2322, 270, "furniture/bench_iron"),
        (1444, 2328, 0, "furniture/bench"), (1478, 2224, 0, "furniture/bench"),
        (1487, 2290, 180, "furniture/bench_iron")]


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(p): return k
    for k in _WALK:
        g = sf.get(k)
        if g is not None and g.covers(p): return k
    return None


def _free(sf, x, y):
    return _cls(sf, x, y) in _WALK and not R.in_lane(x, y, .4)


def _entrance_pts(b):
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not ring: continue
        i = i % len(ring)
        p, q = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        L = float(np.linalg.norm(q - p))
        if L < 1: continue
        t = min(max(float(e.get("at") or 0) / L, 0), 1)
        pt = p + (q - p) * t
        es = b.get("edges") or []
        n = np.array(es[i]["normal"], float) if i < len(es) else np.array([0.0, 1.0])
        yield pt + n * 1.2


def _worn_paths(cell, m, sf, r, limit=8):
    walks = [sf.get(k) for k in ("path_paved", "pavement") if sf.get(k) is not None]
    if not walks: return
    walks = shapely.union_all(walks)
    n = 0
    for b in D.in_cell("buildings", cell):
        per_b = 0
        for pt in _entrance_pts(b):
            if n >= limit: return
            if per_b >= 2: break
            q = nearest_points(Point(pt), walks)[1]
            d = math.dist((pt[0], pt[1]), (q.x, q.y))
            if not (8 < d < 45): continue
            ok = True
            for t in np.arange(0, 1.01, 1.6 / max(d, 1)):
                x, y = pt[0] + (q.x - pt[0]) * t, pt[1] + (q.y - pt[1]) * t
                c = _cls(sf, x, y)
                if c not in ("grass", "yard", "parking", "path_unpaved", "flowerbed", "bare", "path_paved", "pavement") or R.in_lane(x, y, .3):
                    ok = False; break
            if not ok: continue
            mx, my = (pt[0] + q.x) / 2, (pt[1] + q.y) / 2
            off = r.uniform(-.06, .06) * d
            dx, dy = q.x - pt[0], q.y - pt[1]
            L = math.hypot(dx, dy) or 1
            curve = LineString([pt, (mx - dy / L * off, my + dx / L * off), (q.x, q.y)])
            m.drape("soil", curve.buffer(r.uniform(.55, .7), cap_style=2), .035, 2)
            n += 1; per_b += 1


CLOTH = ["#c8c2b4", "#aebfbf", "#c9a9a0", "#b4c0a8", "#d8d2c0", "#9fb0c4", "#bfb3a2", "#c4b8a0"]


def _clothesline(m, x, y, ang, span, sf, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ends = [(x + ca * s * span / 2, y + sa * s * span / 2) for s in (-1, 1)]
    if not all(_free(sf, px, py) for px, py in ends): return
    if not _free(sf, x, y): return
    z = float(ground(x, y)) + .05
    for px, py in ends:
        m.tube("metal_dark", [(px, py, z), (px, py, z + 1.88)], .045, 5, color="#4a4f52")
    for i, off in enumerate((-.3, .15, .55)):
        ox, oy = -sa * off, ca * off
        h = 1.75 - .12 * i
        sag = .12 + .08 * r.random()
        pts = [(ends[0][0] + ox, ends[0][1] + oy, z + h),
               (x + ox, y + oy, z + h - sag),
               (ends[1][0] + ox, ends[1][1] + oy, z + h)]
        m.tube("metal", pts, .02, 4, caps=False, color="#3a3e40")
        if r.random() < .95:
            for k in range(r.randint(3, 6)):
                u = r.uniform(-.78, .78)
                cx, cy = x + ox + ca * u * span / 2, y + oy + sa * u * span / 2
                ch, cw = r.uniform(.45, .72), r.uniform(.3, .5)
                zl = z + h - sag * (1 - u * u) - .02
                col = r.choice(CLOTH)
                m.quad("fabric", (cx - ca * cw / 2, cy - sa * cw / 2, zl),
                       (cx + ca * cw / 2, cy + sa * cw / 2, zl),
                       (cx + ca * cw / 2, cy + sa * cw / 2, zl - ch),
                       (cx - ca * cw / 2, cy - sa * cw / 2, zl - ch), color=col)


def _atm(m, x, y, sf, r):
    """A mapped ATM: a small concrete niche with a machine and a lit sign."""
    if not _free(sf, x, y): return
    z = float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "grass", .06)
    rot = r.uniform(-6, 6)
    m.box("concrete", (x, y, z + 1.15), (1.6, 1.0, 2.3), rot=rot, color="#b9b4a6")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + ca * .51, y + sa * .51
    m.quad("metal_dark", (fx - sa * .55, fy + ca * .55, z + 2.0), (fx + sa * .55, fy - ca * .55, z + 2.0),
           (fx + sa * .55, fy - ca * .55, z + 1.7), (fx - sa * .55, fy + ca * .55, z + 1.7), color="#7a3030")
    m.quad("glass_shop", (fx - sa * .4, fy + ca * .4, z + 1.5), (fx + sa * .4, fy - ca * .4, z + 1.5),
           (fx + sa * .4, fy - ca * .4, z + .9), (fx - sa * .4, fy + ca * .4, z + .9), color="#2e3a42")


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "cells")
    sf = surfaces(cell)
    _worn_paths(cell, m, sf, r)
    for x, y, a, s in LINES:
        _clothesline(m, x, y, a, s, sf, r)
    # the two mapped ATM points stand against a neighbour cell's wall — nothing safe to build here


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, name in FURN:
        c = _cls(sf, x, y)
        if c not in _WALK or R.in_lane(x, y, .4): continue
        yield name, x, y, round(float(ground(x, y)) + _DZ.get(c, .06), 2), rot, 1.0