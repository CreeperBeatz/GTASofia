"""c18_25: ЖК Банишора бл. 42/43 courtyards, the school yard, the Охрид panel row.
Worn gravel paths between block staircases, a clothes line, transformer cabins,
benches and bins where the map data has none."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06, "parking": 0.0, "bare": 0.0, "industrial": 0.0}


def _sf(cell):
    return surfaces(cell)


def _z(sf, x, y):
    """Standing height of a prop: pavement +13 cm, grass +6 cm, asphalt 0."""
    p = Point(x, y); z = float(ground(x, y))
    for k in ("path_paved", "pavement", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and g.covers(p): return z + _DZ[k]
    for k, v in _DZ.items():
        if k in ("path_paved", "pavement", "cycleway", "steps"): continue
        g = sf.get(k)
        if g is not None and g.covers(p): return z + v
    return z


def _free(sf, x, y):
    """Room for a person-sized object: off the lanes, out of buildings and roads."""
    p = Point(x, y)
    if R.in_lane(x, y, .35): return False
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and g.covers(p): return False
    return True


def _path(m, pts, w=1.7, mat="gravel"):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, .035, 2.0)


CLOTH = ["#d6d2c6", "#8fa0ac", "#a9695c", "#c6bfae", "#7f8a74", "#d2c69e"]


def _clothesline(m, a, b, r, n=4):
    """Two steel poles and two wires with laundry, in a courtyard."""
    ax, ay = a; bx, by = b
    za, zb = float(ground(ax, ay)), float(ground(bx, by))
    for (x, y, z) in (a and (ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 2.15)], .035, 5, "#8f9294")
    for h in (2.05, 1.72):
        m.tube("metal_dark", [(ax, ay, za + h), (bx, by, zb + h)], .011, 4, "#4a4c4e")
    L = math.dist(a, b)
    for i in range(n):
        t = (i + .5) / n
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        z = za + (zb - za) * t + 1.72
        wd = .55 + .35 * r.random(); ht = .8 + .5 * r.random()
        col = r.choice(CLOTH)
        m.quad("fabric", (x - wd / 2, y, z), (x + wd / 2, y, z), (x + wd / 2, y, z - ht), (x - wd / 2, y, z - ht), col)
        m.quad("fabric", (x + wd / 2, y, z), (x - wd / 2, y, z), (x - wd / 2, y, z - ht), (x + wd / 2, y, z - ht), col)


def _cabin(m, x, y, rot, r):
    """Transformer cabin: grey concrete box, steel door, two vents, lip roof."""
    z = float(ground(x, y)); a = math.radians(rot)
    m.box("concrete", (x, y, z + 1.28), (2.2, 1.6, 2.35), rot, "#b7b5ac")
    m.box("concrete", (x, y, z + .06), (2.45, 1.85, .12), rot, "#9d9b93")
    m.box("concrete", (x, y, z + 2.49), (2.35, 1.75, .08), rot, "#8f8d85")
    c, s = math.cos(a), math.sin(a)
    fx, fy = x + c * .815, y + s * .815                       # front face
    m.quad("metal_dark", (fx - s * .38, fy + c * .38, z + .15), (fx + s * .38, fy - c * .38, z + .15),
           (fx + s * .38, fy - c * .38, z + 1.95), (fx - s * .38, fy + c * .38, z + 1.95), "#75736c")
    for dv in (.55, .75):                                     # vent slots beside the door
        m.quad("metal_dark", (fx - s * .75 + c * .005, fy + c * .75 + s * .005, z + 1.7 - dv),
               (fx - s * .35, fy + c * .35, z + 1.7 - dv), (fx - s * .35, fy + c * .35, z + 1.72 - dv + .12),
               (fx - s * .75, fy + c * .75, z + 1.82 - dv + .12), "#3f4244")


def build(cell, m, lod):
    if lod > 0: return
    sf = _sf(cell); r = rng(cell, "det")
    # ---- worn paths: block 43 <-> block 42 courtyards, east service side
    _path(m, [(1918, 3522), (1928, 3532), (1936, 3544), (1946, 3556)])
    _path(m, [(1950, 3524), (1952, 3540), (1948, 3554)])
    _path(m, [(1930, 3528), (1944, 3534)])
    # ---- school yard: gate to the little playground, past the recycling
    _path(m, [(1860, 3562), (1868, 3540), (1873, 3512)])
    # ---- courtyard west of бл. 43, around the 2-storey house
    _path(m, [(1886, 3506), (1894, 3515), (1903, 3526)])
    # ---- along the Охрид panel row (Охрид 45 staircases)
    _path(m, [(1887.5, 3430.5), (1900, 3431), (1911.5, 3433)])
    # ---- clothes line in the block 42/43 court, out of the lanes
    if _free(sf, 1942, 3550):
        _clothesline(m, (1939, 3549), (1947, 3553), r, 4)
    # ---- transformer cabins
    for x, y, rot in ((1958, 3528, 15), (1890, 3512, 70)):
        if _free(sf, x, y): _cabin(m, x, y, rot, r)


def place(cell):
    sf = _sf(cell)
    out = [
        # block 43 / 42 courtyard
        ("furniture/bench", 1934, 3542, 198, 1.0),
        ("furniture/bench", 1946.5, 3556.5, 20, 1.0),
        ("furniture/bin_steel", 1938.5, 3542.5, 0, 1.0),
        # west court by the house and playground
        ("furniture/bench", 1889, 3517, 250, 1.0),
        ("furniture/picnic_table", 1869, 3513, 0, 1.0),
        # school gate
        ("furniture/bench_iron", 1867, 3573, 160, 1.0),
        ("furniture/bin_steel", 1861, 3568, 0, 1.0),
        ("furniture/bike_rack", 1867, 3574, 90, 1.0),
        # Охрид row staircase landing
        ("furniture/bench", 1892.5, 3430.5, 260, 1.0),
    ]
    for name, x, y, rot, k in out:
        if not _free(sf, x, y): continue
        yield name, x, y, _z(sf, x, y), rot, k