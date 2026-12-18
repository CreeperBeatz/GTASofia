"""c-11_14 — the north end of бул. Президент Линкълн: a row of low shop-houses on
the pavement, the ЕЛ-ТЕСТ office, garages and warehouses, and a big bare
construction site with two half-built halls.

This file adds what the modules leave bare: a dirt shoulder path along the shop
row, a wheel-rut track into the construction site, and the site's own clutter —
skip, gravel and paver piles, a pipe stack and a store cabin. Nothing stands in
a traffic lane; everything drapes on ground().
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, cells stand alone)
_KEYS = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement",
         "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed", "wood",
         "grass", "bare", "industrial", "yard")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
       "wood": .06, "parking": .0, "carriageway": .0, "industrial": .0, "bare": .0, "playground": .06}

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _KEYS:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None

def _worn(m, pts, width=1.4, dz=.09, color="#e2d8c4"):
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    m.ribbon("gravel", out, width, lambda xs, ys: ground(xs, ys) + dz, color)

def _apron(m, x, y, r=1.3, dz=.09, color="#e2d8c4"):
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in
            [2 * math.pi * k / 10 for k in range(10)]]
    m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + dz, color=color)

def _mound(m, x, y, r, h, color):
    """low gravel / rubble heap"""
    m.revolve("gravel", [(0.0, 0.0), (r, .04), (r * .62, h * .55), (r * .18, h), (0.0, h * .95)],
              (x, y, float(ground(x, y))), sides=10, color=color)

def _skip(m, x, y, rot):
    """open steel skip on the ground"""
    z = float(ground(x, y))
    m.box("metal_dark", (x, y, z + .45), (2.6, 1.6, .9), rot=rot, color="#5d6a70")
    m.box("metal_dark", (x, y, z + .92), (2.7, 1.7, .08), rot=rot, color="#48525a", bottom=False)

def _cabin(m, x, y, rot):
    """site store cabin: faded grey box, door and one window, flat roof lip"""
    z = float(ground(x, y))
    a = math.radians(rot)
    m.box("metal", (x, y, z + 1.35), (3.6, 2.4, 2.7), rot=rot, color="#8d9494")
    m.box("metal_dark", (x, y, z + 2.74), (3.9, 2.7, .12), rot=rot, color="#4c5254")
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    fx, fy = x + dx * 1.81, y + dy * 1.81                      # front face, 1 cm off the wall
    m.quad("door", (fx - ny * .45, fy + nx * .45, z), (fx + ny * .45, fy - nx * .45, z),
           (fx + ny * .45, fy - nx * .45, z + 2.0), (fx - ny * .45, fy + nx * .45, z + 2.0),
           color="#5a6a72")
    wx, wy = x + dx * 1.81 - nx * 1.1, y + dy * 1.81 - ny * 1.1
    m.quad("glass", (wx - ny * .35, wy + nx * .35, z + 1.2), (wx + ny * .35, wy - nx * .35, z + 1.2),
           (wx + ny * .35, wy - nx * .35, z + 1.9), (wx - ny * .35, wy + nx * .35, z + 1.9),
           color="#8fa3ad")

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(cell, "c11_14")
    fine = (lod == 0)
    # dirt shoulder along the shop row, on the bare/grass strip beside the pavement
    _worn(m, [(-3862.0, 1230.0), (-3854, 1238), (-3848, 1244), (-3842, 1250), (-3836, 1250), (-3830, 1255), (-3826, 1258)], 1.2)
    # wheel-rut track from the shoulder into the construction site
    _worn(m, [(-3862.0, 1230.0), (-3866, 1236), (-3870, 1244), (-3876, 1252), (-3882, 1260),
              (-3890, 1262), (-3902, 1264), (-3914, 1262)], 2.2, dz=.06, color="#ddd2ba")
    if fine:
        _apron(m, -3846.0, 1241.0, 1.2)
        _apron(m, -3870.0, 1224.0, 1.2)
        # --- the construction site's own clutter
        _skip(m, -3920.0, 1265.0, 20)
        _mound(m, -3926.0, 1271.0, 2.2, 1.1, "#a89a83")
        _mound(m, -3916.0, 1279.0, 1.7, .9, "#9d9484")
        _mound(m, -3930.0, 1256.0, 1.4, .7, "#a89a83")
        m.box("concrete", (-3940.0, 1290.0, float(ground(-3940, 1290)) + .4), (2.2, 1.4, .8), rot=15, color="#a49e92")
        m.box("concrete", (-3938.0, 1276.0, float(ground(-3938, 1276)) + .35), (1.8, 1.2, .7), rot=-10, color="#9b9589")
        # pipe stacks: two below, one on top (one by the concrete blocks, one mid-yard)
        for (cx, cy) in ((-3930.0, 1290.0), (-3939.0, 1270.0)):
            for i, (dy, dz) in enumerate(((-.34, .16), (.34, .16), (0.0, .44))):
                x0, y0 = cx + dy * .3, cy + dy
                z = float(ground(x0, y0)) + dz
                m.tube("concrete", [(x0 - 1.6, y0, z), (x0 + 1.6, y0, z)], .16, 8, "#9b9589")
        _cabin(m, -3945.0, 1272.0, 105)
        # scattered rubble heaps
        for (x, y) in ((-3956, 1272), (-3934, 1300), (-3948, 1284), (-3924, 1250), (-3942, 1244)):
            _mound(m, x, y, r.uniform(.7, 1.2), r.uniform(.4, .7), "#a1977f")
        # rut branch from the track to the skip, and a pallet of slabs beside it
        _worn(m, [(-3902.0, 1264.0), (-3912.0, 1266.0), (-3918.0, 1264.0)], 1.5)
        for (x, y, rot) in ((-3917.0, 1262.5, 105), (-3919.5, 1267.0, 95)):
            m.box("paving", (x, y, float(ground(x, y)) + .04), (1.4, .9, .08), rot=rot, color="#a9a49a")

# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if R.in_lane(x, y, .3):
            return False
        return _cls(sf, x, y) != "building"
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), .06)
    items = [
        ("furniture/bench", -3870.0, 1222.0, 50, 1.0),
        ("furniture/bench", -3846.0, 1240.0, 40, 1.0),
        ("furniture/bin_steel", -3844.0, 1241.0, 0, 1.0),
        ("furniture/bin_steel", -3868.0, 1224.0, 0, 1.0),
        ("furniture/bike_rack", -3842.0, 1243.0, 40, 1.0),
    ]
    for nm, x, y, rot, k in items:
        if ok(x, y):
            yield nm, x, y, z(x, y), rot, k