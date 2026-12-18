"""c37_07 - the green strip between Tsarigradsko shose and the bl.106/107 slabs,
the courts of bl.126-128 and the Elitsa Bagryana blocks, the two mapped
playground points.

Added here (the ground lays the grass, pavements and kerbs):
  - a worn gravel walk along the whole strip with three side links to the
    pavement, two flower beds and benches under the trees
  - playground sets at the two mapped playground points
  - worn slab paths and clothes lines in the courts of bl.126 / bl.127 / bl.128
Nothing in traffic lanes or inside buildings; heights from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c37_07"

DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "carriageway": 0.0}

PARK = Polygon([(5771.8, -176.6), (5633.0, -43.2), (5623.6, -54.0), (5762.4, -187.2)])
WALK = LineString([(5628.3, -48.6), (5767.1, -181.9)])          # strip centre line
PLAYGROUNDS = [(5666.12, -25.53), (5613.64, -176.32)]

COURT_PATHS = [
    # bl.126 -> bl.127 -> along to the Elitsa Bagryana row
    ([(5700, -26), (5712, -33), (5726, -40), (5740, -47), (5752, -52)], 1.8),
    # from Kosta Lulchev into the court between the 4-floor blocks and the slab
    ([(5744, -95), (5752, -84), (5760, -72), (5766, -60)], 1.6),
    # bl.109 court, between it and the slabs
    ([(5762, -132), (5770, -140), (5778, -148)], 1.6),
]
CLOTHESLINES = [
    ((5717.0, -35.0), (5722.0, -31.0)),     # bl.126/127 court
    ((5757.0, -66.0), (5762.0, -63.0)),     # court by Kosta Lulchev
]
BEDS = [((5645.0, -66.0), 5.5, 2.2), ((5750.0, -165.0), 5.5, 2.2)]
FLOWER = ("#8a5a6a", "#a8763f", "#6f5a8a", "#b0894a")

DIRT_DARK = ("#a89c86", "#b0a48e")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _site():
    sf = surfaces(CELL)

    def cls(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, p):
                return k
        return None

    def z(x, y, c=None):
        return float(ground(x, y)) + DZ.get(c or cls(x, y), 0.06)

    def free(x, y, ok=None, lane=0.3):
        c = cls(x, y)
        if c in ("building", "carriageway", "cut"):
            return False
        if ok is not None and c not in ok:
            return False
        return not R.in_lane(x, y, lane)

    return sf, cls, z, free


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, clip):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(clip)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patches))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    fab = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(fab)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "c37_07")
    sf, cls, z, free = _site()
    bx = shapely.box(*D.cells[cell]["bounds"])

    # ---- the strip walk: gravel, worn darker patches (above the ground's dry-grass cores)
    _ribbon(m, [tuple(WALK.coords[0]), tuple(WALK.coords[1])], 2.4, "gravel", "#c3b9a3",
            0.14, 4, r, DIRT_DARK + DIRT_LIGHT, PARK)
    # side links from the walk to the pavement on the boulevard side (NE) and
    # towards the slabs (SW): short, only where the ground is free
    for t, side in ((40, 1), (95, -1), (150, 1)):
        p = WALK.interpolate(t)
        n = np.array([0.692, 0.721]) * side            # across the strip
        q = (p.x + n[0] * 9, p.y + n[1] * 9)
        if free(q[0], q[1], ok=("grass", "yard", "path_paved", "pavement")):
            _ribbon(m, [(p.x, p.y), (q[0], q[1])], 1.6, "gravel", "#c8bea8", 0.14, 3,
                    r, DIRT_DARK, PARK.union(bx))

    # ---- flower beds at the two ends of the strip
    for (cx, cy), a, b in BEDS:
        ring = []
        for k in range(18):
            t = 2 * math.pi * k / 18
            ring.append((cx + a * math.cos(t) * 0.92, cy + b * math.sin(t) * 0.92))
        outer = shapely.Polygon(ring)
        if not PARK.contains(Point(cx, cy)):
            continue
        m.drape("soil", outer, 0.14, 2, "#6d5a42")
        for _ in range(7):
            t = r.uniform(0, 2 * math.pi)
            rr = math.sqrt(r.random())
            x, y = cx + a * rr * math.cos(t) * 0.85, cy + b * rr * math.sin(t) * 0.85
            gz = float(ground(x, y)) + 0.14
            m.tri("leaf", [(x - 0.32, y - 0.32, gz), (x + 0.32, y - 0.32, gz), (x, y + 0.3, gz + 0.5)],
                  color=r.choice(FLOWER))

    # ---- court paths and clothes lines
    for pts, w in COURT_PATHS:
        _ribbon(m, pts, w, "paving_slab", "#c6c2b8", 0.15, 4, r, ("#b2aea4", "#c2bcae"), bx)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)

    # ---- (the two mapped playground points get their sets from place())


def place(cell):
    r = rng(cell, "place")
    sf, cls, z, free = _site()

    # benches on the strip walk, facing across it
    for t, side in ((35, -1), (96, 1), (158, -1)):
        p = WALK.interpolate(t)
        n = np.array([0.692, 0.721]) * side
        x, y = p.x + n[0] * 2.2, p.y + n[1] * 2.2
        if free(x, y, ok=("grass", "path_paved", "pavement")):
            yield "furniture/bench_iron", x, y, z(x, y), \
                math.degrees(math.atan2(-n[1], -n[0])) + r.uniform(-10, 10), 1.0
    # bin where the walk meets the pavement
    p = WALK.interpolate(95)
    x, y = p.x + 0.692 * 8, p.y + 0.721 * 8
    if free(x, y, ok=("grass", "pavement", "path_paved")):
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # picnic table in the court by Kosta Lulchev
    x, y = 5753.0, -77.0
    if free(x, y, ok=("yard", "grass")):
        yield "furniture/picnic_table", x, y, z(x, y), r.uniform(0, 180), 1.0

    # ---- small play sets at the two mapped playground points
    for (x, y) in PLAYGROUNDS:
        if not free(x, y, ok=("grass", "yard", "playground")):
            continue
        a = r.uniform(0, 360)
        yield "furniture/slide", x + 1.6, y + 0.6, z(x, y), a + 180, 1.0
        yield "furniture/swing", x - 2.2, y - 1.0, z(x, y), a, 1.0
        yield "furniture/spring_rider", x + 0.4, y - 2.4, z(x, y), a + 90, 1.0