"""c27_-7 — Данаил Крапчев / Яна Язова, the north-east edge of kv. "Vitosha".

The old village row (small houses, garages) gave way in the 1990s to six-storey
brick and plaster blocks; between them a green wedge of scrub and trees survived.
What the generic modules leave empty here: the worn earth paths the residents
actually walk across the green wedge, a bench or two under its trees, a clothes
line in the courtyard behind the blocks, a transformer cabinet by the service
road, and the waste containers grouped at the block entrances.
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
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L                      # along the line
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
    # ---- worn paths across the green wedge and through the yards
    if lod == 0:
        _path(m, [(3668, -2994), (3669, -2982), (3670, -2970), (3670, -2958), (3669, -2948), (3668, -2938), (3668, -2932)], 1.5)
        _path(m, [(3644, -2936), (3652, -2934), (3660, -2933), (3668, -2932)], 1.4)
        _path(m, [(3627, -2955), (3634, -2951), (3642, -2947), (3650, -2943), (3658, -2938), (3666, -2934), (3668, -2932)], 1.3)
        _path(m, [(3780, -2897), (3780, -2889), (3780, -2881), (3778, -2875), (3776, -2870)], 1.4)
        _path(m, [(3670, -2823), (3676, -2818), (3682, -2813), (3688, -2808)], 1.4)
        _path(m, [(3722, -2842), (3728, -2844), (3734, -2845), (3740, -2844)], 1.5)
    else:
        _path(m, [(3668, -2994), (3669, -2970), (3668, -2932)], 1.5)
        _path(m, [(3627, -2955), (3644, -2945), (3668, -2932)], 1.3)
    # ---- courtyard life
    if lod == 0:
        _clothes_line(m, (3777, -2883), (3782, -2889), r)
        _clothes_line(m, (3703, -2862), (3709, -2863), r, 2)
        _hut(m, 3686, -2946, 0)
        _hut(m, 3730, -2856, 90)


def place(cell):
    sf = surfaces(cell)
    bench = [("furniture/bench", 3607, -2966, -155),          # by the bus stop
             ("furniture/bench_iron", 3672, -2975, 180),      # under the wedge trees
             ("furniture/bench_iron", 3666, -2959, 180),
             ("furniture/bench", 3686, -2937, -90),
             ("furniture/bench_iron", 3779, -2884, 180)]      # courtyard behind the blocks
    for name, x, y, rot in bench:
        yield name, x, y, _z(sf, x, y), rot, 1.0
    yield "furniture/picnic_table", 3676, -2912, _z(sf, 3676, -2912), 20, 1.0
    for name, x, y, rot in (("furniture/container", 3672, -2840, 90),
                            ("furniture/container", 3727, -2862, 0),
                            ("furniture/container", 3662, -2815, 90),
                            ("furniture/bin_steel", 3652, -2826, 0)):
        yield name, x, y, _z(sf, x, y), rot, 1.0