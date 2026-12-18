"""c30_-7 (Studentski grad, west): worn social paths between the Elieff Center, the
sports hall and the dorm slabs, benches and bins where students actually stand.
Nothing invented: every path joins two mapped footways, every seat sits by a mapped tree."""
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PATH_W = 1.7            # width of a worn path
PATH_DZ = .135           # its top above terrain (grass lies at .06, pavement at .13)

# worn paths: (waypoints, width)
PATHS = [
    ([(4297, -2951), (4303, -2942), (4306, -2928), (4306, -2910), (4306, -2899)], 1.8),
    ([(4308, -2900), (4322, -2904), (4340, -2907), (4352, -2910), (4361, -2914)], 1.6),
    ([(4306, -2898), (4309, -2880), (4316, -2862), (4330, -2851), (4343, -2846)], 1.6),
]

# benches by the trees: (x, y, rot facing, prop)
SEATS = [
    (4327, -2904, 270, "bench_iron"),
    (4345, -2909, 270, "bench"),
    (4301, -2946, 180, "bench_iron"),
    (4309, -2880, 270, "bench"),
    (4344, -2847, 180, "bench_iron"),
    (4326, -2920, 90, "bench"),
]
# small things: (x, y, prop)
BITS = [
    (4304, -2941, "bin_steel"),
    (4310, -2870, "bin_steel"),
    (4350, -2901, "bin_steel"),
    (4342, -2848, "bike_rack"),
]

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
    """A worn gravel strip, trimmed where a car would drive or stand."""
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


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    for pts, w in PATHS:
        _path(m, sf, pts, w)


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