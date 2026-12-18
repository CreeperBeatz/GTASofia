"""c33_00: the Dianaabad retail row and the pockets between the panel blocks.

What is here: worn soil desire-lines where people actually cut across (shop back
doors to the footway, the grass pocket north of blk 42, T-Market to the footway),
benches under the trees of that pocket, a picnic table, bins and bike racks at the
shops. The parking by blk 42 gets its edge kept clear: nothing stands in it.
Sizes: paths 1.0-1.3 m wide, soil, 9 cm above the yard surface; benches 1.5 m.
"""
from shapely.geometry import LineString, Point
from ks import ground
from ks.data import surfaces

PATHS = [                            # worn soil paths (x, y) polylines, width
    ([(4856, -1494), (4862, -1494), (4872, -1493), (4884, -1492), (4896, -1490)], 1.3),   # shop back doors
    ([(4824, -1472), (4840, -1467), (4856, -1463), (4868, -1458), (4876, -1452)], 1.2),   # footway -> grass pocket
    ([(4975, -1480), (4971, -1477), (4968, -1472)], 1.2),                                 # T-Market -> footway
]
BENCHES = [(4855, -1456, 90, "bench"), (4922, -1477, 0, "bench_iron"), (4856, -1495, 180, "bench")]
PICNICS = [(4867, -1461, 20)]
BINS = [(4866, -1471), (4970, -1478)]
RACKS = [(4972, -1479, 90), (4846, -1495, 0)]


def worn(m, pts, w, mat="soil", dz=0.09):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 2)


def build(cell, m, lod):
    if lod != 0:
        return                                     # from far away the worn paths vanish into the grass
    for pts, w in PATHS:
        worn(m, pts, w)


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (0.13 if any(g is not None and g.contains(Point(x, y)) for g in (sf.get("pavement"), sf.get("path_paved"))) else 0.06)
    for x, y, rot, kind in BENCHES:
        yield "furniture/" + kind, x, y, z(x, y), rot, 1.0
    for x, y, rot in PICNICS:
        yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0