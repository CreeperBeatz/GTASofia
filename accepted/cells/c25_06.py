"""c25_06 - tram boulevard "бул. Джеймс Баучер" and the Dimitar Dimov blocks behind it.

The tram bed, rails, platforms, shelters, stops, trees, lamps and bins are all built or
placed by the shared ground/props modules. What is missing here:
  - worn dirt paths across the courtyards between the Dimitar Dimov 1950-70s blocks
    (the entrances connect to nothing)
  - a small gravel court by each path where a table can stand
  - the table / bench / bike rack / transformer that belong to those courtyards
  - planters and a bin at the Sveta gora 42 corner shop ("От закуска до вечеря")
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng
import ks.roads as R

PATH_W = 1.6          # worn courtyard footpath
COURT_R = 2.2         # gravel court at the end of a path
DZ = 0.09             # ground dressings above the 0.06 terrain/grass drape

# courtyard paths between the block entrances (from the map data)
PATHS = [
    [(3262, -228), (3272, -233), (3283, -238)],          # Dimov 6 - 8
    [(3300, -221), (3311, -226), (3322, -225)],          # Dimov 10 - 12
    [(3334, -217), (3344, -213), (3352, -212)],          # Dimov 12 - 14 (culture centre)
]
COURTS = [(3272, -233), (3311, -226)]


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    for p in PATHS:
        g = LineString(p).buffer(PATH_W / 2, cap_style=1, join_style=1, quad_segs=3)
        m.drape("soil", g, DZ, 4, "#b0a58d" if r.random() < .5 else "#a69b85")
    for c in COURTS:
        m.drape("gravel", Point(*c).buffer(COURT_R, quad_segs=10), DZ, 4, "#c9c4ba")


def _ok(x, y):
    return not R.in_lane(x, y, 0.3)


def place(cell):
    # courtyard tables and a bench on the gravel courts
    for cx, cy in COURTS:
        r = rng(cx, cy, "tbl")
        if _ok(cx, cy):
            yield "furniture/picnic_table", cx, cy, ground(cx, cy) + DZ, r.uniform(0, 180), 1.0
    bx, by = 3267.5, -230.5
    if _ok(bx, by):
        yield "furniture/bench_iron", bx, by, ground(bx, by) + DZ, math.degrees(math.atan2(-233 - by, 3272 - bx)), 1.0
    # bikes by the tram platform ("ул. Милин камък")
    bx, by = 3324.5, -317.0
    if _ok(bx, by):
        yield "furniture/bike_rack", bx, by, ground(bx, by) + 0.13, 12, 1.0
    # a transformer cabinet at the courtyard edge, door to the street
    bx, by = 3296.0, -225.0
    if _ok(bx, by):
        yield "furniture/cabinet_s", bx, by, ground(bx, by), 268, 1.0
    # the corner shop at Sveta gora 42: planters keep cars off the entrance,
    # a bin takes the morning coffee cups
    for bx, by in ((3375.5, -276.5), (3381.0, -277.0)):
        if _ok(bx, by):
            yield "furniture/block", bx, by, ground(bx, by) + DZ, rng(bx, by, "pl").uniform(-6, 6), 1.0
    bx, by = 3378.0, -276.8
    if _ok(bx, by):
        yield "furniture/bin_steel", bx, by, ground(bx, by) + DZ, 200, 1.0