"""c23_20 - Vazrazhdane east: the Serdika (Roman) city-wall remains and the
fountain square of the Tsar Simeon garden in front of the Central Mineral Baths.

The ground module skips barrier=city_wall lines, so the stretches of wall
remains are built here as low stone walls with caps. The garden gets a gravel
loop round the mapped fountain basin, corner flower beds, benches facing the
water, and the baths' frontage gets its first furniture.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces

# ---- Serdika city wall remains (barrier=city_wall lines of the map data).
# The triangle tower (Триъгълна кула) lines are left out: the footprint of the
# office w166214022 covers them completely, so the ruin would stand inside it.
WALL_B = (((2888.6, 2542.0), (2867.0, 2545.7)), ((2885.8, 2518.5), (2863.3, 2522.5)))
WALL_C = ((2986.4, 2451.0), (2991.2, 2464.8), (2992.3, 2465.1), (2993.5, 2464.8), (2994.7, 2465.1),
          (2995.2, 2466.1), (2995.0, 2467.4), (2993.9, 2467.9), (2992.9, 2467.8), (2992.2, 2466.9),
          (2992.0, 2466.0), (2990.9, 2465.7), (2984.1, 2468.7))
STONE, STONE_CAP = "#b3ada2", "#a09a90"
WALL_W, WALL_H, WALL_H_T = 0.42, 1.5, 1.8                                   # half width, heights

# ---- fountain square of the garden (basin mapped at 2827.8..2839.9, 2428.3..2446.8)
LOOP = ((2825.8, 2426.3), (2841.9, 2426.3), (2841.9, 2448.8), (2825.8, 2448.8))
LOOP_W = 1.5
CORNERS = ((2824.6, 2425.1), (2843.1, 2425.1), (2824.6, 2449.9), (2843.1, 2449.9))
BED = 2.4
# the mapped fountain basin (w1075487502, amenity=fountain): surfaces.pkl calls it
# grass, so the water and its stone rim are rebuilt here
BASIN = ((2839.93, 2445.08), (2836.44, 2428.27), (2827.85, 2430.04), (2831.34, 2446.85))
BENCHES = ((2825.8, 2437.5, 0.0), (2841.9, 2437.5, 180.0), (2833.8, 2426.3, 90.0), (2833.8, 2448.8, -90.0))
PATH_S = ((2833.8, 2425.5), (2834.0, 2416.0), (2846.0, 2410.5), (2854.0, 2417.0))
# ---- baths pavement
BATH_BENCH = ((2856.0, 2420.0, 0.0), (2857.0, 2427.0, 0.0))
BATH_INFO = (2858.0, 2424.0)
INFO = ((2988.0, 2460.0),)
BINS = ((2831.0, 2425.0), (2836.0, 2449.8))
LAMPS = ((2823.5, 2437.5), (2844.0, 2437.5))


def _res(pts, step):
    """Resample a polyline so sweeps stay cheap at distance."""
    P = np.asarray(pts, float)
    if len(P) < 2: return P
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if s[-1] <= step: return P
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])


def _wall(m, pts, h, lod, closed=False):
    """Low stone wall along a polyline, with a wider cap stone."""
    step = 2.5 if lod == 0 else 6.0
    P = _res(list(pts) + ([list(pts[0])] if closed else []), step)
    prof = [(-WALL_W, -0.2), (WALL_W, -0.2), (WALL_W, h), (-WALL_W, h), (-WALL_W, -0.2)]
    m.sweep("stone", prof, P, z=ground, closed=True, color=STONE)
    m.sweep("stone", [(-WALL_W - 0.08, h), (WALL_W + 0.08, h), (WALL_W + 0.08, h + 0.16), (-WALL_W - 0.08, h + 0.16), (-WALL_W - 0.08, h)],
            P, z=ground, closed=True, color=STONE_CAP)


def _bed(m, cx, cy, L, lod):
    ring = [(cx - L / 2, cy - L / 2), (cx + L / 2, cy - L / 2), (cx + L / 2, cy + L / 2), (cx - L / 2, cy + L / 2)]
    m.drape("soil", shapely.Polygon(ring), dz=0.10, step=2.0)               # clears the 0.06 grass drape
    m.sweep("kerb", [(-0.08, 0.0), (0.08, 0.0), (0.08, 0.16), (-0.08, 0.16), (-0.08, 0.0)], ring + [ring[0]],
            z=lambda xs, ys: ground(xs, ys) + 0.02, closed=True, color="#a9a59b")


def _dz(cell, x, y):
    sf = surfaces(cell)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("flowerbed", .06), ("grass", .06),
                    ("wood", .06), ("yard", .06), ("parking", .0), ("bare", .0)):
        g = sf.get(cls)
        if g is not None and g.contains(shapely.Point(x, y)): return dz
    return .13


def build(cell, m, lod):
    # ---- Serdika wall remains
    for line in WALL_B + (WALL_C,):
        _wall(m, line, WALL_H, lod)
    # ---- fountain square: water in the mapped basin, gravel loop, corner beds
    inner = shapely.Polygon(BASIN).buffer(-0.35)
    m.drape("water", inner, dz=0.12, step=2.0, color="#48708c")
    m.sweep("stone", [(-0.3, -0.2), (0.3, -0.2), (0.3, 0.34), (-0.3, 0.34), (-0.3, -0.2)],
            list(BASIN) + [BASIN[0]], z=ground, closed=True, color="#b0aca2")
    m.ribbon("gravel", list(LOOP) + [LOOP[0]], LOOP_W, z=lambda xs, ys: ground(xs, ys) + 0.09)
    m.ribbon("gravel", list(PATH_S), 1.6, z=lambda xs, ys: ground(xs, ys) + 0.09)
    for x, y in CORNERS:
        _bed(m, x, y, BED, lod)


def place(cell):
    for x, y, a in BENCHES:
        yield "furniture/bench", x, y, ground(x, y) + 0.09, a, 1.0   # on the gravel loop
    for x, y, a in BATH_BENCH:
        yield "furniture/bench_iron", x, y, ground(x, y) + _dz(cell, x, y), a, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + _dz(cell, x, y), 0.0, 1.0
    for x, y in INFO + (BATH_INFO,):
        yield "furniture/info_board", x, y, ground(x, y) + _dz(cell, x, y), rng(cell, "info", x).uniform(0, 360), 1.0
    for x, y in LAMPS:
        yield "lights/lamp_park", x, y, ground(x, y) + _dz(cell, x, y), 0.0, 1.0
    for cx, cy in CORNERS:                                 # two shrubs per corner bed
        for k in (-0.6, 0.6):
            yield "trees/shrub", cx + k, cy - k * 0.5, ground(cx, cy) + 0.10, rng(cell, "shrub", cx, k).uniform(0, 360), 1.0