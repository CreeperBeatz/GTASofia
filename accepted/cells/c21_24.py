"""Cell c21_24 — centre of "Vazrazhdane East": the old villa-and-garden quarter
between бул. Христо Ботев and бул. Кръстец, the БМ street with its 1960s co-ops,
the school yard of ОУ "Йосиф Ковачев" in the north-east and small gardens along
Козлодуй in the south.

What the cell adds on top of the archetypes:
  * worn footpaths (pale gravel-dirt ribbons, dz 0.13 — above the yard patches,
    the building aprons and the grass drape, still flat enough to be checked
    as ground):
    a diagonal desire line and an edge path across the school yard, a service
    strip behind the school, and alley paths threading the old-town gardens;
  * three clotheslines in the garden pockets between the old houses;
  * two small vegetable plots with post-and-wire fencing along Козлодуй;
  * a bench or two on the verge north of Клокотница and in the school yard,
    bins beside the paths (place()).

All positions were validated against the building polygons and the lane buffer:
paths stay >= 0.4 m clear of walls and lanes, poles/props out of the lanes.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces

PATH_DZ = 0.13           # clear of the grass drape (ground+.06 on an 8 m chord that can
                         # sag a few cm below the terrain) and of the .08 aprons; still
                         # below the checker's 0.2 m "stands up" threshold
PLOT_DZ = 0.12           # the bed soil sits just above the surrounding grass
POLE_H = 2.05            # clothesline pole height
POLE_R = .028
WIRE_R = .008
WIRE_SAG = .12
PLOT_POST_H = .85
PLOT_POST_R = .035
POST_WOOD = "#6f5638"    # weathered stake, not pale timber

# sun-faded laundry, muted
CLOTH = ("#d8d4c6", "#a9bac2", "#c7b8a1", "#9ba48d", "#c2beb2", "#b7c4c9")


def _zg(x, y):
    return float(ground(x, y))


# ------------------------------------------------------------------ the paths
# worn footpaths: pale compacted gravel-dirt (the same family as the shared
# unpaved tracks in gen/ground/paths.py) — light enough to read on grass and
# on the dark yard, dusty enough not to look freshly laid
WORN = ("#e0dacc", "#d8d1c1", "#cec4b2")


def _path(m, pts, w, tint):
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=tint)


def _paths(m, r):
    # school yard: edge path by the road, the diagonal desire line across it,
    # and the worn strip between the school and the service road behind it
    _path(m, [(2543, 3368), (2543, 3312)], 1.5, r.choice(WORN))
    _path(m, [(2545, 3369), (2561, 3350), (2596, 3309)], 1.4, r.choice(WORN))
    _path(m, [(2552, 3382.5), (2590, 3383.5)], 1.0, r.choice(WORN))
    # old town: alleys through the garden pockets between the rows
    _path(m, [(2478, 3276.7), (2524, 3265.7)], 0.9, r.choice(WORN))
    _path(m, [(2528.5, 3300), (2530.5, 3372)], 0.9, r.choice(WORN))
    _path(m, [(2472, 3337), (2465, 3277)], 0.9, r.choice(WORN))
    _path(m, [(2539.5, 3272), (2540.5, 3293)], 0.9, r.choice(WORN))


# ------------------------------------------------------------------ clotheslines
def _wire_pt(a, b, za, zb, t):
    """Point on the sagging wire between two pole tops, t = 0..1."""
    sag = WIRE_SAG * math.sin(math.pi * t)
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t - sag)


def _clothesline(m, a, b, r):
    za, zb = _zg(*a) + POLE_H, _zg(*b) + POLE_H
    for p, gz in ((a, _zg(*a)), (b, _zg(*b))):
        m.tube("metal", [(p[0], p[1], gz - .05), (p[0], p[1], gz + POLE_H)], POLE_R, sides=6)
    ts = [0, .25, .5, .75, 1]
    m.tube("metal_dark", [_wire_pt(a, b, za, zb, t) for t in ts], WIRE_R, sides=4, caps=False)
    # laundry: 2-3 pieces of cloth hanging from the wire
    n = r.randint(2, 3)
    for i in range(n):
        t0 = .12 + .76 * (i + r.uniform(.0, .5)) / n
        t1 = min(t0 + r.uniform(.16, .26), .95)
        h = r.uniform(.95, 1.35)
        c = r.choice(CLOTH)
        p00, p10 = _wire_pt(a, b, za, zb, t0), _wire_pt(a, b, za, zb, t1)
        sway = r.uniform(-.05, .05)
        p11 = (p10[0] + sway, p10[1] + sway * .6, p10[2] - h)
        p01 = (p00[0] + sway, p00[1] + sway * .6, p00[2] - h)
        m.quad("fabric", p00, p10, p11, p01, c)


# ------------------------------------------------------------------ garden plots
def _plot(m, x0, y0, x1, y1, r):
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m.drape("soil", Polygon(ring), PLOT_DZ, 2, r.choice((None, "#cbb59a", "#d9c9b2")))
    xm = (x0 + x1) / 2
    posts = [(x0, y0), (xm, y0), (x1, y0), (x1, y1), (xm, y1), (x0, y1)]
    bases = []
    for p in posts:
        gz = _zg(*p)
        m.tube("wood", [(p[0], p[1], gz - .05), (p[0], p[1], gz + PLOT_POST_H)], PLOT_POST_R,
               sides=5, color=POST_WOOD)
        bases.append((p[0], p[1], gz))
    for h in (.45, PLOT_POST_H - .02):
        pts = [(p[0], p[1], p[2] + h) for p in bases]
        m.tube("metal_dark", pts + [pts[0]], .012, sides=4, caps=False)   # closed wire loop


# ------------------------------------------------------------------ props
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "bare": .06, "playground": .06, "flowerbed": .06}


def _z(sf, x, y):
    c = None
    for k, g in sf.items():
        if g is not None and shapely.covers(g, Point(x, y)):
            c = k
            break
    return float(ground(x, y)) + _DZ.get(c, 0.0)


def place(cell):
    sf = surfaces(cell)
    # benches: two on the verge north of Клокотница facing the street,
    # one under the school yard's diagonal path facing the school
    for x, y, rot in ((2480, 3390, -90), (2515, 3390, -84), (2552, 3348, -18)):
        r = rng(cell, "bench", x, y)
        yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), .92 + .16 * r.random()
    # bins beside the paths
    for x, y in ((2545, 3325), (2527.5, 3307)):
        r = rng(cell, "bin", x, y)
        yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0


# ------------------------------------------------------------------ entry point
def build(cell, m, lod):
    r = rng(cell, "c21_24")
    _paths(m, r)
    if lod >= 1:
        return
    _clothesline(m, (2504, 3289), (2509, 3294), r)
    _clothesline(m, (2481, 3296), (2489, 3299), r)
    _clothesline(m, (2555, 3290), (2563, 3292), r)
    _plot(m, 2556, 3201, 2561.5, 3204.5, r)
    _plot(m, 2566, 3201, 2571.5, 3204.5, r)