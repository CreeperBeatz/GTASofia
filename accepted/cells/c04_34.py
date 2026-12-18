"""Cell c04_34 - village-style suburb at the SW edge of Moderno predgradie (Sofia).

Low single/two-floor houses with deep gardens, garage colonies, dirt side streets
(Светла, 361-ва) and one wider street (Стефан Дуньов) cutting diagonally. The generic
modules leave the ground empty between the houses, so this file adds what a person
here recognises: broken garden fences along the kerb, worn dirt paths across the
lawns, clothes lines and vegetable plots in the side yards, gravel aprons in front
of the garages, wood stacks, benches and bins under the trees, a few yard cars.
Nothing invented on the roads or inside buildings; heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c04_34"
BX = cell_box(CELL)
IN_CELL = BX.buffer(-0.5)

METAL = "#6f7a72"          # galvanised pipe fence, sun-faded green-grey
WOODF = "#8a7458"          # weathered pickets
RAIL = "#7c8288"


def _classes():
    sf = surfaces(CELL)
    order = ["building", "carriageway", "tram_bed", "water", "pavement", "path_paved",
             "path_unpaved", "parking", "pitch", "playground", "yard", "bare", "industrial",
             "flowerbed", "grass", "wood"]
    out = []
    for k in order:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            shapely.prepare(g)
            out.append((k, g))
    return out


_CLS = None


def cls_at(x, y):
    global _CLS
    if _CLS is None:
        _CLS = _classes()
    for k, g in _CLS:
        if g.contains(Point(x, y)):
            return k
    return None


def ok_spot(x, y, want=None):
    """Free spot: inside the cell, out of the traffic lanes, out of the buildings."""
    if not IN_CELL.contains(Point(x, y)):
        return False
    if R.in_lane(x, y):
        return False
    c = cls_at(x, y)
    if c in ("building", "carriageway", "pavement", "tram_bed", "water"):
        return False
    if want is not None and c != want:
        return False
    return True


def _fence(m, pts, kind, r):
    """Broken garden fence along a polyline: pipe posts + two rails, or pickets."""
    pts = [p for p in pts if IN_CELL.contains(Point(*p))]
    if len(pts) < 2:
        return
    line = LineString(pts)
    L = line.length
    if L < 2:
        return
    step = 2.6 if kind == "metal" else 2.2
    n = max(2, int(L / step) + 1)
    posts = [line.interpolate(L * i / (n - 1)) for i in range(n)]
    posts = [p for p in posts if ok_spot(p.x, p.y)]
    if len(posts) < 2:
        return
    h = 1.15 if kind == "metal" else 1.25
    for p in posts:
        z = ground(p.x, p.y)
        m.box("metal" if kind == "metal" else "wood", (p.x, p.y, z + h / 2), (.07, .07, h), 0,
              METAL if kind == "metal" else WOODF, bottom=False)
    for a, b in zip(posts[:-1], posts[1:]):
        if not ok_spot((a.x + b.x) / 2, (a.y + b.y) / 2):
            continue
        za, zb = ground(a.x, a.y), ground(b.x, b.y)
        for hh in (h - .12, h * .55):
            m.tube("metal_dark" if kind == "metal" else "wood",
                   [(a.x, a.y, za + hh), (b.x, b.y, zb + hh)], .022 if kind == "metal" else .03, 4,
                   RAIL if kind == "metal" else WOODF)
        if kind == "wood":                                   # pickets, spaced like real boards
            d = shapely.LineString([a, b]); Ld = d.length
            k = max(1, int(Ld / .30))
            for i in range(k):
                q = d.interpolate(Ld * (i + .5) / k)
                z = ground(q.x, q.y)
                ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
                m.box("wood", (q.x, q.y, z + h / 2 - .05), (.13, .03, h - .1), ang, WOODF, bottom=False)


def _clothesline(m, a, b, r):
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], z + 1.1), (.08, .08, 2.2), 0, "#7b6a50", bottom=False)
    m.tube("metal_dark", [(a[0], a[1], za + 2.05), (b[0], b[1], zb + 2.05)], .008, 4, "#c9c9c9")
    m.tube("metal_dark", [(a[0], a[1], za + 1.75), (b[0], b[1], zb + 1.75)], .008, 4, "#c9c9c9")
    line = LineString([a, b]); L = line.length
    n = max(2, int(L / 1.6))
    cols = ["#b9c2b0", "#c9b896", "#a3c6d6", "#cf8f86", "#e6dcc4"]
    for i in range(n):
        if r.random() < .35:
            continue
        q = line.interpolate(L * (i + .5) / n)
        z = ground(q.x, q.y)
        hh = .8 + r.random() * .5
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.quad("fabric", (q.x - .35 * math.cos(math.radians(ang)), q.y - .35 * math.sin(math.radians(ang)), z + 1.7),
               (q.x + .35 * math.cos(math.radians(ang)), q.y + .35 * math.sin(math.radians(ang)), z + 1.7),
               (q.x + .3 * math.cos(math.radians(ang)), q.y + .3 * math.sin(math.radians(ang)), z + 1.7 - hh),
               (q.x - .3 * math.cos(math.radians(ang)), q.y - .3 * math.sin(math.radians(ang)), z + 1.7 - hh),
               r.choice(cols))


def _bed(m, c, along, r):
    """Small fenced vegetable plot: soil, low wooden kerb, two rows of greens."""
    along = math.radians(along)
    u = (math.cos(along), math.sin(along)); v = (-u[1], u[0])
    ring = [(c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t)
            for s, t in ((-1.4, -1.0), (1.4, -1.0), (1.4, 1.0), (-1.4, 1.0))]
    if not all(ok_spot(*x) for x in ring):
        return
    z = ground(c[0], c[1])
    m.shape("soil", shapely.Polygon(ring), z + .04, "#8a7458")
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + .1),
              (math.dist(p, q), .06, .14), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#7b6a50", bottom=False)
    for k in (-.5, .5):
        q = (c[0] + v[0] * k, c[1] + v[1] * k)
        m.quad("grass", (q[0] - u[0] * 1.2, q[1] - u[1] * 1.2, z + .16), (q[0] + u[0] * 1.2, q[1] + u[1] * 1.2, z + .16),
               (q[0] + u[0] * 1.2 + v[0] * .3, q[1] + u[1] * 1.2 + v[1] * .3, z + .16),
               (q[0] - u[0] * 1.2 + v[0] * .3, q[1] - u[1] * 1.2 + v[1] * .3, z + .16), "#6d8a4e")


def build(cell, m, lod):
    if lod:
        return                                             # lod 1: nothing extra, the town reads from afar
    r = rng(cell, "details")
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes", "apartments")]
    roads = [rr for rr in D.in_cell("roads", cell) if rr["kind"] in ("residential", "service")]

    # ---- broken fence lines behind the pavement of every street
    for road in roads:
        line = R.line(road)
        halfw = (road.get("width") or 6) / 2 + 3.3
        L = line.length
        for side in (1, -1):
            run = []
            for s in [x * 5.0 for x in range(int(L / 5.0) + 1)]:
                p = line.interpolate(min(s, L))
                tang = shapely.LineString([line.interpolate(max(0, s - 1)), line.interpolate(min(L, s + 1))])
                ta = tang.bounds
                dx, dy = ta[2] - ta[0], ta[3] - ta[1]
                ln = math.hypot(dx, dy) or 1
                nx, ny = -dy / ln, dx / ln
                q = (p.x + nx * side * halfw, p.y + ny * side * halfw)
                if IN_CELL.contains(Point(*q)) and ok_spot(*q) and r.random() >= .45:
                    run.append(q)
                else:
                    if len(run) > 1:
                        _fence(m, run, r.choice(["metal", "wood", "metal"]), r)
                    run = []
            if len(run) > 1:
                _fence(m, run, r.choice(["metal", "wood", "metal"]), r)

    # ---- worn dirt paths across the open lawns (desire lines between houses, trees, stops)
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell]
    sf = surfaces(cell)
    for k in ("grass",):
        g = sf.get(k)
        if g is None:
            continue
        for poly in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            if poly.area < 350:
                continue
            rr = rng(poly.wkt[:40], "path")
            for _ in range(2):
                pts = [p for p in trees if poly.contains(Point(p["x"], p["y"]))]
                if len(pts) < 2:
                    continue
                a, b2 = rr.sample(pts, 2)
                if a is b2:
                    continue
                pl = LineString([(a["x"], a["y"]), (b2["x"], b2["y"])])
                if R.in_lane(*pl.interpolate(.5).coords[0]):
                    continue
                band = pl.buffer(.55)
                if any(band.intersects(b.poly().buffer(-.3)) for b in D.buildings if b["cell"] == cell):
                    continue
                m.drape("soil", band, .03, 2.0, "#a89778")

    # ---- side yards: clothes lines, vegetable plots, wood stacks, barrels
    for b in houses:
        rr = rng(b["id"], "yard")
        edges = [e for e in b["edges"] if e["party"] < .5 and e["len"] > 4]
        if not edges:
            continue
        e = rr.choice(edges)
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
        nrm = (e["normal"][0], e["normal"][1])
        if rr.random() < .5:
            a = (mid[0] + nrm[0] * 3.5 - ux * 2.5, mid[1] + nrm[1] * 3.5 - uy * 2.5)
            bpt = (mid[0] + nrm[0] * 3.5 + ux * 2.5, mid[1] + nrm[1] * 3.5 + uy * 2.5)
            midp = ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2)
            if ok_spot(*a) and ok_spot(*bpt) and ok_spot(*midp):
                _clothesline(m, a, bpt, rr)
        elif rr.random() < .5:
            c = (mid[0] + nrm[0] * 6.0, mid[1] + nrm[1] * 6.0)
            if ok_spot(*c):
                _bed(m, c, math.degrees(math.atan2(uy, ux)), rr)
        if rr.random() < .25:
            c = (mid[0] + nrm[0] * 4.5 + ux * (rr.random() - .5) * 6, mid[1] + nrm[1] * 4.5 + uy * (rr.random() - .5) * 6)
            e2 = (c[0] - 1.2 * nrm[0], c[1] - 1.2 * nrm[1])
            if ok_spot(*c) and ok_spot(*e2):
                ang = math.degrees(math.atan2(nrm[1], nrm[0])) + 90
                for k in range(4):
                    m.box("wood", (c[0] - k * .36 * nrm[0], c[1] - k * .36 * nrm[1], ground(c[0], c[1]) + .18 + (k % 2) * .34),
                          (1.0, .34, .32), ang, "#7b6a50", bottom=False)

    # ---- garage colonies: gravel apron in front of the doors, a barrel or a wood stack
    for b in [x for x in D.in_cell("buildings", cell) if x["kind"] in ("garage", "shed")]:
        rr = rng(b["id"], "gar")
        e = b.main_edge()
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nrm = e["normal"]
        ring = [(p[0] + nrm[0] * .3, p[1] + nrm[1] * .3), (q[0] + nrm[0] * .3, q[1] + nrm[1] * .3),
                (q[0] + nrm[0] * 3.6, q[1] + nrm[1] * 3.6), (p[0] + nrm[0] * 3.6, p[1] + nrm[1] * 3.6)]
        if all(IN_CELL.contains(Point(*x)) and not R.in_lane(*x) for x in ring):
            m.drape("gravel", shapely.Polygon(ring), .02, 2.0, "#a99c82")
        if rr.random() < .6:
            c = (q[0] + nrm[0] * 1.2, q[1] + nrm[1] * 1.2)
            if ok_spot(*c):
                m.tube("metal_dark", [(c[0], c[1], ground(*c)), (c[0], c[1], ground(*c) + .95)], .34, 8, "#5d666c")


def place(cell):
    """Props that belong to this place: benches and bins under the trees, yard cars,
    fruit trees behind the houses, two telecom cabinets at the kerb."""
    r = rng(cell, "place")
    sf = surfaces(cell)
    grass = sf.get("grass")
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell and (t.get("crown") or 0) >= 8]
    # benches + a bin under the big trees of the open lawns
    if grass is not None:
        spots = [t for t in trees if grass.contains(Point(t["x"], t["y"]))]
        rr = r
        for t in spots[:14]:
            if rr.random() < .30:
                x = t["x"] + rr.uniform(-3, 3); y = t["y"] + rr.uniform(-3, 3)
                if ok_spot(x, y):
                    yield "furniture/bench", x, y, ground(x, y), rr.uniform(0, 360), 1.0
        for t in spots[:6]:
            if rr.random() < .4:
                x = t["x"] + rr.uniform(-2.5, 2.5); y = t["y"] + rr.uniform(-2.5, 2.5)
                if ok_spot(x, y):
                    yield "furniture/bin_steel", x, y, ground(x, y), rr.uniform(0, 360), 1.0
    # yard cars: parked in the front garden, off the lane
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes"):
            continue
        rr = rng(b["id"], "car")
        if rr.random() > .30:
            continue
        e = b.main_edge()
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nrm = e["normal"]
        c = ((p[0] + q[0]) / 2 + nrm[0] * 4.0, (p[1] + q[1]) / 2 + nrm[1] * 4.0)
        if not ok_spot(*c):
            continue
        ang = math.degrees(math.atan2(nrm[1], nrm[0])) + 90 + rr.uniform(-12, 12)
        yield rr.choice(["vehicles/hatch", "vehicles/punto", "vehicles/logan", "vehicles/wagon", "vehicles/saloon", "vehicles/compact"]), \
            c[0], c[1], ground(*c), ang, 1.0
    # fruit trees in the side yards
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "house":
            continue
        rr = rng(b["id"], "fruit")
        if rr.random() > .22:
            continue
        edges = [e for e in b["edges"] if e["party"] < .5 and e["len"] > 4]
        if not edges:
            continue
        e = rr.choice(edges); i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nrm = e["normal"]
        c = ((p[0] + q[0]) / 2 + nrm[0] * 7.5, (p[1] + q[1]) / 2 + nrm[1] * 7.5)
        if ok_spot(*c):
            yield "trees/fruit", c[0], c[1], ground(*c), rr.uniform(0, 360), .8
    # telecom cabinets at the kerb of the main street
    for x, y in ((-845, 5330), (-908, 5316), (-866, 5222)):
        if ok_spot(x, y):
            yield "furniture/cabinet", x, y, ground(x, y), 0, 1.0