"""c15_10 - ВМА hospital campus (Институтска МБАЛ): worn service paths between the
blocks, concrete entrance pads, a couple of benches and bins for the courtyard.
Ground here is a working hospital yard: dirt/gravel, not a plaza.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString
from ks import ground, rng

# heights above terrain: yard/grass drape at +.06, worn paths +.085, pads +.16
PATH_DZ, PAD_DZ = 0.085, 0.10


def build(cell, m, lod):
    # worn paths: gates and shelters towards the institutes they serve
    paths = [
        [(1209.3, 530.6), (1240, 520), (1269.2, 509.4), (1292, 492), (1318, 470)],  # main gate -> yard -> 2fl wing
        [(1203.5, 482.7), (1238, 470), (1262, 462), (1283, 452)],                    # lift gate -> service blocks
        [(1246, 566), (1283, 562), (1305, 566)],                                     # in front of the main hospital
        [(1222, 483), (1240, 495), (1259, 485)],                                     # m16 -> 3fl wing
    ]
    for pts in paths:
        m.drape("gravel", Polygon(LineString(pts).buffer(0.9, cap_style=1)), PATH_DZ, 4, color="#a89c82")

    # concrete entrance / shelter pads
    for (x, y, w, d, rot) in ((1283, 560, 8, 4, 0), (1318, 462, 6, 4, 0), (1269.2, 506.5, 4, 3, 0)):
        m.box("concrete", (x, y, _g(x, y) + PAD_DZ), (w, d, 0.12), rot, color="#b0aca4")


def place(cell):
    z = lambda x, y: _g(x, y) + 0.06
    yield "furniture/bench", 1266.0, 512.5, z(1266, 512.5), 200.0, 1.0
    yield "furniture/bench", 1287.0, 556.5, z(1287, 556.5), 175.0, 1.0
    yield "furniture/bin_steel", 1273.5, 505.0, z(1273.5, 505.0), 20.0, 1.0
    yield "furniture/bin_steel", 1280.0, 556.5, z(1280.0, 556.5), 0.0, 1.0
    yield "furniture/info_board", 1212.5, 528.0, z(1212.5, 528.0), 95.0, 1.0


def _g(x, y):
    return float(ground(x, y))