"""c14_08 - the метростанция България end: the 1998-2009 modern rows along Майор
Първан Тошев / Дедеагач, the fibank office, and the fenced greenfield that keeps
its own chain-link fence from the map data.

Hand details: a billboard on the grass by the tram crossing, benches and a bike
rack around the two metro exits, bins by the bus stops. The greenfield, the
parkings and the tree rows are left to the shared modules.
"""
import math
import shapely
from shapely.geometry import Point
from ks.data import D, ground, rng
from ks import roads as R

HS = None
def _free(cell, x, y):
    global HS
    if R.in_lane(x, y): return False
    if HS is None:
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    return not HS.contains(Point(x, y))

def _planter(m, x, y, rot, w=2.0, d=0.9, h=0.55):
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + h / 2 - .05), (w, d, h + .1), rot, color="#b3aca0")
    m.box("soil", (x, y, z + h - .03), (w - .18, d - .18, .08), rot, color="#6a5744", bottom=False)

def _poster(m, P, u0, u1, zz0, zz1, v, col):
    """One flat rectangle on a billboard face (offset 1.5 cm off the paper)."""
    m.quad("flat", P(u0, v, zz0), P(u1, v, zz0), P(u1, v, zz1), P(u0, v, zz1), col)

POSTER = ("#8a7f6a", "#6e7d84", "#7d6a68", "#68755f")   # muted clay/slate/rust/sage

def _billboard(m, x, y, rot, w=4.0, ph=2.4, leg=1.1):
    z = float(ground(x, y))
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    P = lambda u, v, zz: (x + u * C - v * S, y + u * S + v * C, zz)
    for u in (-w / 2 + .5, w / 2 - .5):
        m.tube("metal_dark", [P(u, 0, z - .1), P(u, 0, z + leg + ph)], .08, 6)
    m.box("metal_dark", P(0, 0, z + leg + ph / 2), (w + .12, .14, ph + .12), rot)
    m.quad("flat", P(-w / 2, -.09, z + leg), P(w / 2, -.09, z + leg), P(w / 2, -.09, z + leg + ph), P(-w / 2, -.09, z + leg + ph), "#c9c3b2")
    m.quad("flat", P(w / 2, .09, z + leg), P(-w / 2, .09, z + leg), P(-w / 2, .09, z + leg + ph), P(w / 2, .09, z + leg + ph), "#bab5a5")
    r = rng(x, y, "poster")
    col = r.choice(POSTER)
    u0 = -w / 2 + r.uniform(.15, .5)                      # poster off-centre, some margin
    u1 = min(w / 2 - r.uniform(.1, .4), u0 + r.uniform(1.4, 2.2))
    zz0, zz1 = z + leg + r.uniform(.05, .2), z + leg + ph - r.uniform(.05, .25)
    _poster(m, P, u0, u1, zz0, zz1, -.105, col)          # front
    _poster(m, P, -u1, -u0, zz0, zz1, .105, col)         # back (mirrored)

PLANTERS = ((1095.5, 166.0, 14), (1087.0, 160.5, 14))

def build(cell, m, lod):
    if lod: return
    if _free(cell, 1178.0, 169.0): _billboard(m, 1178.0, 169.0, 180)   # faces бул. България
    if all(_free(cell, x, y) for x, y, _ in PLANTERS):
        for x, y, rot in PLANTERS: _planter(m, x, y, rot)

def place(cell):
    # ---- metro exits ж.к. Стрелбище (1092,160 / 1091,165): benches and a bike rack
    for x, y, rot in ((1096, 163, 250), (1088, 168, 70), (1094, 158, 200)):
        if _free(cell, x, y):
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot, 1.0
    if _free(cell, 1094, 162):
        yield "furniture/bike_rack", 1094, 162, float(ground(1094, 162)) + .13, 104, 1.0
    for x, y in ((1097, 166), (1086, 163)):
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .13, rng(x, y, "bin").uniform(0, 360), 1.0
    # ---- shrubs in the metro-square planters
    for x, y, _ in PLANTERS:
        if _free(cell, x, y):
            yield "trees/shrub", x, y, float(ground(x, y)) + .5, rng(x, y, "shrub").uniform(0, 360), .55
    # ---- bus stop "метростанция България" 0270 with its shelter: a bin beside it
    for x, y in ((1145, 119), (1141, 121)):
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .13, 0, 1.0
    # ---- tram stop at (1047,178): two benches on the pavement
    for x, y, rot in ((1044, 175, 90), (1050, 175, 90)):
        if _free(cell, x, y):
            yield "furniture/bench", x, y, float(ground(x, y)) + .13, rot, 1.0