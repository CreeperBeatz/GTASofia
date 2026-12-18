"""The little forest corner at бул. Вапцаров / бул. Яворов (c27_03): the 1937
villa, its garage and the shop pavilion stand in woods. The mapped paths are
there; what is missing is a place to sit: a small paved corner between the
villa and the shop with benches, a bin, a bike rack and shrub beds.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

PAVE_DZ = 0.14

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
            return k
    return None


def build(cell, m, lod):
    if lod > 1:
        return
    step = 2 if lod == 0 else 6
    # ---- paved sitting corner between the villa and the shop pavilion,
    #      cut so it never lands on a building
    keep = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    g = Point(3638.5, -807.5).buffer(4.5, 16).difference(keep.buffer(.3))
    if not g.is_empty:
        m.drape("paving", g, PAVE_DZ, step)
    # ---- two soil flower beds with shrubs at the villa corner
    for x, y, rx, ry in ((3643.5, -811.5, 2.2, 1.4), (3641.0, -804.5, 1.6, 1.2)):
        bed = Point(x, y).buffer(1.0, 12)
        bed = shapely.affinity.scale(bed, xfact=rx, yfact=ry, origin=(x, y)).difference(keep.buffer(.3))
        if not bed.is_empty:
            m.drape("soil", bed, .05, step, "#8f8268")


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    r = rng(cell, "corner")
    # ---- benches facing the villa and the trees
    yield "furniture/bench", 3635.5, -808.0, z(3635.5, -808), 20, 1.0
    yield "furniture/bench_iron", 3644.5, -810.0, z(3644.5, -810), 160, 1.0
    yield "furniture/bin_steel", 3637.5, -806.0, z(3637.5, -806), 0, 1.0
    yield "furniture/bike_rack", 3641.5, -806.5, z(3641.5, -806.5), 70, 1.0
    # ---- shrubs in the beds
    for x, y in ((3643.0, -811.5), (3644.2, -811.8), (3641.0, -804.5), (3646.0, -808.0)):
        yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.3)