"""Road tools: everything about the drivable network. `from ks import roads`. See docs/ROADS.md.
Heights are road-surface heights; on normal roads they equal ground(x, y), on bridges and in underpasses they don't."""
import math, os, pickle, functools, collections
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union, substring
from shapely.strtree import STRtree
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway road".split())
RANK = {k: i for i, k in enumerate("service living_street residential road unclassified tertiary_link secondary_link primary_link trunk_link motorway_link busway tertiary secondary primary trunk motorway".split())}
BARRIER_H = {"barrier=fence": 1.5, "barrier=wall": 2.0, "barrier=retaining_wall": 1.2, "barrier=hedge": 1.1, "barrier=yes": 1.2, "barrier=guard_rail": .8, "barrier=city_wall": 3.0, "barrier=jersey_barrier": .9}
WALK = {"primary": 1.6, "secondary": 1.6, "tertiary": 1.5, "residential": 1.3, "unclassified": 1.2, "living_street": 1.2}      # raised walkway on a bridge, each side
KERB = .13                                              # kerb height: drivable
CUT_SIDE = .6                                           # free width between the lane edge and the wall of an underpass
CAR_W, CAR_TOP = .92, 1.75                               # half width and height of the space a car needs
CEIL = 4.55                                             # underpass: underside of the roof slab above the road
_r = lambda v: round(float(v), 2)
parts = lambda g, t="Polygon": [p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == t] if g is not None else []
def _d(): from . import data; return data

# ================================================================= the network
@functools.lru_cache(None)
def _net():
    p = _d().DATA + "roadnet.pkl"; return pickle.load(open(p, "rb")) if os.path.exists(p) else dict(prof={}, under={}, holes=[], roofs=[], junctions=[])
@functools.lru_cache(None)
def _index():
    """(drivable roads as (number, record), their lines, search tree)."""
    R = [(i, r) for i, r in enumerate(_d().D.roads) if r["kind"] in DRIVE and len(r["pts"]) > 1]; L = [LineString([p[:2] for p in r["pts"]]) for _, r in R]; return R, L, STRtree(L)
@functools.lru_cache(None)
def by_id(): return {r["id"]: r for r in _d().D.roads}
def drivable(): return [r for _, r in _index()[0]]
def line(r): return LineString([p[:2] for p in r["pts"]])
def kind(r):
    """'road', 'bridge', 'underpass' (at least a part has its own floor below the terrain) or 'passage' (at ground level, under a building)."""
    return "bridge" if r["bridge"] else "underpass" if r["id"] in _net()["under"] else "passage" if r["tunnel"] else "road"
def under_span(r):
    """(s0, s1): the part of an underpass road that lies below the terrain, metres along the road; None for other roads."""
    u = _net()["under"].get(r["id"]); return (u["s0"], u["s1"]) if u else None
def _resample(p, step):
    p = np.asarray([q[:2] for q in p], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(1, math.ceil(s[-1] / step)); t = np.unique(np.r_[np.linspace(0, s[-1], n + 1), s]); t = t[np.r_[True, np.diff(t) > .05]]; return t, np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])
def profile(r, step=2.0):
    """The road centre line as an array with rows (x, y, z, dx, dy, s): point, road-surface height, unit direction, metres from the start."""
    t, x, y = _resample(r["pts"], step); q = _net()["prof"].get(r["id"])
    if q is None: p = np.asarray([a[:2] for a in r["pts"]], float); q = (np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))], r["z"] if np.ndim(r["z"]) else [r["z"]] * len(p))
    dx, dy = (np.gradient(x), np.gradient(y)) if len(x) > 1 else (np.ones(1), np.zeros(1)); l = np.maximum(np.hypot(dx, dy), 1e-9); return np.column_stack([x, y, np.interp(t, q[0], q[1]), dx / l, dy / l, t])
def holes(): return [[[_r(a), _r(b)] for a, b in h] for h in _net()["holes"]]
def junctions(): return _net()["junctions"] or []

# ================================================================= lanes, junctions, stop lines
def lanes(r):
    """[(offset, direction)]: centre of every lane in metres to the LEFT of the road line; direction +1 = along the road, -1 = against it. Right-hand traffic."""
    t = r["tags"]; w = r["width"]; one = t.get("oneway") in ("yes", "1", "true") or t.get("junction") in ("roundabout", "circular") or r["kind"] in ("motorway", "motorway_link")
    try: n = int(float(str(t.get("lanes") or 0).split(";")[0]))
    except ValueError: n = 0
    n = n if n and 2.3 <= w / n <= 6.5 else max(1, int(w / 3.1)); n = n if one else max(2, n + n % 2) if w >= 4.6 else 1; lw = w / n
    if one: return [(w / 2 - lw * (k + .5), -1 if t.get("oneway") == "-1" else 1) for k in range(n)]
    return [(0.0, 1), (0.0, -1)] if n == 1 else [(w / 2 - lw * (k + .5), -1 if k < n / 2 else 1) for k in range(n)]
def lane_lines(r, step=2.0, trim=True):
    """[(points (x, y, z) in driving direction, direction)] for every lane; trim leaves the junctions out."""
    p = profile(r, step); s0, s1 = 0.0, p[-1, 5]
    if trim:
        for s, sg, c in _arm_index().get(r["id"], []):
            if sg > 0 and s < .5: s0 = max(s0, c)
            if sg < 0 and s > p[-1, 5] - .5: s1 = min(s1, p[-1, 5] - c)
        p = p[(p[:, 5] >= s0 - 1e-6) & (p[:, 5] <= s1 + 1e-6)]
    if len(p) < 2: return []
    return [(lambda q: (q if d > 0 else q[::-1], d))(np.column_stack([p[:, 0] - p[:, 4] * o, p[:, 1] + p[:, 3] * o, p[:, 2]])) for o, d in lanes(r)]
@functools.lru_cache(None)
def _arm_index():
    o = collections.defaultdict(list)
    for j in junctions():
        for a in j["arms"]: o[a["road"]].append((a["s"], a["sign"], a["clear"]))
    return o
def junction_polygon(j, R=5.0):
    """Area of a junction with rounded kerb corners: the strips of all arms until they have left each other."""
    c = (j["x"], j["y"]); S = [LineString([c, (c[0] + a["dir"][0] * (a["clear"] + 1), c[1] + a["dir"][1] * (a["clear"] + 1))]).buffer(a["width"] / 2, cap_style=2) for a in j["arms"]]; m = max(a["width"] for a in j["arms"]) / 2
    return unary_union(S + [Point(c).buffer(min(m, 3))]).union(_fillet(c, j["arms"], R))
