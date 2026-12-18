"""c-7_-4 Gardova glava West: villa streets Bukara / tis / Brashlyan, school yard with a pitch,
two public pitches, a garage row. Worn paths people really take, driveways to the houses,
a railed school yard, small fenced gardens, benches under the trees, a waste collection point."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

BOX = cell_box("c-7_-4")                       # -3200,-2400 .. -3000,-2200


def _roads(cell):
    """ drivable lines near this cell, incl. neighbours (houses at the edge join streets beyond) """
    out = []
    for c in (cell, "c-6_-4", "c-8_-4", "c-7_-3", "c-7_-5", "c-6_-5", "c-8_-5"):
        try:
            rs = D.in_cell("roads", c)
        except Exception:
            rs = []
        for r in rs:
            if r.get("kind") in ("footway", "steps", "cycleway") or r.get("tunnel"):
                continue
            ln = LineString([p[:2] for p in r["pts"]])
            if ln.distance(BOX) < 80:
                out.append((ln, float(r.get("width") or 6.0)))
    return out


def _drape(m, mat, poly, dz, step=2.0):
    if poly.is_empty or poly.area < 0.5:
        return
    if not BOX.buffer(-0.8).contains(poly):
        return
    m.drape(mat, poly, dz, step)


def _strip(m, mat, a, b, w, dz):
    """a worn path from a to b, width w, draped on the ground"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 0.6:
        return
    d /= L; n = np.array([-d[1], d[0]]) * (w / 2)
    ring = [a - n, b - n, b + n, a + n]
    _drape(m, mat, Polygon(ring), dz)


def _fence(m, pts, h=1.5, post="metal_dark", rail="metal_dark", wire=False):
    """posts every ~2.6 m following the ground, two horizontal rails (flat quads, both faces)"""
    pts = [np.asarray(p, float) for p in pts]
    zs = [float(ground(*p)) for p in pts]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = float(np.hypot(*(b - a)))
        if L < 0.2:
            continue
        n = int(max(1, round(L / 2.6)))
        for k in range(n + 1):
            if i and k == 0:
                continue
            t = k / n
            p = a + (b - a) * t
            z = zs[i] + (zs[i + 1] - zs[i]) * t
            m.box(post, (p[0], p[1], z + h / 2 - 0.05), (0.08, 0.08, h), bottom=False)
        for hz in ((0.5, 0.95) if not wire else (0.45, 0.85)):
            th = 0.10 if not wire else 0.05
            for s in (-0.02, 0.02):
                m.quad(rail, (a[0] + s, a[1] - s, zs[i] + hz), (b[0] + s, b[1] - s, zs[i + 1] + hz),
                       (b[0] + s, b[1] - s, zs[i + 1] + hz + th), (a[0] + s, a[1] - s, zs[i] + hz + th))


def _garden(m, x0, y0, x1, y1, r):
    """one flat's small plot: soil bed, low wooden posts with wire"""
    poly = box(x0, y0, x1, y1)
    _drape(m, "soil", poly, 0.10, 2.0)
    zc = float(ground((x0 + x1) / 2, (y0 + y1) / 2))
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for i in range(len(pts) - 1):
        a = np.asarray(pts[i], float); b = np.asarray(pts[i + 1], float)
        L = float(np.hypot(*(b - a))); n = int(max(1, round(L / 2.2)))
        for k in range(n + 1):
            if i and k == 0:
                continue
            t = k / n; p = a + (b - a) * t
            m.box("wood", (p[0], p[1], ground(*p) + 0.42), (0.09, 0.09, 0.85), bottom=False)
        for hz in (0.45, 0.8):
            for s in (-0.015, 0.015):
                m.quad("metal_dark", (a[0] + s, a[1] - s, ground(*a) + hz), (b[0] + s, b[1] - s, ground(*b) + hz),
                       (b[0] + s, b[1] - s, ground(*b) + hz + 0.05), (a[0] + s, a[1] - s, ground(*a) + hz + 0.05))


def _driveway(m, b, roads, r):
    """a short concrete / gravel drive from the street edge to the house"""
    poly = Polygon(b["ring"])
    best = None
    for ln, w in roads:
        p = ln.interpolate(ln.project(poly.centroid))
        d = float(poly.exterior.distance(Point(p)))
        if best is None or d < best[0]:
            best = (d, ln, w, p)
    d, ln, w, p = best
    if not (4.0 < d < 36.0):
        return
    p = np.array([p.x, p.y])
    q = poly.exterior.interpolate(poly.exterior.project(Point(p)))
    q = np.array([q.x, q.y])
    v = q - p; L = float(np.hypot(*v))
    if L < 1.0:
        return
    v /= L
    s0 = w / 2 + 1.9
    if L - s0 < 1.4:
        return
    n = np.array([-v[1], v[0]]) * 1.15
    a = p + v * s0; e = q - v * 0.35
    ring = [a - n, e - n, e + n, a + n]
    _drape(m, "paving" if r.random() < 0.6 else "gravel", Polygon(ring), 0.14, 2.0)


