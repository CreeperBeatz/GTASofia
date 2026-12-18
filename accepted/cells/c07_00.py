"""Courtyards, community garden and greenfield of c07_00 (кв. Манастирски ливади:
streets Лъвски рид, Пирин, Ралевица, Цветан Ангелов). Hand-made details: allotment
plots in the 451 m2 community garden, worn dirt footpaths across the couryards of
the 8-fl 2000s blocks, gravel aprons at the garage rows and shrubs on the
greenfield by the north edge."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as RO

# --- named sizes (m)
PATH_W = 1.6          # worn footpath width
PLOT, PLOT_GAP = (5.5, 3.6), (1.4, 1.2)   # allotment plot and the grass between plots
APRON_R = 6.0
DZ_PATH, DZ_PLOT, DZ_APRON = 0.09, 0.10, 0.08
STEP = 2.0

_B = None
_CUT = None


def _cuts(cell):
    """What paths and plots must not cross: traffic lanes, carriageways, parking and buildings."""
    global _B, _CUT
    if _CUT is not None and _CUT[0] == cell:
        return _CUT[1]
    _B = cell_box(cell)
    near = _B.buffer(30)
    lanes = [RO.line(r).buffer(r["width"] / 2 + .25, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    try:
        sf = surfaces(cell)
    except Exception:
        sf = {}
    hard = [sf[k] for k in ("carriageway", "parking", "tram_bed", "water", "cut") if k in sf]
    hard += [b.poly() for b in D.buildings if b.poly().intersects(near)]
    g = shapely.union_all(lanes + hard) if lanes or hard else shapely.Point(1e7, 1e7)
    _CUT = (cell, g)
    return g


def _strip(m, mat, pts, width, dz, cell):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2).intersection(_B).difference(_cuts(cell))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, STEP)


def _area(m, mat, g, dz, cell):
    g = g.intersection(_B).difference(_cuts(cell))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, STEP)


def _plots(m, garden, cell):
    """Allotment beds: a grid of soil rectangles with grass lanes between, clipped to the garden."""
    x0, y0, x1, y1 = garden.bounds
    sx, sy = PLOT[0] + PLOT_GAP[0], PLOT[1] + PLOT_GAP[1]
    n = int((x1 - x0) / sx) + 1
    for i in range(n):
        for j in range(int((y1 - y0) / sy) + 1):
            x, y = x0 + .8 + i * sx, y0 + .8 + j * sy
            r = box(x, y, x + PLOT[0], y + PLOT[1]).intersection(garden)
            if r.is_empty or r.area < 2:
                continue
            m.drape("soil", r, DZ_PLOT, STEP)


def build(cell, m, lod):
    global STEP
    STEP = 2.0 if lod == 0 else 4.0        # lod1 keeps the same paths with fewer triangles
    _cuts(cell)

    # ---- the community garden (451 m2) becomes allotment beds
    garden = next((shapely.Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                   if a["id"] == "w1446578836"), None)
    if garden is not None:
        _plots(m, garden.intersection(_B), cell)
        _strip(m, "soil", [(-330, -1530), (-329, -1540), (-327, -1548)], PATH_W, DZ_PATH, cell)
    # the small court garden by w1342952966
    small = next((shapely.Polygon(a["ring"]) for a in D.in_cell("areas", cell)
                  if a["id"] == "w1342952966"), None)
    if small is not None:
        _plots(m, small.intersection(_B), cell)

    # ---- worn footpaths across the couryards of the 8-fl blocks
    for pts in (
        [(-316, -1452), (-316, -1444), (-320, -1436), (-326, -1430)],     # south of the 10-fl block
        [(-277, -1478), (-277, -1468), (-272, -1460), (-266, -1452)],     # court of w313495370
        [(-285, -1420), (-286, -1412), (-286, -1404)],                    # between the two 8-fl blocks south
        [(-250, -1418), (-230, -1414), (-212, -1412)],                    # south row frontage
        [(-352, -1444), (-346, -1436), (-340, -1428), (-334, -1420)],     # west court by the shops
        [(-244, -1576), (-244, -1568), (-240, -1560)],                    # north row by the gate
        [(-300, -1560), (-296, -1552), (-292, -1544)],                    # north court
        [(-222, -1530), (-226, -1520), (-230, -1510)],                    # east court
    ):
        _strip(m, "soil", pts, PATH_W, DZ_PATH, cell)

    # ---- gravel aprons at the garage rows
    for bid, rad in (("w313495380", 6.0), ("w436982898", 5.5), ("w405934737", 5.0)):
        b = D.by_id.get(bid)
        if b is not None:
            g = b.poly().buffer(rad, join_style=2).intersection(_B).difference(
                shapely.union_all([q.poly() for q in D.buildings if q is not b and q.poly().intersects(_B.buffer(30))]))
            if not g.is_empty and g.area > 1:
                m.drape("gravel", g, DZ_APRON, STEP)

    # ---- worn dirt tracks on the greenfield by the north edge
    _strip(m, "soil", [(-233, -1597), (-220, -1590), (-206, -1584), (-192, -1578)], 2.2, DZ_PATH, cell)
    _strip(m, "soil", [(-228, -1600), (-216, -1592), (-204, -1590), (-190, -1586)], 1.6, DZ_PATH, cell)


def place(cell):
    r = rng(cell, "place")
    z = lambda x, y, dz=0.0: ground(x, y) + dz
    ok = lambda x, y: not RO.in_lane(x, y, .3)
    # allotment garden: a bench, a bin and fruit trees between the beds
    for name, x, y, rot in (("furniture/bench_iron", -336.5, -1527.5, 90), ("furniture/bin_steel", -327.5, -1526.5, 0),
                            ("trees/fruit", -340.5, -1549.5, 0), ("trees/fruit", -322.5, -1531.5, 0),
                            ("trees/shrub", -331.0, -1552.0, 0), ("trees/shrub", -341.0, -1527.0, 0)):
        if ok(x, y):
            yield name, x, y, z(x, y, .05 if name != "furniture/bench_iron" else 0), rot, 1.0
    # greenfield: wild shrubs and two poplars at the edge
    for x, y, name in ((-230, -1596, "trees/shrub"), (-221, -1589, "trees/shrub_b"), (-212, -1596, "trees/shrub"),
                       (-203, -1587, "trees/shrub_b"), (-195, -1593, "trees/shrub"), (-226, -1580, "trees/poplar_b")):
        if ok(x, y) and y > -1600:
            yield name, x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)
    # benches by the picnic table in the south court
    for x, y, rot in ((-296.5, -1418.5, 250), (-292, -1417.5, 70)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    # bike racks at the shop hub and the south 8-fl block
    for x, y, rot in ((-306, -1449, 0), (-258, -1422, 90), (-277, -1468, 0)):
        if ok(x, y):
            yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0