def _fillet(c, arms, R):
    """Only the rounded corners between neighbouring arms."""
    L = [LineString([c, (c[0] + a["dir"][0] * 34, c[1] + a["dir"][1] * 34)]).buffer(a["width"] / 2, cap_style=2, join_style=2) for a in arms]; R = min(R, 2.5) if sum(a["kind"] == "service" for a in arms) and not all(a["kind"] != "service" for a in arms) else R; u = unary_union(L); return u.buffer(R, quad_segs=6).buffer(-R, quad_segs=6).difference(u.buffer(.01)).intersection(Point(c).buffer(33)).buffer(.02)
def corner_fillets(recs, R=5.0):
    """For tools/prep_surfaces.py: polygons to add to the carriageway so that kerbs turn around corners in a curve. recs = road records; needs nothing else."""
    A = collections.defaultdict(list)
    for r in recs:
        if r["kind"] not in DRIVE or r["bridge"] or r["tunnel"] or len(r["pts"]) < 2: continue
        P = [tuple(round(v, 2) for v in p[:2]) for p in r["pts"]]
        for k, p in enumerate(P):
            for q in ([P[k + 1]] if k + 1 < len(P) else []) + ([P[k - 1]] if k else []):
                l = math.dist(p, q)
                if l > .3: A[p].append(dict(dir=((q[0] - p[0]) / l, (q[1] - p[1]) / l), width=r["width"], kind=r["kind"]))
    return [g for c, a in A.items() if len(a) > 2 for g in parts(_fillet(c, a, R)) if g.area > .05]
def stop_lines():
    """[(p, q, road id, why)]: where traffic waits. At signals every arm, otherwise arms of lower rank than the biggest road of the junction."""
    S = [(p["x"], p["y"]) for p in _d().D.points.get("traffic_signals", [])]; T = STRtree([Point(p) for p in S] or [Point(1e7, 1e7)]); out = []
    for j in junctions():
        top = max(RANK.get(a["kind"], 0) for a in j["arms"]); sig = len(T.query(Point(j["x"], j["y"]).buffer(22), predicate="intersects")) > 0
        for a in j["arms"]:
            if not sig and (RANK.get(a["kind"], 0) >= top or a["kind"] == "service"): continue
            r = by_id()[a["road"]]; L = line(r); s = a["s"] + a["sign"] * (a["clear"] + 1.2)
            if not 1 < s < L.length - 1: continue
            for o, d in lanes(r):
                if d == -a["sign"]: p = at(r, s); w = r["width"] / len(lanes(r)) / 2 - .1; n = (-p[4], p[3]); out.append(((_r(p[0] + n[0] * (o - w)), _r(p[1] + n[1] * (o - w))), (_r(p[0] + n[0] * (o + w)), _r(p[1] + n[1] * (o + w))), a["road"], "signal" if sig else "yield"))
    return out
def at(r, s): """One row of the profile at s metres."""; p = profile(r, 2); return np.array([np.interp(s, p[:, 5], p[:, k]) for k in range(6)])
def crossings(): """Zebra crossings: [(x, y, angle of the road in degrees, road width, road id)]."""; return [(p["x"], p["y"], *n) for p in _d().D.points.get("crossing", []) if (n := _near_road(p["x"], p["y"], 6))]
def _near_road(x, y, d):
    R, L, T = _index(); p = Point(x, y); h = [(L[i].distance(p), i) for i in T.query(p.buffer(d))]; h = [a for a in h if a[0] < d]
    if not h: return None
    i = min(h)[1]; q = at(R[i][1], L[i].project(p)); return _r(math.degrees(math.atan2(q[4], q[3]))), R[i][1]["width"], R[i][1]["id"]

# ================================================================= bridges
SLAB = 2.6                                               # the deck reaches this far onto the street: hides the seam where the bank falls away
def slab_of(r, end):
    """(metres the deck is carried on past the mapped end, metres of that above the road below). end 0 = start, 1 = end of the line."""
    return (_net().get("slab") or {}).get(r["id"], ((SLAB, 0), (SLAB, 0)))[end]
def _approach(r, p, B):
    """Profile rows of a bridge, carried on along the adjoining street at both ends that rest on the ground."""
    for end in (0, 1):
        e = p[0] if end == 0 else p[-1]; sg = -1 if end == 0 else 1
        if any(q is not r and line(q).distance(Point(e[0], e[1])) < .6 for q in B): continue
        for q in drivable_near(e[0], e[1], .3):
            if q["bridge"] or q["id"] in _net()["under"]: continue
            v = profile(q, 1.3); v = v if math.hypot(v[0, 0] - e[0], v[0, 1] - e[1]) < .3 else v[::-1]
            if len(v) < 3 or math.hypot(v[0, 0] - e[0], v[0, 1] - e[1]) > .3: continue
            s = np.abs(v[:, 5] - v[0, 5]); d = np.array([v[1, 0] - e[0], v[1, 1] - e[1]]); d = d / (np.hypot(*d) or 1); S = slab_of(r, end)[0] or SLAB; u = np.linspace(0, 1, 2 + int(S > 3) * 2)[1:] * min(S, s[-1])
            if (d[0] * e[3] + d[1] * e[4]) * sg < .9: continue
            x, y, z = (np.interp(u, s, v[:, c]) for c in range(3)); add = np.column_stack([x, y, z, np.full(len(u), d[0] * sg), np.full(len(u), d[1] * sg), e[5] + sg * u]); p = np.vstack([add[::-1], p] if end == 0 else [p, add]); break
    p = p.copy(); p[:, 5] -= p[0, 5]; return p
