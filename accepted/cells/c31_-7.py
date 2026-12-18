"""c31_-7 (Studentski grad, middle): the park between the retail rows and бл.12 gets
worn paths, benches and the open terrace of Парк-ресторант Биляна - deck, round tables,
parasols and planters on the grass east of the restaurant."""
import math
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PATH_W = 1.7
PATH_DZ = .135

PATHS = [
    ([(4466, -2948), (4472, -2955), (4480, -2962), (4490, -2966)], 1.8),
    ([(4514, -2928), (4520, -2936), (4527, -2945)], 1.5),
    ([(4500, -2881), (4508, -2877), (4516, -2874)], 1.5),
    ([(4462, -2946), (4468, -2952), (4476, -2958), (4484, -2962)], 1.5),
]

SEATS = [
    (4512, -2936, 60, "bench_iron"),
    (4501, -2938, 45, "bench"),
    (4552, -2897, 200, "bench_iron"),
    (4489, -2872, 90, "bench"),
    (4517, -2931, 120, "bench_iron"),
    (4466, -2960, 0, "bench"),
]
BITS = [
    (4512, -2929, "bin_steel"),
    (4471, -2927, "bin_steel"),
    (4528, -2882, "bin_steel"),
    (4468, -2918, "bike_rack"),
    (4527, -2884, "bike_rack"),
]

# the terrace: deck centre, size, tables (x, y, parasol?), planters - on the open
# grass south-east of the restaurant, clear of every building footprint
DECK = (4464.0, -2950.0, 9.6, 6.0)
TABLES = [(4461.0, -2949.5, 1), (4465.5, -2950.5, 0), (4462.5, -2952.3, 1), (4467.0, -2948.6, 0)]
PLANTERS = [(4460.4, -2947.8), (4467.8, -2952.2), (4460.4, -2952.2)]
PARASOL_H = 2.3
PARASOL_R = 1.35
PARASOL_COL = ("#b3aa9c", "#a9b0a4")     # sun-faded canvas, two tones

_ORDER = (("building", None), ("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
          ("parking", 0.0), ("carriageway", 0.0), ("path_unpaved", .02),
          ("grass", .06), ("wood", .06), ("yard", .06))
_AVOID = {"carriageway", "parking", "building"}


def _cls(sf, x, y):
    p = Point(x, y)
    for k, _dz in _ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return "other"


def _path(m, sf, pts, w):
    w += .3
    ls = LineString(pts)
    n = max(2, int(ls.length))
    runs, cur = [], []
    for i in range(n + 1):
        x, y = ls.interpolate(ls.length * i / n).coords[0]
        if R.in_lane(x, y, w / 2 + .25) or _cls(sf, x, y) in _AVOID:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append((x, y))
    if len(cur) > 1:
        runs.append(cur)
    for run in runs:
        m.ribbon("gravel", run, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#9a8f7f")


def _terrace(m, r):
    X, Y, W, Dp = DECK
    gz = ground(X, Y)
    dz = gz + .16                                   # deck top
    m.box("wood", (X, Y, gz + .10), (W, Dp, .12), color="#a88f66")
    for i, (x, y, par) in enumerate(TABLES):
        m.tube("metal_dark", [(x, y, dz), (x, y, dz + .72)], .045, 6)
        m.box("metal", (x, y, dz + .74), (.72, .72, .04), rot=r.uniform(-8, 8), color="#8f8b82")
        if par:
            col = PARASOL_COL[i % 2]
            m.tube("metal_dark", [(x, y, dz), (x, y, dz + PARASOL_H)], .03, 6)
            m.revolve("fabric", [(0, PARASOL_H), (.55, PARASOL_H - .19), (PARASOL_R, PARASOL_H - .39)],
                      (x, y, dz), sides=10, color=col, smooth=False)
    for x, y in PLANTERS:
        m.box("concrete", (x, y, gz + .28), (1.0, 1.0, .56), color="#98938a")
        m.box("hedge", (x, y, gz + .70), (.85, .85, .34), color="#8a9070")


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    for pts, w in PATHS:
        _path(m, sf, pts, w)
    _terrace(m, rng(cell, "terrace"))


def _surf_dz(sf, x, y):
    p = Point(x, y)
    for k, d in _ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return d
    return None


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "seat")
    for x, y, rot, name in SEATS + [(x, y, 0, p) for x, y, p in BITS]:
        dz = _surf_dz(sf, x, y)
        if dz is None:
            continue
        rot = rot + r.uniform(-5, 5)
        if not R.prop_blocks_lane("furniture/" + name, x, y, rot, 1.0):
            yield "furniture/" + name, x, y, ground(x, y) + dz, rot, 0.95 + .1 * r.random()