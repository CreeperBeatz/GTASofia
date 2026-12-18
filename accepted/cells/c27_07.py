"""c27_07 - пл. Велчова завера and the park on Йосиф Петров.

Hand-made detail the modules do not draw:
  * the three mapped billboards (posts, frame, plain muted poster panels),
  * flower beds and worn dirt paths in the park / playground green,
  * a couple of benches and bins on the park footways (the mapped ones stay with the furniture module).
Standalone file: no imports from other gen/cells files.
"""
import math

import shapely
from shapely.geometry import Point

from ks import D, ground, rng, surfaces

# ----------------------------------------------------------------- billboards
# mapped billboard points; rotation chosen by hand so the panel faces the nearest road
BILLBOARDS = (
    (3717.0, -150.8, 100.0, 6.0),    # south rim of the square, faces the пл. Велчова завера road
    (3686.0, -130.0, -60.0, 5.0),    # by the Бъчноварите side, faces бул. Джеймс Баучер
    (3632.1, -56.8, 215.0, 5.0),     # bend of Св. Наум, faces the traffic coming round it
)
BB_W, BB_H = 2.5, 5.3                # poster height range above ground
POST_R, POST_IN = 0.09, 2.1          # steel posts
# poster graphics: muted colour bands (no brands, no invented logos)
BANDS = ((0.00, 0.34, "#8a97a3"), (0.34, 0.62, "#c9c2b2"), (0.62, 1.00, "#93a08b"))


def _billboard(m, x, y, rot, w, r):
    a = math.radians(rot)
    d = (math.cos(a), math.sin(a))           # panel normal
    u = (-d[1], d[0])                        # along the panel
    z0 = float(ground(x, y))
    top, bot = z0 + BB_H, z0 + BB_H - BB_W
    for s in (-1, 1):                        # two posts, sunk 0.3 into the ground
        px, py = x + u[0] * s * POST_IN, y + u[1] * s * POST_IN
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz - 0.3), (px, py, top - 0.15)], POST_R, sides=6, color="#4a4d52")
    hw = w / 2
    P = lambda uu, zz: (x + u[0] * uu, y + u[1] * uu, zz)
    m.quad("flat", P(-hw, bot), P(hw, bot), P(hw, top), P(-hw, top), "#d8d5cc")       # board front
    q = lambda uu, zz: (x + u[0] * uu - d[0] * 0.12, y + u[1] * uu - d[1] * 0.12, zz)
    m.quad("metal_dark", q(hw, bot), q(-hw, bot), q(-hw, top), q(hw, top), "#54575c")  # frame back, 12 cm behind
    # colour bands on the front, 2 cm out so nothing is coplanar
    P2 = lambda uu, zz: (x + u[0] * uu + d[0] * 0.02, y + u[1] * uu + d[1] * 0.02, zz)
    for u0, u1, col in BANDS:
        m.quad("flat", P2(-hw + 0.15 + (w - 0.3) * u0, bot + 0.15), P2(-hw + 0.15 + (w - 0.3) * u1, bot + 0.15),
               P2(-hw + 0.15 + (w - 0.3) * u1, top - 0.15), P2(-hw + 0.15 + (w - 0.3) * u0, top - 0.15), col)
    # frame edge on top
    m.quad("metal_dark", P(-hw, top), P(hw, top), q(hw, top), q(-hw, top), "#54575c")
    m.quad("metal_dark", P(-hw, bot), P(hw, bot), q(hw, bot), q(-hw, bot), "#54575c")


# ----------------------------------------------------------------- park green
PARK_CENTRE = (3717.0, -90.0)
BEDS = ((3705.0, -88.0, 20.0), (3711.0, -70.0, -15.0), (3729.0, -72.0, 30.0),
        (3730.0, -108.0, 10.0), (3704.0, -109.0, -25.0))
BED_A, BED_B = 2.6, 1.3                   # flower bed ellipse radii
FLOWER_COLS = ("#a34f45", "#c2a13f", "#c9c2b2", "#8f5f7d")

PATHS = (                            # worn dirt routes through the grass
    ((3696.0, -90.0), (3703.0, -94.0), (3711.0, -95.0), (3713.0, -99.0)),
    ((3714.0, -113.0), (3713.0, -106.0), (3713.5, -101.0)),
    ((3722.0, -92.0), (3729.0, -82.0), (3732.0, -71.0)),
)
PATH_W = 1.1
PATH_DZ = 0.09                          # over the grass drape at 0.06, under pavement at 0.13


def build(cell, m, lod):
    sf = surfaces(cell)
    green = shapely.union_all([sf[k] for k in ("grass", "wood", "yard") if k in sf])
    on_green = lambda x, y: green.contains(Point(x, y))
    r = rng(cell, "detail")

    for x, y, rot, w in BILLBOARDS:
        if not R_in_lane(x, y):
            _billboard(m, x, y, rot, w, r)

    if lod == 0:
        for bx, by, bang in BEDS:
            if not on_green(bx, by):
                continue
            a = math.radians(bang)
            ring = [(bx + BED_A * math.cos(t) * math.cos(a) - BED_B * math.sin(t) * math.sin(a),
                     by + BED_A * math.cos(t) * math.sin(a) + BED_B * math.sin(t) * math.cos(a))
                    for t in [i * math.pi / 8 for i in range(16)]]
            if not all(on_green(*p) for p in ring[::4]):
                continue
            m.drape("soil", shapely.Polygon(ring), dz=PATH_DZ, step=2.0, color="#6f5b49")
            for i in range(14):                            # a few flowers
                t = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.random()) * 0.85
                fx = bx + BED_A * rr * math.cos(t) * math.cos(a) - BED_B * rr * math.sin(t) * math.sin(a)
                fy = by + BED_A * rr * math.cos(t) * math.sin(a) + BED_B * rr * math.sin(t) * math.cos(a)
                fz = float(ground(fx, fy)) + 0.16
                col = FLOWER_COLS[r.randrange(len(FLOWER_COLS))]
                m.tri("flat", [(fx - 0.09, fy, fz - 0.12), (fx + 0.09, fy, fz - 0.12), (fx, fy, fz + 0.06)], color=col)
                m.tri("flat", [(fx + 0.09, fy, fz - 0.12), (fx - 0.09, fy, fz - 0.12), (fx, fy, fz + 0.06)], color=col)

    for pts in PATHS:
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#c9bda6")


def R_in_lane(x, y):
    from ks import roads as RO
    return RO.in_lane(x, y, 0.4)


# ----------------------------------------------------------------- props
SEATS = (                                # benches and bins on the mapped park footways (verified on pavement)
    ("bench", 3697.0, -84.0, 88.0),
    ("bench_iron", 3698.0, -79.0, 95.0),
    ("bench", 3731.0, -64.0, 250.0),
    ("bin_steel", 3715.0, -104.0, 0.0),
    ("bin_stone", 3734.0, -96.0, 0.0),
)


def place(cell):
    sf = surfaces(cell)
    walk = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if k in sf])
    for name, x, y, rot in SEATS:
        if not walk.contains(Point(x, y)) or R_in_lane(x, y):
            continue
        yield "furniture/" + name, x, y, float(ground(x, y)) + 0.13, rot, 1.0