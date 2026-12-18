"""c32_00 - the Dianaabad sports quarter's south edge: the huge 1970s slab at
Св. Пимен Зографски 17, the 11-storey tower at Никола Габровски 39Б, the 8-storey
panel at Апостол Карамитев 16А, the anti-doping office, the stadium pitch to the
north and the big car park between them.

What the generic modules leave empty: the slab's long north frontage has five
staircase doors and nothing between them - no worn path, no bench, no bin.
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
    # slab north frontage: links the staircase doors 4615/-1523 .. 4663/-1507
    ([(4614, -1519), (4628, -1515), (4644, -1510), (4660, -1505), (4670, -1500)], PATH_W, SOIL_TINT),
    # slab west door down to the Nikola Gabrovski pavement
    ([(4611, -1569), (4607, -1578)], PATH_W, SOIL_TINT),
    # desire line across the service road, car park <-> slab doors
    ([(4697, -1531), (4697, -1517)], 1.4, SOIL_TINT),
    # car park -> pitch south gate
    ([(4728, -1490), (4735, -1478)], 1.8, GRAVEL_TINT),
]

# props: (x, y, rot_deg), each spot checked free of lanes and buildings
BENCHES = [
    (4724, -1583, 135),    # tower door, under the window of the tower
    (4744, -1466, 20),     # pitch south gate
    (4672, -1500, 300),    # slab north-east door
    (4607, -1568, 90),     # slab west door
]
BINS = [
    (4746, -1464, 0), (4662, -1503, 0), (4610, -1566, 0), (4698, -1516, 0),
]
BOARDS = [(4690, -1590, 250)]        # by the Dianaabad guard house
RACKS = [(4726, -1581, 20)]          # tower entrance
FOUNTAIN = (4741, -1465)             # pitch gate, by the bench


def build(cell, m, lod):
    step = PATH_STEP if lod == 0 else 8
    for pts, w, tint in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        p = g.representative_point()
        if R.in_lane(p.x, p.y, margin=0.2):
            continue
        m.drape("soil", g, PATH_DZ, step, tint)


def place(cell):
    r = rng("c32_00", "props")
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