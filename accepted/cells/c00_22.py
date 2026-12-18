"""c00_22: gentle forest park cell crossed by Средна алея (the mapped unpaved path,
y ~ 2906-2909). One tiny amenity=shelter hut (w1323233450, 6.6 m2) stands 17 m north of
the aleya with its door to the south. The generic modules draw the hut, the trees and the
aleya itself; the strip of wood between them is empty. This file adds the worn dirt spur
people cut from the aleya to the hut door, a gravel pad settling the hut, two benches
flanking the spur entrance and a bin. Heights: wood underneath is 0.06, the aleya 0.02;
dirt 0.115 (above the areas module's worn-grass blobs), gravel pad 0.13.
"""
import math
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground

# ---- mapped facts (OSM outline, door on the south wall = edge 0)
HUT = [(-1748.29, 2926.06), (-1746.74, 2926.59), (-1746.48, 2928.21),
       (-1747.67, 2929.12), (-1749.27, 2928.61), (-1749.47, 2926.98)]

# ---- heights above the terrain (wood underneath is 0.06, aleya 0.02; the areas
#      module's worn-grass blobs reach 0.115, so the dirt has to sit above them)
SOIL_DZ = 0.115
PAD_DZ = 0.13

# the spur starts inside the aleya (its north edge is at y ~ 2909.1 here) and runs due
# north to the hut door; it ends under the pad so the two surfaces meet without a seam
PATHS = [([(-1747.3, 2906.6), (-1747.3, 2912.0), (-1747.5, 2917.0), (-1747.5, 2926.0)], 1.5)]
PAD = Polygon(HUT).buffer(1.0)


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    m.drape("gravel", PAD, PAD_DZ, step)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS]).difference(PAD.buffer(0.02))
    m.drape("soil", soil, SOIL_DZ, step)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    wood = 0.06
    # two benches flanking the spur entrance, looking down the aleya (east / west)
    yield "furniture/bench", -1750.5, 2910.3, g(-1750.5, 2910.3) + wood, 5, 1.0
    yield "furniture/bench", -1744.2, 2910.3, g(-1744.2, 2910.3) + wood, 175, 1.0
    # bin beside the spur where the aleya bends
    yield "furniture/bin_steel", -1746.2, 2910.2, g(-1746.2, 2910.2) + wood, 90, 1.0