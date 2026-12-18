"""Cell c-12_10 (x -4200..-4000, y 400..600): a villa and garden district on the south
slope - 1970-90s single and double-storey houses behind the Nikolay Hrelkov / Edelvey
service lanes, a garage colony with sheds, one 4-storey apartment block from the 2000s
at the SE corner, and an unpaved track (Гладиола) climbing to the north-west.

What is added here (the shared modules leave these empty):
  - worn dirt paths from the house front doors to the pavement they use
  - gravel aprons in front of the garage and shed doors
  - small fenced vegetable gardens behind ~6 houses, each with a clothes line
  - cars parked in front of the four garages and a bench + bin by the apartment block
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.1           # m, worn path width
DZ_PATH = 0.09         # m: yard/grass sit at 0.06, +3 cm so the path shows
DZ_SOIL = 0.08
SOIL = "#c9beaa"       # light tint: vertex colour can only darken the soil texture
GRAVEL_DZ = 0.10
FENCE_H = 1.15         # m, low wooden stake fence of the gardens
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]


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
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]))


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)


def pad(m, ctx, x, y, r, mat="gravel", dz=GRAVEL_DZ, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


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
    e = best[1]; i = e["i"]
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid, n


def _doorstep_paths(m, ctx, ids, lod=0):
    for bid in ids:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f or ctx["paved"].is_empty:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 80:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)


def _garden_fence(m, ring_pts, r, hs=None):
    """Low wooden stake fence around a rectangle of garden: stakes every ~1.8 m, two rails.
    Stakes that would stand inside a neighbour are skipped (the garden then opens to it)."""
    P = [np.asarray(p, float) for p in ring_pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 1.8)))
        ok = []
        for k in range(n + 1):
            p = a + u * (L * k / n)
            bad = hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .1 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.55, .95):                                          # rails only between two standing stakes
            run = []
            for k in range(n + 1):
                if ok[k]:
                    run.append(a + u * (L * k / n))
                else:
                    if len(run) > 1:
                        m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .022, 4, "#8a765c")
                    run = []
            if len(run) > 1:
                m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .022, 4, "#8a765c")


def _clothesline(m, a, b, r, n_cloth=2):
    """Two posts and a slightly sagging line between them, a couple of cloths hanging."""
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


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses, utils = [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        k = b["kind"]
        if k in ("utility", "garage", "shed"):
            utils.append(b.id)
        elif k in ("house", "yes", "detached") and (b["levels"] or 1) <= 3:
            houses.append(b.id)

    # worn dirt paths: house front doors to the pavement they use
    _doorstep_paths(m, ctx, houses, lod=lod)

    # gravel aprons in front of the garage / shed doors
    for bid in utils:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.6, my + ny * 2.6, 2.2 + r.random())

    if lod >= 1:
        return

    # small fenced vegetable gardens beside/behind some houses, with a clothes line
    made = 0
    hset = {b.id: b for b in D.buildings if b.cell == cell}
    for bid in houses:
        if made >= 7:
            break
        b = hset.get(bid)
        if not b or (b["levels"] or 1) > 2:
            continue
        if rng(bid, "garden").random() > .55:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f            # outward normal of the street front
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(bid, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
        tries = []
        for side, dep in ((0, 5.5 + 2.5 * rr.random()), (1, 3.5 + 2.0 * rr.random()), (-1, 3.5 + 2.0 * rr.random()),
                          (1, 6.0), (-1, 6.0), (0, 8.0)):
            if side == 0:
                gx, gy = cx - nx * dep, cy - ny * dep
                ang = math.atan2(-ny, -nx)
            else:
                gx, gy = cx + ny * side * dep, cy - nx * side * dep
                ang = math.atan2(-ny, -nx) + side * math.pi / 2
            ang += (rr.random() - .5) * .5
            ca, sa = math.cos(ang), math.sin(ang)
            corners = [np.array([gx, gy]) + np.array([ca * u - sa * v, sa * u + ca * v])
                       for u, v in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2))]
            poly = Polygon(corners)
            if not ctx["cb"].buffer(-2.5).covers(poly):
                continue
            if poly.intersection(ctx["hs"].buffer(.6)).area > 5.0:
                continue                                            # the fence would run into a neighbour
            piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
            if piece.is_empty or piece.area < .5 * poly.area:
                continue
            tries.append((corners, piece, gx, gy, ca, sa))
            break
        if not tries:
            continue
        corners, piece, gx, gy, ca, sa = tries[0]
        made += 1
        _garden_fence(m, corners, rng(bid, "fence"), ctx["hs"])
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
        if rng(bid, "line").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(bid, "cloth"), 1 + int(rng(bid, "cloth2").random() * 3))


def place(cell):
    """Cars in front of the garages; a bench and a bin by the apartment block."""
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def ok(x, y, pad=1.6):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(h.buffer(.3).covers(Point(x, y)) for h in hs):
            return False
        if any(math.dist((x, y), (t["x"], t["y"])) < pad for t in trees):
            return False
        return True

    def z(x, y):
        zz = float(ground(x, y))
        for k, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02), ("grass", .06), ("yard", .06)):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.covers(Point(x, y)):
                return zz + dz
        return zz

    # a car drawn up in front of each garage door, facing away from it
    for b in D.buildings:
        if b.cell != cell or b["kind"] != "garage":
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        x, y = mx + nx * 3.2, my + ny * 3.2
        deg = math.degrees(math.atan2(ny, nx))          # nose pointing away from the garage
        if not ok(x, y, 2.4):
            continue
        if R.blocks_lane(x, y, deg, 2.3, .95):
            continue
        nm = r.choice(["vehicles/logan", "vehicles/compact", "vehicles/punto", "vehicles/hatch", "vehicles/wagon", "vehicles/ducato"])
        yield nm, round(x, 2), round(y, 2), round(z(x, y), 2), round(deg, 1), 1.0

    # bench + bin by the apartment block entrance
    b = D.by_id.get("w175071315")
    if b:
        f = _front(b)
        if f:
            (mx, my), (nx, ny) = f
            bx, by = mx + nx * 2.2, my + ny * 2.2
            if ok(bx, by):
                ang = math.degrees(math.atan2(ny, nx))
                yield "furniture/bench", round(bx, 2), round(by, 2), round(z(bx, by), 2), round(ang, 1), 1.0
            sx, sy = bx - ny * 1.3, by + nx * 1.3
            if ok(sx, sy, 1.0):
                yield "furniture/bin_steel", round(sx, 2), round(sy, 2), round(z(sx, sy), 2), round(r.uniform(0, 360), 1), 1.0