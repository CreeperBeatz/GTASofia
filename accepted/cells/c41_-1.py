"""c41_-1: east of the towers: blocks 80/83/84 with their courtyard, the Въртопо
street houses (2005) at the edge of the big wood belt, garages and a car park.
Own details: a worn path into the wood with a bench at its mouth, a small
play corner in the 83/84 courtyard with a clothes line, shrubs along the house
gardens."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}
_ORDER = ("pavement", "path_paved", "carriageway", "parking", "yard", "grass", "wood",
          "path_unpaved", "flowerbed", "playground", "building", "cut", "tram_bed", "water")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    return ""


def _z(sf, x, y):
    return ground(x, y) + _DZ.get(_cls(sf, x, y), .06)


def _ok(sf, x, y):
    k = _cls(sf, x, y)
    return k not in ("building", "cut", "carriageway", "water", "tram_bed") and not R.in_lane(x, y, .3)


def _path(m, pts, w, dz=.085, step=3):
    g = LineString(pts).buffer(w / 2., cap_style=1, join_style=1)
    m.drape("soil", g, dz, step)


def _sand(m, x, y, rad, step=3):
    m.drape("sand", Point(x, y).buffer(rad, 14), .09, step)


_CLOTH_COLS = ("#d8d4c8", "#9db0bc", "#b0644a", "#8a9a7a", "#c9b98a", "#b7a8a0")


def _clothes(m, x, y, rot, r):
    """two posts, a wire and a few cloths; cloths differ in width, length and
    swing so they never read as billboards"""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    L = 5.5
    z0 = ground(x, y) + .06
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.tube("metal_dark", [(px, py, z0), (px, py, z0 + 1.8)], .03, 5)
    z = z0 + 1.75
    m.tube("metal_dark", [(x - ca * L / 2, y - sa * L / 2, z), (x + ca * L / 2, y + sa * L / 2, z)], .012, 4)
    n = r.randint(2, 3)
    for i in range(n):
        t = (i + .5) / n + r.uniform(-.06, .06)
        cx, cy = x + ca * L * (t - .5), y + sa * L * (t - .5)
        w, h = r.uniform(.7, 1.15), r.uniform(.55, .9)
        s1, s2 = r.uniform(-.16, .16), r.uniform(-.16, .16)
        m.quad("fabric",
               (cx - .5 * w * ca, cy - .5 * w * sa, z - .03),
               (cx + .5 * w * ca, cy + .5 * w * sa, z - .03),
               (cx + .42 * w * ca - s2 * sa, cy + .42 * w * sa + s2 * ca, z - h),
               (cx - .42 * w * ca - s1 * sa, cy - .42 * w * sa + s1 * ca, z - h),
               color=_CLOTH_COLS[r.randint(0, len(_CLOTH_COLS) - 1)])


def build(cell, m, lod):
    sf = surfaces(cell)
    step = 3 if lod == 0 else 7
    # worn path from the Въртопо pavement down into the wood belt
    _path(m, [(6522, -1760), (6534, -1757), (6548, -1752), (6562, -1747), (6576, -1743)], 1.2, step=step)
    # play corner in the courtyard of 83/84
    if _ok(sf, 6478, -1690):
        _sand(m, 6478, -1690, 3.4, step=step)
    if lod == 0 and _ok(sf, 6470, -1672):
        _clothes(m, 6470, -1672, 65, rng(cell, "cloth"))


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a8")
    # play corner: swing + slide in the 83/84 courtyard
    if _ok(sf, 6478, -1690):
        yield "furniture/swing", 6476.5, -1690, ground(6476.5, -1690) + .09, 20, 1.0
        yield "furniture/slide", 6480, -1688.5, ground(6480, -1688.5) + .09, 200, 1.0
    # benches: wood mouth, courtyard, car park
    for (x, y, rot, nm) in [(6524, -1758, 100, "furniture/bench"), (6470, -1676, 300, "furniture/bench_iron"),
                            (6436, -1666, 90, "furniture/bench_iron")]:
        if _ok(sf, x, y):
            yield nm, x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0
    # bin at the wood mouth
    if _ok(sf, 6527, -1761):
        yield "furniture/bin_steel", 6527, -1761, _z(sf, 6527, -1761), 0, 1.0
    # shrubs in the house gardens at the wood edge
    for (x, y) in [(6520, -1766), (6524, -1768), (6560, -1795), (6556, -1714), (6553, -1712)]:
        if _ok(sf, x, y):
            yield "trees/shrub", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(.8, 1.3)