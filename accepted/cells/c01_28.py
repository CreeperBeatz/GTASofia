"""Hand-made details of cell c01_28: the walkways and yards between the бл. 104–110 / 169
slab rows of ж.к. Люлин 10.

The blocks stand on grass; between them people have worn dirt shortcuts from every
entrance towards the playground, the supermarket and the container pad by the lift
gate. Everything is draped a few centimetres over the yard surface so it never
coincides with the mapped sheets, plus a handful of benches, bins and racks under
the trees that the shared modules already planted.
"""
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, cell_box, ground, surfaces

PATH_W = 2.4           # worn dirt shortcut width, m
PATH_DZ = 0.09         # over yard/grass (terrain draws them at .06)
PAD_DZ = 0.12          # gravel pads stand 3 cm above the paths where they cross

# worn shortcuts: (points) — block entrance -> where people actually walk
PATHS = [
    # бл.108 south face -> the playground
    [(-1472, 4040), (-1458, 4041), (-1446, 4042), (-1436, 4042)],
    # supermarket -> бл.109
    [(-1550, 4014), (-1535, 4016), (-1520, 4018), (-1508, 4020)],
    # бл.107 north face -> бл.108
    [(-1462, 4030), (-1466, 4036), (-1470, 4040)],
    # north row connector: 104А - substation - vacant plot - brick row
    [(-1562, 4160), (-1550, 4161), (-1538, 4162), (-1520, 4163), (-1500, 4162), (-1490, 4161)],
    # бл.104 -> бл.104А
    [(-1582, 4148), (-1578, 4153), (-1574, 4157)],
    # 104А south end -> container pad by the lift gate
    [(-1574, 4150), (-1573, 4130), (-1572, 4110), (-1572, 4090), (-1572, 4072)],
]
# gravel pads: container / lift gate / substation
PADS = [
    (Point(-1572, 4069), 5.0),
    (Point(-1582, 4067), 3.5),
    (box(-1559, 4156, -1542, 4172), None),
]
# benches under the planted trees (tree at (-1568,4126), (-1553,4145), (-1549,4157))
BENCHES = [(-1566, 4129, 0), (-1551, 4154, 90), (-1545, 4143, 270)]
BINS = [(-1564, 4131), (-1547, 4152), (-1437, 4043), (-1509, 4022), (-1470, 4041)]
RACKS = [(-1548, 4012, 0), (-1545, 4012, 0)]


def _site_z(cell):
    """z of a prop standing on the mapped surface at x,y."""
    sf = surfaces(cell)

    def z(x, y):
        pt = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("playground", .06),
                      ("grass", .06), ("yard", .06), ("parking", .08)):
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return float(ground(x, y)) + dz
        return float(ground(x, y))
    return z


def build(cell, m, lod):
    if lod >= 2:
        return
    bx = cell_box(cell)
    boxg = box(bx.bounds[0], bx.bounds[1], bx.bounds[2], bx.bounds[3])
    if lod == 0:
        for pts in PATHS:
            g = LineString(pts).buffer(PATH_W / 2, cap_style=1).intersection(boxg)
            if not g.is_empty:
                m.drape("soil", g, PATH_DZ, 2.0)
        for g0, r in PADS:
            g = (g0 if r is None else g0.buffer(r)).intersection(boxg)
            if not g.is_empty:
                m.drape("gravel", g, PAD_DZ, 2.0)


def place(cell):
    z = _site_z(cell)
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0