"""c32_01 - the Dianaabad sports centre: the big covered pool hall (base of the
 Diana basin), its car park to the south-west, the pond and pitch to the west,
 the Diana wood belt along the north, and the 1973 brick co-op block at
 Тинтява 124 with its shops on the ground floor.

What the generic modules leave empty: the pool hall has one door and nothing in
front of it - no worn path from the car park, no bench, bin or drinking
fountain for swimmers; the wood has no bench at its south edge.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ sizes
PATH_W = 1.6           # worn dirt path, m
PATH_DZ = 0.09         # above terrain: over the grass drape (0.06), under the pavement (0.13)
PATH_STEP = 4
SOIL_TINT = "#d8d2c4"  # dry pale soil, dusty like the real courtyards
GRAVEL_TINT = "#cfc9ba"

# path polylines, verified point-by-point against surfaces, lanes and building outlines
PATHS = [
    # car park south-west corner -> pool hall main door (4681, -1284)
    ([(4655, -1277), (4668, -1280), (4678, -1284)], PATH_W, SOIL_TINT),
    # around the pool's west wing, toward the pond and the north fields
    ([(4621, -1318), (4616, -1332), (4618, -1348)], 1.4, GRAVEL_TINT),
]

# props: (x, y, rot_deg), each spot checked free of lanes and buildings
BENCHES = [
    (4686, -1280, 200),    # pool door, facing the car park
    (4678, -1277, 20),     # pool door, other side
    (4658, -1276, 340),    # car park edge
    (4676, -1231, 150),    # Tintyava 124, across the road from the stair door
    (4760, -1330, 300),    # Diana wood, south edge by the footway
]
BINS = [
    (4685, -1279, 0), (4662, -1277, 0), (4680, -1232, 0), (4764, -1332, 0),
]
BOARDS = [(4686, -1276, 160)]        # pool hall: programme board by the door
RACKS = [(4684, -1233, 0), (4690, -1278, 90)]   # Tintyava 124; pool hall
FOUNTAIN = (4688, -1279)             # swimmers, by the pool door


def build(cell, m, lod):
    step = PATH_STEP if lod == 0 else 8
    for pts, w, tint in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        p = g.representative_point()
        if R.in_lane(p.x, p.y, margin=0.2):
            continue
        m.drape("soil", g, PATH_DZ, step, tint)


def place(cell):
    r = rng("c32_01", "props")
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
    x, y = FOUNTAIN
    x, y = R.push_out(x, y, 0.4)
    yield "furniture/drinking_fountain", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0