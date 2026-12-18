"""c38_-7 (Дървеница юг, улиците Яна / Канарче / Жеко Войвода): courtyard life between the
panel blocks - worn gravel paths from the entrances to the playground and the pavements,
benches and bins under the trees, a small playground on the grass, the transformer hut
by the fenced car park. Nothing here invents buildings; it only fills the empty grass."""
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
SAND_C = "#dcd8cf"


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
    """a worn gravel path people actually take; rides 10 cm over the 8 m grass chords"""
    line = LineString(pts)
    if not ctx.free(pts[0][0], pts[0][1]) and not ctx.free(pts[-1][0], pts[-1][1]):
        return
    g = line.buffer(w / 2, cap_style=2, join_style=1)
    m.drape("gravel", g, dz, step, color)


def sand(m, ctx, cx, cy, r, color=SAND_C):
    """sandbox: a shallow bed over the grass with a low concrete kerb all round"""
    g = Point(cx, cy).buffer(r, 20)
    m.drape("sand", g, .12, 2.0, color)
    m.sweep("kerb", [(-.09, 0), (.09, 0), (.09, .18), (-.09, .18)],
            list(g.exterior.coords), closed=True, z=ground, color="#b9b4aa")


def build(cell, m, lod):
    ctx = Ctx(cell)
    r = rng(cell, "court")
    if lod > 1:
        return
    # ---- worn paths across the grass (entrance -> playground -> pavement)
    worn(m, ctx, [(5881, -2849), (5874, -2862), (5867, -2879), (5862, -2899), (5861, -2919), (5859, -2932), (5863, -2947)], 2.0)
    worn(m, ctx, [(5897, -2911), (5880, -2914), (5863, -2918)], 1.6)
    worn(m, ctx, [(5845, -2938), (5852, -2931), (5859, -2932)], 1.6)
    worn(m, ctx, [(5878, -2813), (5866, -2820), (5858, -2836), (5855, -2852), (5856, -2868)], 1.6)   # round the car park, through the wood
    worn(m, ctx, [(5981, -2830), (5984, -2848), (5986, -2866)], 1.5)      # Белимел 24 -> the strip by Яна
    # ---- playground on the grass by the two green plots
    sand(m, ctx, 5861, -2921, 4.5)
    # ---- transformer hut by the fenced car park (power=substation map object)
    if lod == 0:
        hx, hy = 5884.0, -2983.5
        hz = float(ground(hx, hy))
        pad = sbox_pad(hx, hy, 7.0, 5.0)
        m.drape("gravel", pad, .05, 1.5, "#cfc9ba")
        m.box("concrete", (hx, hy, hz + 1.25), (3.6, 2.4, 2.5), rot=18, color="#b6b1a4")
        m.box("metal_dark", (hx + 1.2, hy - 1.35, hz + 1.0), (1.1, .06, 1.9), rot=18, color="#8d9490")
        m.box("concrete", (hx - 2.6, hy + 1.6, hz + .5), (1.2, .8, 1.0), rot=18, color="#a9a49a")


def sbox_pad(x, y, lx, ly):
    from shapely.geometry import box as sbox
    return sbox(x - lx / 2, y - ly / 2, x + lx / 2, y + ly / 2)


def place(cell):
    ctx = Ctx(cell)
    out = []
    bench_spots = [(5867, -2927, 250), (5856, -2868, 90), (5872, -2858, 120),
                   (5845, -2899, 40), (5982, -2856, 0), (5869, -2916, 205)]
    for x, y, rot in bench_spots:
        if ctx.free(x, y):
            out.append(("furniture/bench", x, y, round(ctx.gz(x, y), 2), rot, 1.0))
    toys = [(5858, -2917, "furniture/slide", 0), (5864, -2922, "furniture/swing", 90), (5859, -2925, "furniture/seesaw", 30)]
    for x, y, name, rot in toys:
        if ctx.free(x, y):
            out.append((name, x, y, round(ctx.gz(x, y), 2), rot, 1.0))
    for x, y in [(5866, -2919), (5877, -2850)]:
        if ctx.free(x, y):
            out.append(("furniture/bin_steel", x, y, round(ctx.gz(x, y), 2), 0, 1.0))
    return out