"""c42_-23: the pocket park with the two merged ponds west of Garitage Park 1,
the paved plaza in front of it, a cafe terrace by the west facade, worn gravel
paths through the grass and a few round flower beds.

Visible parts (from the street renders):
  pond   water surface at dz -0.6, bounds ~[6685.7,-6163.8 .. 6703.1,-6147.6]
  fountain stone island in the pond, r 1.3 m, column to +1.1 m, thin water jet
  tables cafe tables (r 0.37, h 0.75) with 4 chairs, muted parasols on two
  paths worn gravel ribbons 1.4 m wide, dz +0.09 over the grass
  beds   round flower beds r 1.3 m: soil disc, concrete kerb ring, leaf shrubs
"""
import math
from ks import Mesh, Wall, D, ground, rng, surfaces
from shapely.geometry import Point

# ---------------------------------------------------------------- constants
POND_C = (6696.0, -6160.0)                  # fountain spot: open water SE of the footbridge (w1126178648 crosses the pond)
ISLAND_R, ISLAND_TOP = 1.5, 1.15            # fountain island: radius, top above water (over the 0.13 promenade)
COLUMN_TOP = 1.9                            # fountain column top above water
JET_R, JET_TOP = 0.07, 2.9                  # water jet

TABLE_R, TABLE_H = 0.37, 0.74               # cafe table top radius / height
CHAIR_W, CHAIR_S = 0.42, 0.78               # chair width, distance from table axis
PARASOL_R, PARASOL_H = 1.55, 2.42           # parasol canopy radius / apex height
CAFE_W = [(6712.0, -6084.0), (6712.0, -6094.0), (6712.0, -6104.0), (6712.0, -6112.0)]   # west facade row
CAFE_N = [(6727.0, -6066.3), (6735.0, -6066.3), (6743.0, -6066.3), (6751.0, -6066.3)]   # north forecourt pavement
PARASOLS = {1, 5}                           # which tables get a parasol (index into the merged list)

PATH_W = 1.2                                # worn gravel path width
PATHS = [                                   # worn paths through the grass
    [(6706.0, -6150.5), (6700.0, -6147.8), (6693.0, -6146.6), (6687.5, -6147.6), (6684.0, -6150.0), (6683.0, -6154.5)],
    [(6683.0, -6154.5), (6682.6, -6159.0), (6684.5, -6163.0)],
    [(6680.5, -6143.0), (6686.0, -6142.2), (6692.0, -6141.5), (6698.0, -6143.0), (6703.0, -6146.0)],
]

BEDS = [(6722.0, -6145.5), (6742.0, -6143.5), (6762.0, -6145.5), (6700.5, -6139.0)]   # flower bed centres
BED_R = 1.3                                 # bed radius
FLOWER_COLORS = ("#a8687a", "#c4ad5e", "#d6d0c2", "#8f6f9e")

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "parking": 0.0, "pitch": 0.06, "playground": 0.06, "flowerbed": 0.06,
       "water": -0.6, "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06,
       "yard": 0.06, "bare": 0.0, "industrial": 0.0}
_ORDER = ("pavement", "path_paved", "cycleway", "steps", "parking", "pitch", "playground",
          "flowerbed", "water", "path_unpaved", "grass", "wood", "yard", "bare", "industrial")


def surf_z(sf, x, y, extra=0.0):
    """ground + the surface class height at (x, y) + extra"""
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return float(ground(x, y)) + _DZ.get(k, 0.0) + extra
    return float(ground(x, y)) + 0.02 + extra


