"""Cell c31_16 (Oborishte south-east, Sofia): the school yard of Шипка 40, the little
grove courtyard between the Шипка 35-43 blocks, and пл. Вацлав Хавел at the Шипка /
Златаров / бул. Евлоги и Христо Георгиеви.  The map data already gives the streets, the trees, the
benches of the square and the statues; this file only adds what a real yard has
and the data leaves out: worn paving slabs, benches and bins under the trees,
bike racks, notice board, park lamps and a few more limes in the school yard.

Nothing here moves a building, a street or a tree of the data.  Heights come from
ground(x, y); paving sits 0.13 m above it like the pavement class, grass things
sit on the grass (+0.06).
"""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng

PAVE = "paving_slab"          # worn slabs, same material the path_paved class uses
PAVE_TINT = "#c6c2b8"
GRASS_Z = 0.06                # grass drapes 6 cm over the terrain
PAVE_Z = 0.13                 # pavement / path_paved height per the contract

# ---- the paths of the cell, as flat polygons draped on the terrain -------------
# school yard of w166218921 (Шипка 40, footprint x 4387-4427, y 1665-1701):
# an apron along the garden facade, a link to the pavement south, a link east
SCHOOL_APRON = [(4398.5, 1661.6), (4427.0, 1661.6), (4427.0, 1665.3), (4398.5, 1665.3)]
SCHOOL_WEST = [(4399.0, 1649.5), (4402.5, 1649.5), (4402.5, 1662.0), (4399.0, 1662.0)]
SCHOOL_EAST = [(4426.5, 1662.6), (4452.0, 1662.6), (4452.0, 1666.0), (4426.5, 1666.0)]
# the grove courtyard behind the Шипка 35/37/39 blocks (trees 4476-4510, 1730-1760)
GROVE_NS = [(4488.0, 1730.0), (4491.0, 1730.0), (4491.0, 1758.0), (4488.0, 1758.0)]
GROVE_EW = [(4476.0, 1744.0), (4508.0, 1744.0), (4508.0, 1747.0), (4476.0, 1747.0)]

PATHS = (SCHOOL_APRON, SCHOOL_WEST, SCHOOL_EAST, GROVE_NS, GROVE_EW)


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 8.0
    for ring in PATHS:
        m.drape(PAVE, Polygon(ring), PAVE_Z, step, PAVE_TINT)


def place(cell):
    g = ground
    # ---- school yard: notice board, two benches under the limes, a bin, bikes, lamps
    yield "furniture/info_board", 4400.0, 1663.8, g(4400.0, 1663.8) + PAVE_Z, 270.0, 1.0
    yield "furniture/bench", 4408.0, 1663.6, g(4408.0, 1663.6) + PAVE_Z, 270.0, 1.0
    yield "furniture/bench", 4417.0, 1663.6, g(4417.0, 1663.6) + PAVE_Z, 270.0, 1.0
    yield "furniture/bin_steel", 4412.5, 1663.4, g(4412.5, 1663.4) + PAVE_Z, 0.0, 1.0
    yield "furniture/bike_rack", 4429.0, 1664.2, g(4429.0, 1664.2) + PAVE_Z, 90.0, 1.0
    yield "lights/lamp_park", 4403.0, 1664.4, g(4403.0, 1664.4) + PAVE_Z, 90.0, 1.0
    yield "lights/lamp_park", 4424.0, 1664.4, g(4424.0, 1664.4) + PAVE_Z, 270.0, 1.0
    # two more trees in the school lawn, in the gaps of the data tree row
    yield "trees/lime", 4415.0, 1660.5, g(4415.0, 1660.5) + GRASS_Z, 0.0, 1.0
    yield "trees/ash", 4437.0, 1668.0, g(4437.0, 1668.0) + GRASS_Z, 240.0, 1.0
    # ---- grove courtyard: two benches, a bin, a lamp on the north-south path
    yield "furniture/bench", 4489.5, 1751.0, g(4489.5, 1751.0) + PAVE_Z, 180.0, 1.0
    yield "furniture/bench", 4500.0, 1748.5, g(4500.0, 1748.5) + GRASS_Z, 270.0, 1.0
    yield "furniture/bin_steel", 4492.6, 1745.5, g(4492.6, 1745.5) + GRASS_Z, 0.0, 1.0
    yield "lights/lamp_park", 4489.5, 1738.0, g(4489.5, 1738.0) + PAVE_Z, 0.0, 1.0
    # ---- пл. Вацлав Хавел: the data gives three benches and the sculpture;
    # add bins, one iron bench facing it and the square's notice board
    yield "furniture/bin_steel", 4540.0, 1672.5, g(4540.0, 1672.5) + PAVE_Z, 0.0, 1.0
    yield "furniture/bin_steel", 4546.0, 1669.5, g(4546.0, 1669.5) + PAVE_Z, 90.0, 1.0
    yield "furniture/bench_iron", 4549.0, 1676.0, g(4549.0, 1676.0) + PAVE_Z, 203.0, 1.0
    yield "furniture/info_board", 4534.5, 1677.0, g(4534.5, 1677.0) + PAVE_Z, 135.0, 1.0