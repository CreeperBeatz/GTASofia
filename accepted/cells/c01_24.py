"""c01_24: picnic glade in the park below the_centralna aleya. Mapped: one amenity=shelter
hut (w1323376665) and six picnic_table points on the grass shelf. The generic modules draw
the hut, the trees and the tables; the grass shelf itself is empty. This file adds the
worn ground people actually make: a dirt spur from the paved aleya to the hut door, a
branch into the tables, desire lines between the table clusters, scuffed soil patches
under each cluster, and a gravel apron settling the hut. Benches and a bin come with them.
Heights: grass underneath is 0.06, the paved aleya 0.13; soil 0.115 (above the areas
module's worn-grass blobs), gravel apron 0.13.
"""
import math
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground

# ---- mapped facts (OSM outline, door on the south wall = edge 0)
HUT = [(-1504.39, 3259.64), (-1501.62, 3260.10), (-1501.11, 3262.52),
       (-1502.67, 3264.22), (-1505.31, 3263.71), (-1505.88, 3261.28)]

# ---- heights above the terrain (grass underneath is 0.06, paved aleya 0.13; the areas
#      module's worn-grass blobs reach 0.115, so the dirt has to sit above them)
SOIL_DZ = 0.115
APRON_DZ = 0.13

# the spur starts 1.2 m inside the paved aleya (its edge is at -1494.2, 3241.7) so the
# dirt emerges from under the paving instead of stopping short of it
PATHS = [
    ([(-1493.68, 3240.62), (-1498.0, 3249.0), (-1501.0, 3255.0), (-1503.0, 3259.8)], 1.6),
    ([(-1498.0, 3249.0), (-1505.0, 3252.0), (-1510.5, 3255.5)], 1.3),
    # desire lines between the six mapped tables
    ([(-1511.5, 3257.4), (-1516.0, 3259.5), (-1520.0, 3261.4)], 1.1),
    ([(-1511.5, 3257.4), (-1518.0, 3255.0), (-1524.9, 3253.8)], 1.1),
    ([(-1515.6, 3245.2), (-1513.0, 3250.5), (-1511.6, 3255.8)], 1.1),
]
# scuffed patches under the table clusters (the tables sit on these)
PATCHES = [(-1511.5, 3257.4, 4.2, 3.2), (-1520.0, 3261.6, 3.8, 3.0),
           (-1516.0, 3244.8, 7.5, 3.2), (-1525.3, 3253.7, 3.2, 2.8)]
APRON = Polygon(HUT).buffer(1.2)


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def _ellipse(cx, cy, rx, ry, n=18):
    return Polygon([(cx + rx * math.cos(2 * math.pi * i / n),
                     cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)])


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    m.drape("gravel", APRON, APRON_DZ, step)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS] +
                       [_ellipse(*p) for p in PATCHES]).difference(APRON.buffer(0.02))
    m.drape("soil", soil, SOIL_DZ, step)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    grass, dirt, apron = 0.06, SOIL_DZ, APRON_DZ
    # bench facing the nearest table, on the grass at the edge of the worn patch
    yield "furniture/bench", -1506.8, 3256.6, g(-1506.8, 3256.6) + grass, 167, 1.0
    # bench in the south patch, looking across the tables
    yield "furniture/bench", -1518.8, 3247.0, g(-1518.8, 3247.0) + dirt, -41, 1.0
    # bin by the hut door, on the gravel apron
    yield "furniture/bin_steel", -1504.5, 3258.7, g(-1504.5, 3258.7) + apron, 0, 1.0