"""Cell c12_00 — Gotse Delchev, the park block.

The everyday layer the map data does not carry: worn dirt paths through the
park between the bus stop, the playground, the statue and the hospital gate;
clothes lines in the бл.243 yard; a ТП substation hut by the power line at the
park's west edge; vending machines by the shop row; flowerbeds in the hospital
garden; a bench by the basketball court. Nothing touches a traffic lane or the
inside of a building.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.10          # worn dirt over grass/yard (both drape at 0.06): 4 cm clear
PATH_W = 1.3            # half-width of the worn ribbon
SOIL_TINTS = (None, "#c9c2b4", "#b7a894")
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07
KERB_H = 0.22           # low kerb around flowerbeds
SOIL_BED_DZ = 0.10
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#c9c3b5", "#93a7b8", "#b3766a", "#7d8a6a", "#cfc7ae", "#8899a8", "#d6d2c4"]

# worn paths: polylines across the park and its links
PATHS = [
    [(634, -1537), (645, -1520), (654, -1509), (668, -1502), (682, -1496), (690, -1509), (695, -1495)],
    [(682, -1496), (692, -1490), (700, -1478), (704, -1466)],
    [(682, -1496), (680, -1480), (678, -1462), (677, -1450)],
    [(690, -1509), (710, -1520), (730, -1535), (745, -1545), (757, -1551)],
]
# clothes lines: (post a, post b, n posts)
LINES = [
    ((753, -1548), (761, -1549), 3),
    ((754, -1552), (761, -1552), 2),
]
# flowerbeds: (cx, cy, rx, ry)
FLOWERBEDS = [
    (676.5, -1444.5, 3.0, 2.0),
    (682.0, -1448.0, 2.4, 1.7),
]
# ТП hut: (x, y, rot)
TP = [(631, -1508, 15)]
# vending machines by the shop row: (x, y, facing deg, colour)
VENDING = [
    (748.4, -1477.9, 90, "#8a4438"),
    (749.6, -1477.9, 90, "#46586a"),
]
# extra furniture for place(): (name, x, y, rot_deg)
PROPS = [
    ("furniture/bench", 771.0, -1481.0, 0),      # by the basketball court, facing it
    ("furniture/bench", 684.0, -1498.5, 90),     # in the park by the path loop
]


# ------------------------------------------------------------------ helpers
def _land(sf):
    gs = [sf[k] for k in ("grass", "yard") if sf.get(k) is not None and not sf[k].is_empty]
    return unary_union(gs) if gs else None


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _blob(cx, cy, rx, ry, r, n=13, wob=.35):
    a0 = r.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        k = 1 + wob * (r.random() * 2 - 1)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return shapely.geometry.Polygon(pts)


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad: A, B, C, D counter-clockwise from one side."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


# ------------------------------------------------------------------ pieces
def _paths(m, land, r, lod):
    if land is None:
        return
    for pts in PATHS:
        worn = LineString(pts).buffer(PATH_W * r.uniform(.85, 1.1), cap_style=2, join_style=2).intersection(land)
        if worn.is_empty or worn.area < 5:
            continue
        mat = "gravel" if r.random() < .45 else "soil"
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 8, r.choice(SOIL_TINTS))


def _clothesline(m, sf, a, b, n, r):
    if not all(_clear_of(sf, x, y, .5) for x, y in (a, b)):
        return
    ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
    posts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]
    for x, y in posts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
    for i in range(len(posts) - 1):
        x0, y0 = posts[i]; x1, y1 = posts[i + 1]
        z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
        zm = (z0 + z1) / 2 - SAG
        m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
               WIRE_R, 4, "#5c5f63", caps=False)
        # a couple of hanging cloths
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 2: continue
        for k in range(r.randint(1, 3)):
            t = r.uniform(.15, .75)
            cx, cy = x0 + dx * t, y0 + dy * t
            cz = ground(x0, y0) + WIRE_Z * (1 - t) + ground(x1, y1) * t - SAG * 4 * t * (1 - t) * .5
            w = r.uniform(.8, 1.4); h = r.uniform(.9, 1.45)
            ux, uy = dx / L * w / 2, dy / L * w / 2
            col = r.choice(CLOTH)
            _dbl(m, "fabric", (cx - ux, cy - uy, cz - .02), (cx + ux, cy + uy, cz - .02),
                 (cx + ux, cy + uy, cz - h), (cx - ux, cy - uy, cz - h), col)


def _tp_hut(m, x, y, rot, r):
    gz = ground(x, y) + .06
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    m.box("concrete", (x, y, gz + .09), (2.6, 2.0, .18), rot=rot, color="#a9a59a", bottom=False)
    m.box("concrete", (x, y, gz + 1.25), (2.4, 1.8, 2.14), rot=rot, color="#b6b2a6", bottom=False)
    m.box("concrete", (x, y, gz + 2.39), (2.7, 2.1, .14), rot=rot, color="#8f8b80", bottom=False)
    # two door leaves on the front (+x local)
    for s in (-1, 1):
        fx, fy = x + ca * 1.21 - sa * s * .42, y + sa * 1.21 + ca * s * .42
        m.box("metal", (fx, fy, gz + 1.1), (.06, .78, 1.78), rot=rot, color="#6e7377", bottom=False)
        for k in range(3):                                    # vent louvres
            vx, vy = x + ca * 1.25 - sa * s * .42, y + sa * 1.25 + ca * s * .42
            m.box("metal_dark", (vx, vy, gz + .5 + k * .14), (.03, .6, .05), rot=rot, color="#3c4043", bottom=False)


def _vending(m, x, y, facing, color, r):
    gz = ground(x, y) + .06
    a = math.radians(facing); ca, sa = math.cos(a), math.sin(a)
    m.box("metal", (x, y, gz + .925), (.85, .72, 1.85), rot=facing, color=color, bottom=False)
    fx, fy = x + ca * .37, y + sa * .37                        # front glass / product window
    m.box("glass", (fx, fy, gz + 1.05), (.05, .6, 1.15), rot=facing, color="#23282c", bottom=False)
    m.box("metal", (x + ca * .37, y + sa * .37, gz + 1.72), (.06, .66, .22), rot=facing, color="#c8c4b8", bottom=False)


def _flowerbed(m, sf, cx, cy, rx, ry, r):
    bed = _blob(cx, cy, rx, ry, r)
    land = _land(sf)
    if land is None or not land.covers(bed):
        return
    m.drape("soil", bed, SOIL_BED_DZ, 2)
    ring = list(bed.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = bed.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(8, min(36, int(bed.area * 2.2)))):
        px, py = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(px, py)):
            continue
        _clump(m, px, py, ground(px, py) + SOIL_BED_DZ, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


# ------------------------------------------------------------------ entry point
def build(cell, m, lod):
    sf = surfaces(cell)
    land = _land(sf)
    r = rng(cell, "details")
    _paths(m, land, r, lod)
    if lod:
        return
    for a, b, n in LINES:
        _clothesline(m, sf, a, b, n, r)
    for x, y, rot in TP:
        if _clear_of(sf, x, y, 1.4) and (land is None or land.covers(Point(x, y).buffer(.5))):
            _tp_hut(m, x, y, rot, r)
    for x, y, facing, color in VENDING:
        if _clear_of(sf, x, y, .55):
            _vending(m, x, y, facing, color, r)
    for cx, cy, rx, ry in FLOWERBEDS:
        _flowerbed(m, sf, cx, cy, rx, ry, r)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y) + .06
        p = Point(x, y)
        for k, dz in (("path_paved", .13), ("pavement", .13), ("yard", .06), ("grass", .06), ("playground", .06)):
            g = sf.get(k)
            if g is not None and not g.is_empty and shapely.contains(g, p):
                z = ground(x, y) + dz
                break
        yield name, x, y, z, rot, 1.0