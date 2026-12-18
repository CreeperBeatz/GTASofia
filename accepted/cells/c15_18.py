"""c15_18 — courtyards of ж.к. Зона Б-5 west of бул. Александър Стамболийски.

What the generic modules leave empty, filled here (all at lod 0 only):
  - worn dirt paths from the stairwell entrances to the paved walks people really use
  - clothes lines in the grass pockets between бл. 15 and the small buildings
  - benches by the basketball pitch and the playground, picnic tables in the garden
  - the plots of the community garden "Градина на доброто" (leisure=garden area)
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

# clothes lines: x, y, angle(deg), span — filtered at build time against the ground
LINES = [(1300, 2082, 8, 8), (1295, 2092, -14, 7), (1352, 2152, 80, 7), (1362, 2160, 95, 6)]
# benches / tables: x, y, rot(deg), prop name
FURN = [(1332, 2140, 180, "furniture/bench_iron"), (1258, 2148, 90, "furniture/bench"),
        (1262, 2143, 90, "furniture/bench"), (1245, 2070, 0, "furniture/picnic_table"),
        (1224, 2088, 30, "furniture/picnic_table")]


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
    """Doorway points, pushed 1.2 m out of the facade along the edge normal."""
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or i >= len(ring) or i + 1 >= len(ring) + 1 and len(ring) < 2: continue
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
    """Dirt strips from entrances to the nearest paved walk, only across open ground."""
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
            # a slight bend, so the strip is not a ruler line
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


def _garden_plots(cell, m, sf, r):
    """The allotment plots of a leisure=garden area: low wood frames with soil."""
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "leisure=garden": continue
        poly = Polygon(a["ring"], a.get("holes") or [])
        x0, y0, x1, y1 = poly.bounds
        placed = 0
        for yy in np.arange(y0 + 4, y1 - 3, 7.5):
            for xx in np.arange(x0 + 4, x1 - 3, 6.5):
                if placed >= 8: break
                jx, jy = xx + r.uniform(-1.5, 1.5), yy + r.uniform(-1.5, 1.5)
                if not poly.contains(Point(jx, jy)) or not _free(sf, jx, jy): continue
                if not all(_free(sf, jx + dx, jy + dy) for dx, dy in ((1.6, 0), (-1.6, 0), (0, 2.2), (0, -2.2))): continue
                z = float(ground(jx, jy)) + .06
                w, h, t = 3.2, .3, .07
                for dx, dy, sx, sy in ((0, -1.3, w, t), (0, 1.3, w, t), (-1.6, 0, t, w - 2 * t), (1.6, 0, t, w - 2 * t)):
                    m.box("wood", (jx + dx, jy + dy, z + h / 2), (sx, sy, h), rot=r.uniform(-2, 2), color="#8a7355")
                m.polygon("soil", [(jx - 1.5, jy - 1.2), (jx + 1.5, jy - 1.2), (jx + 1.5, jy + 1.2), (jx - 1.5, jy + 1.2)], z + .04)
                placed += 1


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "cells")
    sf = surfaces(cell)
    _worn_paths(cell, m, sf, r)
    for x, y, a, s in LINES:
        _clothesline(m, x, y, a, s, sf, r)
    _garden_plots(cell, m, sf, r)


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, name in FURN:
        c = _cls(sf, x, y)
        if c not in _WALK or R.in_lane(x, y, .4): continue
        yield name, x, y, round(float(ground(x, y)) + _DZ.get(c, .06), 2), rot, 1.0