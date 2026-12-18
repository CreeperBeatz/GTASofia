"""c13_23: the north end of zh.k. Sveta Troitsa - the tower row (bl. 328/329/331A, Zona B-18),
the old village street with its 1927-33 houses, the garage row, the cafe on the corner and the
tram on Tsar Simeon. What the data leaves bare: the playground at 977,3102 (a point, no
equipment), the worn shortcuts between the tower staircases, the cafe terrace and the
clotheslines of the garage yard."""
import math
from ks import ground, surfaces, rng
from ks import roads as R
from shapely.geometry import Point

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.3
PATH_DZ = 0.085        # worn earth sits a hair above the grass drape (grass at +0.06)
SOIL_TINTS = ("#c4baa6", "#b8ae9a", "#ccc2ae")   # trodden earth: the soil texture, lightened to a dusty tan
SAND_DZ = 0.085
PG = (976.6, 3102.4)   # the mapped playground point

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and g.covers(pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt): return k
        return None

    def ok(x, y):
        return cls(x, y) not in _BLOCK and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)
    return cls, ok, z


def _table(m, x, y, z0, tint):
    """round cafe table: steel stem, faded plastic top"""
    m.tube("metal_dark", [(x, y, z0), (x, y, z0 + .72)], .045, 6, "#4a4d50")
    m.revolve("plastic", [(0, .72), (.42, .72), (.42, .77), (0, .77)], (x, y, z0), 12, color=tint)


def _parasol(m, x, y, z0, tint):
    m.tube("metal_dark", [(x, y, z0), (x, y, z0 + 2.35)], .03, 6, "#4a4d50")
    m.revolve("fabric", [(1.30, 1.94), (0, 2.34)], (x, y, z0), 10, color=tint)          # outer, up
    m.revolve("fabric", [(0, 2.30), (1.24, 1.94)], (x, y, z0), 10, color="#c8bcae")     # underside


def build(cell, m, lod):
    cls, ok, z = _site(cell)
    if lod > 1: return
    zg = lambda xs, ys: ground(xs, ys) + PATH_DZ

    # ---- worn shortcuts: tower staircase -> playground -> next staircase
    routes = [
        [(984, 3070), (981, 3078), (979, 3086), (978, 3093)],
        [(974, 3100), (966, 3092), (958, 3084), (954, 3078)],
        [(936, 3110), (940, 3118), (946, 3126)],
    ]
    for i, pts in enumerate(routes):
        m.ribbon("soil", pts, PATH_W if i < 2 else PATH_W * .85, zg, color=SOIL_TINTS[i % 3])

    if lod == 0:
        # sand under the playground equipment
        m.drape("sand", Point(*PG).buffer(5.5, quad_segs=10), SAND_DZ, 3.0, color="#cfc3a4")

        # ---- the cafe terrace: two tables, one parasol, stools (corner of the quiet street)
        for x, y, rot in ((827.8, 3173.2, 0), (829.6, 3172.2, 0)):
            _table(m, x, y, z(x, y), "#d8d2c2" if rot == 0 else "#c9cdd2")
        _parasol(m, 827.8, 3173.2, z(827.8, 3173.2), "#b06a50")
        for x, y in ((827.2, 3172.5), (828.5, 3172.6), (827.7, 3174.0), (829.0, 3171.6), (830.3, 3171.7)):
            m.box("plastic", (x, y, z(x, y) + .22), (.32, .32, .44), color="#b9b3a4")

        # ---- clotheslines in the garage yard (the row at 870-902, 3172-3188)
        p1, p2 = (877.0, 3168.2), (889.0, 3166.2)
        z1, z2 = z(*p1), z(*p2)
        for (x, y, zz) in (p1 + (z1,), p2 + (z2,)):
            m.tube("wood", [(x, y, zz), (x, y, zz + 1.8)], .035, 6, "#7a6248")
        mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (z1 + z2) / 2 + 1.66)
        m.tube("metal", [(p1[0], p1[1], z1 + 1.72), mid, (p2[0], p2[1], z2 + 1.72)], .008, 4, "#3e4144")
        # laundry: faded shirts and a sheet, hanging from the line
        dx, dy = (p2[0] - p1[0]), (p2[1] - p1[1]); L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        for t, wdt, hgt, col in ((.18, .55, .72, "#8a9aa8"), (.38, .62, .85, "#b8b0a0"), (.58, .50, .66, "#7a8a72"), (.78, .80, .90, "#a89890")):
            cx, cy = p1[0] + ux * L * t, p1[1] + uy * L * t
            sag = -0.05 * math.sin(math.pi * t)
            za = (z1 + z2) / 2 + 1.70 + sag
            m.quad("fabric", (cx - ux * wdt / 2, cy - uy * wdt / 2, za), (cx + ux * wdt / 2, cy + uy * wdt / 2, za),
                   (cx + ux * wdt / 2, cy + uy * wdt / 2, za - hgt), (cx - ux * wdt / 2, cy - uy * wdt / 2, za - hgt), col)
            m.quad("fabric", (cx + ux * wdt / 2, cy + uy * wdt / 2, za), (cx - ux * wdt / 2, cy - uy * wdt / 2, za),
                   (cx - ux * wdt / 2, cy - uy * wdt / 2, za - hgt), (cx + ux * wdt / 2, cy + uy * wdt / 2, za - hgt), col)


def place(cell):
    cls, ok, z = _site(cell)
    r = rng(cell, "c13_23")

    # ---- the playground: swing, slide, climbing frame, seesaw on their sand
    pz = float(ground(*PG)) + .09
    for name, dx, dy, rot in (("swing", -3.5, 1.0, 10), ("slide", 3.4, -1.2, 170),
                              ("climbing_frame", 0.8, 4.6, 80), ("seesaw", -2.2, -4.2, 25)):
        x, y = PG[0] + dx, PG[1] + dy
        if ok(x, y): yield "furniture/" + name, x, y, pz, rot, .95

    # ---- benches by the mapped staircases of the tower row, facing them
    for x, y, sx, sy in ((988.0, 3017.5, 987.5, 3014.6),      # Zona B-18 bl.20
                         (968.8, 3021.8, 968.2, 3018.7),      # bl.331A
                         (951.3, 3025.2, 950.8, 3022.5),      # bl.331A second stair
                         (986.4, 3068.8, 985.7, 3065.8),      # bl.329
                         (965.2, 3073.2, 964.6, 3070.5),      # bl.329 second stair
                         (933.6, 3109.2, 935.6, 3108.1)):     # bl.328 (on the pavement)
        if ok(x, y):
            rot = math.degrees(math.atan2(sy - y, sx - x)) - 90
            yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, z(x, y), rot + r.uniform(-5, 5), 1.0
    for x, y in ((987.2, 3019.2), (985.6, 3070.2), (966.2, 3074.6), (934.8, 3110.4), (975.0, 3098.5)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0

    # ---- shrubs: playground corners and the garage yard edge
    for x, y in ((971, 3097), (982, 3098), (876, 3163), (884, 3162), (892, 3163), (940, 3128)):
        if ok(x, y): yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .7 + .5 * r.random()