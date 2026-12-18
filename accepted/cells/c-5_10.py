"""Cell c-5_10 (Шеста обединена районна болница and ДКЦ 21 on the north edge,
the office block on Акад. К. Пашев, the two panel blocks to the west, the village
houses along the southern service roads).

Hand-made details:
   - a paved entrance plaza along the hospital's south facade with two flowerbeds
     (curbs, soil, shrubs), two benches and bins;
   - a worn dirt link from the plaza across the hospital grounds to ДКЦ 21;
   - a worn path and a bin from the "Мизия" bus stop to the pavement;
   - worn dirt front paths from the village house doors to the lane, gate leaf
     where the path crosses the garden fence;
   - three clothes lines in the village front yards.
Sizes in metres, everything follows the terrain; nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of
import ground.barriers as GB

CELL = "c-5_10"
BOX = cell_box(CELL)

PATH_W = 1.0
PATH_DZ = 0.04
PATH_COL = "#b3a68d"
MAX_RAY = 30.0
FENCE_PROBE = 0.9

# hospital entrance plaza (south facade zig-zags y 565..580; only x >= -2800 in cell)
PLAZA = (-2799.0, 566.5, -2766.0, 573.5)      # x0,y0,x1,y1
PLAZA_COL = "#b4b0a8"
PLAZA_DZ = 0.13
BEDS = [(-2775.5, 569.3, 2.6, 1.1), (-2768.5, 570.3, 2.2, 1.1)]   # x, y, w, d
BED_H = 0.35
BUS_STOP = (-2715.2, 531.8)                   # Мизия
LINE_HALF = 3.6
LINE_H = 2.15
TOWEL_COL = ("#a8b0ae", "#b9ae9c", "#8f9aa5")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _strip(m, a, b, w=PATH_W, dz=PATH_DZ, col=PATH_COL, mat="soil"):
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = np.hypot(*d)
    if L < 0.5: return
    u = np.array([-d[1], d[0]]) / L * (w / 2.0)
    ring = [tuple(a + u), tuple(b + u), tuple(b - u), tuple(a - u)]
    s = sum(ring[i][0] * ring[(i + 1) % 4][1] - ring[(i + 1) % 4][0] * ring[i][1] for i in range(4))
    if s < 0: ring.reverse()
    m.drape(mat, Polygon(ring), dz, 2, col)


def _coords(g):
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "GeometryCollection": return [c for q in g.geoms for c in _coords(q)]
    if t.startswith("Multi"): return [c for q in g.geoms for c in _coords(q)]
    if t in ("Point",): return [g]
    if t in ("LineString",): return [Point(g.coords[0])]
    if t in ("Polygon",): return [Point(g.exterior.coords[0])]
    return []


# ---------------------------------------------------------------- hospital plaza
def _plaza(m, lod):
    x0, y0, x1, y1 = PLAZA
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m.drape("paving_slab", Polygon(ring), PLAZA_DZ, 2, PLAZA_COL)
    for bx, by, w, d in BEDS:
        z = ground(bx, by)
        t = 0.12
        for (cx, cy, sx, sy) in ((bx, by - d / 2 + t / 2, w, t), (bx, by + d / 2 - t / 2, w, t),
                                 (bx - w / 2 + t / 2, by, t, d - 2 * t), (bx + w / 2 - t / 2, by, t, d - 2 * t)):
            m.box("concrete", (cx, cy, z + BED_H / 2 + .13), (sx, sy, BED_H), 0, "#a9a49b", bottom=False)
        m.drape("soil", SBox(bx - w / 2 + t, by - d / 2 + t, bx + w / 2 - t, by + d / 2 - t), .28, 1, "#6f5f4c")


def _dkc_link(m, lod):
    """Worn dirt from the plaza's east end across the grounds to ДКЦ 21."""
    _strip(m, (-2763.5, 577.0), (-2757.5, 591.0), w=1.4, col="#b1a48b")


# ---------------------------------------------------------------- village front paths
def _front_paths(cell, m, lod, kinds=("house",)):
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return
    bx = cell_box(cell).buffer(2.0)
    yards = _polys(sf.get("yard"))
    pavb = pav.buffer(FENCE_PROBE)
    pathg = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("path_unpaved")) if g is not None and not g.is_empty]) if (sf.get("path_paved") is not None or sf.get("path_unpaved") is not None) else None
    if pathg is not None and not pathg.is_empty: pathg = pathg.buffer(1.0)
    for b in D.in_cell("buildings", cell):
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
        if cw is not None:
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(cw))) if t > 1.0]
            if ts: t_end = min(ts) if t_end is None else min(t_end, min(ts))
        for o in D.in_cell("buildings", cell):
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
        m.drape("soil", Polygon(ring_p), PATH_DZ, 2, "#b5a88f" if r.random() < .5 else "#b0a389")
        if gate and lod == 0:
            ang = math.atan2(u[1], u[0])
            GB._gate_leaf(m, gate[0], gate[1], ground(*gate), ang, 2.2, r.choice(("wood", "metal")), r, lod)


