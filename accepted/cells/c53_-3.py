"""Druzhba 1 (c53_-3): the yard between bl.70 / 71 / 155, the big parking to the
south-west, the playground and the market pavilions.

What the cell file adds (the ground modules draw the surfaces themselves):
  - worn desire lines (gravel) where people actually cross the yard: parking ->
    playground, parking -> bus stops, pavilions -> parking
  - concrete entrance aprons on the courtyard side of the three panel blocks
  - benches under the trees that already stand in the yard, bins at the parking
    edges, bike racks at the two bus stops, one garbage container in the yard
Nothing is placed in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.13          # same as the pavement module
WORN_Z = 0.09          # gravel desire line 3 cm over the yard / grass drape (0.06)
STEP = 8               # drape grid on flat ground

# (x, y, heading) benches under the yard trees, bins at the parking edges,
# bike racks beside the bus stops, one container in the west yard
PLACES = [
    ("furniture/bench", 8887.5, -2060.5, 200, 1.0),
    ("furniture/bench", 8925.0, -2081.5, 20, 1.0),
    ("furniture/bench", 8907.5, -2067.0, 120, 1.0),
    ("furniture/bench", 8881.5, -2069.5, 60, 1.0),
    ("furniture/bench", 8916.0, -2085.5, 300, 1.0),
    ("furniture/bin_steel", 8812.0, -2102.0, 0, 1.0),
    ("furniture/bin_steel", 8983.0, -2096.0, 90, 1.0),
    ("furniture/bin_steel", 8862.0, -2142.0, 180, 1.0),
    ("furniture/bin_steel", 8934.0, -2163.0, 90, 1.0),
    ("furniture/bike_rack", 8928.5, -2160.5, 90, 1.0),
    ("furniture/bike_rack", 8974.5, -2174.5, 90, 1.0),
    ("furniture/container_green", 8845.0, -2192.0, 0, 1.0),
]

# the long courtyard-facing edges of the three panel blocks, pushed out to the
# yard: [(building id, direction the front looks at)]
APRONS = [("w167327235", (0, -1)), ("w167327234", (0, -1)), ("w167327041", (-1, 0))]

# worn paths: [start, end, half width]
WANT = [
    [(8920, -2096), (8928, -2056), 2.2],      # parking -> playground
    [(8958, -2150), (8934, -2158), 1.8],      # parking -> bus stop 1
    [(8974, -2168), (8962, -2176), 1.6],      # bus stop 2
    [(8848, -2062), (8840, -2096), 2.0],      # pavilion -> parking
    [(8874, -2140), (8900, -2120), 1.6],      # bl.71 door -> parking
    [(8810, -2160), (8830, -2140), 1.6],      # west footpath -> yard
]


def _base(cell):
    """yard + grass + bare: everywhere a new path or apron may be laid."""
    sf = surfaces(cell)
    ok = unary_union([sf[k] for k in ("yard", "grass", "bare") if k in sf])
    stop = unary_union([sf[k] for k in ("building", "carriageway", "parking", "path_paved") if k in sf])
    return ok, stop


def _apron(b, dx, dy):
    """A paved strip in front of the ring edge that looks towards (dx, dy)."""
    r = list(b["ring"])
    best, bs = None, -2
    for i in range(len(r)):
        p, q = r[i], r[(i + 1) % len(r)]
        ex, ey = q[0] - p[0], q[1] - p[1]
        L = math.hypot(ex, ey)
        if L < 8:
            continue
        nx, ny = -ey / L, ex / L                       # outward normal (ring is ccw)
        s = nx * dx + ny * dy
        if s > bs:
            best, bs = (p, q, nx, ny), s
    if best is None:
        return None
    p, q, nx, ny = best
    a = (p[0] + nx * 3.0, p[1] + ny * 3.0)
    c = (q[0] + nx * 3.0, q[1] + ny * 3.0)
    return LineString([a, c]).buffer(3.0, cap_style=2)


def build(cell, m, lod):
    ok, stop = _base(cell)
    step = STEP if lod == 0 else 16
    for a, b, hw in WANT:
        g = LineString([a, b]).buffer(hw, cap_style=1).intersection(ok).difference(stop)
        if g.is_empty or g.area < 4:
            continue
        m.drape("gravel", g, WORN_Z, step, "#a4977e")
    for bid, d in APRONS:
        b = D.by_id.get(bid)
        if not b:
            continue
        g = _apron(b, *d)
        if g is None:
            continue
        g = g.intersection(ok).difference(stop)
        if g.is_empty or g.area < 4:
            continue
        m.drape("paving_slab", g, PAVE_Z, step, "#a8a49b")


def _dz(cell, x, y):
    """Surface height at a point: pavement 0.13, soft ground 0.06, hard 0.00."""
    sf = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("bare", .06), ("wood", .06), ("playground", .06),
                  ("parking", .0), ("carriageway", .0)):
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return dz
    return .06


def place(cell):
    r = rng(cell, "cells")
    for name, x, y, rot, sc in PLACES:
        yield name, x, y, ground(x, y) + _dz(cell, x, y), rot + r.uniform(-4, 4), sc