"""Hand-made details of cell c00_27: the metro forecourt of ж.к. Люлин 10 by бул.
Джавахарлал Неру.

Four subway entrances (refs 1 and 2) stand in the grass between the towers 154–157
and the tram. Around the two tower-side entrances people have swept the grass into
small paved forecourts; dirt wears along the routes from the towers to the parking
and along the tram side. A few benches, bins and bike racks serve the forecourts.
All sheets are draped 1–2 cm clear of the mapped ones; nothing stands in a lane.
"""
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, cell_box, ground, surfaces

PLAZA_DZ = 0.16        # over pavement (.13) and yard (.06)
WEAR_DZ = 0.18         # worn grit 2 cm above the plaza slabs: no shared plane
WEAR_W = 2.2

# swept paving forecourts around the two tower-side entrances
PLAZAS = [box(-1646, 3891, -1616, 3913),     # entrance 2 at (-1633,3900), бл.154
          box(-1674, 3911, -1648, 3931)]     # entrance 2 at (-1661,3921), бл.155
# worn routes: entrance -> parking / towers / tram side
PATHS = [
    [(-1633, 3897), (-1630, 3885), (-1626, 3872), (-1622, 3860)],
    [(-1661, 3924), (-1659, 3932), (-1658, 3941)],
    [(-1661, 3859), (-1670, 3866), (-1680, 3873), (-1689, 3877)],
    [(-1633, 3903), (-1640, 3906), (-1648, 3909)],
]
BENCHES = [(-1629, 3896, 0), (-1627, 3899, 180), (-1655, 3915, 0), (-1667, 3925, 180),
           (-1658, 3853, 90), (-1688, 3875, 270)]
BINS = [(-1631, 3894), (-1659, 3915), (-1663, 3857), (-1689, 3873)]
RACKS = [(-1633, 3906, 0), (-1631, 3906, 0), (-1661, 3927, 90)]


def _site_z(cell):
    sf = surfaces(cell)

    def z(x, y):
        pt = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                      ("grass", .06), ("yard", .06), ("parking", .08), ("playground", .06)):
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
        for g0 in PLAZAS:
            g = g0.intersection(boxg)
            if not g.is_empty:
                m.drape("paving_slab", g, PLAZA_DZ, 2.0)
        for pts in PATHS:
            g = LineString(pts).buffer(WEAR_W / 2, cap_style=1).intersection(boxg)
            if not g.is_empty:
                m.drape("soil", g, WEAR_DZ, 2.0)


def place(cell):
    z = _site_z(cell)
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0