# ---------------------------------------------------------------- bus stop link
def _pts(g):
    """All coordinate points inside any geometry result (shapely 1.x safe)."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "Point": return [g]
    if t.startswith("Multi") or t == "GeometryCollection":
        return [p for q in g.geoms for p in _pts(q)]
    if t in ("LineString", "LinearRing"): return [Point(c) for c in g.coords]
    if t == "Polygon": return [Point(c) for c in g.exterior.coords]
    return []


def pavement_near(x, y, maxd=14.0):
    """First pavement point found by ray-casting 16 directions (deterministic)."""
    sf = surfaces(CELL)
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return None
    best = None
    for i in range(16):
        a = math.radians(i * 22.5 + 11.25)
        L = LineString([(x, y), (x + math.cos(a) * maxd, y + math.sin(a) * maxd)])
        hit = L.intersection(pav)
        if hit.is_empty: continue
        pts = _pts(hit)
        if not pts: continue
        p = min(pts, key=lambda q: (q.x - x) ** 2 + (q.y - y) ** 2)
        d = math.dist((x, y), (p.x, p.y))
        if d < 1.5: continue
        if best is None or d < best[0]: best = (d, p.x, p.y)
    return None if best is None else (best[1], best[2])


# ---------------------------------------------------------------- clothes lines
def _clothesline(m, x, y, rot, r, lod, towels=0):
    sf = surfaces(CELL)
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    ends = []
    for s in (-1, 1):
        px, py = x + ux * LINE_HALF * s, y + uy * LINE_HALF * s
        if not BOX.buffer(1).contains(Point(px, py)): return
        if _cls(sf, px, py) not in ("yard", "grass") or R.in_lane(px, py, .2): return
        ends.append((px, py))
    (ax, ay), (bx, by) = ends
    za, zb = ground(ax, ay), ground(bx, by)
    zm = ground(x, y)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        GB._post(m, "wood", px, py, pz - .05, LINE_H, .05, "#8a7a63")
    pts = []
    for t in np.linspace(-1, 1, 7):
        px, py = x + ux * LINE_HALF * t, y + uy * LINE_HALF * t
        pts.append((px, py, zm + 2.02 - .14 * (1 - t * t)))
    m.tube("metal_dark", pts, .012, 4, "#6d6a63")
    if towels and lod == 0:
        for i in range(towels):
            t = r.uniform(-.75, .75)
            px, py = x + ux * LINE_HALF * t, y + uy * LINE_HALF * t
            zt = zm + 2.02 - .14 * (1 - t * t)
            w = r.uniform(.38, .5); hl = r.uniform(.5, .68)
            col = r.choice(TOWEL_COL)
            m.quad("fabric", (px - ux * w / 2, py - uy * w / 2, zt - .02), (px + ux * w / 2, py + uy * w / 2, zt - .02),
                   (px + ux * w / 2, py + uy * w / 2, zt - hl), (px - ux * w / 2, py - uy * w / 2, zt - hl), color=col)


def build(cell, m, lod):
    if lod: return
    _plaza(m, lod)
    _dkc_link(m, lod)
    _front_paths(cell, m, lod)
    r = rng(cell, "lines")
    _clothesline(m, -2700.0, 404.0, 15, r, lod, towels=2)
    _clothesline(m, -2640.0, 404.0, -20, r, lod, towels=0)
    _clothesline(m, -2618.0, 456.0, 80, r, lod, towels=1)


# ---------------------------------------------------------------- props
def place(cell):
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    plaza = SBox(*PLAZA)

    def ok(x, y, allow, lane=.25):
        if not BOX.contains(Point(x, y)): return False
        if R.in_lane(x, y, lane): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _cls(sf, x, y) in allow

    def zof(x, y):
        c = _cls(sf, x, y)
        if plaza.contains(Point(x, y)): return float(ground(x, y)) + PLAZA_DZ
        return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved", "steps") else 0.0)

    out = []
    items = [
        # (name, x, y, rot, allowed surfaces)
        ("furniture/bench",      -2781.0, 568.8,   0, ("grass", "pavement")),   # hospital plaza
        ("furniture/bench",      -2771.0, 570.6,  15, ("grass", "pavement")),
        ("furniture/bin_steel",  -2778.5, 568.0,   0, ("grass", "pavement")),
        ("furniture/bin_steel",  -2766.8, 571.8,   0, ("grass", "pavement")),
    ]
    for name, x, y, rot, allow in items:
        if not ok(x, y, allow): continue
        out.append((name, x, y, zof(x, y), rot, 1.0))
    # shrubs in the two plaza flowerbeds (soil top is at ground + .28)
    r = rng(cell, "beds")
    for bx, by, w, d in BEDS:
        for s in (-1, 1):
            sx, sy = bx + s * w * .22, by + r.uniform(-.1, .1)
            if not R.in_lane(sx, sy, .2):
                out.append(("trees/shrub_b", sx, sy, float(ground(sx, sy)) + .28, r.uniform(0, 360), r.uniform(.3, .45)))
    # bin at the Мизия bus stop, on the pavement the worn path leads to
    p = pavement_near(*BUS_STOP)
    if p is not None:
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1.5, .5), (-1.5, -.5)):
            q = (p[0] + dx, p[1] + dy)
            if not BOX.contains(Point(*q)) or R.in_lane(q[0], q[1], .3): continue
            if _cls(sf, q[0], q[1]) not in ("pavement", "path_paved"): continue
            if any(Polygon(b["ring"]).buffer(.4).contains(Point(*q)) for b in D.in_cell("buildings", cell)): continue
            out.append(("furniture/bin_steel", q[0], q[1], zof(*q), 0, 1.0))
            break
    return out