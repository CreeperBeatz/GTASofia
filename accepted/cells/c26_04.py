"""Courtyards of the Кораб планина / Бабуна планина / Бигла quarter (c26_04).

What the generic ground leaves empty, filled with what a resident knows:
worn dirt paths cut by feet between the 1960s-70s blocks and their stair doors,
benches and bins in the courtyards and at the school yard, a sand pit with play
equipment by the kindergarten, clothes lines strung between poles in the yards,
one small garden fenced with a low wire fence, and a paved landing at the school
gate. Everything stands on ground(x, y); nothing in traffic lanes, nothing in a
building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.25         # worn dirt path, a little wider than one step pair
PATH_DZ = 0.075       # ... a couple of cm above the grass/yard drape, no flicker
PAVE_DZ = 0.14        # paving slabs laid over the ground
SAND_DZ = 0.07
POLE_H = 2.1          # clothes-line poles
RAIL_H = 0.55         # wire fence rails
_POST_STEP = 2.4      # fence post spacing

# dz above ground(x, y) per surface class, as props/furniture.py uses it
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
            return k
    return None


def _path(m, pts, w=PATH_W, mat="soil", color="#b7a88b", dz=PATH_DZ, step=2):
    """A worn path: soft dirt strip, edges eaten into the grass."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step, color)


def _pad(m, x, y, r, mat="paving", dz=PAVE_DZ, color=None, step=2, keepout=None):
    g = Point(x, y).buffer(r, 16)
    if keepout is not None:
        g = g.difference(keepout)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, color)


def _clothesline(m, a, b, z):
    """Two poles and two sagging lines, as in every yard of the quarter."""
    for p in (a, b):
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + POLE_H)], .04, 6)
    for h in (POLE_H - .12, POLE_H - .55):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                z + h - .12 * math.sin(math.pi * t)) for t in (0, .2, .4, .6, .8, 1)]
        m.tube("plastic", pts, .008, 4)


def _fence(m, ring, z):
    """Low wire fence: steel posts and two rails around a small garden."""
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        k = max(1, int(L / _POST_STEP))
        for j in range(k + 1):
            t = j / k
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.tube("metal_dark", [(x, y, z), (x, y, z + RAIL_H + .25)], .025, 5)
        for h in (RAIL_H, RAIL_H * .5):
            m.tube("metal", [(p[0], p[1], z + h), (q[0], q[1], z + h)], .008, 4)


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    step = 2 if lod == 0 else 6
    z = lambda x, y: float(ground(x, y))

    # ---- school yard (Бигла 52): paved landing at the gate, worn path on
    _pad(m, 3416, -764.8, 2.7, step=step)
    _path(m, [(3416, -763), (3418, -757), (3420, -751)], step=step)

    # ---- kindergarten yard: sand pit under the play equipment
    _pad(m, 3462.5, -630.5, 4.2, mat="sand", dz=SAND_DZ, step=step)

    # ---- worn paths people actually take, between the 60s-70s blocks
    _path(m, [(3415, -648), (3412, -638), (3410.5, -628), (3411, -618)], step=step)
    _path(m, [(3485, -679), (3481.5, -675), (3479, -671)], step=step)
    _path(m, [(3550, -645), (3543, -643), (3536, -641)], step=step)
    _path(m, [(3484, -672), (3487, -666)], step=step)

    if lod == 0:
        # ---- clothes lines in the two biggest courtyards
        _clothesline(m, (3410, -644), (3414.5, -645), z(3412, -644.5))
        _clothesline(m, (3478.5, -677), (3483, -678), z(3480.5, -677.5))
        # ---- one small fenced garden between the houses south of Бабуна 3
        g = [(3469.5, -695.5), (3474.5, -695.5), (3474.5, -691.5), (3469.5, -691.5)]
        m.drape("soil", Polygon(g), .05, 2, "#8f8268")
        _fence(m, g, z(3472, -693.5))


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    r = rng(cell, "courtyards")

    # ---- benches at the school gate and in the courtyards
    for x, y, rot in ((3416.5, -765.0, 90), (3421.0, -765.0, 90), (3425.5, -765.5, 90),
                      (3415.0, -647.5, 0), (3482.0, -674.5, 210), (3549.0, -644.5, 10),
                      (3473.0, -692.5, 180)):
        yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    # ---- bins by the doors and at the kindergarten
    yield "furniture/bin_steel", 3417.0, -646.0, z(3417, -646), 30, 1.0
    yield "furniture/bin_stone", 3484.5, -676.5, z(3484.5, -676.5), 0, 1.0
    yield "furniture/bin_steel", 3468.0, -630.0, z(3468, -630), 0, 1.0
    # ---- play equipment on the sand
    yield "furniture/swing", 3461.5, -631.5, z(3461.5, -631.5), 20, 1.0
    yield "furniture/slide", 3465.0, -630.0, z(3465, -630), 200, 1.0
    yield "furniture/spring_rider", 3463.5, -632.5, z(3463.5, -632.5), 140, 1.0
    # ---- bikes at the school
    yield "furniture/bike_rack", 3422.5, -766.0, z(3422.5, -766), 90, 1.0
    # ---- shrubs in the fenced garden and by the paths
    for x, y in ((3471.0, -694.0), (3473.5, -694.0), (3472.0, -692.0)):
        yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)