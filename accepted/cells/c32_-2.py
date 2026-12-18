"""c32_-2: the inside of zh.k. Dianabad - 1970s panel slabs (bl.20/21) and five-storey
brick blocks (bl.14/16/17) around open grass courtyards. What the generic modules leave
empty: worn dirt paths people really take between entrances, clothes lines strung in the
courtyards, a transformer hut by each stairwell group, two small fenced kitchen gardens
with tyre planters, sand playgrounds by the two mapped playground points."""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06, "bare": 0.0}
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def zsurf(cell, x, y):
    """ground + the step of the surface one stands on there"""
    sf = _sf(cell)
    for k in ("building", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, shapely.Point(x, y)):
            return None
    for k, dz in _DZ.items():
        g = sf.get(k)
        if g is not None and shapely.covers(g, shapely.Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def free(cell, x, y):
    """a spot nobody drives through and no building stands on"""
    if R.in_lane(x, y, 0.4):
        q = R.push_out(x, y, 0.7)
        if q is None:
            return None
        x, y = q
    sf = _sf(cell)
    for k in ("building", "carriageway"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, shapely.Point(x, y)):
            return None
    return x, y


def strip(m, pts, w, mat, dz, step):
    """a worn path: thin draped ribbon following the line people walk"""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step)


def pole(m, x, y, h, r=0.045, mat="metal_dark", color="#5a5d60"):
    z = float(ground(x, y))
    m.tube(mat, [(x, y, z), (x, y, z + h)], r, 6, color)


def clothesline(m, a, b, n_cloth=3, seed="cl"):
    """two steel poles with a sagging wire and a few sheets of laundry"""
    r = rng(a[0], a[1], seed)
    za, zb = float(ground(*a)), float(ground(*b))
    pole(m, a[0], a[1], 2.35)
    pole(m, b[0], b[1], 2.35)
    pa, pb = (a[0], a[1], za + 2.2), (b[0], b[1], zb + 2.2)
    mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, (pa[2] + pb[2]) / 2 - 0.18)
    m.tube("metal_dark", [pa, mid, pb], 0.012, 4, "#3c3f42")
    cols = (("#e8e4da", "#d3cec1"), ("#c9c2b2", "#b2ab9b"),
            ("#8fa3b0", "#7c909d"), ("#d9c9a8", "#c0b08e"),
            ("#9c6250", "#855244"))
    for i in range(n_cloth):
        t = (i + 0.7) / (n_cloth + 0.6) + r.uniform(-0.06, 0.06)
        t = min(max(t, 0.1), 0.9)
        x = pa[0] + (pb[0] - pa[0]) * t
        y = pa[1] + (pb[1] - pa[1]) * t
        z = pa[2] + (pb[2] - pa[2]) * t - 0.18 * math.sin(math.pi * t)
        wdt = r.uniform(0.7, 1.0)
        hgt = r.uniform(0.7, 1.0)
        col, col2 = cols[r.randrange(len(cols))]
        sh = r.uniform(-0.12, 0.12)
        dy = r.uniform(0.10, 0.18)
        for u0, u1, cc in ((0.0, 0.62, col), (0.62, 1.0, col2)):
            xa, xb = x - wdt / 2 + wdt * u0, x - wdt / 2 + wdt * u1
            m.quad("fabric", (xa, y, z), (xb, y, z),
                   (xb + sh, y + dy, z - hgt), (xa + sh, y + dy, z - hgt), color=cc)


def hut(m, x, y, rot=0.0):
    """the grey transformer / switchgear cabinet of a panel estate"""
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)

    m.box("concrete", (x, y, z + 0.06), (2.1, 1.5, 0.12), rot, "#b6b1a4")
    m.box("concrete", (*P(0, 0), z + 1.15), (1.7, 1.1, 2.1), rot, "#a9a498")
    m.box("concrete", (*P(0, 0), z + 2.26), (1.86, 1.26, 0.12), rot, "#8f8b80")
    m.quad("metal_dark", (*P(-0.35, -0.56), z + 0.15), (*P(0.35, -0.56), z + 0.15),
           (*P(0.35, -0.56), z + 1.9), (*P(-0.35, -0.56), z + 1.9), color="#6d7276")
    for v in (0.5, 0.72):
        m.quad("metal_dark", (*P(0.86, -0.4), z + v), (*P(0.86, 0.4), z + v),
               (*P(0.86, 0.4), z + v + 0.12), (*P(0.86, -0.4), z + v + 0.12), color="#565a5e")


