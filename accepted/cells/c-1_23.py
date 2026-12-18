"""c-1_23: the forest hillside with the little hexagon park shelter and its rest
cluster (bench, covered picnic table, waste basket) that no path reaches.

What the shared modules leave empty: the gravel pad under the cluster, a soil
spur down from the "Долна алея" track, an east stub to the second bench, and an
info board facing the arriving path.
"""
import math
from shapely.geometry import MultiPoint, Polygon, Point
from shapely.ops import unary_union
from ks import D, ground, rng

GRAVEL_DZ = .09
SOIL_DZ = .095
SOIL = "#a89877"
HEX = [(-1957.48, 3089.23), (-1954.7, 3089.7), (-1954.19, 3092.12),
       (-1955.76, 3093.82), (-1958.39, 3093.31), (-1958.96, 3090.88)]


def build(cell, m, lod):
    if lod: return
    # gravel pad around the rest cluster, open in the middle where the shelter stands
    pts = [(-1962.7, 3087.9), (-1957.3, 3094.8), (-1953.7, 3098.1),
           (-1951.8, 3094.2), (-1960.5, 3098.5), (-1956.6, 3091.5)]
    pad = MultiPoint(pts).convex_hull.buffer(1.8).difference(Polygon(HEX).buffer(0.7))
    for g in (pad.geoms if pad.geom_type == "MultiPolygon" else [pad]):
        m.drape("gravel", g, GRAVEL_DZ, 2.0, color="#b6b1a4")
    # soil spur from the track edge down to the pad, then an east stub to the bench
    m.ribbon("soil", [(-1967.9, 3107.2), (-1964.6, 3102.4), (-1961.4, 3098.6), (-1958.8, 3096.4)],
             0.9, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)
    m.ribbon("soil", [(-1958.8, 3096.4), (-1955.2, 3095.2), (-1952.2, 3094.4)], 0.8,
             lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)


def place(cell):
    yield "furniture/info_board", -1960.5, 3098.5, ground(-1960.5, 3098.5), 135.0, 1.0
    yield "furniture/bench", -1951.8, 3094.2, ground(-1951.8, 3094.2), 214.0, 1.0