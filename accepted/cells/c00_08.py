"""Cell c00_08 (bul. Ovcha kupel west side, tram corridor and the dog-walking meadow).

Hand-made details:
  - worn concrete front paths from the pavement to the house doors, with a gate
    leaf where the path crosses the garden fence;
  - the "polyana za razhodka na dom. lubimci" (dog-walking area, tagged as a
    playground): a low post-and-mesh fence on three sides (the road runs along
    the fourth), a gate, agility logs, a low hurdle and a water dish, plus a
    bench, bin and info board by the gate.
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

# dog run: the mapped playground polygon; the west edge is the road, no fence there
DOG = [(-1677.1, 173.4), (-1637.1, 163.5), (-1646.8, 129.5), (-1682.5, 138.2)]
DOG_FENCE_H = 1.2
DOG_POST_STEP = 2.5
DOG_BAR_PITCH = 0.5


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


def _dog_run(cell, m, lod):
    """Post-and-mesh fence on three sides, gate on the south, agility inside."""
    r = rng(cell, "dogrun")
    # worn gravel over the mapped playground tint: a dog run is gravel, not a clay court
    pg = surfaces(cell).get("playground")
    if pg is not None and not pg.is_empty:
        g = Polygon(DOG).intersection(pg)
        if not g.is_empty: m.drape("gravel", g, 0.09, 3, "#d6cbb2")
    runs = [(DOG[0], DOG[1]), (DOG[1], DOG[2])]                    # north, east: continuous
    a, b = np.array(DOG[2]), np.array(DOG[3])
    gmid = (a + b) / 2.0
    d = b - a; d = d / np.linalg.norm(d)
    runs.append((DOG[2], tuple(gmid - d * (GATE_W / 2.0 + 0.1))))  # south, west of the gate
    runs.append((tuple(gmid + d * (GATE_W / 2.0 + 0.1)), DOG[3]))  # south, east of the gate
    for p, q in runs:
        p = np.array(p, float); q = np.array(q, float)
        L = float(np.linalg.norm(q - p))
        if L < 0.4: continue
        n = max(2, int(round(L / DOG_POST_STEP)))
        P = np.array([p + (q - p) * k / n for k in range(n + 1)])
        z = ground(P[:, 0], P[:, 1])
        for k in range(n + 1):
            GB._post(m, "metal_dark", P[k, 0], P[k, 1], z[k] - 0.1, DOG_FENCE_H + 0.1, 0.06, "#5d6367")
        # three rails + vertical bars between the posts
        for h in (0.25, 0.7, DOG_FENCE_H - 0.05):
            m.tube("metal", [(P[k, 0], P[k, 1], z[k] + h) for k in range(n + 1)], 0.02, sides=4, color="#6a7076")
        nb = max(2, int(round(L / DOG_BAR_PITCH)))
        for k in range(1, nb):
            pt = p + (q - p) * k / nb
            zz = ground(pt[0], pt[1])
            m.box("metal", (pt[0], pt[1], zz + DOG_FENCE_H / 2.0), (0.03, 0.03, DOG_FENCE_H - 0.1), 0.0, "#6a7076", bottom=False)
    # gate across the gap (a bit narrower than the gap so its posts do not touch the fence posts)
    ang = math.atan2(d[1], d[0])
    GB._gate_leaf(m, gmid[0], gmid[1], ground(*gmid), ang, GATE_W - 0.16, "metal", r, lod)
    if lod: return
    # agility: two logs on blocks, one low hurdle, a water dish
    for (x0, y0, x1, y1) in [(-1668.0, 152.0, -1665.0, 153.6), (-1655.0, 143.0, -1652.6, 141.4)]:
        z0, z1 = ground(x0, y0), ground(x1, y1)
        m.tube("wood", [(x0, y0, z0 + 0.22), (x1, y1, z1 + 0.22)], 0.2, sides=8, color="#8b765e")
        for t in (0.12, 0.88):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            m.box("concrete", (x, y, ground(x, y) + 0.1), (0.3, 0.3, 0.2), 0.0, "#b2aea5", bottom=False)
    hx, hy = -1660.0, 147.5
    hz = ground(hx, hy)
    for s in (-1.0, 1.0):
        m.tube("metal", [(hx + s * 0.5, hy, hz), (hx + s * 0.5, hy, hz + 0.65)], 0.03, sides=5, color="#7d8388")
    m.tube("metal", [(hx - 0.5, hy, hz + 0.6), (hx + 0.5, hy, hz + 0.6)], 0.025, sides=5, color="#c0453a")
    wx, wy = -1664.0, 136.5
    wz = ground(wx, wy)
    m.revolve("concrete", [(0.0, 0.0), (0.42, 0.0), (0.46, 0.16), (0.38, 0.18), (0.34, 0.06), (0.0, 0.06)], (wx, wy, wz), sides=12, color="#a99d87")


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod, kinds=("house",))
    _dog_run(cell, m, lod)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Dog-run gate furniture and one bench on the paved plaza by the tram."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in allow
    out = []
    items = [("furniture/bin_steel", -1662.5, 131.5, 0), ("furniture/info_board", -1666.0, 132.8, 200),
             ("furniture/bench", -1643.0, 151.0, 180), ("furniture/bin_stone", -1618.0, 113.5, 90),
             ("furniture/bench", -1615.5, 116.0, 90)]
    for name, x, y, rot in items:
        if not ok(x, y, ("pavement", "yard", "grass", "playground", "path_paved")): continue
        z = ground(x, y) + (0.13 if _surf_at(sf, x, y) == "pavement" else 0.0)
        out.append((name, x, y, z, rot, 1.0))
    return out