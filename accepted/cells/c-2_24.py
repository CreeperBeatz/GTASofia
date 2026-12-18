"""Cell c-2_24 (Fakulteta NW edge) - street and courtyard details.

The cell is the forested slope west of the big warehouse: a row of private garages
in the south-west hollow, an unpaved track that climbs from the garages past the
trail junction to the village-house strip at the top, and the warehouse yard on
the east edge. Everything here is small and practical: gravel, a signpost, a
utility pole, fences and vegetable beds in front of the houses.
"""
import math
from shapely.geometry import box as sbox, Polygon
from ks import ground, rng

# ---- named sizes (m) ----
PAD_DZ = .075              # gravel yard over the sloping wood floor (.06)
GAR_YARD = (-2127.0, 3241.0, -2105.0, 3263.0)     # gravel apron in front of the garages
GAR_SPUR = (-2140.0, 3254.0, -2127.0, 3260.0)     # drive from the track to the yard
POST_H = 2.4               # trail fingerpost
POLE_H = 9.5               # concrete utility pole
FENCE_H = 1.05             # house-yard post and wire fence
OIL_N = 7                  # oil stains on the garage gravel

WOOD = "#7a6a52"
TRAIL_GREEN = "#4e7a5c"


def _fingerpost(m, x, y, dirs, z0):
    """Wooden trail fingerpost: square post with painted blades. dirs = [(angle_deg, z)]"""
    m.box("wood", (x, y, z0 + POST_H / 2), (.14, .14, POST_H), color=WOOD)
    for ang, z in dirs:
        a = math.radians(ang)
        dx, dy = math.cos(a), math.sin(a)
        # blade: wood part 0.70 m + green-marked tip 0.25 m, 0.28 high, 0.05 thick
        m.box("wood", (x + dx * .40, y + dy * .40, z0 + z), (.70, .05, .28), rot=ang, color="#8a795e")
        m.box("flat", (x + dx * .86, y + dy * .86, z0 + z), (.26, .05, .28), rot=ang, color=TRAIL_GREEN)


def _fence_run(m, pts, z_of):
    """Post-and-wire fence through pts (xy): concrete posts every ~2.6 m, two thin wire bands."""
    acc = 0.0; prev = None
    tops = []
    for i, (x, y) in enumerate(pts):
        if prev is not None:
            acc += math.hypot(x - prev[0], y - prev[1])
        if prev is None or acc >= 2.0 or i == len(pts) - 1:
            z = z_of(x, y)
            m.box("concrete", (x, y, z + FENCE_H / 2), (.08, .08, FENCE_H), color="#7d7870")
            tops.append((x, y, z))
            acc = 0.0
        prev = (x, y)
    for h in (.48, .78, 1.0):                 # wires: dark thin bands between posts
        for (x0, y0, z0), (x1, y1, z1) in zip(tops, tops[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            m.box("flat", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + h), (L, .02, .05),
                  rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), color="#4a463f")


