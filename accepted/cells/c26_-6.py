"""c26_-6 — the Mogilata house row and the big green wedge of Vitosha Northeast.

The park fills most of this cell: 166 trees, worn dirt paths where people
actually walk between the houses and the parking, benches by the wedge, a
clothes line behind the house row, a transformer hut by the service lane.
Nothing invented that the map does not already show - the houses, the parking
bays and the trees come from the data; this file only adds what walks on them.
"""
import math
from ks import ground, rng, surfaces

# ---- colours (muted, sun-faded) ------------------------------------------------
CLOTH = ["#8f4a3e", "#48687a", "#a89a78", "#6d7a62", "#8a8478", "#7a5666", "#4a5f74"]
HUT = "#b3aea2"

_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "cycleway": .13,
       "grass": .06, "yard": .06, "wood": .06, "bare": .02, "parking": .0}
_ORDER = ("pavement", "path_paved", "path_unpaved", "cycleway", "yard", "grass", "wood", "bare", "parking")


def _surf(sf, x, y):
    from shapely.geometry import Point
    pt = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return k
    return None


def _z(sf, x, y, extra=0.0):
    k = _surf(sf, x, y)
    return float(ground(x, y)) + _DZ.get(k, 0.0) + extra


def _path(m, pts, w=1.6, dz=.09):
    """Worn earth path: a flat soil ribbon lying just above grass and yard."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color="#8a7d66")


def _clothes_line(m, p, q, r, n_cloth=3):
    """Two steel posts and two sagging wires with a few pieces of laundry."""
    (x0, y0), (x1, y1) = p, q
    for x, y in (p, q):
        z = ground(x, y)
        m.tube("metal", [(x, y, z), (x, y, z + 2.05)], .028, 6)
    dx, dy = x1 - x0, y1 - y0
    for h in (1.5, 1.82):
        pts = []
        for t in (0.0, .25, .5, .75, 1.0):
            x, y = x0 + dx * t, y0 + dy * t
            pts.append((x, y, ground(x, y) + h - .1 * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, .006, 4)
    for i in range(n_cloth):
        t = .18 + .3 * i + r.uniform(-.05, .05)
        x, y = x0 + dx * t, y0 + dy * t
        zt = ground(x, y) + 1.82 - .1 * math.sin(math.pi * t)
        w = .55 + .25 * r.random()
        hgt = .6 + .3 * r.random()
        c = CLOTH[int(r.random() * len(CLOTH))]
        ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
        a = (x - ux * w / 2, y - uy * w / 2, zt)
        b = (x + ux * w / 2, y + uy * w / 2, zt)
        m.quad("fabric", a, b, (b[0], b[1], b[2] - hgt), (a[0], a[1], a[2] - hgt), color=c)


def _hut(m, x, y, rot=0.0):
    """Transformer cabinet: concrete box, overhanging flat cap, two-leaf steel door, louvered vents."""
    from ks import Wall
    z = float(ground(x, y))
    a, b, h = 1.15, .8, 2.15                     # half lengths, height
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]
    m.prism("concrete", P, z, z + h, color=HUT)
    m.prism("concrete", [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                         ((-a - .12, -b - .12), (a + .12, -b - .12), (a + .12, b + .12), (-a - .12, b + .12))],
            z + h, z + h + .1, color="#8f8b81")
    # door on the -v side: two leaves a little proud of the wall, u .35..1.95
    w = Wall(P[0], P[1], z, z + h)               # faces out (-v after CCW ring)
    m.panel("metal_dark", w, .35, .12, 1.6, 1.8, n=.02, color="#454545")
    m.block("metal", w, 1.12, .12, .06, 1.8, .02, .04)           # seam between the leaves
    for u in (1.0, 1.24):
        m.block("metal", w, u, .95, .06, .2, .02, .06)           # handles
    m.block("concrete", w, .45, 0.0, 1.4, .06, 0.0, .35)         # step in front of the door
    # louvered vents on the +v side: dark panel with slats standing 5 cm out
    w2 = Wall(P[2], P[3], z, z + h)
    m.panel("metal_dark", w2, .5, .85, 1.3, .85, n=.015, color="#3d3d3d")
    for i in range(4):
        m.block("metal_dark", w2, .55, .95 + i * .18, 1.2, .05, .02, .05, color="#4a4a4a")


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod > 1:
        return
    # ---- worn dirt paths through the park wedge (Q1 bends around the
    #      Mogilata 13 house, whose ring reaches y -2664.5)
    if lod == 0:
        _path(m, [(3522, -2659), (3516, -2661.5), (3510, -2662.5), (3506.5, -2666),
                  (3498, -2671), (3486, -2677), (3474, -2683), (3462, -2689)], 1.4)
        _path(m, [(3540, -2655), (3528, -2659), (3520, -2661), (3516, -2661.5)], 1.3)
        _path(m, [(3512, -2640), (3506, -2644), (3500, -2648), (3494, -2652)], 1.2)
    else:
        _path(m, [(3522, -2659), (3510, -2662.5), (3506.5, -2666), (3498, -2671),
                  (3474, -2683), (3462, -2689)], 1.4)
        _path(m, [(3540, -2655), (3520, -2661), (3516, -2661.5)], 1.3)
    # ---- courtyard life
    if lod == 0:
        _clothes_line(m, (3505, -2645), (3511, -2642), r, 2)
        _hut(m, 3583, -2724, 0)


def place(cell):
    sf = surfaces(cell)
    bench = [("furniture/bench", 3482, -2681.5, 90),    # by the main wedge path
             ("furniture/bench", 3521, -2663, 90),      # under the trees, facing the path
             ("furniture/bench", 3420, -2740, -90),     # park edge near the parking
             ("furniture/bench", 3556, -2626, 180)]     # north end of the wedge
    for name, x, y, rot in bench:
        yield name, x, y, _z(sf, x, y), rot, 1.0
    yield "furniture/picnic_table", 3470, -2688, _z(sf, 3470, -2688), 20, 1.0
    for name, x, y, rot in (("furniture/container", 3405, -2745, 90),     # by the parking
                            ("furniture/container", 3560, -2658, 0)):     # service side
        yield name, x, y, _z(sf, x, y), rot, 1.0
    yield "furniture/bin_steel", 3556, -2662, _z(sf, 3556, -2662), 0, 1.0