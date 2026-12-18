"""c54_-1: the park edge of Druzhba NW2.

Two real things stand here: a one-storey roadside biraria ("Бирария Царското",
Тирана 12) at the footway bend, and a small parish church (Св. Въведение
Богородично) at the wood edge by the lake shore. The generic modules draw both
buildings; this file fills the empty ground around them the way people use it:
a summer terrace with pads, parasols and tables on the grass SE of the biraria
with planters along its footway side, a small wooden porch at the footway side
door, worn dirt paths from the footways to the terrace and the park furniture,
a bin by the church footway, and wood-edged flower beds along the church walls.

Sizes in metres; every spot was checked against the footway centrelines, the
trees and the lake shore, so nothing lands in a traffic lane, on a path or in
a building. lod 1 gets nothing (the terrace is read from above anyway).
"""
import math
from ks import ground, rng

PAD_DZ = 0.09      # terrace pads: 3 cm above the grass, below the 13 cm pavement
WORN_DZ = 0.085    # worn dirt shortcut on grass
WORN_W = 0.8       # worn path width
PARASOL_R = 1.5
PARASOL_Z = 2.0    # canopy underside
WOOD = "#7a5a3a"

# summer terrace SE of the biraria, between its wall and the service footway
T_TABLES = [(9050.5, -1761.8, "#9c3a2e"), (9048.6, -1761.6, "#3f6d3f")]
T_BENCH = (9052.0, -1763.5)
T_PAD_R = 0.95
# planters along the footway side of the terrace
T_PLANTERS = [(9051.7, -1762.6, 30), (9049.3, -1763.6, 30)]

# porch at the footway side of the biraria (wall A->B, outward normal WNW)
PORCH_C = (9045.65, -1748.95)          # corner A of the ring
PORCH_DIR = (-0.620, -0.785)           # A -> B, unit
PORCH_N = (-0.817, 0.577)              # outward
PORCH_U = 6.4                          # metres along the wall
PORCH_W = 3.0                          # porch width along the wall

# worn dirt paths: from a footway to the thing people walk to
WORN = [
    [(9052.8, -1759.4), (9051.2, -1760.8), (9049.6, -1761.7), (9048.6, -1761.6)],
    [(9135.5, -1748.5), (9138.0, -1746.5), (9140.8, -1744.5)],
    [(9124.0, -1724.5), (9127.0, -1721.5), (9129.5, -1720.2)],
    [(9164.8, -1661.2), (9163.2, -1660.2)],
    [(9165.2, -1661.4), (9166.0, -1662.2)],
]

# churchyard flower beds: three along the south wall, two along the east wall
BEDS = [
    (9156.5, -1673.7, 2.6, 0.7, 0), (9159.8, -1673.7, 2.6, 0.7, 0),
    (9163.1, -1673.7, 2.6, 0.7, 0), (9165.5, -1668.0, 2.4, 0.7, 90),
    (9165.5, -1671.0, 2.4, 0.7, 90),
]
FLOWERS = ["#a63d32", "#d09030", "#c9c5ba", "#8a4a6e", "#b0562e"]


def _circle(cx, cy, r, n=12):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def _rot_rect(cx, cy, L, Wd, rot):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for u, v in [(-L / 2, -Wd / 2), (L / 2, -Wd / 2), (L / 2, Wd / 2), (-L / 2, Wd / 2)]:
        out.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return out


