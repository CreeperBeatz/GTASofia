"""c-16_06 - village edge west of the panorama road: gravel desire paths, fenced kitchen gardens,
clothes lines, a concrete forecourt by the corner shop, cars parked beside the service road,
a bench and bin at the football pitch, fruit trees in the yards. Standalone file (no imports from other cell files)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO

PATH_W = 0.9             # width of a gravel desire path
PATH_DZ = 0.10           # above terrain (yard surface lies at 0.06 -> >= 2 cm clear)
PATH_STEP = 2.2          # resampling of a path polyline
PATH_MAX = 85.0          # longest path we draw
POST_H = 1.35            # garden fence posts
POST_R = 0.045
POST_SPACING = 2.8
WIRE_Z = (0.55, 1.05)    # two barbed wires
WIRE_R = 0.012
GATE_R = 1.1             # fence opening around a path that crosses it
LINE_H = 1.65            # clothes-line posts
SAG = 0.16               # sag of the line
TREE_SCALE = 5.5         # nominal height of trees/fruit
SHRUB_SCALE = 2.0        # nominal height of trees/shrub
PANEL_COLORS = ("#a8574e", "#6a7b8c", "#d8d2c0", "#7a8a6a", "#8c8478")
CAR_NAMES = ("logan", "saloon", "hatch", "wagon", "punto", "compact", "hatch5", "vaz", "minivan")

_cache = {}


def _ctx(cell):
    """Shared geometry: cell box, traffic lanes, building footprints, road targets for paths."""
    if cell in _cache: return _cache[cell]
    bx = D.cells[cell]["bounds"]; box = SBox(*bx); near = box.buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)] or [Point(1e9, 1e9)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e9, 1e9)])
    targets, roadarea = [], None
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2: continue
        if r["kind"] in ("footway", "path", "corridor", "rail", "rail_subway", "conveyor") or r.get("bridge") or r.get("tunnel"): continue
        w = float(r.get("width") or 4.0)
        if w < 3.0: continue
        line = LineString([p[:2] for p in pts])
        if not line.intersects(near): continue
        targets.append((line, w))
        b = line.buffer(w / 2 + 0.3, cap_style=2)
        roadarea = b if roadarea is None else roadarea.union(b)
    targets.sort(key=lambda t: -t[0].length)
    ctx = dict(box=box, lane=lane, hs=hs, targets=targets, roadarea=roadarea, paths=None)
    _cache[cell] = ctx
    return ctx


def _resample(pts, step):
    ls = LineString([tuple(p) for p in pts])
    n = max(2, int(ls.length / step) + 1)
    return np.array([ls.interpolate(ls.length * i / (n - 1)).coords[0] for i in range(n)])


def _paths(cell, ctx):
    """Gravel desire paths: from the house wall to the edge of the nearest road. Deterministic."""
    if ctx["paths"] is not None: return ctx["paths"]
    r = rng(cell, "paths"); out = []
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        poly = b.poly(); rep = poly.representative_point()
        best = None
        for line, w in ctx["targets"]:
            d = line.distance(poly)
            if 5.0 < d < PATH_MAX and (best is None or d < best[0]): best = (d, line, w)
        if best is None: continue
        d, line, w = best
        rp = line.interpolate(line.project(rep))
        ext = list(poly.exterior.coords)
        start = min(ext, key=lambda p: (p[0] - rp.x) ** 2 + (p[1] - rp.y) ** 2)
        s = np.array([start[0], start[1]]); e = np.array([rp.x, rp.y])
        dirv = s - e; L = float(np.hypot(*dirv))
        if L < 1e-6: continue
        dirv = dirv / L; e = e + dirv * (w / 2 + 0.5)
        nrm = np.array([-dirv[1], dirv[0]])
        pts = None
        for attempt in range(4):
            j = 0.0 if attempt == 0 else r.uniform(-1, 1) * min(8.0, 3.0 + 3.0 * attempt)
            mid = (s + e) / 2 + nrm * j
            q = _resample([s, mid, e], PATH_STEP)
            inner = q[2:-2]
            if len(inner) and (shapely.contains_xy(ctx["hs"], inner[:, 0], inner[:, 1]).any() or shapely.contains_xy(ctx["lane"], inner[:, 0], inner[:, 1]).any()): continue
            pts = q; break
        if pts is None: continue
        ls = LineString(pts).intersection(ctx["box"].buffer(-0.7))
        parts = [g for g in shapely.get_parts(ls) if g.geom_type == "LineString"]
        if not parts: continue
        ls = max(parts, key=lambda g: g.length)
        if ls.length < 3.0: continue
        out.append(np.asarray(ls.coords))
    ctx["paths"] = out
    return out


def _fence(m, ctx, plot, seed):
    """Wooden posts and two wires around a kitchen garden, with a gap where a path crosses."""
    ring = LineString(list(plot.exterior.coords)); P = ring.length
    if P < 20: return
    gates = []
    for pts in ctx["paths"] or []:
        pl = LineString(pts)
        if pl.distance(ring) > 0.3: continue
        for q in shapely.get_parts(pl.intersection(ring)):
            if q.geom_type == "Point": gates.append(ring.project(q))

    def near_gate(t): return any(min(abs(t - g), P - abs(t - g)) < GATE_R for g in gates)

    def clear(x, y):
        pt = Point(x, y)
        return not ctx["lane"].contains(pt) and not ctx["hs"].contains(pt)

    rr = rng(seed, "fence")
    t = 0.0
    while t < P - 0.5:
        if not near_gate(t):
            p = ring.interpolate(t); x, y = p.x, p.y
            if clear(x, y):
                gz = ground(x, y); a = rr.uniform(0, 2 * math.pi); v = rr.uniform(.82, 1.0)
                m.tube("wood", [[x, y, gz + 0.02], [x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), gz + POST_H]], POST_R, sides=5, color=(v, v * .96, v * .9))
        t += POST_SPACING
    for wz in WIRE_Z:
        run = []
        for i in range(int(P) + 1):
            t = min(i * 1.0, P - 0.01)
            p = ring.interpolate(t); x, y = p.x, p.y
            if near_gate(t) or not clear(x, y):
                if len(run) >= 2: m.tube("metal_dark", run, WIRE_R, sides=4)
                run = []
            else: run.append([x, y, ground(x, y) + wz])
        if len(run) >= 2: m.tube("metal_dark", run, WIRE_R, sides=4)


def _gardens(cell, m, ctx):
    r = rng(cell, "gardens"); n = 0
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        if n >= 6: break
        if not (80 <= b["area"] <= 260): continue
        if r.random() > 0.38: continue
        poly = b.poly()
        plot = poly.buffer(6.5, quad_segs=6)
        if ctx["roadarea"] is not None: plot = plot.difference(ctx["roadarea"])
        plot = plot.difference(ctx["hs"].buffer(1.2)).intersection(ctx["box"].buffer(-3))
        if plot.is_empty: continue
        parts = [g for g in shapely.get_parts(plot) if g.geom_type == "Polygon" and g.area > 1]
        if not parts: continue
        plot = max(parts, key=lambda g: g.area)
        if not (70 <= plot.area <= 1400): continue
        for pts in ctx["paths"] or []:                       # keep the path corridor free of soil
            plot = plot.difference(LineString(pts).buffer(PATH_W / 2 + 0.3))
        parts = [g for g in shapely.get_parts(plot) if g.geom_type == "Polygon" and g.area > 1]
        if not parts: continue
        plot = max(parts, key=lambda g: g.area)
        m.drape("soil", plot, dz=PATH_DZ, step=4.0)
        _fence(m, ctx, plot, (b["id"], round(plot.centroid.x, 1), round(plot.centroid.y, 1)))
        n += 1


def _clotheslines(cell, m, ctx, r):
    made = 0
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        if made >= 2: break
        if not (80 <= b["area"] <= 200): continue
        if r.random() > 0.3: continue
        poly = b.poly(); c = poly.centroid
        best = None
        for line, w in ctx["targets"]:
            d = line.distance(poly)
            if 5.0 < d < PATH_MAX and (best is None or d < best[0]): best = (d, line)
        if best is None: continue
        rp = best[1].interpolate(best[1].project(c))
        dirv = np.array([c.x - rp.x, c.y - rp.y]); L = float(np.hypot(*dirv))
        if L < 1e-6: continue
        dirv /= L
        pos = np.array([c.x, c.y]) + dirv * (8.0 + r.uniform(0, 4.0))
        nrm = np.array([-dirv[1], dirv[0]]); half = 3.0 + r.uniform(0, 1.5)
        A, B = pos - nrm * half, pos + nrm * half

        def ok(p):
            pt = Point(float(p[0]), float(p[1]))
            return ctx["box"].buffer(-4.5).contains(pt) and not ctx["lane"].contains(pt) and not ctx["hs"].contains(pt)

        if not (ok(A) and ok(B)): continue
        za, zb = ground(A[0], A[1]) + LINE_H, ground(B[0], B[1]) + LINE_H
        for p, z in ((A, za), (B, zb)):
            m.tube("wood", [[p[0], p[1], ground(p[0], p[1]) + 0.02], [p[0], p[1], z]], 0.035, sides=5)

        def at(t):
            p = A + (B - A) * t
            return float(p[0]), float(p[1]), za + (zb - za) * t - SAG * math.sin(math.pi * t)

        m.tube("metal_dark", [at(i / 8) for i in range(9)], 0.008, sides=4)
        for k in range(2 + (1 if r.random() < 0.5 else 0)):
            t0 = 0.12 + k * 0.3 + r.uniform(-0.04, 0.04); t1 = min(t0 + r.uniform(0.16, 0.24), 0.92)
            if t1 - t0 < 0.1: continue
            x0, y0, z0 = at(t0); x1, y1, z1 = at(t1); drop = 0.9 + r.uniform(0, 0.15)
            col = PANEL_COLORS[int(r.random() * len(PANEL_COLORS))]
            q = [(x0, y0, z0), (x1, y1, z1), (x1, y1, z1 - drop), (x0, y0, z0 - drop)]
            m.quad("fabric", *q, color=col)
            m.quad("fabric", *q[::-1], color=col)          # two-sided: seen from both sides
        made += 1


def _apron(cell, m, ctx):
    """Worn concrete forecourt along the service road by the corner shop (r2815292)."""
    b = D.by_id.get("r2815292")
    if not b: return
    poly = b.poly()
    strip = None
    for r in RO.drivable():
        line = RO.line(r)
        if line.distance(poly) > 12 or not line.intersects(ctx["box"].buffer(30)): continue
        s = line.buffer(3.0, cap_style=2)
        strip = s if strip is None else strip.union(s)
    if strip is None: return
    apron = strip.difference(poly.buffer(0.4)).intersection(ctx["box"].buffer(-0.5))
    if apron.is_empty or apron.area < 20: return
    m.drape("concrete", apron, dz=PATH_DZ, step=4.0)


def build(cell, m, lod):
    ctx = _ctx(cell)
    for pts in _paths(cell, ctx):
        q = pts if lod == 0 else np.vstack([pts[::2], pts[-1:]])
        m.ribbon("gravel", q, PATH_W, z=lambda xs, ys: ground(xs, ys) + PATH_DZ)
    if lod == 1: return
    r = rng(cell, "yards")
    _gardens(cell, m, ctx)
    _clotheslines(cell, m, ctx, r)
    _apron(cell, m, ctx)


def place(cell):
    """Cars by the shop, bench and bin at the pitch, fruit trees and shrubs in the yards."""
    ctx = _ctx(cell)
    _paths(cell, ctx)
    guards = [Point(p["x"], p["y"]) for k in ("bus_stop", "light_pole", "tree", "shelter", "pole") for p in D.points.get(k, []) if p.get("cell") == cell]
    out, taken = [], []

    def ok(x, y, spacing, vehicles=False):
        pt = Point(x, y)
        if not ctx["box"].buffer(-1.5).contains(pt): return False
        if not vehicles and (RO.in_lane(x, y, 0.8) or ctx["lane"].contains(pt)): return False
        if ctx["hs"].contains(pt): return False
        if any(g.distance(pt) < 4.0 for g in guards): return False
        if any(math.dist((x, y), q) < spacing for q in taken): return False
        return all(LineString(pts).distance(pt) > 1.8 for pts in ctx["paths"])

    # cars parked on the open side of the service road by the shop
    b = D.by_id.get("r2815292")
    if b:
        poly = b.poly(); c = poly.centroid; ymax = poly.bounds[3]
        best = None
        for r in RO.drivable():
            line = RO.line(r)
            if line.distance(poly) > 12 or not line.intersects(ctx["box"].buffer(30)): continue
            target = Point(c.x, ymax + 8)
            p = line.interpolate(line.project(target))
            if best is None or p.distance(target) < best[0]: best = (p.distance(target), line, float(r["width"]), p)
        if best:
            _, line, w, p = best
            q = line.interpolate(min(line.project(p) + 0.5, line.length))
            t = np.array([q.x - p.x, q.y - p.y]); t = t / (np.hypot(*t) or 1)
            n = np.array([-t[1], t[0]])
            if float(np.dot(n, np.array([p.x - c.x, p.y - c.y]))) < 0: n = -n     # away from the shop
            rr = rng(cell, "cars"); names = list(CAR_NAMES); rr.shuffle(names)
            for k in range(5):
                along = (k - 2) * 8.0 + rr.uniform(-1, 1)
                x, y = p.x + t[0] * along + n[0] * (w / 2 + 1.7), p.y + t[1] * along + n[1] * (w / 2 + 1.7)
                if not ok(x, y, 6.0, vehicles=True): continue
                rot = math.degrees(math.atan2(t[1], t[0]))
                out.append(("vehicles/" + names[k], round(x, 2), round(y, 2), round(float(ground(x, y)), 2), round(rot, 1), 1.0))
                taken.append((x, y))
    # bench and bin at the western corner of the football pitch
    pitch = surfaces(cell).get("pitch")
    if pitch is not None and not pitch.is_empty:
        tip = min(pitch.exterior.coords, key=lambda p: p[0])
        c = pitch.centroid
        dirv = np.array([c.x - tip[0], c.y - tip[1]]); dirv = dirv / (np.hypot(*dirv) or 1)
        nx, ny = -dirv[1], dirv[0]
        bx, by = tip[0] + dirv[0] * 3.2, tip[1] + dirv[1] * 3.2
        if ok(bx, by, 0.0):
            out.append(("furniture/bench", round(bx, 2), round(by, 2), round(float(ground(bx, by)), 2), round(math.degrees(math.atan2(dirv[1], dirv[0])), 1), 1.0))
            taken.append((bx, by))
            if ok(bx + nx * 1.8, by + ny * 1.8, 0.0):
                out.append(("furniture/bin_steel", round(bx + nx * 1.8, 2), round(by + ny * 1.8, 2), round(float(ground(bx + nx * 1.8, by + ny * 1.8)), 2), 0.0, 1.0))
                taken.append((bx + nx * 1.8, by + ny * 1.8))
        for s in (-1, 1):                                    # two fruit trees west of the pitch corner
            x, y = tip[0] - dirv[0] * 3.0 + nx * 4.0 * s, tip[1] - dirv[1] * 3.0 + ny * 4.0 * s
            if not ok(x, y, 5.0) or pitch.contains(Point(x, y)): continue
            h = 4.0 + rng(cell, "pitch%d" % s).uniform(0, 1.6)
            out.append(("trees/fruit", round(x, 2), round(y, 2), round(float(ground(x, y)), 2), round(rng(cell, "pitchr%d" % s).uniform(0, 360), 1), round(h / TREE_SCALE, 3)))
            taken.append((x, y))
    # trees and shrubs in the yards
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        r = rng(b["id"], "yard"); poly = b.poly(); c = poly.centroid
        if b["area"] >= 60 and r.random() < 0.6:
            for _ in range(2):
                p = poly.exterior.interpolate(r.random(), normalized=True)
                dirv = np.array([p.x - c.x, p.y - c.y]); L = float(np.hypot(*dirv))
                if L < 1e-6: continue
                dirv /= L; dist = 4.5 + r.uniform(0, 4.5)
                x, y = p.x + dirv[0] * dist, p.y + dirv[1] * dist
                if not ok(x, y, 5.0): continue
                h = 3.6 + r.uniform(0, 2.4)
                out.append(("trees/fruit", round(x, 2), round(y, 2), round(float(ground(x, y)), 2), round(r.uniform(0, 360), 1), round(h / TREE_SCALE, 3)))
                taken.append((x, y))
        if r.random() < 0.4:
            p = poly.exterior.interpolate(r.random(), normalized=True)
            dirv = np.array([p.x - c.x, p.y - c.y]); L = float(np.hypot(*dirv))
            if L > 1e-6:
                dirv /= L; dist = 2.2 + r.uniform(0, 1.8)
                x, y = p.x + dirv[0] * dist, p.y + dirv[1] * dist
                if ok(x, y, 3.0):
                    h = 1.2 + r.uniform(0, 0.9)
                    out.append(("trees/shrub", round(x, 2), round(y, 2), round(float(ground(x, y)), 2), round(r.uniform(0, 360), 1), round(h / SHRUB_SCALE, 3)))
                    taken.append((x, y))
    return out