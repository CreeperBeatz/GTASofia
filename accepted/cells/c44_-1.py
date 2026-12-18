"""c44_-1 — the Mladost 1 shop street (Dimitar Mollov / Усмивка corner): kiosks
and eatery row, the 1966 panels of blk.130/131, the 1954-63 bricks of
blk.126-128 and the market hall. The map data carries the bus stops and the
waste containers but not a single bench, so this file gives the street its
furniture: benches and bins along the pavements, picnic tables by the mehana,
bike racks, laundry lines in the panel courtyards and a bin at the car park.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_LAUNDRY = ("#c8c2b4", "#7a8894", "#a8b0bc", "#b48f7a", "#8d9a7c", "#d0cdc4")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(p):
            return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .0)


def _path(m, cb, pts, w, mat="soil", dz=.09, step=2):
    g = LineString(pts).buffer(w / 2).intersection(cb)
    if g.is_empty:
        return
    m.drape(mat, g, dz=dz, step=step)


def _clothesline(m, x, y, ang, ln=7.0, h=1.9):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - ca * ln / 2, y - sa * ln / 2
    bx, by = x + ca * ln / 2, y + sa * ln / 2
    r = rng(x, y, "laundry")
    for px, py in ((ax, ay), (bx, by)):
        gz = ground(px, py)
        m.tube("metal_dark", [(px, py, gz - .05), (px, py, gz + h)], .035, 6, "#8b8f93")
    m.tube("metal_dark", [(ax, ay, ground(ax, ay) + h), (bx, by, ground(bx, by) + h)],
           .012, 4, "#a9adad")
    n = r.randint(2, 4)
    for i in range(n):
        t = (i + 1) / (n + 1)
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        gz = ground(px, py)
        w, hg = r.uniform(.7, 1.1), r.uniform(.9, 1.3)
        m.quad("fabric",
               (px - ca * w / 2, py - sa * w / 2, gz + h - .04),
               (px + ca * w / 2, py + sa * w / 2, gz + h - .04),
               (px + ca * w / 2, py + sa * w / 2, gz + h - .04 - hg),
               (px - ca * w / 2, py - sa * w / 2, gz + h - .04 - hg),
               color=r.choice(_LAUNDRY))


def build(cell, m, lod):
    if lod >= 2:
        return
    cb = cell_box(cell)

    # worn link from the shop pavement into the blk.130 courtyard
    _path(m, cb, [(7116, -1694), (7110, -1672)], 2.0)
    # laundry in the courtyards between the panels
    _clothesline(m, 7110, -1668, 45, 7.0)
    _clothesline(m, 7090, -1660, 45, 6.0)
    _clothesline(m, 7035, -1640, 45, 6.0)


def place(cell):
    sf = surfaces(cell)
    items = [
        # shop street, NW side: seated person looks across at the kiosk row
        ("bench", 7166, -1663, 315, 1.0),
        ("bench", 7150, -1680, 315, 1.0),
        ("bench", 7133, -1696, 315, 1.0),
        ("bin_steel", 7168, -1661, 30, 1.0),
        ("bin_steel", 7135, -1694, 30, 1.0),
        ("bike_rack", 7172, -1655, 45, 1.0),
        # south end, Усмивка corner and the two bus stops
        ("bench", 7106, -1723, 45, 1.0),
        ("bench", 7159, -1689, 225, 1.0),
        # mehana terrace
        ("picnic_table", 7136, -1740, 0, 1.0),
        ("picnic_table", 7140, -1735, 20, 1.0),
        # car park by the tower
        ("bin_stone", 7020, -1760, 0, 1.0),
        # Vladimir Pashov street, in front of the 1954-63 bricks
        ("bench", 7068, -1664, 45, 1.0),
        ("bench", 7054, -1678, 45, 1.0),
        ("bench", 7075, -1671, 225, 1.0),
        ("bike_rack", 7120, -1700, 45, 1.0),
    ]
    for name, x, y, rot, sc in items:
        if RO.in_lane(x, y) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/" + name, x, y, _z(sf, x, y), rot, sc