def _worn(m, pts):
    """One worn shortcut: a ribbon per segment, each at its own ground height."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        m.ribbon("soil", [(x0, y0), (x1, y1)], WORN_W, ground(mx, my) + WORN_DZ, color="#8d7a5c")


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "c54")

    # ---- terrace pads on the grass
    for x, y in [t[:2] for t in T_TABLES] + [T_BENCH]:
        g = ground(x, y)
        rad = T_PAD_R if (x, y) != T_BENCH else 0.8
        m.prism("paving_slab", _circle(x, y, rad), g - 0.06, g + PAD_DZ, color="#b6b1a5")

    # ---- parasols and round tables, stools tucked at each table
    for x, y, col in T_TABLES:
        g = ground(x, y)
        m.tube("metal_dark", [(x, y, g), (x, y, g + 2.45)], 0.035, 6, "#6d6f72")
        m.revolve("plastic", [(0.0, PARASOL_Z + 0.4), (PARASOL_R, PARASOL_Z),
                              (PARASOL_R, PARASOL_Z - 0.06), (0.0, PARASOL_Z - 0.06)],
                  (x, y, g), 12, col)
        m.tube("metal_dark", [(x, y, g), (x, y, g + 0.74)], 0.05, 8, "#6d6f72")
        m.revolve("plastic", [(0.0, 0.74), (0.5, 0.74), (0.5, 0.79), (0.0, 0.79)],
                  (x, y, g), 12, "#d9d2c2")
        for s in (-1, 1):
            sx, sy = x + s * 0.78, y - s * 0.15
            gs = ground(sx, sy)
            m.revolve("plastic", [(0.0, 0.0), (0.16, 0.0), (0.19, 0.42), (0.19, 0.46), (0.0, 0.46)],
                      (sx, sy, gs), 8, "#8a8378")
    for x, y, rot in T_PLANTERS:
        g = ground(x, y)
        m.prism("wood", _rot_rect(x, y, 1.2, 0.4, rot), g - 0.04, g + 0.42, color=WOOD)
        m.prism("plastic", _rot_rect(x, y, 1.0, 0.3, rot), g + 0.30, g + 0.62, color="#4a6b3a")

    # ---- small wooden porch at the footway-side door
    ax, ay = PORCH_C
    dx, dy = PORCH_DIR
    nx, ny = PORCH_N
    cx, cy = ax + dx * PORCH_U + nx * 0.55, ay + dy * PORCH_U + ny * 0.55
    ang = math.degrees(math.atan2(dy, dx))
    g = ground(cx, cy)
    for s in (-1, 1):
        px = cx + dx * PORCH_W * .42 * s + nx * 0.5
        py = cy + dy * PORCH_W * .42 * s + ny * 0.5
        gp = ground(px, py)
        m.box("wood", (px, py, gp + 1.15), (0.14, 0.14, 2.3), ang, WOOD)
    m.box("wood", (cx, cy, g + 2.36), (PORCH_W + 0.5, 1.5, 0.12), ang, "#8a6a48")
    m.box("wood", (cx, cy, g + 2.47), (PORCH_W + 0.3, 1.3, 0.1), ang, WOOD)
    # fascia board along the outer roof edge so the porch reads as a roof
    fx, fy = cx + nx * 0.73, cy + ny * 0.73
    m.box("wood", (fx, fy, g + 2.28), (PORCH_W + 0.5, 0.07, 0.26), ang, "#8a6a48")

    for pts in WORN:
        _worn(m, pts)

    # ---- churchyard flower beds with wood edges
    for x, y, L, Wd, rot in BEDS:
        g = ground(x, y)
        m.prism("wood", _rot_rect(x, y, L, Wd, rot), g - 0.05, g + 0.15, color=WOOD)
        m.prism("soil", _rot_rect(x, y, L - 0.10, Wd - 0.10, rot), g - 0.05, g + 0.17, color="#5d4c36")
        for k in range(14):
            fx = x + r.uniform(-L / 2 + 0.15, L / 2 - 0.15)
            fy = y + r.uniform(-Wd / 2 + 0.12, Wd / 2 - 0.12)
            fh = r.uniform(0.10, 0.22)
            m.box("plastic", (fx, fy, g + 0.17 + fh / 2), (0.2, 0.2, fh), 0, "#4a6b3a")
            m.box("plastic", (fx, fy, g + 0.17 + fh + 0.04), (0.13, 0.13, 0.09), 0, FLOWERS[k % 5])


def place(cell):
    g = ground
    # churchyard: two benches facing the church, a bin at the footway end
    yield "furniture/bench_iron", 9166.0, -1662.0, g(9166.0, -1662.0), -131.0, 1.0
    yield "furniture/bench_iron", 9162.8, -1659.6, g(9162.8, -1659.6), -109.0, 1.0
    yield "furniture/bin_steel", 9166.8, -1660.9, g(9166.8, -1660.9), 0.0, 1.0
    # park: bench by the path bend, picnic table at the wide spot
    yield "furniture/bench_iron", 9127.0, -1721.0, g(9127.0, -1721.0), 62.0, 1.0
    yield "furniture/picnic_table", 9141.0, -1744.0, g(9141.0, -1744.0), 20.0, 1.0
    # terrace bench facing the tables
    yield "furniture/bench_iron", 9052.0, -1763.5, g(9052.0, -1763.5) + 0.09, 131.0, 1.0