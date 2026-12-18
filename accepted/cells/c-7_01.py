"""c-7_01 (north-east quarter: the Главболгарстрой works and its office block, and the
Дамяница / Любляна shop row with the bus stop).

Hand-made details:
  - paved entrance aprons at the office tower, the research centre, the two big halls
    and the apartment blocks, so their doors do not open onto bare dirt,
  - bins beside the apartment and office entrances,
  - a bench and an info board at the bus stop on Дамяница, a bench by the kiosk,
  - worn paths from the shop row gates to the kerb.
Aprons sit at sidewalk level .13; worn paths at .09, clear of the yard .055 drape.
Every drape is clipped to the cell box and to the building footprints.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.5
PATH_DZ = .09
APRON_D = 2.4
APRON_DZ = .13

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

def _worn(m, cell, S, a, b, width=PATH_W, mat="soil", dz=PATH_DZ, bend=None):
    pts = [a, b] if not bend else [a, bend, b]
    if math.dist(pts[0], pts[-1]) < 1.5: return
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    g = g.difference(S.get("building", Polygon())).intersection(cell_box(cell))
    if g.is_empty: return
    m.drape(mat, g, dz, 2.0)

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

APARTMENTS = ("w1526501782", "w1265273883", "w1051363581")
OFFICES = ("w1265273875", "w224209090", "w226040883", "w226040171")
SHOPS = ("w1051363577", "w1051363578", "w1051363579", "w1051363582", "m1693818615", "w1051363580")

def build(cell, m, lod):
    S = _sur(cell)
    for bid in OFFICES + APARTMENTS:
        b = D.by_id.get(bid)
        if b and b.cell == cell: _apron(m, cell, S, b)
    for bid in SHOPS:                                          # worn paths at the shop row
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        t = _edge_pts(b, .6)
        if not t: continue
        nr = _near_road(*t[0])
        if not nr: continue
        d, q, w = nr
        if d > 30: continue
        v = (q[0] - t[0][0], q[1] - t[0][1]); L = math.hypot(*v)
        if L < 2.5: continue
        v = (v[0] / L, v[1] / L)
        _worn(m, cell, S, t[0], (q[0] - v[0] * (w / 2 + .4), q[1] - v[1] * (w / 2 + .4)))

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
    for bid in APARTMENTS + ("w1265273875", "w224209090"):     # bins at the entrances
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        t = _edge_pts(b)
        if not t: continue
        mid, n, rot, L = t
        ok("furniture/bin_steel", mid[0] + n[0] * 1.4 + n[1] * 1.7, mid[1] + n[1] * 1.4 - n[0] * 1.7, 0)
    # bus stop on Дамяница: bench facing the road + info board behind it
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        nr = _near_road(p["x"], p["y"])
        if not nr: continue
        d, q, w = nr
        v = (q[0] - p["x"], q[1] - p["y"]); L = math.hypot(*v)
        if L < 2: continue
        v = (v[0] / L, v[1] / L)
        rot = math.degrees(math.atan2(v[1], v[0]))
        ok("furniture/bench", p["x"] + v[0] * 1.6 - v[1] * 2.2, p["y"] + v[1] * 1.6 + v[0] * 2.2, rot)
        ok("furniture/info_board", p["x"] - v[0] * 1.2 - v[1] * 3.0, p["y"] - v[1] * 1.2 + v[0] * 3.0, rot)
    # bench by the kiosk on the shop row
    k = D.by_id.get("m1693818615")
    if k and k.cell == cell:
        t = _edge_pts(k)
        if t:
            mid, n, rot, L = t
            ok("furniture/bench", mid[0] + n[0] * 2.6 + n[1] * 2.4, mid[1] + n[1] * 2.6 - n[0] * 2.4, rot + 90)
    return iter(out)