@functools.lru_cache(None)
def bridges():
    """Every bridge as dict(r, kind, w, left, right, p): w = carriageway, left/right = raised walkway (0 = another deck joins there), p = profile rows."""
    D = _d().D; ground = _d().ground; B = [r for r in D.roads if r["bridge"] and len(r["pts"]) > 1 and not r["kind"].startswith(("rail_subway", "corridor"))]; L = [line(r) for r in B]; T = STRtree(L or [LineString([(1e7, 0), (1e7, 1)])]); out = []
    for r, l in zip(B, L):
        big = r["kind"] in DRIVE; w = float(r["width"]); near = [B[j] for j in (T.query(l.buffer(w / 2 + 9)) if B else []) if B[j] is not r]
        if not big and any(q["kind"] in DRIVE and l.intersection(line(q).buffer(q["width"] / 2 + WALK.get(q["kind"], .5) + .3, cap_style=2)).length > .6 * l.length and abs(q["layer"] - r["layer"]) < 1 for q in near):
            if not r["kind"].startswith("rail"): continue
            out.append(dict(r=r, kind="rails", w=w, left=0, right=0, p=profile(r, 3))); continue                  # tracks on a road bridge: rails only
        p = profile(r, 3)
        if r["id"] not in _net()["prof"]:                # footbridges, railways: straight from bank to bank, high enough above what they cross
            z0, z1 = ground(*p[0, :2]), ground(*p[-1, :2]); p[:, 2] = z0 + (z1 - z0) * p[:, 5] / max(p[-1, 5], .1); R, LL, TT = _index(); need = []
            for i in TT.query(l, predicate="crosses"):
                q = R[i][1]
                if q["bridge"] and q["layer"] >= r["layer"]: continue
                g = l.intersection(LL[i]); need += [at(q, LL[i].project(c))[2] + 5.2 - np.interp(l.project(c), p[:, 5], p[:, 2]) for c in getattr(g, "geoms", [g]) if c.geom_type == "Point"]
            if need and max(need) > 0: p[:, 2] += min(6.5, max(need))
        if big: p = _approach(r, p, B)
        side = {}
        for s, nm in ((1, "left"), (-1, "right")):
            k = {"footway": .12, "steps": .12, "path": .12, "cycleway": .3, "pedestrian": .12}.get(r["kind"], WALK.get(r["kind"], .5)); k = .5 if r["tags"].get("sidewalk") in ("no", "none") and big else k if not r["kind"].startswith("rail") else .6
            q = shapely.points(p[:, 0] - p[:, 4] * s * (w / 2 + .9), p[:, 1] + p[:, 3] * s * (w / 2 + .9)); hit = sum(shapely.intersects(line(o).buffer(o["width"] / 2 + .2, cap_style=2), q) for o in near if abs(o["layer"] - r["layer"]) < 1) if near else np.zeros(len(q)); side[nm] = 0.0 if np.mean(np.asarray(hit) > 0) > .4 else k
        out.append(dict(r=r, kind="road" if big else r["kind"], w=w, p=p, **side))
    return out
def walk_keep(b, side):
    """For every piece between two rows of b["p"]: may walkway and railing stand there (side 1 = left, -1 = right)? False where another street joins at the end of the bridge."""
    k = b["left"] if side > 0 else b["right"]; p = b["p"]
    if not k: return [False] * (len(p) - 1)
    g = _d().ground; hit = []; others = [line(r).buffer(r["width"] / 2 + .05, cap_style=2) for e in (p[0], p[-1]) for r in drivable_near(e[0], e[1], b["w"] / 2 + 8) if not r["bridge"] and abs(_along(r, e)) < .9]
    for x, y, z, dx, dy, s in p: hit.append(z - float(g(x, y)) < 1.6 and any(o.contains(Point(x - dy * side * u, y + dx * side * u)) for o in others for u in (b["w"] / 2 + .15, b["w"] / 2 + k)))
    L = LineString(p[:, :2]); side_p = shapely.points(p[:, 0] - p[:, 4] * side * (b["w"] / 2 + k), p[:, 1] + p[:, 3] * side * (b["w"] / 2 + k))      # ramps that merge on the bridge: no railing across the roadway of the other one
    for o in bridges():
        if o is b or o["kind"] != "road": continue
        q = o["p"]; l = LineString(q[:, :2])
        if l.distance(L) > b["w"] / 2 + o["w"] / 2 + k: continue
        s = shapely.line_locate_point(l, side_p); near = (shapely.distance(l, side_p) < o["w"] / 2 - .25) & (np.abs(np.interp(s, np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))], q[:, 2]) - p[:, 2]) < 1.2); hit = [bool(u or v) for u, v in zip(hit, near)]
    return [not (u or v) for u, v in zip(hit, hit[1:])]
def _along(r, e):
    """Cosine between road r and the direction of profile row e, near e."""
    l = line(r); s = l.project(Point(e[0], e[1])); a, b = l.interpolate(max(0, s - 2)), l.interpolate(min(l.length, s + 2)); n = math.hypot(b.x - a.x, b.y - a.y) or 1; return ((b.x - a.x) * e[3] + (b.y - a.y) * e[4]) / n
def deck_area(grow=0.0):
    """Ground plan of all bridge decks."""
    return unary_union([line(b["r"]).buffer(b["w"] / 2 + max(b["left"], b["right"]) + grow, cap_style=2) for b in bridges() if b["kind"] != "rails"])
