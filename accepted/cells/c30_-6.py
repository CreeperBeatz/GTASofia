"""c30_-6 (Studentski grad, dorm cluster бл.24/26/27/28/29 and the tower): worn paths
between the slab entrances and through the wood, benches and bins by the trees."""
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PATH_W = 1.7
PATH_DZ = .135

PATHS = [
    # from Фредерик Шопен up to the tower / бл.27
    ([(4252, -2760), (4262, -2746), (4274, -2726), (4286, -2708), (4298, -2700)], 1.7),
    # between бл.26 and бл.24, along the tree line
    ([(4330, -2760), (4341, -2741), (4351, -2721), (4361, -2702), (4370, -2688)], 1.7),
    # a gravel loop through the wood
    ([(4246, -2656), (4260, -2641), (4274, -2626), (4288, -2613)], 1.4),
    # along the south faces of бл.28 / бл.29
    ([(4240, -2641), (4256, -2637), (4272, -2639), (4286, -2641)], 1.5),
]

SEATS = [
    (4319, -2715, 0, "bench_iron"),
    (4263, -2742, 90, "bench"),
    (4339, -2733, 180, "bench_iron"),
    (4284, -2606, 0, "bench"),
    (4296, -2694, 270, "bench"),
    (4352, -2708, 90, "bench_iron"),
]
BITS = [
    (4302, -2702, "bin_steel"),
    (4344, -2747, "bin_steel"),
    (4262, -2640, "bin_steel"),
    (4306, -2703, "bike_rack"),
    (4296, -2741, "bike_rack"),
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