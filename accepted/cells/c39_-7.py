"""c39_-7 (Дървеница юг, от Белимел до Проф. Киркович): the tower and the panel blocks get
their worn gravel desire lines, the two little playgrounds get sand and toys, and the
kindergarten gets the fence and gate the yard has been missing. Nothing invented: the
fence follows the map outline of the kindergarten, the paths follow the grass."""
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
FENCE_C = "#b8b3a8"         # sun-bleached concrete panel fence
POST_C = "#9a958c"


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


def sand(m, ctx, cx, cy, r, color=SAND_C):
    """sandbox: a shallow bed over the grass with a low concrete kerb all round"""
    g = Point(cx, cy).buffer(r, 20)
    m.drape("sand", g, .12, 2.0, color)
    m.sweep("kerb", [(-.09, 0), (.09, 0), (.09, .18), (-.09, .18)],
            list(g.exterior.coords), closed=True, z=ground, color="#b9b4aa")


def fence(m, segs, gate=None, bw=2.6, h=1.7):
    """kindergarten yard fence: concrete panels to the knee, two steel rails above,
    posts every bay; gate = a gap left in one of the runs"""
    for si, poly in enumerate(segs):
        for a, b in zip(poly, poly[1:]):
            ax, ay = a; bx, by = b
            L = math.hypot(bx - ax, by - ay)
            if L < .2:
                continue
            n = max(1, round(L / bw))
            ang = math.degrees(math.atan2(by - ay, bx - ax))
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                p0 = (ax + (bx - ax) * t0, ay + (by - ay) * t0)
                p1 = (ax + (bx - ax) * t1, ay + (by - ay) * t1)
                mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
                if gate and math.hypot(mid[0] - gate[0], mid[1] - gate[1]) < 1.9:
                    continue                                    # the gate stays open
                z0 = float(ground(*mid))
                m.box("concrete", (mid[0], mid[1], z0 + .45), (L / n - .12, .09, .9), rot=ang, color=FENCE_C)
                m.box("concrete", (p0[0], p0[1], z0 + h / 2 - .05), (.11, .11, h), rot=ang, color=POST_C)
                zz = float(ground(*p0))
                for rz in (1.12, h - .06):
                    m.tube("metal_dark", [(p0[0], p0[1], zz + rz), (p1[0], p1[1], zz + rz)], .035, 4, color="#6f6a64")
        # last post of the run
        a, b = poly[0], poly[-1]
        z0 = float(ground(*b))
        m.box("concrete", (b[0], b[1], z0 + h / 2 - .05), (.11, .11, h), rot=0, color=POST_C)


def build(cell, m, lod):
    ctx = Ctx(cell)
    if lod > 1:
        return
    # ---- worn paths: entrances, the kindergarten gate, the playgrounds, the pavements
    worn(m, ctx, [(6072, -2886), (6072, -2893)], 1.6)                      # blk 45 -> Белимел
    worn(m, ctx, [(6112, -2935), (6090, -2932), (6068, -2930), (6053, -2932)], 1.8)   # blk 47 west -> footway
    worn(m, ctx, [(6092, -2850), (6085, -2850)], 1.6)                      # kindergarten west gate
    worn(m, ctx, [(6063, -2808), (6048, -2810), (6032, -2812)], 1.6)       # point block -> playground
    worn(m, ctx, [(6021, -2906), (6021, -2899)], 1.5)                      # tower south yard
    # ---- the two little playgrounds on the grass
    sand(m, ctx, 6028, -2812, 4.0)
    sand(m, ctx, 6164, -2961, 3.5)
    # ---- kindergarten fence: west run and the north run along Белимел, gate in the west
    if lod == 0:
        fence(m, [[(6090.0, -2894.0), (6095.07, -2804.6)],
                  [(6094.22, -2889.91), (6112.11, -2891.71), (6111.99, -2896.76),
                   (6156.87, -2901.43), (6160.1, -2898.62)]],
              gate=(6092.3, -2850))


def place(cell):
    ctx = Ctx(cell)
    out = []
    bench_spots = [(6021, -2898, 180), (6056, -2935, 90), (6100, -2935, 90),
                   (6033, -2815, 270), (6120, -2882, 180), (6140, -2880, 180), (6070, -2891, 0)]
    for x, y, rot in bench_spots:
        if ctx.free(x, y):
            out.append(("furniture/bench", x, y, round(ctx.gz(x, y), 2), rot, 1.0))
    toys = [(6027, -2811, "furniture/slide", 0), (6031, -2814, "furniture/swing", 90), (6028, -2809, "furniture/spring_rider", 0),
            (6165, -2962, "furniture/slide", 140), (6169, -2964, "furniture/swing", 40),
            (6120, -2878, "furniture/swing", 0), (6132, -2880, "furniture/slide", 200)]
    for x, y, name, rot in toys:
        if ctx.free(x, y):
            out.append((name, x, y, round(ctx.gz(x, y), 2), rot, 1.0))
    for x, y in [(6034, -2812)]:
        if ctx.free(x, y):
            out.append(("furniture/bin_steel", x, y, round(ctx.gz(x, y), 2), 0, 1.0))
    return out