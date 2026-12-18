"""c29_07: church annexe, the cafe Shed by the wood, garages and the reservoir.

The cafe (w826418855, "КАФЕ") gets its missing terrace: a small paved pad on the
east (façade) side with round tables, chairs and two parasols, at the wood edge.
"""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAD = sbox(4027.4, -169.8, 4033.4, -163.0)         # café east façade at x≈4026.5
TABLES = [(4029.4, -165.4), (4031.6, -168.2)]      # one under each parasol
CHAIRS = {0: ((-.75, .15), (.7, .35), (.1, -.75)), 1: ((-.7, -.4), (.65, -.3), (.05, .8))}


def _z(x, y):
    return float(ground(x, y)) + .13


def _table(m, x, y, z, r):
    m.tube("metal_dark", [(x, y, z), (x, y, z + .71)], .05, sides=8)
    ring = [(x + .38 * math.cos(2 * math.pi * i / 14), y + .38 * math.sin(2 * math.pi * i / 14)) for i in range(15)]
    m.sweep("flat", [(-.015, 0), (.015, 0), (.015, .04), (-.015, .04)], ring, closed=True,
            z=z + .71, caps=False)
    m.polygon("flat", ring, z + .75)


def _chair(m, x, y, z, rot, color):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("plastic", (x, y, z + .44), (.40, .40, .05), rot=rot, color=color)
    m.box("plastic", (x - ca * .18, y - sa * .18, z + .62), (.40, .05, .40), rot=rot, color=color)
    m.tube("metal_dark", [(x, y, z), (x, y, z + .42)], .03, sides=5)


def _parasol(m, x, y, z, color):
    m.tube("wood", [(x, y, z), (x, y, z + 2.35)], .035, sides=6)
    m.revolve("fabric", [(1.35, 0), (0, .42)], (x, y, z + 1.95), sides=10, color=color)


def build(cell, m, lod):
    cb = cell_box(cell)
    if not cb.covers(PAD.representative_point()): return
    if lod > 1: return
    r = rng(cell, "cafe")
    m.drape("paving_slab", PAD, .13, 3)
    z0 = float(ground(4030.4, -166.4)) + .13
    for i, (x, y) in enumerate(TABLES):
        _table(m, x, y, _z(x, y), r)
        for dx, dy in CHAIRS[i]:
            a = math.atan2(-dy, -dx)
            _chair(m, x + dx, y + dy, _z(x + dx, y + dy), math.degrees(a), r.choice(("#8a8f94", "#a8a294", "#7d8a92")))
    for i, (x, y) in enumerate(TABLES):
        _parasol(m, x + .12, y - .1, _z(x, y), ("#b3a98f", "#9aa2a8")[i])
    # two planters with clipped shrubs at the pad corners by the façade
    for cy in (-164.0, -169.0):
        m.box("plastic", (4028.0, cy, z0 + .25), (.5, .5, .5), color="#8f8578")
        m.box("flat", (4028.0, cy, z0 + .62), (.44, .44, .26), color="#5a6b4a")


def place(cell):
    yield from ()                                    # the terrace is built geometry, no instanced props here