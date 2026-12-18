"""Courtyard and place details for cell c24_21 (Centre / Vazrazhdane east).

The block between Tsar Simeon and the north row is old Sofia: 2-3 floor houses
around shared yards. What the map data leaves blank is what a yard actually
looks like, so this file adds:
  * worn dirt paths where generations of feet cut through the yards,
  * clothes lines strung between poles in the open pockets,
  * a gravel play apron behind the kindergarten,
  * benches, bins, a bike rack and the waste containers at the gravel lane.
Sizes in metres; everything stays inside the cell box and out of the lanes.
"""
import math
from ks import D, ground, rng, Mesh, Wall, surfaces
from shapely.geometry import Point, Polygon, LineString

# ---------------------------------------------------------------- worn paths
PATH_DZ = 0.22                 # over the yard drape AND the areas module's worn grass_dry
                               # patches (.10): 4 cm step at the edge, still reads as dirt
PATHS = [                      # (width, polyline) - cut feet, not planning
    (2.0, [(3042, 2688), (3042, 2698), (3046, 2706), (3052, 2712), (3058, 2720), (3060, 2729)]),
    (1.6, [(3034, 2708), (3042, 2705), (3046, 2706)]),
]
APRON = [(3022, 2727.5), (3044, 2727.5), (3044, 2735), (3022, 2735)]   # kindergarten play apron

# ---------------------------------------------------------------- clothes lines
# (x0, y0, x1, y1): poles at both ends, one sagging line, a few cloths on it
LINES = [
    (3038, 2690, 3046, 2690),
    (3038, 2694.5, 3046, 2694.5),
]
CLOTH = ["#c3ccd2", "#c99a80", "#b9c2b0", "#ece6d6", "#d9cbb0", "#9db28c"]
POLE_H, POLE_R = 2.1, .05
LINE_R, SAG = .012, .18


def build(cell, m, lod):
    r = rng(cell, "yard")
    if lod >= 2: return
    # worn paths and the play apron, draped on the terrain
    for w, pts in PATHS:
        m.drape("gravel", _strip(pts, w), PATH_DZ, 3.0, color="#c9c0ab")   # pale worn dirt-gravel, not rusty clay
    m.drape("gravel", Polygon(APRON), .09, 4.0, color="#d6c9a8")         # sun-lit crushed gravel, not concrete
    if lod: return                                            # lod1: paths only, nothing small
    for x0, y0, x1, y1 in LINES:
        _clothesline(m, r, x0, y0, x1, y1)


def _strip(pts, w):
    """A worn path as one polygon: buffer of the polyline."""
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def _clothesline(m, r, x0, y0, x1, y1):
    """Two poles, a sagging line and cloths pinned to it."""
    z = ground(x0, y0)
    for (x, y) in ((x0, y0), (x1, y1)):
        gz = ground(x, y)
        m.tube("wood", [(x, y, gz), (x, y, gz + POLE_H)], POLE_R, 6, "#86643f")
        m.tube("wood", [(x, y, gz + POLE_H - .25), (x + (x1 - x0) * .06, y + (y1 - y0) * .06, gz + POLE_H - .25)], .03, 5, "#86643f")
    a = (x0, y0, z + POLE_H - .05); b = (x1, y1, ground(x1, y1) + POLE_H - .05)
    n = 6; pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - SAG * math.sin(math.pi * t)))
    m.tube("metal", pts, LINE_R, 5, "#8b8a86")
    # cloths: hanging quads, two per line, facing along the line
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L; nx, ny = -uy, ux
    for i in range(2):
        t = .3 + .4 * i + r.uniform(-.06, .06)
        x = a[0] + dx * t; y = a[1] + dy * t
        zz = a[2] + (b[2] - a[2]) * t - SAG * math.sin(math.pi * t)
        wdt = r.uniform(.4, .6); hgt = r.uniform(.55, .8)
        col = r.choice(CLOTH)
        p0 = (x - ux * wdt / 2, y - uy * wdt / 2, zz); p1 = (x + ux * wdt / 2, y + uy * wdt / 2, zz)
        m.quad("fabric", p0, p1, (p1[0], p1[1], zz - hgt), (p0[0], p0[1], zz - hgt), color=col)


# ---------------------------------------------------------------- props
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06}


def place(cell):
    """Benches, bins, play gear and the container group. z from the surface class."""
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway", "steps"):
            g = sf.get(k)
            if g is not None and g.contains(p): return ground(x, y) + _DZ[k]
        return ground(x, y) + .06
    out = [
        # kindergarten play corner behind the garden
        ("furniture/slide", 3030.0, 2731.0, 210),
        ("furniture/swing", 3036.5, 2731.2, 30),
        ("furniture/bench", 3026.0, 2729.5, 90),
        ("furniture/bin_steel", 3023.5, 2731.5, 0),
        # waste group at the head of the gravel lane
        ("furniture/container", 3060.0, 2730.0, 6),
        ("furniture/bin_steel", 3057.3, 2730.3, 0),
        ("furniture/bin_steel", 3062.0, 2728.4, 0),
        ("furniture/trashbag", 3058.6, 2729.2, 0),
        # benches on the Tsar Simeon side of the south row
        ("furniture/bench", 3040.0, 2656.5, 0),
        ("furniture/bench", 3070.0, 2656.5, 0),
        ("furniture/bin_steel", 3043.5, 2656.8, 0),
        ("furniture/bin_steel", 3073.5, 2656.8, 0),
        # courtyard seats and a bike rack by the cafe
        ("furniture/bench", 3045.0, 2708.5, 150),
        ("furniture/bench", 3140.0, 2698.0, 20),
        ("furniture/bin_steel", 3142.5, 2698.5, 0),
        ("furniture/bike_rack", 3035.0, 2665.5, 0),
    ]
    for name, x, y, rot in out:
        yield name, x, y, z(x, y), rot, 1.0