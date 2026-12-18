"""c25_01: the Sofia Land housing complex on Prof. Mihail Andreev street.

The ground modules already lay the paved service paths, the two ponds, lawns and
trees. What they leave empty is the everyday life of a yard: the worn dirt
shortcuts people cut across the lawn between doors and paths, benches under the
trees by the ponds, bins at the path junctions, bike racks by the stairwells and
a couple of planted flower beds at the path triangles.
"""
import math
from shapely.geometry import Polygon, LineString
from ks import D, ground, rng, surfaces

# worn shortcuts (x, y) -> (x, y), a 1.2 m wide dirt strip on the grass.
# They start under a building edge (hidden, they come out of the door) and end
# at a lane edge; 0.03 above ground, over the 0.006 asphalt where they cross.
WORN = [
    [(3287, -1247), (3295, -1242), (3301, -1244)],           # 5A east door -> garden
    [(3341, -1214), (3334, -1218), (3330, -1221)],           # 5D west door -> path triangle
    [(3274, -1264), (3276, -1270), (3277, -1278)],           # 5A south door -> service spur end
    [(3357, -1299), (3358, -1293), (3358.5, -1290)],         # 6F north door -> service road
]
BENCHES = [                                                  # x, y, rot_deg (seat faces this way)
    (3307.0, -1241.0, 20),                                   # pond 1, west shore, looking at the water
    (3322.0, -1275.0, 75),                                   # pond 2, south shore
    (3320.7, -1215.5, 90),                                   # path triangle
    (3296.0, -1243.0, 300),                                  # garden loop by 5A
    (3279.0, -1341.0, 90), (3279.5, -1328.0, 90),            # street side, under the trees
    (3362.0, -1272.0, 0),                                    # by 5E / path to 3388
]
BINS = [(3301, -1261), (3320.5, -1225.5), (3282, -1334), (3341, -1299)]
RACKS = [(3277, -1290, 0), (3360, -1275, 0)]
# flower bed rings (centre, radius): soil circle with shrubs around
BEDS = [(3297, -1240, 1.6), (3360, -1281, 1.8)]


def build(cell, m, lod):
    if lod > 0:
        return
    for pts in WORN:
        m.ribbon("soil", pts, 1.2, lambda xs, ys: ground(xs, ys) + 0.03, color="#8a7a62")
    for cx, cy, rad in BEDS:
        ring = [(cx + rad * math.cos(a), cy + rad * math.sin(a)) for a in
                [i * math.pi / 6 for i in range(12)]]
        m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + 0.035, color="#6d5a41")
        m.revolve("flat", [(rad + .12, 0), (rad + .12, .18)], (cx, cy, ground(cx, cy) + .02),
                  sides=12, color="#9a958c")


def place(cell):
    r = rng(cell, "c25_01p")
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, ground(x, y) + 0.06, rot, 1.0
    for cx, cy, rad in BEDS:                       # shrubs in and around the beds
        for i in range(5):
            a = i * 2 * math.pi / 5 + r.uniform(0, 1)
            x, y = cx + rad * .55 * math.cos(a), cy + rad * .55 * math.sin(a)
            yield "trees/shrub", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(.8, 1.2)