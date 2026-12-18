"""c40_-2: Mladost 1 south of the towers: 15-floor tower 93, the 127 m slab 94,
98А, the chevron block 104 with shops, the Billa/Pepco box, and the small blocks
of Въртопо street. Own details: worn paths from Въртопо to the big grass and the
playground, flower beds by 104, benches and a picnic table."""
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


def _bed(m, x, y, w, h, rot, step=3):
    """a small flower bed: soil drape, a planted (slightly shaded) inset and a low kerb ring"""
    from shapely.geometry import Polygon
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ring]
    zg = ground(x, y)
    m.drape("soil", Polygon(pts), .1, step)
    m.drape("grass", Polygon([(x + u * .82 * ca - v * .82 * sa, y + u * .82 * sa + v * .82 * ca) for u, v in ring]), .15, step, color="#c2c8b4")
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        m.quad("kerb", (p[0], p[1], zg + .02), (q[0], q[1], zg + .02),
               (q[0], q[1], zg + .17), (p[0], p[1], zg + .17), color="#b8b4ac")


def build(cell, m, lod):
    sf = surfaces(cell)
    step = 3 if lod == 0 else 7
    # Въртопо pavement -> across the big grass -> playground
    _path(m, [(6350, -1973), (6330, -1970), (6305, -1968), (6280, -1966), (6262, -1966)], 1.2, step=step)
    # from tower 93 down to that path
    _path(m, [(6322, -1946), (6316, -1956), (6308, -1963)], 1.0, step=step)
    # playground -> north, towards the yard of 94
    _path(m, [(6257, -1962), (6250, -1950), (6246, -1940)], 1.0, step=step)
    for p in D.points.get("playground", []):
        if p.get("cell") == cell and _ok(sf, p["x"], p["y"]):
            _sand(m, p["x"], p["y"], 4.0, step=step)
    # flower beds on the open grass by 104 (the mapped trees at 6358..6366 shade
    # the old spots and hide the beds from above and from the street)
    if _ok(sf, 6349, -1870) and _ok(sf, 6344, -1873):
        _bed(m, 6349, -1870, 3.2, 1.4, 12, step=step)
        _bed(m, 6344, -1873, 2.4, 1.2, 12, step=step)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a8")
    for p in D.points.get("playground", []):
        if p.get("cell") != cell or not _ok(sf, p["x"], p["y"]):
            continue
        x, y = p["x"], p["y"]
        z = ground(x, y) + .09
        for i, nm in enumerate(["swing", "slide", "seesaw", "spring_rider"]):
            a = r.uniform(0, 360)
            yield "furniture/" + nm, x + math.cos(math.radians(a)) * 1.3, y + math.sin(math.radians(a)) * 1.3, z, a, 1.0
        yield "furniture/bin_steel", x + 3.6, y + 1.0, _z(sf, x + 3.6, y + 1.0), 0, 1.0
    for (x, y, rot) in [(6322, -1948, 20), (6303, -1972, 260), (6356, -1862, 350)]:
        if _ok(sf, x, y):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0
    if _ok(sf, 6300, -1974):
        yield "furniture/picnic_table", 6300, -1974, _z(sf, 6300, -1974), r.uniform(0, 180), 1.0
    # shrubs inside the two flower beds by 104
    for (bx, by, bw) in [(6349, -1870, 3.2), (6344, -1873, 2.4)]:
        for u in (-.28, 0, .28):
            x = bx + u * bw
            yield "trees/shrub", x, by, ground(x, by) + .15, r.uniform(0, 360), r.uniform(.55, .85)