"""c56_-10: the green park between Obikolna and the Billa, and the supermarket forecourt.
Dirt footpaths the regulars actually walk (bus stop -> crossing -> Billa), benches and
litter bins along them, worn dirt where people gather, a bike rack by the entrance."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 2.0
PATH_DZ = 0.03
SOIL = "#c8bda9"

# desire lines: from the kerb of Obikolna across the park to the Billa and its parking
PATHS = [
    [(9541.0, -3556.0), (9522.0, -3548.0), (9506.0, -3528.0), (9496.0, -3492.0), (9490.0, -3452.0), (9491.0, -3424.0), (9494.0, -3412.0)],
    [(9540.5, -3439.0), (9524.0, -3430.0), (9508.0, -3420.0), (9497.0, -3413.0)],
    [(9543.0, -3565.0), (9524.0, -3562.0), (9506.0, -3556.0)],
    [(9548.0, -3429.0), (9532.0, -3421.0), (9519.0, -3412.0)],
]
BENCHES = [(9506.0, -3528.0, 200.0), (9496.0, -3492.0, 160.0), (9491.0, -3432.0, 120.0)]
BINS = [(9494.5, -3413.5), (9517.0, -3410.0), (9506.0, -3555.0)]


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _path(m, pts, r):
    curve_pts = [pts[0]]
    for p in pts[1:-1]:
        curve_pts.append((p[0] + r.uniform(-1.2, 1.2), p[1] + r.uniform(-1.2, 1.2)))
    curve_pts.append(pts[-1])
    curve = LineString(curve_pts)
    g = curve.buffer(PATH_W / 2, cap_style=2)
    for t in (.25, .5, .75):
        pt = curve.interpolate(t * curve.length)
        g = g.union(Point(pt.x, pt.y).buffer(r.uniform(.8, 1.3)))
    return g


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    bx = cell_box(cell)
    r = rng(cell, "parkpaths")
    avoid = _uni(sf, ("carriageway", "building", "water", "cut", "parking", "tram_bed"))
    for pts in PATHS:
        g = _path(m, pts, r).difference(avoid).intersection(bx)
        if g.is_empty: continue
        m.drape("soil", g, PATH_DZ, 3.0, color=SOIL)
    # worn dirt where people gather: at the bench spots and at the path crossings
    for (x, y, _a) in BENCHES + [(b[0], b[1], 0) for b in BINS]:
        g = Point(x, y).buffer(r.uniform(1.2, 2.0)).difference(avoid).intersection(bx)
        if g.is_empty: continue
        m.drape("soil", g, PATH_DZ, 3.0, color=SOIL)


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    polys = [b.poly() for b in D.in_cell("buildings", cell)]

    def ok(x, y):
        pt = Point(x, y)
        if not bx.buffer(1).covers(pt): return False
        if R.in_lane(x, y, .3): return False
        return not any(p.buffer(.3).covers(pt) for p in polys)

    def z(x, y):
        pt = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.covers(pt): return float(ground(x, y)) + .13
        return float(ground(x, y)) + .06

    for (x, y, rot) in BENCHES:
        if not ok(x, y): continue
        yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    for (x, y) in BINS:
        if not ok(x, y): continue
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # bike rack and a litter bin at the supermarket door on the parking side
    if ok(9517.5, -3406.0):
        yield "furniture/bike_rack", 9517.5, -3406.0, z(9517.5, -3406.0), 90.0, 1.0