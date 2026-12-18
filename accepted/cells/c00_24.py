"""c00_24: forest-park clearing on the hillside above the ravine (Viti Castle woods).
Mapped facts: two amenity=shelter huts (w1323376667, w1324858088), a picnic table point,
two playground points. The generic modules draw the huts, the trees and the table but leave
the clearing itself empty, so this file adds what people leave behind: worn dirt paths from
the south forest edge to the huts and the playground, sand under the swing and the slide,
gravel pads that settle the huts into the ground, benches and a bin.
Heights: the areas module lays grass/wood at 0.06 and its worn-grass blobs at up to 0.115,
so everything here sits above that: dirt 0.115, gravel pads 0.13, sand 0.14 (piled up at
the pit edge, as it is in real parks).
"""
import math
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import ground

# ---- mapped facts (OSM outlines, doors on the south wall = edge 0)
HUT_A = [(-1642.55, 3202.78), (-1639.77, 3203.26), (-1639.26, 3205.67),
         (-1640.82, 3207.38), (-1643.46, 3206.87), (-1644.03, 3204.43)]
HUT_B = [(-1661.02, 3208.08), (-1658.24, 3208.56), (-1657.73, 3210.97),
         (-1659.30, 3212.68), (-1661.94, 3212.17), (-1662.50, 3209.73)]

# ---- heights above the terrain (grass/wood underneath is 0.06; the areas module's own
#      worn-grass blobs reach 0.115, so the paths must sit above them to stay visible)
PAD_DZ = 0.13           # gravel settling pads under the huts
SOIL_DZ = 0.115         # worn dirt paths
SAND_DZ = 0.14          # sand pits, piled a few cm above the path

# ---- worn dirt: entrance from the south forest edge, junction by the picnic table,
#      then three branches: hut A, playground (swing -> slide), hut B
PATHS = [
    ([(-1650.6, 3200.0), (-1649.0, 3201.6), (-1648.2, 3203.0)], 1.6),
    ([(-1648.2, 3203.0), (-1645.0, 3202.7), (-1641.0, 3203.0)], 1.5),
    ([(-1649.0, 3201.6), (-1647.7, 3200.9)], 1.2),
    ([(-1648.2, 3203.0), (-1647.5, 3206.0), (-1647.25, 3208.4)], 1.4),
    ([(-1647.25, 3208.4), (-1642.0, 3209.3), (-1637.0, 3209.8), (-1635.3, 3210.2)], 1.4),
    ([(-1649.0, 3201.6), (-1652.5, 3203.2), (-1656.0, 3205.5), (-1659.6, 3208.3)], 1.5),
]
SANDS = [(-1634.6, 3209.9, 2.8),          # under the slide (mapped playground point -1635.16, 3210.22)
         (-1647.25, 3208.47, 2.4)]        # under the swing (mapped playground point)
PADS = [Polygon(HUT_A).buffer(0.9), Polygon(HUT_B).buffer(0.9)]


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    pads = unary_union(PADS)
    for p in PADS:
        m.drape("gravel", p, PAD_DZ, step)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS]).difference(pads.buffer(0.02))
    m.drape("soil", soil, SOIL_DZ, step)
    for cx, cy, r in SANDS:
        m.drape("sand", Point(cx, cy).buffer(r, resolution=16), SAND_DZ, step)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    grass, dirt, sand = 0.06, SOIL_DZ, SAND_DZ
    # playground equipment on the two mapped playground points, on their sand
    yield "furniture/slide", -1635.16, 3210.22, g(-1635.16, 3210.22) + sand, -50, 1.0
    yield "furniture/swing", -1647.25, 3208.47, g(-1647.25, 3208.47) + sand, 90, 1.0
    yield "furniture/spring_rider", -1636.9, 3208.8, g(-1636.9, 3208.8) + sand, -140, 1.0
    # benches: one at the picnic table, one watching the slide, one under hut B facing the slope
    yield "furniture/bench", -1644.0, 3201.8, g(-1644.0, 3201.8) + grass, 197, 1.0
    yield "furniture/bench", -1638.0, 3207.3, g(-1638.0, 3207.3) + grass, 46, 1.0
    yield "furniture/bench", -1656.8, 3207.6, g(-1656.8, 3207.6) + grass, -70, 1.0
    # bin at the path junction, by the picnic crowd
    yield "furniture/bin_steel", -1646.9, 3203.6, g(-1646.9, 3203.6) + dirt, 20, 1.0