"""c24_16 - Ген. Гурко / Раковски / Караджа (Garibaldy, center):
- the yard between the blocks: a worn slab path clipped to the open ground
  (never through the blocks or the drive), a small wire-fenced garden with
  planter beds, benches and bins (the everyday courtyard life of the quarter);
- the little park S of Раковски 106: round planters, benches, the mapped
  sculpture "Гилзи" on a pedestal, an info board;
- the car park by the park: stone bollards at the corners, a bin;
- cafe tables on the pavement for "Синият лъв" (Иван Вазов 6) and "Мemento"
  (Раковски 106).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces

BRONZE = "#4d463c"
STONE = "#c7c0b0"
STONE_D = "#a8a191"
SOIL = "#6b5844"
HEDGE = "#4c6b45"
WIRE = "#77716a"
WOOD = "#8a6a48"
METAL = "#5b6770"

GARDEN = (3037.0, 1690.0, 5.0, 3.4)                # x, y, sx, sy of the little fenced garden
GILZI = (3148.37, 1720.26)                         # the mapped sculpture point
PLANTERS = ((3136.5, 1730.5), (3157.0, 1747.5))
COURT_PATH = [(3045.0, 1694.0), (3045.5, 1706.0), (3047.0, 1718.0), (3053.0, 1726.0), (3061.0, 1731.0)]
PARK_PATH = [(3132.0, 1714.0), (3134.0, 1724.0), (3136.5, 1730.5), (3146.0, 1740.0), (3157.0, 1747.5)]


def _z(x, y, sur, paved=0.13, plain=0.02):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "steps"):
        g = sur.get(k)
        if g is not None and g.contains(p):
            return ground(x, y) + paved
    return ground(x, y) + plain


def _court_path(m, step):
    """Worn slab path across the yard. Clipped so it never enters a block; it
    may cross the drive (pedestrians wear a crossing into the asphalt)."""
    corridor = LineString(COURT_PATH).buffer(0.9, cap_style=2, join_style=2)
    bx = sbox(*D.cells["c24_16"]["bounds"]).buffer(10)
    cuts = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    path = corridor.difference(shapely.union_all(cuts))
    for part in shapely.get_parts(path):
        if part.geom_type == "Polygon" and part.area > 1.0:
            m.drape("paving_slab", part, 0.10, step, "#b3ada0")


def _fenced_garden(m, x, y, sx, sy):
    """Low wire fence (posts + 3 rails) round a small garden with soil and shrubs."""
    hw, hh = sx / 2, sy / 2
    corners = [(x - hw, y - hh), (x + hw, y - hh), (x + hw, y + hh), (x - hw, y + hh)]
    m.drape("soil", Polygon([(x - hw + .15, y - hh + .15), (x + hw - .15, y - hh + .15),
                             (x + hw - .15, y + hh - .15), (x - hw + .15, y + hh - .15)]), 0.04, 2.0, "#8a7355")
    r = rng("c24_16", "garden")
    for k in range(4):
        p, q = corners[k], corners[(k + 1) % 4]
        L = math.dist(p, q); n = max(2, round(L / 1.6))
        for i in range(n):
            t = i / n
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.box("metal_dark", (px, py, ground(px, py) + 0.47), (0.06, 0.06, 0.94), color=WIRE)
        for h in (0.35, 0.62, 0.88):
            pts = [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)]
            m.tube("metal", pts, 0.012, 4, WIRE)
    for i in range(5):                                            # shrubs in the beds
        px = x - hw + 0.8 + i * (sx - 1.6) / 4
        py = y + (0.5 if i % 2 else -0.5)
        m.box("hedge", (px, py, ground(px, py) + 0.45), (0.9, 0.9, 0.8),
              color="#5d7a4a" if r.random() < 0.6 else "#6f8a55")


def _round_planter(m, x, y, r=1.1):
    """Circular stone planter with a shrub ball."""
    gz = ground(x, y)
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]]
    m.prism("stone", ring, gz - 0.1, gz + 0.4, color=STONE, top_color=STONE_D)
    m.drape("soil", Point(x, y).buffer(r - 0.18), 0.42, 2.0, SOIL)
    m.box("hedge", (x, y, gz + 0.72), (1.5, 1.5, 0.7), color=HEDGE)


def _cafe_table(m, x, y, rot):
    """Small round cafe table with two chairs (Sofia pavement café)."""
    z = ground(x, y)
    m.revolve("metal", [(0.001, 0.0), (0.24, 0.015), (0.05, 0.03), (0.04, 0.70), (0.33, 0.72), (0.33, 0.76)],
              (x, y, z), 10, "#9aa0a2")
    for s in (-1, 1):
        cx, cy = x + s * 0.62 * math.cos(math.radians(rot)), y + s * 0.62 * math.sin(math.radians(rot))
        m.box("wood", (cx, cy, ground(cx, cy) + 0.44), (0.38, 0.36, 0.05), rot=rot + 90, color=WOOD)
        m.box("wood", (cx + s * 0.17 * math.cos(math.radians(rot)), cy + s * 0.17 * math.sin(math.radians(rot)),
                       ground(cx, cy) + 0.68), (0.05, 0.36, 0.44), rot=rot + 90, color=WOOD)
        for u, v in ((-0.15, -0.14), (0.15, -0.14), (-0.15, 0.14), (0.15, 0.14)):
            lx = cx + u * math.cos(math.radians(rot + 90)) - v * math.sin(math.radians(rot + 90))
            ly = cy + u * math.sin(math.radians(rot + 90)) + v * math.cos(math.radians(rot + 90))
            m.box("metal_dark", (lx, ly, ground(cx, cy) + 0.21), (0.035, 0.035, 0.42), color=WIRE)


def _gilzi(m, x, y):
    """The mapped sculpture 'Гилзи': stone pedestal with a folded bronze figure."""
    z = ground(x, y)
    m.box("stone", (x, y, z + 0.45), (0.7, 0.7, 0.9), color=STONE_D)
    m.box("stone", (x, y, z + 0.93), (0.84, 0.84, 0.07), color=STONE)
    m.box("metal_dark", (x, y, z + 1.35), (0.34, 0.22, 0.78), rot=25, color=BRONZE)
    m.box("metal_dark", (x + 0.10, y - 0.06, z + 1.82), (0.5, 0.16, 0.22), rot=-15, color=BRONZE)
    m.box("metal_dark", (x - 0.05, y + 0.05, z + 1.02), (0.2, 0.2, 0.3), rot=40, color=BRONZE)


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    _court_path(m, step)
    if lod != 0:
        return
    m.ribbon("paving_slab", PARK_PATH, 1.6, lambda xs, ys: ground(xs, ys) + 0.10, color="#b3ada0")
    _fenced_garden(m, *GARDEN)
    for (px, py) in PLANTERS:
        _round_planter(m, px, py)
    _gilzi(m, *GILZI)
    for (tx, ty, rot) in ((3114.6, 1790.3, 20.0), (3116.6, 1791.2, -30.0), (3112.6, 1712.9, 60.0)):
        _cafe_table(m, tx, ty, rot)


def place(cell):
    sur = surfaces(cell)
    B = lambda x, y, rot: ("furniture/bench_iron", x, y, round(_z(x, y, sur), 2), rot, 1.0)
    T = lambda x, y: ("furniture/bin_steel", x, y, round(ground(x, y) + 0.02, 2), 0.0, 1.0)
    Bl = lambda x, y, rot: ("furniture/bollard_stone", x, y, round(_z(x, y, sur), 2), rot, 1.0)
    # yard between the blocks
    yield B(3045.0, 1724.0, 180.0)
    yield B(3085.0, 1716.0, 90.0)
    yield T(3045.0, 1696.0)
    yield T(3089.0, 1724.0)
    yield ("furniture/bike_rack", 3061.0, 1732.0, round(ground(3061.0, 1732.0) + 0.02, 2), 120.0, 1.0)
    # park
    yield B(3133.5, 1721.0, 200.0)
    yield B(3143.0, 1735.0, 210.0)
    yield B(3152.0, 1752.0, 30.0)
    yield B(3131.0, 1757.0, 20.0)
    yield ("furniture/info_board", 3133.0, 1713.0, round(ground(3133.0, 1713.0) + 0.13, 2), 200.0, 1.0)
    yield T(3137.0, 1728.0)
    yield T(3155.0, 1750.0)
    # car park corners
    yield Bl(3067.5, 1779.5, 0.0)
    yield Bl(3103.8, 1745.5, 0.0)
    yield Bl(3124.5, 1758.5, 0.0)
    yield T(3121.0, 1762.0)