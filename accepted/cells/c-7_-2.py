"""c-7_-2 Gardova glava West: the villa quarter around Studen kladenez, Kiparis and
Petko voyvoda. Worn paths from the pavements to the doors and garage fronts, concrete
aprons in front of the garages, clothes lines, fenced flower beds, a sandbox and the
benches the park-less streets have never got."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WORN_DZ = .08          # worn dirt over grass/yard: 2 cm above, no flicker
APRON_DZ = .08
FLOWER_DZ = .09
SOIL_TINT = "#b09d7e"
PAV_Z, YARD_Z = .13, .06


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "playground", "parking", "yard", "wood", "grass"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return k
    return None


def z_of(sf, x, y, extra=0.0):
    c = _cls(sf, x, y)
    z = ground(x, y)
    return z + (PAV_Z if c in ("pavement", "path_paved", "cycleway", "steps") else YARD_Z if c else 0.0) + extra


def _nearest(g, x, y):
    if g is None or g.is_empty:
        return None
    p = Point(x, y)
    if g.geom_type == "Polygon":
        return g.exterior.interpolate(g.exterior.project(p))
    return min((q.exterior.interpolate(q.exterior.project(p)) for q in g.geoms), key=lambda q: q.distance(p))


def _blob(cx, cy, rx, ry, r, n=10, wob=.22):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return Polygon(pts)


def _worn(m, a, b, r, w=.85):
    ln = LineString([a, b])
    n = max(2, int(ln.length / 3))
    pts = []
    for i in range(n + 1):
        q = ln.interpolate(ln.length * i / n)
        j = r.uniform(-.5, .5) if 0 < i < n else 0
        nx, ny = -(b[1] - a[1]), (b[0] - a[0])
        nl = math.hypot(nx, ny) or 1
        pts.append((q.x + nx / nl * j, q.y + ny / nl * j))
    g = LineString(pts).buffer(w / 2 + r.uniform(-.1, .15), cap_style=2, join_style=2)
    if g.area > 1:
        m.drape("soil", g, WORN_DZ, 2, SOIL_TINT)


def _front(b):
    e = b.main_edge()
    R_ = b.ring
    p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    return (mx + nx * .7, my + ny * .7)


FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _flowerbed(m, poly, r, lod):
    if lod:
        m.drape("soil", poly, FLOWER_DZ, 2, "#8a6a52")
        return
    m.drape("soil", poly, FLOWER_DZ, 2)
    ring = list(poly.exterior.coords)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False)
    inner = poly.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(8, min(40, int(inner.area / 1.6)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)):
                break
        else:
            continue
        _clump(m, cx, cy, ground(cx, cy) + FLOWER_DZ, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


def _clothes_line(m, x, y, rot, r):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    L = 4.6
    z = ground(x, y)
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.box("wood", (px, py, z + 1.1), (.09, .09, 2.2), rot, "#9c8a6e")
    for h, sag in ((2.05, .12), (1.6, .18)):
        pts = [(x - ca * L / 2, y - sa * L / 2, z + h),
               (x - ca * L / 6, y - sa * L / 6, z + h - sag),
               (x + ca * L / 6, y + sa * L / 6, z + h - sag),
               (x + ca * L / 2, y + sa * L / 2, z + h)]
        m.tube("rail", pts, .006, 4, "#6d7073")
    if r.random() < .8:
        u = r.uniform(-.2, .2)
        bx, by = x + ca * u, y + sa * u
        wdt = r.uniform(.7, 1.1)
        m.quad("fabric", (bx - sa * wdt / 2, by + ca * wdt / 2, z + 1.95), (bx + sa * wdt / 2, by - ca * wdt / 2, z + 1.95),
               (bx + sa * wdt / 2, by - ca * wdt / 2, z + 1.0), (bx - sa * wdt / 2, by + ca * wdt / 2, z + 1.0),
               r.choice(["#c8c2b4", "#a8b0b4", "#c4b49a"]))


def _sandbox(m, cx, cy, z):
    s = 2.0
    for i, (p, q) in enumerate(zip(((cx - s / 2, cy - s / 2), (cx + s / 2, cy - s / 2), (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2)),
                                   ((cx + s / 2, cy - s / 2), (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2), (cx - s / 2, cy - s / 2)))):
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + .16), (math.dist(p, q) + .08, .08, .32),
              math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#9c8a6e")
    m.polygon("sand", [(cx - s / 2 + .05, cy - s / 2 + .05), (cx + s / 2 - .05, cy - s / 2 + .05),
                       (cx + s / 2 - .05, cy + s / 2 - .05), (cx - s / 2 + .05, cy + s / 2 - .05)], z + .26, color="#cbb489")


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "cells")
    box = cell_box(cell)
    pav = sf.get("pavement")
    bs = D.in_cell("buildings", cell)

    # ---- worn paths from the pavement to the doors of the houses and to the garages
    if pav is not None and not pav.is_empty:
        for b in bs:
            if b["kind"] not in ("house", "detached", "garage", "yes") or b["area"] > 400:
                continue
            if r.random() > .6:
                continue
            fx, fy = _front(b)
            if shapely.contains(pav, Point(fx, fy)):
                continue
            q = _nearest(pav, fx, fy)
            if q is None or math.dist((q.x, q.y), (fx, fy)) > 22:
                continue
            if R.in_lane((q.x + fx) / 2, (q.y + fy) / 2, .2):
                continue
            _worn(m, (fx, fy), (q.x, q.y), r, .8)

    # ---- concrete aprons in front of the garages, where the cars stand
    for b in bs:
        if b["kind"] != "garage":
            continue
        e = b.main_edge()
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        g = LineString([(mx, my), (mx + nx * 4.0, my + ny * 4.0)]).buffer(math.dist(p, q) / 2 - .2, cap_style=2, join_style=2)
        c = _cls(sf, mx + nx * 2, my + ny * 2)
        if c not in ("yard", "grass", "parking") or R.in_lane(mx + nx * 2, my + ny * 2, .2):
            continue
        m.drape("paving", g, APRON_DZ, 2, "#b5b1aa")

    # ---- clothes lines, fenced beds and a sandbox in the gardens
    for cx, cy, rot in ((-3122.0, -1980.0, 15), (-3100.0, -1940.0, -60), (-3046.0, -1866.0, 80)):
        c = _cls(sf, cx, cy)
        if c not in ("yard", "grass") or R.in_lane(cx, cy, .4):
            continue
        if any(shapely.contains(b.poly(), Point(cx, cy)) for b in bs):
            continue
        _clothes_line(m, cx, cy, rot, r)
    for cx, cy, rx, ry in ((-3110.0, -1962.0, 2.2, 1.5), (-3030.0, -1846.0, 2.0, 1.4), (-3160.0, -1820.0, 2.2, 1.5)):
        c = _cls(sf, cx, cy)
        if c not in ("yard", "grass") or R.in_lane(cx, cy, .4):
            continue
        if any(shapely.contains(b.poly(), Point(cx, cy)) for b in bs):
            continue
        g = _blob(cx, cy, rx, ry, r, wob=.18).intersection(box.buffer(-1.5))
        if g.is_empty or g.area < 5:
            continue
        _low_fence(m, g, r)
        _flowerbed(m, g.buffer(-.25), r, lod)
    for cx, cy in ((-3126.0, -1976.0), (-3062.0, -1884.0)):
        c = _cls(sf, cx, cy)
        if c not in ("yard", "grass") or R.in_lane(cx, cy, .4):
            continue
        if any(shapely.contains(b.poly().buffer(.3), Point(cx, cy)) for b in bs):
            continue
        _sandbox(m, cx, cy, ground(cx, cy))


def _low_fence(m, poly, r):
    ring = list(poly.exterior.coords)
    if len(ring) < 4:
        return
    ln = LineString(ring + [ring[0]])
    n = max(4, int(ln.length / 1.6))
    z = ground(*poly.representative_point().coords[0])
    qs = [ln.interpolate(ln.length * i / n) for i in range(n)]
    for q in qs:
        m.box("wood", (q.x, q.y, z + .45), (.06, .06, .9), 0, "#8d7a5e")
    for h in (.35, .7):
        m.tube("rail", [[q.x, q.y, z + h] for q in qs + [qs[0]]], .008, 4, "#77797a")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "cells2")
    bs = D.buildings
    fit = [Polygon(a["ring"], a.get("holes") or ()) for a in D.in_cell("areas", cell) if a["kind"] == "leisure=fitness_station"]

    def ok(x, y):
        return not R.in_lane(x, y, .25) and not any(shapely.contains(b.poly().buffer(-.3), Point(x, y)) for b in bs if b["cell"] == cell)

    def z(x, y):
        return z_of(sf, x, y)

    # benches: one by the fitness station, one at the shop front, one on Studen kladenez
    if fit:
        c = fit[0].representative_point()
        for dx, dy, rot in ((2.2, 1.6, 140), (-2.0, -1.8, -40)):
            x, y = c.x + dx, c.y + dy
            if ok(x, y):
                yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    for x, y, rot, nm in ((-3190.0, -1952.0, 90, "bench"), (-3134.0, -1852.0, 0, "bench"), (-3052.0, -1930.0, 20, "bench")):
        if ok(x, y):
            yield f"furniture/{nm}", x, y, z(x, y), rot, r.uniform(.95, 1.05)
    # a bin by the shop and a picnic table in a garden
    for x, y, nm in ((-3188.0, -1958.0, "bin_steel"), (-3106.0, -1946.0, "picnic_table")):
        if ok(x, y):
            yield f"furniture/{nm}", x, y, z(x, y), r.uniform(0, 360), 1.0