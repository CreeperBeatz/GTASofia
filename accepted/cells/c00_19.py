"""c00_19 - Факултета югоизток, the village edge of Krasno Selo.

Worn dirt paths instead of empty lawns: the courtyard between the old cottages,
a path from the Суходолска pavement up through the east yard to the wooded hill,
the hill trail itself, the dirt apron inside the walled garden plot by the
service road, kitchen-garden beds inside that plot, two clotheslines and two
wood sheds.  Props (fruit trees, benches, the waste corner) come from place().

lod 1: nothing here (the props still stand); the details are lod-0 only.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces

CELL = "c00_19"
PATH_DZ = 0.115               # above grass .06, leaves .10 and mapped dirt .02; below pavement .13
T_DIRT = "#efe7d4"        # warm tint on the russet soil texture (a tint can only darken)
T_TRAIL = "#d3cbbe"       # the hill trail: greyer and more worn than the yard dirt
T_BED = "#d9ccb2"         # freshly dug kitchen-garden soil

# centre lines of the worn paths, 2D
COURT = [(-1770.0, 2253.2), (-1778.0, 2252.4), (-1784.0, 2249.0), (-1786.5, 2244.0), (-1786.0, 2238.5)]
DOOR = [(-1778.0, 2252.4), (-1773.0, 2251.8)]          # stub up to the 1996 house door
EAST = [(-1745.0, 2204.0), (-1748.0, 2222.0), (-1750.0, 2240.0), (-1752.0, 2252.0)]
TRAIL = [(-1752.0, 2252.0), (-1744.0, 2266.0), (-1728.0, 2284.0), (-1714.0, 2302.0),
         (-1707.0, 2320.0), (-1701.0, 2340.0), (-1697.0, 2358.0)]
APRON = [(-1636.0, 2199.8), (-1640.0, 2201.5), (-1642.0, 2204.3)]    # door stub of w424827180

# kitchen-garden beds in the wedge west of w424827180, inside the wall.
# 2 m wide and on even coordinates = exactly the drape's 2 m grid, so the rects come out clean: x, y, width, length
BEDS = [(-1672.0, 2200.0, 2.0, 8.0), (-1668.0, 2200.0, 2.0, 8.0), (-1664.0, 2200.0, 2.0, 8.0)]

# roads the paths must not lie on (centre line buffer = half width + 5 cm)
ROADS = [LineString([(-1766.2, 2256.0), (-1797.5, 2255.3)]).buffer(3.05),          # Банско stub, dirt
         LineString([(-1797.5, 2255.3), (-1801.0, 2183.6)]).buffer(3.05),          # Банско, north-south
         LineString([(-1757.3, 2195.6), (-1734.2, 2202.0), (-1686.6, 2214.8), (-1587.7, 2239.5)]).buffer(3.45),  # Суходолска
         LineString([(-1624.1, 2196.5), (-1619.7, 2186.2), (-1617.5, 2172.8), (-1616.2, 2168.2), (-1613.7, 2161.1)]).buffer(2.05)]  # service road

WOOD_TINTS = ["#b49a74", "#a98f68", "#9c8560", "#bda67e"]
ROOF_TINT = "#828c94"        # dull galvanized steel; roof_metal alone renders almost white


def _path(m, pts, width, tint, houses, roads, hard):
    """A worn dirt path: buffered centre line, minus houses, carriageways and the mapped
    paved/unpaved paths, draped above the terrain (and above the wood's leaf litter)."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=1)
    for h in houses: g = g.difference(h)
    for r in roads: g = g.difference(r)
    for h in hard: g = g.difference(h)
    if g.is_empty or g.area < 1.0: return
    m.drape("soil", g, PATH_DZ, 2.0, color=tint)


def _shed(m, x, y, rot, w, d, eave, ridge, r):
    """A village wood shed: plank walls, gable roof over the long axis, door on the -v face."""
    zg = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, z): return (x + u * c - v * s, y + u * s + v * c, zg + z)
    x0, x1, y0, y1, ov = -w / 2, w / 2, -d / 2, d / 2, 0.25
    tint = WOOD_TINTS[r.randrange(len(WOOD_TINTS))]
    m.prism("wood", [P(x0, y0, 0)[:2], P(x1, y0, 0)[:2], P(x1, y1, 0)[:2], P(x0, y1, 0)[:2]], zg - 0.15, zg + eave, color=tint)
    m.quad("roof_metal", P(x0 - ov, y0 - ov, eave), P(x1 + ov, y0 - ov, eave), P(x1 + ov, 0, ridge), P(x0 - ov, 0, ridge), color=ROOF_TINT)
    m.quad("roof_metal", P(x0 - ov, 0, ridge), P(x1 + ov, 0, ridge), P(x1 + ov, y1 + ov, eave), P(x0 - ov, y1 + ov, eave), color=ROOF_TINT)
    m.tri("wood", [P(x0, y0, eave), P(x0, 0, ridge), P(x0, y1, eave)], color=tint)
    m.tri("wood", [P(x1, y1, eave), P(x1, 0, ridge), P(x1, y0, eave)], color=tint)
    u = 0.3 * w                                            # door, flush 3 cm out of the wall
    m.quad("door", P(u - 0.45, y0 - 0.03, 0), P(u + 0.45, y0 - 0.03, 0), P(u + 0.45, y0 - 0.03, 1.9), P(u - 0.45, y0 - 0.03, 1.9), color="#6b5138")


