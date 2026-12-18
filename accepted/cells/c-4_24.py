"""c-4_24: Тенис клуб Люлин sports grounds + one village house at the west end.

Hand-made details on top of the shared ground modules:
  - a worn gravel apron around the house (its mapped yard is bare grass),
  - worn soil footpaths: house -> pitches, and the junction to the club track,
  - a worn patch where the club gate meets the track.
place(): benches, bins and a club info board around the house and the pitch entry.
Stands alone (no imports from other gen/cells files).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import Mesh, ground, rng, D

DZ = 0.16                    # above grass_dry (.09-.115) and paving (.13), below the 0.2 lane-check floor

# house w1222640984 ring (from the map data)
HOUSE = [(-2597.1, 3346.59), (-2591.3, 3334.13), (-2582.14, 3338.36), (-2587.93, 3350.82)]

# worn footpaths (centre lines, metres)
PATHS = [
    [(-2585.0, 3337.0), (-2572.0, 3333.0), (-2560.0, 3334.0), (-2550.0, 3340.0), (-2545.0, 3347.0)],   # house -> pitches
    [(-2545.0, 3347.0), (-2535.0, 3350.0), (-2524.0, 3349.5)],                                          # -> club track / gate
    [(-2560.0, 3334.0), (-2562.0, 3344.0), (-2561.0, 3352.0)],                                          # -> the two north pitches
]
GATE = (-2523.0, 3350.0)          # where the club track meets the club fence


def _draped(m, g, mat, dz=DZ, step=2.0):
    if g is not None and not g.is_empty and g.area > 0.5:
        m.drape(mat, g, dz, step=step)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    keep = box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    if lod:                                       # far: nothing but the apron, one flat colour
        _draped(m, Polygon(HOUSE).buffer(3.0).intersection(keep), "flat")
        return
    # gravel apron around the house
    _draped(m, Polygon(HOUSE).buffer(3.2).intersection(keep), "gravel")
    # worn footpaths (1 m cut: narrow ribbons must not come out chunky)
    paths = shapely.union_all([LineString(p).buffer(0.8, cap_style=2).intersection(keep) for p in PATHS])
    _draped(m, paths, "soil", DZ + 0.01, step=1.0)
    # worn patch at the club gate
    _draped(m, Point(GATE).buffer(2.6).intersection(keep), "soil", DZ + 0.01, step=1.0)


def place(cell):
    g = lambda x, y: ground(x, y) + DZ
    yield "furniture/bench", -2584.0, 3336.0, g(-2584.0, 3336.0), 118.0, 1.0     # by the house, facing the door
    yield "furniture/bench", -2548.0, 3345.0, g(-2548.0, 3345.0), 65.0, 1.0      # pitch side, watches the games
    yield "furniture/bin_steel", -2586.0, 3333.0, g(-2586.0, 3333.0), 0.0, 1.0   # house corner
    yield "furniture/bin_steel", -2556.0, 3333.0, g(-2556.0, 3333.0), 0.0, 1.0   # footpath junction
    yield "furniture/info_board", -2586.5, 3334.5, g(-2586.5, 3334.5), 300.0, 1.0  # club board by the house