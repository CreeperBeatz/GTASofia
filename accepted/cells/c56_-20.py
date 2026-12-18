"""c56_-20 - Gorublyane centre, the old village core: low houses with deep front
gardens along Урвишка крепост / Васил Пешев / 12-ти април, garden sheds, garage
rows, orchard and the old two-rut track in the north-west.

What this file adds at street level (lod 0 only):
  * worn dirt/gravel paths from each house front across the garden to the road edge
  * low garden fences - concrete posts with three sagging wire rails and a gate at
    the house axis - on about half of the frontages (villages are patchy, not uniform)
  * clothes lines with a few pieces of laundry in side yards
  * oil stains on the yard in front of the garages
  * place(): two benches on the pavement of Урвишка крепост, a picnic table by the
    orchard path. Cars are placed by props/vehicles already.

Sizes: fence posts 0.09 m square, 1.32 m high, every 2.6 m; wires r 12 mm at
0.45/0.85/1.24 m with 3 cm sag; gate 2.6 m wide; paths 1.05 m wide; clothes line
posts 1.35 m, wire sag 12 cm; laundry pieces ~0.75 x 0.9 m."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks.data import D, ground, rng, surfaces, cell_box
from ks import roads

CELL = "c56_-20"

# ---- sizes (metres)
POST_W = 0.09          # concrete fence post, square
POST_H = 1.32
POST_STEP = 2.6        # between posts
RAIL_R = 0.012         # wire radius
RAIL_H = (0.45, 0.85, 1.24)
RAIL_SAG = 0.03
GATE_W = 2.6
PATH_W = 1.25
PATH_DZ = 0.082        # above terrain (yard/grass drape at 0.06, unpaved path 0.02)
LINE_POST_H = 1.35
LINE_SAG = 0.12
LAUNDRY = ("#e9e7de", "#c3cfd6", "#c96a5e", "#d9d2c2", "#8fa3b8", "#e3d9c8")


def _cells_data(cell):
    """Buildings, roads inside the cell, trees, poles, surfaces - prepared once."""
    CB = cell_box(cell)
    B = []                                    # (id, polygon)
    for b in D.in_cell("buildings", cell):
        try:
            g = Polygon(b["ring"]).buffer(0)
            if not g.is_empty and g.area > 1: B.append((b["id"], g))
        except Exception: pass
    R = []                                    # (line, width, name) drivable roads crossing the cell
    for r in roads.drivable():
        ln = LineString([p[:2] for p in r["pts"]])
        q = ln.intersection(CB)
        if q.is_empty or q.length < 8: continue
        R.append((ln, float(r.get("width") or 6.0), r["tags"].get("name") or ""))
    S = surfaces(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    poles = [(p["x"], p["y"]) for p in D.points.get("light_pole", []) if p.get("cell") == cell]
    return CB, B, R, S, trees, poles


def _road_frame(ln, t):
    """Point and unit left-normal of the road line at arc position t."""
    p = np.asarray(ln.interpolate(t).coords[0])
    d = np.asarray(ln.interpolate(min(t + 0.5, ln.length)).coords[0]) - \
        np.asarray(ln.interpolate(max(t - 0.5, 0.0)).coords[0])
    n = np.hypot(*d)
    if n < 1e-9: return p, np.array([0.0, 1.0]), d
    d = d / n
    return p, np.array([-d[1], d[0]]), d


def _garden_edge(ln, u, side, w, pave):
    """Distance from the road centreline to the garden edge: the inner edge of the
    pavement where there is one, else the road edge."""
    rp, rn, _ = _road_frame(ln, u)
    o = w / 2 + 0.15
    if pave is not None:
        ray = LineString([tuple(rp), tuple(rp + rn * side * 14)])
        it = ray.intersection(pave)
        if not it.is_empty:
            best = 0.0
            for geom in (it.geoms if hasattr(it, "geoms") else [it]):
                for x, y in geom.coords:
                    best = max(best, math.hypot(x - rp[0], y - rp[1]))
            if 0.1 < best < 13: o = best + 0.35
    return o


def _fence(m, bid, g, ln, w, CB, B, S, trees, poles):
    """Concrete-post wire fence along the road frontage of one building."""
    c = g.centroid
    t = ln.project(c)
    p, n, d = _road_frame(ln, t)
    side = 1.0 if float(np.dot(n, np.asarray(c.coords[0]) - p)) > 0 else -1.0
    # frontage span: projection of the outline on the road, plus a margin
    us = [ln.project(Point(v)) for v in list(g.exterior.coords)]
    u0, u1 = min(us) - 1.4, max(us) + 1.4
    u0, u1 = max(u0, 0.5), min(u1, ln.length - 0.5)
    if u1 - u0 < 6.0: return
    gate_u = min(max(t, u0), u1)
    pave = S.get("pavement")
    others = [q for i, q in B]                      # also own building: never fence into it
    nstep = max(1, int(round((u1 - u0) / POST_STEP)))
    posts = []
    for k in range(nstep + 1):
        u = u0 + (u1 - u0) * k / nstep
        rp, rn, _ = _road_frame(ln, u)
        x, y = rp + rn * side * _garden_edge(ln, u, side, w, pave)
        ok = (CB.buffer(-0.3).contains(Point(x, y))
              and not roads.in_lane(x, y, 0.25)
              and abs(u - gate_u) > GATE_W / 2
              and not any(q.distance(Point(x, y)) < 0.25 for q in others)
              and not any(math.hypot(x - tx, y - ty) < 0.55 for tx, ty in trees)
              and not any(math.hypot(x - px, y - py) < 0.4 for px, py in poles)
              and (pave is None or not pave.contains(Point(x, y))))
        posts.append((u, x, y, ok))
    # posts
    ang = math.degrees(math.atan2(d[1], d[0]))
    for u, x, y, ok in posts:
        if not ok: continue
        gz = ground(x, y)
        m.box("concrete", (x, y, gz - 0.04 + (POST_H + 0.04) / 2), (POST_W, POST_W, POST_H + 0.04), rot=ang, color="#b3b0a6")
    # rails between consecutive valid posts
    for (ua, xa, ya, oka), (ub, xb, yb, okb) in zip(posts, posts[1:]):
        if not (oka and okb) or ub - ua > POST_STEP * 1.7: continue
        za, zb = ground(xa, ya), ground(xb, yb)
        for h in RAIL_H:
            zm = (za + zb) / 2 + h - RAIL_SAG
            m.tube("metal_dark", [(xa, ya, za + h), ((xa + xb) / 2, (ya + yb) / 2, zm), (xb, yb, zb + h)], RAIL_R, 4)


def _path(m, bid, g, ln, w, CB, B, S):
    """Worn dirt path from the house front to the garden edge (pavement or road)."""
    r = rng(bid, "path")
    if r.random() > 0.7: return
    c = g.centroid
    t = ln.project(c)
    p, n, d = _road_frame(ln, t)
    side = 1.0 if float(np.dot(n, np.asarray(c.coords[0]) - p)) > 0 else -1.0
    q = shapely.shortest_line(g, Point(p))
    e = np.asarray(q.coords[0])                        # house-wall point nearest the road
    T = p + n * side * _garden_edge(ln, t, side, w, S.get("pavement"))
    if math.hypot(*(e - T)) < 1.2 or math.hypot(*(e - T)) > 24: return
    u = (T - e) / math.hypot(*(T - e))
    e = e + u * 0.35                                   # start clear of the wall (checker: 0.3 inside)
    others = [poly for i, poly in B if i != bid]
    for f in np.linspace(0.12, 0.95, 9):               # keep it clear of lanes and neighbours
        x, y = e + (T - e) * f
        if roads.in_lane(x, y, 0.05): return
        if any(q.distance(Point(x, y)) < 0.15 for q in others): return
    if not CB.buffer(-0.3).covers(LineString([tuple(e), tuple(T)])): return
    mat = "soil" if r.random() < 0.6 else "gravel"
    tint = "#a2937f" if mat == "soil" else None       # worn earth reads darker than lawn
    pts = [tuple(e + (T - e) * f) for f in np.linspace(0, 1, 9)]   # segments follow the slope
    m.ribbon(mat, pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=tint)


def _clothesline(m, bid, g, ln, w, CB, B, S):
    """Two posts, a sagging wire and a few pieces of laundry in the front garden."""
    r = rng(bid, "line")
    if r.random() > 0.3: return
    c = g.centroid
    t = ln.project(c)
    p, n, d = _road_frame(ln, t)
    side = 1.0 if float(np.dot(n, np.asarray(c.coords[0]) - p)) > 0 else -1.0
    q = shapely.shortest_line(g, Point(p))
    e = np.asarray(q.coords[0])
    T = p + n * side * _garden_edge(ln, t, side, w, S.get("pavement"))
    base = e + (T - e) * 0.55 + d * r.choice((-1.0, 1.0)) * r.uniform(2.5, 4.5)
    half = 3.0
    a, b = base - d * half, base + d * half
    for x, y in (a, b):
        if (not CB.buffer(-1.0).contains(Point(x, y)) or roads.in_lane(x, y, 0.3)
                or any(poly.distance(Point(x, y)) < 0.4 for i, poly in B if i != bid)): return
    za, zb = ground(*a), ground(*b)
    for f in np.linspace(0, 1, 7):                     # wire clear of sheds and houses
        x, y = a + (b - a) * f
        if any(poly.distance(Point(x, y)) < 0.2 for i, poly in B): return
    for pt in (a, b):
        x, y = pt
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz - 0.03), (x, y, gz + LINE_POST_H)], 0.022, 5)
    wa, wb = za + LINE_POST_H, zb + LINE_POST_H
    mid = ((a + b) / 2, (wa + wb) / 2 - LINE_SAG)
    m.tube("metal_dark", [(a[0], a[1], wa), (mid[0][0], mid[0][1], mid[1]), (b[0], b[1], wb)], 0.006, 4)
    for f in r.sample((0.2, 0.38, 0.55, 0.72, 0.88), k=r.choice((2, 3, 3))):
        x, y = a + (b - a) * f
        zz = wa + (wb - wa) * f - LINE_SAG * 4 * f * (1 - f)
        h = r.uniform(0.75, 0.95); wd = 0.75
        m.quad("fabric", (x - d[0] * wd / 2, y - d[1] * wd / 2, zz),
               (x + d[0] * wd / 2, y + d[1] * wd / 2, zz),
               (x + d[0] * wd / 2, y + d[1] * wd / 2, zz - h),
               (x - d[0] * wd / 2, y - d[1] * wd / 2, zz - h), r.choice(LAUNDRY))


def _stains(m, bid, g, R, S, CB):
    """Dark oil stain on the yard in front of a garage."""
    best = None
    for ln, w, nm in R:
        dd = g.distance(ln)
        if best is None or dd < best[1]: best = (ln, w, dd)
    ln, w, dd = best
    c = g.centroid
    t = ln.project(c)
    p, n, d = _road_frame(ln, t)
    side = 1.0 if float(np.dot(n, np.asarray(c.coords[0]) - p)) > 0 else -1.0
    v = n * side
    ray = LineString([np.asarray(c.coords[0]), np.asarray(c.coords[0]) + v * 30])
    hit = ray.intersection(g)                          # how deep the garage runs towards the road
    out = (hit.coords[0] if hit.geom_type == "LineString" else
           hit.coords[-1] if not hit.is_empty else np.asarray(c.coords[0]))
    s = math.hypot(out[0] - c.x, out[1] - c.y) + 1.4   # stain centre clear of the garage wall
    cx, cy = np.asarray(c.coords[0]) + v * s
    if not CB.buffer(-0.5).contains(Point(cx, cy)) or roads.in_lane(cx, cy, 0.2): return
    pave = S.get("pavement")
    if pave is not None and pave.contains(Point(cx, cy)): return
    ring = [(cx + d[0] * 1.05 * math.cos(a) - n[0] * 0.7 * math.sin(a),
             cy + d[1] * 1.05 * math.cos(a) - n[1] * 0.7 * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + 0.105, color="#57503f")


def build(cell, m, lod):
    if lod > 0: return
    CB, B, R, S, trees, poles = _cells_data(cell)
    named = [(ln, w) for ln, w, nm in R if nm] or R
    for b in D.in_cell("buildings", cell):
        kind = b.get("kind")
        if kind in ("apartments", "commercial", "retail", "office", "roof", "carport", "canopy"): continue
        g = Polygon(b["ring"]).buffer(0)
        if g.is_empty or g.area < 8: continue
        if kind in ("garage", "garages"):
            _stains(m, b["id"], g, R, S, CB)
            continue
        ln, w = min(named, key=lambda r: g.distance(r[0]))
        if g.distance(ln) > 16: continue
        r = rng(b["id"], "detail")
        if r.random() < 0.55:
            _fence(m, b["id"], g, ln, w, CB, B, S, trees, poles)
        _path(m, b["id"], g, ln, w, CB, B, S)
        if r.random() < 0.35:
            _clothesline(m, b["id"], g, ln, w, CB, B, S)


def place(cell):
    """Benches on the pavement of Урвишка крепост; a picnic table by the orchard path."""
    CB, B, R, S, trees, poles = _cells_data(cell)
    r = rng(CELL, "place")
    named = [(ln, w) for ln, w, nm in R if nm in ("Урвишка крепост", "Васил Пешев")]
    pave = S.get("pavement")
    if pave is not None and named:
        geoms = [pave] if pave.geom_type == "Polygon" else list(pave.geoms)
        geoms = sorted((q for q in geoms if q.area > 50), key=lambda q: -q.area)
        for q in geoms[:3]:
            ln, w = min(named, key=lambda L: q.distance(L[0]))
            sl = shapely.shortest_line(q, ln)
            p0 = np.asarray(sl.coords[0]); p1 = np.asarray(sl.coords[1])   # pavement pt, road pt
            v = p1 - p0; L = math.hypot(*v)
            if L < 1: continue
            x, y = p0 - v / L * 0.9                     # 0.9 m off the pavement's road edge, into it
            pt = Point(x, y)
            if not q.contains(pt) or roads.in_lane(x, y, 0.3): continue
            if any(poly.distance(pt) < 0.3 for i, poly in B): continue
            rot = math.degrees(math.atan2(p1[1] - y, p1[0] - x))   # +x (the seat front) faces the road
            name = "furniture/bench" if r.random() < 0.6 else "furniture/bench_iron"
            yield name, x, y, ground(x, y) + 0.13, rot, r.uniform(0.95, 1.08)
    pu = S.get("path_unpaved")
    if pu is not None and not pu.is_empty:
        c = pu.centroid
        x, y = c.x, c.y
        if CB.buffer(-1.0).contains(Point(x, y)) and not roads.in_lane(x, y, 0.4) \
                and not any(poly.distance(Point(x, y)) < 0.5 for i, poly in B):
            yield "furniture/picnic_table", x, y, ground(x, y) + 0.06, r.uniform(0, 180), 1.0