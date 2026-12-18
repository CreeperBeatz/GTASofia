"""c-8_01 (north-west quarter: the old Дамяница village houses by the cemetery, and the
warehouse / small-industry strip along Любляна street).

Hand-made details:
  - worn dirt paths from every village house gate to the kerb, bent once like real wear,
  - two worn gravel walks across the cemetery grass (clipped to the grass so they never
    touch a building or leave the cell),
  - a gravel work-yard track between the Любляна warehouses, with skipped containers,
    bags and a parked van,
  - a paved entrance apron + bin at the 5-storey block by the industry.
Worn paths sit at dz .09 (clear of the yard .055 / grass .06 drapes), aprons at .13.
Every drape is clipped to the cell box and to the building footprints.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.6
PATH_DZ = .09
APRON_D = 2.4
APRON_DZ = .13
YARD_W = 3.6
YARD_DZ = .08
VILLAGE = ("w301895494", "w301895522", "w301895470", "w301895519", "w301895488", "w301895472", "w301895512")

_S = {}
def _sur(cell):
    if cell not in _S: _S[cell] = surfaces(cell)
    return _S[cell]

def _roads():
    if not getattr(_roads, "_c", None):
        _roads._c = [(LineString(r["pts"]), r.get("width") or 6.0) for r in D.roads]
    return _roads._c

def _near_road(x, y, dmax=90.0):
    p = Point(x, y); best = None
    for L, w in _roads():
        d = L.distance(p)
        if d <= dmax and (best is None or d < best[0]):
            q = L.interpolate(L.project(p)); best = (d, (q.x, q.y), w)
    return best

def _shape(cell, S, pts, width, mat, dz, clip=None):
    if math.dist(pts[0], pts[-1]) < 1.5: return None
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    g = g.difference(S.get("building", Polygon())).intersection(cell_box(cell))
    if clip is not None: g = g.intersection(clip)
    return None if g.is_empty else (mat, g, dz)

def _worn(m, cell, S, a, b, width=PATH_W, mat="soil", dz=PATH_DZ, bend=None, clip=None):
    t = _shape(cell, S, [a, b] if not bend else [a, bend, b], width, mat, dz, clip)
    if t: m.drape(t[0], t[1], t[2], 2.0)

def _edge_pts(b, depth=0.0):
    e = b.main_edge(); r = b["ring"]; i = e["i"]
    p, q = r[i], r[(i + 1) % len(r)]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 1.2: return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = e.get("normal") or (d[1], -d[0])
    mid = ((p[0] + q[0]) / 2 + n[0] * depth, (p[1] + q[1]) / 2 + n[1] * depth)
    return mid, n, math.degrees(math.atan2(n[1], n[0])), L

def _apron(m, cell, S, b, depth=APRON_D):
    t = _edge_pts(b)
    if not t: return
    mid, n, rot, L = t
    d = (n[1], -n[0])
    g = Polygon([(mid[0] - d[0] * L * .4, mid[1] - d[1] * L * .4),
                 (mid[0] + d[0] * L * .4, mid[1] + d[1] * L * .4),
                 (mid[0] + d[0] * L * .4 + n[0] * depth, mid[1] + d[1] * L * .4 + n[1] * depth),
                 (mid[0] - d[0] * L * .4 + n[0] * depth, mid[1] - d[1] * L * .4 + n[1] * depth)])
    g = g.difference(S.get("building", Polygon())).intersection(cell_box(cell))
    if not g.is_empty: m.drape("paving", g, APRON_DZ, 2.0)

def _z(x, y, S):
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("parking", .0), ("yard", .06),
                  ("grass", .06), ("bare", .05), ("industrial", .05), ("path_unpaved", .02)):
        g = S.get(k)
        if g is not None and g.covers(p): return ground(x, y) + dz
    return ground(x, y)

def build(cell, m, lod):
    S = _sur(cell); r = rng(cell, "details")
    for bid in VILLAGE:                                       # village gate -> kerb
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        t = _edge_pts(b, .6)
        if not t: continue
        nr = _near_road(*t[0])
        if not nr: continue
        d, q, w = nr
        if d > 45: continue
        v = (q[0] - t[0][0], q[1] - t[0][1]); L = math.hypot(*v)
        if L < 3: continue
        v = (v[0] / L, v[1] / L)
        end = (q[0] - v[0] * (w / 2 + .5), q[1] - v[1] * (w / 2 + .5))
        bend = None
        if r.random() < .6:
            bend = (t[0][0] + v[0] * L * .5 + r.uniform(-1.5, 1.5), t[0][1] + v[1] * L * .5 + r.uniform(-1.5, 1.5))
        _worn(m, cell, S, t[0], end, bend=bend)
    cemetery = Polygon([(-3400, -1400), (-3287, -1400), (-3287, -1248), (-3400, -1248)])
    grass = S.get("grass")
    for a, b in (((-3398, -1372), (-3300, -1330)), ((-3352, -1398), (-3345, -1252))):   # cemetery walks
        _worn(m, cell, S, a, b, width=1.2, mat="gravel", dz=.09,
              clip=grass if grass is not None else cemetery)
    # warehouse strip along Любляна: gravel work-yard tracks in the open yards
    for pts in (((-3228, -1292), (-3216, -1290), (-3206, -1288)),
                ((-3266, -1340), (-3261, -1326), (-3259, -1312))):
        _worn(m, cell, S, pts[0], pts[2], width=YARD_W, mat="gravel", dz=YARD_DZ, bend=pts[1])
    b = D.by_id.get("w226041726")
    if b and b.cell == cell: _apron(m, cell, S, b)

def place(cell):
    S = _sur(cell); bs = D.buildings
    out = []
    def ok(name, x, y, rot, scale=1.0):
        if R.in_lane(x, y, .35):
            q = R.push_out(x, y, .7)
            if q is None or math.dist(q, (x, y)) > 4: return
            x, y = q
        for b in bs:
            if b.poly().buffer(-.3).covers(Point(x, y)): return
        out.append((name, x, y, _z(x, y, S), rot, scale))
    b = D.by_id.get("w226041726")
    if b and b.cell == cell:
        t = _edge_pts(b)
        if t:
            mid, n, rot, L = t
            ok("furniture/bin_steel", mid[0] + n[0] * 1.3 + n[1] * 1.8, mid[1] + n[1] * 1.3 - n[0] * 1.8, 0)
    # shelter stop on the village road: a bench facing the road
    for p in D.points.get("shelter", []):
        if p.get("cell") != cell: continue
        nr = _near_road(p["x"], p["y"])
        if not nr: continue
        d, q, w = nr
        v = (q[0] - p["x"], q[1] - p["y"]); L = math.hypot(*v)
        if L < 2: continue
        v = (v[0] / L, v[1] / L)
        ok("furniture/bench", p["x"] + v[0] * 2.0, p["y"] + v[1] * 2.0, math.degrees(math.atan2(v[1], v[0])))
    # containers and clutter in the open yards between the warehouses
    for x, y in ((-3222, -1291), (-3210, -1288), (-3262, -1330), (-3258, -1312)):
        ok("furniture/container", x, y, rng(x, y, "wd").uniform(0, 360))
    for x, y in ((-3226, -1293), (-3214, -1290), (-3264, -1326)):
        ok("furniture/trashbag", x, y, rng(x, y, "bag").uniform(0, 360), rng(x, y, "bags").uniform(.8, 1.15))
    ok("vehicles/ducato", -3230, -1292, 95)
    return iter(out)