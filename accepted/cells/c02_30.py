"""c02_30 (западен край на ж.к. Люлин 10): the courtyard life between бл. 118–121П.

The ground modules lay the asphalt, pavements and the paved path net already; what a
Moderno predgradie courtyard still misses is the worn dirt of a hundred shortcuts:
unpaved desire lines across the lawns between the panel entrances, the playgrounds,
the parking and the bus stop, plus the small private life of the house rows on
Момково / Ялта / Партений Зографски: clothes lines with a bit of laundry on them.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, roads, surfaces

CELL = "c02_30"

PATH_DZ = 0.09        # a worn track sits just above the terrain drapes (grass 0.06)
PATH_W = (1.3, 1.8)   # metre range of a desire line
LINE_COL = "#d9d3c5"  # very light tint on the gravel: sun-bleached dirt
LAUNDRY = ("#b9c0c6", "#c9c2b0", "#a8b2ae", "#c4b8a8", "#9fb0ba", "#b7a9a0")


# ---------------------------------------------------------------- helpers (copied, cells stand alone)
def _edge_pt(b, ei, at=None, out=2.0):
    """A point `out` metres in front of edge ei of b, `at` metres along it (middle by default)."""
    ring = [tuple(p[:2]) for p in b.ring]
    i = ei % len(ring); p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p + np.array([out, 0.0])
    n = np.array([d[1], -d[0]]) / L                      # outward for a counter-clockwise ring
    a = L / 2 if at is None else min(max(at, 0.6), L - 0.6)
    return p + d / L * a + n * out


def _road_spot(pt, rad=40.0):
    """Nearest point on a drivable centre line within rad metres."""
    best = None
    p = Point(pt)
    for r in roads.drivable():
        L = roads.line(r)
        if not L.intersects(shapely.box(pt[0] - rad, pt[1] - rad, pt[0] + rad, pt[1] + rad)): continue
        d = L.distance(p)
        if d < rad and (best is None or d < best[0]): best = (d, L.interpolate(L.project(p)))
    return None if best is None else (best[1].x, best[1].y)


def _free(sf, bx):
    """Ground a worn path may cross: everything that is not built or paved."""
    keys = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "parking",
            "playground", "water", "cut", "tram_bed", "pitch", "bare", "industrial")
    parts = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(parts) if parts else Point(1e9, 1e9)
    return g.intersection(sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5))


def _track(m, free, clip, pts, w, r):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1, quad_segs=3).difference(free).intersection(clip)
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > 0.6:
            m.drape("gravel", q, PATH_DZ, 2.0, LINE_COL)


def _clothes_line(m, b, ei, r, free):
    """Two wooden poles and two wires with a little laundry, in front of a house wall."""
    ring = [tuple(p[:2]) for p in b.ring]
    i = ei % len(ring); p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 4.0: return
    n = np.array([d[1], -d[0]]) / L
    off = 2.4 + 0.8 * r.random()
    a = p + d / L * min(1.2, L * .2) + n * off
    bpt = p + d / L * max(L - 1.2, L * .75) + n * off
    if min(L * .55, 6.5) < L - 2.4:
        bpt = a + (bpt - a) / np.linalg.norm(bpt - a) * min(L * .55, 6.5)
    if roads.in_lane(*a, .4) or roads.in_lane(*bpt, .4): return
    if b.poly().contains(Point(a)) or b.poly().contains(Point(bpt)): return
    za, zb = ground(*a), ground(*bpt)
    H = 2.05
    for pt, z in ((a, za), (bpt, zb)):
        m.tube("wood", [(pt[0], pt[1], z - .05), (pt[0], pt[1], z + H)], .05, 6, "#8a7050")
    for h in (1.9, 1.66):
        m.tube("metal_dark", [(a[0], a[1], za + h), (bpt[0], bpt[1], zb + h)], .016, 4, "#5a5e60")
    for k in range(r.randint(2, 5)):
        t = (k + .5 + r.uniform(-.22, .22)) / 4.5
        if not 0.05 < t < 0.95: continue
        x, y = a + (bpt - a) * t
        z = za + (zb - za) * t + 1.9 - .34
        m.box("plastic", (x, y, z), (.34 + .3 * r.random(), .03, .62 + .18 * r.random()),
              math.degrees(math.atan2(bpt[1] - a[1], bpt[0] - a[0])) + r.uniform(-6, 6),
              r.choice(LAUNDRY))


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if lod != 0: return
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    free = _free(sf, bx)
    r = rng(cell, "tracks")

    # ---- anchors: panel entrances, house fronts, the bus stop, the playgrounds
    A = {}
    p120 = D.by_id["w317600626"]; A["p120"] = _edge_pt(p120, p120.main_edge()["i"], out=2.2)
    p121 = D.by_id["w317600624"]; A["p121n"] = _edge_pt(p121, 33, 10.9, 2.2); A["p121e"] = _edge_pt(p121, 29, 12.2, 2.2)
    p120p = D.by_id["w26665974"]; A["p120p"] = _edge_pt(p120p, p120p.main_edge()["i"], out=2.2)
    for bid, k in (("w26669507", "hw1"), ("w26667974", "hw2"), ("w551944458", "he1"), ("w26666193", "he2")):
        b = D.by_id[bid]; A[k] = _edge_pt(b, b.main_edge()["i"], out=2.0)
    A["bus"] = np.array([-1252.0, 4489.0])
    pgs = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=playground":
            c = shapely.Polygon(a["ring"]).centroid
            pgs.append(np.array([c.x, c.y]))

    # ---- the shortcuts people actually walk
    segs = []
    for c in pgs:                                            # each playground to its nearest anchor
        near = min((v for v in A.values()), key=lambda v: np.hypot(*(np.asarray(v) - c)), default=None)
        if near is not None and np.hypot(*(np.asarray(near) - c)) < 45: segs.append((near, c))
    if "p121n" in A: segs.append((A["p121n"], (-1302.0, 4524.0)))            # north entrance -> parking corner
    if "p120p" in A and "hw1" in A: segs.append((A["hw1"], A["p120p"]))      # house row -> бл. 120П
    if "p120p" in A: segs.append((A["p120p"], (-1300.0, 4532.0)))
    segs.append(((-1274.0, 4556.0), _road_spot((-1274.0, 4556.0)) or (-1264.0, 4566.0)))   # parking -> service road
    for k in ("hw1", "hw2", "he1", "he2"):                                   # house fronts -> their street
        if k in A:
            s = _road_spot(A[k])
            if s: segs.append((A[k], s))
    if "bus" in A and "p121e" in A: segs.append((A["bus"], A["p121e"]))
    for a, bpt in segs:
        if a is None or bpt is None: continue
        a = np.asarray(a, float); bpt = np.asarray(bpt, float)
        if np.hypot(*(bpt - a)) < 4: continue
        mid = (a + bpt) / 2 + np.array([r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5)])
        _track(m, free, clip, [a, mid, bpt], r.uniform(*PATH_W), r)

    # ---- clothes lines in three house gardens
    for bid, ei in (("w26669507", None), ("w26649980", None), ("w551944458", None)):
        b = D.by_id[bid]
        _clothes_line(m, b, b.main_edge()["i"], rng(bid, "line"), free)


# ---------------------------------------------------------------- props
def _bench_z(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + 0.13
    return ground(x, y) + 0.03


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "benches")
    # by the bus stop on Ген. Владимир Динчев, facing the road
    for dx, dy, rot in ((-3.4, 2.2, -38.0), (3.0, -2.0, 140.0)):
        x, y = -1252.0 + dx, 4489.0 + dy
        if not roads.in_lane(x, y, .3):
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, _bench_z(sf, x, y), rot + r.uniform(-3, 3), 1.0
    # one bench at each playground edge, facing the middle
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=playground": continue
        poly = shapely.Polygon(a["ring"]); c = poly.centroid
        e = poly.exterior.interpolate(poly.exterior.project(Point(c.x, c.y - 20)))
        x, y = e.x, e.y - 1.2
        if roads.in_lane(x, y, .3): continue
        yield "furniture/bench_iron_flat", x, y, _bench_z(sf, x, y), 90.0 + r.uniform(-5, 5), 1.0