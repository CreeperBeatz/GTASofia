"""Cell details for c28_06 — the yard of the Sofia Theological Seminary "St. Ivan Rilski"
school (the big 4-floor comb block), Sofia, Lozenets north-east.

The shared modules build the school, the service road, the courts and the grass;
this file adds what the map data does not carry but the school yard is missing:

  * worn gravel desire paths across the lawn: from the yard door of the school
    south to the back gate, and on to the tennis courts,
  * two low soil flower beds flanking the west (street) entrance walk,
  * benches and a steel bin under the south facade where the pupils wait,
  * a bike rack and a few shrubs by the entrance,
  * rows of young limes and maples along the west edge and the south facade —
    the shade rows every Bulgarian school has.

Everything is derived from the mapped data (buildings, surfaces, areas); no
building or road is moved and nothing stands in a traffic lane or indoors.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- named constants (metres) ------------------------------------------------
PATH_W = 1.3               # worn path width
PATH_DZ = 0.09             # above the terrain (grass is draped at 0.06)
PATH_STEP = 1.5
PATH_MAX = 90.0
GRAVEL = ("#c6bfb0", "#bcb5a6", "#c9c2b3")
BLOCKED = ("building", "carriageway", "cut", "tram_bed", "water", "pitch")
OPEN = ("grass", "yard", "bare", "wood", "path_unpaved")
TREE_OK = ("grass", "yard", "bare")
BED_L, BED_W = 5.0, 1.3    # flower bed size
BED_H = 0.22               # soil bed edge height
ZS = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "bare": .04, "path_unpaved": .02}

_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def _cls(sf, x, y, kinds):
    p = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    return None


def _polys(g):
    if g is None:
        return []
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]


# ---------------------------------------------------------------- worn paths
def _wearable(pts, sf, box):
    """Cut a polyline where it leaves the open lawn (buildings, roads, pitches)."""
    out, run = [], []
    for p in pts:
        if not box.covers(Point(p)) or _cls(sf, p[0], p[1], BLOCKED):
            if len(run) > 2:
                out.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 2:
        out.append(run)
    return [r for r in out if LineString(r).length > 6]


def _paths(cell, m, lod):
    """Desire paths: school door -> back gate, door -> tennis courts."""
    sf = _sf(cell)
    box = cell_box(cell).buffer(-1.2)
    b = D.by_id["w96382435"]
    R = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(R)
    south = min(R, key=lambda p: p[1])                      # southernmost corner
    # a few candidate start points on the south facade
    starts = []
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        if abs(p[1] - q[1]) < 1.5 and p[1] < south[1] + 6:  # horizontal south edge
            starts.append(((p[0] + q[0]) / 2, p[1] - 1.0))
    if not starts:
        starts = [(3900, -246)]
    r = rng(cell, "paths")
    routes = []
    sx, sy = starts[len(starts) // 2]
    routes.append([(sx, sy), (sx - 4, sy - 25), (sx - 14, sy - 55), (sx - 30, sy - 90), (sx - 38, -398)])
    routes.append([(sx, sy), (sx + 18, sy - 22), (sx + 48, sy - 34), (sx + 78, -252)])
    for a in starts[::2]:
        routes.append([(a[0], a[1]), (a[0] - 2, a[1] - 18), (a[0] - 6, a[1] - 34)])
    step = PATH_STEP if lod == 0 else 3.0
    for route in routes:
        ls = LineString(route)
        n = max(2, int(ls.length / step))
        pts = [ls.interpolate(ls.length * k / n) for k in range(n + 1)]
        pts = [(p.x + r.uniform(-.5, .5), p.y + r.uniform(-.5, .5)) for p in pts]
        for run in _wearable(pts, sf, box):
            tint = r.choice(GRAVEL)
            m.ribbon("gravel", run, PATH_W * r.uniform(.9, 1.15),
                     lambda xs, ys: ground(xs, ys) + PATH_DZ, tint)


# ---------------------------------------------------------------- entrance


def build(cell, m, lod):
    _paths(cell, m, lod)


# ---------------------------------------------------------------- props
def place(cell):
    sf = _sf(cell)
    box = cell_box(cell).buffer(-2.0)
    r = rng(cell, "props")
    b = D.by_id["w96382435"]
    bpoly = Polygon([tuple(p[:2]) for p in b["ring"]])

    def ok(x, y, kinds=OPEN, gap=1.0):
        if not box.covers(Point(x, y)) or bpoly.buffer(gap).covers(Point(x, y)):
            return False
        c = _cls(sf, x, y, kinds)
        if c is None:
            return False
        return not roads.in_lane(x, y, .4)

    def z_at(x, y):
        return float(ground(x, y)) + ZS.get(_cls(sf, x, y, tuple(ZS)) or "", .02)

    # ---- shade rows: west edge of the yard and the south facade
    trees = []
    for y in np.arange(-252, -392, 26.0):
        x = 3809.0 + r.uniform(-1, 1)
        if ok(x, y, TREE_OK, 2.0):
            trees.append((x, y))
    for x in np.arange(3862, 3942, 19.0):
        if ok(x, -251.5, TREE_OK, 2.0):
            trees.append((x, -251.5 + r.uniform(-.6, .6)))
    for i, (x, y) in enumerate(trees):
        n = r.choice(("trees/lime", "trees/maple", "trees/ash"))
        yield n, x, y, z_at(x, y), r.uniform(0, 360), r.uniform(.72, 1.0)

    # ---- benches + bin under the south facade, facing the yard
    for bx in (3884.0, 3902.0):
        x, y = bx, -250.0
        if ok(x, y, ("pavement", "path_paved", "grass", "yard"), 1.2):
            yield "furniture/bench_iron", x, y, z_at(x, y), -90.0, 1.0
    x, y = 3893.0, -250.0
    if ok(x, y, ("pavement", "path_paved", "grass", "yard"), 1.2):
        yield "furniture/bin_steel", x, y, z_at(x, y), 0.0, 1.0

    # ---- bike rack and shrubs by the west entrance
    for sx, sy in ((3855.5, -216.0), (3855.0, -203.0), (3856.0, -197.5)):
        if ok(sx, sy, ("pavement", "path_paved", "grass", "yard"), 1.0):
            yield "trees/shrub", sx, sy, z_at(sx, sy), r.uniform(0, 360), r.uniform(.8, 1.15)
    x, y = 3857.5, -209.0
    if ok(x, y, ("pavement", "path_paved"), 0.8):
        yield "furniture/bike_rack", x, y, z_at(x, y), 90.0, 1.0