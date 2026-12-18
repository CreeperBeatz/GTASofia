"""c04_13: Praktiker (DIY hypermarket), its customer car park, the substation kiosk.

The car park is bare asphalt in the data; add what a DIY store's lot really has:
trolley corrals by the entrances, bins, a bike rack where OSM maps one, a planter
by the entrance so the long glass wall does not read as a warehouse.
"""
import math
from shapely.geometry import Point, box, LineString
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

B = box(-1000, 1000, -800, 1200)


def _z(x, y, S):
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and g.covers(p): return ground(x, y) + dz
    return ground(x, y)


def _corral(m, x, y, z, rot, r):
    """open steel trolley corral 2.4 x 1.1 x 0.95: tube frame, few bars on the long sides"""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    def T(u, v, h): return (x + u * ca - v * sa, y + u * sa + v * ca, z + h)
    W, Dp, H = 1.2, .55, .95                       # along, across, up
    STEEL = "#5c6165"
    top = [T(-W, -Dp, H), T(W, -Dp, H), T(W, Dp, H), T(-W, Dp, H), T(-W, -Dp, H)]
    m.tube("metal", top, .022, 5, STEEL)
    for u in (-W, W):
        for v in (-Dp, Dp):
            m.tube("metal", [T(u, v, 0), T(u, v, H)], .028, 5, STEEL)
    n = 5
    for k in range(1, n):
        u = -W + 2 * W * k / n
        for v in (-Dp, Dp):
            m.tube("metal", [T(u, v, .1), T(u, v, H)], .016, 4, STEEL)
    m.polygon("concrete", [T(-W, -Dp, 0), T(W, -Dp, 0), T(W, Dp, 0), T(-W, Dp, 0)], z)


def build(cell, m, lod):
    if lod >= 1: return
    S = surfaces(cell); r = rng(cell, "c04_13")
    b = D.by_id.get("w1283566524")
    if b is None: return
    # trolley corrals just out from the two mapped entrances (edge 3 of the ring)
    R3 = b.ring; E = {e["i"]: e for e in b.edges}
    e = E[3]; p0 = R3[3]; p1 = R3[0]
    ln = math.dist(p0, p1); d = ((p1[0] - p0[0]) / ln, (p1[1] - p0[1]) / ln); nrm = (d[1], -d[0])
    for at in (101.9,):                            # the second entrance falls in the next cell
        x = p0[0] + d[0] * at + nrm[0] * 3.2; y = p0[1] + d[1] * at + nrm[1] * 3.2
        if B.contains(Point(x, y)):
            _corral(m, x, y, ground(x, y), math.degrees(math.atan2(d[1], d[0])), r)
    # low planter blocks flanking the entrance walk
    for s in (-1, 1):
        x = p0[0] + d[0] * 101.9 + nrm[0] * 1.6 - d[0] * 3.5 * s
        y = p0[1] + d[1] * 101.9 + nrm[1] * 1.6 - d[1] * 3.5 * s
        if B.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            z = ground(x, y)
            m.box("concrete", (x, y, z + .25), (1.6, .5, .5), math.degrees(math.atan2(d[1], d[0])), color="#a9a49a")
            m.box("grass", (x, y, z + .52), (1.45, .36, .06), math.degrees(math.atan2(d[1], d[0])))


def place(cell):
    S = surfaces(cell); r = rng(cell, "c04_13")
    bs = [b for b in D.in_cell("buildings", cell)]
    def ok(x, y, lane=.35):
        p = Point(x, y)
        return B.contains(p) and not R.in_lane(x, y, lane) and not any(b.poly().buffer(-.25).contains(p) for b in bs)
    # bins and a bench by the entrance / crossing
    for x, y in ((-913.9, 1173.4), (-908.4, 1167.0), (-920.2, 1178.9)):
        if ok(x, y): yield "furniture/bin_steel", x, y, _z(x, y, S), r.uniform(0, 360), 1.0
    x, y = -917.6, 1172.0
    if ok(x, y): yield "furniture/bench", x, y, _z(x, y, S), 122, 1.0
    # bike racks on the two mapped bicycle_parking spots
    for p in [p for p in D.points.get("bicycle_parking", []) if p.get("cell") == cell]:
        x, y = p["x"] + 1.2, p["y"]
        if ok(x, y): yield "furniture/bike_rack", x, y, _z(x, y, S), p.get("road_dir", 0) + 90, 1.0