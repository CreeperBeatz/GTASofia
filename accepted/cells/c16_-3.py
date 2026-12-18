"""c16_-3: the park shop on Nikolai Krushkin-Cholaka, the garage rows behind the
parking, and the Panoramno lake at the end of the footpath.

The shop front gets two low concrete flower beds flanking the entrance (build), and
the lake end of the path gets the rest the data already hints at: a picnic table by
the two mapped benches, bins at the bench row and at the trail head, the info board
where the footpath meets the pavement, and a bench facing the shop front.
"""
import math
from ks import D, ground, rng

BEDS = ((1446.5, -2076.8, 8), (1453.5, -2076.8, -6))   # x, y, rotation: flanking the shop door
BL, BW, BH = 1.9, 0.95, 0.30        # bed length, width, curb height, m
CURB = "#a19d92"
SOIL = "#55422e"
FLOW = ["#a84a36", "#c0a04a", "#c9c2b4", "#8f9aa5", "#b9cfb4"]
STEM = "#5c6a48"


def _ring(x, y, ca, sa, l, w):
    return [(x + u * ca - v * sa, y + u * sa + v * ca)
            for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))]


def _bed(m, x, y, rot, r, lod):
    z = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.prism("concrete", _ring(x, y, ca, sa, BL, BW), z - 0.06, z + BH,
            holes=[_ring(x, y, ca, sa, BL - 0.24, BW - 0.24)], color=CURB)
    if lod > 0:
        return
    m.polygon("soil", _ring(x, y, ca, sa, BL - 0.24, BW - 0.24), z + BH - 0.06, color=SOIL)
    # low shrub mounds so the bed reads as planted from across the pavement
    for i in range(6):
        u = -BL / 2 + 0.28 + i * (BL - 0.56) / 5 + r.uniform(-0.05, 0.05)
        v = r.uniform(-BW / 2 + 0.2, BW / 2 - 0.2)
        fx, fy = x + u * ca - v * sa, y + u * sa + v * ca
        h = r.uniform(0.14, 0.24)
        m.box("leaf", (fx, fy, z + BH - 0.06 + h / 2), (0.3, 0.24, h), rot, r.choice(["#5f7048", "#6a7a50", "#57663f"]))
    for _ in range(14):
        u, v = r.uniform(-BL / 2 + 0.2, BL / 2 - 0.2), r.uniform(-BW / 2 + 0.16, BW / 2 - 0.16)
        fx, fy = x + u * ca - v * sa, y + u * sa + v * ca
        h = r.uniform(0.3, 0.48)
        m.tube("leaf", [(fx, fy, z + BH - 0.06), (fx, fy, z + BH - 0.06 + h)], 0.014, 4, STEM)
        m.box("flat", (fx, fy, z + BH - 0.03 + h), (0.12, 0.12, 0.09), color=r.choice(FLOW))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "beds")
    for x, y, rot in BEDS:
        _bed(m, x, y, rot, r, lod)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/picnic_table", 1556.0, -2112.0, 25),   # lake end of the path, by the mapped benches
        ("furniture/bin_steel", 1588.0, -2050.0, 0),       # by the four mapped benches
        ("furniture/bin_steel", 1452.0, -2064.0, 0),       # trail head by the shop
        ("furniture/info_board", 1466.0, -2044.0, 90),     # footpath meets the pavement
        ("furniture/bench", 1443.0, -2078.0, 90),          # shop front, faces the pavement
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()