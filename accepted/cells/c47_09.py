"""c47_09 - the university service yard: the road between the faculty blocks and the
depot row, Корпус 9's forecourt, the two park pockets and the tennis courts.
Gets lamps along the service road, benches and bike racks at the forecourt, trees
between the blocks, containers in the depot yard and court-side furniture."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, Mesh, Wall
from ks import roads as R

SVC = [(7679, 388), (7652, 255), (7600, 265), (7590, 223)]     # the service road west of the depot
FORE = (7625, 344)                                             # Корпус 9 forecourt
PLANTER = (7636, 344)
PARK1 = [(7648, 318), (7652, 342), (7645, 285)]
PARK2 = [(7690, 332), (7694, 352), (7686, 360)]
CONTAINERS = [(7706, 262, 90), (7708, 330, 90)]
TRASH = [(7704, 266), (7706, 334), (7710, 380)]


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
    x, y = PLANTER
    if not shapely.contains(hs, Point(x, y)) and not R.in_lane(x, y, .4):
        z = ground(x, y)
        m.prism("brick", _ring(x, y, 1.4), z, z + .45, [_ring(x, y, 1.1)], color="#a4573e")
        m.polygon("soil", _ring(x, y, 1.1), z + .35, [], "#6b5844")


def place(cell):
    hs = _hulls(cell)
    def z(x, y): return ground(x, y)
    def ok(x, y): return not R.in_lane(x, y, .4) and not shapely.contains(hs, Point(x, y))
    r = rng(cell, "yard")

    # lamps along the service road, east side (the yard side)
    for x, y in _along(SVC, 22, 2.6, .05, .95):
        if ok(x, y): yield "lights/lamp_steel", x, y, z(x, y), 0, 1.0

    # Корпус 9 forecourt: benches, bins, bike racks
    for x in (7620, 7628):
        if ok(x, 341): yield "furniture/bench_iron", x, 341, z(x, 341), 0, 1.0
    for x in (7624, 7632):
        if ok(x, 342): yield "furniture/bin_steel", x, 342, z(x, 342), 0, 1.0
    for x in (7616, 7619):
        if ok(x, 341): yield "furniture/bike_rack", x, 341, z(x, 341), 0, 1.0

    # trees between the blocks and in the two park pockets
    for x, y in _along(SVC, 18, 4.5, .1, .9):
        if not ok(x, y): continue
        yield r.choice(["trees/lime", "trees/plane", "trees/ash"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in PARK1 + PARK2:
        if ok(x, y): yield r.choice(["trees/maple", "trees/lime_b", "trees/chestnut"]), x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)

    # tennis courts (7760.8-7798.4, 232.5-274.3): bench and bin west of the fences,
    # floodlight masts at the free corners
    for x, y, n in ((7754, 258, "furniture/bench_iron"), (7756, 262, "furniture/bin_steel")):
        if ok(x, y): yield n, x, y, z(x, y), 90, 1.0
    for x, y in ((7756, 240), (7768, 272)):
        if ok(x, y): yield "lights/lamp_conc", x, y, z(x, y), 0, 1.0

    # depot yard: containers, trash bags, bins
    for x, y, rot in CONTAINERS:
        if ok(x, y): yield "furniture/container", x, y, z(x, y), rot, 1.0
    for x, y in TRASH:
        if ok(x, y): yield "furniture/trashbag", x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
    for x, y in ((7705, 300), (7707, 360)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0