def build(cell, m, lod):
    if cell != "c-2_24":
        return
    r = rng("c-2_24", "yard")
    step = 3.0 if lod == 0 else 6.0

    # ---- garage gravel yard + drive from the track -------------------------
    m.drape("gravel", sbox(*GAR_YARD), PAD_DZ, step, "#8f8e89")
    m.drape("gravel", sbox(*GAR_SPUR), PAD_DZ, step, "#8f8e89")
    if lod == 0:
        # oil stains where cars stood, along the door side (south strip)
        for _ in range(OIL_N):
            x = r.uniform(-2125.5, -2107.0); y = r.uniform(3242.5, 3246.5)
            s = r.uniform(.35, .8)
            ring = [(x + s * math.cos(a) * r.uniform(.7, 1.3), y + s * .6 * math.sin(a) * r.uniform(.7, 1.3))
                    for a in [2 * math.pi * k / 7 for k in range(7)]]
            m.drape("flat", Polygon(ring), PAD_DZ + .012, 1.5, "#454239")
        # a broken concrete slab or two in the gravel
        for _ in range(3):
            x = r.uniform(-2126, -2108); y = r.uniform(3243, 3261)
            m.box("concrete", (x, y, ground(x, y) + PAD_DZ + .02),
                  (r.uniform(.8, 1.4), r.uniform(.6, 1.0), .08), rot=r.uniform(0, 180), color="#a29d92")

    # ---- trail fingerpost at the junction (paved path meets the track) -----
    zt = ground(-2099.6, 3345.0) + .02
    _fingerpost(m, -2099.6, 3345.0, [(-35, 2.05), (150, 1.72)], zt)

    # ---- concrete utility pole with transformer and comms cabinet ----------
    zp = ground(-2086.4, 3350.7)
    m.tube("concrete", [(-2086.4, 3350.7, zp), (-2086.4, 3350.7, zp + POLE_H)], .14, 8, "#a5a199")
    m.box("concrete", (-2086.4, 3350.7, zp + 8.3), (.12, 1.7, .12), color="#9b978d")     # cross-arm
    for s in (-.6, .6):
        m.tube("pvc", [(-2086.4 + s, 3350.7, zp + 8.36), (-2086.4 + s, 3350.7, zp + 8.5)], .05, 6, "#c9c5ba")
    m.tube("metal_dark", [(-2085.6, 3350.7, zp + 6.9), (-2085.6, 3350.7, zp + 7.8)], .34, 10, "#6e7370")  # transformer
    m.box("metal", (-2086.4, 3350.35, zp + 1.9), (.6, .35, .8), color="#8b8f8a")          # comms cabinet

    # ---- house strip (north): fences, vegetable beds, hedge ----------------
    z_of = lambda x, y: ground(x, y) + .06
    if lod == 0:
        # yard fence along the south edge of the yard strip, with a gap at the track
        _fence_run(m, [(-2179, 3374.5), (-2170, 3374.2), (-2160, 3374.2), (-2150, 3374.6), (-2140, 3375.2),
                       (-2130, 3375.6), (-2120, 3375.6), (-2110, 3375.2), (-2104, 3374.8)], z_of)
        _fence_run(m, [(-2096, 3374.6), (-2088, 3374.4), (-2078, 3374.4), (-2068, 3374.8)], z_of)
        # vegetable beds in the biggest yards
        for (bx, by, bw, bh) in [(-2172.5, 3377.5, 2.6, 1.4), (-2169.0, 3377.5, 2.6, 1.4),
                                 (-2157.0, 3377.0, 3.0, 1.4), (-2079.5, 3378.0, 2.6, 1.4),
                                 (-2075.5, 3378.0, 2.6, 1.4), (-2071.5, 3378.5, 2.2, 1.4)]:
            m.drape("soil", sbox(bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2), .09, 2.0, "#7f6a52")
        # hedge along the back of m1791723386's yard
        m.box("hedge", (-2083.2, 3395.2, z_of(-2083.2, 3395.2) + .55), (12.0, 1.6, 1.1), color="#4e6647")

    # ---- warehouse yard (east edge): a couple of practical bits ------------
    if lod == 0:
        m.box("wood", (-2020.0, 3366.5, ground(-2020, 3366.5) + .09), (1.2, 1.0, .18), rot=15, color="#8a795e")
        m.box("wood", (-2020.1, 3366.4, ground(-2020.1, 3366.4) + .27), (1.2, 1.0, .18), rot=-8, color="#7d6c52")


def place(cell):
    if cell != "c-2_24":
        return
    zg = lambda x, y, dz=.06: ground(x, y) + dz
    # cars in the garage yard, parked along the row
    yield ("vehicles/punto", -2124.5, 3245.5, zg(-2124.5, 3245.5, PAD_DZ), 6, 1.0)
    yield ("vehicles/logan", -2123.8, 3252.5, zg(-2123.8, 3252.5, PAD_DZ), -4, 1.0)
    yield ("vehicles/compact", -2124.2, 3259.0, zg(-2124.2, 3259.0, PAD_DZ), 10, 1.0)
    # waste: bags by the garages, a bin and a bag at the junction
    yield ("furniture/trashbag", -2107.5, 3244.0, zg(-2107.5, 3244.0, PAD_DZ), 20, 1.0)
    yield ("furniture/trashbag", -2106.8, 3244.6, zg(-2106.8, 3244.6, PAD_DZ), 140, .9)
    yield ("furniture/bin_steel", -2100.8, 3343.8, zg(-2100.8, 3343.8, .13), 0, 1.0)
    yield ("furniture/trashbag", -2101.6, 3344.6, zg(-2101.6, 3344.6, .13), 60, .8)
    # a bench where the track bends, looking back down the slope
    yield ("furniture/bench", -2104.5, 3352.0, zg(-2104.5, 3352.0), 250, 1.0)
    # garden trees and shrubs in the house strip
    yield ("trees/fruit", -2163.0, 3377.0, zg(-2163.0, 3377.0), 0, 1.0)
    yield ("trees/fruit", -2155.5, 3379.5, zg(-2155.5, 3379.5), 0, .9)
    yield ("trees/fruit", -2076.0, 3381.0, zg(-2076.0, 3381.0), 0, 1.0)
    yield ("trees/shrub", -2176.5, 3377.0, zg(-2176.5, 3377.0), 0, 1.0)
    yield ("trees/shrub", -2145.0, 3377.5, zg(-2145.0, 3377.5), 0, .9)
    yield ("trees/shrub", -2069.0, 3377.0, zg(-2069.0, 3377.0), 0, 1.1)
    # one street light at the head of the warehouse service road
    yield ("lights/lamp_conc", -2038.8, 3345.6, zg(-2038.8, 3345.6, 0), 135, 1.0)