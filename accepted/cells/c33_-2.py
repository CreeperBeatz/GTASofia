"""c33_-2: the shop frontage on buil. Dr Granimir Dimitrov and the courtyards behind it
(bl.38, 31A/31B, 33B, 61 and Krum Kulyavkov 25). What the generic modules leave empty:
worn paths through the courtyards, one clothes line, concrete planters with shrubs on the
boulevard pavement, the mapped advertising billboard, benches by the bus stops and the
playground, bins and bike racks by the entrances."""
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
    g = shapely.LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step)


def pole(m, x, y, h, r=0.045, mat="metal_dark", color="#5a5d60"):
    z = float(ground(x, y))
    m.tube(mat, [(x, y, z), (x, y, z + h)], r, 6, color)


def clothesline(m, a, b, n_cloth=3, seed="cl"):
    r = rng(a[0], a[1], seed)
    za, zb = float(ground(*a)), float(ground(*b))
    pole(m, a[0], a[1], 2.35)
    pole(m, b[0], b[1], 2.35)
    pa, pb = (a[0], a[1], za + 2.2), (b[0], b[1], zb + 2.2)
    mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, (pa[2] + pb[2]) / 2 - 0.18)
    m.tube("metal_dark", [pa, mid, pb], 0.012, 4, "#3c3f42")
    cols = (("#e8e4da", "#d3cec1"), ("#c9c2b2", "#b2ab9b"),
            ("#8fa3b0", "#7c909d"), ("#d9c9a8", "#c0b08e"))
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


def planter(m, x, y, rot=0.0):
    """concrete trough with two crossed shrub cards"""
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("concrete", (x, y, z + 0.24), (1.3, 0.6, 0.48), rot, "#b0aa9d")
    m.box("soil", (x, y, z + 0.47), (1.16, 0.46, 0.04), rot, "#6b5a44")
    for a, h in ((0, 1.02), (60, 0.9), (120, 1.12)):
        ca, sa = math.cos(math.radians(rot + a)), math.sin(math.radians(rot + a))
        p0 = (x - ca * 0.55, y - sa * 0.55, z + 0.46)
        p1 = (x + ca * 0.55, y + sa * 0.55, z + 0.46)
        m.quad("hedge", p0, p1, (p1[0], p1[1], z + h), (p0[0], p0[1], z + h),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color="#5d7a4a")


def billboard(m, x, y, rot=250.0):
    """steel billboard: two posts, dark frame, one faded advertisement sheet"""
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)

    for u in (-1.5, 1.5):
        m.tube("metal_dark", [(*P(u, 0), z), (*P(u, 0), z + 2.9)], 0.1, 6, "#54585c")
    m.box("metal_dark", (*P(0, 0), z + 4.0), (4.3, 0.18, 2.5), rot, "#4c5054")
    m.quad("fabric", (*P(-2.0, -0.11), z + 2.9), (*P(2.0, -0.11), z + 2.9),
           (*P(2.0, -0.11), z + 5.1), (*P(-2.0, -0.11), z + 5.1), color="#c8bfa8")
    m.quad("fabric", (*P(-2.0, 0.11), z + 2.9), (*P(2.0, 0.11), z + 2.9),
           (*P(2.0, 0.11), z + 5.1), (*P(-2.0, 0.11), z + 5.1), color="#9aa0a2")


def build(cell, m, lod):
    if lod > 0:
        return
    step = 2.0
    # worn paths through the courtyards between the slabs
    strip(m, [(4872, -1846), (4890, -1840), (4908, -1836), (4924, -1830)], 1.5, "soil", 0.10, step)
    strip(m, [(4846, -1830), (4860, -1832)], 1.4, "soil", 0.10, step)
    strip(m, [(4930, -1836), (4946, -1830), (4960, -1824)], 1.4, "soil", 0.10, step)
    # planters on the pavement along the boulevard
    planter(m, 4898, -1950, 115)
    planter(m, 4893, -1952, 115)
    planter(m, 4881, -1958, 115)
    planter(m, 4946, -1930, 115)
    # the mapped billboard north of the boulevard
    billboard(m, 4916, -1977, 186)
    # one clothes line in the 31B/33B courtyard
    clothesline(m, (4896, -1834), (4908, -1832), 3, "cl31")


def place(cell):
    spots = [
        ("furniture/bench", 4830, -1901, 90), ("furniture/bench", 4962, -1949, 0),
        ("furniture/bench", 4884, -1838, 180), ("furniture/bench", 4924, -1832, 0),
        ("furniture/bench", 4836, -1814, 90), ("furniture/bench", 4850, -1810, 0),
        ("furniture/bench", 4946, -1899, 90),
        ("furniture/bin_steel", 4833, -1903, 0), ("furniture/bin_steel", 4900, -1837, 0),
        ("furniture/bike_rack", 4944, -1897, 0), ("furniture/bike_rack", 4824, -1899, 90),
    ]
    for name, x, y, rot in spots:
        q = free(cell, x, y)
        if q is None:
            continue
        z = zsurf(cell, *q)
        if z is None:
            continue
        yield name, q[0], q[1], z, rot, 1.0