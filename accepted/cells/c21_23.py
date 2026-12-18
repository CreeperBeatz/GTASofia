"""Cell c21_23 - Streets and courtyards, east half of the centre.

Bul. Сливница runs E-W along the north bank of the Vlazda; the Second City Hospital
(1934) stands behind it with its paved path and lawn, the old Миладинови house rows
fill the south, and north-east of the hospital a yard of garages and vehicle workshops
behinds Сливница. What we add: worn tracks through the garage yard and the house
courtyards, clotheslines, benches and bins on the hospital path and along the
embankment, a transformer box and a couple of work vans in the garage yard.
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
PATH_DZ = 0.09          # worn dirt / gravel draped over yard (0.06): 3 cm clear, no flicker
BED_W, BED_L = 2.4, 6.0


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
    """Desire lines over open ground."""
    _worn(cell, m, paths, width, dz, ("grass", "yard", "bare", "wood", "path_unpaved"), "soil", tint)


def worn_gravel(cell, m, paths, width=1.7, dz=PATH_DZ):
    """Crushed-gravel tracks through the garage yard."""
    _worn(cell, m, paths, width, dz, ("yard", "industrial", "bare", "grass"), "gravel", "#dcd8d0")


BENCH_SCALE = (0.95, 1.08)


def _clothesline(m, x, y, rot, r):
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
    if r.random() < 0.75:
        for t0, col in ((0.3 + r.uniform(-.08, .08), "#c9c4b8"), (0.62 + r.uniform(-.08, .08), "#aeb6bd")):
            px, py = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
            m.quad("fabric", (px - u[1] * .5, py + u[0] * .5, z0 + 1.42), (px + u[1] * .5, py - u[0] * .5, z0 + 1.42),
                   (px + u[1] * .5, py - u[0] * .5, z0 + .75), (px - u[1] * .5, py + u[0] * .5, z0 + .75), col)


def _flowerbed(m, sf, cx, cy, rot, r):
    """long hospital-style bed: soil + a row of low clumps, kept fully inside lawn"""
    rect = shapely.affinity.rotate(shapely.geometry.box(-BED_W / 2, -BED_L / 2, BED_W / 2, BED_L / 2),
                                   rot, origin=(0, 0))
    rect = shapely.affinity.translate(rect, cx, cy)
    g = sf.get("grass")
    if g is None or g.is_empty or not g.contains(rect):
        return
    if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement", "path_paved")
           if sf.get(k) is not None and not sf[k].is_empty):
        return
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
            ((-BED_W / 2, -BED_L / 2), (BED_W / 2, -BED_L / 2),
             (BED_W / 2, BED_L / 2), (-BED_W / 2, BED_L / 2))]
    ztop = max(ground(px, py) for px, py in ring) + .09
    m.polygon("soil", ring, ztop, color="#7a6650")
    nrow = int(BED_L / 1.5)
    for i in range(nrow):
        dy = -BED_L / 2 + (i + .5) * BED_L / nrow
        for off in (-.55, .55):
            px = cx + ca * off - sa * dy
            py = cy + sa * off + ca * dy
            z = ground(px, py) + .09
            h = .3 + .15 * r.random()
            m.box("grass", (px, py, z + h / 2), (.7 + .2 * r.random(), .7 + .2 * r.random(), h),
                  rot=r.uniform(0, 90), color=(None, "#dfe6cc", "#ece9d6")[int(r.random() * 3)], bottom=False)


# ------------------------------------------------------------------ layout constants (global coords)
PATHS_GARAGE = [      # garage / workshop yard, NE of the hospital
    [(2530, 3124), (2542, 3136), (2548, 3150), (2552, 3164)],
    [(2548, 3150), (2562, 3152), (2574, 3158)],
    [(2552, 3164), (2560, 3174), (2566, 3184)],
    [(2542, 3136), (2556, 3130), (2570, 3128)],
]
PATHS_SW = [          # Миладинови / Цар Самуил house court, SW of the cell
    [(2410, 3008), (2418, 3018), (2428, 3026), (2438, 3034)],
    [(2428, 3026), (2436, 3038), (2444, 3044)],
    [(2418, 3018), (2409, 3028), (2406, 3040)],
]
PATHS_SE = [          # court SE, behind the Миладинови row
    [(2516, 3010), (2524, 3020), (2532, 3030), (2540, 3038)],
    [(2524, 3020), (2536, 3018), (2546, 3022)],
]

LINES = [(2436, 3030, 20), (2420, 3022, 100), (2532, 3026, 15)]

# hospital grounds: beds in the lawn beside the paved path
BEDS = [(2432, 3140, 90), (2448, 3141, 90), (2490, 3141, 90), (2504, 3158, 0)]

# work vans in the garage yard: (x, y, rot, model)
VANS = [(2539, 3122, 90, "ducato"), (2557, 3170, 45, "punto"), (2535, 3156, 0, "vaz")]


def build(cell, m, lod):
    sf, bx, lane = _ctx(cell)
    S = Site(cell)
    r = rng(cell, "cell")
    worn_gravel(cell, m, PATHS_GARAGE, width=2.2)
    worn(cell, m, PATHS_SW, width=1.6)
    worn(cell, m, PATHS_SE, width=1.5)
    if lod:
        return

    # ---- transformer box on its concrete pad in the garage yard
    tx, ty = 2571.0, 3146.0
    if S.ok(tx, ty, allow=("yard", "industrial", "grass")):
        z = float(ground(tx, ty)) + .06
        m.box("concrete", (tx, ty, z + .08), (2.4, 1.8, .16), color="#a8a49a")
        m.box("metal_dark", (tx, ty, z + .16 + .8), (1.9, 1.3, 1.6), rot=8.0, color="#7d8286")
        m.box("metal", (tx, ty, z + .16 + 1.6 + .04), (2.0, 1.4, .08), rot=8.0, color="#6b6f72", bottom=False)

    # ---- clotheslines between the sheds and the house row
    for (x, y, rot) in LINES:
        a = math.radians(rot)
        if all(S.ok(x + s * math.cos(a) * 5.2, y + s * math.sin(a) * 5.2, allow=("yard", "grass", "bare")) for s in (-1, 1)):
            _clothesline(m, x, y, rot, r)

    # ---- hospital flower beds in the lawn beside the path
    for (cx, cy, rot) in BEDS:
        _flowerbed(m, sf, cx, cy, rot, r)


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellp")
    out = []

    def bench(x, y, fx, fy, name="furniture/bench"):
        if not S.ok(x, y, allow=("yard", "grass", "pavement", "path_paved")):
            return
        out.append((name, round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face(x, y, fx, fy), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bench_water(x, y):
        if not S.ok(x, y, allow=("grass", "yard", "pavement")):
            return
        out.append(("furniture/bench", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face_water(x, y), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bin_(x, y, allow=("yard", "grass", "pavement", "path_paved")):
        if S.ok(x, y, allow=allow):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- hospital grounds: benches facing the entrance, bins, bikes, water
    for (x, y) in ((2440, 3146), (2464, 3150), (2488, 3158)):
        bench(x, y, 2476, 3178)
    bin_(2452, 3147)
    bin_(2480, 3156)
    for (x, y, rot) in ((2466, 3147, 0), (2472, 3147, 0)):
        if S.ok(x, y, allow=("path_paved", "grass", "pavement")):
            out.append(("furniture/bike_rack", float(x), float(y), round(S.z(x, y), 2), float(rot), 1.0))
    if S.ok(2458, 3149, allow=("path_paved", "grass", "pavement")):
        out.append(("furniture/drinking_fountain", 2458.0, 3149.0, round(S.z(2458, 3149), 2), 180.0, 1.0))
    if S.ok(2434, 3186, allow=("industrial", "yard")):      # by the north steps
        out.append(("furniture/bench", 2434.0, 3186.0, round(S.z(2434, 3186), 2), 90.0, 1.0))

    # ---- embankment: benches facing the water, bins between them
    for (x, y) in ((2436, 3080), (2470, 3077), (2500, 3076), (2538, 3072), (2568, 3098)):
        bench_water(x, y)
    for (x, y) in ((2452, 3078), (2520, 3074)):
        bin_(x, y)

    # ---- house courtyards: a bin where the tracks meet the doors
    for (x, y) in ((2416, 3016), (2438, 3028), (2527, 3030), (2557, 3034)):
        bin_(x, y)

    # ---- work vans in the garage yard (never in a lane, never on a building)
    for (x, y, rot, model) in VANS:
        if R_in_lane(x, y) or not S.ok(x, y, allow=("yard", "industrial", "parking", "bare", "pavement", "grass")):
            continue
        out.append(("vehicles/" + model, float(x), float(y), round(S.z(x, y), 2), float(rot), 1.0))

    # ---- bin by the bus stop on Сливница
    bin_(2466, 3061)

    return iter(out)


def R_in_lane(x, y):
    from ks import roads as RO
    return RO.in_lane(x, y, margin=.5)