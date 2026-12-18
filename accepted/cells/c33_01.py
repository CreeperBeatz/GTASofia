"""c33_01 - the quiet streets behind the Diana sports complex: Rusalya, Valeri Petrov,
Novachnitsa, Sv. Pimen Zografski. 1950-60s small houses, 1960-70s brick co-op blocks,
a few post-1995 flats, Hotel Diana, and the Diana wood along the south.

What the generic modules leave empty: the yards between the blocks have no worn paths,
no benches, no bins; the wood has no trail into it and nothing at its edge.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ sizes
PATH_W = 1.6           # worn dirt path width, m
PATH_DZ = 0.09         # above terrain: 3 cm over the grass drape (0.06), under pavement (0.13)
PATH_STEP = 4
SOIL_TINT = "#d8d2c4"  # dry pale soil, dusty like the real courtyards
GRAVEL_TINT = "#cfc9ba"

# path polylines: (points, width, tint) - all verified against lanes and building outlines
PATHS = [
    # Novachnitsa pavement -> west along the tower's north side into the big yard
    ([(4949, -1336), (4941, -1343), (4932, -1348), (4918, -1350), (4906, -1352)], PATH_W, SOIL_TINT),
    # Valeri Petrov pavement -> south through the big yard
    ([(4912, -1262), (4912, -1282), (4910, -1300), (4905, -1315)], PATH_W, SOIL_TINT),
    # yard -> west side, down into the wood between Rusalya 9 and the tower
    ([(4905, -1315), (4895, -1320), (4888, -1332), (4892, -1345), (4898, -1358)], 1.4, GRAVEL_TINT),
    # wood trail continuing south under the trees
    ([(4898, -1358), (4903, -1368), (4912, -1380), (4918, -1392)], 1.2, GRAVEL_TINT),
    # Hotel Diana door -> Rusalya pavement
    ([(4834, -1257), (4840, -1257), (4846, -1257)], 1.8, GRAVEL_TINT),
    # Rusalya 3 shop: short link from the pavement to the door
    ([(4840, -1215), (4846, -1214)], 1.6, SOIL_TINT),
]

# props: (x, y, rot_deg), each spot checked free of lanes and buildings
BENCHES = [
    (4934, -1346, 200),     # tower yard, facing the blocks
    (4946, -1341, 250),     # Novachnitsa pavement, by the block corner
    (4899, -1298, 170),     # big yard, under the trees
    (4906, -1322, 120),     # yard edge by the wood trail
    (4922, -1344, 90),      # wood trail bench
    (4835, -1258, 90),      # Hotel Diana forecourt
]
BINS = [
    (4938, -1344, 0), (4953, -1352, 0), (4901, -1264, 0),
    (4852, -1256, 0), (4947, -1336, 0), (4836, -1255, 0),
]
BOARDS = [(4879, -1371, 200)]          # wood entrance notice board
RACKS = [(4934, -1357, 0), (4853, -1261, 90)]


def build(cell, m, lod):
    step = PATH_STEP if lod == 0 else 8
    for pts, w, tint in PATHS:
        # keep clear of the traffic lanes
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        p = g.representative_point()
        if R.in_lane(p.x, p.y, margin=0.2):
            continue
        m.drape("soil", g, PATH_DZ, step, tint)


def place(cell):
    r = rng("c33_01", "props")
    for x, y, rot in BENCHES:
        x, y = R.push_out(x, y, 0.4)
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y, rot in BINS:
        x, y = R.push_out(x, y, 0.4)
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rot + r.uniform(-12, 12), 1.0
    for x, y, rot in BOARDS:
        yield "furniture/info_board", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y, rot in RACKS:
        x, y = R.push_out(x, y, 0.4)
        yield "furniture/bike_rack", x, y, ground(x, y) + 0.06, rot, 1.0