@functools.lru_cache(None)
def piers():
    """[(x, y, angle deg, width across, z of the deck underside, ground z)]: never in a lane or on tracks below."""
    ground = _d().ground; out = []; rails = unary_union([line(r).buffer(2.2) for r in _d().D.roads if r["kind"] in ("rail", "rail_rail", "rail_tram", "rail_light_rail", "rail_narrow_gauge") and not r["bridge"] and len(r["pts"]) > 1])
    for b in bridges():
        p = b["p"]; L = p[-1, 5]; th = .5 if b["kind"] in ("footway", "path", "steps", "cycleway", "pedestrian") else 1.0; n = int(L // (17 if th == 1 else 13))
        if b["kind"] == "rails" or L < 16: continue
        W = b["w"] + b["left"] + b["right"]; f = lambda s: [np.interp(s, p[:, 5], p[:, k]) for k in range(5)]
        for k in range(1, n + 1):
            s0 = L * k / (n + 1)
            for ds in (0, 1.5, -1.5, 3, -3, 4.5, -4.5, 6, -6):
                x, y, z, dx, dy = f(min(max(s0 + ds, 3), L - 3)); g = float(ground(x, y)); pw = min(W * .55, 6.0) if th == 1 else .5; foot = LineString([(x + dy * pw / 2, y - dx * pw / 2), (x - dy * pw / 2, y + dx * pw / 2)]).buffer(.7)
                if z - th - g < 1.6: break
                if not foot.intersects(_road_below()) and not foot.intersects(rails): out.append((x, y, math.degrees(math.atan2(dy, dx)), pw, z - th, g)); break
    return out
@functools.lru_cache(None)
def _road_below(): g = unary_union([line(r).buffer(r["width"] / 2 + .4, cap_style=2) for r in drivable() if not r["bridge"]]); shapely.prepare(g); return g

# ================================================================= underpasses
@functools.lru_cache(None)
def under_area():
    """(open ramps, roofed part) as shapely areas."""
    f = lambda k: unary_union([Polygon(h) for h in _net().get(k) or [] if len(h) > 2]); return f("holes"), f("roofs")
@functools.lru_cache(None)
def _under_lines():
    o = []
    for i, u in _net()["under"].items():
        r = by_id().get(i)
        if r is None: continue
        p = profile(r, 2); p = p[(p[:, 5] >= u["s0"] - 2.5) & (p[:, 5] <= u["s1"] + 2.5)]
        if len(p) > 1: o.append((LineString(p[:, :2]), p[:, 5] - p[0, 5], p[:, 2], r["width"] / 2))
    return o
def floor_z(x, y):
    """Height of the underpass floor at points (arrays)."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); P = shapely.points(x, y); n, d = np.zeros(len(x)), np.zeros(len(x))
    for l, s, z, h in _under_lines():
        e = shapely.distance(l, P); k = e < h + 14
        if k.any(): w = 1 / (e[k] / h + .12) ** 5; n[k] += w * np.interp(shapely.line_locate_point(l, P[k]), s, z); d[k] += w
    return np.where(d > 0, n / np.maximum(d, 1e-12), _d().ground(x, y))

# ================================================================= passages through buildings
@functools.lru_cache(None)
def _pass_index():
    """{building id: [(road, centre line inside the building)]}."""
    D = _d().D; R, L, T = _index(); o = {}
    for b in D.buildings:
        if (b["min_height"] or 0) > 3.2 or b["kind"] in ("roof", "carport"): continue
        g = b.poly(); g = g if g.is_valid else g.buffer(0); h = T.query(g, predicate="intersects")
        for i in h:
            r = R[i][1]
            if r["bridge"] or r["id"] in _net()["under"] and _net()["under"][r["id"]]["tunnel"]: continue
            q = L[i].intersection(g)
            for p in getattr(q, "geoms", [q]):
                if p.geom_type == "LineString" and p.length > 1.2: o.setdefault(b["id"], []).append((r, p))
    return o
@functools.lru_cache(None)
def _passage(bid):
    """dict(area, z (ceiling), top, lines) or None: the space that has to stay free in this building."""
    D = _d().D; ground = _d().ground; b = D.by_id[bid]; S = _pass_index().get(bid)
    if not S: return None
    P = b.poly(); P = P if P.is_valid else P.buffer(0); A, zf, W = [], [], []
    for r, p in S:
        w = max(3.6, min(r["width"] + .3, 5.6 if r["kind"] == "service" else r["width"] + .6)); W.append(w); c = np.array(p.coords)[:, :2]; zf.append(float(np.max(ground(c[:, 0], c[:, 1])))); L = line(r); u = sorted((L.project(Point(c[0])), L.project(Point(c[-1])))); far = substring(L, max(0, u[0] - w), min(L.length, u[1] + w)); A.append((far if far.length > p.length - .1 else p).buffer(w / 2, cap_style=2, join_style=2))      # past the facade: an oblique facade is cut through over the full width
    h = min(4.3 if max(W) > 5 else 4.0, b.z1 - max(zf) - .45)
    if h < 2.3: return None
    return dict(area=unary_union(A).buffer(.1, join_style=2).buffer(-.1, join_style=2), z=max(zf) + h, h=h, floor=min(zf), lines=[(r, p, w) for (r, p), w in zip(S, W)], poly=P)
def passages_of(b):
    """Openings for roads that run through building b: [dict(edge, u0, u1, h, z)]: ring edge number, from/to along the edge, clear height, height of the road there.
    ks.build cuts these openings (and the space behind them) out of the finished mesh by itself; an archetype module only needs them if it wants to design the gateway."""
    q = _passage(b["id"]); out = []
    if not q: return out
    for e in b["edges"]:
        a, c = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]; l = LineString([a, c])
        for s in parts(l.intersection(q["area"].buffer(.05)), "LineString"):
            if s.length < 1.5: continue
            u = sorted(l.project(Point(v)) for v in (s.coords[0], s.coords[-1]))
            if u[1] - u[0] > 1.5: z = _d().ground(*l.interpolate(sum(u) / 2).coords[0]); out.append(dict(edge=e["i"], u0=_r(u[0]), u1=_r(u[1]), h=_r(q["z"] - z), z=_r(z)))
    return out
def _boxes(q):
    """Convex pieces (corner lists) of the free space, reaching 1.5 m out of the building where the road goes on."""
    o = []
    for r, p, w in q["lines"]:
        c = np.array(p.coords)[:, :2]; L = line(r)
        for k in range(len(c) - 1):
            a, b = c[k], c[k + 1]; l = np.hypot(*(b - a))
            if l < .02: continue
            d = (b - a) / l; n = np.array([-d[1], d[0]]); ea = .25 if k else 1.5 if min(L.project(Point(a)), L.length - L.project(Point(a))) > .3 or not q["poly"].contains(Point(a)) else 0; eb = .25 if k < len(c) - 2 else 1.5 if min(L.project(Point(b)), L.length - L.project(Point(b))) > .3 else 0
            o.append(np.array([a - d * ea - n * w / 2, b + d * eb - n * w / 2, b + d * eb + n * w / 2, a - d * ea + n * w / 2]))
    return o
def _cut(T, planes):
    """Removes the convex space (n . p <= c for all planes) from triangles T (k, 3, attributes; the first three are x, y, z)."""
    keep, work = [], [t for t in T]
    for t in work:
        poly = t
        for n, c in planes:
            s = poly[:, :3] @ n - c
            if (s >= -1e-6).all(): keep.append(poly); poly = None; break
            if (s <= 1e-6).all(): continue
            I, O = [], []
            for i in range(len(poly)):
                j = (i + 1) % len(poly); a, b = poly[i], poly[j]; (O if s[i] > 0 else I).append(a)
                if (s[i] > 0) != (s[j] > 0): m = a + (b - a) * (s[i] / (s[i] - s[j])); I.append(m); O.append(m)
            if len(O) > 2: keep.append(np.array(O))
            poly = np.array(I)
            if len(poly) < 3: poly = None; break
    return [np.stack([p[0], p[i], p[i + 1]]) for p in keep for i in range(1, len(p) - 1)]
def carve(m, b, lod=0):
    """Post-process for every building mesh: opens the road passages, adds their walls, ceiling, floor and lamps. Called by ks.build."""
    q = _passage(b["id"]) if lod < 2 else None
    if not q: return m
    ground = _d().ground; B = _boxes(q); z1, z0 = q["z"], q["floor"] - 1.2; PL = []
    for c in B:
        e = np.roll(c, -1, 0) - c; nn = np.column_stack([e[:, 1], -e[:, 0]]) / np.hypot(*e.T)[:, None]; PL.append(([(np.array([*n, 0.0]), float(n @ a)) for n, a in zip(nn, c)] + [(np.array([0, 0, 1.0]), z1), (np.array([0, 0, -1.0]), -z0)], c.min(0), c.max(0)))
    for mat, v in list(m.b.items()):
        new = []
        for p, n, u, c in v:
            T = np.concatenate([p, n, u, c], 1).reshape(-1, 3, 11)
            for planes, lo, hi in PL:
                a, z = T[:, :, :3].min(1), T[:, :, :3].max(1); hit = (a[:, 0] < hi[0]) & (z[:, 0] > lo[0]) & (a[:, 1] < hi[1]) & (z[:, 1] > lo[1]) & (a[:, 2] < z1) & (z[:, 2] > z0)
                if hit.any(): k = _cut(T[hit], planes); T = np.concatenate([T[~hit], np.array(k)]) if k else T[~hit]
            if len(T): t = T.reshape(-1, 11); new.append((t[:, :3], t[:, 3:6], t[:, 6:8], t[:, 8:]))
        if new: m.b[mat] = new
        else: m.b.pop(mat)
    A = q["area"].intersection(q["poly"]); wall, ceil = "#b5afa2", "#c9c5bb"
    for g in parts(A):
        edge = g.boundary.difference(q["poly"].boundary.buffer(.12)); lines = parts(shapely.line_merge(edge), "LineString") + parts(edge, "LinearRing")
        for l in lines:
            c = np.array(l.coords)[:, :2]
            for a, e in zip(c, c[1:]):
                if math.dist(a, e) < .05: continue
                mid = (a + e) / 2; n = np.array([-(e[1] - a[1]), e[0] - a[0]]); n /= np.hypot(*n)
                if not g.contains(Point(mid + n * .05)): a, e = e, a
                m.quad("plaster", (*a, z0 + .9), (*e, z0 + .9), (*e, z1), (*a, z1), wall)
        m.shape("plaster", g, z1 - .01, ceil, up=False); m.drape("asphalt_old", g, .092, 2, "#d8d8d8")
    if lod == 0:
        for r, p, w in q["lines"]:
            for s in np.arange(2.5, p.length, 7.0): c = p.interpolate(s); m.box("lamp", (c.x, c.y, z1 - .06), (.9, .16, .08), 0)
    return m

# ================================================================= keeping lanes free
def park_offset(r):
    """Where a car parked along the street stands: metres from the road line to the middle of the car, so that every lane stays free for a passing car. None = no parking here (too narrow or a fast road without a spare strip). More than width/2 - 1 means: partly on the pavement."""
    w = r["width"]; L = lanes(r); o = max(abs(q) for q, _ in L); e = max(w / 2 - 1.02, o + CAR_W + 1.1 + (.6 if len({q for q, _ in L}) == 1 else .35))      # with room to pass
    if r["kind"] in ("motorway", "trunk", "motorway_link", "trunk_link", "primary_link", "secondary_link") or w < 5.2 or r["bridge"] or r["tunnel"] or r["id"] in _net()["under"]: return None
    return None if r["kind"] in ("primary", "secondary") and e > w / 2 - .3 else e
@functools.lru_cache(None)
def _lane_area(margin=.3):
    """Everything a car may use, plus margin (high bridges and tunnels excepted: they are on another level)."""
    G = [line(r).buffer(r["width"] / 2 + margin, cap_style=2) for r in drivable() if not r["bridge"] and not (r["id"] in _net()["under"] and _net()["under"][r["id"]]["tunnel"])]; ground = _d().ground
    for b in bridges():                              # low decks (over a brook, and the ends of every bridge) are part of the street
        if b["kind"] != "road": continue
        p = b["p"]; low = (p[:, 2] - ground(p[:, 0], p[:, 1]) < 2.6) | (p[:, 5] < (slab_of(b["r"], 0)[0] or 0) + 4) | (p[:, 5] > p[-1, 5] - (slab_of(b["r"], 1)[0] or 0) - 4)
        G += [LineString(p[i:i + 2, :2]).buffer(b["w"] / 2 + margin, cap_style=2) for i in range(len(p) - 1) if low[i] and low[i + 1]]
    g = unary_union(G); shapely.prepare(g); return g
def clear(l, margin=.4):
    """Cuts the parts of a fence/wall/hedge line out that would block a road. Returns a list of point lists."""
    q = LineString([p[:2] for p in l]).difference(_lane_area(margin)); return [list(g.coords) for g in getattr(q, "geoms", [q]) if g.geom_type == "LineString" and g.length > .3]
def in_lane(x, y, margin=.3): """True where an object would stand in a traffic lane."""; return bool(_lane_area(margin).contains(Point(x, y)))
@functools.lru_cache(None)
def _swept():
    L = [LineString(q[:, :2]).buffer(CAR_W + .12, cap_style=2) for r in drivable() if not r["bridge"] for q, d in lane_lines(r, 4, trim=False)]; return STRtree(L or [Point(1e7, 1e7)])
def blocks_lane(x, y, deg, half_length, half_width):
    """Would an object of this size stand in the way of a car in any lane? For vehicles, containers, kiosks. deg = angle of its long side, counter-clockwise from east."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); g = Polygon([(x + u * half_length * c - v * half_width * s, y + u * half_length * s + v * half_width * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); return len(_swept().query(g, predicate="intersects")) > 0
def prop_blocks_lane(key, x, y, deg=0, scale=1):
    """The same for a prop by name, e.g. prop_blocks_lane("vehicles/bus", x, y, rot)."""
    lo, hi = _size(key); c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); u, v = (lo[0] + hi[0]) / 2 * scale, (lo[1] + hi[1]) / 2 * scale; return blocks_lane(x + u * c - v * s, y + u * s + v * c, deg, (hi[0] - lo[0]) / 2 * scale, (hi[1] - lo[1]) / 2 * scale)
