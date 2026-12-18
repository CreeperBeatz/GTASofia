"""Druzhba II south (c53_-4): the plastered U-block (bl.200) with the pharmacy
on the boulevard, the Avigeya commercial block, the panel tower and the parking
and scrub to the east.

What the cell file adds (ground modules draw the boulevard, pavements, parking):
  - a paved court between the U-block and the parking, with worn desire lines
    to the parking edge, the bike rack and the bus-side pavement
  - a gravel apron along the parking edge where the bare ground is worn
  - benches in the court, bins at the court and the parking corner, a bike
    rack at the mapped cycle parking
Nothing is placed in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.13          # same height as the pavement module
WORN_Z = 0.09          # gravel 3 cm over yard / grass / bare (0.06)
STEP = 8

# (name, x, y, rot, scale)
PLACES = [
    ("furniture/bench", 8845.5, -2334.0, 45, 1.0),
    ("furniture/bench", 8830.0, -2320.0, 120, 1.0),
    ("furniture/bench", 8847.0, -2332.0, 300, 1.0),
    ("furniture/bin_steel", 8816.0, -2302.0, 0, 1.0),
    ("furniture/bin_steel", 8844.0, -2333.0, 90, 1.0),
    ("furniture/bin_steel", 8988.0, -2312.0, 180, 1.0),
    ("furniture/bike_rack", 8843.0, -2336.0, 90, 1.0),
]

# paved court in front of the U-block and between it and the parking
COURT = [
    [8822.0, -2336.0, 8852.0, -2322.0],
    [8840.0, -2352.0, 8862.0, -2336.0],
]
# worn desire lines: [start, end, half width]
WANT = [
    [(8824, -2330), (8818, -2306), 1.6],       # court -> north parking edge
    [(8850, -2336), (8850, -2348), 1.6],       # court -> bike rack / south
    [(8860, -2330), (8880, -2318), 1.4],       # court -> path under the trees
    [(8806, -2352), (8818, -2336), 1.4],       # bare corner -> court
]
# gravel apron along the parking / bare edge
APRON = [8800.0, -2359.0, 8812.0, -2301.0]


def _base(cell):
    sf = surfaces(cell)
    ok = unary_union([sf[k] for k in ("yard", "grass", "bare") if k in sf])
    stop = unary_union([sf[k] for k in ("building", "carriageway", "parking", "path_paved", "pavement") if k in sf])
    return ok, stop


def build(cell, m, lod):
    ok, stop = _base(cell)
    step = STEP if lod == 0 else 16
    g = unary_union([sbox(*q) for q in COURT]).intersection(ok).difference(stop)
    if not g.is_empty and g.area > 4:
        m.drape("paving_slab", g, PAVE_Z, step, "#a8a49b")
    for a, b, hw in WANT:
        g = LineString([a, b]).buffer(hw, cap_style=1).intersection(ok).difference(stop)
        if g.is_empty or g.area < 3:
            continue
        m.drape("gravel", g, WORN_Z, step, "#a4977e")
    g = sbox(*APRON).intersection(ok).difference(stop)
    if not g.is_empty and g.area > 4:
        m.drape("gravel", g, WORN_Z, step, "#9d9078")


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