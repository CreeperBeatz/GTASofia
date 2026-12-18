"""Cell c40_09 — the university campus lawn, the brick workers' co-ops along Стефан Киров
and Климент Денчев, the new 8-storeys on Андрей Николов, and the wood + kindergarten
playground on the north edge.

Hand-made details (lod 0 only):
  - worn concrete front paths from the pavement to every house / brick / public door,
    with a gate leaf where the path crosses a mapped garden fence;
  - a gravel desire-line across the campus lawn joining the footway to the sports hall
    forecourt, so the lawn is not a bare green sheet;
  place(): extra benches along the campus footway and in the wood, picnic tables under
    the trees, bins by the playground gate, bike racks at the university door.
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
DESIRE = ("#d8d4cc", "#c8c4bc", "#bcb8b0")   # paving_slab tints, same family as the paths module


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
            if ts: t_end = min(t_end, min(ts)) if t_end is not None else min(ts)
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


def _campus_desire_line(cell, m, lod):
    """Worn slab path from the campus footway, past the sports hall, to the university door lawn."""
    sf = surfaces(cell)
    cuts = [g for g in (sf.get("carriageway"), sf.get("building"), sf.get("water")) if g is not None and not g.is_empty]
    # two legs: footway (6322,251) -> hall forecourt (6290,247); hall -> university (6338,262)
    r = rng(cell, "desire")
    legs = [((6321, 252), (6300, 249), (6290, 246)), ((6290, 246), (6312, 252), (6336, 260))]
    for a, bpt, c in legs:
        A, B, C = np.array(a, float), np.array(bpt, float), np.array(c, float)
        for P, Q in ((A, B), (B, C)):
            d = Q - P; Ln = float(np.linalg.norm(d))
            if Ln < 1.0: continue
            n = np.array([-d[1], d[0]]) / Ln * 0.75
            poly = Polygon([tuple(P + n), tuple(Q + n), tuple(Q - n), tuple(P - n)])
            for g in cuts:
                if not poly.intersects(g): continue
                poly = poly.difference(g.buffer(0.15))
            if poly.is_empty: continue
            for q in _polys(poly):
                if q.area < 2.0: continue
                m.drape("paving_slab", q, 0.13, 2, r.choice(DESIRE))


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod, kinds=("house", "brick", "public"))
    _campus_desire_line(cell, m, lod)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Campus footway benches and bins, wood picnic tables, playground-gate furniture."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in allow
    out = []
    items = [
        # campus footway: two benches + a bin, university door bike rack
        ("furniture/bench", 6326.0, 254.5, 65), ("furniture/bench", 6333.0, 256.0, 75),
        ("furniture/bin_steel", 6329.5, 255.0, 0),
        ("furniture/bike_rack", 6338.5, 260.0, 20), ("furniture/bike_rack", 6340.0, 260.5, 20),
        # sports hall corner
        ("furniture/bench", 6293.0, 244.0, 120),
        # wood strip: picnic tables under the trees, one bench on the path
        ("furniture/picnic_table", 6250.0, 378.0, 30), ("furniture/picnic_table", 6269.0, 375.0, 120),
        ("furniture/bench_iron", 6243.0, 371.0, 250),
        # playground gate
        ("furniture/bench", 6295.5, 361.5, 180), ("furniture/bin_steel", 6297.5, 361.5, 0),
    ]
    for name, x, y, rot in items:
        if not ok(x, y, ("pavement", "yard", "grass", "playground", "path_paved", "wood")): continue
        z = ground(x, y) + (0.13 if _surf_at(sf, x, y) in ("pavement", "path_paved") else 0.0)
        out.append((name, x, y, z, rot, 1.0))
    return out