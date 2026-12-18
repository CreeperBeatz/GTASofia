"""Cell c20_23 - Streets and courtyards, west half of the centre.

The Vlazda river crosses the cell; south of it the 1950s blocks on bul. Хр. Ботев
and the pre-war house rows of Екзарх Антим I, north of it the retail block with its
service court, the little village core (grape arbours, clotheslines, veg plots)
around 1920s houses and the wood in the NW corner. What we add: the worn everyday
layer - dirt tracks through the garage court and the village yard, a trail through
the wood, benches and bins on the river promenade and by the service court gates.
Nothing here touches traffic lanes or the inside of buildings.
"""
import functools
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ================================================================= helpers (self-contained copy)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "bare": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_NEVER = {"building", "carriageway", "tram_bed", "water", "cut", "industrial", "cycleway"}
PATH_DZ = 0.09          # worn dirt draped over yard/grass (0.06): 3 cm clear, no flicker


@functools.lru_cache(None)
def _ctx(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    near = bx.buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                        and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return sf, bx, lane


class Site:
    def __init__(self, cell):
        self.sf, self.bx, self.lane = _ctx(cell)
        self.hs = self.sf.get("building")
        self.water = self.sf.get("water")

    def kind_at(self, x, y):
        p = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and not g.is_empty and g.covers(p):
                return k
        return None

    def ok(self, x, y, allow=None):
        p = Point(x, y)
        if not self.bx.contains(p) or self.lane.contains(p):
            return False
        if self.hs is not None and self.hs.contains(p):
            return False
        k = self.kind_at(x, y)
        if allow is not None:
            return k in allow
        return k is not None and k not in _NEVER

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.kind_at(x, y), 0.0)

    @staticmethod
    def face(x, y, fx, fy):
        return math.degrees(math.atan2(fy - y, fx - x)) % 360.0

    def face_water(self, x, y):
        """rotation looking from (x, y) at the nearest point of the river"""
        if self.water is None or self.water.is_empty:
            return 0.0
        _, np_ = nearest_points(self.water, Point(x, y))
        return self.face(x, y, np_.x, np_.y)


def _worn(cell, m, paths, width, dz, on, mat="soil", tint="#e0d8ca"):
    sf, bx, lane = _ctx(cell)
    free = [sf[k] for k in on if k in sf and not sf[k].is_empty]
    if not free:
        return
    r = rng(cell, "worn")
    strips = unary_union([LineString([a, b]).buffer(width * .5 * r.uniform(.75, 1.2), cap_style=1)
                          for pts in paths for a, b in zip(pts, pts[1:])])
    piece = strips.intersection(unary_union(free))
    hs = sf.get("building")
    if hs is not None:
        piece = piece.difference(hs)
    piece = piece.difference(lane).intersection(bx)
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, tint)


def worn(cell, m, paths, width=1.4, dz=PATH_DZ, tint="#e0d8ca"):
    """Desire lines over open ground: dirt people have worn into grass, yards and the wood."""
    _worn(cell, m, paths, width, dz, ("grass", "yard", "bare", "wood", "playground", "pitch", "flowerbed", "path_unpaved"), "soil", tint)


BENCH_SCALE = (0.95, 1.08)


def _clothesline(m, x, y, rot, r):
    """two steel poles + three sagging wires across a courtyard, laundry now and then"""
    a = math.radians(rot)
    u = (math.cos(a), math.sin(a))
    L = 11.0
    p0 = (x - u[0] * L / 2, y - u[1] * L / 2)
    p1 = (x + u[0] * L / 2, y + u[1] * L / 2)
    z0 = float(ground(x, y)) + 0.06
    for p in (p0, p1):
        m.tube("metal_dark", [(p[0], p[1], z0), (p[0], p[1], z0 + 1.9)], 0.035, 5, "#6b6f72", caps=False)
    for h, sag in ((1.75, 0.10), (1.45, 0.13), (1.15, 0.10)):
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            pts.append((px, py, z0 + h - sag * math.sin(math.pi * t)))
        m.tube("metal", pts, 0.008, 3, "#8d9094", caps=False)
    if r.random() < 0.75:                                  # a sheet or two hanging
        for t0, col in ((0.3 + r.uniform(-.08, .08), "#c9c4b8"), (0.62 + r.uniform(-.08, .08), "#aeb6bd")):
            px, py = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
            m.quad("fabric", (px - u[1] * .5, py + u[0] * .5, z0 + 1.42), (px + u[1] * .5, py - u[0] * .5, z0 + 1.42),
                   (px + u[1] * .5, py - u[0] * .5, z0 + .75), (px - u[1] * .5, py + u[0] * .5, z0 + .75), col)


