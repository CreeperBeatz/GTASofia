"""c59_-21 — Gorublyane South villa district: the small things a mapped city has no class for.

Lod 0 only (all of it is garden-scale, invisible from far away):
  * clothes lines in the side and back gardens of the houses — two posts,
    a sagging wire and a few hung pieces of laundry,
  * one transformer substation: concrete pad, gravel apron, grey-green
    cabinet with door leaves and louvres, on the public grass where the
    service road bends east at the south end of the cell.

Nothing stands in a traffic lane or inside a building; every height is
taken from ground(x, y).  Lod 1 builds nothing at all.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks.data import D, ground, rng, surfaces
from ks import roads as R
from ks.build import arch_of

# ---- the clothes lines
LINE_H = 1.85            # post height above ground
SAG = 0.14               # how much the wire sags in the middle
LINE_LEN = (6.0, 8.0)    # length of one line, metres
CLOTH = 4                # max pieces of laundry per line
CLOTH_COL = ("#d9d5cb", "#c3ccd1", "#c9baa7", "#adb5a6", "#93a0ab")   # sun-faded sheets
TOWEL_COL = "#b3564a"    # the occasional red towel
MAX_LINES = 7            # no village square, a handful of gardens
MIN_APART = 12.0         # two lines at least this far apart

# ---- the substation (checked by hand: public grass, 8 m off the lane, 5 m from a tree)
SUB_X, SUB_Y = 10165.0, -5769.5
SUB_ROT = 24.0           # degrees, parallel to the bend of the service road
PAD = (3.6, 2.4, 0.22)   # concrete pad x, y, height
CAB = (2.3, 1.1, 1.72)   # cabinet x, y, height above the pad
CAB_COL = "#78816f"      # grey-green sheet metal, ND "substation" colour


def build(cell, m, lod):
    if lod: return                                      # lod 1 and above: nothing
    r = rng(cell, "details")
    _clothes_lines(cell, m, r)
    _substation(m, r)


# ---------------------------------------------------------------- the gardens
def _gardens(cell):
    """(house polygons, obstacle points) for the placement checks."""
    bx = D.cells[cell]["bounds"]; near = box(*bx).buffer(30)
    houses = [Polygon(b.ring) for b in D.in_cell("buildings", cell) if b.poly().intersects(near)]
    blocks = [Point(t["x"], t["y"]).buffer(1.6) for t in D.points.get("tree", []) if near.contains(Point(t["x"], t["y"]))]
    blocks += [Point(p["x"], p["y"]).buffer(1.8) for p in D.points.get("light_pole", []) + D.points.get("street_lamp", []) if near.contains(Point(p["x"], p["y"]))]
    obst = shapely.union_all(blocks) if blocks else None
    return houses, obst


def _clear(pt, houses, obst):
    x, y = pt
    if R.in_lane(x, y, margin=.4): return False
    if any(h.buffer(.6).covers(Point(x, y)) for h in houses): return False
    if obst is not None and obst.covers(Point(x, y)): return False
    return True


def _clothes_lines(cell, m, r):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty: return
    houses, obst = _gardens(cell)
    base = yard.buffer(-1.3)                             # stay inside the garden fence
    taken = []
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        if len(taken) >= MAX_LINES: break
        if arch_of(b) != "house": continue
        hp = Polygon(b.ring)
        if yard.distance(hp) > 2: continue
        # a grid over the garden ring around this house
        ring = base.intersection(hp.buffer(12)).difference(hp.buffer(1.5))
        if ring.is_empty: continue
        cands = []
        x0, y0, x1, y1 = ring.bounds
        for x in np.arange(x0, x1 + .1, 2.0):
            for y in np.arange(y0, y1 + .1, 2.0):
                p = Point(x, y)
                if not ring.covers(p): continue
                d = hp.distance(p)
                if not 2.0 < d < 9.0: continue
                cands.append((d, x, y))
        if not cands: continue
        r.shuffle(cands)
        for d, x, y in cands:
            # parallel to the closest wall of the house
            cs = list(hp.exterior.coords)[:-1]
            e = min(cs, key=lambda q: math.dist(q, (x, y)))
            i = cs.index(e)
            p, q = cs[i], cs[(i + 1) % len(cs)]
            dv = np.array([q[0] - p[0], q[1] - p[1]]); dv /= np.linalg.norm(dv)
            L = r.uniform(*LINE_LEN)
            p1 = (x - dv[0] * L / 2, y - dv[1] * L / 2); p2 = (x + dv[0] * L / 2, y + dv[1] * L / 2)
            mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
            if not (ring.covers(Point(*p1)) and ring.covers(Point(*p2))): continue
            if not all(_clear(p, houses, obst) for p in (p1, p2, mid)): continue
            line = LineString([p1, p2])
            if obst is not None and obst.intersects(line): continue
            if any(math.dist((x, y), t) < MIN_APART for t in taken): continue
            taken.append((x, y))
            _line(m, p1, p2, r)
            break


def _line(m, p1, p2, r):
    """Two posts, a sagging wire and the laundry on it."""
    z1, z2 = float(ground(*p1)), float(ground(*p2))
    for (x, y, z) in ((p1[0], p1[1], z1), (p2[0], p2[1], z2)):
        m.tube("metal_dark", [(x, y, z - .06), (x, y, z + LINE_H)], .035, 6, color="#63665f")
    za, zb = z1 + LINE_H, z2 + LINE_H
    t = np.linspace(0, 1, 5)
    wire = [(p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u, za + (zb - za) * u - SAG * math.sin(math.pi * u)) for u in t]
    m.tube("metal", wire, .006, 4, caps=False, color="#8b8e8a")
    n = r.randint(2, CLOTH + 1)
    for i in range(n):
        u = (i + .5) / n + r.uniform(-.06, .06)
        u = min(max(u, .08), .92)
        w = r.uniform(.5, .95); h = r.uniform(.6, 1.15)
        cx = p1[0] + (p2[0] - p1[0]) * u; cy = p1[1] + (p2[1] - p1[1]) * u
        cz = za + (zb - za) * u - SAG * math.sin(math.pi * u)
        dv = np.array([p2[0] - p1[0], p2[1] - p1[1]]); dv /= np.linalg.norm(dv)
        a = (cx - dv[0] * w / 2, cy - dv[1] * w / 2, cz); b = (cx + dv[0] * w / 2, cy + dv[1] * w / 2, cz)
        c = (b[0], b[1], cz - h); d = (a[0], a[1], cz - h)
        col = TOWEL_COL if r.random() < .12 else r.choice(CLOTH_COL)
        m.quad("fabric", a, b, c, d, col)                    # fabric is double-sided


# ---------------------------------------------------------------- substation
def _substation(m, r):
    x, y = SUB_X, SUB_Y
    z = float(ground(x, y))
    c, s = math.cos(math.radians(SUB_ROT)), math.sin(math.radians(SUB_ROT))
    ux, uy = (c, s), (-s, c)                                # cabinet's own x and y axes
    P = lambda a, b, zz: (x + a * ux[0] + b * uy[0], y + a * ux[1] + b * uy[1], zz)
    apron = Point(x, y).buffer(2.6, 12)
    m.drape("gravel", apron, .09, 2)                       # a spread gravel layer, above the grass
    m.box("concrete", (x, y, z + PAD[2] / 2), PAD, SUB_ROT, color="#b6b2a9")
    z0 = z + PAD[2]
    m.box("metal", (x, y, z0 + CAB[2] / 2), CAB, SUB_ROT, color=CAB_COL)
    # two door leaves on the long front face, standing 2 cm proud
    dw = 1.0
    for sgn in (-1, 1):
        ca = sgn * (dw / 2 + .02)
        m.box("metal_dark", P(ca, CAB[1] / 2 + .02, z0 + .12 + (CAB[2] - .30) / 2), (dw, .04, CAB[2] - .30), SUB_ROT, color="#5d665a")
        m.box("metal_dark", P(sgn * .12, CAB[1] / 2 + .06, z0 + CAB[2] * .55), (.05, .03, .16), SUB_ROT, color="#4a5248")
    # louvres on the back face
    for i in range(4):
        zz = z0 + .5 + i * .18
        m.box("metal_dark", P(0, -CAB[1] / 2 - .015, zz + .035), (1.4, .03, .07), SUB_ROT, color="#4a5248")