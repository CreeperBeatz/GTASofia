"""c-8_02: quiet Podnoжие / Zhivopisna lanes below Vitosha: small houses with yards,
a few 3-5 floor blocks, garage rows, a construction plot and the scrub gully.
Own details: worn footpaths from gates to the pavement, paved forecourts in front of
the blocks, desire lines through the north courtyard, garage aprons, a construction
hoarding, clothes lines in the yards."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

GRAYS = ("#d8d2c6", "#cfc8ba", "#c6bfae", "#d2ccc0")          # worn dirt-gravel tints
CLOTH = ("#b0562e", "#31588c", "#d9d2c0", "#3c6e46", "#8a4a3a", "#7c7e7e")


def _free(cell, sf):
    """Everything a person may walk on: no roads, no buildings."""
    keys = ("grass", "yard", "bare", "wood", "path_paved", "path_unpaved", "pavement", "industrial", "parking")
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    u = unary_union(g).intersection(cell_box(cell)) if g else Polygon()
    shapely.prepare(u)
    return u


def _ray(free, pav, start, nx, ny, maxt=16.0, step=0.6):
    """Points walking straight out from a wall until reaching the pavement or losing free ground."""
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
    """A worn ribbon of ground along a polyline, clipped to walkable ground."""
    if len(pts) < 2:
        return
    g = LineString(pts).buffer(w, cap_style=2, join_style=1)
    m.drape(mat, g, dz, 2.0, tint)


def _worn(m, free, pav, pts, w=0.65, r=None):
    """Slight bend so a footpath never reads as a ruler line."""
    if r is None or len(pts) < 3:
        _strip(m, pts, w, "gravel", 0.035, r.choice(GRAYS) if r else GRAYS[0])
        return
    a, b = pts[1], pts[-1]
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    off = r.uniform(-0.9, 0.9)
    mid = ((a[0] + b[0]) / 2 - (b[1] - a[1]) / d * off, (a[1] + b[1]) / 2 + (b[0] - a[0]) / d * off)
    _strip(m, [pts[0], mid, pts[-1]], w, "gravel", 0.035, r.choice(GRAYS))


def _front_paths(cell, m, sf, free):
    """One worn path per house gate that faces a near road."""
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
        _worn(m, free, pav, pts, 0.6 + 0.2 * r.random(), r)


def _forecourts(cell, m, sf, free):
    """Paved apron where the 4-5 floor blocks meet the pavement."""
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
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 6:
            continue
        r = rng(b["id"], "court")
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        pts = _ray(free, pav, (mid[0] + nx * 0.4, mid[1] + ny * 0.4), nx, ny, maxt=10)
        if len(pts) < 2 or pav.distance(Point(pts[-1])) > 1.5:
            continue
        # a paved forecourt as wide as the middle of the wall, from it to the pavement
        a = (p0[0] + (p1[0] - p0[0]) * 0.2 + nx * 0.3, p0[1] + (p1[1] - p0[1]) * 0.2 + ny * 0.3)
        c = (p0[0] + (p1[0] - p0[0]) * 0.8 + nx * 0.3, p0[1] + (p1[1] - p0[1]) * 0.8 + ny * 0.3)
        e = (pts[-1][0] + nx * 0.3, pts[-1][1] + ny * 0.3)
        apron = Polygon([a, c, (e[0] + (c[0] - a[0]) * 0.1, e[1] + (c[1] - a[1]) * 0.1),
                         (e[0] + (a[0] - c[0]) * 0.1, e[1] + (a[1] - c[1]) * 0.1)])
        m.drape("paving", apron.intersection(free), 0.09, 2.5, r.choice(("#b8b4ac", "#c0bcb4", "#b2aea6")))


def _desire_lines(cell, m, sf, free):
    """Short cuts through the courtyard between the north blocks."""
    pav = sf.get("pavement")
    if pav is None:
        return
    ids = ["w176707758", "w176707748", "w1287833969", "w1287833971", "w176707757", "w176707725"]
    cs = {i: D.by_id[i]["centre"] for i in ids if i in D.by_id}
    pairs = [("w176707758", "w176707748"), ("w176707748", "w1287833969"), ("w176707748", "w1287833971")]
    for a, b in pairs:
        if a not in cs or b not in cs:
            continue
        (x0, y0), (x1, y1) = cs[a], cs[b]
        d = math.hypot(x1 - x0, y1 - y0)
        if d > 45:
            continue
        r = rng(a, b, "cut")
        n = max(2, int(d / 1.2))
        pts = []
        for k in range(n + 1):
            t = k / n
            w = math.sin(t * math.pi) * r.uniform(-1.2, 1.2)
            ux, uy = (x1 - x0) / d, (y1 - y0) / d
            pts.append((x0 + (x1 - x0) * t - uy * w, y0 + (y1 - y0) * t + ux * w))
        pts = [p for p in pts if free.contains(Point(*p))]
        if len(pts) >= 3:
            _worn(m, free, pav, pts, 0.55, r)


def _garage_aprons(cell, m, sf, free):
    """Gravel in front of every garage row, tied to the pavement when it is close."""
    pav = sf.get("pavement")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garage", "garages"):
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
                _worn(m, free, pav, pts, 0.6, r)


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
    """Two poles, a wire and a couple of cloths: every yard has one."""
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
    """Clothes lines set back from the houses, out of the lanes."""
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
        ux, uy = -e["normal"][0], -e["normal"][1]          # from the street-facing wall into the yard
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


def _hoarding(cell, m):
    """The construction plot gets its site fence: sheets on two sides, mesh elsewhere.
    Runs that a road crosses are left open: that is the site gate."""
    areas = [a for a in D.in_cell("areas", cell) if (a.get("kind") == "landuse=construction")]
    for a in areas:
        g = a.get("ring") or a.get("pts")
        if not g:
            continue
        poly = Polygon(g).buffer(-0.6)
        if poly.is_empty:
            continue
        r = rng(cell, "hoard")
        ring = list(poly.exterior.coords) if poly.geom_type == "Polygon" else list(max(poly.geoms, key=lambda q: q.area).exterior.coords)
        for i in range(len(ring) - 1):
            (x0, y0), (x1, y1) = ring[i], ring[i + 1]
            d = math.hypot(x1 - x0, y1 - y0)
            if d < 0.5:
                continue
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if R.in_lane(mx, my, 0.4) or R.in_lane(x0, y0, 0.2) or R.in_lane(x1, y1, 0.2):
                continue                                 # the road runs through here: site entrance
            n = max(1, int(d / 3.0))
            solid = i % 2 == 0
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                px0, py0 = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
                px1, py1 = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
                z0, z1 = ground(px0, py0), ground(px1, py1)
                m.tube("metal", [(px0, py0, z0), (px0, py0, z0 + 2.0)], 0.04, 5, "#7d8388")
                if solid:
                    m.quad("metal", (px0, py0, z0 + 0.05), (px1, py1, z1 + 0.05), (px1, py1, z1 + 2.0), (px0, py0, z0 + 2.0),
                           color=r.choice(("#9a9c96", "#8a8f8c", "#a0a29a")))
                    m.quad("metal", (px1, py1, z1 + 0.05), (px0, py0, z0 + 0.05), (px0, py0, z0 + 2.0), (px1, py1, z1 + 2.0),
                           color=r.choice(("#9a9c96", "#8a8f8c", "#a0a29a")))
                else:
                    m.tube("metal", [(px0, py0, z0 + 1.9), (px1, py1, z1 + 1.9)], 0.02, 4, "#7d8388")
                    m.tube("metal", [(px0, py0, z0 + 1.0), (px1, py1, z1 + 1.0)], 0.012, 4, "#8a8f8c")
    m.cover(cell + "_hoard")


def build(cell, m, lod):
    if lod > 0:
        return                                        # worn paths and fences do not read from 700 m
    sf = surfaces(cell)
    free = _free(cell, sf)
    _front_paths(cell, m, sf, free)
    _forecourts(cell, m, sf, free)
    _desire_lines(cell, m, sf, free)
    _garage_aprons(cell, m, sf, free)
    _yard_lines(cell, m, free)
    _pipes(cell, m)
    _hoarding(cell, m)


def place(cell):
    r = rng(cell, "place")
    hs = unary_union([b.poly().buffer(-0.3) for b in D.buildings if b["cell"] == cell])
    shapely.prepare(hs)

    def ok(x, y, gap=0.4):
        p = Point(x, y)
        return not hs.contains(p) and not R.in_lane(x, y, gap)

    # benches: one in the court between the north blocks, one where the gully meets the lane
    for x, y, rot in ((-3282.0, -1068.0, 200.0), (-3345.0, -1098.0, 130.0)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    # a bin by the same court
    x, y = -3278.0, -1065.0
    if ok(x, y):
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0