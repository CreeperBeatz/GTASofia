"""c11_07 cell details: flagpole on the ЧЕСУ school yard, bike racks and benches by the
school entrance, a small park corner (benches, picnic tables, shrubs) east of the Гребенец row."""
import math
from ks import Mesh, ground, rng

SCHOOL_YARD = (430.0, -192.0)     # open strip between the school and the south pavement
FLAG_H = 6.0
# Bulgarian tricolour, hung from the pole top, 1.6 m long, stripes 0.35 m
FLAG = ("#f2f1ec", "#2e7d4f", "#b33a3a")
STRIPE = 0.35
FLAG_L = 1.6

BIKE_RACKS = [(450.0, -174.0, 0.0), (453.5, -174.2, 0.0)]
SCHOOL_BENCHES = [(420.0, -186.0, 180.0), (456.0, -174.0, 90.0)]

PARK_BENCHES = [(578.0, -18.0, 180.0), (578.0, -36.0, 180.0), (566.0, -8.0, 225.0)]
PARK_TABLES = [(588.0, -26.0), (571.0, -30.0)]
PARK_SHRUBS = [(596.0, -12.0), (596.5, -20.0), (595.5, -31.0), (596.0, -40.0)]


def build(cell, m, lod):
    if cell != "c11_07":
        return
    x, y = SCHOOL_YARD
    z = float(ground(x, y))
    # concrete base + steel flagpole
    m.box("concrete", (x, y, z + 0.15), (0.5, 0.5, 0.3), bottom=False)
    m.tube("metal", [(x, y, z), (x, y, z + FLAG_H)], 0.045, sides=8)
    # tricolour flag hanging at the top, slightly tilted by the wind
    r = rng("c11_07", "flag")
    tilt = r.uniform(0.05, 0.18)
    x2 = x + FLAG_L
    for i, col in enumerate(FLAG):
        zt = z + FLAG_H - 0.15 - i * STRIPE
        zb = zt - STRIPE
        m.quad("fabric", (x + 0.05, y, zt), (x2, y, zt - tilt), (x2, y, zb - tilt), (x + 0.05, y, zb), color=col)


def place(cell):
    if cell != "c11_07":
        return
    for x, y, rot in BIKE_RACKS:
        yield "furniture/bike_rack", x, y, float(ground(x, y)) + 0.13, rot, 1.0
    for x, y, rot in SCHOOL_BENCHES:
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.13, rot + rng(x, y, "sb").uniform(-4, 4), 0.95
    for x, y, rot in PARK_BENCHES:
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.06, rot + rng(x, y, "pb").uniform(-6, 6), 0.95
    for x, y in PARK_TABLES:
        yield "furniture/picnic_table", x, y, float(ground(x, y)) + 0.06, rng(x, y, "pt").uniform(0, 180), 1.0
    for x, y in PARK_SHRUBS:
        r = rng(x, y, "shrub")
        yield "trees/shrub", x, y, float(ground(x, y)) + 0.06, r.uniform(0, 360), 0.9 + 0.3 * r.random()