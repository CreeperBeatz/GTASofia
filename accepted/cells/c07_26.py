"""c07_26: the school block on Ivan Grozev (OУ "Иван Грозев" 6 + the shop row + sheds).

The generic modules leave the school yard as plain lawn: children walk from the door
across it to the fence, the parking and the shop row. Here: the worn dirt tracks they
actually take, benches under the trees of the front lawn, a bin and bike rack by the
entrance, a bench by the shop row.
"""
import math
from ks import ground

# worn tracks: door -> parking / shop row, and door -> the fence gate by the road
PATH_A = [(-311.7, 3601.2), (-298, 3610), (-285, 3618), (-272, 3624), (-260, 3630)]
PATH_B = [(-311.7, 3601.4), (-308.6, 3601.0)]   # door -> the fence gate (the track
                                               # continues into c06_26, clipped at our edge)

SOIL_DZ = 0.095          # 3.5 cm over the grass sheet (0.06), below the pavements (0.13)
WORN = "#a49377"         # dusty trodden earth


def _worn(m, pts, width=1.8):
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=WORN)


def build(cell, m, lod):
    _worn(m, PATH_A, 2.0)
    _worn(m, PATH_B, 2.2)


def _z(x, y):
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def place(cell):
    # benches under the trees of the front lawn (trees at -336,3628 / -339,3648)
    yield "furniture/bench", -337, 3644, _z(-337, 3644), _rot(-337, 3644, -312, 3618), 1.0
    # one by the north-east corner of the school, facing the yard
    yield "furniture/bench", -300, 3652, _z(-300, 3652), _rot(-300, 3652, -312, 3620), 1.0
    # one at the parking, facing the shop row
    yield "furniture/bench", -246, 3637, _z(-246, 3637), _rot(-246, 3637, -258, 3626), 1.0
    # bin and bike rack beside the school entrance
    yield "furniture/bin_steel", -308, 3604, _z(-308, 3604), 0.0, 1.0
    yield "furniture/bike_rack", -315.5, 3600.5, _z(-315.5, 3600.5), _rot(-315.5, 3600.5, -311.7, 3601.2), 1.0
    # bin by the shop row
    yield "furniture/bin_steel", -255, 3628, _z(-255, 3628), 0.0, 1.0