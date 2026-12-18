"""c37_23 - south of blk.142: the 1960s brick rows along Georgi Gachev / Spas Ginev,
the low houses along Vasil Kanchev, the EKO canopy and kiosk at the boulevard, the
playground pavilion and the Perlovска river with its path in the south-east.
What this file adds:
  - worn dirt paths from the brick blocks to the pavement,
  - the playground west of the pavilion: sand, kerb ring, swing/slide/climbing frame/seesaw,
  - benches at the two bus stops, on the river path and under the courtyard trees,
  - bins by the playground.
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

def _blob(cx, cy, rad, r, n=12, wob=.3):
    a0 = r.uniform(0, 2 * math.pi); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n; rr = rad * (1 + r.uniform(-wob, wob))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)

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

def _stop_bench(cell, x, y):
    """A bench on the pavement beside a bus stop, looking at the road."""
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
    bx = cell_box(cell)
    for bid in ("w166929938", "w166920034", "w166920057", "w166930277", "w166930426",
                "w166930883", "w315687931"):
        _worn(m, cell, r, bid)
    # playground sand + kerb ring west of the pavilion
    g = _cls(cell, ("grass", "yard", "bare"))
    if g is not None:
        sand = _blob(5678, 3110, 5.5, r, 13, .28).intersection(g)
        if not sand.is_empty and sand.area > 20:
            m.drape("sand", sand, .085, 1.5, "#dfe3e2")
            kerb = _blob(5678, 3110, 5.85, rng(5678, 3110, "pk"), 16, .12)
            pts = [(x, y, float(ground(x, y)) + .13) for x, y in kerb.exterior.coords]
            if pts[0][:2] != pts[-1][:2]: pts.append(pts[0])
            if all(bx.bounds[0] - 2 <= p[0] <= bx.bounds[2] + 2 and bx.bounds[1] - 2 <= p[1] <= bx.bounds[3] + 2 for p in pts):
                m.tube("kerb", pts, .11, 4, "#b3aca0", caps=False)

# ------------------------------------------------------------------ place (props)
def place(cell):
    r = rng(cell, "props")
    g = _cls(cell, ("grass", "yard", "bare"))
    pav = _cls(cell, ("pavement", "path_paved"))
    wat = _cls(cell, ("water",))
    z = lambda x, y: float(ground(x, y)) + (.13 if pav and pav.contains(Point(x, y)) else .06)

    # ---- playground west of the pavilion
    for n, x, y, rot in (("slide", 5677.5, 3109.0, 150), ("swing", 5680.0, 3112.5, 30),
                         ("climbing_frame", 5675.5, 3111.0, 60), ("seesaw", 5679.0, 3106.5, 10)):
        if g and g.contains(Point(x, y)) and _free(cell, x, y): yield "furniture/" + n, x, y, z(x, y) + .02, rot, 1.0
    for n, x, y, rot in (("bench", 5674.0, 3109.0, 10), ("bench_iron", 5681.5, 3110.5, 170),
                         ("bin_steel", 5676.0, 3105.5, 0), ("bin_steel", 5682.0, 3114.0, 90)):
        if _free(cell, x, y): yield "furniture/" + n, x, y, z(x, y), rot, 1.0

    # ---- benches at the two bus stops
    for x, y in ((5670, 3063), (5735, 3189)):
        q = _stop_bench(cell, x, y)
        if q: yield "furniture/bench_iron", round(q[0], 2), round(q[1], 2), round(z(q[0], q[1]), 2), round(q[2], 1), 1.0

    # ---- two benches on the river path, looking at the water
    unp = [p for p in _polys(_cls(cell, ("path_unpaved", "path_paved"))) if wat and p.distance(wat) < 12]
    if unp:
        s = max(unp, key=lambda p: p.length)
        for f in (.3, .65):
            p = s.interpolate(f, normalized=True)
            x, y = p.x, p.y
            if not _free(cell, x, y): continue
            rot = math.degrees(math.atan2(wat.centroid.y - y, wat.centroid.x - x)) if wat else 0
            yield "furniture/bench", round(x, 2), round(y, 2), round(z(x, y), 2), round(rot, 1), 1.0

    # ---- benches under the courtyard trees of the brick rows
    bx = cell_box(cell); placed = 0
    trees = [p for p in D.points["tree"] if bx.bounds[0] <= p["x"] <= bx.bounds[2] and bx.bounds[1] <= p["y"] <= bx.bounds[3]]
    blocks = [b for b in D.in_cell("buildings", cell) if (b.get("levels") or 0) >= 3]
    for p in trees:
        if placed >= 8: break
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