"""c15_-1: the north end of the estate where Yuhen park starts: the little house by
the mapped playground point, the planted plaza with its stair, and the bus stop on
Lui Aier.

The playground point falls inside the little house's footprint, so the play corner
is built by hand here: a wooden sand pit with stepping stones from the footway,
the swing and a bench for the parents (place), plus bins at the foot of the stair
and on the plaza where the generic modules leave grass empty.
"""
import math
from ks import D, ground, rng

PIT = (1208.0, -1729.0)   # sand pit centre, on the grass south of the house
SIDE = 3.0                # outer side of the pit frame, m
BOARD_T = 0.12            # board thickness
BOARD_H = 0.34            # board height above ground
WOOD = "#8a6a42"
SAND = "#cbb98f"
STONE = "#a7a29a"
# stepping stones from the footway edge to the pit
STONES = ((1215.0, -1734.0), (1213.2, -1732.7), (1211.4, -1731.4), (1209.8, -1730.2))


def _sandpit(m, x, y):
    z = ground(x, y)
    h = SIDE / 2 - BOARD_T / 2
    for cx, cy, sx, sy in ((x, y - h, SIDE, BOARD_T), (x, y + h, SIDE, BOARD_T),
                           (x - h, y, BOARD_T, SIDE - 2 * BOARD_T), (x + h, y, BOARD_T, SIDE - 2 * BOARD_T)):
        m.box("wood", (cx, cy, z + BOARD_H / 2 - 0.08), (sx, sy, BOARD_H + 0.16), color=WOOD)
    m.box("sand", (x, y, z + 0.10), (SIDE - 2 * BOARD_T, SIDE - 2 * BOARD_T, 0.26), color=SAND)


def _stone(m, x, y):
    z = ground(x, y)
    ring = [(x + 0.30 * math.cos(2 * math.pi * k / 7), y + 0.30 * math.sin(2 * math.pi * k / 7))
            for k in range(7)]
    m.prism("concrete", ring, z - 0.03, z + 0.06, color=STONE)


def build(cell, m, lod):
    if lod > 1:
        return
    _sandpit(m, *PIT)
    if lod == 0:
        for x, y in STONES:
            _stone(m, x, y)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/swing", 1210.0, -1727.0, 200),       # play corner, faces the pit
        ("furniture/bench", 1204.0, -1725.0, 300),       # parents' seat by the house
        ("furniture/bin_steel", 1330.0, -1707.0, 0),     # foot of the stair to the plaza
        ("furniture/bin_steel", 1352.0, -1660.0, 0),     # edge of the planted plaza
        ("furniture/bench", 1226.0, -1636.0, 285),       # bus stop on Lui Aier, faces the road
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()