def push_out(x, y, gap=.6):
    """Moves an object that stands in a lane to just outside the nearest lane edge. Returns (x, y) or None if there is no free spot within 9 m."""
    R, L, T = _index()
    for _ in range(4):
        p = Point(x, y); hit = [(L[i].distance(p) - R[i][1]["width"] / 2, i) for i in T.query(p.buffer(9)) if not R[i][1]["bridge"] and L[i].distance(p) < R[i][1]["width"] / 2 + gap]
        if not hit: return x, y
        _, i = min(hit); s = L[i].project(p); a, b = L[i].interpolate(max(0, s - .5)), L[i].interpolate(min(L[i].length, s + .5)); n = np.array([-(b.y - a.y), b.x - a.x]); n /= np.linalg.norm(n) or 1; c = L[i].interpolate(s); side = 1 if (x - c.x) * n[0] + (y - c.y) * n[1] >= 0 else -1; d = R[i][1]["width"] / 2 + gap + .05; x, y = c.x + n[0] * side * d, c.y + n[1] * side * d
    return None if in_lane(x, y) else (x, y)

# ================================================================= website data (drive.json)
def _own(x, y):
    """Is the point in a cell of this data folder (and not in its halo)?"""
    D = _d().D; return f"c{math.floor((x + 1800) / 200):02d}_{math.floor((y + 1600) / 200):02d}" in D.cells
