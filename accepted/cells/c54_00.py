"""c54_00 - the west strip of Druzhba 1 by the lake: brick 138 with its ground-floor shops,
the low eat-street at the corner, and the park that falls into the water. The park already
has its paved promenade, bench circle, playground and wood; what is missing is the ground
people actually make: worn shortcuts across the grass between promenade, playground and
bus stops, waste containers at the two park entrances and a bench or two by the shops."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, Mesh, Wall, Opening
from ks import roads as R

# ------------------------------------------------------------------ helpers (cells stand alone)
def _union(sf, *keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return unary_union(g) if g else Polygon()

def _edge_pts(b, i, t0=0.0, t1=1.0, out=0.0):
    """points along ring edge i (fractions t0..t1 of its length), pushed `out` m outwards"""
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p, p
    n = np.array([d[1], -d[0]]) / L
    return p + d * t0 + n * out, p + d * t1 + n * out

def _path(m, pts, width, mat="soil", dz=.08, color=None, step=2.5, clip=None):
    """worn footpath: a flat strip lying on the ground surfaces"""
    p = np.asarray(pts, float)
    if len(p) < 2: return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < .5: return
    n = max(2, int(s[-1] / step) + 1); t = np.linspace(0, s[-1], n)
    q = np.column_stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])])
    qs = [q]
    if clip is not None:                                       # keep inside the cell box
        g = LineString(q).intersection(clip)
        qs = [np.asarray(pp.coords) for pp in shapely.get_parts(g) if pp.geom_type == "LineString" and pp.length >= .5]
    for q in qs:
        m.ribbon(mat, q, width, lambda xs, ys: ground(xs, ys) + dz, color=color)

def _desire(m, b, walk, bad, r, step=2.5, clip=None):
    """worn paths from the street-facing edges of b to the pavement network"""
    for e in b.edges:
        if e["len"] < 7 or e["party"] > .5: continue
        if (e.get("road_dist") or 99) > 45: continue
        a, c = _edge_pts(b, e["i"], .15, .85, 1.2)
        mid = (a + c) / 2
        tgt = nearest_points(walk, Point(mid))[0]
        if getattr(tgt, "is_empty", True): continue
        tgt = np.array(tgt.coords[0], float)
        d = tgt - mid; L = float(np.hypot(*d))
        if L < 3 or L > 90: continue
        if LineString([mid, tgt]).intersects(bad): continue
        nrm = np.array([-d[1], d[0]]) / L
        k = mid + d * .5 + nrm * r.uniform(-2.2, 2.2)
        _path(m, [mid, k, tgt], r.uniform(1.3, 1.9), mat="soil" if r.random() < .75 else "gravel", step=step, clip=clip)

def build(cell, m, lod):
    sf = surfaces(cell)
    walk = _union(sf, "pavement", "path_paved", "path_unpaved")
    if walk.is_empty: return
    bad = _union(sf, "carriageway", "building", "water")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = shapely.box(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    step = 2.5 if lod == 0 else 6.0
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 1: continue
        _desire(m, b, walk, bad, rng(b.id, "path"), step, clip)
    if lod >= 1: return
    # worn shortcuts across the park grass: promenade <-> playground, service road <->
    # promenade, and the eat-street door down to the pavement
    _path(m, [(9068.0, -1462.0), (9077.0, -1455.0), (9086.0, -1448.0)], 1.6, clip=clip)
    _path(m, [(9046.0, -1486.0), (9057.0, -1478.0), (9068.0, -1470.0)], 1.6, clip=clip)
    _path(m, [(9045.0, -1430.0), (9049.0, -1425.0), (9052.0, -1420.0)], 1.5, clip=clip)

def place(cell):
    sf = surfaces(cell)
    bld = _union(sf, "building")
    water = sf.get("water") or Polygon()
    def ok(x, y, gap=.6):
        p = Point(x, y)
        return (not bld.buffer(gap).contains(p)) and (not water.contains(p)) and not R.in_lane(x, y, .35)
    out = []
    # benches: one by the eat-street, one at the head of the promenade
    for x, y, rot in [(9044.0, -1432.0, 90.), (9060.0, -1460.0, 300.)]:
        if ok(x, y): out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    # waste containers at the two park entrances (east side by the playground, west by the bench circle)
    for x, y, rot in [(9076.0, -1452.0, 20.), (9078.5, -1450.0, 20.), (9016.0, -1524.0, 200.)]:
        if ok(x, y, 1.0): out.append(("furniture/container", x, y, ground(x, y) + .06, rot, 1.0))
    # park map at the entrance from the boulevard
    if ok(9074.0, -1446.0, 1.0): out.append(("furniture/info_board", 9074.0, -1446.0, ground(9074.0, -1446.0) + .06, 110.0, 1.0))
    return out