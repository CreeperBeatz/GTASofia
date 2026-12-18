"""c40_-1: Mladost 1 north-west corner: towers 98Б/98В, the 200 m slab 81,
the school yard of 8 СУ „Васил Левски“ and its park with the wood belt.
Own details: worn dirt desire-lines across the grass, two playgrounds with sand,
benches and bins, a clothes line in the tower courtyard, tables by the restaurant."""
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
    """a worn dirt desire-line, draped just above the grass"""
    g = LineString(pts).buffer(w / 2., cap_style=1, join_style=1)
    m.drape("soil", g, dz, step)


def _sand(m, x, y, rad, step=3):
    m.drape("sand", Point(x, y).buffer(rad, 14), .09, step)


_CLOTH_COLS = ("#d8d4c8", "#9db0bc", "#b0644a", "#8a9a7a", "#c9b98a", "#b7a8a0")


def _clothes(m, x, y, rot, r):
    """two posts, a wire and a few cloths, in the courtyard; cloths differ in
    width, length and swing so they never read as billboards"""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    L = 6.0
    z0 = ground(x, y) + .06
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.tube("metal_dark", [(px, py, z0), (px, py, z0 + 1.8)], .03, 5)
    z = z0 + 1.75
    m.tube("metal_dark", [(x - ca * L / 2, y - sa * L / 2, z), (x + ca * L / 2, y + sa * L / 2, z)], .012, 4)
    n = r.randint(3, 4)
    for i in range(n):
        t = (i + .5) / n + r.uniform(-.05, .05)
        cx, cy = x + ca * L * (t - .5), y + sa * L * (t - .5)
        w, h = r.uniform(.75, 1.25), r.uniform(.6, 1.0)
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
    # desire lines: towers -> school yard / park, through the wood
    _path(m, [(6272, -1795), (6252, -1776), (6234, -1753), (6222, -1731)], 1.3, step=step)
    _path(m, [(6292, -1752), (6268, -1742), (6244, -1726), (6234, -1712), (6214, -1702)], 1.2, step=step)
    _path(m, [(6289, -1706), (6268, -1700), (6250, -1700)], 1.0, step=step)
    _path(m, [(6361, -1620), (6352, -1626), (6344, -1630)], 0.9, step=step)
    # sand under every mapped playground of the cell
    for p in D.points.get("playground", []):
        if p.get("cell") == cell and _ok(sf, p["x"], p["y"]):
            _sand(m, p["x"], p["y"], 4.2, step=step)
    if lod == 0 and _ok(sf, 6258, -1782):
        _clothes(m, 6258, -1782, 20, rng(cell, "cloth"))


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a8")
    # playground sets on the mapped points
    for p in D.points.get("playground", []):
        if p.get("cell") != cell or not _ok(sf, p["x"], p["y"]):
            continue
        x, y = p["x"], p["y"]
        z = ground(x, y) + .09
        items = ["swing", "slide", "spring_rider"] if (x, y) != (6361, -1618) else ["swing", "slide"]
        for i, nm in enumerate(items):
            a = r.uniform(0, 360)
            yield "furniture/" + nm, x + math.cos(math.radians(a)) * 1.2, y + math.sin(math.radians(a)) * 1.2, z, a, 1.0
        yield "furniture/bin_steel", x + 3.4, y + 1.2, _z(sf, x + 3.4, y + 1.2), 0, 1.0
    # benches: one in the wood by the desire-line, one by the sculpture, one in the park
    for (x, y, rot) in [(6240, -1748, 300), (6238, -1716, 250), (6262, -1730, 200), (6352, -1628, 90)]:
        if _ok(sf, x, y):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0
    # restaurant terrace tables on the grass south of the pavilion
    for (x, y) in [(6302, -1614), (6296, -1615)]:
        if _ok(sf, x, y):
            yield "furniture/picnic_table", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0