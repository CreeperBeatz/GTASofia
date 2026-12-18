"""c07_23 - the yards of the old 4-floor blocks (Западен парк бл. 43/44, Илинден бл. 68),
the 1962 tower бл. 60 by the tram, and the metro entrance "6" by the residential street.

What the shared modules leave empty: worn dirt paths from the block entrances to the street,
a small paved square round the metro plinth, benches and bins at the entrances, clothes lines
in the back yards, a few young trees where the yard is bare.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c07_23"

# ---- sizes (m) -------------------------------------------------------------------
PATH_W = 1.4          # worn dirt path
PATH_DZ = 0.085       # stands above the grass (0.06), below the pavement (0.13)
PLAZA_DZ = 0.13       # paved square, like the pavement landing
LINE_H = 2.1          # clothes-line pole
LINE_L = 7.0          # clothes-line length

_sf = {}


def _area(cell, *keys):
    if cell not in _sf:
        _sf[cell] = surfaces(cell)
    g = [s for s in (_sf[cell].get(k) for k in keys) if s is not None and not s.is_empty]
    return shapely.union_all(g) if g else Polygon()


def _cover(cell, x, y, *keys):
    if cell not in _sf:
        _sf[cell] = surfaces(cell)
    pt = Point(x, y)
    return any(k in _sf[cell] and _sf[cell][k].contains(pt) for k in keys)


def _path(m, cell, pts, allow, width=PATH_W, mat="soil", dz=PATH_DZ, tint=None):
    """A worn path along pts, clipped to the allowed surfaces so it never crosses a road."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=1).intersection(allow)
    if g.is_empty or g.area < 4:
        return
    m.drape(mat, g, dz, 2.0, tint)


def _pole(m, x, y, h, r=0.025, mat="metal_dark"):
    z = ground(x, y)
    m.tube(mat, [(x, y, z), (x, y, z + h)], r, 5, caps=True)


