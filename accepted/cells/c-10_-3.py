"""c-10_-3 Knizhevo west: churchyard of Sv. Prorok Iliya, school yard, boulevard shops.
Street-level details the ground modules do not know: a paved plaza under the monument
with planters at the gate, the cafe terrace of the restaurant-gardina, a flag pole in
the school yard, benches and bins on the pavement and in the yards."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, kit

MON = (-3764.3, -2046.4)            # monument " fallen soldiers of Knizhevo"
PLAZA_R = 5.0
GATE = (-3770.3, -2044.4)
FLAG = (-3772.0, -2183.0)           # school yard, north of the building
TERRACE = [(-3694.0, -2044.5, 10), (-3690.0, -2045.5, 70), (-3687.0, -2043.5, 130)]

def _ring(cx, cy, r, n, r2=None):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = r if r2 is None else r + (r2 - r) * ((i * 37) % 11) / 11.0
        out.append((cx + k * math.cos(a), cy + k * math.sin(a)))
    return out

def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "street")
    # ---- churchyard: paved plaza under the monument, above the grass drape
    m.drape("paving", Polygon(_ring(MON[0], MON[1], PLAZA_R, 16)), 0.13, 2.0)
    if lod: return
    # two planters flanking the gate, on the plaza rim
    for a in (200, 250):
        x = MON[0] + (PLAZA_R - .6) * math.cos(math.radians(a)); y = MON[1] + (PLAZA_R - .6) * math.sin(math.radians(a))
        kit.add(m, "prop/planter", 0, (x, y, ground(x, y) + .13), a + 90)
    # ---- cafe terrace of the restaurant-gardina, on the west side of the house
    for tx, ty, rot in TERRACE:
        z = ground(tx, ty) + .13
        kit.add(m, "prop/table", 0, (tx, ty, z), rot)
        for k in range(4):
            aa = math.radians(rot + 90 * k)
            kit.add(m, "prop/chair", 0, (tx + 1.1 * math.cos(aa), ty + 1.1 * math.sin(aa), z), rot + 90 * k + 180)
    kit.add(m, "prop/planter_b", 0, (-3696.5, -2043.0, ground(-3696.5, -2043.0) + .13), 200)
    kit.add(m, "prop/planter_b", 0, (-3685.5, -2041.5, ground(-3685.5, -2041.5) + .13), 20)
    # ---- school yard: flag pole on a small concrete pad
    m.drape("concrete", Polygon(_ring(FLAG[0], FLAG[1], 1.4, 10)), 0.13, 2.0)
    zf = ground(FLAG[0], FLAG[1])
    m.tube("metal", [(FLAG[0], FLAG[1], zf + .1), (FLAG[0], FLAG[1], zf + 8.0)], .05, 6)
    m.tube("metal", [(FLAG[0], FLAG[1], zf + 7.6), (FLAG[0] + .02, FLAG[1] + .9, zf + 7.3)], .015, 4)

def place(cell):
    g = ground
    def plaza(x, y):
        return g(x, y) + (.13 if math.hypot(x - MON[0], y - MON[1]) < PLAZA_R else .06)
    for name, x, y, rot, dz in (
        ("furniture/bench", -3768.5, -2046.0, 0, None),          # towards the monument
        ("furniture/bench", -3764.0, -2050.6, 90, None),
        ("furniture/bench", -3759.9, -2046.6, 180, None),
        ("furniture/bench", -3764.6, -2042.2, 270, None),
        ("furniture/bin_steel", -3762.4, -2043.4, 30, None),
        ("furniture/bollard", -3771.5, -2043.7, 0, .06),         # gate of the churchyard
        ("furniture/bollard", -3769.3, -2045.1, 0, .06),
        ("furniture/bench", -3770.0, -2180.0, 0, .06),           # school yard
        ("furniture/bench", -3766.0, -2178.5, 90, .06),
        ("furniture/info_board", -3763.0, -2177.0, 90, .06),
        ("furniture/bin_steel", -3768.0, -2182.0, 0, .06),
        ("furniture/bench", -3745.0, -2037.6, 180, .13),         # boulevard pavement
        ("furniture/bench", -3752.0, -2038.8, 180, .13),
    ):
        yield name, x, y, g(x, y) + (plaza(x, y) - g(x, y) if dz is None else dz), rot, 1.0