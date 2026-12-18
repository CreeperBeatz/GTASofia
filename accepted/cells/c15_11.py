"""c15_11 - ВМА tower: paved apron at the main entrance, small forecourt at the
Св. Николай Чудотворец chapel, a bench and a bin. The statues and benches on the
data points are handled by props/furniture.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString
from ks import ground, rng

APRON_DZ, COURT_DZ = 0.15, 0.13


def build(cell, m, lod):
    # apron in front of the tower's main entrance (1242,768)
    m.drape("paving_slab", Polygon([(1246, 771), (1258, 773), (1256, 779), (1244, 777)]), APRON_DZ, 4, color="#b5b1a8")
    # chapel forecourt (chapel at 1250,632, benches/statues just east)
    m.drape("paving_slab", Polygon([(1244, 627), (1257, 628), (1256, 638), (1243, 637)]), COURT_DZ, 4, color="#b5b1a8")
    # worn path chapel -> statues
    m.drape("soil", Polygon(LineString([(1257, 633), (1266, 637), (1276, 639)]).buffer(0.7)), 0.085, 4, color="#a49778")
    # small copper dome + cross on the chapel roof (flat roof at ~4.5 m)
    zc = _g(1250, 632) + 4.35
    m.revolve("metal", [(0.0, 0.0), (0.7, 0.0), (0.8, 0.25), (0.66, 0.55), (0.36, 0.85), (0.0, 1.0)], (1250, 632, zc), 10, color="#5f8f7a")
    m.tube("metal", [(1250, 632, zc + 0.98), (1250, 632, zc + 1.95)], 0.035, 6, color="#d8d5c9")
    m.tube("metal", [(1249.7, 632, zc + 1.6), (1250.3, 632, zc + 1.6)], 0.035, 6, color="#d8d5c9")


def place(cell):
    z = lambda x, y: _g(x, y) + 0.06
    yield "furniture/bench", 1247.0, 636.5, z(1247, 636.5), 90.0, 1.0
    yield "furniture/bin_steel", 1252.0, 772.0, z(1252, 772), 0.0, 1.0


def _g(x, y):
    return float(ground(x, y))