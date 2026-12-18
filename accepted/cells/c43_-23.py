"""c43_-23: the big pedestrian plaza between the old apartment row (south) and the
Garitage Park office ribbon (north). Café terraces in front of Garitage 2 and 3,
concrete planters with shrubs in the plaza, extra benches and bins.

Visible parts (street renders):
  plaza    path_paved everywhere, dz +0.13; benches/bins mostly auto-placed
  tables   cafe tables r 0.37 h 0.74 with 4 chairs + parasols on two, rows along
           the south facades of Garitage 2 (y ~ -6130) and Garitage 3 (y ~ -6133)
  planters concrete boxes 1.15 x 1.15 x 0.55 with a leaf shrub and flowers
"""
import math
from ks import Mesh, Wall, D, ground, rng, surfaces
from shapely.geometry import Point

# ---------------------------------------------------------------- constants
TABLE_R, TABLE_H = 0.37, 0.74
CHAIR_W, CHAIR_S = 0.42, 0.78
PARASOL_R, PARASOL_H = 1.55, 2.42
T_G2 = [(6822.0, -6134.6), (6832.0, -6134.6), (6842.0, -6134.6), (6852.0, -6134.6), (6862.0, -6134.6)]
T_G3 = [(6918.0, -6137.0), (6930.0, -6137.0), (6942.0, -6137.0), (6954.0, -6137.0)]
PARASOLS = {1, 4, 6, 8}                     # indices into T_G2 + T_G3

PLANTER = 1.15                              # concrete planter side
PLANTERS = [(6855.0, -6162.0), (6871.0, -6155.5), (6930.0, -6166.0), (6956.0, -6155.0), (6820.0, -6158.0),
            (6830.0, -6163.0), (6846.0, -6168.0)]
FLOWER_COLORS = ("#a8687a", "#c4ad5e", "#d6d0c2", "#8f6f9e")

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "parking": 0.0, "pitch": 0.06, "playground": 0.06, "flowerbed": 0.06,
       "water": -0.6, "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06,
       "yard": 0.06, "bare": 0.0, "industrial": 0.0}
_ORDER = ("pavement", "path_paved", "cycleway", "steps", "parking", "pitch", "playground",
          "flowerbed", "water", "path_unpaved", "grass", "wood", "yard", "bare", "industrial")


def surf_z(sf, x, y, extra=0.0):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return float(ground(x, y)) + _DZ.get(k, 0.0) + extra
    return float(ground(x, y)) + 0.02 + extra


