"""Ground of c15_-3 (Krastova vada NW): the two apartment blocks at the west edge
(бл. 258 and бл. 261 of ж.к. Гоце Делчев), the wood behind them, the service road
"406-та" and the small trade row by Хенрик Ибсен.

What the generic modules leave empty and we add here (lod 0 only, lod 1 stays empty):
  - a concrete walkway around the foot of both blocks, clipped to this cell
  - worn desire-lines from the stairwell side to the service road and the street
  - benches and bins where the footpaths enter the wood, an information board
    at the trail head by the footway
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces

WALK_W = 1.8         # concrete walkway around a block, m
WALK_Z = 0.10        # its top above terrain (pavement proper is 0.13)
LINE_W = 2.2         # worn desire-line width

CONCRETE = "#b3afa7"
GRAVEL = "#c9c5bd"

BLOCKS = ("w166217823", "w256815345")

# worn lines: (from, to) - block faces towards the streets and the wood paths
WORN = [
    ((1206, -2140), (1200.5, -2138)),     # blk 261 west face towards the street beyond the cell edge
    ((1245, -2108), (1249, -2113)),       # blk 261 north face to the service road
    ((1225, -2062), (1230, -2050)),       # blk 258 east face to the street
]


def _base(cell):
    """Ground a path may be laid on: never roads, never building footprints."""
    sf = surfaces(cell)
    parts = [sf[k] for k in ("yard", "grass", "bare", "parking") if sf.get(k) is not None]
    return unary_union(parts) if parts else shapely.Polygon()


def build(cell, m, lod):
    if lod != 0:
        return
    cb = sbox(*D.cells[cell]["bounds"])
    base = _base(cell)

    # walkway around the blocks
    for bid in BLOCKS:
        b = D.by_id.get(bid)
        if not b:
            continue
        p = shapely.Polygon(b["ring"])
        ring = p.buffer(WALK_W, join_style=2).difference(p.buffer(0.30, join_style=2))
        g = ring.intersection(base).intersection(cb)
        if g.area > 4:
            m.drape("concrete", g, WALK_Z, 2, CONCRETE)

    for (p, q) in WORN:
        g = LineString([p, q]).buffer(LINE_W / 2, cap_style=2).intersection(base).intersection(cb)
        if g.area > 3:
            m.drape("gravel", g, 0.035, 2, GRAVEL)


def place(cell):
    zg = lambda x, y: ground(x, y) + 0.06          # on grass / wood floor
    # trail head by the footway east of blk 261
    yield "furniture/bench", 1262.0, -2154.0, zg(1262, -2154), 90, 1.0
    yield "furniture/info_board", 1263.5, -2152.0, zg(1263.5, -2152), 180, 1.0
    yield "furniture/bin_steel", 1259.0, -2158.0, zg(1259, -2158), 0, 1.0
    # by the service road, north of blk 261
    yield "furniture/bench", 1256.0, -2128.0, zg(1256, -2128), 90, 1.0
    yield "furniture/bin_steel", 1255.0, -2126.0, zg(1255, -2126), 0, 1.0
    # where the wood path runs down towards Хенрик Ибсен
    yield "furniture/bin_steel", 1309.0, -2023.0, zg(1309, -2023), 45, 1.0