def tyre(m, x, y, col):
    z = float(ground(x, y)) + 0.06
    ring = [(x + 0.36 * math.cos(a), y + 0.36 * math.sin(a)) for a in
            [i * math.pi / 6 for i in range(12)]]
    hole = [(x + 0.21 * math.cos(a), y + 0.21 * math.sin(a)) for a in
            [i * math.pi / 6 for i in range(12)]]
    m.prism("rubber", ring, z, z + 0.26, holes=[hole], top=True, color=col)


def garden(m, ring, gate=(0.45, 0.62), tyres=()):
    """kitchen garden: low wire fence on steel posts, one gap for the gate"""
    n = len(ring)
    pts = list(ring) + [ring[0]]
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        k = max(1, int(L / 2.0))
        for j in range(k + 1):
            if i == 3 and j == 0:
                continue
            t = j / k
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            pole(m, x, y, 1.0, 0.035, "metal", "#70747a")
        for z0 in (0.35, 0.62, 0.9):
            if i == 3:
                continue
            m.tube("metal_dark", [(*a, float(ground(*a)) + z0), (*b, float(ground(*b)) + z0)],
                   0.008, 4, "#4a4d52")
    for (tx, ty, col) in tyres:
        tyre(m, tx, ty, col)


def playpad(m, cx, cy, w, h, rot=0.0):
    """sand playground pad on the grass"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
            ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape("sand", shapely.Polygon(ring), 0.07, 2.0)


def build(cell, m, lod):
    if lod > 0:
        return
    step = 2.0
    # worn dirt paths between the entrances and the shops
    strip(m, [(4640, -1936), (4648, -1912), (4662, -1898), (4670, -1894)], 1.6, "soil", 0.10, step)
    strip(m, [(4653, -1838), (4668, -1842), (4686, -1830), (4692, -1824)], 1.5, "soil", 0.10, step)
    strip(m, [(4695, -1866), (4706, -1856), (4716, -1848)], 1.5, "soil", 0.10, step)
    strip(m, [(4662, -1948), (4660, -1934), (4652, -1920)], 1.4, "soil", 0.10, step)
    # clothes lines in the courtyards
    clothesline(m, (4640, -1944), (4652, -1946), 3, "cl20")
    clothesline(m, (4700, -1856), (4712, -1854), 2, "cl16")
    clothesline(m, (4630, -1852), (4640, -1850), 3, "cl14")
    # transformer huts
    hut(m, 4668, -1918, 0)
    hut(m, 4710, -1871, 90)
    # kitchen gardens south of bl.14 and bl.17
    garden(m, [(4646, -1836), (4656, -1836), (4656, -1828), (4646, -1828)],
           tyres=[(4648.5, -1832.5, "#a34f3c"), (4651.5, -1833, "#3f6f8f"), (4654, -1831, "#c8c2b2")])
    garden(m, [(4734, -1826), (4744, -1826), (4744, -1818), (4734, -1818)],
           tyres=[(4736.5, -1822.5, "#7a7d82"), (4740, -1823, "#a34f3c")])
    # sand playgrounds by the two mapped playground points
    playpad(m, 4694, -1823, 11, 7, 8)
    playpad(m, 4662, -1956, 9, 6, -6)


def place(cell):
    spots = [
        ("furniture/bench", 4641, -1936, -90), ("furniture/bench", 4672, -1893, 180),
        ("furniture/bench", 4674, -1852, 0), ("furniture/bench", 4712, -1846, 90),
        ("furniture/bench", 4688, -1827, 0), ("furniture/bench", 4668, -1951, 0),
        ("furniture/bench", 4757, -1950, 180),
        ("furniture/bin_steel", 4676, -1850, 0), ("furniture/bin_steel", 4643, -1937, 0),
        ("furniture/slide", 4691, -1823, 90), ("furniture/swing", 4697, -1821, 90),
        ("furniture/slide", 4660, -1955, -90), ("furniture/swing", 4664, -1957, -90),
        ("furniture/picnic_table", 4686, -1819, 30), ("furniture/picnic_table", 4650, -1831, 0),
    ]
    for name, x, y, rot in spots:
        q = free(cell, x, y)
        if q is None:
            continue
        z = zsurf(cell, *q)
        if z is None:
            continue
        yield name, q[0], q[1], z, rot, 1.0