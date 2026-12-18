"""c36_23 - the middle of Hadzi Dimitar: panel blocks 135/136/140A/1/2/6, the Akord hotel,
the restaurant "pri Kmeta", the small playground by blk.135 and the canal water.
What this file adds on top of the ground/props modules:
  - worn dirt paths from the block entrances to the pavement (clipped to grass/yard),
  - the playground at (5428,3151): sand, kerb ring, swing/slide/climbing frame/seesaw,
  - benches under the courtyard trees, at the playground and along Georgi Gachev,
  - a drinking fountain and bins by the playground, bike racks by the hotels.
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
    """Not in a traffic lane and not inside a building footprint."""
    if R.in_lane(x, y, margin): return False
    for b in D.in_cell("buildings", cell):
        if b.poly().buffer(-.3).contains(Point(x, y)): return False
    return True

# worn dirt path from a building to the nearest pavement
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
    mid = ((a.x + c.x) / 2, (a.y + c.y) / 2)
    d = LineString([a, c]); n = (-d.bounds[3] + d.bounds[1], d.bounds[2] - d.bounds[0])
    L = math.hypot(*n) or 1; off = r.uniform(-1.6, 1.6)
    line = LineString([(a.x, a.y), (mid[0] + n[0] / L * off, mid[1] + n[1] / L * off), (c.x, c.y)])
    strip = line.buffer(width, cap_style=2, join_style=2).intersection(green).difference(walks)
    if strip.is_empty or strip.area < 4: return
    m.drape("soil", strip, .085, 1.2, "#d8cfbc")

# ------------------------------------------------------------------ build (lod 0 only)
def build(cell, m, lod):
    if lod: return
    r = rng(cell, "details")
    bx = cell_box(cell)
    # worn paths from the big blocks and the hotels
    for bid in ("w166928238", "w166928243", "w166928348", "w166930727", "w166927473",
                "w166928963", "w464065012", "w464065015", "w166924627"):
        _worn(m, cell, r, bid)
    # playground sand + low kerb ring at the mapped playground point
    g = _cls(cell, ("grass", "yard", "bare"))
    if g is not None:
        sand = _blob(5428, 3151, 7.0, r, 13, .28).intersection(g)
        if not sand.is_empty and sand.area > 20:
            m.drape("sand", sand, .085, 1.5, "#dfe3e2")
            kerb = _blob(5428, 3151, 7.35, rng(5428, 3151, "pk"), 16, .12)
            pts = [(x, y, float(ground(x, y)) + .13) for x, y in kerb.exterior.coords]
            if pts[0][:2] != pts[-1][:2]: pts.append(pts[0])
            if all(bx.bounds[0] - 2 <= p[0] <= bx.bounds[2] + 2 and bx.bounds[1] - 2 <= p[1] <= bx.bounds[3] + 2 for p in pts):
                m.tube("kerb", pts, .11, 4, "#b3aca0", caps=False)

# ------------------------------------------------------------------ place (props)
def place(cell):
    r = rng(cell, "props")
    g = _cls(cell, ("grass", "yard", "bare"))
    pav = _cls(cell, ("pavement", "path_paved"))
    z = lambda x, y: float(ground(x, y)) + (.13 if pav and pav.contains(Point(x, y)) else .06)

    # ---- the playground at (5428,3151)
    for n, x, y, rot in (("slide", 5430.5, 3152.5, 200), ("swing", 5425.5, 3150.0, 20),
                         ("climbing_frame", 5428.5, 3147.5, 90), ("seesaw", 5427.0, 3154.5, 60)):
        if g and g.contains(Point(x, y)) and _free(cell, x, y): yield "furniture/" + n, x, y, z(x, y) + .02, rot, 1.0
    for n, x, y, rot in (("bench", 5424.0, 3153.0, -25), ("bench_iron", 5431.5, 3149.0, 160),
                         ("drinking_fountain", 5432.5, 3153.5, 180), ("bin_steel", 5426.0, 3156.0, 0),
                         ("bin_steel", 5431.5, 3146.5, 90)):
        if _free(cell, x, y): yield "furniture/" + n, x, y, z(x, y), rot, 1.0

    # ---- benches under the courtyard trees of the panel blocks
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

    # ---- bike racks by the two hotels on Vasil Levski / Baba Vida
    for x, y in ((5452.5, 3052.0), (5461.0, 3053.0)):
        if _free(cell, x, y): yield "furniture/bike_rack", x, y, z(x, y), 90, 1.0