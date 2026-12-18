"""c10_19 - 57. SU "Sv. Naum Ohridski": the school block, two sports halls and the artificial pitches.

The yard between the halls and the school is bare asphalt and grass. What it needs: a worn path
from the gate up past the halls to the school door, a bench or two in the sun, bins, a bike rack
at the gate and two small soil beds by the entrance - the everyday furniture of a school yard.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, surfaces, rng
from ks import roads as R


# ---------- small local helpers (copied, cells are standalone) ----------
def _site(cell):
    bx = shapely.box(*D.cells[cell]["bounds"])
    hs = shapely.union_all([b.poly() for b in D.buildings if shapely.intersects(bx, b.poly())]) if D.buildings else shapely.GeometryCollection()
    return bx, hs


def _ok(x, y, bx, hs, margin=.3):
    x0, y0, x1, y1 = bx.bounds
    if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1): return False
    if hs.contains(Point(x, y)): return False
    if R.in_lane(x, y, margin): return False
    return True


def _z(x, y, sf):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "parking", "yard", "carriageway"):
        g = sf.get(k)
        if g is not None and g.contains(p): return float(ground(x, y)) + .13
    return float(ground(x, y)) + .06


def _path(m, pts, width, dz=.13, color=None, lift=0.0):
    """A worn paved path: flat strip on the terrain, edges kept out of the traffic lanes."""
    p = [q for q in pts if not R.in_lane(q[0], q[1], .1)]
    if len(p) < 2: return
    m.ribbon("paving_slab", p, width, lambda xs, ys: ground(xs, ys) + dz + lift, color=color or "#b3aea2")


# ---------- props ----------
def place(cell):
    bx, hs = _site(cell)
    sf = surfaces(cell)
    r = rng(cell, "furniture")

    # bike rack and a bin by the gate on Kirilitsa
    for nm, px, py, rot in (("furniture/bike_rack", 299.5, 2236.5, 35.0),
                            ("furniture/bin_steel", 301.0, 2235.0, 0.0)):
        if _ok(px, py, bx, hs, .5): yield nm, px, py, _z(px, py, sf), rot, 1.0

    # benches in the yard between the halls and the school, facing the sun
    for nm, px, py, rot in (("furniture/bench", 353.0, 2356.0, 180.0),
                            ("furniture/bench_iron", 368.0, 2368.0, 205.0),
                            ("furniture/bin_steel", 362.0, 2366.0, 0.0)):
        if _ok(px, py, bx, hs, .5): yield nm, px, py, _z(px, py, sf), rot, 1.0

    # by the long sports hall: a bench and the recycling bells the register maps
    for nm, px, py, rot in (("furniture/bench", 352.0, 2296.0, 150.0),
                            ("furniture/bin_stone", 349.0, 2291.0, 0.0)):
        if _ok(px, py, bx, hs, .5): yield nm, px, py, _z(px, py, sf), rot, 1.0

    # outdoor fitness corner for the older kids, on the grass east of the small hall
    if _ok(383.0, 2296.0, bx, hs, .5): yield "furniture/fitness", 383.0, 2296.0, _z(383.0, 2296.0, sf), 20.0, 1.0


# ---------- own geometry ----------
def build(cell, m, lod):
    if lod > 0: return
    bx, hs = _site(cell)
    sf = surfaces(cell)
    r = rng(cell, "yard")

    # the worn path: from the service road up between the two halls to the school door
    _path(m, [(351.0, 2288.0), (355.0, 2306.0), (358.0, 2330.0), (359.0, 2352.0), (358.0, 2372.0)], 1.7)
    # a branch to the long hall door and to the pitches
    _path(m, [(355.0, 2306.0), (349.0, 2312.0), (344.0, 2318.0)], 1.4)
    _path(m, [(358.0, 2330.0), (350.0, 2334.0), (342.0, 2338.0)], 1.4)

    # paved forecourt in front of the school door
    x, y, rad = 358.0, 2374.0, 2.4
    n = 16
    ring = [(x + math.cos(2 * math.pi * i / n) * rad, y + math.sin(2 * math.pi * i / n) * rad) for i in range(n)]
    m.polygon("paving_slab", ring, lambda xs, ys: ground(xs, ys) + .15, color="#b6b1a5")

    # two small soil beds flanking the forecourt, low concrete edging
    for cx, cy, w, h, ang in ((352.5, 2379.5, 3.2, 1.2, 78.0), (364.5, 2377.5, 3.2, 1.2, 78.0)):
        if not _ok(cx, cy, bx, hs, .0): continue
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ring = [(cx + u * w / 2 * c - v * h / 2 * s, cy + u * w / 2 * s + v * h / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .12, color="#8a7a63")
        for i in range(4):                                   # edging kerbs
            p, q = ring[i], ring[(i + 1) % 4]
            L = math.hypot(q[0] - p[0], q[1] - p[1]); mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            m.box("concrete", (mx, my, float(ground(mx, my) + .16)), (L + .06, .12, .28),
                  rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#a5a199")
        # a few small shrubs: crossed leaf cards
        for i in range(4):
            u, v = r.uniform(-.35, .35), r.uniform(-.22, .22)
            px, py = cx + u * w * c - v * h * s, cy + u * w * s + v * h * c
            z0 = float(ground(px, py) + .12); sz = r.uniform(.45, .7)
            for a in (ang, ang + 90):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                m.quad("hedge", (px - ca * sz / 2, py - sa * sz / 2, z0), (px + ca * sz / 2, py + sa * sz / 2, z0),
                       (px + ca * sz / 2, py + sa * sz / 2, z0 + sz * .8), (px - ca * sz / 2, py - sa * sz / 2, z0 + sz * .8),
                       uv=[(0, 0), (1, 0), (1, 1), (0, 1)])