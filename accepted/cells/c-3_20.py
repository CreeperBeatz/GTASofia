"""c-3_20: the hillside edge where the farm / warehouse group meets the forest.

The shared modules leave the working yard empty: a worn dirt track from the cell
edge (the service road ends just south, over the border) along the loading wall,
wear in front of the south door, and a bin or two by the wall.
"""
import math
from ks import D, ground, rng

SOIL_DZ = .085
SOIL = "#a89877"


def build(cell, m, lod):
    if lod: return
    # worn track: over the border from the service road, up along the west (loading) wall
    m.ribbon("soil", [(-2207.4, 2398.3), (-2206.2, 2400.8), (-2205.4, 2404.0),
                      (-2205.2, 2408.0), (-2205.4, 2412.0)], 1.0,
             lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)
    # wear in front of the south loading door
    m.ribbon("soil", [(-2200.6, 2398.25), (-2200.6, 2399.4), (-2201.2, 2400.6)], 1.3,
             lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)
    # the hall archetype leaves the working faces blank (its door branch never fires
    # on a plinthed hall): hang an external sliding loading door on the south face
    # and a man door on the west face, both standing a hand's width off the wall.
    dx, dy = 0.99992, 0.01223                      # along the south face (ccw, out = -n)
    nx, ny = 0.01223, -0.99992
    cx, cy = -2200.6, 2398.65
    zb = float(ground(cx, cy)) - 0.05
    m.box("metal", (cx + nx * 0.01, cy + ny * 0.01, zb + 1.05), (3.0, 0.12, 2.1),
          rot=math.degrees(math.atan2(dy, dx)), color="#6a6f6c")
    m.tube("metal", [(cx - dx * 2.1 + nx * 0.07, cy - dy * 2.1 + ny * 0.07, zb + 2.18),
                     (cx + dx * 2.1 + nx * 0.07, cy + dy * 2.1 + ny * 0.07, zb + 2.18)],
           0.035, sides=6, color="#8e8b83")
    m.box("concrete", (cx + nx * 0.20, cy + ny * 0.20, zb + 2.32), (3.4, 0.5, 0.08),
          rot=math.degrees(math.atan2(dy, dx)), color="#a5a199")
    # man door, west face
    wx, wy = -2204.02, 2401.5
    wxn, wyn = -0.99994, -0.0113
    zb = float(ground(wx, wy)) - 0.05
    m.box("metal", (wx - wxn * 0.03, wy - wyn * 0.03, zb + 1.0), (0.95, 0.1, 2.0),
          rot=89.4, color="#6d5a4a")


def place(cell):
    r = rng(cell, "yard")
    yield "furniture/bin_steel", -2199.8, 2398.35, ground(-2199.8, 2398.35), r.uniform(60, 120), 1.0
    yield "furniture/bin_stone", -2204.8, 2410.6, ground(-2204.8, 2410.6), r.uniform(0, 360), 1.0