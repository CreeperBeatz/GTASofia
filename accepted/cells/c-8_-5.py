"""c-8_-5 Gardova glava West: the Diplomatic club Boyana on Vasil Chekalarov, the bend of
Panaramen path and the cobbled Petko voyvoda. Club yard with parking, entrance landing,
driveways to the houses, two little fenced gardens, benches under the trees."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

BOX = cell_box("c-8_-5")                       # -3400,-2600 .. -3200,-2400


def _roads(cell):
    out = []
    for c in (cell, "c-7_-5", "c-9_-5", "c-8_-4", "c-8_-6", "c-9_-6"):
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
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 0.6:
        return
    d /= L; n = np.array([-d[1], d[0]]) * (w / 2)
    _drape(m, mat, Polygon([a - n, b - n, b + n, a + n]), dz)


def _driveway(m, b, roads, r):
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
    _drape(m, "paving" if r.random() < 0.6 else "gravel", Polygon([a - n, e - n, e + n, a + n]), 0.14, 2.0)


def _apron(m, b, roads, wide=3.8):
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
    L = min(gap - 0.9, 5.0)                      # stop well before the traffic lane
    t = np.array([-n[1], n[0]]) * (wide / 2)
    a2 = mid + n * 0.35; b2 = mid + n * (0.35 + L)
    _drape(m, "paving", Polygon([a2 - t, b2 - t, b2 + t, a2 + t]), 0.14, 2.0)
    return mid + n * (0.35 + L * 0.6)


def _garden(m, x0, y0, x1, y1):
    _drape(m, "soil", box(x0, y0, x1, y1), 0.10, 2.0)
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


def build(cell, m, lod):
    if lod != 0:
        return
    roads = _roads(cell)

    # ---- the club: landing at the entrance, gravel parking in the back yard (clear of the two sheds)
    club = D.by_id["w226221107"]
    _apron(m, club, roads, wide=6.0)
    _drape(m, "gravel", box(-3397.0, -2597.0, -3365.0, -2589.5), 0.12, 4.0)

    # ---- driveways to the houses, landings at the two apartment blocks
    for b in D.in_cell("buildings", cell):
        if b["levels"] <= 3 and (b["area"] or 0) <= 460 and b["kind"] in ("house", "yes", "detached", "residential"):
            _driveway(m, b, roads, rng(b["id"], "drive"))
    for bid in ("w394223500", "w170844933", "w176780006"):
        _apron(m, D.by_id[bid], roads)

    # ---- two little fenced gardens (spots verified clear of lanes and walls)
    _garden(m, -3398.0, -2534.0, -3388.0, -2526.0)
    _garden(m, -3212.0, -2448.0, -3204.0, -2440.0)

    # ---- one clothes line in the gap between two houses west of the club
    ax, ay, bx, by = -3244.0, -2482.6, -3236.5, -2482.0
    za = float(ground(ax, ay)) + 1.75; zb = float(ground(bx, by)) + 1.75
    m.box("metal_dark", (ax, ay, za - 0.85), (0.06, 0.06, 1.7), bottom=False)
    m.box("metal_dark", (bx, by, zb - 0.85), (0.06, 0.06, 1.7), bottom=False)
    m.quad("metal_dark", (ax, ay, za), (bx, by, zb), (bx, by, zb - 0.03), (ax, ay, za - 0.03))


def place(cell):
    r = rng(cell, "props")
    gy = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    # cars in the club yard, noses to the shed wall
    for x in (-3391.0, -3384.5, -3378.0, -3371.5):
        if not R.in_lane(x, -2593.0, 0.3):
            yield r.choice(["vehicles/hatch", "vehicles/logan", "vehicles/saloon", "vehicles/merc", "vehicles/q7"]), x, -2593.0, gy(x, -2593.0, 0.02), 90.0 + r.uniform(-6, 6), 1.0

    # benches and bins by the road in front of the club (spots verified out of the lane)
    for x, y, rot in ((-3366.5, -2557.5, 20.0), (-3347.0, -2557.5, 35.0)):
        if not R.in_lane(x, y, 0.5):
            yield "furniture/bench_iron", x, y, gy(x, y), rot, 1.0
    for x, y in ((-3363.5, -2551.5), (-3356.0, -2560.5)):
        if not R.in_lane(x, y, 0.5):
            yield "furniture/bin_steel", x, y, gy(x, y), r.uniform(0, 360), 1.0

    # bikes at the club entrance, on the paved landing
    for x, y in ((-3372.0, -2557.2), (-3370.6, -2556.4)):
        if not R.in_lane(x, y, 0.4):
            yield "furniture/bike_rack", x, y, gy(x, y, 0.15), 0.0, 1.0

    # a table in the club yard
    if not R.in_lane(-3383.0, -2596.5, 0.4):
        yield "furniture/picnic_table", -3383.0, -2596.5, gy(-3383.0, -2596.5), 12.0, 1.0

    # shrubs in the two gardens
    for x, y in ((-3396.6, -2532.6), (-3390.3, -2527.3), (-3395.5, -2527.0),
                 (-3210.5, -2446.5), (-3206.0, -2441.5)):
        yield "trees/shrub" if r.random() < 0.6 else "trees/shrub_b", x, y, gy(x, y), r.uniform(0, 360), r.uniform(0.8, 1.3)