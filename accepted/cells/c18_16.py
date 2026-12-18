"""c18_16 — streets and courtyards of the centre block.

What the generic modules leave empty here:
  * the wedge garden between the бул. Македония row (31, 29, 27, 23) and the old
    warehouse block at 20-ти април 13: worn dirt paths where people actually walk,
    a bench and a table on the lawn;
  * the back court of the Владайска 67-71 panel row next to the car park;
  * the north court between the hospital (Македония 36) and 20-ти април 17;
  * the school yard by Македония 31: bike racks, a bench, a link to the pavement;
  * a few more benches / bins / bike racks on the boulevard promenade east of the
    tram stop, which the mapped furniture leaves bare.
All heights come from ground(x, y); nothing goes into a traffic lane or a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) -----------------------------------------------------------------
PATH_W = 1.15          # half width of a worn path
PATH_DZ = 0.09         # drape height: 3 cm over the 6 cm yard / grass surfaces
PAVE_DZ = 0.15         # paved apron over the pavement level (0.13)
CELL = (1800, 1600, 2000, 1800)

S = None               # surfaces of the cell, filled on first use
FREE = None            # grass + yard: where a worn path may lie
BLOCKED = None         # anything a path must not cover


def _init(cell):
    global S, FREE, BLOCKED
    if S is not None:
        return
    S = surfaces(cell)
    def uni(*keys):
        gs = [S[k] for k in keys if k in S and S[k] is not None and not S[k].is_empty]
        return shapely.union_all(gs) if gs else None
    FREE = uni("grass", "yard")
    BLOCKED = uni("building", "carriageway", "tram_bed", "pavement", "path_paved",
                  "path_unpaved", "parking", "cycleway", "flowerbed", "water")
    if BLOCKED is None:
        BLOCKED = shapely.Polygon(box(*CELL))


def _free_at(x, y):
    """True where the point is open ground (grass / yard) and no car drives."""
    if not (CELL[0] + 1 < x < CELL[2] - 1 and CELL[1] + 1 < y < CELL[3] - 1):
        return False
    if R.in_lane(x, y, .25):
        return False
    p = Point(x, y)
    if BLOCKED is not None and BLOCKED.contains(p):
        return False
    return FREE is not None and FREE.contains(p)


def _worn(m, pts, w=PATH_W):
    """A worn dirt path along pts, clipped to open ground, draped on the terrain."""
    g = LineString(pts).buffer(w, cap_style=3, join_style=2)   # round ends, no square caps
    g = g.intersection(FREE).difference(BLOCKED) if (FREE is not None and BLOCKED is not None) else g
    g = shapely.make_valid(g)
    if g.is_empty or g.area < 2.0:
        return
    # warm earthy tint over the grey gravel texture — a worn dirt path, not concrete
    m.drape("gravel", g, PATH_DZ, 8, color="#dcc6a2")


def build(cell, m, lod):
    if lod > 0:                                    # far views: the ground modules are enough
        return
    _init(cell)
    # 1. the wedge garden: worn dirt across the lawn between the school corner,
    #    the Македония row and the warehouse block (all on verified open ground)
    _worn(m, [(1892, 1654), (1905, 1658), (1915, 1661), (1925, 1664), (1933, 1665)])
    _worn(m, [(1886, 1655), (1888, 1658), (1889, 1662)], PATH_W * .9)      # west strip to the school corner
    _worn(m, [(1941, 1663), (1944, 1666), (1946, 1669)], PATH_W * .9)      # east lawn lobe
    # 2. back court of the Владайска panel row: the pocket between row and car park
    _worn(m, [(1805, 1775), (1812, 1780), (1818, 1784), (1821, 1786)])
    # 3. north court: down the open yard between hospital and 20-ти април 17,
    #    plus a short link in the hospital's west yard
    _worn(m, [(1866, 1778), (1874, 1782), (1881, 1786), (1885, 1791), (1886, 1794)])
    _worn(m, [(1848, 1752), (1852, 1756), (1856, 1759), (1862, 1762)], PATH_W * .9)
    # 4. school yard: a short link from the plaza side across the open strip
    _worn(m, [(1884, 1630), (1886, 1636), (1890, 1640), (1894, 1644)], PATH_W * .9)


# ---- props -------------------------------------------------------------------------
def _z(x, y):
    return ground(x, y) + (.13 if _on_pave(x, y) else 0.0)


def _on_pave(x, y):
    for k in ("pavement", "path_paved"):
        g = S.get(k) if S else None
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return True
    return False


def _face(x, y, toward):
    """rotation so the prop's +x points at (x2, y2)"""
    return math.degrees(math.atan2(toward[1] - y, toward[0] - x))


def place(cell):
    _init(cell)
    r = rng(cell, "cell-furniture")
    out = []

    def put(name, x, y, rot, sc=1.0):
        if not (CELL[0] + 1 < x < CELL[2] - 1 and CELL[1] + 1 < y < CELL[3] - 1):
            return
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 3.5:
                return
            x, y = q
        out.append((name, round(x, 2), round(y, 2), round(_z(x, y), 2), round(rot, 1), sc))

    # benches on the wedge garden lawn, turned to the worn path
    for (bx, by), tow in (((1910, 1660), (1900, 1657)), ((1922, 1664), (1912, 1660)),
                          ((1944, 1666), (1939, 1663))):
        if _free_at(bx, by):
            put("furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, _face(bx, by, tow), .95 + .1 * r.random())
    # a table for the garden crowd
    if _free_at(1916, 1663):
        put("furniture/picnic_table", 1916, 1663, r.uniform(0, 180))
    # bins where people loiter
    for bx, by in ((1926, 1662), (1857.5, 1683.5), (1876, 1784)):
        if not R.in_lane(bx, by, .3):
            put("furniture/bin_steel", bx, by, r.uniform(0, 360))
    # back court of the panel row: one bench by the pocket, facing the row
    if _free_at(1802, 1786):
        put("furniture/bench", 1802, 1786, _face(1802, 1786, (1810, 1780)))
    # north court bench
    if _free_at(1884, 1792):
        put("furniture/bench_iron", 1884, 1792, _face(1884, 1792, (1878, 1787)))
    # school yard: bike racks on the open strip, a bench by the fence
    for kx, ky in ((1882, 1633), (1888, 1634)):
        if _free_at(kx, ky):
            put("furniture/bike_rack", kx, ky, _face(kx, ky, (1882, 1627)) + 90)
    if _free_at(1896, 1646):
        put("furniture/bench", 1896, 1646, _face(1896, 1646, (1891, 1642)))
    # boulevard promenade, east of the tram stop where no benches are mapped:
    # stand them on the paved strip, facing the tram
    for px, py in ((1887, 1731), (1903, 1742), (1919, 1753)):
        if _free_at(px, py):
            put("furniture/bench_iron", px, py, _face(px, py, (px - 6, py - 8)), .95 + .1 * r.random())
    # bike rack and an info board by the tram stop
    if _on_pave(1854.5, 1687.5) and not R.in_lane(1854.5, 1687.5, .25):
        put("furniture/bike_rack", 1854.5, 1687.5, 20)
    if _on_pave(1859.5, 1682.5) and not R.in_lane(1859.5, 1682.5, .25):
        put("furniture/info_board", 1859.5, 1682.5, 200)
    return out