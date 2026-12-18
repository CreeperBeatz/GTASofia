"""c09_22 - the middle of ж.к. Илинден: the long 8-fl panel (bl.114А) on the west
edge, the 1961 4-fl row, the 1979 slab bl.118-ish to the north, the offices by
the customer parking, and the new kindergarten ДГ "Кроки" going up behind the
old market. The map has none of the small stuff: worn paths in the courtyards,
the hoarding around the construction site, benches and bins for the offices.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "parking": .0, "bare": .02}


def _z(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "grass", "yard", "wood", "playground", "parking", "bare"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return float(ground(x, y)) + _DZ[k]
    return float(ground(x, y)) + .02


def _path(m, pts, w, mat, step=3.0, dz=.02):
    ls = LineString(pts)
    n = max(1, int(ls.length / step))
    q = [ls.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
    m.ribbon(mat, q, w, lambda xs, ys, d=dz: ground(xs, ys) + d)


def _resample(pts, step):
    ls = LineString(pts)
    n = max(1, int(ls.length / step))
    return [ls.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]


PATHS = [
    ([(55.0, 2895.0), (120.0, 2880.0), (126.0, 2862.0), (130.0, 2842.0)], 2.0, "soil"),  # court 205 -> old market
    ([(129.0, 2963.0), (120.0, 2957.0), (108.0, 2951.0)], 1.8, "gravel"),                # lift gate -> 4-fl row
    ([(65.0, 2920.0), (103.0, 2912.0), (112.0, 2907.0)], 2.0, "soil"),                   # south of bl.78
]

# hoarding around the ДГ "Кроки" construction site; the south edge lies in the
# next cell, so the fence stops at the cell border (bounds + 2 m allowed)
HOARD = [(53.45, 2798.5), (67.5, 2854.26), (133.84, 2837.82), (123.9, 2798.5)]

BENCHES = [(60, 2950, 160), (85, 2944, 160), (40, 2912, 340), (90, 2914, 160),
           (122, 2878, 250), (60, 2897, 70), (125, 2949, 90)]
BINS = [(62, 2949), (87, 2943), (42, 2911), (92, 2913), (121, 2879), (127, 2960)]
CONTAINERS = [(58.0, 2886.0, 70)]
BIKE = [(125, 2950, 90), (66, 2949, 90)]


def build(cell, m, lod):
    step = 3.0 if lod == 0 else 8.0
    for i, (pts, w, mat) in enumerate(PATHS):
        _path(m, pts, w, mat, step, .02 + .004 * (i % 6))
    # the hoarding: thin steel panels, 2 m high, dusty grey-green
    prof = [(-.04, 0.0), (.04, 0.0), (.04, 2.0), (-.04, 2.0)]
    m.sweep("metal", prof, _resample(HOARD, 2.5 if lod == 0 else 8.0),
            z=lambda xs, ys: ground(xs, ys), color="#7e8a84")
    if lod == 0:
        # posts every 5 m, a little darker, and a thin top rail
        for x, y in _resample(HOARD, 5.0):
            zg = float(ground(x, y))
            m.box("metal_dark", (x, y, zg + 1.05), (.12, .12, 2.1), color="#43474b")
        # rail along the three open sides only: the south edge lies on the cell
        # border where the old market building continues into the next cell
        m.ribbon("metal_dark", _resample([HOARD[0], HOARD[1], HOARD[2], HOARD[3]], 2.5), .10,
                 lambda xs, ys: ground(xs, ys) + 2.02, color="#565b58")


def place(cell):
    sf = surfaces(cell)
    out = []
    for x, y, rot in BENCHES:
        out.append(("furniture/bench", x, y, _z(sf, x, y), rot, .95 + .1 * ((x * 7 + y * 13) % 3) / 2))
    for x, y in BINS:
        out.append(("furniture/bin_steel", x, y, _z(sf, x, y), (x * 31 + y * 17) % 360, 1.0))
    for x, y, rot in CONTAINERS:
        out.append(("furniture/container", x, y, _z(sf, x, y), rot, 1.0))
        out.append(("furniture/trashbag", x + 1.6, y - .8, _z(sf, x + 1.6, y - .8), 40, 1.0))
    for x, y, rot in BIKE:
        out.append(("furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0))
    for n, x, y, z, rot, k in out:
        if RO.in_lane(x, y, .3):
            continue
        yield n, x, y, z, rot, k