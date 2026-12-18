"""c37_24 - north-east of the estate: the zigzag blk.142, blk.200 and the 1970s
five-storeys on Breznik, the low houses along Breznik and Rusalsky lak, the garages
by Vasil Kanchev and the yard of the 95.SU school with its basketball court.
What this file adds:
  - worn dirt paths from the blocks and the Breznik houses to the pavement,
  - clothes lines in four house yards,
  - benches at the two bus stops, by the school court and under the courtyard trees,
  - an info board and bins at the school yard.
Standalone: helpers are copied here, nothing is imported from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ helpers
def _polys(g, min_area=.5):
    if g is None or g.is_empty: return []
    gs = g.geoms if hasattr(g, "geoms") else [g]
    return [p for p in gs if p.geom_type == "Polygon" and p.area >= min_area]

def _cls(cell, names):
    S = surfaces(cell); out = []
    for n in names: out += _polys(S.get(n))
    return unary_union(out) if out else None

def _free(cell, x, y, margin=.6):
    if R.in_lane(x, y, margin): return False
    for b in D.in_cell("buildings", cell):
        if b.poly().buffer(-.3).contains(Point(x, y)): return False
    return True

def _worn(m, cell, r, bid, width=1.05):
    b = D.by_id.get(bid)
    if not b: return
    P = b.poly()
    walks = _cls(cell, ("pavement", "path_paved")); green = _cls(cell, ("grass", "yard", "bare"))
    if walks is None or green is None: return
    near = [p for p in _polys(walks) if P.distance(p) < 28]
    if not near: return
    s = min(near, key=lambda p: P.distance(p))
    a, c = nearest_points(P, s)
    d = LineString([a, c]); n = (-(d.bounds[3] - d.bounds[1]), d.bounds[2] - d.bounds[0])
    L = math.hypot(*n) or 1; off = r.uniform(-1.6, 1.6)
    mid = ((a.x + c.x) / 2 + n[0] / L * off, (a.y + c.y) / 2 + n[1] / L * off)
    line = LineString([(a.x, a.y), mid, (c.x, c.y)])
    strip = line.buffer(width, cap_style=2, join_style=2).intersection(green).difference(walks)
    if strip.is_empty or strip.area < 4: return
    m.drape("soil", strip, .085, 1.2, "#d8cfbc")

def _yard_spot(bid, dist=4.5):
    """A spot in the yard between a house and the street in front of it, with the
    line angle parallel to the facade."""
    b = D.by_id.get(bid)
    if not b: return None
    P = b.poly()
    near = [r for r in R.drivable() if R.line(r).distance(P) < 18]
    if not near: return None
    r = min(near, key=lambda r: R.line(r).distance(P))
    L = R.line(r)
    a = min((Point(c) for c in P.exterior.coords), key=lambda q: L.distance(q))
    i = L.project(a); t = L.interpolate(i)
    dx, dy = t.x - a.x, t.y - a.y; L2 = math.hypot(dx, dy) or 1
    x, y = a.x + dx / L2 * dist, a.y + dy / L2 * dist
    p0 = L.interpolate(max(0, i - 1.5)); p1 = L.interpolate(min(L.length, i + 1.5))
    rot = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
    return x, y, rot

def _clothes(m, x, y, rot, r):
    """Two wooden posts, a wire and a few hanging cloths."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    z0 = float(ground(x, y))
    for u in (-1.7, 1.7):
        px, py = P(u, 0)
        m.tube("wood", [(px, py, z0), (px, py, z0 + 1.9)], .045, 6, "#8a6f4d")
    ax, ay = P(-1.7, 0); bx, by = P(1.7, 0)
    m.tube("metal_dark", [(ax, ay, z0 + 1.85), (bx, by, z0 + 1.85)], .012, 4, "#5a5c5e")
    cols = ("#d8d3c8", "#8fa0ac", "#a4543e", "#c9c2b2", "#7a8894")
    n = r.randint(2, 4)
    for i in range(n):
        u = -1.35 + (2.7 * i) / max(1, n - 1) if n > 1 else 0
        sw = r.uniform(-.06, .06)
        a = P(u - .45, 0); b = P(u + .45, 0); c = P(u + .45 + sw, 0); d = P(u - .45 + sw, 0)
        m.quad("fabric", (a[0], a[1], z0 + 1.8), (b[0], b[1], z0 + 1.8),
               (c[0], c[1], z0 + .95), (d[0], d[1], z0 + .95), color=cols[r.randrange(len(cols))])

