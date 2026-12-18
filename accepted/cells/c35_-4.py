"""c35_-4 - the Бaku / Росарио corner of the campus: hotel, Росарио 2 mixed-use block,
Maniera Italiana, СБАЛАГРМ, the Баку 3 panel and the tennis courts.

The map data has no bench / bin / bike-rack points in this cell, so the street
furniture around the hotel and the Росарио 2 shops is placed here. Worn footpaths
cross the grass strips where people actually walk.
"""
import math
from shapely.geometry import Point
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

# --- furniture: (name, x, y, facing deg). 0 = faces +x (east) --------------------
FURN = [
    ("furniture/bench", 5354.0, -2217.5, 0.0),      # along the Росарио 2 shops
    ("furniture/bench", 5354.0, -2224.5, 0.0),
    ("furniture/bin_steel", 5354.7, -2221.0, 0.0),
    ("furniture/bike_rack", 5354.3, -2236.0, 90.0),
    ("furniture/bench", 5270.0, -2309.0, 270.0),    # hotel south entrance
    ("furniture/bin_steel", 5276.0, -2308.8, 0.0),
    ("furniture/bike_rack", 5283.0, -2309.5, 0.0),
    ("furniture/bench", 5336.5, -2306.0, 180.0),    # Maniera Italiana corner
]

# --- worn footpaths across the grass (pavement -> door) --------------------------
PATH_W = 1.6
DZ_DIRT = 0.085
PATHS = [
    [(5354.6, -2213.0), (5354.4, -2226.0), (5354.2, -2238.0)],   # worn walk along the Росарио 2 shops
    [(5279.0, -2310.5), (5279.5, -2307.0)],                      # hotel south door
]
DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "cycleway": .13,
      "yard": .06, "grass": .06, "wood": .06, "pitch": .06,
      "parking": .0, "carriageway": .0}


def _surface_z(S, x, y):
    p = Point(x, y)
    for cls, dz in DZ.items():
        g = S.get(cls)
        if g is not None and g.contains(p):
            return ground(x, y) + dz + 0.02
    return ground(x, y) + 0.02


def build(cell, m, lod):
    if lod > 1:
        return m
    for pts in PATHS:
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + DZ_DIRT)
    return m


def place(cell):
    S = surfaces(cell)
    for name, x, y, rot in FURN:
        if R.in_lane(x, y, .3):
            continue
        r = rng(x, y, "cell-furn")
        yield name, x, y, _surface_z(S, x, y), rot + r.uniform(-5, 5), 1.0