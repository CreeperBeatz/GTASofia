"""Cell c01_08 (Ovcharov and Momina banja streets, the Vladaya channel at the east edge).

Hand-made details:
  - worn concrete front paths from the pavement to the house doors, with a gate
    leaf where the path crosses the garden fence;
  - a gravel footpath along the west bank of the channel with benches and bins
    facing the water.
Sizes in metres, everything follows the terrain.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of
import ground.barriers as GB

PATH_W = 1.2            # front path width
PATH_DZ = 0.13          # same as the paths module's path_paved
PATH_COL = "#b6b2aa"
GATE_W = 2.6            # gate leaf across the path
MAX_RAY = 30.0
FENCE_PROBE = 0.9       # the pavement strip the garden fences stand on

# footpath 2.5 m west of the channel's west bank (the bank line of the mapped water)
BANK = [(-1463.5, 3.0), (-1459.0, 20.0), (-1441.0, 103.0), (-1432.0, 135.0), (-1426.0, 152.0)]
WALK_W = 1.6
WALK_DZ = 0.09


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _coords(g):
    """First coordinate point of every part of any intersection result (lines, points, polygons, collections)."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "GeometryCollection": return [c for q in g.geoms for c in _coords(q)]
    if t.startswith("Multi"): return [c for q in g.geoms for c in _coords(q)]
    if t in ("Point",): return [g]
    if t in ("LineString",): return [Point(g.coords[0])]
    if t in ("Polygon",): return [Point(g.exterior.coords[0])]
    return []


def _front_paths(cell, m, lod, kinds=("house",)):
    """One paved path per front door: from the pavement edge to the wall, gate where it meets the garden fence."""
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return
    bx = cell_box(cell).buffer(2.0)
    yards = _polys(sf.get("yard"))
    pavb = pav.buffer(FENCE_PROBE)
    pathg = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("path_unpaved")) if g is not None and not g.is_empty]) if (sf.get("path_paved") is not None or sf.get("path_unpaved") is not None) else None
    if pathg is not None and not pathg.is_empty: pathg = pathg.buffer(1.0)
    blds = D.in_cell("buildings", cell)
    for b in blds:
        if arch_of(b) not in kinds: continue
        r = rng(b["id"], "front")
        es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 22 and e["len"] >= 3.0]
        if not es: continue
        e = min(es, key=lambda e: e["road_dist"])
        ring = b["ring"]; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
        n = np.array(e["normal"], float)
        ln = np.linalg.norm(n)
        if ln < 1e-9: continue
        n = n / ln
        cen = np.array(Polygon(ring).centroid.coords[0])
        if float(np.dot(n, M - cen)) < 0: n = -n
        L = LineString([tuple(M), tuple(M + n * MAX_RAY)]).intersection(bx)
        if L.is_empty or L.length < 3.0: continue
        t_end = None
        ts = [L.project(c) for c in _coords(L.intersection(pav))]
        if ts: t_end = min(ts)
        cw = sf.get("carriageway")
        if cw is not None:                      # shops across the road: the path starts at the kerb
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(cw))) if t > 1.0]
            if ts: t_end = min(ts) if t_end is None else min(t_end, min(ts))
        for o in blds:
            if o["id"] == b["id"]: continue
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(Polygon(o["ring"])))) if t > 0.5]
            if ts:
                t = min(ts)
                t_end = t if t_end is None else min(t_end, t)
        if t_end is None or t_end < 3.0: continue
        gate = None
        for yd in yards:
            for c in _coords(L.intersection(yd.boundary)):
                t = L.project(c)
                if not (1.0 < t < t_end - 0.5): continue
                G = L.interpolate(t)
                if pathg is not None and pathg.contains(G): break
                for bl in (yd.boundary.geoms if yd.boundary.geom_type == "MultiLineString" else [yd.boundary]):
                    if bl.geom_type != "LineString": continue
                    if bl.distance(c) < 0.2 and bl.intersection(pavb).length > 1.0:
                        gate = (G.x, G.y); break
                if gate: break
            if gate: break
        S = M + n * t_end
        u = np.array([-n[1], n[0]]) * (PATH_W / 2.0)
        ring_p = [tuple(S + u), tuple(M + u), tuple(M - u), tuple(S - u)]
        a = sum(ring_p[k][0] * ring_p[(k + 1) % 4][1] - ring_p[(k + 1) % 4][0] * ring_p[k][1] for k in range(4))
        if a < 0: ring_p.reverse()
        m.drape("paving", Polygon(ring_p), PATH_DZ, 2, PATH_COL)
        if gate and lod == 0:
            ang = math.atan2(u[1], u[0])
            GB._gate_leaf(m, gate[0], gate[1], ground(*gate), ang, GATE_W, r.choice(("wood", "metal")), r, lod)


def _canal_walk(cell, m, lod):
    """Gravel footpath parallel to the channel bank."""
    pts = np.array(BANK, float)
    left, right = [], []
    for k in range(len(pts)):
        a = pts[max(0, k - 1)]; b = pts[min(len(pts) - 1, k + 1)]
        d = b - a
        d = d / (np.linalg.norm(d) or 1.0)
        u = np.array([-d[1], d[0]]) * (WALK_W / 2.0)
        left.append(tuple(pts[k] + u)); right.append(tuple(pts[k] - u))
    ring_p = left + right[::-1]
    a = sum(ring_p[k][0] * ring_p[(k + 1) % len(ring_p)][1] - ring_p[(k + 1) % len(ring_p)][0] * ring_p[k][1] for k in range(len(ring_p)))
    if a < 0: ring_p.reverse()
    m.drape("gravel", Polygon(ring_p), WALK_DZ, 3, "#dcd8d0")


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod, kinds=("house",))
    _canal_walk(cell, m, lod)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Benches and bins along the channel footpath, looking at the water."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in allow
    out = []
    for x, y, rot in [(-1459.0, 22.0, -8), (-1450.0, 62.0, -2), (-1440.0, 102.0, 8)]:
        if ok(x, y, ("grass", "yard")): out.append(("furniture/bench", x, y, ground(x, y), rot, 1.0))
    for x, y, rot in [(-1455.0, 40.0, 0), (-1436.0, 120.0, 0)]:
        if ok(x, y, ("grass", "yard")): out.append(("furniture/bin_steel", x, y, ground(x, y), rot, 1.0))
    return out