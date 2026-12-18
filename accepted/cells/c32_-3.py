"""c32_-3: the south-west edge of buil. Dr Granimir Dimitrov - the NHA applied-arts
faculty (low campus building), two office blocks and the big car parks behind them.
What the generic modules leave empty: a paved forecourt in front of the faculty entrance
with planters, gravel paths from the forecourt to the bus stop and across to the car
parks, a transformer hut, benches, bike racks and bins at the campus and the parks."""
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


def planter(m, x, y, rot=0.0):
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


def hut(m, x, y, rot=0.0):
    z = float(ground(x, y))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)

    m.box("concrete", (x, y, z + 0.06), (2.1, 1.5, 0.12), rot, "#b6b1a4")
    m.box("concrete", (*P(0, 0), z + 1.15), (1.7, 1.1, 2.1), rot, "#a9a498")
    m.box("concrete", (*P(0, 0), z + 2.26), (1.86, 1.26, 0.12), rot, "#8f8b80")
    m.quad("metal_dark", (*P(-0.35, -0.56), z + 0.15), (*P(0.35, -0.56), z + 0.15),
           (*P(0.35, -0.56), z + 1.9), (*P(-0.35, -0.56), z + 1.9), color="#6d7276")


def build(cell, m, lod):
    if lod > 0:
        return
    step = 2.0
    # paved forecourt in front of the faculty, on the east side of the block
    m.drape("paving", shapely.box(4660, -2162, 4673, -2140), 0.13, step)
    planter(m, 4663.5, -2160, 90)
    planter(m, 4663.5, -2142, 90)
    # gravel paths: forecourt -> bus stop / crossing, and across to the west car park
    strip(m, [(4666, -2140), (4658, -2116), (4648, -2096), (4642, -2078)], 1.6, "gravel", 0.10, step)
    strip(m, [(4666, -2150), (4690, -2152), (4710, -2150)], 1.4, "gravel", 0.10, step)
    strip(m, [(4700, -2100), (4702, -2080), (4700, -2060)], 1.3, "soil", 0.10, step)
    # transformer hut behind the faculty
    hut(m, 4665, -2172, 0)


def place(cell):
    spots = [
        ("furniture/bench", 4664, -2146, 180), ("furniture/bench", 4646, -2066, 0),
        ("furniture/bench", 4703, -2103, 90), ("furniture/bench", 4770, -2060, 180),
        ("furniture/bike_rack", 4662, -2144, 90), ("furniture/bike_rack", 4662, -2139, 90),
        ("furniture/bin_steel", 4666, -2149, 0), ("furniture/bin_steel", 4705, -2105, 0),
    ]
    for name, x, y, rot in spots:
        q = free(cell, x, y)
        if q is None:
            continue
        z = zsurf(cell, *q)
        if z is None:
            continue
        yield name, q[0], q[1], z, rot, 1.0