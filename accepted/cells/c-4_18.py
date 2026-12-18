"""Cell c-4_18 (x -2600..-2400, y 2000..2200): the new villa quarter on streets
Вдъхновение and the unnamed residential lane - 1-3 floor single-family houses of the
2000s with big yards, low fences, young trees.

What is added here (the shared modules leave these empty):
  - paved front courts (slabs / gravel) in front of the house doors, from the yard edge in
  - worn / paved footpaths from the court to the pavement where no fence stands in the way
  - clothes lines and small fenced vegetable gardens behind ~8 houses
  - a few garbage bins and tyres-by-the-gate details are props; here only own geometry
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.0           # m worn path
COURT_DZ = 0.13        # paved court sits like the pavement
DZ_PATH = 0.09         # worn path above the yard (yard is 0.06)
DZ_SOIL = 0.08
SOIL = "#d3cbba"       # dry trodden earth, light like the village tracks
SLAB = ["#b9b4a8", "#aca79b", "#c2bcae", "#b3ada0"]          # concrete slabs of the front courts
GRAVEL = "#c0b9ab"
FENCE_H = 1.15
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0", "#a0342e", "#3e5a78"]


def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and sf[n] is not None and not sf[n].is_empty]) \
        if any(n in sf and sf[n] is not None and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=shapely.box(*D.cells[cell]["bounds"]), used=shapely.GeometryCollection())


def _front(b):
    """(midpoint, outward normal) of the edge that faces the nearest street."""
    Rg = b["ring"]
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
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return (p + q) / 2, np.asarray(e["normal"], float)


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0, fences=None):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes, buildings and fences."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if fences is not None and not fences.is_empty:
        piece = piece.difference(fences.buffer(.35))
    piece = piece.difference(ctx["used"])          # no two dirt patches share ground (flicker)
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)
    ctx["used"] = unary_union([ctx["used"], piece])


def court(m, ctx, b, r, lod):
    """Paved court in front of the door: from the wall out into the yard, slabs or gravel."""
    f = _front(b)
    if not f:
        return
    (mx, my), (nx, ny) = f
    t = np.array([ny, -nx])                            # along the wall
    w = min(b.box[0], b.box[1]) * .55
    dep = 2.2 + 1.6 * r.random()
    cx, cy = float(mx + nx * dep / 2), float(my + ny * dep / 2)
    ang = math.degrees(math.atan2(t[1], t[0]))
    corners = [(np.array([cx, cy]) + t * u + np.array([nx, ny]) * v).tolist()
               for u, v in ((-w / 2, -dep / 2), (w / 2, -dep / 2), (w / 2, dep / 2), (-w / 2, dep / 2))]
    poly = Polygon(corners)
    piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.15)).difference(ctx["lane"]).difference(ctx["used"])
    if piece.is_empty or piece.area < .55 * poly.area:
        return
    mat, col = r.choice([("paving_slab", None), ("paving_slab", None), ("gravel", GRAVEL), ("paving", None)])
    m.drape(mat, piece, COURT_DZ - (.03 if mat == "gravel" else 0), 2.0 if not lod else 4.0, col)
    ctx["used"] = unary_union([ctx["used"], piece])


def _fencelines(cell, ctx):
    """The garden-fence runs ground/barriers builds along pavement-side yard edges (same rules)."""
    sf = ctx["sf"]
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None:
        return shapely.GeometryCollection()
    houses = [b for b in D.in_cell("buildings", cell) if (b.levels or 1) <= 3]
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    out = []
    for y in shapely.get_parts(yards) if yards.geom_type == "MultiPolygon" else [yards]:
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        if not any(y.distance(h) < 14 for h in hp):
            continue
        for bl in (y.boundary.geoms if y.boundary.geom_type == "MultiLineString" else [y.boundary]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    out.append(LineString([p, q]))
    return unary_union(out) if out else shapely.GeometryCollection()


def _garden_fence(m, ring_pts, r):
    """Low wooden stake fence around a vegetable garden."""
    P = [np.asarray(p, float) for p in ring_pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 1.8)))
        for k in range(n + 1):
            p = a + u * (L * k / n)
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .1 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.55, .95):
            m.tube("wood", [[a[0], a[1], float(ground(a[0], a[1])) + h], [b[0], b[1], float(ground(b[0], b[1])) + h]], .022, 4, "#8a765c")


def _clothesline(m, a, b, r, n_cloth=2):
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = float(ground(a[0], a[1])), float(ground(b[0], b[1]))
    for p, z in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], z + .95), (.08, .08, 1.9), 0, "#7d6a52")
    mid = (a + b) / 2
    m.tube("rail", [[a[0], a[1], za + 1.82], [mid[0], mid[1], (za + zb) / 2 + 1.72], [b[0], b[1], zb + 1.82]], .012, 4, "#9a9a94")
    for k in range(n_cloth):
        t = .25 + .5 * r.random()
        p = a + (b - a) * t
        z = (za + zb) / 2 + 1.72
        w = .7 + .4 * r.random(); h = .9 + .5 * r.random()
        u = (b - a) / max(1e-6, np.hypot(*(b - a)))
        q0 = p - u * w / 2; q1 = p + u * w / 2
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04], [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(CLOTH))


def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "villa")
    fences = _fencelines(cell, ctx)
    houses = [b for b in D.in_cell("buildings", cell) if (b.levels or 1) <= 3 and b.kind != "warehouse"]

    for b in houses:
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(b.id, "villa")

        # paved court in front of the door
        if rr.random() < .8:
            court(m, ctx, b, rr, lod)

        # footpath from the court to the pavement, if no fence runs across
        start = (cx + nx * 2.0, cy + ny * 2.0)
        if not ctx["paved"].is_empty:
            from shapely.ops import nearest_points
            _, q = nearest_points(Point(start), ctx["paved"])
            if 3 < math.dist(start, (q.x, q.y)) < 16:      # a front-yard walk, not a lawn crossing
                mid = ((start[0] + q.x) / 2 + rr.uniform(-2, 2), (start[1] + q.y) / 2 + rr.uniform(-2, 2))
                worn(m, ctx, [start, mid, (q.x, q.y)], lod=lod, fences=fences)

        if lod >= 1:
            continue

        # behind the house: clothes line and, for some, a fenced vegetable garden
        if rr.random() < .5:
            dep = 4.0 + 3.0 * rr.random()
            a = np.array([cx, cy]) - np.array([nx, ny]) * dep + np.array([ny, -nx]) * (rr.uniform(-3, 3))
            bpt = a + np.array([ny, -nx]) * (3.0 + 2.0 * rr.random())
            if not (ctx["hs"].buffer(.5).covers(Point(*a)) or ctx["hs"].buffer(.5).covers(Point(*bpt))) \
                    and not ctx["lane"].contains(Point(*a)) and not ctx["lane"].contains(Point(*bpt)):
                _clothesline(m, a, bpt, rng(b.id, "cloth"), 1 + int(rr.random() * 3))

        if rr.random() < .30:
            gw, gd = 4.0 + 1.5 * rr.random(), 4.5 + 1.5 * rr.random()
            dep = 6.5 + 2.5 * rr.random()
            gx, gy = cx - nx * dep, cy - ny * dep
            ca, sa = math.cos(math.atan2(-ny, -nx) + (rr.random() - .5) * .4), math.sin(math.atan2(-ny, -nx) + (rr.random() - .5) * .4)
            corners = [np.array([gx, gy]) + np.array([ca * u - sa * v, sa * u + ca * v])
                       for u, v in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2))]
            poly = Polygon(corners)
            if not ctx["cb"].buffer(-2.5).covers(poly):
                continue
            if poly.intersection(ctx["hs"].buffer(.6)).area > 4.0:
                continue
            piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"]).difference(fences.buffer(.4))
            if piece.is_empty or piece.area < .5 * poly.area:
                continue
            _garden_fence(m, corners, rng(b.id, "vfence"))
            soil = piece.buffer(-.25)
            m.drape("soil", soil, DZ_SOIL, 2.0, SOIL)
            if soil.area > 10:
                rows = poly.buffer(-1.2)
                for k in range(3):
                    strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.25 + .25 * k),
                                        corners[3] + (corners[2] - corners[3]) * (0.25 + .25 * k)]).buffer(.22)
                    st = strip.intersection(rows)
                    if not st.is_empty and st.area > 1:
                        m.drape("grass", st, DZ_SOIL + .05, 2.0, "#8fa06a")