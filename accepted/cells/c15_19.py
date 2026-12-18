"""c15_19 — the heart of ж.к. Зона Б-5: бл. 7-17 towers, ДГ №81 „Лилия“, garage rows
along Одрин / Позитано, the older brick front against the tram line.

Filled here (lod 0 only):
  - worn dirt paths from the tower and kindergarten entrances to the paved walks
  - the kindergarten yard: swing, slide, sandbox, benches
  - clothes lines in the grass between the garage row and the brick houses
  - a vending machine kiosk at its mapped point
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

LINES = [(1301, 2359, 6, 8), (1294, 2367, -10, 7), (1305, 2350, 84, 6), (1240, 2318, 20, 7)]
FURN = [(1252, 2256, 0, "furniture/bench"), (1266, 2254, 0, "furniture/bench"),
        (1345, 2352, 90, "furniture/bench_iron"), (1352, 2356, 270, "furniture/bench_iron")]

KINDER = "w23056424"          # ДГ №81 „Лилия“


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


def _sandbox(m, x, y, sf, s=2.4):
    if not all(_free(sf, x + dx * s / 2, y + dy * s / 2) for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1))): return
    z = float(ground(x, y)) + .06
    h, t = .3, .08
    for dx, dy, sx, sy in ((0, -(s / 2 - t / 2), s, t), (0, s / 2 - t / 2, s, t),
                           (-(s / 2 - t / 2), 0, t, s - 2 * t), (s / 2 - t / 2, 0, t, s - 2 * t)):
        m.box("wood", (x + dx, y + dy, z + h / 2), (sx, sy, h), color="#8a7355")
    m.polygon("sand", [(x - s / 2 + t, y - s / 2 + t), (x + s / 2 - t, y - s / 2 + t),
                       (x + s / 2 - t, y + s / 2 - t), (x - s / 2 + t, y + s / 2 - t)], z + .05)


def _vending(m, x, y, sf, r):
    """The mapped vending machine: a tall cool-drinks cabinet with a dark glass front."""
    if not _free(sf, x, y): return
    z = float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "grass", .06)
    rot = r.uniform(-8, 8)
    m.box("metal", (x, y, z + .95), (.85, .8, 1.9), rot=rot, color="#7d8288")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + ca * .41, y + sa * .41            # front face 0.8 m toward +x(local)
    m.quad("glass_shop", (fx - sa * .3, fy + ca * .3, z + 1.75), (fx + sa * .3, fy - ca * .3, z + 1.75),
           (fx + sa * .3, fy - ca * .3, z + .5), (fx - sa * .3, fy + ca * .3, z + .5), color="#2e3a42")
    m.quad("sign", (fx - sa * .3, fy + ca * .3, z + 1.88), (fx + sa * .3, fy - ca * .3, z + 1.88),
           (fx + sa * .3, fy - ca * .3, z + 1.78), (fx - sa * .3, fy + ca * .3, z + 1.78), color="#b8452e")


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "cells")
    sf = surfaces(cell)
    _worn_paths(cell, m, sf, r)
    for x, y, a, s in LINES:
        _clothesline(m, x, y, a, s, sf, r)
    for p in D.points.get("vending_machine", []):
        if p["cell"] == cell: _vending(m, p["x"], p["y"], sf, r)
    # playground gear of the kindergarten
    b = D.by_id.get(KINDER)
    pg = sf.get("playground")
    if b is not None and pg is not None:
        cx, cy = b["centre"]
        parts = list(getattr(pg, "geoms", [pg]))
        g = min(parts, key=lambda p: p.distance(Point(cx, cy)))
        if g.distance(Point(cx, cy)) <= 60:
            x0, y0, x1, y1 = g.bounds
            spots = [(x0 + (x1 - x0) * .3, y0 + (y1 - y0) * .35),
                     (x0 + (x1 - x0) * .7, y0 + (y1 - y0) * .55),
                     (x0 + (x1 - x0) * .5, y0 + (y1 - y0) * .8)]
            for i, (px, py) in enumerate(spots):
                if not _free(sf, px, py): continue
                z = float(ground(px, py)) + _DZ.get(_cls(sf, px, py) or "grass", .06)
                if i == 0:
                    m.add(_swing_mesh(r), pos=(px, py, z), rot=r.uniform(0, 360))
                elif i == 1:
                    m.add(_slide_mesh(r), pos=(px, py, z), rot=r.uniform(0, 360))
                else:
                    _sandbox(m, px, py, sf)


def _swing_mesh(r):
    from ks import Mesh
    m = Mesh()
    z = 0.0
    for sx in (-1.1, 1.1):
        for sy in (-1, 1):
            m.tube("metal", [(sx, sy * .9, z), (sx, sy * .15, 2.1)], .04, 5)
    m.tube("metal", [(-1.1, 0, 2.1), (1.1, 0, 2.1)], .045, 5)
    for sx in (-.35, .35):
        m.tube("metal", [(sx, 0, 2.05), (sx, 0, .55)], .012, 4, caps=False)
    m.box("plastic", (0, 0, .5), (.4, .25, .06), color=r.choice(["#b0523e", "#3e6ab0", "#c99a2e"]))
    return m


def _slide_mesh(r):
    from ks import Mesh
    m = Mesh()
    m.box("metal", (0, 0, .55), (.5, .5, 1.1), color="#6d7276")
    # chute: three quads down to the ground
    m.quad("metal", (.25, -.25, 1.1), (.25, .25, 1.1), (1.7, .3, .08), (1.7, -.3, .08), color="#b0523e")
    m.quad("metal", (.25, -.28, 1.1), (1.7, -.33, .05), (1.7, -.33, .18), (.25, -.28, 1.25), color="#8a4632")
    m.quad("metal", (.25, .28, 1.1), (.25, .28, 1.25), (1.7, .33, .18), (1.7, .33, .05), color="#8a4632")
    for sy in (-1, 1):
        m.tube("metal", [(-.2, sy * .2, 0), (-.2, sy * .2, 1.3)], .03, 4)
    m.box("wood", (-.2, 0, 1.35), (.5, .55, .06), color="#8a7355")
    return m


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, name in FURN:
        c = _cls(sf, x, y)
        if c not in _WALK or R.in_lane(x, y, .4): continue
        yield name, x, y, round(float(ground(x, y)) + _DZ.get(c, .06), 2), rot, 1.0