def _clothesline(m, p, q, h=2.1):
    """Two steel poles and two sagging lines between them."""
    za, zb = ground(*p), ground(*q)
    for (px, py), z in ((p, za), (q, zb)):
        m.tube("metal_dark", [(px, py, z - 0.05), (px, py, z + h)], 0.045, 6, color="#54585e")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, min(za, zb) + h - 0.18)
    for k, hh in enumerate((h - 0.05, h - 0.5)):
        sag = mid[2] - 0.06 * k
        m.tube("rail", [(p[0], p[1], za + hh), (mid[0], mid[1], sag), (q[0], q[1], zb + hh)], 0.012, 4, color="#5c6066")


def build(cell, m, lod):
    if lod >= 1: return                                  # lod 1 keeps its budget for the props
    r = rng(cell, "village")
    houses = [Polygon(b.ring).buffer(0.1) for b in D.in_cell("buildings", CELL)]
    sf = surfaces(cell)
    hard = [sf[k] for k in ("pavement", "path_paved", "path_unpaved") if sf.get(k) is not None and not sf[k].is_empty]
    for pts, w, tint in ((COURT, 1.7, T_DIRT), (DOOR, 1.2, T_DIRT), (EAST, 1.5, T_DIRT),
                         (TRAIL, 1.3, T_TRAIL), (APRON, 1.8, T_DIRT)):
        _path(m, pts, w, tint, houses, ROADS, hard)
    for bx, by, bw, bl in BEDS:                          # kitchen-garden beds in the walled plot
        m.drape("soil", sbox(bx, by, bx + bw, by + bl), PATH_DZ, 2.0, color=T_BED)
    _shed(m, -1793.0, 2242.5, 12, 3.2, 2.4, 2.35, 3.0, r)          # village shed, west of the courtyard
    _shed(m, -1648.5, 2209.0, -8, 2.8, 2.2, 2.2, 2.85, r)          # plot shed, west of w424827180
    _clothesline(m, (-1784.5, 2245.5), (-1779.5, 2244.5))          # courtyard
    _clothesline(m, (-1790.5, 2240.0), (-1786.0, 2242.5), 2.0)     # between shed and courtyard


# name, x, y, rot, scale - z comes from the terrain
ITEMS = [("trees/fruit", -1642.0, 2199.5, 0, 0.95),
         ("trees/fruit", -1653.0, 2189.0, 120, 1.0),
         ("trees/fruit", -1663.0, 2165.0, 240, 0.9),
         ("trees/fruit", -1646.0, 2178.0, 60, 0.85),
         ("trees/fruit", -1657.0, 2197.0, 180, 0.9),
         ("trees/shrub_b", -1644.5, 2200.5, 0, 1.0),
         ("trees/shrub_b", -1650.5, 2198.8, 90, 0.9),
         ("furniture/bench", -1708.5, 2322.5, 250, 1.0),     # rest spot on the hill trail
         ("furniture/bench", -1748.5, 2236.5, 90, 1.0),      # east yard
         ("furniture/container_green", -1791.5, 2249.2, 20, 1.0),   # village waste corner
         ("furniture/bin_steel", -1789.6, 2248.3, 0, 1.0),
         ("furniture/bin_steel", -1789.2, 2249.3, 0, 1.0)]


def place(cell):
    for n, x, y, rot, sc in ITEMS:
        yield n, x, y, ground(x, y), rot, sc