"""c-7_02: Evliya Chelebi and Lyublyana: the old village row of the 1950-60s, brick and
panel blocks of the 60-90s, 2000s flats, three small restaurants, garage rows and a
playground. Own details: worn footpaths from the gates, paved forecourts in front of the
blocks, soil flowerbeds along the old house fronts, garage aprons, a path to the
playground and the bus stop, clothes lines in the yards."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

GRAYS = ("#d8d2c6", "#cfc8ba", "#c6bfae", "#d2ccc0")
FLOWERS = ("#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a")
CLOTH = ("#b0562e", "#31588c", "#d9d2c0", "#3c6e46", "#8a4a3a", "#7c7e7e")


def _free(cell, sf):
    keys = ("grass", "yard", "bare", "wood", "path_paved", "path_unpaved", "pavement", "industrial", "parking", "playground")
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    u = unary_union(g).intersection(cell_box(cell)) if g else Polygon()
    shapely.prepare(u)
    return u


def _ray(free, pav, start, nx, ny, maxt=16.0, step=0.6):
    pts = [tuple(start)]
    t = 0.0
    while t < maxt:
        t += step
        x, y = start[0] + nx * t, start[1] + ny * t
        p = Point(x, y)
        if not free.contains(p):
            break
        pts.append((x, y))
        if pav.distance(p) < 0.9:
            break
    return pts


def _strip(m, pts, w, mat, dz, tint):
    if len(pts) < 2:
        return
    m.drape(mat, LineString(pts).buffer(w, cap_style=2, join_style=1), dz, 2.0, tint)


def _worn(m, pts, w, r):
    if r is None or len(pts) < 3:
        _strip(m, pts, w, "gravel", 0.035, GRAYS[0] if r is None else r.choice(GRAYS))
        return
    a, b = pts[1], pts[-1]
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    off = r.uniform(-0.9, 0.9)
    mid = ((a[0] + b[0]) / 2 - (b[1] - a[1]) / d * off, (a[1] + b[1]) / 2 + (b[0] - a[0]) / d * off)
    _strip(m, [pts[0], mid, pts[-1]], w, "gravel", 0.035, r.choice(GRAYS))


def _front_paths(cell, m, sf, free):
    pav = sf.get("pavement")
    if pav is None:
        return
    for b in D.in_cell("buildings", cell):
        if b["levels"] > 3 or b["kind"] in ("garage", "garages", "industrial", "service", "restaurant", "retail"):
            continue
        e = b.main_edge()
        if e.get("party", 0) >= 0.5 or not e.get("road") or e.get("road_dist", 99) > 15:
            continue
        ring = b["ring"]
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        nx, ny = e["normal"]
        r = rng(b["id"], "gate")
        pts = _ray(free, pav, (mid[0] + nx * 0.4, mid[1] + ny * 0.4), nx, ny)
        if len(pts) < 3 or pav.distance(Point(pts[-1])) > 1.2:
            continue
        _worn(m, pts, 0.6 + 0.2 * r.random(), r)


def _forecourts(cell, m, sf, free):
    pav = sf.get("pavement")
    if pav is None:
        return
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 4:
            continue
        e = b.main_edge()
        if e.get("party", 0) >= 0.5 or not e.get("road") or e.get("road_dist", 99) > 12:
            continue
        ring = b["ring"]
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        r = rng(b["id"], "court")
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        pts = _ray(free, pav, (mid[0] + nx * 0.4, mid[1] + ny * 0.4), nx, ny, maxt=10)
        if len(pts) < 2 or pav.distance(Point(pts[-1])) > 1.5:
            continue
        a = (p0[0] + (p1[0] - p0[0]) * 0.2 + nx * 0.3, p0[1] + (p1[1] - p0[1]) * 0.2 + ny * 0.3)
        c = (p0[0] + (p1[0] - p0[0]) * 0.8 + nx * 0.3, p0[1] + (p1[1] - p0[1]) * 0.8 + ny * 0.3)
        e2 = (pts[-1][0] + nx * 0.3, pts[-1][1] + ny * 0.3)
        apron = Polygon([a, c, (e2[0] + (c[0] - a[0]) * 0.1, e2[1] + (c[1] - a[1]) * 0.1),
                         (e2[0] + (a[0] - c[0]) * 0.1, e2[1] + (a[1] - c[1]) * 0.1)])
        m.drape("paving", apron.intersection(free), 0.09, 2.5, r.choice(("#b8b4ac", "#c0bcb4", "#b2aea6")))


def _garage_aprons(cell, m, sf, free):
    pav = sf.get("pavement")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garage", "garages", "industrial"):
            continue
        e = min((e for e in b["edges"] if e.get("party", 0) < 0.5), key=lambda e: e.get("road_dist", 99), default=None)
        if e is None:
            continue
        ring = b["ring"]
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        r = rng(b["id"], "apron")
        g = LineString([p0, p1]).buffer(0.2).union(
            LineString([((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2),
                        ((p0[0] + p1[0]) / 2 + nx * 3.2, (p0[1] + p1[1]) / 2 + ny * 3.2)]).buffer(L * 0.5, cap_style=2))
        m.drape("gravel", g.intersection(free), 0.04, 2.0, r.choice(("#c9c2b2", "#d0c9ba", "#bfb8a8")))
        if pav is not None:
            pts = _ray(free, pav, ((p0[0] + p1[0]) / 2 + nx * 3.0, (p0[1] + p1[1]) / 2 + ny * 3.0), nx, ny, maxt=12)
            if len(pts) >= 2 and pav.distance(Point(pts[-1])) < 1.2:
                _worn(m, pts, 0.6, r)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        for a, b, c, d in (((x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)),
                           ((x + dx, y + dy, z), (x - dx, y - dy, z), (x - dx, y - dy, z + h), (x + dx, y + dy, z + h))):
            m.quad("plastic", a, b, c, d, color)


def _flowerbeds(cell, m, free):
    """Soil beds of geraniums and marigolds along the old house fronts of Evliya Chelebi."""
    n = 0
    for b in D.in_cell("buildings", cell):
        if n >= 6:
            break
        y = b.get("year_est")
        if not y or y > 1975 or b["levels"] > 2:
            continue
        e = b.main_edge()
        if e.get("party", 0) >= 0.5 or not e.get("road") or e.get("road_dist", 99) > 10:
            continue
        r = rng(b["id"], "bed")
        if r.random() > 0.6:
            continue
        ring = b["ring"]
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        nx, ny = e["normal"]
        ux, uy = (p1[0] - p0[0]), (p1[1] - p0[1])
        L = math.hypot(ux, uy)
        if L < 6:
            continue
        ux, uy = ux / L, uy / L
        cx, cy = (p0[0] + p1[0]) / 2 + nx * 1.1, (p0[1] + p1[1]) / 2 + ny * 1.1
        w, d = min(4.0, L * 0.5), 0.9
        g = LineString([(cx - ux * w / 2, cy - uy * w / 2), (cx + ux * w / 2, cy + uy * w / 2)]).buffer(d / 2, cap_style=2)
        g = g.intersection(free)
        if g.is_empty or g.area < 1.5:
            continue
        m.drape("soil", g, 0.07, 2.0)
        x0, y0, x1, y1 = g.bounds
        for k in range(int(g.area * 1.2)):
            fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
            fp = Point(fx, fy)
            if not g.contains(fp):
                continue
            _clump(m, fx, fy, ground(fx, fy) + 0.07, r.uniform(0.4, 0.7), r.uniform(0.2, 0.35), r.choice(FLOWERS))
        n += 1


def _playground_path(cell, m, sf, free):
    """A worn path from the little playground to the nearest pavement."""
    pav = sf.get("pavement")
    if pav is None:
        return
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "leisure=playground":
            continue
        ring = a.get("ring") or a.get("pts")
        if not ring:
            continue
        poly = Polygon(ring)
        c = poly.representative_point()
        # nearest pavement vertex as the target, walk a bent line, keep what stays on free ground
        def _verts(g):
            if g.geom_type == "Polygon":
                return list(g.exterior.coords)
            return [p for q in g.geoms for p in q.exterior.coords]
        vx, vy = min(_verts(pav), key=lambda p: math.hypot(p[0] - c.x, p[1] - c.y))
        dx, dy = vx - c.x, vy - c.y
        d = math.hypot(dx, dy)
        if d < 2 or d > 40:
            continue
        r = rng(cell, "playpath")
        n = max(3, int(d / 1.0))
        pts = []
        for k in range(n + 1):
            t = k / n
            w = math.sin(t * math.pi) * r.uniform(-1.0, 1.0)
            pts.append((c.x + dx * t - dy / d * w, c.y + dy * t + dx / d * w))
        pts = [p for p in pts if free.contains(Point(*p))]
        if len(pts) >= 3:
            _worn(m, pts, 0.6, r)


def _pipes(cell, m):
    """Rainwater downpipes on the long blank walls of the 4+ floor blocks: the grey
    seam every Sofia block has, 16 cm off the plaster, from the plinth to the eaves."""
    box = cell_box(cell)
    n = 0
    for b in D.in_cell("buildings", cell):
        if n >= 10:
            break
        if b["levels"] < 4:
            continue
        r = rng(b["id"], "pipe")
        for e in b["edges"]:
            if n >= 10:
                break
            if e.get("party", 0) >= 0.5 or e.get("len", 0) < 9 or e.get("road_dist", 99) > 25:
                continue
            ring = b["ring"]
            p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            nx, ny = e["normal"]
            k = 1 if e["len"] < 15 else 2
            for j in range(k):
                t = (j + 1) / (k + 1) + r.uniform(-0.06, 0.06)
                x = p0[0] + (p1[0] - p0[0]) * t + nx * 0.16
                y = p0[1] + (p1[1] - p0[1]) * t + ny * 0.16
                if R.in_lane(x, y, 0.35) or not box.contains(Point(x, y)):
                    continue
                z0, z1 = ground(x, y) + 0.05, b.z1 - 0.12
                if z1 - z0 < 2.0:
                    continue
                m.tube("metal", [(x, y, z0), (x, y, z1)], 0.055, 6, "#6e7377" if r.random() < 0.5 else "#82878b")
                n += 1


def _clothes_line(m, x, y, rot, r):
    z = ground(x, y)
    L = r.uniform(5.0, 7.0)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ax, ay = x - ca * L / 2, y - sa * L / 2
    bx, by = x + ca * L / 2, y + sa * L / 2
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(px, py, pz - 0.1), (px, py, pz + 1.8)], 0.03, 5, "#8a8f8c")
    m.tube("metal", [(ax, ay, za + 1.75), (bx, by, zb + 1.75)], 0.008, 4, "#5f6468")
    for k in range(r.randint(1, 3)):
        t = 0.22 + 0.28 * k + r.uniform(-0.05, 0.05)
        cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
        cz = za + (zb - za) * t
        w, h = r.uniform(0.55, 0.9), r.uniform(0.6, 1.0)
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - ca * w / 2, cy - sa * w / 2, cz + 1.7 - h), (cx + ca * w / 2, cy + sa * w / 2, cz + 1.7 - h),
               (cx + ca * w / 2, cy + sa * w / 2, cz + 1.7), (cx - ca * w / 2, cy - sa * w / 2, cz + 1.7), color=col)


def _yard_lines(cell, m, free):
    hs = unary_union([b.poly() for b in D.buildings if b["cell"] == cell]).buffer(1.0)
    shapely.prepare(hs)
    placed = 0
    for b in D.in_cell("buildings", cell):
        if placed >= 3:
            break
        if b["kind"] not in ("house", "yes") or b["levels"] > 2:
            continue
        r = rng(b["id"], "line")
        if r.random() > 0.5:
            continue
        c = b["centre"]
        e = b.main_edge()
        ux, uy = -e["normal"][0], -e["normal"][1]
        for t in (7.0, 9.0, 11.0):
            x, y = c[0] + ux * t + r.uniform(-2, 2), c[1] + uy * t + r.uniform(-2, 2)
            rot = r.uniform(0, 180)
            ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            L = 6.5
            spots = [(x, y)] + [(x + ca * s * L / 2, y + sa * s * L / 2) for s in (1, -1)]
            if any(not free.contains(Point(*q)) or hs.contains(Point(*q)) or R.in_lane(*q, 1.0) for q in spots):
                continue
            _clothes_line(m, x, y, rot, r)
            placed += 1
            break


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    free = _free(cell, sf)
    _front_paths(cell, m, sf, free)
    _forecourts(cell, m, sf, free)
    _garage_aprons(cell, m, sf, free)
    _flowerbeds(cell, m, free)
    _playground_path(cell, m, sf, free)
    _yard_lines(cell, m, free)
    _pipes(cell, m)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    pav = sf.get("pavement")
    # benches around the little playground, facing it
    for x, y, rot in ((-3052.5, -1169.5, 0.0), (-3041.0, -1170.5, 180.0)):
        if pav is None or pav.contains(Point(x, y)) or not R.in_lane(x, y, 0.4):
            yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    # a bin beside the bus stop, on the pavement side
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x0, y0 = p["x"], p["y"]
        rd = math.radians(p.get("road_dir", 0))
        for s in (1.6, -1.6, 2.6, -2.6):
            x, y = x0 - math.sin(rd) * s, y0 + math.cos(rd) * s
            if not R.in_lane(x, y, 0.4) and (pav is None or pav.contains(Point(x, y))):
                yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, r.uniform(0, 360), 1.0
                break