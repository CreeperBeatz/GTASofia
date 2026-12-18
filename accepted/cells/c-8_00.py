"""c-8_00 (Красно село, west: Гаршин-street house row + apartment cluster + church + yards of the old distillery).

Hand-made details on top of the map data:
  - worn dirt paths from every small house gate to the kerb (the barriers module fences the
    yard but leaves the doorstep bare),
  - paved entrance aprons and a bench / bin at the apartment blocks' entrances,
  - a gravel work-yard track and skipped containers between the southern warehouses,
  - a worn path from the church gate towards its street.
All heights: terrain drapes yard / soil / gravel patches at dz .035-.06 and the building
apron at .08, so worn paths here sit at .09 and paved aprons at .13 (sidewalk level).
Every drape is clipped to the cell box and to the building footprints.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.6          # worn dirt path width, m
PATH_DZ = .09         # above terrain: clear of yard (.055) and grass (.06) drapes
APRON_D = 2.4         # paved entrance apron depth, m
APRON_DZ = .13        # sidewalk level
YARD_W = 4.0          # gravel work-yard track width
YARD_DZ = .08
BENCH_OFF = 2.2       # bench distance in front of an entrance
BIN_OFF = 1.3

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

def _shape(cell, S, pts, width, mat, dz):
    """worn strip along a polyline: clipped to the cell and kept off the buildings"""
    if math.dist(pts[0], pts[-1]) < 1.5: return None
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    g = g.difference(S.get("building", Polygon())).intersection(cell_box(cell))
    return None if g.is_empty else (mat, g, dz)

def _worn(m, cell, S, a, b, width=PATH_W, mat="soil", dz=PATH_DZ, bend=None):
    t = _shape(cell, S, [a, b] if not bend else [a, bend, b], width, mat, dz)
    if t: m.drape(t[0], t[1], t[2], 2.0)

def _edge_pts(b, depth=0.0):
    """midpoint of the street-facing edge and its outward normal"""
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
    d = (n[1], -n[0])                                # along the edge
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

def _houses(cell):
    return [b for b in D.in_cell("buildings", cell)
            if b.levels and b.levels <= 3 and b.poly().area < 260 and b.poly().centroid.y > -1552]

def build(cell, m, lod):
    S = _sur(cell); r = rng(cell, "details")
    for b in _houses(cell):                                   # gate -> kerb worn paths
        t = _edge_pts(b, .6)
        if not t: continue
        nr = _near_road(*t[0])
        if not nr: continue
        d, q, w = nr
        if d > 45: continue
        v = (q[0] - t[0][0], q[1] - t[0][1]); L = math.hypot(*v)
        if L < 3: continue
        v = (v[0] / L, v[1] / L)
        end = (q[0] - v[0] * (w / 2 + .5), q[1] - v[1] * (w / 2 + .5))   # stop at the kerb
        bend = None
        if r.random() < .5:                                   # most paths jog once, like real wear
            bend = (t[0][0] + v[0] * L * .5 + r.uniform(-1.2, 1.2), t[0][1] + v[1] * L * .5 + r.uniform(-1.2, 1.2))
        _worn(m, cell, S, t[0], end, bend=bend)
    for bid in ("w1454866413", "w1454866414", "w1454866415", "w226041693", "w226041694", "w226041524", "w501723033"):
        b = D.by_id.get(bid)
        if b and b.cell == cell: _apron(m, cell, S, b)
    ch = D.by_id.get("w501756383")                            # church gate path
    if ch:
        t = _edge_pts(ch, .6)
        if t:
            nr = _near_road(*t[0])
            if nr and nr[0] < 45:
                d, q, w = nr; v = (q[0] - t[0][0], q[1] - t[0][1]); L = math.hypot(*v)
                if L > 3:
                    v = (v[0] / L, v[1] / L)
                    _worn(m, cell, S, t[0], (q[0] - v[0] * (w / 2 + .5), q[1] - v[1] * (w / 2 + .5)), width=1.8)
    # work yards south of Гаршин: gravel tracks between the warehouses
    for x0, y0, x1, y1 in ((-3352, -1570, -3348, -1596), (-3382, -1588, -3350, -1598), (-3352, -1570, -3330, -1562)):
        _worn(m, cell, S, (x0, y0), (x1, y1), width=YARD_W, mat="gravel", dz=YARD_DZ)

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
    # bench and bin at the apartment entrances, looking into the courtyard
    for bid in ("w1454866413", "w1454866414", "w226041693", "w226041524"):
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        t = _edge_pts(b)
        if not t: continue
        mid, n, rot, L = t
        ok("furniture/bench", mid[0] + n[0] * BENCH_OFF, mid[1] + n[1] * BENCH_OFF, rot)
        ok("furniture/bin_steel", mid[0] + n[0] * BIN_OFF + n[1] * 1.6, mid[1] + n[1] * BIN_OFF - n[0] * 1.6, 0)
    # skipped containers and clutter in the work yards
    for x, y in ((-3349, -1576), (-3352, -1592), (-3378, -1592), (-3340, -1568)):
        ok("furniture/container", x, y, rng(x, y, "wd").uniform(0, 360))
    for x, y in ((-3347, -1578), (-3355, -1590), (-3380, -1590)):
        ok("furniture/trashbag", x, y, rng(x, y, "bag").uniform(0, 360), rng(x, y, "bags").uniform(.8, 1.15))
    for x, y in ((-3344, -1586), (-3362, -1596)):
        ok("furniture/block", x, y, rng(x, y, "blk").uniform(0, 360))
    ok("vehicles/ducato", -3336, -1570, 12)
    ok("vehicles/vaz", -3366, -1568, -8)
    return iter(out)