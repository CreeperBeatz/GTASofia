"""Druzhba II metro square (c52_-4): the two stair entrances ("ж.к. Дружба II"
and "ул. Обиколна"), the lift, the bus stop on the boulevard and the blank
commercial slab that used to turn its back on the square.

What the cell file adds (ground modules draw roads, pavements, fences):
  - a paved square in front of each entrance and the lift, joined by a worn
    path to the bus stop, so the square reads as one place
  - a tactile strip along the square edge towards the roadway
  - benches and bins around the entrances, bike racks at the bus stop and at
    the cycle parking by the west end, a post box, bollards between square
    and parking
Nothing is placed in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.15          # 2 cm over the pavement module's 0.13: no flicker
WORN_Z = 0.09          # gravel 3 cm over yard / grass (0.06)
TACT_Z = 0.18          # tactile strip 3 cm over the square: never coplanar
STEP = 8

# (name, x, y, rot, scale)
PLACES = [
    ("furniture/bench", 8698.0, -2243.5, 180, 1.0),
    ("furniture/bench", 8706.0, -2245.5, 160, 1.0),
    ("furniture/bench", 8671.0, -2267.0, 270, 1.0),
    ("furniture/bench", 8700.0, -2243.0, 0, 1.0),
    ("furniture/bin_steel", 8695.0, -2245.0, 0, 1.0),
    ("furniture/bin_steel", 8674.5, -2257.0, 90, 1.0),
    ("furniture/bin_steel", 8727.5, -2259.5, 180, 1.0),
    ("furniture/bin_steel", 8679.5, -2239.0, 0, 1.0),
    ("furniture/bike_rack", 8723.0, -2257.5, 90, 1.0),
    ("furniture/bike_rack", 8599.6, -2374.0, 0, 1.0),
    ("furniture/postbox", 8712.5, -2250.5, 180, 1.0),
]

# paved squares: [x0, y0, x1, y1] around entrance 5, entrance 6 and the lift
SQUARES = [
    [8694.0, -2252.0, 8712.0, -2240.0],
    [8665.0, -2268.0, 8681.0, -2255.0],
    [8673.0, -2240.0, 8683.0, -2231.0],
]
# worn links between the squares and the bus stop: [start, end, half width]
WANT = [
    [(8712, -2246), (8729, -2260), 1.6],
    [(8681, -2262), (8694, -2247), 1.8],
    [(8678, -2240), (8678, -2232), 1.4],
]
# tactile strip along the south edge of the first square
TACT = [[8695.0, -2251.4], [8711.0, -2251.4]]


def _base(cell):
    sf = surfaces(cell)
    ok = unary_union([sf[k] for k in ("yard", "grass", "bare") if k in sf])
    stop = unary_union([sf[k] for k in ("building", "carriageway", "parking", "path_paved", "pavement") if k in sf])
    return ok, stop


def build(cell, m, lod):
    ok, stop = _base(cell)
    step = STEP if lod == 0 else 16
    sq = unary_union([sbox(*q) for q in SQUARES])
    g = sq.intersection(ok).difference(stop)
    if not g.is_empty and g.area > 4:
        r = rng(cell, "square")
        for part in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            m.drape("paving", part, PAVE_Z, step, r.choice(["#b9b4aa", "#aca79c", "#c2bdb2"]))
    for a, b, hw in WANT:
        g = LineString([a, b]).buffer(hw, cap_style=1).intersection(ok).difference(stop)
        if g.is_empty or g.area < 3:
            continue
        m.drape("gravel", g, WORN_Z, step, "#a4977e")
    a, b = TACT[0], TACT[1]
    t = sbox(a[0], a[1] - .3, b[0], a[1] + .3).intersection(sq)
    if not t.is_empty and t.area > 1:
        m.drape("paving_slab", t, TACT_Z, step, "#a8905e")


def _dz(cell, x, y):
    """Surface height at a point: pavement 0.13, soft ground 0.06, hard 0.00."""
    sf = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("bare", .06), ("wood", .06),
                  ("parking", .0), ("carriageway", .0)):
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return dz
    return .06


def place(cell):
    r = rng(cell, "cells")
    for name, x, y, rot, sc in PLACES:
        yield name, x, y, ground(x, y) + _dz(cell, x, y), rot + r.uniform(-4, 4), sc