"""Streets and courtyards of c17_15 (Centre / Krasno Selo North).

The cell data carries no tree and no bench points, so the green and the furniture are placed here:
a gravel grove court behind the Шандор Петьофи co-op row, limes on the tram-corner tree row that
the map draws (w1316786046) but nothing renders, park trees and a fountain, self-sown birches on
the brownfield, plane trees in the hospital court, and the benches / bins / bollards people expect.
Worn paths are flat gravel ribbons, kept 8-15 cm above the terrain so they never fight the surface
they lie on and never stand in a traffic lane.
"""
import math

import shapely
from shapely.geometry import Point

from ks import D, ground, rng, roads, surfaces

CELL = "c17_15"
X0, Y0, X1, Y1 = 1600, 1400, 1800, 1600          # cell bounds; geometry stays inside +2 m

# ---- worn gravel paths: (width m, [(x, y), ...]) ------------------------------------
PATHS = [
    (1.6, [(1749, 1501), (1748, 1512), (1747, 1524), (1748, 1536), (1752, 1546), (1758, 1552), (1764, 1556)]),   # grove court N-S
    (1.4, [(1729, 1532), (1738, 1529), (1747, 1525)]),                                                            # grove court E-W
    (1.4, [(1616, 1572), (1617, 1576)]),                                                                           # m176 door to the street
    (1.5, [(1708, 1506), (1713, 1502), (1717, 1499)]),                                                            # hospital court to service road
]
RAISED = ("pavement", "path_paved", "cycleway", "steps")     # surfaces drawn 13 cm up
# path sits just clear of every surface it can lie on, and under the 0.2 m lane-check height
PATH_DZ = {"raised": 0.15, "flat": 0.08}
ZOFF = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
        "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
        "pitch": 0.06, "flowerbed": 0.06}

# ---- trees: (module name, x, y, height m) ------------------------------------------
# grove court behind the co-op row: planes and limes, the lawn finally has a canopy
GROVE = [("trees/plane", 1744, 1506, 15), ("trees/lime", 1750, 1503, 13), ("trees/oak", 1744, 1518, 16),
         ("trees/lime_b", 1746, 1528, 14), ("trees/plane", 1753, 1530, 17), ("trees/lime", 1760, 1527, 15),
         ("trees/ash_b", 1766, 1530, 13), ("trees/oak", 1744, 1540, 16), ("trees/lime", 1751, 1542, 14),
         ("trees/plane", 1757, 1546, 17), ("trees/lime_b", 1763, 1541, 15), ("trees/ash", 1768, 1547, 13),
         ("trees/lime", 1746, 1552, 15), ("trees/lime_b", 1753, 1553, 13), ("trees/plane", 1770, 1505, 14),
         ("trees/lime", 1774, 1512, 12), ("trees/ash_b", 1768, 1496, 13), ("trees/lime_b", 1772, 1486, 12),
         ("trees/oak", 1736, 1536, 14), ("trees/lime", 1731, 1530, 12)]
# tram corner: the mapped tree row (1773-1822, ~1592), limes as everywhere in Sofia
TRAM_ROW = [("trees/lime", 1776, 1592, 13), ("trees/lime", 1784, 1592, 14), ("trees/lime", 1792, 1593, 13),
            ("trees/lime_b", 1799, 1593, 12)]
# park: mixed deciduous on the grass pockets, kept off the playground, the chapel, the
# flowerbed, the memorials and the paved / parking / neighbouring-yard surfaces
PARK = [("trees/lime", 1608, 1404, 13), ("trees/oak", 1620, 1412, 14), ("trees/lime_b", 1628, 1416, 13),
        ("trees/maple", 1652, 1426, 14), ("trees/oak", 1646, 1432, 13), ("trees/lime", 1652, 1436, 14),
        ("trees/maple", 1666, 1444, 13), ("trees/oak", 1672, 1446, 14), ("trees/lime_b", 1662, 1448, 12)]
# brownfield: self-sown birches and shrubs, the lot that never got its building
BROWN = [("trees/birch", 1696, 1530, 8), ("trees/birch", 1703, 1536, 9), ("trees/birch", 1699, 1544, 7),
         ("trees/birch", 1708, 1548, 8), ("trees/birch", 1716, 1540, 7), ("trees/birch", 1705, 1527, 6),
         ("trees/shrub", 1694, 1540, 2.0), ("trees/shrub_b", 1710, 1540, 2.6), ("trees/shrub", 1718, 1546, 1.8)]
# hospital court: planes in the paved yard between the clinic wings
COURT = [("trees/plane", 1694, 1480, 15), ("trees/plane", 1704, 1482, 13), ("trees/plane", 1684, 1495, 14),
         ("trees/plane", 1719, 1493, 13)]
