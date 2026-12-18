"""Cell c40_03 (Tsarigradsko shose, south-east side): the 9-floor L-shaped panel slab
(w512844681, 124 flats) with its court, the park with pond and playground to its south,
the East Plaza hotel complex on TyIntyava, the retail / office row along Dr Lyuben Russev
and the last village house of the district with a small fenced garden.  Worn dirt paths
run from the doors to the pavements and through the park; a concrete pad serves the mapped
waste and recycling points by the hotel.  Heights from ground(x, y); nothing in lanes."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ_SOIL = 0.09        # worn dirt over grass/yard (0.06)
DZ_PAVE = 0.13
SOIL = "#c9beaa"
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
FENCE_H = 1.15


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
    return (p + q) / 2, np.asarray(e["normal"], float)


def worn(m, ctx, pts, width=1.3, dz=DZ_SOIL, color=SOIL, mat="soil"):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["cb"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape(mat, piece, dz, 2.0, color)


def pad(m, ctx, x, y, rad, mat="gravel", dz=0.10, color=None):
    piece = Point(x, y).buffer(rad, 12).intersection(ctx["cb"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def doorstep(m, ctx, b, lod=0):
    """A worn path from the front door side of the building to the pavement it uses."""
    f = _front(b)
    if not f or ctx["paved"].is_empty:
        return
    (mx, my), (nx, ny) = f
    start = (mx + nx * 1.0, my + ny * 1.0)
    _, q = nearest_points(Point(start), ctx["paved"])
    if math.dist(start, (q.x, q.y)) > 60:
        return
    worn(m, ctx, [start, (q.x, q.y)])


def _garden_fence(m, ring_pts, r, hs):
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
            bad = hs.buffer(.3).covers(Point(p[0], p[1])) or R.in_lane(p[0], p[1], .3)
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .1 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.55, .95):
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
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04], [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(FABRIC))


SHEET = ("#6e7d84", "#7c6a54", "#6f7a70", "#84705a", "#5f6a6e")   # faded prof-sheet
SHEET_H = 2.0


def _sheet_fence(m, ctx, poly, gate_at=None, gate_w=4.0):
    """Prof-sheet construction fence: posts every 3 m, one faded sheet per bay, a gap for the gate.
    Bays outside the cell (or standing in a lane / a building) are skipped."""
    cb = ctx["cb"].buffer(-2.5)
    ring = list(poly.exterior.coords)
    if ring[0] != ring[-1]:
        ring = ring + [ring[0]]
    rr = rng("sheet", "c40_03")
    for i in range(len(ring) - 1):
        a = np.asarray(ring[i], float); b = np.asarray(ring[i + 1], float)
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(1, round(L / 3.0)))
        Lb = L / n
        for k in range(n):
            p0 = a + u * (Lb * k); p1 = a + u * (Lb * (k + 1))
            mid = (p0 + p1) / 2
            if not cb.covers(Point(*mid)):
                continue
            if R.in_lane(mid[0], mid[1], .2) or R.in_lane(*p0, .2) or R.in_lane(*p1, .2):
                continue
            if ctx["hs"].buffer(.3).covers(Point(*mid)):
                continue
            if gate_at is not None and abs((mid[0] - a[0]) * u[0] + (mid[1] - a[1]) * u[1] -
                                           ((gate_at[0] - a[0]) * u[0] + (gate_at[1] - a[1]) * u[1])) < gate_w / 2:
                continue
            z0 = float(ground(*mid))
            ang = math.degrees(math.atan2(u[1], u[0]))
            h = SHEET_H - .06 * rr.random()
            m.box("metal", (mid[0], mid[1], z0 + h / 2), (Lb * .96, .04, h), ang, rr.choice(SHEET))
            m.box("metal_dark", (p0[0], p0[1], z0 + (h + .15) / 2), (.09, .09, h + .15), 0, "#5d666c")


def build(cell, m, lod):
    if lod >= 1:
        return
    ctx = _ctx(cell)
    r = rng(cell, "park")

    # worn dirt paths: every front door to the pavement it uses
    for b in D.buildings:
        if b.cell == cell:
            doorstep(m, ctx, b)

    # the park south of the slab: from its court down to the playground and on to the pond
    play = Point(6377.0, -959.0)
    worn(m, ctx, [(6390.0, -968.0), (6383.0, -962.0), (6378.0, -959.5)], width=1.4)
    wat = [a for a in D.in_cell("areas", cell) if a["kind"] in ("water", "natural=water")]
    if wat:
        wp = min((Polygon(a["ring"]) for a in wat), key=lambda p: p.distance(play))
        _, e = nearest_points(play, wp)
        mid = ((play.x + e.x) / 2, (play.y + e.y) / 2)
        worn(m, ctx, [(6377.0, -959.0), mid, (e.x, e.y)], width=1.2)
    # a second footpath along the tree row west of the slab
    worn(m, ctx, [(6305.0, -947.0), (6296.0, -957.0), (6284.0, -964.0), (6272.0, -968.0)], width=1.1)

    # East Plaza: concrete pad over the mapped waste / recycling points, gravel by the hotel door
    pad(m, ctx, 6205.5, -811.5, 2.8, mat="concrete", dz=DZ_PAVE, color="#a9a59d")
    b = D.by_id.get("w1445634288")
    if b:
        f = _front(b)
        if f:
            (mx, my), (nx, ny) = f
            pad(m, ctx, mx + nx * 2.4, my + ny * 2.4, 2.6)

    # retail / office row along Dr Lyuben Russev: small forecourts
    for bid in ("w166204285", "w166204062", "w1520711381", "w166203863"):
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.4, my + ny * 2.4, 2.2 + r.random())

    # the construction site south-west of the slab: prof-sheet fence with a gate at the road
    con = [a for a in D.in_cell("areas", cell) if a["kind"] == "landuse=construction"]
    if con:
        poly = Polygon(con[0]["ring"])
        nearl = unary_union([R.line(rr).buffer(rr["width"] / 2 + .25, cap_style=2)
                             for rr in R.drivable() if R.line(rr).distance(poly) < 25] or [Point(1e7, 1e7)])
        gate = None
        if not nearl.is_empty:
            _, gp = nearest_points(poly.exterior, nearl)
            gate = (gp.x, gp.y)
        _sheet_fence(m, ctx, poly, gate_at=gate, gate_w=4.0)

    # the last house (m2635219124): fenced vegetable garden and a clothes line
    h = D.by_id.get("m2635219124")
    if h:
        f = _front(h)
        if f:
            (mx, my), (nx, ny) = f
            cx, cy = h.poly().centroid.coords[0]
            cx, cy = float(cx), float(cy)
            rr = rng("m2635219124", "garden")
            gw, gd = 5.0 + 1.5 * rr.random(), 5.5 + 1.5 * rr.random()
            gx, gy = cx - nx * (gd / 2 + 2.0), cy - ny * (gd / 2 + 2.0)      # behind the front
            ang = math.atan2(-ny, -nx) + (rr.random() - .5) * .4
            ca, sa = math.cos(ang), math.sin(ang)
            corners = [np.array([gx, gy]) + np.array([ca * u - sa * v, sa * u + ca * v])
                       for u, v in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2))]
            poly = Polygon(corners)
            if ctx["cb"].buffer(-2.5).covers(poly) and poly.intersection(ctx["hs"].buffer(.6)).area < 5.0:
                piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
                if not piece.is_empty and piece.area > .5 * poly.area:
                    _garden_fence(m, corners, rng("m2635219124", "fence"), ctx["hs"])
                    soil = piece.buffer(-.25)
                    m.drape("soil", soil, 0.08, 2.0, SOIL)
                    if soil.area > 10:
                        rows = poly.buffer(-1.2)
                        for k in range(3):
                            strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.2 + .3 * k),
                                                corners[3] + (corners[2] - corners[3]) * (0.2 + .3 * k)]).buffer(.22)
                            st = strip.intersection(rows)
                            if not st.is_empty and st.area > 1:
                                m.drape("grass", st, 0.13, 2.0, "#8fa06a")
                    a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
                    bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
                    if not ctx["hs"].buffer(.4).covers(Point(*a)) and not ctx["hs"].buffer(.4).covers(Point(*bb)):
                        _clothesline(m, a, bb, rng("m2635219124", "cloth"), 2)


def place(cell):
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]

    def ok(x, y):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        return True

    for n, x, y, rot in (
        ("furniture/bench_iron", 6363.0, -954.0, 200),      # park tree (6362,-953)
        ("furniture/bench_iron", 6370.0, -961.0, 20),       # park tree (6369,-960)
        ("furniture/bench", 6353.0, -961.0, 110),           # park tree (6352,-960)
        ("furniture/bin_steel", 6204.5, -809.0, 0),         # mapped waste disposal (6204,-810)
        ("furniture/bin_steel", 6206.5, -812.5, 40),        # mapped recycling (6207,-813)
        ("furniture/bike_rack", 6222.0, -806.0, 90),        # East Plaza front
        ("furniture/slide", 6379.0, -961.0, 200),      # playground (6377,-959)
        ("furniture/swing", 6375.0, -957.0, 20),
    ):
        if ok(x, y):
            yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()