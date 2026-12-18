"""c00_11: the Ovcha kupel north-east edge - market strip, the бл.605 yard, the fountain court of
w174921803, the old village of Крушовски връх and the little pitch by Кукуряк.

The generic ground leaves four things empty, so this module fills them:
  * the courtyard inside the L of w174921803 gets a proper paved plaza (the fountain and its six
    benches stand on bare yard there), with a few concrete planters at its corners;
  * the village gets worn gravel desire paths from every front door to the village street and
    between the houses, clothes lines in the side yards;
  * the little pitch gets its pipe fence with a gate on the east;
  * a bin or two and an extra bench or two in the court, where people actually drop something.
Colours stay muted: sun-faded slab, worn gravel, galvanised steel.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

SLAB_TINT = "#c9c4b9"                    # plaza slabs, a shade warmer than the pavement
GRAVEL_TINT = "#c3bcae"                  # worn earth and gravel of a thousand feet
PLANTER = "#b3aea4"
HEDGE, HEDGE_TOP = "#41603a", "#4d7038"
FENCE = "#82878c"
CLOTH = ["#c8d0d8", "#d8cfc0", "#b8c4b0", "#cbb8a8", "#a8b8c8", "#d6cec0"]
VILLAGE = (-1672, 595, -1596, 648)       # the Крушовски връх house cluster
VILLAGE_ROAD = "w291583706"


def _ctx(cell):
    bx = D.cells[cell]["bounds"]
    near = SBox(*bx).buffer(30)
    roads = []
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2: continue
        g = LineString([p[:2] for p in pts])
        if g.intersects(near): roads.append((g, r))
    # the same lane union the checker uses
    lane = shapely.union_all([g.buffer(r["width"] / 2 - .1, cap_style=2) for g, r in roads
                              if r["kind"] in R.DRIVE and not r.get("tunnel") and not r.get("bridge")] or [Point(1e7, 1e7)])
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                             if Polygon(b["ring"]).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)
    return bx, roads, lane, bld, surfaces(cell)


def _free(p, lane, bld, m_lane=.25, m_bld=.5):
    """clear of the traffic lanes (with a margin) and of buildings"""
    q = p if isinstance(p, Point) else Point(p)
    return not lane.buffer(m_lane).contains(q) and not bld.buffer(m_bld).contains(q)


def _parts(g, min_area=12):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area >= min_area]


def _bezier(a, m, b, n=9):
    return [((1 - t / n) ** 2 * a[0] + 2 * (1 - t / n) * (t / n) * m[0] + (t / n) ** 2 * b[0],
             (1 - t / n) ** 2 * a[1] + 2 * (1 - t / n) * (t / n) * m[1] + (t / n) ** 2 * b[1]) for t in range(n + 1)]


def _ribbon(pts, w):
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        left.append((p[0] - d[1] * w / 2, p[1] + d[0] * w / 2)); right.append((p[0] + d[1] * w / 2, p[1] - d[0] * w / 2))
    return Polygon(left + right[::-1])


def _fountain(cell):
    for p in D.points.get("fountain", []):
        if D.cells[cell]["bounds"][0] - 5 < p["x"] < D.cells[cell]["bounds"][2] + 5:
            return Point(p["x"], p["y"])
    return Point(-1629.7, 720.5)


# ------------------------------------------------------------------ the fountain court of w174921803
def _court(sf, bx, cell, bld):
    """open ground inside the L of w174921803, minus road and steps: the plaza pieces.
    Only the pieces with an unobstructed view of the fountain belong to the court - the L's
    bounding box also holes the apron on the far side of its diagonal arm."""
    poly = Polygon(D.by_id["w174921803"]["ring"])
    g = SBox(*poly.bounds).difference(poly)
    for k, b in (("carriageway", 1.0), ("building", .4), ("steps", .2), ("path_paved", .1)):
        if sf.get(k) is not None: g = g.difference(sf[k].buffer(b))
    g = g.intersection(SBox(*bx))
    f = _fountain(cell)
    out = []
    for q in _parts(g, 20):
        if q.distance(f) >= 40: continue
        if bld.intersects(LineString([f, q.representative_point()])): continue
        out.append(q)
    return out


def _planter(m, x, y, r):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .27), (.95, .95, .5), r.uniform(-8, 8), PLANTER)
    rad = r.uniform(.42, .55)
    ringc = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    m.prism("hedge", ringc, z + .5, z + .5 + r.uniform(.3, .5), top_color=HEDGE_TOP, color=HEDGE)


# ------------------------------------------------------------------ the village
def _village(m, cell, lane, bld, sf, lod):
    rr = rng(cell, "village")
    grass = sf.get("grass")
    if grass is None: return
    box = SBox(*VILLAGE)
    houses = [b for b in D.buildings if b["cell"] == cell and b["kind"] in ("house", "yes", "garage")
              and Polygon(b["ring"]).intersects(box)
              and -1660 < np.mean([p[0] for p in b["ring"]]) < -1596 and 596 < np.mean([p[1] for p in b["ring"]]) < 646]
    vr = vrw = None
    for g, r in _ctx(cell)[1]:
        if r["id"] == VILLAGE_ROAD: vr, vrw = g, r["width"]; break
    if vr is None:                                   # fall back: any road through the cluster
        for g, r in _ctx(cell)[1]:
            if r["kind"] in R.DRIVE and g.intersects(box): vr, vrw = g, r["width"]; break
    if vr is None: return
    open_g = grass.difference(bld.buffer(.3)).difference(lane.buffer(.3)).intersection(box.buffer(6))
    shapely.prepare(open_g)

    # ---- desire paths: every front door to the street
    for b in houses:
        poly = Polygon(b["ring"])
        cx, cy = poly.centroid.x, poly.centroid.y
        q = vr.interpolate(vr.project(Point(cx, cy)))
        if q.distance(poly) > 22: continue
        v = np.array([cx - q.x, cy - q.y]); v = v / (np.hypot(*v) or 1)
        A = (q.x + v[0] * (vrw / 2 + .4), q.y + v[1] * (vrw / 2 + .4))
        e = nearest_points(Point(A), poly)[1]
        if math.dist(A, (e.x, e.y)) < 3: continue
        perp = np.array([-v[1], v[0]]); j = rr.uniform(-1.2, 1.2) * min(1, math.dist(A, (e.x, e.y)) / 12)
        M = ((A[0] + e.x) / 2 + perp[0] * j, (A[1] + e.y) / 2 + perp[1] * j)
        g = _ribbon(_bezier(A, M, (e.x, e.y)), rr.uniform(1.0, 1.3)).intersection(open_g)
        if not g.is_empty:
            for q2 in _parts(g, 3): m.drape("gravel", q2, .09, 2.0 if not lod else 8.0, GRAVEL_TINT)
    # links between nearby houses where the straight line stays on open ground
    links = 0
    cs = [Polygon(b["ring"]).centroid for b in houses]
    for i in range(len(cs)):
        for k in range(i + 1, len(cs)):
            if links >= 3: break
            a, b2 = cs[i], cs[k]
            if math.dist((a.x, a.y), (b2.x, b2.y)) > 17: continue
            pts = [(a.x, a.y), ((a.x + b2.x) / 2, (a.y + b2.y) / 2), (b2.x, b2.y)]
            ln = LineString(pts)
            if sum(open_g.contains(p) for p in ln.interpolate(np.linspace(.15, .85, 9))) < 7: continue
            g = _ribbon(pts, 1.0).intersection(open_g)
            if not g.is_empty and g.area >= 3:
                for q2 in _parts(g, 3): m.drape("gravel", q2, .09, 2.0 if not lod else 8.0, GRAVEL_TINT)
                links += 1

    # ---- clothes lines in the side yards
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if box.buffer(12).contains(Point(p["x"], p["y"]))]
    cands = []
    x0, y0, x1, y1 = VILLAGE
    for gx in np.arange(x0 + 4, x1 - 4, 5.0):
        for gy in np.arange(y0 + 4, y1 - 4, 5.0):
            if len(cands) >= 3: break
            p = (gx + rr.uniform(-1.5, 1.5), gy + rr.uniform(-1.5, 1.5))
            if not open_g.contains(Point(p)) or Point(p).distance(open_g.boundary) < 2.2: continue
            if any(math.hypot(p[0] - t[0], p[1] - t[1]) < 2.6 for t in trees): continue
            if any(math.hypot(p[0] - c[0], p[1] - c[1]) < 8 for c in cands): continue
            ang = rr.choice((0.0, 90.0)) + rr.uniform(-12, 12)
            d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
            if not all(_free((p[0] + s * 2.9 * d[0], p[1] + s * 2.9 * d[1]), lane, bld, .4, 1.0) for s in (-1, 1)): continue
            if not all(open_g.contains(Point(p[0] + s * 2.9 * d[0], p[1] + s * 2.9 * d[1])) for s in (-1, 1)): continue
            cands.append(p)
    for p in cands:
        _clothesline(m, p, rr, lod)


def _clothesline(m, p, rr, lod):
    x, y = p
    ang = rr.choice((0.0, 90.0)) + rr.uniform(-12, 12)
    d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    L = 2.7
    for s in (-1, 1):
        px, py = x + s * L * d[0], y + s * L * d[1]
        pz = ground(px, py)
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.0)], .035, 5, "#8a8f94")
    z = ground(x, y)
    z0 = z + 1.92
    m.tube("metal_dark", [(x - L * d[0], y - L * d[1], z0), (x, y, z0 - .13), (x + L * d[0], y + L * d[1], z0)], .006, 4, "#5f6468")
    if lod: return
    n = rr.randint(3, 5)
    for k in range(n):
        t = (k + .5) / n + rr.uniform(-.05, .05)
        cx = x + (t - .5) * 2 * L * d[0]; cy = y + (t - .5) * 2 * L * d[1]
        cz = z0 - .13 * (1 - abs(2 * t - 1) ** 2) - .02
        w = rr.uniform(.5, .85); h = rr.uniform(.55, .9)
        col = rr.choice(CLOTH)
        m.quad("fabric", (cx - w / 2 * d[1], cy + w / 2 * d[0], cz), (cx + w / 2 * d[1], cy - w / 2 * d[0], cz),
               (cx + w / 2 * d[1], cy - w / 2 * d[0], cz - h), (cx - w / 2 * d[1], cy + w / 2 * d[0], cz - h), col)


# ------------------------------------------------------------------ the pitch fence
def _pitch_fence(m, sf, lane, bld, lod):
    pitch = sf.get("pitch")
    if pitch is None or pitch.is_empty: return
    ring = list(pitch.buffer(1.0).exterior.coords)[:-1]
    if len(ring) < 4: return
    ex = max(p[0] for p in ring)
    ys = [p[1] for p in ring if p[0] > ex - 3]
    gy = sum(ys) / len(ys)
    gate = lambda p: abs(p[0] - ex) < .5 and abs(p[1] - gy) < 1.8
    # walk the ring, posts every ~2.8 m, none in the gate gap
    seq = [ring[0]]
    for i in range(1, len(ring) + 1):
        a = np.array(ring[i - 1]); b = np.array(ring[i % len(ring)])
        seg = float(np.hypot(*(b - a)))
        if seg < 1e-6: continue
        for t in np.linspace(0, 1, max(1, int(round(seg / 2.8))) + 1)[1:]:
            p = tuple(a + (b - a) * t)
            if gate(p): continue
            if seq and math.dist(seq[-1], p) < .5: continue
            seq.append(p)
    if lod: return
    for p in seq:
        if not _free(p, lane, bld, .3, .4): continue
        z = ground(*p)
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + 1.15)], .045, 6, FENCE)
    # two rails following the posts, broken at the gate (the walk already ends on seq[0],
    # so the ring closes by itself - never append a point that is already there)
    runs, cur = [], []
    for i, p in enumerate(seq + [seq[0]]):
        if gate(p):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1 and not runs: runs.append(cur)
    for h in (.55, 1.02):
        for run in runs:
            pts = [run[0]]
            for a in run[1:]:
                if math.dist(pts[-1], a) > .05: pts.append(a)
            if len(pts) > 1:
                m.tube("metal_dark", [(a[0], a[1], ground(*a) + h) for a in pts], .022, 5, FENCE)


# ------------------------------------------------------------------ module entry
def build(cell, m, lod):
    bx, roads, lane, bld, sf = _ctx(cell)
    rr = rng(cell, "cell")

    # 1. the paved court inside the L of w174921803
    court = _court(sf, bx, cell, bld)
    for q in court:
        m.drape("paving_slab", q, .13, 3.5 if not lod else 12.0, SLAB_TINT)
    if not lod:
        # planters at the court corners, away from the six benches and the fountain
        benches = [Point(p["x"], p["y"]) for p in D.points.get("bench", [])]
        f = _fountain(cell)
        cands = []
        for q in sorted(court, key=lambda q: -q.area):
            cs = list(q.exterior.coords)[:-1]
            xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
            for i in range(0, len(xs) - 1, 3):
                p = Point(.78 * (xs[i] + xs[i + 1]) / 2 + .22 * q.centroid.x,
                          .78 * (ys[i] + ys[i + 1]) / 2 + .22 * q.centroid.y)
                if not q.contains(p) or p.distance(q.boundary) < 1.3: continue
                if p.distance(f) < 4.5: continue
                if any(p.distance(b2) < 2.6 for b2 in benches): continue
                if not _free(p, lane, bld, .4, .8): continue
                if any(math.hypot(p.x - c.x, p.y - c.y) < 7 for c in cands): continue
                cands.append(p)
            if len(cands) >= 4: break
        for p in cands[:4]:
            _planter(m, p.x, p.y, rr)

    # 2. the village: desire paths and clothes lines
    _village(m, cell, lane, bld, sf, lod)

    # 3. the little pitch fence
    _pitch_fence(m, sf, lane, bld, lod)


def place(cell):
    """a bin or two and an extra bench or two in the fountain court - the point data leaves it bare"""
    bx, roads, lane, bld, sf = _ctx(cell)
    court = shapely.union_all(_court(sf, bx, cell, bld))
    benches = [Point(p["x"], p["y"]) for p in D.points.get("bench", [])]
    f = _fountain(cell)
    rr = rng(cell, "court")
    out = []

    def inner(q, step, k=.38):
        """edge midpoints pulled k of the way to the centroid - the midpoints themselves
        sit exactly on the boundary, so q.contains would reject every one of them"""
        cs = list(q.exterior.coords)[:-1]
        cx, cy = q.centroid.x, q.centroid.y
        for i in range(0, len(cs), step):
            a, b = cs[i], cs[(i + 1) % len(cs)]
            yield Point((1 - k) * (a[0] + b[0]) / 2 + k * cx, (1 - k) * (a[1] + b[1]) / 2 + k * cy)

    def scan(step, min_d, need, taken):
        hits = []
        for q in _parts(court, 20):
            for p in inner(q, step):
                if not q.contains(p) or p.distance(q.boundary) < 1.5: continue
                if p.distance(f) < min_d or any(p.distance(b2) < 3.0 for b2 in benches): continue
                if lane.contains(p) or bld.contains(p): continue
                if any(math.hypot(p.x - s[0], p.y - s[1]) < need for s in taken + hits): continue
                hits.append((p.x, p.y))
                if len(hits) >= 3: return hits
        return hits

    spots = scan(2, 5.0, 6.0, [])
    for i, (x, y) in enumerate(spots):
        nm = ("bin_steel", "bin_stone", "bin_steel")[i % 3]
        out.append((f"furniture/{nm}", x, y, ground(x, y) + .13, rr.uniform(0, 360), 1.0))
    extra = []
    for q in _parts(court, 20):
        for p in inner(q, 2):
            if not q.contains(p) or p.distance(q.boundary) < 1.4: continue
            if p.distance(f) < 6.5 or any(p.distance(b2) < 3.4 for b2 in benches): continue
            if lane.contains(p) or bld.contains(p): continue
            if any(math.hypot(p.x - s[0], p.y - s[1]) < 2.5 for s in spots + extra): continue
            extra.append((p.x, p.y))
            if len(extra) >= 2: break
        if len(extra) >= 2: break
    for x, y in extra:
        rot = math.degrees(math.atan2(f.y - y, f.x - x))
        out.append(("furniture/bench_iron", x, y, ground(x, y) + .13, rot + rr.uniform(-6, 6), 1.0))
    for o in out: yield o