def drive_decks():
    """Surfaces above or below the terrain: kind bridge | underpass | passage, w = width, k = [left, right] raised walkway, c = clear height above, pts = (x, y, z)."""
    out = []; P = lambda p: [[_r(a), _r(b), _r(c)] for a, b, c in p]
    for b in bridges():
        if b["kind"] in ("rails",) or b["kind"].startswith("rail") or not any(_own(*q[:2]) for q in b["p"]): continue
        K = list(zip(walk_keep(b, 1), walk_keep(b, -1))); i = 0
        while i < len(K):                                # one deck per stretch with the same walkways
            j = i
            while j + 1 < len(K) and K[j + 1] == K[i]: j += 1
            out.append(dict(id=b["r"]["id"], kind="bridge", w=_r(b["w"]), k=[_r(b["left"] * K[i][0]), _r(b["right"] * K[i][1])], car=int(b["kind"] == "road"), pts=P(b["p"][i:j + 2, :3]))); i = j + 1
    for i, u in _net()["under"].items():
        r = by_id().get(i)
        if r is None: continue
        p = profile(r, 3); p = p[(p[:, 5] >= u["s0"] - 1.5) & (p[:, 5] <= u["s1"] + 1.5)]
        if len(p) > 1 and any(_own(*q[:2]) for q in p): out.append(dict(id=i, kind="underpass", w=_r(r["width"] + 2 * CUT_SIDE), c=CEIL if u["tunnel"] else 99, car=1, pts=P(p[:, :3])))
    for bid in _pass_index():
        q = _passage(bid)
        if not q: continue
        for r, p, w in q["lines"]:
            if not _own(*p.interpolate(.5, normalized=True).coords[0]): continue
            L = line(r); a, e = sorted((L.project(Point(p.coords[0])), L.project(Point(p.coords[-1])))); l = substring(L, max(0, a - 1.5), min(L.length, e + 1.5)); t, x, y = _resample(l.coords, 4); out.append(dict(id=r["id"], kind="passage", b=bid, w=_r(w), c=_r(q["h"]), car=1, pts=P(zip(x, y, _d().ground(x, y)))))
    return out
