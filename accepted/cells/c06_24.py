"""c06_24 - the park edge of Запад-парк: the 1953 brick blocks 62/70 on Царица Йоанна,
the metro entrance "2" ж.к. Гевгелийски under the tram, the wood with its gravel walks,
and the two 16-floor Гевгелийски towers at the north.

What the shared modules leave empty: worn dirt links between the two metro entrances and
from them into the wood, a bench or bin at each entrance and by the tower stair, clothes
lines in the back yards of бл. 70, a few young trees where the yards are bare.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import ground, rng, surfaces
from ks import roads as RO

CELL = "c06_24"

# ---- sizes (m) -------------------------------------------------------------------
PATH_W = 1.6          # worn dirt / gravel path through the park
PATH_DZ = 0.085       # stands above the grass (0.06), below the pavement (0.13)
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


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "details")
    soft = _area(cell, "grass", "yard", "wood")             # what a footpath may cross

    # ---- worn paths people actually take ------------------------------------------------
    # from the metro entrance "2" north into the wood, joining its gravel walk
    _path(m, cell, [(-472.5, 3272.0), (-471.0, 3279.0), (-468.0, 3286.0), (-463.0, 3293.0)], soft)
    # diagonal across the lawn between the two metro entrances
    _path(m, cell, [(-467.0, 3266.0), (-458.0, 3261.0), (-449.0, 3256.0), (-443.0, 3252.0)], soft)
    # from entrance 2 north through the wood toward the cross street
    _path(m, cell, [(-440.0, 3252.0), (-434.0, 3266.0), (-430.0, 3280.0), (-434.0, 3296.0), (-440.0, 3312.0)], soft)
    # from entrance 2 round to the pavement east of it
    _path(m, cell, [(-438.0, 3248.0), (-430.0, 3242.0), (-422.0, 3236.0)], soft)
    # бл. 70 north door into its back yard and on to the parking
    _path(m, cell, [(-583.0, 3236.0), (-578.0, 3243.0), (-572.0, 3250.0), (-566.0, 3256.0)], soft)
    # бл. 62 north side into the yard between it and the metro
    _path(m, cell, [(-512.0, 3215.0), (-503.0, 3219.0), (-494.0, 3223.0)], soft)
    # tower 11 stair: from the park walk to its door
    _path(m, cell, [(-437.0, 3360.0), (-431.0, 3364.0), (-425.0, 3368.0)], soft)

    # ---- clothes lines in the back yards of the 1953 blocks ------------------------------
    for x, y, ang in [(-586.0, 3242.0, 10), (-572.0, 3247.0, -80), (-556.0, 3238.0, 15),
                      (-592.0, 3230.0, -80), (-470.0, 3216.0, 20)]:
        if _cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0):
            _clothesline(m, cell, x, y, ang + r.uniform(-8, 8), L=r.uniform(5.5, 8.0))

    # ---- low concrete kerb round a bare yard patch (small guarded garden) ------------------
    for x, y in [(-527.0, 3216.0), (-420.0, 3372.0)]:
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

    # metro entrance "2": bench and bin by the plinth, facing the tram
    yield from bench(-474.5, 3262.0, 200)
    yield from bin(-469.5, 3262.5)
    yield from bench(-443.5, 3247.0, 160)
    yield from bin(-438.5, 3246.5)
    # park walk: two benches where the walk bends, with a bin
    yield from bench(-466.0, 3298.0, 320)
    yield from bench(-444.0, 3338.0, 110)
    yield from bin(-446.5, 3341.0)
    # tower 11 stair
    yield from bench(-423.0, 3366.0, 200)
    yield from bin(-420.0, 3368.0)
    # yards of the 1953 blocks
    yield from bench(-514.0, 3217.0, 80)
    yield from bin(-510.0, 3218.0)
    yield from bench(-577.0, 3238.0, 20)
    # young trees where the yards are bare (the park itself is already planted)
    for x, y, n, s in [(-560.0, 3244.0, "trees/maple", .5), (-548.0, 3228.0, "trees/fruit", .7),
                       (-497.0, 3210.0, "trees/lime", .5), (-460.0, 3218.0, "trees/maple", .55),
                       (-424.0, 3378.0, "trees/fruit", .6), (-478.0, 3225.0, "trees/lime", .5)]:
        if ok(x, y):
            yield n, x, y, ground(x, y) + 0.06, r.uniform(0, 360), s