def _apron(m, b, roads, r):
    """paved landing in front of an entrance that faces a street"""
    try:
        e = b.main_edge()
    except Exception:
        return
    if e.get("party", 0) > 0.5:
        return
    i = e["i"]; Rg = b["ring"]
    a = np.asarray(Rg[i], float); bq = np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (a + bq) / 2
    n = np.asarray(e["normal"], float); n = n / (np.hypot(*n) or 1)
    if np.dot(n, mid - np.asarray(b["centre"], float)) < 0:
        n = -n
    gap = None
    for ln, w in roads:
        if ln.distance(Point(mid)) < 60:
            g = float(ln.distance(Point(mid))) - w / 2
            gap = g if gap is None else min(gap, g)
    if gap is None or not (1.2 < gap < 14.0):
        return
    L = min(gap - 0.5, 4.5)
    t = np.array([-n[1], n[0]]) * 1.9
    a2 = mid + n * 0.35; b2 = mid + n * (0.35 + L)
    ring = [a2 - t, b2 - t, b2 + t, a2 + t]
    _drape(m, "paving", Polygon(ring), 0.14, 2.0)


def _school_fence(m, cell):
    """Rail fence around the open part of the school yard (the amenity=school area minus the
    school building, plus any pitch inside it). Boundary points that would stand in a traffic
    lane or touch a building are skipped, which leaves the gates where the yard meets streets."""
    areas = [a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=school"]
    if not areas:
        return
    a0 = areas[0]
    yard = Polygon(a0["ring"], a0.get("holes"))
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=pitch":
            p = Polygon(a["ring"], a.get("holes"))
            if yard.contains(p.centroid):
                yard = yard.union(p)
    try:
        yard = yard.difference(D.by_id["w170845222"].poly())
    except Exception:
        pass
    bx = D.cells[cell]["bounds"]
    yard = yard.intersection(shapely.box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 0.8, bx[3] + 0.8))   # the area reaches into c-7_-3
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2)
                              for r in R.drivable() if R.line(r).intersects(near) and not r["tunnel"] and not r["bridge"]]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e7, 1e7)])
    for g in getattr(yard, "geoms", [yard]):
        if g.is_empty or g.area < 20:
            continue
        ring = g.exterior
        c = g.centroid
        n = max(8, int(ring.length / 1.2))
        pts = [ring.interpolate(i * ring.length / n) for i in range(n + 1)]   # last == first closes the loop
        run = []
        for p in pts:
            v = np.array([c.x - p.x, c.y - p.y])
            L = float(np.hypot(*v))
            q = shapely.Point(p.x + (v[0] / L * 0.9 if L > 0.1 else 0), p.y + (v[1] / L * 0.9 if L > 0.1 else 0))
            if lane.distance(q) > 0.35 and hs.distance(q) > 0.35:
                run.append((q.x, q.y))
            elif len(run) > 1:
                _fence(m, run)
                run = []
        if len(run) > 1:
            _fence(m, run)


