"""c36_06 - Iztok west: the yard of school 119 SU "Acad. Mikhail Arnautov" with its
gate on Raiko Alekseev, the courts between the 1960s-70s blocks (bl.89, Raiko
Aleksieev 5, bl.70, bl.39, Raiko Alekseev 16), the kindergartens and the small
1950s-60s house row on Raiko Alekseev.

Added here (the ground lays grass, pavements, pitches and fences):
  - a worn slab path from the school gate across the yard to the school doors,
    a bench row and bike racks by the gate
  - worn paths and clothes lines in the block courts
  - front paths from the house doors to the pavement
Nothing in traffic lanes or inside buildings; heights from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c36_06"

DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "carriageway": 0.0}

SCHOOL = Polygon([(5357.9, -300.1), (5428.7, -370.8), (5464.8, -335.6), (5450.6, -321.1),
                  (5470.3, -302.0), (5411.3, -242.0), (5357.9, -300.1)])
GATE = (5494.07, -312.63)

COURT_PATHS = [
    # court between bl.70 and the Latinca 12 block, grass to the lane
    ([(5487, -322), (5483, -327), (5479, -331)], 1.6),
    # gap between the school's east wing and the next block
    ([(5455, -310), (5460, -305), (5465, -300)], 1.6),
    # short link north of bl.70 towards the gate apron
    ([(5489, -321), (5485, -325)], 1.4),
]
CLOTHESLINES = [
    ((5484.0, -326.0), (5488.0, -322.0)),     # bl.70 court
    ((5487.0, -305.0), (5492.0, -301.0)),     # Raiko Aleksieev 10 court
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#c9c3b6", "#beb8ab")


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
    r = rng(cell, "c36_06")
    sf, cls, z, free = _site()
    bx = shapely.box(*D.cells[cell]["bounds"])
    shapely.prepare(SCHOOL)

    # ---- school gate: no worn apron - the gate marker stands mid-carriageway
    # (every spot within 5 m is traffic lane), so nothing is draped here;
    # the benches / bike racks in place() carry the gate approach.

    # ---- court paths and clothes lines
    for pts, w in COURT_PATHS:
        _ribbon(m, pts, w, "paving_slab", "#c6c2b8", 0.15, 4, r, PATCH_DARK + PATCH_LIGHT, bx)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)

    # ---- front paths of the house row on Raiko Alekseev (18, 20, 9, 16)
    pav = sf.get("pavement")
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "detached", "yes") or (b.levels or 1) > 3:
            continue
        poly = b.poly()
        c = poly.centroid
        # nearest pavement point as the target
        if pav is None or pav.is_empty:
            continue
        q = nearest_points(c, pav)[1]
        door = nearest_points(c, LineString(poly.exterior.coords))[1]
        if math.hypot(q.x - door.x, q.y - door.y) < 2.5 or \
           math.hypot(q.x - door.x, q.y - door.y) > 24:
            continue
        mx, my = (door.x + q.x) / 2, (door.y + q.y) / 2
        pts = [(door.x, door.y), (mx, my), (q.x, q.y)]
        ok_pts = True
        line = LineString(pts)
        for i in range(13):
            p = line.interpolate(i / 12, normalized=True)
            if not free(p.x, p.y, ok=("yard", "grass", "pavement", "path_paved", "bare"), lane=0.4):
                ok_pts = False
                break
        if not ok_pts:
            continue
        mat = "paving_slab" if r.random() < 0.6 else "gravel"
        _ribbon(m, pts, 1.3, mat, "#c6c2b8" if mat == "paving_slab" else "#c3b9a3",
                0.15, 3, r, PATCH_DARK, bx)


def place(cell):
    r = rng(cell, "place")
    sf, cls, z, free = _site()

    # bench row and bins by the school gate; bike racks
    for i, (dx, dy) in enumerate(((-2.5, 1.5), (0.5, 3.0), (3.5, 4.5))):
        x, y = GATE[0] + dx, GATE[1] + dy
        if free(x, y, ok=("grass", "yard", "pavement", "path_paved")):
            yield "furniture/bench", x, y, z(x, y), 215 + r.uniform(-8, 8), 1.0
    for (dx, dy) in ((-4.0, 2.5), (-5.2, 3.6)):
        x, y = GATE[0] + dx, GATE[1] + dy
        if free(x, y, ok=("grass", "yard", "pavement", "path_paved")):
            yield "furniture/bike_rack", x, y, z(x, y), 30 + r.uniform(-10, 10), 1.0
    # bench by the pitch, near the mapped waste point
    x, y = 5523.0, -352.0
    if free(x, y, ok=("grass", "yard")):
        yield "furniture/bench", x, y, z(x, y), 140, 1.0
    # bin in the bl.70 court
    x, y = 5486.0, -328.0
    if free(x, y, ok=("yard", "grass")):
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # kindergarten: a bench by its yard
    for (x, y, rot) in ((5535.0, -243.0, 90), (5527.0, -252.0, 200)):
        if free(x, y, ok=("grass", "yard", "playground")):
            yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-10, 10), 0.95