def _clothesline(m, cell, x, y, ang, L=LINE_L):
    """Two steel poles with three sagging wires - the back-yard lines of the old blocks.
    Skipped whole if a pole would land on a building or in a traffic lane."""
    bld = _area(cell, "building")
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    for s in (-1, 1):
        px, py = x + ux * L / 2 * s, y + uy * L / 2 * s
        if bld.contains(Point(px, py)) or RO.in_lane(px, py, 0.3):
            return
    z0 = ground(x, y)
    for s in (-1, 1):
        px, py = x + ux * L / 2 * s, y + uy * L / 2 * s
        _pole(m, px, py, LINE_H - ground(px, py) + z0)
    for h in (1.5, 1.75, 2.0):
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px, py = x + ux * L * (t - .5), y + uy * L * (t - .5)
            pts.append((px, py, ground(px, py) + h - 0.14 * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, 0.006, 4, caps=False)


def _plaza(m, cell, cx, cy, w, h, hole, allow):
    """Paved square round the metro plinth (hole = the plinth footprint, kept clear)."""
    g = sbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    if hole is not None:
        g = g.difference(hole)
    g = g.intersection(allow)
    if g.is_empty or g.area < 4:
        return
    m.drape("paving_slab", g, PLAZA_DZ, 2.0)


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "details")
    soft = _area(cell, "grass", "yard")                    # what a footpath may cross
    all_ok = _area(cell, "grass", "yard", "pavement", "path_paved")

    # ---- worn paths people actually take ------------------------------------------------
    # blk 44 entrance (north end) to the residential street
    _path(m, cell, [(-365.5, 3099.0), (-363.0, 3104.0), (-361.0, 3108.5), (-359.0, 3112.0)], soft)
    # blk 44 west long side: doors to the yard between 43 and 44
    _path(m, cell, [(-368.5, 3095.0), (-366.0, 3080.0), (-362.0, 3062.0), (-356.0, 3050.0)], soft)
    # blk 43 to the service road south of it
    _path(m, cell, [(-338.0, 3010.0), (-334.0, 3006.0), (-326.0, 3003.0)], soft)
    # blk 60 / retail: from the metro plinth round to the residential street
    _path(m, cell, [(-350.0, 3131.0), (-356.0, 3128.0), (-362.0, 3126.0), (-368.0, 3124.0)], soft)
    # blk 68 entrance to the service road
    _path(m, cell, [(-227.0, 3043.0), (-226.0, 3050.0), (-224.0, 3058.0)], soft)
    # from the metro entrance to the tram stop to the west
    _path(m, cell, [(-347.0, 3128.0), (-353.0, 3126.5), (-360.0, 3127.0), (-366.0, 3127.5)], soft)

    # ---- paved square round the metro entrance "6" ---------------------------------------
    _plaza(m, cell, -347.0, 3131.0, 10.0, 8.0, sbox(-349.4, 3128.6, -344.6, 3133.4), all_ok)

    # ---- clothes lines in the back yards of the 4-floor blocks ----------------------------
    for x, y, ang in [(-360.0, 3043.0, 15), (-354.0, 3036.0, -75), (-347.5, 3048.0, 15),
                      (-334.0, 3052.0, 100), (-330.0, 3010.0, 15)]:
        if _cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0):
            _clothesline(m, cell, x, y, ang + r.uniform(-8, 8), L=r.uniform(5.5, 8.0))

    # ---- low concrete kerb round two bare yard patches (tyres/low wire gardens) ------------
    for x, y in [(-352.0, 3040.0), (-345.0, 3055.0)]:
        if not (_cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0)):
            continue
        w, h = r.uniform(5, 7), r.uniform(3.5, 5)
        a = r.uniform(-20, 20)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        bld = _area(cell, "building")
        ring = [(x + ca * u * w / 2 - sa * v * h / 2, y + sa * u * w / 2 + ca * v * h / 2)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if any(bld.contains(Point(*p)) or RO.in_lane(p[0], p[1], 0.3) for p in ring):
            continue
        prof = [(-0.06, -0.1), (0.06, -0.1), (0.06, 0.35), (-0.06, 0.35), (-0.06, -0.1)]
        m.sweep("concrete", prof, ring + ring[:1], closed=True, z=ground, color="#b3ab99")


def place(cell):
    r = rng(cell, "props")
    bld = _area(cell, "building")
    ok = lambda x, y: ((not bld.contains(Point(x, y)))
                       and _cover(cell, x, y, "grass", "yard", "pavement", "path_paved")
                       and not RO.in_lane(x, y, 1.0))

    def bench(x, y, rot):
        if not ok(x, y):
            return
        z = ground(x, y) + (0.13 if _cover(cell, x, y, "pavement") else 0.06)
        yield "furniture/bench_iron" if r.random() < .6 else "furniture/bench", x, y, z, rot + r.uniform(-5, 5), 1.0

    def bin(x, y):
        if not ok(x, y):
            return
        z = ground(x, y) + (0.13 if _cover(cell, x, y, "pavement") else 0.06)
        yield "furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0

    # benches at the tower entrance and the metro plinth, facing the street
    yield from bench(-390.0, 3124.0, 250)
    yield from bench(-386.0, 3124.5, 255)
    yield from bin(-388.0, 3123.0)
    yield from bench(-343.5, 3133.5, 200)
    yield from bin(-350.5, 3128.5)
    # blk 44 entrance
    yield from bench(-363.5, 3100.5, 160)
    yield from bin(-360.5, 3101.0)
    # blk 43 / 68 yards
    yield from bench(-336.5, 3046.5, 20)
    yield from bench(-224.5, 3044.0, 80)
    yield from bin(-222.5, 3046.0)
    # young trees in the bare yards (D.points has none here)
    for x, y, n, s in [(-356.0, 3055.0, "trees/maple", .55), (-349.0, 3043.0, "trees/fruit", .8),
                       (-333.0, 3042.0, "trees/maple", .5), (-352.0, 3010.0, "trees/fruit", .75),
                       (-372.0, 3024.0, "trees/maple", .5), (-380.0, 3038.0, "trees/fruit", .65),
                       (-222.0, 3052.0, "trees/lime", .5)]:
        if ok(x, y):
            yield n, x, y, ground(x, y) + 0.06, r.uniform(0, 360), s