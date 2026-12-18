"""c14_07 - ж.к. Стрелбище: the 1968 panel slab (бл.11), the 1981 tower (бл.12)
and the low Дедеагач / Мила родина houses around them.

Hand details on top of the shared modules:
 - the pedestrian plaza (w506559394, 1124 m2) gets three concrete planters with
   shrubs, iron benches and steel bins;
 - a steel billboard stands by the east car park (OSM billboard point);
 - the big playground (w495758788) gets a bench pair and a bin on its north corner.
Everything is filtered against traffic lanes and building footprints.
"""
import math
import shapely
from shapely.geometry import Point
from ks.data import D, ground, rng
from ks import roads as R

HS = None
def _free(cell, x, y):
    """True where a person-sized object may stand: out of the lanes, out of buildings."""
    global HS
    if R.in_lane(x, y): return False
    if HS is None:
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    return not HS.contains(Point(x, y))

def _planter(m, x, y, rot, w=2.0, d=0.9, h=0.55):
    """Cast concrete planter with a soil top."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + h / 2 - .05), (w, d, h + .1), rot, color="#b3aca0")
    m.box("soil", (x, y, z + h - .03), (w - .18, d - .18, .08), rot, color="#6a5744", bottom=False)

def _poster(m, P, u0, u1, zz0, zz1, v, col):
    """One flat rectangle on a billboard face (offset 1.5 cm off the paper)."""
    m.quad("flat", P(u0, v, zz0), P(u1, v, zz0), P(u1, v, zz1), P(u0, v, zz1), col)

POSTER = ("#8a7f6a", "#6e7d84", "#7d6a68", "#68755f")   # muted clay/slate/rust/sage

def _billboard(m, x, y, rot, w=4.0, ph=2.4, leg=1.1):
    """Two steel legs, dark frame, weathered-paper poster both sides (no invented logos)."""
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

PLANTERS = ((1141.0, -12.0, 18), (1145.5, -8.5, 18), (1150.0, -4.0, 18))

def build(cell, m, lod):
    if lod: return                                       # near views carry the detail
    if all(_free(cell, x, y) for x, y, _ in PLANTERS):
        for x, y, rot in PLANTERS: _planter(m, x, y, rot)
    if _free(cell, 1198.0, -129.0): _billboard(m, 1198.0, -129.0, 262)   # faces the car park

def place(cell):
    # ---- pedestrian plaza: iron benches towards the middle, bins, a bike rack
    for x, y, rot in ((1146, -15, 30), (1151, -11, 10), (1155, -7, 330), (1148, -21, 60)):
        if _free(cell, x, y):
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot, 1.0
    for x, y in ((1146, -3), (1157, -14)):
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .13, rng(x, y, "bin").uniform(0, 360), 1.0
    if _free(cell, 1149, -20):
        yield "furniture/bike_rack", 1149, -20, float(ground(1149, -20)) + .13, 108, 1.0
    # ---- shrubs in the planters
    for x, y, _ in PLANTERS:
        if _free(cell, x, y):
            yield "trees/shrub", x, y, float(ground(x, y)) + .5, rng(x, y, "shrub").uniform(0, 360), .55
    # ---- big playground north corner: two benches and a bin just outside the fence line
    for x, y, rot in ((1110, -153, 130), (1119, -157, 150)):
        if _free(cell, x, y):
            yield "furniture/bench", x, y, float(ground(x, y)) + .06, rot, 1.0
    if _free(cell, 1112, -155):
        yield "furniture/bin_steel", 1112, -155, float(ground(1112, -155)) + .06, 0, 1.0