def _shrub(m, x, y, z, r, h, color="#5d7047"):
    for a in (0.0, 60.0, 120.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.quad("leaf", (x - r * c, y - r * s, z), (x + r * c, y + r * s, z),
               (x + r * c * 0.7, y + r * s * 0.7, z + h), (x - r * c * 0.7, y - r * s * 0.7, z + h),
               color, [(0, 0), (1, 0), (1, 1), (0, 1)])


def _cafe_table(m, x, y, z, rot, parasol, alt=False):
    m.revolve("metal_dark", [(0, 0.0), (0.26, 0.0), (0.26, 0.05), (0, 0.05)], (x, y, z), 10)
    m.tube("metal_dark", [(x, y, z + 0.03), (x, y, z + TABLE_H - 0.04)], 0.045, 6)
    m.revolve("flat", [(0, z + TABLE_H - 0.05), (TABLE_R, z + TABLE_H - 0.05),
                       (TABLE_R, z + TABLE_H), (0, z + TABLE_H)], (x, y, 0), 14, "#cfc9bd")
    for i in range(4):
        a = math.radians(rot + 45 + i * 90)
        cx, cy = x + CHAIR_S * math.cos(a), y + CHAIR_S * math.sin(a)
        m.box("metal", (cx, cy, z + 0.23), (CHAIR_W, CHAIR_W, 0.05), math.degrees(a), "#6d7a80")
        m.box("metal", (cx + 0.19 * math.cos(a), cy + 0.19 * math.sin(a), z + 0.46),
              (0.05, CHAIR_W, 0.42), math.degrees(a), "#6d7a80")
        for u, v in ((-0.16, -0.16), (0.16, -0.16), (0.16, 0.16), (-0.16, 0.16)):
            m.tube("metal_dark", [(cx + u, cy + v, z), (cx + u, cy + v, z + 0.21)], 0.016, 4)
    if parasol:
        m.tube("wood", [(x, y, z), (x, y, z + PARASOL_H)], 0.03, 6)
        m.revolve("fabric", [(PARASOL_R, z + PARASOL_H - 0.42), (0.06, z + PARASOL_H)],
                  (x, y, 0), 10, "#77848c" if alt else "#a85743")


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "plaza")

    # ------------------------------------------------ cafe terraces
    tables = [(x, y, 180.0) for x, y in T_G2] + [(x, y, 0.0) for x, y in T_G3]
    for i, (x, y, rot) in enumerate(tables):
        z = surf_z(sf, x, y, 0.0)
        if lod == 0:
            _cafe_table(m, x, y, z, rot, parasol=(i in PARASOLS), alt=(i % 2 == 1))
        else:
            m.box("flat", (x, y, z + TABLE_H / 2), (0.7, 0.7, TABLE_H), rot, "#cfc9bd")

    # ------------------------------------------------ concrete planters
    for px, py in PLANTERS:
        pz = surf_z(sf, px, py, 0.0)
        h = PLANTER * 0.48
        m.prism("concrete", [(px - PLANTER / 2, py - PLANTER / 2), (px + PLANTER / 2, py - PLANTER / 2),
                             (px + PLANTER / 2, py + PLANTER / 2), (px - PLANTER / 2, py + PLANTER / 2)],
                pz - 0.02, pz + h, color="#aca394", top=False, bottom=False, walls=True)
        m.polygon("soil", [(px - PLANTER / 2 + 0.08, py - PLANTER / 2 + 0.08), (px + PLANTER / 2 - 0.08, py - PLANTER / 2 + 0.08),
                           (px + PLANTER / 2 - 0.08, py + PLANTER / 2 - 0.08), (px - PLANTER / 2 + 0.08, py + PLANTER / 2 - 0.08)],
                  pz + h - 0.06, color="#6d5844")
        if lod == 0:
            _shrub(m, px, py, pz + h - 0.06, 0.52, 0.75)
            for i in range(5):
                a = r.uniform(0, 2 * math.pi); d = r.uniform(0.0, 0.4)
                fx, fy = px + d * math.cos(a), py + d * math.sin(a)
                fz = pz + h + r.uniform(0.25, 0.6)
                m.quad("flat", (fx - 0.05, fy, fz), (fx + 0.05, fy, fz), (fx, fy, fz + 0.09),
                       (fx, fy - 0.001, fz + 0.045), FLOWER_COLORS[i % len(FLOWER_COLORS)])

    # ------------------------------------------------ paving joints in front of the shops
    if lod == 0:
        for x0, x1, y in ((6815.0, 6884.0, -6131.6), (6911.0, 6982.0, -6134.0)):
            m.ribbon("paving_slab", [(x0, y), (x1, y)], 0.55,
                     lambda xs, ys: ground(xs, ys) + 0.145, "#b9b2a4")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "plazaplace")
    # benches: two facing each other across the plaza walk, one by the playground
    yield "furniture/bench", 6850.0, -6150.0, surf_z(sf, 6850.0, -6150.0), 270.0, 1.0
    yield "furniture/bench", 6850.0, -6153.2, surf_z(sf, 6850.0, -6153.2), 90.0, 1.0
    yield "furniture/bench", 6903.0, -6160.0, surf_z(sf, 6903.0, -6160.0), 200.0, 1.0
    # bins: by the terrace rows and mid-plaza
    yield "furniture/bin_steel", 6866.5, -6134.0, surf_z(sf, 6866.5, -6134.0), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 6908.0, -6139.5, surf_z(sf, 6908.0, -6139.5), r.uniform(0, 360), 1.0
    yield "furniture/bin_stone", 6846.0, -6157.0, surf_z(sf, 6846.0, -6157.0), r.uniform(0, 360), 1.0