def _shrub(m, x, y, z, r, h, color="#5d7047"):
    """small ornamental shrub: three crossed leaf cards"""
    for a in (0.0, 60.0, 120.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.quad("leaf", (x - r * c, y - r * s, z), (x + r * c, y + r * s, z),
               (x + r * c * 0.7, y + r * s * 0.7, z + h), (x - r * c * 0.7, y - r * s * 0.7, z + h),
               color, [(0, 0), (1, 0), (1, 1), (0, 1)])


def _cafe_table(m, x, y, z, r, parasol=False, rot=0.0, alt=False):
    """round cafe table with 4 chairs, optional parasol; rot turns the chairs"""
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
    r = rng(cell, "park")

    # ------------------------------------------------ pond fountain
    wx, wy = POND_C
    wz = float(ground(wx, wy)) - 0.6                     # water surface
    m.revolve("stone", [(0, wz - 0.25), (ISLAND_R + 0.12, wz - 0.25), (ISLAND_R + 0.12, wz + ISLAND_TOP),
                        (0, wz + ISLAND_TOP)], (wx, wy, 0), 16, "#b7b0a2")
    m.revolve("stone", [(0, wz + ISLAND_TOP), (0.55, wz + ISLAND_TOP), (0.42, wz + ISLAND_TOP + 0.12),
                        (0, wz + ISLAND_TOP + 0.12)], (wx, wy, 0), 12, "#a9a294")
    top = wz + COLUMN_TOP
    m.tube("stone", [(wx, wy, wz + ISLAND_TOP), (wx, wy, top)], 0.14, 8, "#9d968a")
    m.revolve("stone", [(0.3, top - 0.1), (0.34, top - 0.02), (0.1, top + 0.06), (0, top + 0.06)], (wx, wy, 0), 12, "#9d968a")
    if lod == 0:                                        # jet + falling water sheet
        m.tube("water", [(wx, wy, top + 0.05), (wx, wy, float(ground(wx, wy)) + JET_TOP)], JET_R, 5, "#e6f0f4")
        for i in range(6):
            a = r.uniform(0, 2 * math.pi)
            m.tube("water", [(wx, wy, float(ground(wx, wy)) + JET_TOP - 0.05),
                             (wx + 0.28 * math.cos(a), wy + 0.28 * math.sin(a), wz + 0.06)], 0.02, 4, "#dce9ee")
        for i in range(8):                              # ripple rings on the pond
            a = r.uniform(0, 2 * math.pi); d = r.uniform(1.8, 4.5)
            m.tube("water", [(wx + d * math.cos(a), wy + d * math.sin(a), wz + 0.015),
                             (wx + (d + 0.5) * math.cos(a), wy + (d + 0.5) * math.sin(a), wz + 0.015)],
                   0.012, 3, "#cfe0e6", caps=False)

    # ------------------------------------------------ cafe terrace
    tables = [(x, y, 0.0) for x, y in CAFE_W] + [(x, y, 90.0) for x, y in CAFE_N]
    for i, (x, y, rot) in enumerate(tables):
        z = surf_z(sf, x, y, 0.0)
        if lod == 0:
            _cafe_table(m, x, y, z, TABLE_R, parasol=(i in PARASOLS), rot=rot, alt=(i % 2 == 1))
        else:
            m.box("flat", (x, y, z + TABLE_H / 2), (0.7, 0.7, TABLE_H), rot, "#cfc9bd")

    # ------------------------------------------------ worn gravel paths
    for pts in PATHS:
        m.ribbon("gravel", pts, PATH_W, lambda xs, ys: ground(xs, ys) + 0.09, "#cbc2ac")

    # ------------------------------------------------ flower beds
    for bx, by in BEDS:
        bz = surf_z(sf, bx, by)
        ring = [(bx + BED_R * math.cos(a), by + BED_R * math.sin(a)) for a in
                [i * math.pi / 8 for i in range(16)]]
        m.polygon("soil", ring, bz + 0.045, color="#6d5844")
        if lod == 0:
            m.revolve("concrete", [(BED_R, bz), (BED_R + 0.12, bz), (BED_R + 0.12, bz + 0.16), (BED_R, bz + 0.16)],
                      (bx, by, 0), 16, "#b5ac9c")
            for i in range(3):
                a = r.uniform(0, 2 * math.pi); d = r.uniform(0.0, BED_R - 0.55)
                _shrub(m, bx + d * math.cos(a), by + d * math.sin(a), bz + 0.05,
                       r.uniform(0.3, 0.45), r.uniform(0.35, 0.55))
            for i in range(7):                          # a few flowers on the shrubs
                a = r.uniform(0, 2 * math.pi); d = r.uniform(0.0, BED_R - 0.4)
                fx, fy = bx + d * math.cos(a), by + d * math.sin(a)
                fz = bz + r.uniform(0.3, 0.55)
                m.quad("flat", (fx - 0.05, fy, fz), (fx + 0.05, fy, fz), (fx, fy, fz + 0.09),
                       (fx, fy - 0.001, fz + 0.045), FLOWER_COLORS[i % len(FLOWER_COLORS)])

    # ------------------------------------------------ a couple of stone sets near the pond
    if lod == 0:
        for i in range(5):                              # stepping stones plaza -> pond bank
            t = i / 4.0
            sx = 6706.0 + (6700.5 - 6706.0) * t + r.uniform(-0.2, 0.2)
            sy = -6151.0 + (-6147.0 + 6151.0) * t + r.uniform(-0.2, 0.2)
            sz = surf_z(sf, sx, sy, 0.0)
            m.prism("stone", [(sx - 0.3, sy - 0.24), (sx + 0.32, sy - 0.2), (sx + 0.28, sy + 0.24), (sx - 0.26, sy + 0.2)],
                    sz - 0.02, sz + 0.05, color="#b3aa9a", top=True, bottom=False, walls=True)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "parkplace")
    # extra benches: one by the pond looking at the water, one at the quiet west corner
    for x, y, want in ((6706.5, -6149.0, POND_C), (6684.0, -6157.5, (6694.0, -6155.0))):
        rot = math.degrees(math.atan2(want[1] - y, want[0] - x))   # sitter looks at the water
        yield "furniture/bench", x, y, surf_z(sf, x, y), rot, 1.0
    yield "furniture/bench", 6712.6, -6117.0, surf_z(sf, 6712.6, -6117.0), 200.0, 1.0
    # bins where people sit
    yield "furniture/bin_steel", 6689.0, -6142.8, surf_z(sf, 6689.0, -6142.8), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 6740.5, -6154.8, surf_z(sf, 6740.5, -6154.8), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 6727.5, -6069.8, surf_z(sf, 6727.5, -6069.8), r.uniform(0, 360), 1.0