"""c37_17 — the villa quarter of Poduyane between Кобилино бранище, Георги Пеячевич,
Живко Николов, Петър Богдан, Бричебор, Юндола, Кутловица, Слава and Блага Димитрова:
6 m cobbled streets with pavements on both sides, 1-2 floor lime-wash houses of the
old village and its 1980s-2000s children, a few 3-6 floor co-op blocks, garage colonies
in the back yards. No mapped paths, fences or areas, so the shared ground leaves the
yards bare.

What this file adds (the generic modules leave these empty):
  - worn dirt paths from every front door to the pavement, stopping at the garden
    fence with a pair of gate posts where one stands (barriers builds the fences,
    but with no mapped paths it leaves them solid)
  - gravel aprons in front of the garage doors
  - clothes lines with a bit of laundry in the side yards
  - small fenced kitchen gardens behind a few houses: low wooden stakes, dug soil, beds
  - transformer cabinets (НАПО) at the yard edges of three streets
  - flower clumps beside the front paths, as in the real Sofia house fronts
  - place(): two benches and a bin at the street corners, bins by the two shops,
    a post box and a hydrant by the cross of Кобилино бранище and Георги Пеячевич

Standalone: only ks + shapely + numpy.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.15          # m, worn path width
DZ_PATH = 0.09         # yard sits at 0.06; +3 cm so the path shows
DZ_SOIL = 0.08
SOIL = "#d6cdbb"       # light tint: vertex colour can only darken the soil texture
GRAVEL_DZ = 0.10
GATE_H = 1.15          # gate posts at a fence crossing
FENCE_H = 0.95         # low wooden stake fence of the kitchen gardens
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0", "#c9c2b4"]
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b"]   # geranium, marigold, petunia
HUT = ["#6e7d70", "#77807a", "#8a8f8c"]                             # faded green / grey НАПО cabinet
WOOD = "#7d6a52"
CONC = "#b2aea5"


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    # where the garden fences of ground/barriers stand: yard edges along the pavement
    pav = sf.get("pavement")
    fences = []
    if pav is not None and not pav.is_empty:
        pb = pav.buffer(0.9)
        for y in _polys(sf.get("yard")):
            if y.geom_type != "Polygon" or y.area < 60:
                continue
            for bl in (y.boundary.geoms if y.boundary.geom_type == "MultiLineString" else [y.boundary]):
                if bl.geom_type != "LineString":
                    continue
                cs = list(bl.coords)
                for p, q in zip(cs[:-1], cs[1:]):
                    if LineString([p, q]).intersection(pb).length > 1.0:
                        fences.append(LineString([p, q]))
    fence = unary_union(fences) if fences else shapely.GeometryCollection()
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane, fence=fence,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]).buffer(-2.5))


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    out = []
    for q in getattr(g, "geoms", []):
        out += _polys(q)
    return out


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, step=2.0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, step, color)


def pad(m, ctx, mx, my, n, w, depth, mat="gravel", dz=GRAVEL_DZ, color=None):
    """A rectangle of gravel straight out of a facade: corners at (mx,my) +- t*w/2 + n*[.2,depth]."""
    n = np.asarray(n, float)
    t = np.array([-n[1], n[0]])
    corners = [(mx + t[0] * s * w / 2 + n[0] * d, my + t[1] * s * w / 2 + n[1] * d)
               for s, d in ((-1, .2), (1, .2), (1, depth), (-1, depth))]
    piece = Polygon(corners).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _front(b):
    """(midpoint, outward normal) of the edge that faces the nearest street."""
    best = None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]
    i = e["i"]
    Rg = b["ring"]
    p = np.asarray(Rg[i], float)
    q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return (p + q) / 2, np.asarray(e["normal"], float)


def _inside(ctx, x, y, margin=.3):
    """True where a standing object is legal: on free ground, out of the lane and the buildings."""
    if not ctx["cb"].covers(Point(x, y)):
        return False
    p = Point(x, y)
    return (ctx["free"].covers(p) and not ctx["lane"].covers(p.buffer(margin))
            and not ctx["hs"].buffer(.25).covers(p))


def _dbl(m, mat, A, B, C, D, color=None):
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


# ------------------------------------------------------------------ one feature each
def _gate_posts(m, ctx, x, y, ang):
    """Pair of concrete posts where a path meets a garden fence: the gate stands here."""
    for s in (-1, 1):
        px = x + math.cos(ang + math.pi / 2) * s * 1.15
        py = y + math.sin(ang + math.pi / 2) * s * 1.15
        if not _inside(ctx, px, py, 0):
            continue
        z = float(ground(px, py))
        m.box("concrete", (px, py, z + GATE_H / 2), (.2, .2, GATE_H), math.degrees(ang), "#a9a49a")
        m.box("concrete", (px, py, z + GATE_H + .03), (.26, .26, .06), math.degrees(ang), "#9b968c")


def _clothesline(m, ctx, a, b, r, n_cloth=2):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    za, zb = float(ground(a[0], a[1])), float(ground(b[0], b[1]))
    for p, z in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], z + .95), (.08, .08, 1.9), 0, WOOD)
    mid = (a + b) / 2
    m.tube("rail", [[a[0], a[1], za + 1.82], [mid[0], mid[1], (za + zb) / 2 + 1.72], [b[0], b[1], zb + 1.82]],
           .012, 4, "#9a9a94")
    for _ in range(n_cloth):
        t = .25 + .5 * r.random()
        p = a + (b - a) * t
        z = (za + zb) / 2 + 1.72
        w = .7 + .4 * r.random()
        h = .9 + .5 * r.random()
        u = (b - a) / max(1e-6, float(np.hypot(*(b - a))))
        q0 = p - u * w / 2
        q1 = p + u * w / 2
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04],
               [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(CLOTH))


def _garden(m, ctx, b, r):
    """A small fenced kitchen garden behind a house: stakes, rails, dug soil, two beds."""
    f = _front(b)
    if not f:
        return
    (mx, my), n = f
    n = np.asarray(n, float)
    t = np.array([-n[1], n[0]])
    c = np.asarray(b.poly().centroid.coords[0], float)
    # plot centre: behind the house, as far as the yard allows
    for dist in (7.0, 9.0, 11.0):
        cx, cy = c - n * dist
        if not ctx["cb"].covers(Point(cx, cy)):
            continue
        if not (ctx["free"].covers(Point(cx, cy)) and not ctx["hs"].buffer(.5).covers(Point(cx, cy))
                and not ctx["lane"].covers(Point(cx, cy).buffer(2.5))):
            continue
        break
    else:
        return
    gw, gd = 5.0 + 1.5 * r.random(), 4.0 + 1.0 * r.random()
    ang = math.degrees(math.atan2(t[1], t[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    corners = []
    for uu, vv in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2)):
        corners.append((cx + ca * uu - sa * vv, cy + sa * uu + ca * vv))
    plot = Polygon(corners)
    if ctx["hs"].buffer(.3).intersects(plot):
        return
    piece = plot.intersection(ctx["free"]).difference(ctx["lane"]).difference(ctx["hs"])
    if piece.is_empty or piece.area < 8:
        return
    m.drape("soil", piece, DZ_SOIL, 2.0, "#c9bda6")
    # stake fence: posts every ~1.8 m, two rails; sides that hit a neighbour open up
    hs = ctx["hs"].buffer(.3)
    for i in range(4):
        a = np.asarray(corners[i], float)
        bq = np.asarray(corners[(i + 1) % 4], float)
        L = float(np.hypot(*(bq - a)))
        if L < .5:
            continue
        u = (bq - a) / L
        npost = int(max(2, round(L / 1.8)))
        ok = []
        for k in range(npost + 1):
            p = a + u * (L * k / npost)
            bad = hs.covers(Point(p[0], p[1])) or ctx["lane"].covers(Point(p[0], p[1]))
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .12 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.06, .06, h), ang, "#8a765c")
        for h in (.5, .85):
            run = []
            for k in range(npost + 1):
                if ok[k]:
                    run.append(a + u * (L * k / npost))
                else:
                    if len(run) > 1:
                        m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .02, 4, "#98826a")
                    run = []
            if len(run) > 1:
                m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .02, 4, "#98826a")
    # two raised beds with something green in them
    inner = plot.buffer(-1.0)
    if inner.is_empty:
        return
    x0, y0, x1, y1 = inner.bounds
    for _ in range(2):
        bw, bd = 2.2 + .6 * r.random(), .9
        bx = r.uniform(x0 + bw / 2, max(x0 + bw / 2 + .1, x1 - bw / 2))
        by = r.uniform(y0 + bd / 2, max(y0 + bd / 2 + .1, y1 - bd / 2))
        if not inner.contains(Point(bx, by)):
            continue
        z = float(ground(bx, by))
        m.box("wood", (bx, by, z + DZ_SOIL + .13), (bw, bd, .26), ang, "#8a765c")
        m.box("soil", (bx, by, z + DZ_SOIL + .27), (bw - .14, bd - .14, .02), ang, "#6a5640")
        for _k in range(4):
            _clump(m, bx + r.uniform(-bw / 2 + .25, bw / 2 - .25), by + r.uniform(-bd / 2 + .2, bd / 2 - .2),
                   z + DZ_SOIL + .28, .3, .22 + .12 * r.random(), r.choice(["#5a7a3a", "#6a8a44", "#4a6b33"]))


def _hut(m, ctx, x, y, r):
    """A transformer cabinet (НАПО) on its concrete pad at the edge of a yard."""
    if not _inside(ctx, x, y, .2):
        return
    z = float(ground(x, y))
    ang = r.uniform(0, 180)
    m.box("concrete", (x, y, z + .07), (1.3, .9, .14), ang, CONC)
    m.box("metal", (x, y, z + .14 + .55), (1.05, .55, 1.1), ang, r.choice(HUT))
    m.box("metal_dark", (x, y, z + .14 + 1.13), (1.11, .61, .06), ang, "#565c58")
    # louvre slots on the long side
    u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    nn = np.array([-u[1], u[0]])
    for s in (-1, 1):
        px, py = x + nn[0] * s * .28, y + nn[1] * s * .28
        for k in range(3):
            zz = z + .5 + k * .16
            m.quad("metal_dark", [px - u[0] * .3, py - u[1] * .3, zz], [px + u[0] * .3, py + u[1] * .3, zz],
                   [px + u[0] * .3, py + u[1] * .3, zz + .05], [px - u[0] * .3, py - u[1] * .3, zz + .05], "#4a504c")


def _flowers(m, ctx, x, y, r, n=5):
    """A little flower bed beside a front path, as along Sofia house fronts."""
    if not _inside(ctx, x, y, 0):
        return
    z = float(ground(x, y))
    piece = Point(x, y).buffer(.75, 10).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 1.2:
        return
    m.drape("soil", piece, DZ_SOIL, 2.0, "#c9bda6")
    for _ in range(n):
        a = r.uniform(0, 2 * math.pi)
        rr = .55 * math.sqrt(r.random())
        fx, fy = x + math.cos(a) * rr, y + math.sin(a) * rr
        _clump(m, fx, fy, z + DZ_SOIL, r.uniform(.4, .7), r.uniform(.2, .38), r.choice(FLOWERS))


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses = []
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("utility", "retail", "garage", "garages", "service") or (b["levels"] or 1) > 3:
            continue
        houses.append(b)

    # ---- worn dirt paths: every front door to the pavement, cut at the garden fences
    step = 2.0 if not lod else 5.0
    for b in houses:
        f = _front(b)
        if not f:
            continue
        (mx, my), n = f
        start = np.asarray((mx + n[0] * 1.1, my + n[1] * 1.1), float)
        if ctx["paved"].is_empty:
            continue
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 70:
            continue
        line = LineString([start, (q.x, q.y)])
        pts = [tuple(start)]
        cut = None
        if not ctx["fence"].is_empty:
            hit = line.intersection(ctx["fence"])
            geoms = getattr(hit, "geoms", [hit])
            ts = sorted(line.project(g.centroid) for g in geoms if not g.is_empty)
            if ts:
                t = max(2.0, ts[0] - 0.7)
                cut = line.interpolate(t)
                pts.append((cut.x, cut.y))
        if len(pts) > 1:
            worn(m, ctx, pts, step=step)
        if cut is not None and not lod:
            _gate_posts(m, ctx, cut.x, cut.y, math.degrees(math.atan2(q.y - start[1], q.x - start[0])))

    if lod:
        return

    # ---- gravel aprons in front of the garage doors
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("garage", "garages", "service"):
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), n = f
        w = 3.0 + 1.2 * r.random()
        pad(m, ctx, mx, my, n, w, 2.6 + 1.0 * r.random())

    # ---- clothes lines and kitchen gardens in the side yards
    lines = gardens = 0
    for b in houses:
        rr = rng(b["id"], "yard")
        f = _front(b)
        if not f:
            continue
        (mx, my), n = f
        n = np.asarray(n, float)
        t = np.array([-n[1], n[0]])
        c = np.asarray(b.poly().centroid.coords[0], float)
        # clothes line: across the side yard, clear of the house and the street
        if lines < 7 and rr.random() < .45:
            side = 1 if rr.random() < .5 else -1
            half = max(b["box"]) / 2 + 2.2
            a = c + t * side * half + n * .5
            bq = c + t * side * (half + 5.5 + 2 * rr.random()) + n * (.5 + 2 * rr.random())
            if all(_inside(ctx, p[0], p[1], .3) for p in (a, bq)) and \
               not ctx["hs"].buffer(.4).intersects(LineString([a, bq])):
                _clothesline(m, ctx, a, bq, rr, 2 + int(rr.random() * 2))
                lines += 1
        # kitchen garden behind the house
        if gardens < 5 and rr.random() < .4:
            _garden(m, ctx, b, rr)
            gardens += 1

    # ---- flower beds beside a few front paths
    n_fl = 0
    for b in houses:
        if n_fl >= 12:
            break
        rr = rng(b["id"], "flowers")
        if rr.random() > .35:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), n = f
        t = np.array([-n[1], n[0]])
        side = 1 if rr.random() < .5 else -1
        x, y = mx + n[0] * 2.2 + t[0] * side * 1.6, my + n[1] * 2.2 + t[1] * side * 1.6
        if _inside(ctx, x, y, 0):
            _flowers(m, ctx, x, y, rr)
            n_fl += 1

    # ---- transformer cabinets at three street edges, well apart
    spots = []
    for road in D.in_cell("roads", cell):
        if road["kind"] != "residential":
            continue
        p = np.asarray(road["pts"], float)
        for i in range(0, len(p) - 1, 3):
            a, bq = p[i], p[i + 1]
            mid = (a + bq) / 2
            d = bq - a
            L = float(np.hypot(*d))
            if L < 1:
                continue
            nn = np.array([-d[1], d[0]]) / L
            for s in (1, -1):
                x, y = mid + nn * s * (road["width"] / 2 + 2.1)
                if any(math.dist((x, y), s0) < 130 for s0 in spots):
                    continue
                if _inside(ctx, x, y, .2) and not ctx["paved"].covers(Point(x, y).buffer(.8)):
                    spots.append((x, y))
                    break
            if len(spots) >= 3:
                break
        if len(spots) >= 3:
            break
    for x, y in spots:
        _hut(m, ctx, x, y, rng(round(x), round(y), "hut"))


# ------------------------------------------------------------------ props
def place(cell):
    """Benches and bins where the streets meet and by the two shops; nothing in a lane."""
    ctx = _ctx(cell)
    out = []

    def put(name, x, y, rot, z=None):
        if not ctx["cb"].covers(Point(x, y)):
            return
        p = Point(x, y)
        if ctx["lane"].covers(p) or ctx["hs"].covers(p):
            return
        zz = z if z is not None else float(ground(x, y)) + (0.13 if ctx["paved"].covers(p) else 0.06)
        out.append((name, round(x, 2), round(y, 2), round(zz, 2), round(rot, 1), 1.0))

    def face_road(x, y):
        best = None
        for road in R.drivable():
            ln = R.line(road)
            if not ln.intersects(sbox(*D.cells[cell]["bounds"]).buffer(30)):
                continue
            q = ln.interpolate(ln.project(Point(x, y)))
            d = math.dist((x, y), (q.x, q.y))
            if best is None or d < best[0]:
                best = (d, q)
        if best is None:
            return 0.0
        q = best[1]
        return math.degrees(math.atan2(q.y - y, q.x - x))

    cross = (5690.0, 1877.0)                       # Кобилино бранище x Георги Пеячевич
    west = (5645.0, 1966.0)                        # Живко Николов x Юндола
    # benches under the trees at the two corners, facing the street
    for (x, y) in (cross, west):
        rot = face_road(x, y)
        q = R.push_out(x + math.cos(math.radians(rot)) * 1.2, y + math.sin(math.radians(rot)) * 1.2, .4)
        if q:
            put("furniture/bench_iron", q[0], q[1], rot + 180)
    # bins by the kerb: the two shops and the middle of the block
    put("furniture/bin_steel", 5744.0, 1812.0, face_road(5744.0, 1812.0))       # Петър Богдан 11 shop
    put("furniture/bin_stone", 5719.0, 1963.0, face_road(5719.0, 1963.0))       # Георги Пеячевич 11 shop
    put("furniture/bin_steel", 5676.0, 1902.0, face_road(5676.0, 1902.0))
    # a post box and a hydrant by the cross
    put("furniture/postbox", cross[0] + 2.2, cross[1] - 1.4, face_road(*cross) + 90)
    put("furniture/hydrant", cross[0] - 2.6, cross[1] + 1.2, 0)
    return out