def drive_walls():
    """[x0, y0, x1, y1, height, z of the foot]: everything long and thin a car cannot cross."""
    D = _d().D; ground = _d().ground; out = []; add = lambda a, b, h, z: out.append([_r(a[0]), _r(a[1]), _r(b[0]), _r(b[1]), _r(h), _r(z)]) if _own((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) else None
    for l in D.lines:
        h = BARRIER_H.get(l["kind"])
        if not h: continue
        try: h = float(str(l["tags"].get("height", h)).split()[0].replace(",", "."))
        except ValueError: pass
        for q in clear(l["pts"]):
            s, x, y = _resample(q, 12); [add((x[i], y[i]), (x[i + 1], y[i + 1]), h, min(ground(x[i], y[i]), ground(x[i + 1], y[i + 1]))) for i in range(len(x) - 1)]
    for b in bridges():
        if b["kind"] == "rails" or b["kind"].startswith("rail"): continue
        p = b["p"]
        for s, k in ((1, b["left"]), (-1, b["right"])):
            if not k: continue
            d = b["w"] / 2 + k; q = np.column_stack([p[:, 0] - p[:, 4] * s * d, p[:, 1] + p[:, 3] * s * d])
            for i, ok in enumerate(walk_keep(b, s)):
                if ok: add(q[i], q[i + 1], 1.1, min(p[i, 2], p[i + 1, 2]))
    for a, b, zf, zt in under_walls(4): add(a, b, (CEIL - .1 if zt[0] - zf[0] < CEIL + .02 and zt[1] - zf[1] < CEIL + .02 and max(zt[0] - zf[0], zt[1] - zf[1]) > CEIL - .02 else max(zt) + 1.1 - min(zf)), min(zf))
    for a, b, zc, zt in portals(): add(a, b, 1.1, min(zt))
    for bid in _pass_index():
        q = _passage(bid)
        if q:
            for g in parts(q["area"].intersection(q["poly"])):
                for l in parts(g.boundary.difference(q["poly"].boundary.buffer(.12)), "LineString"):
                    for a, b in zip(l.coords, l.coords[1:]): add(a, b, q["h"], ground(*a[:2]))
    return out
def portals():
    """[(a, b, (underside of the roof at a, b), (street level at a, b))]: edges where an open ramp runs under the roof; a -> b has the roof on its left."""
    op, rf = under_area(); out = []; ground = _d().ground; o2 = op.buffer(.12)
    for g in parts(rf):
        for k, ring in enumerate((g.exterior, *g.interiors)):
            ring = ring.simplify(.04); c = np.array(ring.coords)[:, :2]; c = c if shapely.is_ccw(ring) == (k == 0) else c[::-1]
            for a, b in zip(c, c[1:]):
                if math.dist(a, b) < .3 or not o2.contains(Point((a + b) / 2)): continue
                n = np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.dist(a, b) * .8; zf = floor_z([a[0], b[0]], [a[1], b[1]]); zt = [float(ground(*(v + n))) for v in (a, b)]; out.append((tuple(a), tuple(b), tuple(min(float(zf[j]) + CEIL, zt[j] - .45) for j in (0, 1)), tuple(zt)))
    return out
def under_walls(step=2.5):
    """[(a, b, (floor z at a, b), (top z at a, b))] along the edges of the underpasses, wherever the floor is clearly below the ground outside; a -> b has the road on its left."""
    op, rf = under_area(); U = unary_union([op, rf.buffer(.02, join_style=2)]); ground = _d().ground; out = []; way = []
    for i in _net()["under"]:                        # the mouth of a ramp stays open
        r = by_id().get(i)
        if r: way.append(line(r).buffer(r["width"] / 2 - .25, cap_style=3))
    way = unary_union(way); shapely.prepare(way)
    for g in parts(U):
        for k, ring in enumerate((g.exterior, *g.interiors)):
            ring = ring.simplify(.04); c = np.array(ring.coords)[:, :2]; ccw = shapely.is_ccw(ring); c = c if ccw == (k == 0) else c[::-1]; t, x, y = _resample(c, step); zf = floor_z(x, y); roof = shapely.contains_xy(rf.buffer(.4), x, y)
            for i in range(len(x) - 1):
                d = np.array([x[i + 1] - x[i], y[i + 1] - y[i]]); n = np.array([d[1], -d[0]]) / max(np.hypot(*d), 1e-9) * .5; zt = [float(ground(x[j] + n[0], y[j] + n[1])) for j in (i, i + 1)]; rr = roof[i] and roof[i + 1]
                if way.contains(Point((x[i] + x[i + 1]) / 2, (y[i] + y[i + 1]) / 2)): continue
                if max(zt[0] - zf[i], zt[1] - zf[i + 1]) > .2 or rr: out.append(((x[i], y[i]), (x[i + 1], y[i + 1]), (float(zf[i]), float(zf[i + 1])), tuple(zf[j] + CEIL if rr else max(zt[j - i], zf[j]) for j in (i, i + 1))))
    return out
def drive_posts():
    """[x, y, radius, (top z)]: trees, poles, bridge piers."""
    D = _d().D; out = []
    for t in D.points.get("tree", []): out.append((t["x"], t["y"], min(.45, .1 + .018 * (t.get("h") or 8))))
    for k, rad in (("light_pole", .12), ("traffic_signals", .12), ("street_lamp", .12), ("flagpole", .1), ("mast", .3), ("billboard", .3), ("bollard", .1)): out += [(p["x"], p["y"], rad) for p in D.points.get(k, [])]
    q = [(push_out(x, y, .5), r) for x, y, r in out if _own(x, y)]; return [[_r(p[0]), _r(p[1]), _r(r)] for p, r in q if p] + [[_r(x - math.sin(math.radians(a)) * o), _r(y + math.cos(math.radians(a)) * o), .75, _r(z)] for x, y, a, w, z, g in piers() for o in np.arange(-w / 2 + .5, w / 2, 1.3) if _own(x, y)]
def drive_cars():
    """[x, y, angle deg, half length, half width, z of the foot, height]: parked vehicles, solid for the car."""
    from . import build; out = []
    for c in _d().D.cells:
        try: P = build.place("vehicles", c)
        except Exception: continue                       # a module that an agent is working on must not stop the export
        for k, L in P.items():
            lo, hi = _size(k)
            for x, y, z, rot, sc in L: a = math.radians(rot); mx, my = (lo[0] + hi[0]) / 2 * sc, (lo[1] + hi[1]) / 2 * sc; out.append([_r(x + mx * math.cos(a) - my * math.sin(a)), _r(y + mx * math.sin(a) + my * math.cos(a)), round(rot, 1), _r((hi[0] - lo[0]) / 2 * sc), _r((hi[1] - lo[1]) / 2 * sc), _r(z), _r(hi[2] * sc)])
    return out
@functools.lru_cache(None)
def _size(key):
    from . import build; return build.prop(*key.split("/", 1)).bounds()
def drive_json(): """All of drive.json for this data folder. roads: k kind, w width, n name, o one-way, s surface, a lanes [[metres left of the line, direction]], m speed limit, l level, p points."""; return dict(open=[b["id"] for b in _d().D.buildings if b["kind"] in ("roof", "carport", "canopy")], cars=drive_cars(), decks=drive_decks(), holes=holes(), walls=drive_walls(), posts=drive_posts(), roads=[dict(k=r["kind"], w=_r(r["width"]), n=r["tags"].get("name") or "", o=int(r["tags"].get("oneway") in ("yes", "1", "true") or r["tags"].get("junction") == "roundabout"), s=_surf(r), a=[[_r(o), d] for o, d in lanes(r)], m=r["tags"].get("maxspeed") or "", l=r["layer"] if r["bridge"] or r["layer"] < 0 else 0, p=[_r(v) for q in r["pts"] for v in q[:2]]) for r in drivable() if any(_own(*q[:2]) for q in r["pts"])])
def _surf(r):
    s = r["tags"].get("surface") or ""; return "cobble" if s in ("sett", "cobblestone", "paving_stones", "unhewn_cobblestone") else "gravel" if s in ("gravel", "fine_gravel", "compacted", "pebblestone", "unpaved") else "dirt" if s in ("dirt", "ground", "earth", "mud", "grass", "sand") else "concrete" if s.startswith("concrete") else "asphalt"


# ================================================================= ks check --drive
@functools.lru_cache(None)
def _fixed():
    """Everything fixed a car can hit, for the whole data folder: (STRtree, [(kind, name, z0, z1)])."""
    G, I = [], []
    for b in _d().D.buildings:
        q = _passage(b["id"]); g = b.poly().buffer(-.1); g = g.difference(q["area"].buffer(.05)) if q else g; lo = b["ground_min"] + (b["min_height"] or 0)
        if not g.is_empty and b["kind"] not in ("roof", "carport", "canopy"): G.append(g); I.append(("building", b["id"], lo if b["min_height"] else -1e4, lo + b["height"]))
    for a, b, c, e, h, z in drive_walls(): G.append(LineString([(a, b), (c, e)])); I.append(("wall", "", z, z + h))
    for p in drive_posts(): g = float(_d().ground(p[0], p[1])); G.append(Point(p[0], p[1]).buffer(p[2], 4)); I.append(("post", "pier" if len(p) > 3 else "", g, p[3] if len(p) > 3 else g + 5))
    return shapely.STRtree(G), G, I
@functools.lru_cache(None)
def _foot(key):
    """Ground plan of a prop between 0.15 and 1.8 m above its base: what a car would hit."""
    if key.startswith("trees/") and "shrub" not in key: return Point(0, 0).buffer(.22, 4)                              # the trunk; twigs give way
    from . import build; m = build.prop(*key.split("/", 1)); v = [np.asarray(q[0], float).reshape(-1, 3) for L in m.b.values() for q in L]
    if not v: return None
    v = np.vstack(v); v = v[(v[:, 2] > .15) & (v[:, 2] < 1.8)]
    return shapely.convex_hull(shapely.multipoints(v[:, :2])) if len(v) > 2 else None
def _props(cells):
    from . import build; from shapely import affinity; G, I = [], []
    for c in cells:
        for k, L in build.layer_props(c).items():
            f = _foot(k)
            if f is None or f.is_empty: continue
            for x, y, z, rot, sc in L: G.append(affinity.translate(affinity.rotate(affinity.scale(f, sc, sc, origin=(0, 0)), rot, origin=(0, 0)), x, y)); I.append(("prop", k, z + .1, z + 1.9))
    return shapely.STRtree(G), G, I
def check(cells=None, out=None, props=True):
    """Drives a car body along every lane of the cells. Returns [{kind, cell, road, street, x, y, z, what, value}] with kind building | wall | post | prop (stands in the lane), step (over 6 cm), grade (over 18 %), kink (over 9 % change within 2 m), gap (hole in the lane).
    Writes work/drive_issues.json (or `out`)."""
    D, ground = _d().D, _d().ground; cells = list(cells or D.cells); own = set(cells); E = []; cell = lambda x, y: f"c{math.floor((x + 1800) / 200):02d}_{math.floor((y + 1600) / 200):02d}"; under = _net()["under"]; T = [_fixed()] + ([_props(cells)] if props else []); deck = {}
    for b in bridges(): deck[b["r"]["id"]] = b
    J = []
    for b in deck.values():                                                                                             # the approach slabs: (area, line, heights)
        if b["kind"] == "road" and len(b["p"]) > 3:
            i, j = int(np.searchsorted(b["p"][:, 5], (slab_of(b["r"], 0)[0] or SLAB) + .1)), int(np.searchsorted(b["p"][:, 5], b["p"][-1, 5] - (slab_of(b["r"], 1)[0] or SLAB) - .1))
            for q in (b["p"][:i + 2], b["p"][max(0, j - 2):]):
                if len(q) > 1: l = LineString(q[:, :2]); J.append((l.buffer(b["w"] / 2 + .1, cap_style=2), l, q[:, 5] - q[0, 5], q[:, 2]))
    JT = STRtree([a for a, *_ in J] or [Point(1e7, 1e7)])
    def road_z(x, y, z, own):                                                                                                # street level where a slab lies on it
        P = shapely.points(x, y); a, k = JT.query(P, predicate="intersects")
        for n, m in zip(a, k):
            if m < len(J): h = float(np.interp(J[m][1].project(P[n]), J[m][2], J[m][3])); z[n] = h if abs(h - own[n]) < 1 else z[n]
        return z
    H = unary_union([Polygon(h) for h in _net()["holes"] if len(h) > 2]); shapely.prepare(H); km = 0.0
    for r in drivable():
        p = profile(r, .5)
        if len(p) < 3: continue
        s = np.linspace(0, p[-1, 5], max(3, int(p[-1, 5] / .5) + 1)); p = np.column_stack([np.interp(s, p[:, 5], p[:, k]) for k in range(5)] + [s])       # even spacing
        if not any(cell(x, y) in own for x, y in p[::20, :2]) and cell(*p[-1, :2]) not in own: continue
        name = r["tags"].get("name") or r["kind"]; u = under.get(r["id"]); br = r["id"] in deck; seen = {}
        def add(kind, x, y, z, what, v=None):
            if cell(x, y) not in own: return
            q = seen.get((kind, what)); 
            if q and any(math.hypot(x - a, y - b) < 8 for a, b in q): return
            seen.setdefault((kind, what), []).append((x, y)); E.append(dict(kind=kind, cell=cell(x, y), road=r["id"], street=name, road_kind=r["kind"], x=_r(x), y=_r(y), z=_r(z), what=what, value=None if v is None else round(float(v), 3)))
        L = lanes(r); s = p[:, 5]; km += s[-1] * len({round(o, 1) for o, _ in L}) / 1000; sunk = (s >= u["s0"]) & (s <= u["s1"]) if u else np.zeros(len(s), bool)
        for o in sorted({round(o, 2) for o, _ in L}):
            for t in (-.75, .75):
                x, y = p[:, 0] - p[:, 4] * (o + t), p[:, 1] + p[:, 3] * (o + t); z = p[:, 2] if br else np.where(sunk, p[:, 2], road_z(x, y, np.array(ground(x, y)), p[:, 2])); ds = np.maximum(np.hypot(np.diff(x), np.diff(y)), .3); g = np.diff(z) / ds; n4 = 8
                j = np.abs(np.diff(g)) * np.minimum(ds[1:], .5)                                                           # edge sharper than a smooth road
                for i in np.flatnonzero(j > .06): add("step", x[i + 1], y[i + 1], z[i + 1], "height step in the lane", j[i])
                if len(z) > n4:
                    G4 = (z[n4:] - z[:-n4]) / np.maximum(s[n4:] - s[:-n4], .5); i = int(np.abs(G4).argmax())
                    if abs(G4[i]) > .18: add("grade", x[i + 4], y[i + 4], z[i + 4], "steeper than 18 %", abs(G4[i]))
                    G2 = (z[4:] - z[:-4]) / np.maximum(s[4:] - s[:-4], .5); k = np.abs(G2[4:] - G2[:-4]) if len(G2) > 4 else np.zeros(1); i = int(k.argmax())
                    if k[i] > .09: add("kink", x[min(i + 4, len(x) - 1)], y[min(i + 4, len(x) - 1)], z[min(i + 4, len(x) - 1)], "sudden change of slope", k[i])
                if not u and not br and not H.is_empty:
                    for i in np.flatnonzero(shapely.contains_xy(H, x, y)): add("gap", x[i], y[i], z[i], "open ramp cuts this lane")
        if br:                                                                                                          # joint between deck and street
            for i, sg in ((0, -1), (-1, 1)):
                x, y = p[i, 0] + sg * p[i, 3] * .6, p[i, 1] + sg * p[i, 4] * .6
                if any(math.hypot(q["pts"][e][0] - p[i, 0], q["pts"][e][1] - p[i, 1]) < .1 for q in drivable_near(p[i, 0], p[i, 1]) if q is not r and not q["bridge"] for e in (0, -1)):
                    v = abs(float(road_z(np.array([x]), np.array([y]), np.array([float(ground(x, y))]), np.array([p[i, 2]]))[0]) - p[i, 2])
                    if v > .08 + .12 * .6: add("step", x, y, p[i, 2], "joint between bridge and street", v)
        W = []                                                                                                          # corridors swept by the car body
        for q, _ in lane_lines(r, 2): W.append((LineString(q[:, :2]), q[:, 2]))
        W.append((LineString(p[:, :2]), p[:, 2])) if len(W) == 0 else None
        for l, zz in W:
            if l.length < .5: continue
            c = l.buffer(CAR_W, cap_style=2); S = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(l.coords), axis=0).T))]
            for tree, G, I in T:
                for i in tree.query(c, predicate="intersects"):
                    kind, nm, z0, z1 = I[i]; q = G[i].intersection(c)
                    if q.is_empty: continue
                    m = q.centroid; z = float(np.interp(l.project(m), S, zz))
                    if kind in ("wall", "building") and any(m.distance(Point(*p[k, :2])) < 1.6 and len(drivable_near(*p[k, :2], .3)) < 2 for k in (0, -1)): continue      # the back wall of a garage or yard
                    if z0 < z + CAR_TOP and z1 > z + .16 and (kind != "building" or q.area > .05): add(kind, m.x, m.y, z, nm or kind, max(0, CAR_W - l.distance(G[i])))
    import json, os; f = out or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "drive_issues.json"); os.makedirs(os.path.dirname(f), exist_ok=True); n = {}
    for e in E: n[e["kind"]] = n.get(e["kind"], 0) + 1
    with open(f + ".new", "w") as h: json.dump(dict(cells=len(cells), lane_km=round(km, 1), counts=n, issues=E), h, ensure_ascii=False)
    os.replace(f + ".new", f); return E
def drivable_near(x, y, d=1.0):
    R, L, T = _index(); p = Point(x, y); return [R[i][1] for i in T.query(p.buffer(d)) if L[i].distance(p) < d]
