"""c15_12 - memorial park south of бул. Св. Георги Софийски: paved plaza with the
obelisk monument ("Паметник на загиналите военни чинове"), four generals' busts on
pedestals and three flagpoles; plus the courtyard playground (data point, no area
polygon) and worn dirt paths between the 1960-80 blocks.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString
from ks import ground, rng

STONE, STONE_D, GRANITE, BRONZE = "#a09c93", "#8f8b82", "#77736a", "#5d5342"
PLAZA_DZ, PATH_DZ, PLAY_DZ = 0.12, 0.09, 0.08

MON = (1272.8, 807.6)                                  # the monument itself
BUSTS = [(1245.7, 819.6), (1255.7, 822.9), (1279.9, 830.9), (1290.4, 834.4)]
FLAGS = [(1248.3, 802.4, 1), (1252.5, 804.2, -1), (1255.9, 806.0, 1)]
PATHS = [
    [(1228.4, 878), (1232, 870), (1236, 866)],        # playground -> 15А entrance
    [(1300, 915), (1310, 920), (1322, 924)],          # inner court
    [(1320, 935), (1330, 945), (1340, 952)],
    [(1325, 958), (1332, 975), (1336, 988)],          # toward Добрила 5
]


def build(cell, m, lod):
    r = rng(cell, "c12")

    # memorial plaza + walk through the park (2 cm+ above the grass drape)
    m.drape("paving_slab", Polygon([(1258, 800), (1288, 806), (1286, 818), (1256, 812)]), PLAZA_DZ, 4, color="#b3aea5")
    m.drape("paving_slab", Polygon([(1236, 802), (1260, 808), (1259, 812), (1235, 806)]), PLAZA_DZ - 0.01, 4, color="#b3aea5")
    _obelisk(m, MON[0], MON[1])
    for (bx, by) in BUSTS:
        _bust(m, bx, by, math.degrees(math.atan2(MON[1] - by, MON[0] - bx)))
    for (fx, fy, side) in FLAGS:
        _flagpole(m, fx, fy, side)

    # playground gravel pad (point 1228.4,881.2 has no area polygon)
    m.drape("gravel", _blob(1228.4, 881.2, 6.5, r), PLAY_DZ, 3, color="#a49778")

    # worn courtyard paths
    for pts in PATHS:
        m.drape("soil", Polygon(LineString(pts).buffer(0.65, cap_style=1)), PATH_DZ, 4, color="#a49778")


def place(cell):
    z = lambda x, y, dz=0.06: _g(x, y) + dz
    # playground set on its own gravel pad
    yield "furniture/swing", 1226.6, 880.8, z(1226.6, 880.8, PLAY_DZ), 15.0, 1.0
    yield "furniture/slide", 1230.3, 880.0, z(1230.3, 880.0, PLAY_DZ), 190.0, 1.0
    yield "furniture/spring_rider", 1228.8, 883.6, z(1228.8, 883.6, PLAY_DZ), 90.0, 1.0
    # courtyard bench + bin near 15А
    yield "furniture/bench", 1232.5, 872.5, z(1232.5, 872.5), 110.0, 1.0
    yield "furniture/bin_steel", 1226.0, 872.0, z(1226, 872), 0.0, 1.0
    # inner-court bench by the path
    yield "furniture/bench", 1335.0, 950.0, z(1335.0, 950.0), -60.0, 1.0
    yield "furniture/bin_steel", 1338.0, 947.0, z(1338, 947), 0.0, 1.0


# ---- small memorial furniture, built in place ---------------------------------

def _obelisk(m, x, y, h=7.5):
    z = _g(x, y)
    m.box("stone", (x, y, z + 0.25), (3.4, 2.6, 0.5), color=STONE)          # step 1 (hides the shared statue prop)
    m.box("stone", (x, y, z + 0.62), (2.8, 2.0, 0.24), color=STONE_D)      # step 2
    m.box("stone", (x, y, z + 1.52), (1.5, 1.1, 1.56), color=GRANITE)      # pedestal
    z0 = z + 2.3
    z1 = z0 + (h - 2.3) * 0.82
    a, b = 0.55, 0.33
    sq = [(x - a, y - a), (x + a, y - a), (x + a, y + a), (x - a, y + a)]
    tq = [(x - b, y - b), (x + b, y - b), (x + b, y + b), (x - b, y + b)]
    for i in range(4):
        j = (i + 1) % 4
        m.quad("stone", (*sq[i], z0), (*sq[j], z0), (*tq[j], z1), (*tq[i], z1), color=GRANITE)
    top = (x, y, z1 + 0.8)
    for i in range(4):
        j = (i + 1) % 4
        m.tri("stone", [(*tq[i], z1), (*tq[j], z1), top], color=GRANITE)


def _bust(m, x, y, rot):
    z = _g(x, y)
    m.box("concrete", (x, y, z + 0.60), (0.55, 0.55, 1.20), rot, color="#a5a199")   # pedestal
    m.box("metal_dark", (x, y, z + 1.20 + 0.28), (0.44, 0.30, 0.56), rot, color=BRONZE)   # chest
    m.box("metal_dark", (x, y, z + 1.20 + 0.67), (0.21, 0.22, 0.22), rot, color=BRONZE)   # head


def _flagpole(m, x, y, side=1, h=11.0):
    z = _g(x, y)
    m.box("concrete", (x, y, z + 0.15), (0.5, 0.5, 0.30), color="#a5a199")
    m.tube("metal", [(x, y, z + 0.1), (x, y, z + h)], [0.07, 0.04], 6, color="#c9c9c9")
    fz, w = z + h - 0.15, side * 0.85
    for col, dz in (("#e8e6e0", 0.0), ("#3f7d5a", -0.5), ("#c05a4a", -1.0)):
        m.quad("flat", (x + 0.05, y, fz + dz), (x + 0.05, y + w, fz + dz),
               (x + 0.05, y + w, fz + dz - 0.5), (x + 0.05, y, fz + dz - 0.5), color=col)


def _blob(cx, cy, r, rr, n=10, wob=.22):
    a0 = rr.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return Polygon(pts)


def _g(x, y):
    return float(ground(x, y))