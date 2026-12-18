"""c08_22 - ж.к. Илинден, the 1947 rows and the 1960s/70s slabs south of бул.
"Калачеровица"-side of Zapaden park. What the map data does not carry: the worn
dirt footpaths between the low rows, the way to the three school playgrounds,
and the street furniture the rows never got.

Worn paths are ribbons of soil/gravel 2 cm above the terrain: they follow the
ground exactly and stay under the check threshold, cheap in triangles.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

# surface classes a prop can stand on, with the height above terrain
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
    """Worn footpath: flat strip on the terrain, ends fade under the grass.
    dz varies per path so overlapping junctions never share a plane."""
    ls = LineString(pts)
    n = max(1, int(ls.length / step))
    q = [ls.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
    m.ribbon(mat, q, w, lambda xs, ys, d=dz: ground(xs, ys) + d)


SOIL = "#8a7358"          # trodden earth, lighter than wet soil
GRAVEL = None             # gravel material has its own colour

# the worn paths of the courtyard: three gaps between the 1947 rows (long axis
# 76 deg), the lane along their north ends, links to the parking and to the
# playgrounds. Widths are what years of feet wear, not what plans say.
PATHS = [
    # (points, width, material)
    ([(-77.0, 2812.0), (-62.6, 2870.0)], 2.0, "soil"),      # gap 067-041
    ([(-110.0, 2820.0), (-95.0, 2878.0)], 2.0, "soil"),     # gap 041-035
    ([(-143.0, 2828.0), (-129.0, 2886.0)], 2.0, "soil"),    # gap 035-034
    ([(-62.6, 2870.0), (-60.0, 2890.0)], 1.8, "soil"),      # gap1 -> north lane
    ([(-95.0, 2878.0), (-95.0, 2900.0)], 1.8, "soil"),
    ([(-129.0, 2886.0), (-127.0, 2906.0)], 1.8, "soil"),
    ([(-60.0, 2890.0), (-95.0, 2900.0), (-127.0, 2906.0)], 2.2, "soil"),   # north lane of row A
    ([(-62.6, 2870.0), (-45.0, 2874.0), (-32.0, 2878.0)], 2.5, "gravel"),  # main: parking -> rows
    ([(-126.94, 2899.5), (-110.0, 2895.0), (-95.0, 2900.0)], 1.8, "soil"), # to playground 2
    ([(-71.26, 2995.9), (-71.0, 2988.0)], 1.6, "soil"),     # to the north playground
    ([(-146.0, 2938.0), (-120.0, 2932.0)], 1.5, "gravel"),  # front of tower 103
    ([(-95.0, 2945.0), (-70.0, 2938.0)], 1.6, "soil"),      # court between the 4-fl slabs
]

BENCHES = [(-64, 2887, 200), (-56, 2880, 20), (-122, 2896, 160), (-131, 2902, 340),
           (-74, 2992, 20), (-68, 2998, 200), (-80, 2894, 160), (-110, 2900, 160),
           (-140, 2935, 30), (-35, 2877, 250), (-31, 2816, 90)]
BINS = [(-58, 2884), (-125, 2897), (-70, 2993), (-95, 2899), (-138, 2934), (-33, 2876), (-29, 2814)]
CONTAINERS = [(-14.0, 2950.0, 160), (-104.0, 2948.0, 340)]   # (x, y, rot) clusters
BIKE = [(-33, 2817, 90), (-186, 2918, 90)]

# the three OSM playground points get real equipment
PLAY = {(-60.35, 2882.84): [("swing", 90), ("slide", -30), ("spring_rider", 160)],
        (-126.94, 2899.49): [("swing", 0), ("slide", 90), ("climbing_frame", 45)],
        (-71.26, 2995.93): [("swing", 90), ("seesaw", 0)]}


def build(cell, m, lod):
    step = 3.0 if lod == 0 else 8.0
    for i, (pts, w, mat) in enumerate(PATHS):
        _path(m, pts, w, mat, step, .02 + .004 * (i % 6))


def place(cell):
    sf = surfaces(cell)
    out = []
    for (px, py), items in PLAY.items():
        for name, rot in items:
            out.append((f"furniture/{name}", px, py, _z(sf, px, py), rot, 1.0))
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