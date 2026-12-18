"""c06_27: the wooded hill of the west park - the white tower, the table-tennis and
basketball corner and the bench grove under it.

The maps give benches, lamps and footways; the ground between the table-tennis tables,
the benches and the basketball court is worn to dirt where people gather. One info
board and bins where the paths meet the tower and the sport corner.
"""
import math
from ks import ground

# worn ground through the table-tennis / bench corner (tables at -435..-417, 3832..3850)
PATH = [(-437, 3857), (-430, 3850), (-424, 3844), (-419, 3839), (-412, 3833)]

SOIL_DZ = 0.095
WORN = "#a49377"


def _worn(m, pts, width=1.6):
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=WORN)


def build(cell, m, lod):
    _worn(m, PATH)


def _z(x, y):
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def place(cell):
    # info board and bins where the footway passes the white tower
    yield "furniture/info_board", -551, 3868, _z(-551, 3868), _rot(-551, 3868, -556, 3873), 1.0
    yield "furniture/bin_steel", -552.5, 3878, _z(-552.5, 3878), 0.0, 1.0
    # benches at the table-tennis corner, facing the tables
    yield "furniture/bench_iron", -440, 3858, _z(-440, 3858), _rot(-440, 3858, -429, 3845), 1.0
    yield "furniture/bench_iron", -415, 3836, _z(-415, 3836), _rot(-415, 3836, -426, 3843), 1.0
    # bench at the basketball court's west edge (court -416..-391, 3813..3835)
    yield "furniture/bench", -419, 3818, _z(-419, 3818), _rot(-419, 3818, -404, 3824), 1.0
    yield "furniture/bin_steel", -417.5, 3815.5, _z(-417.5, 3815.5), 0.0, 1.0