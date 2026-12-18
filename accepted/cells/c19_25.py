"""c19_25: Опълченска / Клокотница / Кавала. The church of Св. ап. Андрей Първозваний
with its little park, the tower and Клокотница block courts with clothes lines,
worn paths, transformer cabins, shrubs and fruit trees in the old-house gardens."""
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
    for k in ("path_paved", "pavement", "cycleway", "steps"):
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


def _lowfence(m, pts):
    """Low two-rail wire fence along a polyline: posts every 2 m, two rails."""
    P = [np.asarray(p, float) for p in pts]
    for p in P:
        z = float(ground(*p))
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + 1.0)], .035, 5, "#84868a")
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; L = math.dist(a, b); n = max(1, round(L / 2.0))
        for k in range(n + 1):
            t = k / n; q = a + (b - a) * t; z = float(ground(*q))
            m.tube("metal", [(q[0], q[1], z), (q[0], q[1], z + 1.0)], .035, 5, "#84868a")
        for h in (.4, .85):
            za, zb = float(ground(*a)) + h, float(ground(*b)) + h
            m.tube("metal_dark", [(a[0], a[1], za), (b[0], b[1], zb)], .012, 4, "#5c5e60")


def build(cell, m, lod):
    if lod > 0: return
    sf = _sf(cell); r = rng(cell, "det")
    # ---- church park: a couple of worn walks through the trees, east of the church
    _path(m, [(2090, 3582), (2104, 3578), (2118, 3574), (2130, 3568)])
    _path(m, [(2094, 3560), (2108, 3556), (2122, 3558), (2134, 3562)])
    # ---- Клокотница 48-50 / бл. 50 court (north of the 8-storey block)
    _path(m, [(2090, 3519), (2098, 3518), (2107.5, 3520)])
    # ---- blk 42А court, west of Клокотница
    _path(m, [(2030, 3512), (2036, 3518)])
    # ---- old-house gardens on Кавала: a low fence along the plot gap
    _lowfence(m, [(2148, 3515), (2144, 3517), (2140, 3519)])
    # ---- clothes lines in the block courts
    if _free(sf, 2033, 3515):
        _clothesline(m, (2030, 3512), (2036, 3518), r, 3)
    if _free(sf, 2095, 3519):
        _clothesline(m, (2091, 3519), (2099, 3519), r, 4)
    # ---- transformer cabins
    for x, y, rot in ((2121, 3551, 40), (2047, 3466, 100), (2166, 3488, 170)):
        if _free(sf, x, y): _cabin(m, x, y, rot)


def place(cell):
    sf = _sf(cell)
    out = [
        # church park benches under the trees
        ("furniture/bench", 2093, 3580, 250, 1.0),
        ("furniture/bench", 2124, 3572, 300, 1.0),
        ("furniture/bench", 2133, 3561, 340, 1.0),
        ("furniture/bin_steel", 2107.5, 3575, 0, 1.0),
        # shrubs around the church court
        ("trees/shrub", 2096, 3577, 0, 1.0),
        ("trees/shrub", 2117, 3581, 0, 1.0),
        ("trees/shrub", 2130, 3575, 0, 1.0),
        # tower 102 court
        ("furniture/bench", 2066, 3472, 220, 1.0),
        ("furniture/bin_steel", 2063.5, 3471, 0, 1.0),
        # Клокотница courts
        ("furniture/bench", 2107.5, 3520, 200, 1.0),
        # Кавала garden: fruit trees the residents planted
        ("trees/fruit", 2147, 3514, 0, 1.0),
        ("trees/fruit", 2138, 3520, 0, 1.0),
    ]
    for name, x, y, rot, k in out:
        if not _free(sf, x, y): continue
        yield name, x, y, _z(sf, x, y), rot, k