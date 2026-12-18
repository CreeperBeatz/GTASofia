"""c07_27: the top of the west park - the "Западен парк" restaurant by the gate,
the playground below it, benches and lamps along the footways.

The restaurant is named by the map (amenity=restaurant): it gets the entrance court
dressed - flower beds beside the gate, a bin, a bench with a view - and the trodden
shortcut from the gate to its terrace.
"""
import math
from ks import ground

# trodden shortcut: park gate (-214, 3980) -> the restaurant terrace
PATH = [(-214, 3980), (-209, 3984), (-204, 3987), (-199, 3990)]

SOIL_DZ = 0.095
WORN = "#a49377"


def _worn(m, pts, width=1.8):
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=WORN)


def build(cell, m, lod):
    _worn(m, PATH)


def _z(x, y):
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def place(cell):
    # info board and bins by the gate
    yield "furniture/info_board", -212.5, 3981.5, _z(-212.5, 3981.5), _rot(-212.5, 3981.5, -208, 3986), 1.0
    yield "furniture/bin_steel", -210.5, 3983, _z(-210.5, 3983), 0.0, 1.0
    # stone bollards flanking the walk from the gate
    yield "furniture/bollard_stone", -216.5, 3983.5, _z(-216.5, 3983.5), 0.0, 1.0
    yield "furniture/bollard_stone", -207.5, 3988.5, _z(-207.5, 3988.5), 0.0, 1.0
    # bench on the terrace forecourt, facing the restaurant's south-west wall
    yield "furniture/bench", -202, 3982, _z(-202, 3982), _rot(-202, 3982, -200, 3985), 1.0
    # bench under the trees on the north footway
    yield "furniture/bench", -296, 3997, _z(-296, 3997), _rot(-296, 3997, -296, 3990), 1.0