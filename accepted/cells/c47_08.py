"""c47_08 - the park with its two circular plazas, the depot row of garages and the
surface parking by the main road. The circles get a brick planter in the middle, a
ring of iron benches and park lamps; the depot yard gets containers and bins; the
park paths get a row of trees."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, Mesh, Wall
from ks import roads as R

CIRCLE1 = (7610.5, 47.5)      # south circular plaza (path ring r~7.5)
CIRCLE2 = (7625.0, 126.5)     # north circular plaza (path ring r~5.5)
PATH_S = [(7606, 53), (7617, 108)]          # park footpath south circle -> north
PATH_N = [(7625, 121), (7622, 107)]
PARK_TREES = [(7605, 70), (7612, 88), (7628, 90), (7638, 140), (7630, 150), (7612, 160), (7645, 150), (7608, 132)]
CONTAINERS = [(7700, 215, 20), (7706, 228, 20)]     # head of the garage row, past the last shed
TRASH = [(7698, 219), (7704, 232), (7686, 160)]


def _hulls(cell):
    bx = cell_box(cell).buffer(30)
    hs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)]
    g = shapely.union_all(hs) if hs else Point(1e7, 1e7)
    shapely.prepare(g)
    return g


def _along(pts, step, off, s0=0.0, s1=1.0):
    ln = shapely.LineString(pts)
    a, b = ln.length * s0, ln.length * s1
    n = max(1, int((b - a) / step))
    for i in range(n + 1):
        s = a + (b - a) * i / n
        p = ln.interpolate(s)
        q0 = ln.interpolate(max(0, s - .5)); q1 = ln.interpolate(min(ln.length, s + .5))
        dx, dy = q1.x - q0.x, q1.y - q0.y; L = math.hypot(dx, dy) or 1
        yield p.x - dy / L * off, p.y + dx / L * off


def _ring(cx, cy, r, n=16):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def build(cell, m, lod):
    if lod > 1: return
    hs = _hulls(cell)
    for (cx, cy), r, h in ((CIRCLE1, 2.0, .5), (CIRCLE2, 1.5, .4)):
        if shapely.contains(hs, Point(cx, cy)): continue
        z = ground(cx, cy)
        m.prism("brick", _ring(cx, cy, r), z, z + h, [_ring(cx, cy, r - .3)], color="#a4573e")
        m.polygon("soil", _ring(cx, cy, r - .3), z + h - .1, [], "#6b5844")


def place(cell):
    sf = surfaces(cell); hs = _hulls(cell)
    def z(x, y): return ground(x, y)
    def ok(x, y): return not R.in_lane(x, y, .4) and not shapely.contains(hs, Point(x, y))
    r = rng(cell, "park")

    # benches around both circles, facing the planter
    for (cx, cy), rr in ((CIRCLE1, 10.0), (CIRCLE2, 8.0)):
        for a in (0, 90, 180, 270):
            x = cx + rr * math.cos(math.radians(a)); y = cy + rr * math.sin(math.radians(a))
            if not ok(x, y): continue
            yield "furniture/bench_iron", x, y, z(x, y), (a + 180) % 360, 1.0
        for a in (45, 225):
            x = cx + (rr + 1.5) * math.cos(math.radians(a)); y = cy + (rr + 1.5) * math.sin(math.radians(a))
            if ok(x, y): yield "lights/lamp_park", x, y, z(x, y), 0, 1.0
        x = cx + rr + .8; y = cy
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
        x = cx - rr - .8; y = cy + 1
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # trees along the two park paths and scattered on the grass
    for x, y in _along(PATH_S, 12, 2.6, .1, .9):
        if ok(x, y): yield r.choice(["trees/lime", "trees/plane", "trees/ash"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in _along(PATH_N, 8, 2.6, .1, .9):
        if ok(x, y): yield "trees/maple", x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in PARK_TREES:
        if ok(x, y): yield r.choice(["trees/oak", "trees/lime_b", "trees/chestnut", "trees/ash_b"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)

    # depot yard: containers, trash bags, bins between the road and the garage row
    for x, y, rot in CONTAINERS:
        if ok(x, y): yield "furniture/container", x, y, z(x, y), rot, 1.0
    for x, y in TRASH:
        if ok(x, y): yield "furniture/trashbag", x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in ((7684, 110), (7686, 170), (7692, 196)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # the surface parking by the main road: light and a bin
    for x, y in ((7741, 86), (7752, 128)):
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 0, 1.0
    if ok(7748, 120): yield "furniture/bin_steel", 7748, 120, z(7748, 120), 0, 1.0