"""c00_10: the villa quarter between Маестро Кънев, Крушовски връх, Брезов рид and Д-р Христо Татарчев.

One-storey and two-storey houses of the 1920s-1980s in deep gardens with fruit trees, rows of
garages and sheds behind. The generic modules leave the gardens empty, so this module adds what
people actually made there: worn dirt paths from the pavement gate to the front door (with a gate
where the auto fence runs), gravel drives to the garages, clothes lines in the side yards, shrubs
by the path and a few cars parked in the yards instead of on the street.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, kit, rng, surfaces
from ks import roads as R
from ks.build import mod as _bmod
B = _bmod("ground.barriers")     # the shared fence builders, so front fences look like the auto garden ones

UTIL = ("garage", "garages", "shed")
SOIL_TINT = "#c4b294"          # worn earth of a thousand feet, lighter than fresh soil
GRAVEL_TINT = "#c6c2b8"
CLOTH = ["#c8d0d8", "#d8cfc0", "#b8c4b0", "#cbb8a8", "#a8b8c8", "#d6cec0", "#b0a898", "#c4b0b0"]


def _ctx(cell):
    bx = D.cells[cell]["bounds"]
    near = SBox(*bx).buffer(30)
    roads = []
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2: continue
        g = LineString([p[:2] for p in pts])
        if g.intersects(near): roads.append((g, r))
    houses, utils = [], []
    for b in D.buildings:
        if b["cell"] != cell: continue
        (utils if b["kind"] in UTIL else houses).append(b)
    sf = surfaces(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])]
    return bx, roads, houses, utils, sf, trees


def _nearest_roads(poly, roads, k=1):
    """the k nearest road lines to a polygon"""
    out = []
    for g, r in roads:
        q = nearest_points(poly, g)[1]
        out.append((poly.distance(g), q, g, r))
    out.sort(key=lambda t: t[0])
    return out[:k]


def _bezier(a, m, b, n=9):
    """quadratic bezier samples"""
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * m[0] + t ** 2 * b[0]
        y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * m[1] + t ** 2 * b[1]
        out.append((x, y))
    return out


def _ribbon(pts, w):
    """polygon strip of width w along a polyline"""
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        nrm = np.array([-d[1], d[0]])
        left.append((p[0] + nrm[0] * w / 2, p[1] + nrm[1] * w / 2))
        right.append((p[0] - nrm[0] * w / 2, p[1] - nrm[1] * w / 2))
    return Polygon(left + right[::-1])


def _clip(g, bx, pad=1.5):
    c = g.intersection(SBox(*bx).buffer(pad))
    return c if not c.is_empty else None


def _push_out(q, v, off, pav):
    """point off metres from the road line, pushed toward the plot until it is past the pavement
    (the pavement stands higher than the plot, a path started inside it stays hidden)"""
    x, y = q.x + v[0] * off, q.y + v[1] * off
    n = 0
    while pav is not None and n < 14 and pav.contains(Point(x, y)):
        x += v[0] * .4; y += v[1] * .4; n += 1
    return (x, y), n


def _front_fence(m, f, perp, ring, r, lod, bx, bld, lane):
    """A low fence across a garden frontage that touches only grass: with no yard polygon there
    the shared barrier module builds nothing, so these strips stay empty. Gate gap in the middle
    where the path meets the street. Pieces stop at the traffic lane (with room for the hedge
    body) and at buildings."""
    if B is None: return
    f = np.asarray(f, float); p = np.asarray(perp, float)
    lane = lane.buffer(.7)
    if lane.contains(Point(f[0], f[1])): return
    s = (np.asarray(ring, float) - f) @ p
    lo, hi = s.min() - .3, s.max() + .3
    kind = r.choices(("hedge", "bars", "picket"), (45, 30, 25))[0]
    h = {"hedge": r.uniform(1.0, 1.25), "bars": r.uniform(1.5, 1.7), "picket": r.uniform(1.3, 1.5)}[kind]
    x0, y0, x1, y1 = bx

    def emit(run):
        if len(run) < 2: return
        P = np.asarray(run); z = B._gz(P)
        if lod:                                           # far away: one flat strip, no posts or leaves
            B._faces(m, "flat", P, z, 0, h, {"hedge": "#4a6b33", "bars": "#84898e", "picket": "#8fae94"}[kind])
        elif kind == "hedge":
            B._hedge(m, P, z, h, lod, r)
        elif kind == "bars":
            B._bar_fence(m, P, z, h, lod, r)
        else:
            B._picket_fence(m, P, z, h, lod, r, palisade=r.random() < .5)

    step = .8 if not lod else 2.5
    for a, b in ((-1.0, hi), (lo, -1.0)):                   # gate gap +-1.0 m at the path (s = 0)
        if b - a < .5: continue
        run = []
        for t in np.linspace(a, b, max(2, int((b - a) / step)) + 1):
            x, y = f + t * p
            if (not (x0 + .3 < x < x1 - .3 and y0 + .3 < y < y1 - .3)
                    or bld.contains(Point(x, y)) or lane.contains(Point(x, y))):
                emit(run); run = []; continue
            run.append((x, y))
        emit(run)
    if not lod: _gate(m, (f[0], f[1]), (p[0], p[1]), r, lod)


def _path(cell, b, bx, roads, clip):
    """worn dirt path: pavement edge -> front door of the house"""
    poly = Polygon(b["ring"])
    d, q, g, r = _nearest_roads(poly, roads)[0]
    if d > 40: return None
    cx, cy = poly.centroid.x, poly.centroid.y
    v = np.array([cx - q.x, cy - q.y])
    if np.hypot(*v) < 1e-6: return None
    v = v / np.hypot(*v)
    off = (r.get("width") or 6.0) / 2 + 1.0
    A = (q.x + v[0] * off, q.y + v[1] * off)
    e = nearest_points(Point(A), poly)[1]
    B = (e.x + (e.x - poly.centroid.x) * .01, e.y + (e.y - poly.centroid.y) * .01)
    if math.dist(A, B) < 2.5: return None
    perp = np.array([-v[1], v[0]])
    rr = rng(b["id"], "path")
    j = rr.uniform(-1.3, 1.3) * min(1.0, math.dist(A, B) / 12)
    M = ((A[0] + B[0]) / 2 + perp[0] * j, (A[1] + B[1]) / 2 + perp[1] * j)
    pts = _bezier(A, M, B)
    g2 = clip(_ribbon(pts, 1.15 + rr.uniform(-.1, .15)), bx)
    return g2, pts


def _gate(m, p, dirv, r, lod):
    """gate posts and leaves where a path crosses the garden fence"""
    x, y = p
    z = ground(x, y)
    ang = math.degrees(math.atan2(dirv[1], dirv[0]))
    hw = 1.05                                     # half gate width
    for s in (-1, 1):
        px, py = x + s * hw * dirv[0], y + s * hw * dirv[1]
        pz = ground(px, py)
        m.box("concrete", (px, py, pz + .8), (.12, .12, 1.7), ang, "#b3aea5")
    if lod: return
    kind = r.choices(("wood", "metal", "open"), (45, 35, 20))[0]
    if kind == "open":
        for s in (-1, 1):
            px, py = x + s * hw * dirv[0], y + s * hw * dirv[1]
            m.box("concrete", (px, py, ground(px, py) + .85), (.1, .1, 1.75), ang, "#aaa69d")
        return
    col = "#7a5c40" if kind == "wood" else "#84898e"
    for s in (-1, 1):                             # two leaves, each hinged at a post
        h0 = (x + s * hw * dirv[0], y + s * hw * dirv[1])
        h1 = (h0[0] - s * hw * dirv[0] * .92, h0[1] - s * hw * dirv[1] * .92)
        if kind == "metal":
            for hz in (.35, .8, 1.25):
                m.tube("metal_dark", [(h0[0], h0[1], z + hz), (h1[0], h1[1], z + hz)], .016, 4, col)
            for t in (.15, .45, .75):
                px, py = h0[0] + (h1[0] - h0[0]) * t, h0[1] + (h1[1] - h0[1]) * t
                m.tube("metal_dark", [(px, py, z + .2), (px, py, z + 1.35)], .014, 4, col)
        else:
            m.quad("wood", (h0[0], h0[1], z + .15), (h1[0], h1[1], z + .15), (h1[0], h1[1], z + 1.45), (h0[0], h0[1], z + 1.45), col)
            for hz in (.5, 1.0):
                m.tube("wood", [(h0[0], h0[1], z + hz), (h1[0], h1[1], z + hz)], .03, 4, "#6e5238")


def _clothesline(m, p, dirv, r, trees, sf, bld, lane, bx):
    """two posts, a sagging wire and a few cloths in a side yard"""
    x, y = p
    if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): return False
    for s in (0, -1, 1):                                   # centre and both posts clear of cars and walls
        px, py = x + s * 2.6 * dirv[0], y + s * 2.6 * dirv[1]
        if lane.contains(Point(px, py)) or bld.contains(Point(px, py)): return False
        if any(math.hypot(px - t[0], py - t[1]) < 2.2 for t in trees): return False
    g = sf.get("grass"); yd = sf.get("yard")
    gg = shapely.union_all([q for q in (g, yd) if q is not None and not q.is_empty]) if (g is not None or yd is not None) else None
    if gg is not None and not gg.contains(Point(x, y)): return False
    z = ground(x, y)
    a = math.degrees(math.atan2(dirv[1], dirv[0]))
    L = 2.6
    for s in (-1, 1):
        px, py = x + s * L * dirv[0], y + s * L * dirv[1]
        pz = ground(px, py)
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.0)], .035, 6, "#8a8f94")
    z0 = z + 1.95
    m.tube("metal_dark", [(x - L * dirv[0], y - L * dirv[1], z0), (x, y, z0 - .12), (x + L * dirv[0], y + L * dirv[1], z0)], .006, 4, "#5f6468")
    n = r.randint(3, 5)
    for k in range(n):
        t = (k + .5) / n + r.uniform(-.06, .06)
        cx = x + (t - .5) * 2 * L * dirv[0]; cy = y + (t - .5) * 2 * L * dirv[1]
        cz = z0 - .12 * (1 - abs(2 * t - 1) ** 2) - .02
        w = r.uniform(.5, .9); h = r.uniform(.55, .95)
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - w / 2 * dirv[1], cy + w / 2 * dirv[0], cz), (cx + w / 2 * dirv[1], cy - w / 2 * dirv[0], cz),
               (cx + w / 2 * dirv[1], cy - w / 2 * dirv[0], cz - h), (cx - w / 2 * dirv[1], cy + w / 2 * dirv[0], cz - h), col)
    return True


def build(cell, m, lod):
    bx, roads, houses, utils, sf, trees = _ctx(cell)
    clip = lambda g, b: _clip(g, bx)
    lane = shapely.union_all([LineString([p[:2] for p in r["pts"]]).buffer(r.get("width", 6) / 2 - .1, cap_style=2)
                              for g, r in roads if r["kind"] in R.DRIVE])
    bld = shapely.union_all([Polygon(b["ring"]).buffer(.3) for b in D.buildings if b["cell"] == cell and Polygon(b["ring"]).intersects(SBox(*bx).buffer(5))] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)
    pav = sf.get("pavement")
    ypolys = [q for q in shapely.get_parts(sf["yard"]) if q.geom_type == "Polygon" and q.area >= 60] if sf.get("yard") is not None else []
    yb = [p for q in ypolys for p in shapely.get_parts(q.boundary) if p.geom_type == "LineString"]
    ybound = shapely.union_all(yb) if yb else None
    if pav is not None: shapely.prepare(pav)

    for b in houses + utils:
        r = rng(b["id"], "cell")
        poly = Polygon(b["ring"])
        is_util = b["kind"] in UTIL
        d, q, g, rd = _nearest_roads(poly, roads)[0]
        if d > 34: continue
        cx, cy = poly.centroid.x, poly.centroid.y
        v = np.array([cx - q.x, cy - q.y])
        if np.hypot(*v) < 1e-6: continue
        v = v / np.hypot(*v)
        off = (rd.get("width") or 6.0) / 2 + (.9 if is_util else 1.0)
        A, moved = _push_out(q, v, off, pav)
        e = nearest_points(Point(A), poly)[1]
        B = (e.x, e.y)
        if math.dist(A, B) < 2.0: continue
        perp = np.array([-v[1], v[0]])
        if is_util:
            pts = [A, ((A[0] + B[0]) / 2 + perp[0] * r.uniform(-.8, .8), (A[1] + B[1]) / 2 + perp[1] * r.uniform(-.8, .8)), B]
            gg = clip(_ribbon(pts, 2.6), bx)
            if gg is not None: m.drape("gravel", gg, .09, 2.0 if not lod else 8.0, GRAVEL_TINT)
            continue
        # house: worn path, sometimes bent
        j = r.uniform(-1.3, 1.3) * min(1.0, math.dist(A, B) / 12)
        M = ((A[0] + B[0]) / 2 + perp[0] * j, (A[1] + B[1]) / 2 + perp[1] * j)
        pts = _bezier(A, M, B)
        gg = clip(_ribbon(pts, 1.15 + r.uniform(-.1, .15)), bx)
        if gg is None: continue
        m.drape("soil", gg, .09, 2.0 if not lod else 8.0, SOIL_TINT)
        # garden frontage on grass only: no yard polygon, so the shared fences build nothing here
        if moved and all(Point(A).distance(y) > 4 for y in ypolys):
            _front_fence(m, A, (-v[1], v[0]), b["ring"], r, lod, bx, bld, lane)
        # gate where the path crosses the auto garden fence (fence runs along yard edges near the pavement)
        if ybound is not None and not lod:
            hit = LineString(pts).intersection(ybound)
            for p2 in shapely.get_parts(hit):
                if p2.geom_type != "Point": continue
                if pav is not None and pav.distance(p2) > 1.6: continue
                t = LineString(pts).project(p2)
                a2 = LineString(pts).interpolate(max(0, t - .3)); b2 = LineString(pts).interpolate(min(LineString(pts).length, t + .3))
                dv = np.array([b2.x - a2.x, b2.y - a2.y]); dv = dv / (np.hypot(*dv) or 1)
                _gate(m, (p2.x, p2.y), (-dv[1], dv[0]), r, lod)     # the gate leaf lies across the path, along the fence
        # clothes line in a side yard, either side
        if r.random() < .6:
            w = max(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1])
            for s in (1, -1):
                px, py = cx + perp[0] * (w / 2 + 3.2) * s, cy + perp[1] * (w / 2 + 3.2) * s
                if _clothesline(m, (px, py), v, r, trees, sf, bld, lane, bx): break


CAR_MIX = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "tucson", "vaz", "minivan"]


def place(cell):
    """a few cars parked in the yards and drives, where the street has no room"""
    bx, roads, houses, utils, sf, trees = _ctx(cell)
    lane = shapely.union_all([LineString([p[:2] for p in r["pts"]]).buffer(r.get("width", 6) / 2 - .1, cap_style=2)
                              for g, r in roads if r["kind"] in R.DRIVE])
    bld = shapely.union_all([Polygon(b["ring"]).buffer(.5) for b in D.buildings if Polygon(b["ring"]).intersects(SBox(*bx).buffer(5))] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)

    def free(x, y):
        if not (bx[0] + 2 < x < bx[2] - 2 and bx[1] + 2 < y < bx[3] - 2): return False
        if lane.contains(Point(x, y)) or bld.contains(Point(x, y)) or R.in_lane(x, y, .3): return False
        return not any(math.hypot(x - t[0], y - t[1]) < 2.6 for t in trees)

    out = []
    for b in utils + houses:
        if len(out) >= 12: break
        r = rng(b["id"], "park")
        if r.random() > (.75 if b["kind"] in UTIL else .3): continue
        poly = Polygon(b["ring"])
        d, q, g, rd = _nearest_roads(poly, roads)[0]
        if d > 30: continue
        cx, cy = poly.centroid.x, poly.centroid.y
        v = np.array([cx - q.x, cy - q.y]); v = v / (np.hypot(*v) or 1)
        perp = np.array([-v[1], v[0]])
        e = nearest_points(Point((q.x + v[0] * 4, q.y + v[1] * 4)), poly)[1]
        w = max(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1])
        for s in (1, -1):
            x, y = e.x + perp[0] * (2.1 if b["kind"] in UTIL else w / 2 + 1.6) * s + v[0] * 1.2, e.y + perp[1] * (2.1 if b["kind"] in UTIL else w / 2 + 1.6) * s + v[1] * 1.2
            if free(x, y):
                out.append(("vehicles/" + CAR_MIX[r.randint(0, len(CAR_MIX) - 1)], x, y, ground(x, y) + .02,
                            math.degrees(math.atan2(v[1], v[0])) + r.uniform(-6, 6), 1.0))
                break
    for o in out: yield o