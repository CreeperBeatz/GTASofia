"""c49_23 - the villa quarter on Letostruy / Pelagiya Vidinska, Vasil Levski east, Sofia.

Old 1-2 floor houses with deep gardens along narrow residential streets, a kindergarten
with a fenced yard, a row of garages. What the generic modules leave empty, this adds:
worn gravel paths from the pavement to every front door, low garden fences (hedge,
plaster wall with steel bars, or concrete posts with tubes) with a gap where the path
goes through, the kindergarten yard fence with a gate and a gravel path to its door,
a few clothes lines in side yards, benches under the big trees.

Every polyline is clipped: it stays inside the cell box, off the traffic lanes and
out of the buildings, so no fence ever stands in a street or through a house.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, Wall, kit
from ks import roads as R

CELL = "c49_23"
X0, Y0, X1, Y1 = 8000, 3000, 8200, 3200

ROAD_KINDS = ("residential", "service", "tertiary", "tertiary_link", "unclassified",
              "living_street", "pedestrian", "footway", "path", "track")
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_VILLA_KINDS = ("house", "apartments", "semidetached_house", "yes")
_GARDEN = ("grass", "yard", "wood", "flowerbed", "bare", "industrial")
_CLOTH = ["#e8e6df", "#7d94a8", "#a85748", "#c9c2b2", "#5a675d"]

_C = {}


def _ctx(cell):
    """roads touching the cell box, surfaces, lane area and cut geometry, once per process"""
    if cell not in _C:
        box = shapely.box(X0, Y0, X1, Y1)
        roads = []
        nearbox = box.buffer(45)          # streets just outside the cell serve it too
        for r in D.roads:
            if r["kind"] in ROAD_KINDS and len(r["pts"]) > 1:
                ls = LineString(r["pts"])
                if nearbox.intersects(ls): roads.append((ls, r))
        sf = surfaces(cell)
        near = box.buffer(30)
        # the checker's traffic lanes (width/2 - .1) and cut regions. The cut keeps the
        # whole object body clear: lanes + .1 and buildings - .15 for posts/tubes (their
        # corners reach ~.07 past the line); hedges are ~.4 wide, so they get a wider cut.
        lane_polys = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                      for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                      and R.line(r).intersects(near)]
        bldgs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
        cut = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                                 for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                 and R.line(r).intersects(near)]
                                + [p.buffer(-.15) for p in bldgs])
        cut_hedge = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .5, cap_style=2)
                                       for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                       and R.line(r).intersects(near)]
                                      + [p.buffer(.45) for p in bldgs])
        lane = shapely.union_all(lane_polys or [shapely.Point(1e7, 1e7)])
        shapely.prepare(lane)
        _C[cell] = {"box": box, "roads": roads, "sf": sf, "pav": sf.get("pavement"),
                    "lane": lane, "cut": cut, "cut_hedge": cut_hedge,
                    "bldgs": bldgs, "yard": box}
    return _C[cell]


def _cls(ctx, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = ctx["sf"].get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in ctx["sf"].items():
        if k in _BLOCK: continue
        if g is not None and shapely.covers(g, pt): return k
    return None


def _nearest_road(ctx, p):
    best = None
    for ls, rd in ctx["roads"]:
        d = ls.distance(p)
        if best is None or d < best[0]: best = (d, ls, rd)
    return best


def _door(b, ls):
    """front door: midpoint of the outline edge nearest the road line, pushed 12 cm out"""
    best = None
    n = len(b["ring"])
    for e in b.get("edges", []):
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % n]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        dd = ls.distance(Point(mid))
        if best is None or dd < best[0]: best = (dd, mid, e["normal"])
    if best is None: return None
    _, mid, nrm = best
    return (mid[0] + nrm[0] * .12, mid[1] + nrm[1] * .12)


def _sub(a, b): return (b[0] - a[0], b[1] - a[1])          # b - a


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (0.0, 0.0)


def _add(a, v, k=1.0): return (a[0] + v[0] * k, a[1] + v[1] * k)


def _cut_pieces(P, ctx, min_len=.5, hedge=False):
    """polyline P kept inside the cell box, off the lanes and out of the buildings"""
    ls = LineString(P).intersection(ctx["box"])
    if ls.is_empty: return []
    ls = ls.difference(ctx["cut_hedge"] if hedge else ctx["cut"])
    out = []
    for g in getattr(ls, "geoms", [ls]):
        if g.geom_type == "LineString" and g.length >= min_len:
            out.append(list(g.coords))
    return out


def _bad_spot(ctx, x, y, b_margin=1.2):
    """would a prop here stand in a lane, in a building or too close to one?"""
    p = Point(x, y)
    if not ctx["yard"].buffer(-.5).contains(p): return True
    if ctx["lane"].contains(p): return True
    return any(bp.distance(p) < b_margin for bp in ctx["bldgs"])


# ------------------------------------------------------------------ fence pieces
def _posts(m, P, z, step, h, s=.09, color="#b3aea2"):
    acc, last = 0.0, None
    for i in range(1, len(P)):
        acc += math.dist(P[i - 1], P[i])
        if last is None or acc - last >= step:
            last = acc
            p = P[i]
            m.box("concrete", (p[0], p[1], z + h / 2 - .25), (s, s, h + .5), 0, color)


def _tube(m, P, z, h, r=.022, color="#6d7073"):
    m.tube("metal", [[p[0], p[1], z + h] for p in P], r, 4, color)


def _hedge_cap(m, P, z, h, r):
    """Fill the ground-level chord triangle kit.hedge's end cap leaves open: its fan
    from the centroid covers the profile arc but not the chord e7->e0, so the hollow
    body shows through as a dark V notch. Call right after kit.hedge with the rng
    rewound to the state before that call, so W/H jitter matches."""
    P = np.asarray(P, float)[:, :2]
    d = np.hypot(*np.diff(P, axis=0).T)
    keep = np.r_[True, d > 1e-4]
    P = P[keep]
    if len(P) < 2: return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L = s[-1]
    I = sorted({0., L, *np.linspace(0, L, max(1, math.ceil(L / 1.5) + 1)), *s})
    I = np.array([a for k, a in enumerate(I) if k == 0 or a - I[k - 1] > .05 or a == L])
    Q = np.stack([np.interp(I, s, P[:, 0]), np.interp(I, s, P[:, 1])], 1)
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    W = .36 * np.array([r.uniform(.9, 1.1) for _ in I])
    H = h + np.array([r.uniform(-.05, .05) for _ in I])
    prof = ((1, 0.), (1.04, .55), (.86, .9), (.4, 1.))
    prof = list(prof) + [(-a, b) for a, b in prof[::-1]]
    for i in (0, -1):
        ring = np.array([[Q[i][0] + n[i][0] * a * W[i], Q[i][1] + n[i][1] * a * W[i],
                          z - .08 + b * (H[i] + .08)] for a, b in prof])
        c = ring.mean(0)
        e = ring[[0, 7]]
        v = np.array([*(t[i] * (-1 if i == 0 else 1)), .15])
        q = (c, e[1], e[0])
        if np.cross(q[1] - c, q[2] - c) @ v <= 0: q = (q[0], q[2], q[1])
        o = np.array(q)
        uv = np.column_stack([(o[:, :2] - c[:2]) @ n[i], o[:, 2]])
        m.tri("kit_hedge", o, uv, (.85, .85, .85), np.tile(v / np.linalg.norm(v), (3, 1)))


def _fence(m, P, z, kind, r):
    """one fence run: hedge, plaster wall with steel bars, or posts with tubes"""
    if len(P) < 2: return
    if kind == "hedge":
        h = 1.1 + r.uniform(-.05, .15)
        st = r.getstate()
        kit.hedge(m, P, [z] * len(P), h, 0, r)
        r.setstate(st)                      # same jitter for the cap chord fill
        _hedge_cap(m, P, z, h, r)
        return
    if kind == "wall":
        for i in range(len(P) - 1):
            m.wall("plaster", Wall(P[i], P[i + 1], z - .1, z + .45), color="#c9c2b2")
            m.wall("plaster", Wall(P[i], P[i + 1], z + .45, z + .52), color="#b6ae9e")
        _posts(m, P, z + .5, 2.2, 1.0, .05, "#6d7073")
        _tube(m, P, z + .5, 1.0)
        _tube(m, P, z + .5, .55, .017)
        return
    _posts(m, P, z, 2.5, 1.55)
    _tube(m, P, z, 1.5)
    _tube(m, P, z, .95, .017)


def _runs(P, gaps):
    """polyline P split into runs outside the gaps (arc-length ranges)"""
    Q, cum = [P[0]], [0.0]
    for i in range(1, len(P)):
        d = math.dist(P[i - 1], P[i])
        n = max(1, int(d / .8))
        for k in range(1, n + 1):
            t = k / n
            Q.append((P[i - 1][0] + (P[i][0] - P[i - 1][0]) * t,
                      P[i - 1][1] + (P[i][1] - P[i - 1][1]) * t))
            cum.append(cum[-1] + d / n)
    out, cur = [], []
    for p, c in zip(Q, cum):
        if any(s0 < c < s1 for s0, s1 in gaps):
            if len(cur) > 1: out.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: out.append(cur)
    return out


def _path_start(ctx, b, ls):
    """(door, start, half-width) for a worn path: try the street-facing facades, walk
    from the door out to the road and stop at the pavement (or the carriageway edge).
    None when no face has a clear walk to the street."""
    nn = len(b["ring"]); cands = []
    for e in b.get("edges", []):
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % nn]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        cands.append((ls.distance(Point(mid)), mid, e["normal"]))
    cands.sort(key=lambda t: t[0])
    r = rng(b["id"], "path")
    hw = (.8 + r.uniform(0, .3)) / 2
    for _, mid, nrm in cands[:6]:
        door = (mid[0] + nrm[0] * .12, mid[1] + nrm[1] * .12)
        qr = ls.interpolate(ls.project(Point(door)))
        tow = _unit(_sub(door, (qr.x, qr.y)))            # door -> road
        dmax = math.dist(door, (qr.x, qr.y)) + 1.0
        start, fail = None, False
        s = .3
        while s < dmax:
            x, y = _add(door, tow, s)
            cl = _cls(ctx, x, y)
            if cl == "pavement": start = _add(door, tow, max(.3, s - .25)); break
            if cl == "carriageway": start = _add(door, tow, max(.3, s - .2)); break
            if cl in _BLOCK: fail = True; break
            s += .25
        if start is None or fail: continue
        line = LineString([door, start]); L = line.length
        ok = True
        for t in np.linspace(0, 1, 24):
            x, y = line.interpolate(t * L).coords[0]
            if R.in_lane(x, y, .15) or _cls(ctx, x, y) in _BLOCK: ok = False; break
        if not ok: continue
        pv = (-tow[1], tow[0])
        for _ in range(4):                               # keep the ribbon edges off the lane
            if not R.in_lane(*_add(start, pv, hw), .2) and not R.in_lane(*_add(start, pv, -hw), .2): break
            start = _add(start, tow, -.35)
            if R.in_lane(*start, .2): ok = False; break
        if ok: return door, start, hw
    return None


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod: return                                    # lod 1: nothing, the buildings carry it
    ctx = _ctx(cell)
    bs = D.in_cell("buildings", cell)
    villas = [b for b in bs if b["kind"] in _VILLA_KINDS and (b.get("levels") or 1) <= 3]

    # ---- worn paths from the pavement to each front door
    paths = []                                        # (ls, start point)
    for b in villas:
        c = Point(b["centre"][0], b["centre"][1])
        near = _nearest_road(ctx, c)
        if not near or near[0] > 35: continue
        got = _path_start(ctx, b, near[1])
        if not got: continue
        door, start, hw = got
        zm = float(ground((door[0] + start[0]) / 2, (door[1] + start[1]) / 2)) + .08
        for piece in _cut_pieces([door, start], ctx, min_len=.8):
            m.ribbon("gravel", piece, 2 * hw, zm)
        paths.append((near[1], start))

    # ---- garden fences along the street, gap at the path
    plots = {}                                       # (road, side) -> [house records]
    for b in villas:
        c = Point(b["centre"][0], b["centre"][1])
        near = _nearest_road(ctx, c)
        if not near or near[0] > 30: continue
        d, ls, rd = near
        # the street facade: the outline edge whose midpoint is nearest the road
        nn = len(b["ring"]); best = None
        for i in range(nn):
            p, q = b["ring"][i], b["ring"][(i + 1) % nn]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            dd = ls.distance(Point(mid))
            if best is None or dd < best[0]: best = (dd, p, q)
        _, p, q = best
        sp, sq = ls.project(Point(p)), ls.project(Point(q))
        s0, s1 = min(sp, sq), max(sp, sq)
        if s1 - s0 < 1.0: continue
        qr = ls.interpolate(ls.project(c))
        n = _unit(_sub((qr.x, qr.y), (c.x, c.y)))     # road -> house
        p0, p1 = ls.interpolate(max(0, ls.project(c) - .5)), ls.interpolate(min(ls.length, ls.project(c) + .5))
        tan = _unit(_sub((p0.x, p0.y), (p1.x, p1.y)))
        side = 1 if tan[0] * n[1] - tan[1] * n[0] > 0 else -1
        plots.setdefault((id(ls), side), []).append((s0 - .8, s1 + .8, b, ls, n, rd))

    for key, plist in plots.items():
        plist.sort(key=lambda t: t[0])
        for j, (s0, s1, b, ls, n, rd) in enumerate(plist):
            r = rng(b["id"], "fence")
            a = s0 - 1.5 if j == 0 else (s0 + plist[j - 1][1]) / 2
            bb = s1 + 1.5 if j == len(plist) - 1 else (s1 + plist[j + 1][0]) / 2
            if bb - a < 2.5: continue
            c = Point(b["centre"][0], b["centre"][1])
            qr = ls.interpolate(ls.project(c))
            halfw = rd["width"] / 2
            bp, t_bp = None, None
            t = .5
            while t < 26:
                p = _add((qr.x, qr.y), n, t)
                # never trust a surface over the street itself, and stay off the lanes
                if t < halfw + .3 or R.in_lane(p[0], p[1], .1) or _cls(ctx, p[0], p[1]) in ("carriageway", "pavement"):
                    t += .25; continue
                if _cls(ctx, p[0], p[1]) in _GARDEN: bp, t_bp = p, t
                break
            if bp is None: continue
            offd = t_bp + .35
            f = _add((qr.x, qr.y), n, offd)
            if _cls(ctx, f[0], f[1]) in _BLOCK: continue
            gaps = []
            for ls2, st in paths:
                if ls2 is ls:
                    gp = ls.project(Point(st))
                    gaps.append((gp - .9, gp + .9))
            P = []
            s = a
            while s < bb:
                q = ls.interpolate(min(max(s, 0), ls.length))
                p = _add((q.x, q.y), n, offd)
                if not P or math.dist(p, P[-1]) > .3: P.append(p)
                s += 1.2
            q = ls.interpolate(min(max(bb, 0), ls.length))
            p = _add((q.x, q.y), n, offd)
            if not P or math.dist(p, P[-1]) > .3: P.append(p)
            if len(P) < 2: continue
            zm = float(ground(f[0], f[1]))
            kind = r.choices(["hedge", "wall", "posts"], [.35, .35, .3])[0]
            for run in _runs(P, gaps):
                for piece in _cut_pieces(run, ctx, hedge=kind == "hedge"):
                    _fence(m, piece, zm, kind, r)

    # ---- kindergarten: fenced yard (inside this cell only), gate, gravel path
    ars = [a for a in D.in_cell("areas", cell) if a["id"] == "w399326449"]
    kdg = D.by_id.get("w299121996")
    if ars and kdg:
        inset = shapely.Polygon(ars[0]["ring"]).buffer(-.4)
        if not inset.is_empty:
            if inset.geom_type == "MultiPolygon":
                inset = max(inset.geoms, key=lambda g: g.area)
            segs = []
            cut_ring = LineString(inset.exterior.coords).intersection(ctx["box"])
            for g in getattr(cut_ring, "geoms", [cut_ring]):
                if g.geom_type == "LineString" and g.length > 1.5: segs.append(list(g.coords))
            d, ls, rd = _nearest_road(ctx, Point(kdg["centre"]))
            # gate: the point of the in-cell yard fence nearest to any street
            best = None
            for ls2, _ in ctx["roads"]:
                for s in np.linspace(0, 1, 40):
                    p = ls2.interpolate(s * ls2.length)
                    for sg in segs:
                        qq = nearest_points(p, LineString(sg))[1]
                        if best is None or qq.distance(p) < best[0]: best = (qq.distance(p), qq, sg)
            rr = rng("kdg49", "fence")
            for sg in segs:
                gaps = []
                if best is not None and best[2] is sg:
                    g = nearest_points(Point(best[1]), LineString(sg))[1]
                    gs = LineString(sg).project(g)
                    gaps = [(gs - 1.6, gs + 1.6)]
                for run in _runs(sg, gaps):
                    for piece in _cut_pieces(run, ctx, min_len=.6):
                        zm = float(ground(run[0][0], run[0][1]))
                        _fence(m, piece, zm, "posts", rr)
            if best is not None:
                g = best[1]
                # door: the ring edge midpoint nearest the gate (the entrance faces the yard)
                nn = len(kdg["ring"])
                door, bd = None, None
                for e in kdg.get("edges", []):
                    i = e["i"]
                    p, q = kdg["ring"][i], kdg["ring"][(i + 1) % nn]
                    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                    dd = math.dist((g.x, g.y), mid)
                    if bd is None or dd < bd: bd, door = dd, _add(mid, e["normal"], .15)
                if door:
                    for piece in _cut_pieces([g, door], ctx, min_len=1.0):
                        zm = float(ground((piece[0][0] + piece[-1][0]) / 2, (piece[0][1] + piece[-1][1]) / 2)) + .08
                        m.ribbon("gravel", piece, 1.4, zm)

    # ---- clothes lines in a few side yards
    for b in villas:
        r = rng(b["id"], "line")
        if r.random() > .22: continue
        c = Point(b["centre"][0], b["centre"][1])
        d, ls, rd = _nearest_road(ctx, c)
        nn = len(b["ring"])
        for e in b.get("edges", []):
            i = e["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % nn]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if ls.distance(Point(mid)) < 8: continue            # not the street side
            if math.dist(p, q) < 5: continue
            nrm = e["normal"]
            a0 = _add(p, nrm, 2.4); a1 = _add(q, nrm, 2.4)
            if _cls(ctx, *a0) not in _GARDEN or _cls(ctx, *a1) not in _GARDEN: continue
            if _bad_spot(ctx, a0[0], a0[1], .4) or _bad_spot(ctx, a1[0], a1[1], .4): continue
            z0 = float(ground(a0[0], a0[1])); h = 1.9
            for pp in (a0, a1):
                m.box("metal", (pp[0], pp[1], z0 + h / 2), (.06, .06, h), 0, "#8b8f92")
            m.tube("metal", [[a0[0], a0[1], z0 + h], [a1[0], a1[1], z0 + h]], .012, 4, "#909595")
            for k in range(int(r.choice([2, 3]))):
                t0 = .12 + .3 * k + r.uniform(0, .08); t1 = min(t0 + .18, .95)
                pa = (a0[0] + (a1[0] - a0[0]) * t0, a0[1] + (a1[1] - a0[1]) * t0)
                pb = (a0[0] + (a1[0] - a0[0]) * t1, a0[1] + (a1[1] - a0[1]) * t1)
                m.quad("fabric", [pa[0], pa[1], z0 + h], [pb[0], pb[1], z0 + h],
                       [pb[0], pb[1], z0 + h - .95], [pa[0], pa[1], z0 + h - .95],
                       color=r.choice(_CLOTH))
            break


def place(cell):
    """playground in the kindergarten yard, benches under the trees"""
    ctx = _ctx(cell)
    ars = [a for a in D.in_cell("areas", cell) if a["id"] == "w399326449"]
    kdg = D.by_id.get("w299121996")
    r = rng("kdg49", "play")
    if ars and kdg:
        poly = shapely.Polygon(ars[0]["ring"]).intersection(ctx["box"])
        if not poly.is_empty:
            x0, y0, x1, y1 = poly.bounds
            spots = []
            for _ in range(900):
                x, y = r.uniform(x0, x1), r.uniform(y0, y1)
                if not poly.contains(Point(x, y)): continue
                if _bad_spot(ctx, x, y): continue
                if any(math.dist((x, y), q) < 7 for q in spots): continue
                spots.append((x, y))
                if len(spots) >= 4: break
            for name, (x, y) in zip(["slide", "swing", "climbing_frame", "seesaw"], spots):
                yield "furniture/" + name, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
            # benches near the gate
            d, ls, rd = _nearest_road(ctx, Point(kdg["centre"]))
            gate = None
            if ctx["pav"] is not None:
                best = None
                for ls2, _ in ctx["roads"]:
                    for s in np.linspace(0, 1, 40):
                        p = ls2.interpolate(s * ls2.length)
                        qq = nearest_points(p, poly.boundary)[1]
                        if best is None or qq.distance(p) < best[0]: best = (qq.distance(p), qq)
                gate = best[1] if best else None
            if gate is not None:
                for k in range(2):
                    x, y = gate.x + r.uniform(-4, 4), gate.y + r.uniform(-4, 4)
                    if not poly.contains(Point(x, y)) or _bad_spot(ctx, x, y): continue
                    yield "furniture/bench", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    # benches under the biggest trees beside a pavement
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell and t.get("crown", 0) >= 9]
    if trees and ctx["pav"] is not None:
        r2 = rng("benches49", "place")
        n = 0
        for t in r2.sample(trees, min(len(trees), 16)):
            if n >= 2: break
            p = Point(t["x"], t["y"])
            if ctx["pav"].distance(p) > 9: continue
            q = nearest_points(ctx["pav"], p)[1]
            bx, by = p.x + (q.x - p.x) * .45, p.y + (q.y - p.y) * .45
            if _cls(ctx, bx, by) not in _GARDEN: continue
            if _bad_spot(ctx, bx, by, .8): continue
            n += 1
            ang = math.degrees(math.atan2(q.y - by, q.x - bx))
            yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, ang, 1.0