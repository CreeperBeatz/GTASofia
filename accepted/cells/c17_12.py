"""c17_12 - the Alexandrova hospital campus front, garden and church.

The street runs along the north edge; behind it the campus is a wooded park
with old hospital wings, a sport hall, a small church and a people-university
hall. What the generic modules leave empty here:
  - worn desire paths: the main one from the service-road junction past the
    sport hall down to the church, a footpath through the east wood to a
    bench clearing, two short branches to the church / hall doors
  - the church forecourt: a small paved strip with two benches
  - flower beds with a low concrete curb (one by the church, two at the wood)
  - benches under the trees, bins, an information board at the gate
Nothing stands in a traffic lane or inside a building; every height comes
from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes in metres ----
WORN_DZ = 0.08          # worn path: 2 cm over grass/wood (0.06), never over pavement
PAVE_DZ = 0.13          # paved surfaces above terrain
CURB_H = 0.30           # flower-bed curb height
CURB_W = 0.16           # flower-bed curb width

# desire paths: [(points, width)] - all worn earth over grass/wood
PATHS = [
    # the main path: service-road junction -> past the sport hall -> church,
    # bent around the three old trees and the canteen corner
    ([(1656, 893), (1651.5, 889), (1653, 880), (1651, 868), (1648, 856), (1647, 848),
      (1648, 836), (1652.5, 830), (1650, 822)], 1.9),
    # from the wood clearing south-east, bent around the old conifers
    ([(1712, 860), (1724, 855), (1736, 852), (1746, 846), (1750, 842)], 1.4),
    # wood edge -> people-university hall door
    ([(1772, 836), (1776, 840), (1779, 843)], 1.3),
    # church path -> church west door
    ([(1650, 822), (1656, 816), (1660, 812)], 1.3),
    # church path -> hall west door
    ([(1650, 822), (1643, 824), (1637, 827)], 1.3),
]

# church forecourt: paved strip between the south road and the church wall
FORECOURT = [(1660, 803.5), (1672, 803.5), (1672, 806.5), (1660, 806.5)]

# flower beds: [(x0, y0, x1, y1)] - curb + soil, shrubs planted by place()
BEDS = [(1650, 802, 1655, 806), (1752, 838, 1759, 843), (1735, 856, 1742, 861)]

# benches: (x, y, rot_deg) - rot 0 faces +x
BENCHES = [
    (1662, 940, 180),   # wood edge by the entrance road, under a tree
    (1654.8, 885.5, 180),  # main path crossing, under the old tree
    (1660, 857, 180),   # main path, looking at the wood
    (1620, 907, 270),   # canteen front
    (1603, 905, 270),   # canteen front west
    (1700, 872, 270),   # wood clearing
    (1729, 899, 225),   # wood clearing east
    (1661, 804, 90),    # church forecourt, looking at the church
    (1670, 804, 90),    # church forecourt
    (1712, 860, 315),   # end of the wood footpath
    (1774, 838, 180),   # university hall door
]
BINS = [(1664, 935), (1655, 878), (1657, 806)]
SHRUBS_PER_BED = 4


def build(cell, m, lod):
    for pts, w in PATHS:
        m.ribbon("grass_dry", pts, w, lambda xs, ys: ground(xs, ys) + WORN_DZ, color="#e6ddc8")

    if lod < 1:
        m.drape("paving_slab", shapely.Polygon(FORECOURT), PAVE_DZ, 2.0)
        for x0, y0, x1, y1 in BEDS:
            ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            m.sweep("kerb", [(-CURB_W / 2, 0.0), (-CURB_W / 2, CURB_H), (CURB_W / 2, CURB_H), (CURB_W / 2, 0.0)],
                    ring, z=lambda xs, ys: ground(xs, ys) + 0.02, closed=True, color="#b5b1a8")
            m.drape("soil", shapely.Polygon([(x0 + .2, y0 + .2), (x1 - .2, y0 + .2), (x1 - .2, y1 - .2), (x0 + .2, y1 - .2)]),
                    0.10, 1.0, color="#c9c2b2")


def place(cell):
    sf = surfaces(cell)
    paved = [sf[k] for k in ("path_paved", "pavement") if sf.get(k) is not None]
    paved.append(shapely.Polygon(FORECOURT))
    paved = shapely.union_all(paved) if paved else shapely.Polygon()
    shapely.prepare(paved)

    def z(x, y):
        return ground(x, y) + (PAVE_DZ if paved.contains(Point(x, y)) else 0.0)

    for x, y, rot in BENCHES:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bench", q[0], q[1], z(*q), rot, 1.0
    for x, y in BINS:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bin_steel", q[0], q[1], z(*q), rng(x, y, "bin").uniform(0, 360), 1.0
    yield "furniture/info_board", 1650, 977, z(1650, 977), 180, 1.0
    r = rng(cell, "beds")
    for x0, y0, x1, y1 in BEDS:
        for i in range(SHRUBS_PER_BED):
            x = x0 + 0.8 + (x1 - x0 - 1.6) * (i + r.uniform(-.2, .2)) / max(1, SHRUBS_PER_BED - 1)
            y = y0 + 0.7 + (y1 - y0 - 1.4) * r.uniform(0.2, 0.8)
            yield "trees/shrub", x, y, ground(x, y) + 0.10, r.uniform(0, 360), r.uniform(0.42, 0.58)