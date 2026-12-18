"""c53_00 - the brick rows 131-137 of Druzhba 1 with their courtyards, the long panel slab
(blk 45) with its six stairwells, the kindergarten by the west edge and the small football
pitch in the middle. What the generic modules leave empty: worn footpaths from every
stairwell door, a couple of benches, waste containers at the courtyard corners and the
playground equipment for the two playground points the map has."""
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

def _entrances(m, bid, walk, bad, ts, clip=None, step=2.5):
    """worn paths from the stairwell doors: a strip straight out of every door of the
    street-facing long edge of the building"""
    b = D.by_id.get(bid)
    if b is None: return
    es = [e for e in b.edges if e["len"] > 10 and (e.get("road_dist") or 99) < 30 and e["party"] <= .5]
    if not es: return
    e = min(es, key=lambda e: e.get("road_dist") or 99)
    for t in ts:
        a, _ = _edge_pts(b, e["i"], t, t, 1.0)
        tgt = nearest_points(walk, Point(a))[0]
        if getattr(tgt, "is_empty", True): continue
        tgt = np.array(tgt.coords[0], float)
        d = tgt - a; L = float(np.hypot(*d))
        if L < 2 or L > 60: continue
        if LineString([a, tgt]).intersects(bad): continue
        _path(m, [a, tgt], 1.5, mat="soil", step=step, clip=clip)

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
    # the six stairwells of the panel slab and the two doors of brick 137
    _entrances(m, "w16298879", walk, bad, [.09, .26, .43, .60, .77, .94], clip, step)
    _entrances(m, "w16298961", walk, bad, [.245, .745], clip, step)
    if lod >= 1: return
    # a worn path from the pavement to the gate of the football pitch
    pitch = sf.get("pitch")
    if pitch is not None and not pitch.is_empty:
        c = np.array(pitch.centroid.coords[0], float)
        wpt = nearest_points(walk, Point(c))[0]
        gpt = nearest_points(pitch, Point(wpt))[0]
        if not gpt.is_empty:
            _path(m, [np.array(wpt.coords[0], float), np.array(gpt.coords[0], float)], 1.5, clip=clip)

def place(cell):
    sf = surfaces(cell)
    bld = _union(sf, "building")
    water = sf.get("water") or Polygon()
    def ok(x, y, gap=.6):
        p = Point(x, y)
        return (not bld.buffer(gap).contains(p)) and (not water.contains(p)) and not R.in_lane(x, y, .35)
    out = []
    # benches: by the pitch, by the kindergarten and in the courtyard of brick 137
    for x, y, rot in [(8912.0, -1506.0, 90.), (8820.0, -1440.0, 200.), (8960.0, -1490.0, 300.)]:
        if ok(x, y): out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    # waste containers in pairs at the courtyard corners where the doors meet the path
    for x, y, rot in [(8830.0, -1570.0, 20.), (8832.5, -1568.0, 20.), (8880.0, -1545.0, 110.), (8882.5, -1543.5, 110.)]:
        if ok(x, y, 1.0): out.append(("furniture/container", x, y, ground(x, y) + .06, rot, 1.0))
    # playground equipment at the two playground points the map has
    for n, x, y, rot in [("swing", 8805.0, -1578.5, 20.), ("slide", 8809.0, -1580.5, 200.),
                         ("swing", 8913.0, -1539.0, 110.), ("climbing_frame", 8917.0, -1541.0, 20.)]:
        if ok(x, y, 1.5): out.append(("furniture/" + n, x, y, ground(x, y) + .06, rot, .82))
    return out