def build(cell, m, lod):
    if lod != 0:
        return
    r = rng(cell, "details")
    roads = _roads(cell)

    # ---- school yard: rail fence computed around the real yard area, gates where it meets streets
    _school_fence(m, cell)
    _strip(m, "paving", (-3054.0, -2222.0), (-3034.0, -2224.0), 1.8, 0.14)
    _strip(m, "paving", (-3025.0, -2236.5), (-3025.0, -2230.0), 1.6, 0.14)

    # ---- worn paths to the two public pitches and a bench spot between road and pitch
    _strip(m, "gravel", (-3120.0, -2243.0), (-3120.0, -2238.8), 1.5, 0.10)
    _strip(m, "gravel", (-3095.0, -2250.5), (-3095.0, -2246.6), 1.5, 0.10)
    _strip(m, "gravel", (-3119.0, -2243.6), (-3096.0, -2249.6), 1.3, 0.10)

    # ---- garage row: paved yard in front, waste collection point on Bukara
    g = D.by_id["w177105302"]
    gp = Polygon(g["ring"]); gg = np.array([gp.centroid.x, gp.centroid.y])
    ln, w = min(((ln, w) for ln, w in roads), key=lambda t: t[0].distance(Point(gg)))
    p = ln.interpolate(ln.project(Point(gg))); p = np.array([p.x, p.y])
    v = p - gg; v /= np.hypot(*v)
    a = gg + v * 3.0; bq = p - v * (w / 2 + 0.6)
    t = np.array([-v[1], v[0]]) * 5.0
    ring = [a - t, bq - t, bq + t, a + t]
    _drape(m, "paving", Polygon(ring), 0.13, 2.0)
    cp = np.array([-3098.0, -2331.5])
    _drape(m, "gravel", box(cp[0] - 2.4, cp[1] - 1.4, cp[0] + 2.4, cp[1] + 1.4), 0.12, 2.0)

    # ---- driveways and entrance aprons
    for b in D.in_cell("buildings", cell):
        if b["levels"] <= 3 and (b["area"] or 0) <= 420 and b["kind"] in ("house", "yes", "detached", "apartments", "residential"):
            _driveway(m, b, roads, rng(b["id"], "drive"))
    for bid in ("w177105276", "w170845123", "w177105290", "w170845161", "w394222122", "w170844969", "w177105303"):
        _apron(m, D.by_id[bid], roads, r)

    # ---- small fenced gardens beside three houses (spots verified clear of lanes and walls)
    _garden(m, -3124.5, -2287.0, -3116.5, -2279.5, r)
    _garden(m, -3046.0, -2361.0, -3040.0, -2355.0, r)
    _garden(m, -3171.0, -2291.0, -3165.0, -2285.0, r)

    # ---- clothes lines between two houses on Bukara
    for (ax, ay), (bx, by) in (((-3112.0, -2340.0), (-3116.3, -2337.5)), ((-3150.0, -2328.0), (-3146.5, -2324.5))):
        za = float(ground(ax, ay)) + 1.75; zb = float(ground(bx, by)) + 1.75
        m.box("metal_dark", (ax, ay, za - 0.85), (0.06, 0.06, 1.7), bottom=False)
        m.box("metal_dark", (bx, by, zb - 0.85), (0.06, 0.06, 1.7), bottom=False)
        m.quad("metal_dark", (ax, ay, za), (bx, by, zb), (bx, by, zb - 0.03), (ax, ay, za - 0.03))


def place(cell):
    r = rng(cell, "props")
    gy = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    # school yard: bikes at the gate, benches, drinking fountain
    for i, yy in enumerate((-2226.0, -2224.2, -2222.4, -2218.0)):
        x, y = -3052.6, yy
        if not R.in_lane(x, y, 0.4):
            yield "furniture/bike_rack", x, y, gy(x, y), 90.0, 1.0
    for x, y, rot in ((-3046.0, -2231.0, 180.0), (-3038.0, -2225.5, 90.0), (-3012.0, -2230.0, 0.0)):
        if not R.in_lane(x, y, 0.4):
            yield "furniture/bench_iron", x, y, gy(x, y), rot, 1.0
    yield "furniture/drinking_fountain", -3053.4, -2224.6, gy(-3053.4, -2224.6), 180.0, 1.0

    # pitches: bench and a table where the parents watch
    for x, y, rot, nm in ((-3088.5, -2248.8, 65.0, "furniture/bench_iron"), (-3112.0, -2250.5, 100.0, "furniture/bench"),
                          (-3100.0, -2246.0, 20.0, "furniture/picnic_table")):
        if not R.in_lane(x, y, 0.5):
            yield nm, x, y, gy(x, y), rot, 1.0

    # waste collection point on Bukara
    yield "furniture/container", -3099.2, -2331.2, gy(-3099.2, -2331.2), -12.0, 1.0
    yield "furniture/container_green", -3096.6, -2331.8, gy(-3096.6, -2331.8), -12.0, 1.0

    # shrubs in the three little gardens
    for x, y in ((-3123.0, -2286.0), (-3118.0, -2281.0), (-3122.5, -2280.5),
                 (-3044.8, -2359.6), (-3041.5, -2356.3), (-3045.0, -2356.0),
                 (-3169.8, -2289.6), (-3166.3, -2286.3)):
        yield "trees/shrub" if r.random() < 0.6 else "trees/shrub_b", x, y, gy(x, y), r.uniform(0, 360), r.uniform(0.8, 1.3)

    # cars in the garage yard, nose out to the street
    for x, y in ((-3182.5, -2309.5), (-3177.5, -2310.0), (-3172.5, -2310.5)):
        if not R.in_lane(x, y, 0.3):
            yield r.choice(["vehicles/hatch", "vehicles/logan", "vehicles/saloon", "vehicles/punto"]), x, y, gy(x, y, 0.02), -11.0, 1.0