def _stop_bench(cell, x, y):
    near = [r for r in R.drivable() if R.line(r).distance(Point(x, y)) < 14]
    if not near: return None
    r = min(near, key=lambda r: R.line(r).distance(Point(x, y)))
    L = R.line(r); i = L.project(Point(x, y)); p = L.interpolate(i)
    a = L.interpolate(max(0, i - .5)); b = L.interpolate(min(L.length, i + .5))
    n = (-(b.y - a.y), b.x - a.x); L2 = math.hypot(*n) or 1; n = (n[0] / L2, n[1] / L2)
    pav = _cls(cell, ("pavement", "path_paved"))
    for s in (1, -1):
        qx, qy = p.x + n[0] * s * (r["width"] / 2 + 1.8), p.y + n[1] * s * (r["width"] / 2 + 1.8)
        if pav and pav.contains(Point(qx, qy)) and _free(cell, qx, qy):
            return qx, qy, math.degrees(math.atan2(p.y - qy, p.x - qx))
    return None

# ------------------------------------------------------------------ build (lod 0 only)
def build(cell, m, lod):
    if lod: return
    r = rng(cell, "details")
    for bid in ("w166928381", "w166929070", "w464084427", "w315687265",
                "w315687254", "w315687255", "w315687268", "w315687917"):
        _worn(m, cell, r, bid)
    g = _cls(cell, ("grass", "yard", "bare"))
    if g is None: return
    for bid, dist in (("w315687234", 4.5), ("w315687252", 4.5), ("w315687238", 6.5), ("w315687909", 8.5)):
        s = _yard_spot(bid, dist)
        if not s: continue
        x, y, rot = s
        if not g.contains(Point(x, y)) or not _free(cell, x, y, .8): continue
        _clothes(m, x, y, rot, r)

# ------------------------------------------------------------------ place (props)
def place(cell):
    r = rng(cell, "props")
    g = _cls(cell, ("grass", "yard", "bare"))
    pav = _cls(cell, ("pavement", "path_paved"))
    z = lambda x, y: float(ground(x, y)) + (.13 if pav and pav.contains(Point(x, y)) else .06)

    # ---- school yard: benches facing the court, info board, bins
    for x, y, rot in ((5766.0, 3256.0, 90), (5780.0, 3256.0, 90)):
        if _free(cell, x, y): yield "furniture/bench", x, y, z(x, y), rot, 1.0
    if _free(cell, 5773.0, 3255.0): yield "furniture/info_board", 5773.0, 3255.0, z(5773.0, 3255.0), 90, 1.0
    for x, y in ((5763.0, 3256.5), (5783.0, 3256.5)):
        if _free(cell, x, y): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # ---- benches at the two bus stops
    for x, y in ((5643, 3384), (5694, 3244)):
        q = _stop_bench(cell, x, y)
        if q: yield "furniture/bench_iron", round(q[0], 2), round(q[1], 2), round(z(q[0], q[1]), 2), round(q[2], 1), 1.0

    # ---- benches under the courtyard trees
    bx = cell_box(cell); placed = 0
    trees = [p for p in D.points["tree"] if bx.bounds[0] <= p["x"] <= bx.bounds[2] and bx.bounds[1] <= p["y"] <= bx.bounds[3]]
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 0) >= 4]
    for p in trees:
        if placed >= 10: break
        x, y = p["x"], p["y"]
        if not g or not g.contains(Point(x, y)) or not _free(cell, x, y): continue
        near = [b for b in blocks if b.poly().distance(Point(x, y)) < 26]
        if not near: continue
        b = min(near, key=lambda b: b.poly().distance(Point(x, y)))
        cx, cy = (sum(q[0] for q in b.ring) / len(b.ring), sum(q[1] for q in b.ring) / len(b.ring))
        dx, dy = x - cx, y - cy; L = math.hypot(dx, dy) or 1
        bxx, byy = x + dx / L * 1.5, y + dy / L * 1.5
        if not _free(cell, bxx, byy) or (g and not g.contains(Point(bxx, byy))): continue
        rot = math.degrees(math.atan2(dy, dx))
        yield "furniture/" + ("bench" if r.random() < .6 else "bench_iron"), round(bxx, 2), round(byy, 2), round(z(bxx, byy), 2), round(rot, 1), round(.92 + .16 * r.random(), 2)
        placed += 1