# street trees on the road up to the tram stop (w1338090836), NW side between road and parking
AVENUE = [("trees/lime", 1700, 1552, 12), ("trees/lime_b", 1710, 1558, 13), ("trees/lime", 1720, 1564, 12),
          ("trees/lime_b", 1730, 1570, 13), ("trees/lime", 1740, 1576, 12), ("trees/lime_b", 1744, 1580, 12)]

# ---- furniture: (module name, x, y, rot_deg) ---------------------------------------
FURN = [
    ("furniture/bench", 1644, 1434, 180), ("furniture/bench_iron", 1660, 1444, 135),
    ("furniture/bench", 1668, 1448, 90), ("furniture/fountain", 1656, 1438, 0),
    ("furniture/picnic_table", 1630, 1416, 30),
    ("furniture/bench", 1750, 1527, 90), ("furniture/bench_iron", 1757, 1545, 0),
    ("furniture/picnic_table", 1752, 1540, 210),
    ("furniture/bench_iron", 1716, 1497, 0), ("furniture/bench_iron", 1714, 1495, 315),
    ("furniture/bike_rack", 1712, 1499, 45), ("furniture/bin_steel", 1718, 1498, 0),
    ("furniture/bin_steel", 1711, 1502, 0),
    ("furniture/bench", 1743, 1586, 0), ("furniture/bench", 1749, 1586, 0),
    ("furniture/bollard", 1646.2, 1563.9, 0), ("furniture/bollard", 1647.8, 1568.1, 0),
    ("furniture/bollard", 1690.5, 1598.6, 0), ("furniture/bollard", 1687.5, 1595.4, 0),
]
NOMINAL = {"lime": 16.2, "lime_b": 14.4, "chestnut": 15.4, "plane": 22, "maple": 12.7, "oak": 17.6,
           "ash": 15.8, "ash_b": 13, "birch": 14.4, "fruit": 5.5, "shrub": 2.0, "shrub_b": 3.0}

_S = {}


def _site(cell):
    """surfaces + every building footprint near the cell, once per build/place call"""
    key = cell
    if key not in _S:
        sf = surfaces(cell)
        blds = [b.poly() for b in D.buildings
                if b.cell == cell or (b.poly().bounds[0] < X1 + 30 and b.poly().bounds[2] > X0 - 30
                                      and b.poly().bounds[1] < Y1 + 30 and b.poly().bounds[3] > Y0 - 30)]
        for g in blds:
            shapely.prepare(g)
        _S[key] = (sf, blds)
    return _S[key]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.covers(pt):
            return k
    return None


def _free(sf, blds, x, y, skip=("building", "cut", "carriageway", "tram_bed", "water", "parking", "playground")):
    """True where a tree or a bench may stand: in bounds, out of lanes, out of buildings, off hard surfaces."""
    if not (X0 - 2 <= x <= X1 + 2 and Y0 - 2 <= y <= Y1 + 2):
        return False
    if roads.in_lane(x, y, .4):
        return False
    pt = Point(x, y)
    if any(g.buffer(.6).covers(pt) for g in blds):
        return False
    c = _cls(sf, x, y)
    if c in skip:
        return False
    return True


def _z(sf, x, y):
    return float(ground(x, y)) + ZOFF.get(_cls(sf, x, y), 0.0)


def build(cell, m, lod):
    if lod == 2:
        return
    sf, _ = _site(cell)

    def pz(xs, ys):
        """gravel a hair above whatever surface it crosses"""
        z = ground(xs, ys)
        for i in range(len(xs)):
            z[i] += PATH_DZ["raised"] if _cls(sf, float(xs[i]), float(ys[i])) in RAISED else PATH_DZ["flat"]
        return z

    for w, pts in PATHS:
        m.ribbon("gravel", pts, w, pz, color="#c6bda8")


def place(cell):
    sf, blds = _site(cell)
    r = rng(cell, "details")
    for name, x, y, h in GROVE + TRAM_ROW + PARK + BROWN + COURT + AVENUE:
        if not _free(sf, blds, x, y):
            continue
        species = name.split("/")[1]
        yield name, x, y, _z(sf, x, y) + r.uniform(-.02, .02), r.uniform(0, 360), \
            h / NOMINAL[species] * r.uniform(.94, 1.06)
    for name, x, y, rot in FURN:
        if not _free(sf, blds, x, y, skip=("building", "cut", "carriageway", "tram_bed", "water")):
            continue
        yield name, x, y, _z(sf, x, y), rot, 1.0