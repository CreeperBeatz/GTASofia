"""c18_26: the tall blocks бл. 39 / 40В / 41Б of ЖК Банишора and the small shops on
бул. Ген. Столетов / Иван Тургенев. Worn paths through the tower courts, a clothes
line, transformer cabin, benches and bins where the map data has none."""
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
    p = Point(x, y); z = float(ground(x, y))
    for k in ("path_paved", "path_paved", "pavement", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and g.covers(p): return z + _DZ[k]
    for k, v in _DZ.items():
        if k in ("path_paved", "pavement", "cycleway", "steps"): continue
        g = sf.get(k)
        if g is not None and g.covers(p): return z + v
    return z


def _free(sf, x, y):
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
    ax, ay = a; bx, by = b
    za, zb = float(ground(ax, ay)), float(ground(bx, by))
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 2.15)], .035, 5, "#8f9294")
    for h in (2.05, 1.72):
        m.tube("metal_dark", [(ax, ay, za + h), (bx, by, zb + h)], .011, 4, "#4a4c4e")
    for i in range(n):
        t = (i + .5) / n
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        z = za + (zb - za) * t + 1.72
        wd = .55 + .35 * r.random(); ht = .8 + .5 * r.random()
        col = r.choice(CLOTH)
        m.quad("fabric", (x - wd / 2, y, z), (x + wd / 2, y, z), (x + wd / 2, y, z - ht), (x - wd / 2, y, z - ht), col)
        m.quad("fabric", (x + wd / 2, y, z), (x - wd / 2, y, z), (x - wd / 2, y, z - ht), (x + wd / 2, y, z - ht), col)


def _cabin(m, x, y, rot):
    z = float(ground(x, y)); a = math.radians(rot)
    m.box("concrete", (x, y, z + 1.28), (2.2, 1.6, 2.35), rot, "#b7b5ac")
    m.box("concrete", (x, y, z + .06), (2.45, 1.85, .12), rot, "#9d9b93")
    m.box("concrete", (x, y, z + 2.49), (2.35, 1.75, .08), rot, "#8f8d85")
    c, s = math.cos(a), math.sin(a)
    fx, fy = x + c * .815, y + s * .815
    m.quad("metal_dark", (fx - s * .38, fy + c * .38, z + .15), (fx + s * .38, fy - c * .38, z + .15),
           (fx + s * .38, fy - c * .38, z + 1.95), (fx - s * .38, fy + c * .38, z + 1.95), "#75736c")
    for dv in (.55, .75):
        m.quad("metal_dark", (fx - s * .75, fy + c * .75, z + 1.7 - dv),
               (fx - s * .35, fy + c * .35, z + 1.7 - dv), (fx - s * .35, fy + c * .35, z + 1.82 - dv),
               (fx - s * .75, fy + c * .75, z + 1.82 - dv), "#3f4244")


def build(cell, m, lod):
    if lod > 0: return
    sf = _sf(cell); r = rng(cell, "det")
    # ---- tower court 41Б -> 40В -> 39: worn walks between the entrances and the parking
    _path(m, [(1943.5, 3661), (1950, 3672)])
    _path(m, [(1962, 3730), (1964, 3736), (1968, 3740)])
    _path(m, [(1980, 3748), (1986, 3760), (1990, 3772)])
    # ---- court of бл. 40Б (6fl) at the north edge
    _path(m, [(1995.5, 3613), (2000, 3620)])
    # ---- shops row: worn shortcut between the stops on бул. Ген. Столетов
    _path(m, [(1904, 3780), (1912, 3776)])
    # ---- clothes line in the 41Б court
    if _free(sf, 1953, 3686):
        _clothesline(m, (1948.5, 3685.5), (1957, 3686), r, 4)
    # ---- transformer cabins by the tower court parking
    for x, y, rot in ((1944, 3756, 80), (1970, 3647, 0)):
        if _free(sf, x, y): _cabin(m, x, y, rot)


def place(cell):
    sf = _sf(cell)
    out = [
        # tower courts
        ("furniture/bench", 1959, 3681, 250, 1.0),
        ("furniture/bench", 1970, 3730, 200, 1.0),
        ("furniture/bench_iron", 1974, 3740, 160, 1.0),
        ("furniture/bin_steel", 1962, 3692, 0, 1.0),
        ("furniture/bin_steel", 1974.5, 3741, 0, 1.0),
        # shop row on Столетов / Тургенев
        ("furniture/bench", 1908, 3780, 350, 1.0),
        ("furniture/bin_steel", 1902, 3782, 0, 1.0),
        ("furniture/bike_rack", 1924, 3773, 90, 1.0),
        # near the playground of 40В
        ("furniture/picnic_table", 1988, 3697, 0, 1.0),
    ]
    for name, x, y, rot, k in out:
        if not _free(sf, x, y): continue
        yield name, x, y, _z(sf, x, y), rot, k