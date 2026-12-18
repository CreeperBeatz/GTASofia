"""c38_-6 (Дървеница юг, бул. Свети Климент Охридски / Иван Боримечката): the green wedge
between the mall, the parking and the university gets worn gravel desire lines along the
tree row; benches and bins at the two bus stops on the boulevard, bike racks by the mall
entrance, a bench and a bin at the edge of the school sport ground."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
PATH_C = "#d7d0c0"          # worn gravel, dusty pale


class Ctx:
    def __init__(self, cell):
        self.cell = cell
        self.bx = cell_box(cell)
        cx, cy = (self.bx.bounds[0] + self.bx.bounds[2]) / 2, (self.bx.bounds[1] + self.bx.bounds[3]) / 2
        sf = surfaces(cell)
        self.geoms = [(k, sf[k]) for k in _DZ if k in sf]
        for k, g in self.geoms:
            shapely.prepare(g)
        self.bld = unary_union([Polygon(b["ring"]) for b in D.buildings
                                if abs(b["centre"][0] - cx) < 160 and abs(b["centre"][1] - cy) < 160])
        shapely.prepare(self.bld)

    def free(self, x, y, m=.4):
        if not self.bx.buffer(-1.5).contains(Point(x, y)):
            return False
        if R.in_lane(x, y):
            return False
        p = Point(x, y)
        if self.bld.contains(p):
            return False
        return True

    def gz(self, x, y):
        p = Point(x, y)
        for k, g in self.geoms:
            if g.contains(p):
                return float(ground(x, y)) + _DZ[k]
        return float(ground(x, y)) + .06


def worn(m, ctx, pts, w=1.8, dz=.16, color=PATH_C, step=2.0):
    """a worn gravel path people actually take; rides over the 8 m grass chords"""
    line = LineString(pts)
    if not ctx.free(pts[0][0], pts[0][1]) and not ctx.free(pts[-1][0], pts[-1][1]):
        return
    g = line.buffer(w / 2, cap_style=2, join_style=1)
    m.drape("gravel", g, dz, step, color)


def build(cell, m, lod):
    ctx = Ctx(cell)
    if lod > 1:
        return
    # ---- worn paths through the green wedge and along the tree row
    worn(m, ctx, [(5862, -2746), (5870, -2730), (5874, -2716), (5872, -2704)], 1.8)   # grass by the parking
    worn(m, ctx, [(5856, -2686), (5866, -2676), (5880, -2668), (5896, -2662), (5908, -2656)], 1.8)  # mall tree row
    worn(m, ctx, [(5974, -2676), (5970, -2690), (5966, -2704)], 1.6)     # blk 18А west side
    worn(m, ctx, [(5944, -2756), (5948, -2746), (5949, -2736)], 1.5)     # south green


def place(cell):
    ctx = Ctx(cell)
    out = []
    spots = [
        ("furniture/bench", 5845, -2636, 90),      # bus stop Лесотехнически университет, east side
        ("furniture/bin_steel", 5845, -2641, 0),
        ("furniture/bench", 5838, -2700, 270),     # same stop, west pavement
        ("furniture/bin_steel", 5839, -2695, 0),
        ("furniture/bench", 5903, -2658, 180),     # mall tree row
        ("furniture/bin_steel", 5909, -2660, 0),
        ("furniture/bench", 5864, -2654, 180),
        ("furniture/bike_rack", 5862, -2640, 90),  # mall west entrance
        ("furniture/bike_rack", 5865, -2640, 90),
        ("furniture/bench", 5949, -2615, 0),       # sport ground edge
        ("furniture/bin_steel", 5950, -2622, 0),
    ]
    for name, x, y, rot in spots:
        if ctx.free(x, y):
            out.append((name, x, y, round(ctx.gz(x, y), 2), rot, 1.0))
    return out