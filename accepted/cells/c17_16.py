"""c17_16 details: worn paths and entrance paving around the MVR medical campus (north),
door patches in front of the Vlaidaiska 81-87 row, memorial and corner extras.
Flat drapes follow the terrain; 3-D items are guarded against lanes and buildings."""
import math
import functools
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as R

GRASS_DZ = .09          # visible above the 6 cm grass drape
PAVE_DZ = .12           # just under the 13 cm pavement


def _strip(m, pts, w, mat, dz, step=3.0):
    """Worn path: a flat ribbon draped on the terrain."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    m.drape(mat, g, dz, step, color="#c6c0b2" if mat.startswith("paving") else None)


def _patch(m, x, y, r, mat, dz):
    m.drape(mat, Point(x, y).buffer(r, resolution=12), dz, 1.5, color="#c6c0b2")


def _free(bs, x, y, guard=True):
    """(x, y) pushed out of traffic lanes, or None if it would stand in one / in a building."""
    if guard and R.in_lane(x, y, margin=.6):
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
    bs = _polys(cell)

    # ---- medical campus (north half): worn footpath network between the institutes ----
    # 4-fl clinic w167324866, mapped entrances (1723.1,1735.9) and (1729.0,1749.2)
    _strip(m, [(1723.1, 1735.9), (1719, 1731), (1718, 1727)], 2.4, "paving_slab", PAVE_DZ)
    _strip(m, [(1729.0, 1749.2), (1735, 1747), (1741, 1745)], 2.4, "paving_slab", PAVE_DZ)
    # from the clinic door across the lawn towards the 2-fl building
    _strip(m, [(1698, 1743), (1706, 1738), (1716, 1736), (1723, 1736)], 2.2, "soil", GRASS_DZ)
    # 1-fl w1533077537 south face -> 2-fl w1388083207 north face
    _strip(m, [(1670, 1762), (1666, 1748), (1662, 1732), (1661, 1718)], 2.2, "soil", GRASS_DZ)
    # cross-link so the paths form a loop around the lawn
    _strip(m, [(1661, 1718), (1668, 1726), (1690, 1731), (1706, 1738)], 2.0, "soil", GRASS_DZ)
    # 8-fl clinic w167324857 east side -> north service road
    _strip(m, [(1652, 1785), (1665, 1790), (1685, 1791), (1700, 1794), (1707, 1794)], 2.2, "soil", GRASS_DZ)
    _strip(m, [(1665, 1790), (1668, 1775)], 1.8, "soil", GRASS_DZ)
    # college w305128929 entrance (1628.4,1706.3) -> Vlaidaiska street
    _strip(m, [(1628.4, 1706.3), (1630, 1692), (1633, 1676)], 2.4, "paving_slab", PAVE_DZ)
    _strip(m, [(1633, 1676), (1633, 1664)], 2.2, "soil", GRASS_DZ)
    # college w305128909 west of it
    _strip(m, [(1615, 1694), (1622, 1690), (1629, 1688)], 1.8, "soil", GRASS_DZ)

    # ---- entrance patches (mapped doors of the Vlaidaiska row w228238237) ----
    for x, y in ((1748.5, 1715.1), (1748.3, 1682.0), (1727.9, 1722.1), (1713.4, 1711.7)):
        _patch(m, x, y, 2.2, "paving_slab", PAVE_DZ)
    # clinic doors
    _patch(m, 1723.1, 1735.9, 2.6, "paving_slab", PAVE_DZ)
    _patch(m, 1729.0, 1749.2, 2.6, "paving_slab", PAVE_DZ)
    # college door
    _patch(m, 1628.4, 1706.3, 2.4, "paving_slab", PAVE_DZ)
    # small flowerbeds by the campus paths (mulch look)
    for x, y in ((1726, 1738), (1717, 1733), (1631, 1683)):
        m.drape("soil", Point(x, y).buffer(2.6, resolution=10), .10, 2.0, color="#7a6a52")

    # ---- memorial (1732,1638): paving apron under it ----
    m.drape("paving_slab", Point(1732, 1638).buffer(4.0, resolution=12), PAVE_DZ, 2.0, color="#c6c0b2")


def place(cell):
    bs = _polys(cell)
    out = []

    def add(name, x, y, rot=0.0, sc=1.0):
        p = _free(bs, x, y)
        if p:
            out.append((name, p[0], p[1], round(ground(p[0], p[1]) + .02, 2), rot, sc))

    # benches along the campus paths
    for x, y, rot in ((1720, 1733, 200), (1741, 1748, 250), (1663, 1736, 90),
                      (1699, 1792, 180), (1632, 1684, 0), (1735, 1634, 270)):
        add("furniture/bench", x, y, rot)
    # litter bins near the busy doors
    for x, y in ((1721, 1738), (1630, 1692), (1666, 1731), (1730, 1642)):
        add("furniture/bin_steel", x, y)
    # bollards at the college path mouth and along the annex footway
    for x, y in ((1629, 1666), (1637, 1667), (1733, 1620), (1737, 1616)):
        add("furniture/bollard", x, y)
    # bike rack by the mapped bicycle parking
    add("furniture/bike_rack", 1733, 1607, 90)
    # shrubs edging the college path and the memorial
    for x, y in ((1626, 1692), (1625, 1686), (1625, 1680), (1626, 1674)):
        add("trees/shrub", x, y, 0, 1.1)
    for x, y in ((1729, 1642), (1735, 1642), (1729, 1634)):
        add("trees/shrub_b", x, y, 0, 1.0)
    return out