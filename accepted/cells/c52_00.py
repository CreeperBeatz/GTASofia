"""c52_00 - Tirana street side of Druzhba 1: two kindergartens (one with a private school),
a low market hall at the crossroads, the new blocks 186/187 (2008-2010) and small sheds.
What the generic modules leave empty: worn footpaths across the big lawns, a bench or two,
waste containers by the stairwells, a small playground by the north kindergarten."""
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
    # worn path from the north kindergarten's gate across its yard to the zebra on the east
    _path(m, [(8683.0, -1560.0), (8695.0, -1552.0), (8706.0, -1545.0), (8710.5, -1541.8)], 1.6, clip=clip)
    # paved apron in front of the market hall door where people stand
    mkt = D.by_id.get("w1429907457")
    if mkt is not None:
        a, c = _edge_pts(mkt, mkt.main_edge()["i"], .2, .8, .0)
        d = c - a; d = d / np.linalg.norm(d); n = np.array([d[1], -d[0]])
        pts = [a - n * .15, c - n * .15, c + n * 2.4, a + n * 2.4]
        z = float(ground(np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts]))) + .10
        m.polygon("paving_slab", [tuple(p) for p in pts], z)

def place(cell):
    sf = surfaces(cell)
    bld = _union(sf, "building")
    water = sf.get("water") or Polygon()
    def ok(x, y, gap=.6):
        p = Point(x, y)
        return (not bld.buffer(gap).contains(p)) and (not water.contains(p)) and not R.in_lane(x, y, .35)
    out = []
    # benches: by the new blocks and the south kindergarten, facing the lawn
    for x, y, rot in [(8697.0, -1494.0, 200.), (8711.0, -1477.0, 260.), (8652.0, -1420.0, 120.), (8617.0, -1540.0, 30.)]:
        if ok(x, y): out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    # waste containers where the stairwells meet the path
    for x, y, rot in [(8694.0, -1495.0, 115.), (8722.0, -1466.0, 300.), (8633.0, -1536.0, 60.)]:
        if ok(x, y, 1.0): out.append(("furniture/container", x, y, ground(x, y) + .06, rot, 1.0))
    # a small playground in the yard of the south kindergarten (ДГ №96 "Rosna kitka")
    for n, x, y, rot in [("swing", 8688.0, -1560.0, 200.), ("slide", 8694.0, -1556.0, 20.)]:
        if ok(x, y, 1.5): out.append(("furniture/" + n, x, y, ground(x, y) + .06, rot, .82))
    return out