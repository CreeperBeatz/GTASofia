"""c50_12: one lone house in the open field west of the village.

A long one-floor house with its own small yard: a plank fence on the lane side
with a gate gap onto the unpaved path, a soil path to the porch, a vegetable
plot, a wood pile, a clothes line, two fruit trees and a car in the yard.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

WOOD = ("#98826a", "#8b765e", "#a18d73", "#7d6b55")
POST = "#6f5f4c"
BIN = "#5d6a63"
ROW = "#5f7340"


def _fence_run(m, a, b, r, lod):
    a = np.asarray(a, float)[:2]; b = np.asarray(b, float)[:2]
    if math.dist(a, b) < 0.8: return
    h = 1.2
    z = lambda xs, ys: ground(xs, ys)
    prof = [(-.03, 0), (.03, 0), (.03, h), (-.03, h), (-.03, 0)]
    m.sweep("wood", prof, [tuple(a), tuple(b)], z=z, closed=True, color=r.choice(WOOD))
    if lod == 0:
        for p in (a, b):
            m.box("wood", (p[0], p[1], ground(*p) + .7), (.11, .11, 1.4), color=POST)


def _woodpile(m, q, r, lod):
    if lod > 0: return
    x, y = q; zb = ground(x, y); ang = r.uniform(0, 180)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("wood", (x, y, zb + .06), (1.2, .8, .12), rot=ang, color="#8a7458")
    for layer in range(3):
        for k in range(5 - layer):
            dx = (k - (4 - layer) / 2) * .21
            m.box("wood", (x + dx * ca, y + dx * sa, zb + .225 + layer * .21), (.2, .78, .21), rot=ang, color=r.choice(WOOD))


def _clothesline(m, a, b, lod):
    if lod > 0: return
    for p in (a, b):
        m.tube("wood", [(p[0], p[1], ground(*p)), (p[0], p[1], ground(*p) + 2.0)], .035, 5, "#8b765e")
    m.tube("metal", [(a[0], a[1], ground(*a) + 1.95), (b[0], b[1], ground(*b) + 1.9)], .006, 4, "#b9bcbe")


def build(cell, m, lod):
    r = rng(cell, "lone")
    # the mapped path runs north-south at x ~ 8200-8204; the yard sits between it and the house
    _fence_run(m, (8204.6, 804.0), (8204.6, 812.8), r, lod)          # west fence, gate gap below
    _fence_run(m, (8204.6, 816.0), (8204.6, 829.5), r, lod)
    _fence_run(m, (8204.6, 804.6), (8215.5, 804.6), r, lod)          # south fence
    if lod == 0:
        for p in ((8204.6, 812.8), (8204.6, 816.0)):
            m.box("wood", (p[0], p[1], ground(*p) + .8), (.12, .12, 1.6), color=POST)
    # path from the gate to the porch on the west face
    m.drape("soil", LineString([(8204.6, 814.4), (8207.5, 816.0)]).buffer(.6, cap_style=2), .08, 2.0 if lod == 0 else 6.0)
    # vegetable plot outside the south fence
    ring = [(8206, 801.2), (8214, 801.2), (8214, 804.0), (8206, 804.0)]
    m.drape("soil", Polygon(ring), .10, 2.0 if lod == 0 else 6.0)
    if lod == 0:
        for k in range(4):
            x = 8207.2 + k * 1.9
            m.box("flat", (x, 802.6, ground(x, 802.6) + .20), (1.6, .34, .24), color=ROW)
        _woodpile(m, (8215.8, 811.5), r, lod)
        _clothesline(m, (8208, 826.5), (8212.5, 827.5), lod)
        x, y = 8205.2, 827.8; zb = ground(x, y)
        m.box("metal_dark", (x, y, zb + .36), (.55, .55, .72), color=BIN)
        m.box("metal", (x, y, zb + .76), (.6, .6, .06), color="#77807c")


def place(cell):
    r = rng(cell, "props")
    G = ground
    yield "vehicles/vaz", 8212.5, 805.5, G(8212.5, 805.5), 75, 1.0
    for name, x, y in (("trees/fruit", 8207.5, 827.5), ("trees/fruit", 8216.5, 819.5), ("trees/shrub", 8205.0, 810.5)):
        yield name, x, y, G(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)