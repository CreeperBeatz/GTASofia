"""c46_09 - the ВТУ "Тодор Каблешков" campus yard: Ректорат plaza, the service loop,
the small-house row and the football pitch edge. The plaza is wide open paving, so it
gets the things a campus plaza lives on: lamp posts, benches, bins, bike racks, a row
of plane trees and brick planters. Sizes in metres."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, Mesh, Wall
from ks import roads as R

# the two campus roads the plaza faces (centre lines from roads.json)
LOOP = [(7463, 251), (7508, 280), (7520, 310), (7531, 371), (7557, 371)]
EW = [(7407, 268), (7463, 251), (7499, 243), (7523, 238), (7539, 234), (7590, 223)]

PLANTERS = [(7495, 265), (7500, 290), (7505, 315), (7505, 340)]   # brick planters, plaza west of the loop
PLANT = 2.2                                                       # planter outer size
PLANT_H = 0.5


def _hulls(cell):
    bx = cell_box(cell).buffer(30)
    hs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)]
    g = shapely.union_all(hs) if hs else Point(1e7, 1e7)
    shapely.prepare(g)
    return g


def _along(pts, step, off, s0=0.0, s1=1.0):
    """Points `off` m to the left of the polyline, every `step` m over the s0..s1 part."""
    ln = shapely.LineString(pts)
    a, b = ln.length * s0, ln.length * s1
    n = max(1, int((b - a) / step))
    for i in range(n + 1):
        s = a + (b - a) * i / n
        p = ln.interpolate(s)
        q0 = ln.interpolate(max(0, s - .5)); q1 = ln.interpolate(min(ln.length, s + .5))
        dx, dy = q1.x - q0.x, q1.y - q0.y; L = math.hypot(dx, dy) or 1
        yield p.x - dy / L * off, p.y + dx / L * off


def _paved(sf):
    g = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]
    u = shapely.union_all(g) if g else shapely.Polygon(); shapely.prepare(u); return u


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell); hs = _hulls(cell)
    for x, y in PLANTERS:
        h = PLANT / 2
        corners = [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
        if R.in_lane(x, y, .4) or any(shapely.contains(hs, Point(*c)) for c in corners): continue
        z = ground(x, y)
        h = PLANT / 2
        ring = [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
        hole = [(x - h + .25, y - h + .25), (x + h - .25, y - h + .25), (x + h - .25, y + h - .25), (x - h + .25, y + h - .25)]
        m.prism("brick", ring, z, z + PLANT_H, [hole], color="#a4573e")
        m.polygon("soil", hole, z + PLANT_H - .12, [], "#6b5844")


def place(cell):
    sf = surfaces(cell); hs = _hulls(cell); pav = _paved(sf)
    def z(x, y): return ground(x, y) + (.13 if shapely.contains(pav, Point(x, y)) else 0.0)
    def ok(x, y): return not R.in_lane(x, y, .4) and not shapely.contains(hs, Point(x, y))

    # lamps: the loop and the east-west road get their light every ~24 m
    for x, y in _along(LOOP, 24, 2.8, .05, .95):
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 0, 1.0
    for x, y in _along(EW, 26, 2.8, .25, 1.0):
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 180, 1.0
    # park-style lamps at the two plaza corners
    for x, y in ((7524, 262), (7530, 330)):
        if ok(x, y): yield "lights/lamp_park", x, y, z(x, y), 0, 1.0

    # benches and bins along the loop, facing the plaza (bins a step further out)
    for x, y in _along(LOOP, 15, 3.4, .1, .9):
        if not ok(x, y): continue
        yield "furniture/bench_iron", x, y, z(x, y), 90, 1.0
    for i, (x, y) in enumerate(_along(LOOP, 15, 4.8, .1, .9)):
        if i % 2 == 0 and ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    # benches on the Ректорат forecourt
    for x in (7533, 7538, 7545, 7552):
        if ok(x, 216): yield "furniture/bench_iron", x, 216, z(x, 216), 0, 1.0
    if ok(7536, 214): yield "furniture/bin_steel", 7536, 214, z(7536, 214), 0, 1.0
    # bike racks by the Ректорат entrance
    for x in (7548, 7551, 7554):
        if ok(x, 213): yield "furniture/bike_rack", x, 213, z(x, 213), 0, 1.0

    # trees: a row of planes along the loop, limes along the east-west road
    r = rng(cell, "campus-trees")
    for x, y in _along(LOOP, 18, 5.0, .05, .95):
        if not ok(x, y): continue
        yield r.choice(["trees/plane", "trees/lime", "trees/chestnut"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in _along(EW, 26, 5.0, .3, 1.0):
        if not ok(x, y): continue
        yield r.choice(["trees/lime", "trees/ash", "trees/maple"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    # shrubs in the planters
    for x, y in PLANTERS:
        if not ok(x, y): continue
        yield "trees/shrub", x, y, ground(x, y) + PLANT_H - .2, r.uniform(0, 360), r.uniform(.9, 1.15)