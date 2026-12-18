"""Hand-made details of cell c01_27: the shop row below the towers 147–153А and
the metro forecourt of "Западен парк".

The one-storey shops (Т-Маркет box, the bread and meat rows, the kiosks) have worn
dirt links between them and the tower entrances; small paved aprons sit in front of
the shop doors. Near the graffiti wall by the metro a couple of flower beds soften
the corner. Benches, bins, a picnic table and a bike rack serve the forecourts.
Sheets drape 1–2 cm over the mapped surfaces; nothing stands in a lane.
"""
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, cell_box, ground, surfaces

PAVE_DZ = 0.16         # over pavement (.13) / yard (.06)
WEAR_DZ = 0.18         # worn grit 2 cm above the aprons: no shared plane
WEAR_W = 2.2

# paved aprons in front of the shop rows
APRONS = [
    box(-1509, 3913, -1479, 3920),     # south face of w604398177 (2fl shop row)
    box(-1532, 3913, -1513, 3934),     # kiosk row forecourt
    box(-1466, 3955, -1447, 3962),     # north of w604398176
    box(-1516, 3862, -1497, 3868),     # in front of the butcher w26665959
]
# worn dirt: towers <-> shops, kiosks <-> 151А, bus stop <-> graffiti wall
PATHS = [
    [(-1500, 3912), (-1496, 3916), (-1492, 3920)],
    [(-1507, 3872), (-1505, 3878), (-1504, 3884)],
    [(-1518, 3926), (-1510, 3921), (-1500, 3918), (-1490, 3916)],
    [(-1537, 3808), (-1539, 3820), (-1540, 3835), (-1541, 3849)],
    [(-1535, 3860), (-1520, 3862), (-1505, 3862), (-1495, 3861)],
]
# small soil beds by the graffiti artwork (-1541,3853)
BEDS = [(Point(-1544, 3850), 1.6), (Point(-1538, 3850), 1.3)]
BENCHES = [(-1490, 3915, 0), (-1495, 3877, 90), (-1533, 3807, 0), (-1509, 3934, 180)]
BINS = [(-1492, 3916), (-1481, 3943), (-1517, 3930), (-1535, 3810), (-1500, 3917)]
PICNICS = [(-1474, 3961, 0)]
RACKS = [(-1531, 3810, 0)]


def _site_z(cell):
    sf = surfaces(cell)

    def z(x, y):
        pt = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                      ("grass", .06), ("yard", .06), ("parking", .08), ("bare", .06)):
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
        for g0 in APRONS:
            g = g0.intersection(boxg)
            if not g.is_empty:
                m.drape("paving_slab", g, PAVE_DZ, 2.0)
        for pts in PATHS:
            g = LineString(pts).buffer(WEAR_W / 2, cap_style=1).intersection(boxg)
            if not g.is_empty:
                m.drape("soil", g, WEAR_DZ, 2.0)
        for p, r in BEDS:
            g = p.buffer(r).intersection(boxg)
            if not g.is_empty:
                m.drape("soil", g, 0.10, 2.0)


def place(cell):
    z = _site_z(cell)
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    for x, y, rot in PICNICS:
        yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0