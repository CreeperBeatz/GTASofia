"""Mladost 1A, cell c45_-6: бл. 50 / 50А / 37 / 37А / 49А, the school of 125 SU
"Проф. Боян Пенев", Дворецът on Димитър Доспевски, Верандата and the shop row on
у. "Никола Генадиев". The cell file adds what no data point auto-places: the three
flagpoles in the school yard with Bulgarian flags, a few benches for the school
yard and the block courtyards, bins by the shops. Everything else (trees, lights,
benches on mapped points, cars) comes from the props modules.
"""
import math
from ks.data import ground

# OSM flagpole points at the school entrance, in map order
FLAGPOLES = ((7347.8, -2629.1), (7345.9, -2630.9), (7343.9, -2633.1))
_WIND = (-0.87, -0.50)          # flags hang towards the WSW
POLE_H, FLAG_L, FLAG_H = 8.5, 1.6, 1.05
FLAG = ("#e9e7e1", "#2a7d4f", "#b8342c")     # white, green, red, top to bottom


def _flagpole(m, x, y, z):
    m.box("concrete", (x, y, z + .12), (.45, .45, .26), color="#b6b1a6")
    m.tube("metal", [(x, y, z + .2), (x, y, z + POLE_H)], .05, 6, color="#c0c4c6")
    dx, dy = _WIND[0] * FLAG_L, _WIND[1] * FLAG_L
    nx, ny = -dy, dx
    nl = math.hypot(nx, ny) or 1.0
    ox, oy = nx / nl * .012, ny / nl * .012              # 2.4 cm between the two faces
    for k, c in enumerate(FLAG):
        zt = z + POLE_H - .12 - k * FLAG_H / 3.0
        zb = zt - FLAG_H / 3.0
        m.quad("plastic", (x + ox, y + oy, zt), (x + dx + ox, y + dy + oy, zt),
               (x + dx + ox, y + dy + oy, zb), (x + ox, y + oy, zb), color=c)
        m.quad("plastic", (x - ox, y - oy, zb), (x + dx - ox, y + dy - oy, zb),
               (x + dx - ox, y + dy - oy, zt), (x - ox, y - oy, zt), color=c)


# paved walk along the school facade, past the flagpoles and the benches
WALK = ((7325.0, -2645.0), (7340.0, -2636.0), (7355.0, -2627.0), (7368.0, -2620.0))


def build(cell, m, lod):
    if lod > 1:
        return
    for x, y in FLAGPOLES:
        _flagpole(m, x, y, ground(x, y))
    z = lambda xs, ys: ground(xs, ys) + .13
    m.ribbon("paving_slab", WALK, 2.0, z)


# benches and bins: (name, x, y, rot deg, scale, pavement?)
_ITEMS = (
    ("furniture/bench_iron", 7352.0, -2637.0, 225, 1.0, 0),   # school yard, face the school
    ("furniture/bench_iron", 7349.5, -2640.0, 225, 1.0, 0),
    ("furniture/bench", 7292.0, -2665.0, 45, 1.0, 1),         # courtyard gap бл.50 / бл.37
    ("furniture/bench", 7300.0, -2659.0, 45, 1.0, 1),
    ("furniture/bin_steel", 7350.0, -2620.0, 0, 1.0, 1),      # school yard corner
    ("furniture/bin_steel", 7248.0, -2604.0, 0, 1.0, 1),      # gap in the shop row
    ("furniture/bike_rack", 7338.0, -2636.0, 135, 1.0, 0),
)


def place(cell):
    for name, x, y, rot, k, pav in _ITEMS:
        yield name, x, y, ground(x, y) + (.13 if pav else .06), rot, k