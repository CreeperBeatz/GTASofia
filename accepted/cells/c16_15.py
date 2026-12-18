"""c16_15 details: gravel footpaths through the villa colony (Vlaidaiska / Totleben corner),
clothes lines in the side yards, door stubs to the Kiril Peichinov houses, garden shrub rows.
Flat drapes follow the terrain; 3-D items are guarded against lanes and buildings."""
import math
import functools
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as R

GRASS_DZ = .09          # visible above the 6 cm grass drape


def _strip(m, pts, w, mat, dz, step=3.0):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    m.drape(mat, g, dz, step)


def _clothesline(m, x0, y0, x1, y1, r):
    """Two wooden poles with a sagging line and two pieces of laundry between them."""
    za, zb = ground(x0, y0), ground(x1, y1)
    for x, y, z in ((x0, y0, za), (x1, y1, zb)):
        m.tube("wood", [(x, y, z), (x, y, z + 1.9)], .045, 5, caps=True)
    L = math.dist((x0, y0), (x1, y1))
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    mz = (za + zb) / 2
    m.tube("pvc", [(x0, y0, za + 1.8), (mx, my, mz + 1.62), (x1, y1, zb + 1.8)], .014, 4)
    for t, wd, ht, col in ((.32, .8, 1.05, "#c8c2b4"), (.66, .7, .9, "#8fa3b0")):
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pz = za + (zb - za) * t + 1.8 - .36 * math.sin(math.pi * t)     # sag
        m.quad("fabric", (px - ux * wd / 2, py - uy * wd / 2, pz - ht),
               (px + ux * wd / 2, py + uy * wd / 2, pz - ht),
               (px + ux * wd / 2, py + uy * wd / 2, pz),
               (px - ux * wd / 2, py - uy * wd / 2, pz), color=col)


def _free(bs, x, y):
    if R.in_lane(x, y, margin=.6):
        p = R.push_out(x, y, 1.4)
        if not p:
            return None
        x, y = p
    if any(poly.contains(Point(x, y)) for poly in bs):
        return None
    return x, y


@functools.lru_cache(maxsize=None)
def _polys(cell):
    return [b.poly() for b in D.in_cell("buildings", cell)]


def build(cell, m, lod):
    if lod:                                  # far level: nothing here
        return
    r = rng(cell, "details")

    # ---- villa colony: gravel path along the south of the villas, west branch up ----
    main = [(1487, 1507), (1500, 1504.5), (1515, 1503.5)]
    _strip(m, main, 2.6, "gravel", GRASS_DZ)
    _strip(m, [(1500, 1504.5), (1502, 1518), (1504, 1532), (1508, 1535)], 2.2, "gravel", GRASS_DZ)
    # door stubs: villa fronts meet the path
    _strip(m, [(1513, 1503.5), (1513, 1512)], 2.0, "gravel", GRASS_DZ)    # w305123358 south
    _strip(m, [(1508, 1535), (1508.5, 1536)], 1.8, "gravel", GRASS_DZ)    # w272738895 west

    # ---- Kiril Peichinov: worn stubs to the house fronts on the south-east side ----
    _strip(m, [(1560, 1552), (1563.5, 1554)], 2.0, "gravel", GRASS_DZ)    # w1388079960
    _strip(m, [(1557, 1546), (1565, 1550)], 2.0, "gravel", GRASS_DZ)      # w272738905
    # tower w1388075732 corner: small apron in front of the south face
    m.drape("paving_slab", Point(1543, 1533).buffer(2.6, resolution=10), .11, 2.0, color="#c6c0b2")

    # ---- office w272738906 door (1524,1489): paving patch ----
    m.drape("paving_slab", Point(1523, 1488).buffer(2.4, resolution=10), .11, 2.0, color="#c6c0b2")

    # ---- clothes lines in the open side yards of the colony ----
    _clothesline(m, 1526, 1530, 1534, 1530.5, r)    # north of w272738894 / east of w272738895
    _clothesline(m, 1516, 1544.5, 1524, 1545, r)    # gap north of w272738895
    _clothesline(m, 1503.5, 1538, 1504, 1546, r)    # gap west of w272738892


def place(cell):
    bs = _polys(cell)
    out = []

    def add(name, x, y, rot=0.0, sc=1.0):
        p = _free(bs, x, y)
        if p:
            out.append((name, p[0], p[1], round(ground(p[0], p[1]) + .02, 2), rot, sc))

    # garden shrub rows edging the colony path (south side) and yard gaps
    for i in range(4):
        add("trees/shrub", 1506 + i * 3, 1501.2, 0, 1.0 + (i % 3) * .12)
    for x in (1490, 1493, 1496):
        add("trees/shrub", x, 1502.5, 0, 1.1)
    for x in (1482, 1486, 1490, 1494, 1498):        # between w272738892 and the moderns
        add("trees/shrub", x, 1560.5, 0, 1.15)
    for x in (1535, 1539, 1543, 1547, 1551):        # tower front
        add("trees/shrub_b", x, 1531.5, 0, 1.0)
    for x, y in ((1556, 1553), (1552, 1559), (1548, 1564)):   # Kiril Peichinov west side
        add("trees/shrub", x, y, 0, 1.1)
    # benches: one on the colony path, one by the moderns
    add("furniture/bench", 1506, 1521, 90)
    add("furniture/bench", 1512, 1501, 0)
    # bins near the service road end and at Kiril Peichinov
    add("furniture/bin_steel", 1489, 1505.5)
    add("furniture/bin_steel", 1559, 1545)
    # bike rack on the Totleben pavement (8 m off the tram line, clear of the carriageway)
    add("furniture/bike_rack", 1491, 1424, 135)
    return out