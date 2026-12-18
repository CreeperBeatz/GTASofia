"""Cell c-3_19 (x -2400..-2200, y 2200..2400): the village edge of the quarter - a
service road and farm tracks through 7 ha of meadow and wood, a row of old houses,
a warehouse and sheds along Лютика / Сали Яшар at the south corner.

What is added here (the shared modules leave these empty):
  - worn dirt paths from every house door to the pavement / track they use
  - worn paths linking the two clusters of houses across the meadow, through the wood
  - gravel aprons in front of the warehouse and the long workshop doors
  - small fenced vegetable gardens with clothes lines behind a few houses
  - wood stacks by two houses
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 0.95
DZ_PATH = 0.09
DZ_SOIL = 0.08
SOIL = "#d3cbba"          # dry trodden earth, light like the village tracks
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
    return dict(sf=sf, free=pick(("grass", "yard", "bare", "wood")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=shapely.box(*D.cells[cell]["bounds"]), used=shapely.GeometryCollection())


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    piece = piece.difference(ctx["used"])          # no two dirt patches share ground (flicker)
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)
    ctx["used"] = unary_union([ctx["used"], piece])


def pad(m, ctx, x, y, r, mat="gravel", dz=0.10, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _front(b):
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


def _garden_fence(m, ring_pts, r):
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


def _woodstack(m, x, y, ang, r):
    """A tidy stack of firewood against a wall: 3 courses of split logs."""
    ca, sa = math.cos(ang), math.sin(ang)
    z0 = float(ground(x, y))
    for course in range(3):
        n = 5 - course
        for k in range(n):
            u = (k - (n - 1) / 2) * .24
            px, py = x + ca * u, y + sa * u
            zz = z0 + .11 + course * .21
            m.tube("wood", [[px - sa * .5, py + ca * .5, zz], [px + sa * .5, py - ca * .5, zz]], .11, 6,
                   r.choice(["#8a6f4d", "#7d6244", "#94795a", "#6f5638"]))


def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "village")
    bs = D.in_cell("buildings", cell)
    houses = [b for b in bs if b.kind != "warehouse" and (b.levels or 1) <= 2]

    # worn paths: every house door to the pavement / track it uses
    for b in houses:
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * .8, my + ny * .8)
        if ctx["paved"].is_empty:
            continue
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 60:
            continue
        rr = rng(b.id, "path")
        mid = ((start[0] + q.x) / 2 + rr.uniform(-1.5, 1.5), (start[1] + q.y) / 2 + rr.uniform(-1.5, 1.5))
        worn(m, ctx, [start, mid, (q.x, q.y)], lod=lod)

    # a footpath linking the north houses across the meadow to the south corner
    north = [b for b in houses if b.centre[1] > 2320]
    south = [b for b in houses if b.centre[1] < 2280]
    if north and south and lod == 0:
        pts = []
        for grp in (north, south):
            cx = sum(b.centre[0] for b in grp) / len(grp)
            cy = sum(b.centre[1] for b in grp) / len(grp)
            pts.append((cx, cy))
        mid = ((pts[0][0] + pts[1][0]) / 2 + 8, (pts[0][1] + pts[1][1]) / 2)
        worn(m, ctx, pts + [mid], width=1.1, lod=lod)

    # gravel aprons in front of the warehouse and the long workshop
    for b in bs:
        if b.kind != "warehouse" and b.area < 150:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 3.0, my + ny * 3.0, 2.4 + r.random(), color=GRAVEL)

    if lod >= 1:
        return

    # behind a few houses: vegetable garden with clothes line; wood stacks by two
    made = 0
    for b in houses:
        if made >= 4:
            break
        if rng(b.id, "garden").random() > .5:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(b.id, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
        dep = 5.5 + 2.5 * rr.random()
        gx, gy = cx - nx * dep, cy - ny * dep
        ang = math.atan2(-ny, -nx) + (rr.random() - .5) * .5
        ca, sa = math.cos(ang), math.sin(ang)
        corners = [np.array([gx, gy]) + np.array([ca * u - sa * v, sa * u + ca * v])
                   for u, v in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2))]
        poly = Polygon(corners)
        if not ctx["cb"].buffer(-2.5).covers(poly):
            continue
        if poly.intersection(ctx["hs"].buffer(.6)).area > 5.0:
            continue
        piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
        if piece.is_empty or piece.area < .5 * poly.area:
            continue
        made += 1
        _garden_fence(m, corners, rng(b.id, "vfence"))
        soil = piece.buffer(-.25)
        m.drape("soil", soil, DZ_SOIL, 2.0, SOIL)
        if soil.area > 12:
            rows = poly.buffer(-1.2)
            for k in range(3):
                strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.2 + .3 * k),
                                    corners[3] + (corners[2] - corners[3]) * (0.2 + .3 * k)]).buffer(.22)
                st = strip.intersection(rows)
                if not st.is_empty and st.area > 1:
                    m.drape("grass", st, DZ_SOIL + .05, 2.0, "#8fa06a")
        a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
        bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
        if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
            _clothesline(m, a, bb, rng(b.id, "cloth"), 1 + int(rr.random() * 3))

    # wood stacks by two of the houses, against the back wall
    k = 0
    for b in houses:
        if k >= 2:
            break
        if rng(b.id, "wood").random() > .5:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        x, y = cx - nx * (b.box[1] / 2 + .6), cy - ny * (b.box[1] / 2 + .6)
        if ctx["hs"].buffer(.3).covers(Point(x, y)) or ctx["lane"].contains(Point(x, y)):
            continue
        k += 1
        _woodstack(m, x, y, math.atan2(nx, -ny), rng(b.id, "woodstack"))