# ------------------------------------------------------------------ layout constants
# worn tracks (global coords)
PATHS_SW = [          # garage / house court, SW corner
    [(2205, 3008), (2215, 3014), (2226, 3021), (2233, 3031)],
    [(2226, 3021), (2240, 3026), (2252, 3031)],
    [(2214, 3015), (2207, 3024), (2205, 3034)],
    [(2233, 3031), (2240, 3039), (2250, 3043)],
]
PATHS_VILLAGE = [     # village core north of the retail block
    [(2238, 3150), (2246, 3158), (2254, 3166), (2250, 3176), (2246, 3186)],
    [(2254, 3166), (2266, 3172), (2276, 3178), (2282, 3186)],
    [(2238, 3150), (2250, 3148), (2262, 3150)],
]
PATHS_WOOD = [        # trail through the wood, NW corner
    [(2204, 3157), (2211, 3169), (2216, 3183), (2220, 3195)],
]
PATHS_SERVICE = [     # service court behind the retail block (gravel, not dirt)
    [(2298, 3140), (2314, 3144), (2330, 3152)],
    [(2334, 3158), (2348, 3163), (2360, 3164)],
]

# clotheslines: (x, y, rot)
LINES = [(2216, 3023, 75), (2243, 3030, 15), (2244, 3168, 60), (2268, 3180, 160)]

# veg plots in the village yard: (cx, cy, rot)
PLOT_W, PLOT_L = 3.6, 5.0
PLOTS = [(2236, 3190, 90), (2260, 3192, 90), (2270, 3158, 0)]

# props for place(): benches on the promenade + village + wood + service court
PROM_BENCHES = [(2296, 3091), (2318, 3089), (2340, 3090), (2356, 3086)]
PROM_BINS = [(2308, 3091), (2330, 3089), (2350, 3087)]


def build(cell, m, lod):
    sf, bx, lane = _ctx(cell)
    S = Site(cell)
    r = rng(cell, "cell")
    worn(cell, m, PATHS_SW, width=1.6)
    worn(cell, m, PATHS_VILLAGE, width=1.6)
    worn(cell, m, PATHS_WOOD, width=1.3)
    _worn(cell, m, PATHS_SERVICE, width=2.0, dz=0.09, on=("yard", "bare"), mat="gravel", tint="#dcd8d0")
    if lod:
        return

    # ---- clotheslines between the garage sheds and the house row
    for (x, y, rot) in LINES:
        a = math.radians(rot)
        if all(S.ok(x + s * math.cos(a) * 5.2, y + s * math.sin(a) * 5.2, allow=("yard", "grass", "bare")) for s in (-1, 1)):
            _clothesline(m, x, y, rot, r)

    # ---- small fenced vegetable plots in the village yard
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(
            shapely.geometry.box(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2), rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        g = sf.get("grass")
        if g is None or g.is_empty or not g.contains(rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(ground(px, py) for px, py in ring) + .09
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # low plank fence
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + .2), (L, .05, .45), rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 2)                       # 2-3 crop rows
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + .235), (L, .4 + .1 * r.random(), .45),
                  rot=ang, color=tint, bottom=False)


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellp")
    out = []

    def bench(x, y, fx, fy, name="furniture/bench"):
        if not S.ok(x, y, allow=("yard", "grass", "pavement", "wood", "path_paved")):
            return
        out.append((name, round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face(x, y, fx, fy), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bench_water(x, y):
        if not S.ok(x, y, allow=("grass", "yard", "pavement")):
            return
        out.append(("furniture/bench", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face_water(x, y), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bin_(x, y, allow=("yard", "grass", "pavement")):
        if S.ok(x, y, allow=allow):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- the Vlazda promenade: benches facing the water, bins between them
    for (x, y) in PROM_BENCHES:
        bench_water(x, y)
    for (x, y) in PROM_BINS:
        bin_(x, y)

    # ---- village core: a bench in the yard, a bin and a bag by the tracks
    bench(2263, 3169, 2276, 3163)
    bin_(2249, 3173)
    if S.ok(2276, 3163, allow=("grass", "yard")):
        out.append(("furniture/trashbag", 2276.0, 3163.0, round(S.z(2276, 3163), 2),
                    round(r.uniform(0, 360), 1), 1.0))

    # ---- wood in the NW corner: a bench where the trail bends
    bench(2209, 3166, 2218, 3180)

    # ---- service court behind the retail block: a bin by the lane gate
    bin_(2313, 3143)

    # ---- bins near the bus stop by the retail block
    bin_(2330, 3140)

    return iter(out)