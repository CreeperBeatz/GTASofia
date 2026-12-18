"""Cell c05_36 (Krasno Selo,Moderno predgradie edge, x -800..-600, y 5600..5800):
the sparse hillside villa village of the unpaved "369-та" and "368-ма" streets -
self-built 1-floor lime-wash houses of the 1950s-2000s with small yards, garage
rows and sheds - and, in the north-east, the craft / warehouse corner along the
Sofia-Bankya railway (industrial ground, carport, stonemason hall).

What is added here (the shared modules leave these empty):
  - a gravel skin over the two mapped unpaved carriageways (they render as asphalt)
  - worn dirt paths from the house / garage front doors to the street they use
  - gravel and dirt aprons in front of the garage, shed and warehouse doors
  - street-side garden fences (bars / plaster wall / hedge / picket) with gate
    posts and open leaves where the worn path crosses
  - clothes lines beside a few houses
  - drums and pallet stacks around the workshop buildings
  - a handful of parked cars by the village street and the workshops
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

# ------------------------------------------------------------------ constants
STEP = 2.5               # m, terrain-following step of the fences
DZ_PATH = 0.09           # worn path: yard/grass sit at 0.06
DZ_SOIL = 0.08
DZ_GRAVEL = 0.10
DZ_ROAD_SKIN = 0.035     # gravel over the asphalt of the unpaved streets (ROAD_Z 0.006)
SOIL = "#c9beaa"         # light tint: vertex colour can only darken the soil texture
GATE_W = 3.0             # gate opening where a path crosses a fence
PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3")
CONCRETE = "#b2aea5"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
WOOD = ("#98826a", "#8b765e", "#a18d73")
PALISSADE = ("#79a988", "#6f9a80", "#84a88e")
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]
DRUM = ("#7c6a54", "#6e7d84", "#5f6a6e", "#8a5f43", "#77857b")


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
                cb=sbox(*D.cells[cell]["bounds"]),
                trees=[(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell])


def worn(m, ctx, pts, width=1.1, dz=DZ_PATH, color=SOIL, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return None
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)
    return ls


def pad(m, ctx, x, y, r, mat="gravel", dz=DZ_GRAVEL, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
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
    e = best[1]; i = e["i"]
    Rg = b.ring
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return (p + q) / 2, np.asarray(e["normal"], float)


def _polys(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q); break
                if step is None:
                    break
                j, q = step
                used[j] = True
                if which:
                    run.append(q)
                else:
                    run.insert(0, q)
        runs.append(run)
    return runs


# ------------------------------------------------------------------ fence builders (copied and trimmed from the shared barrier module)
def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        m.quad(mat, a, b, c, d, color)
        m.quad(mat, d, c, b, a, color)


def _cap(m, mat, P, z, h, w, t, color=None):
    prof = [(-w / 2, h), (w / 2, h), (w / 2, h + t), (-w / 2, h + t)]
    m.sweep(mat, prof, P, z=lambda xs, ys: ground(xs, ys), closed=True, color=color)


def _bar_fence(m, P, z, h, r):
    """Vertical metal bars on a low concrete base - the standard Sofia yard fence."""
    hb = 0.42
    col = RUST if r.random() < 0.12 else METAL if r.random() < 0.5 else METAL_D
    _faces(m, "concrete", P, z, -0.2, hb, CONCRETE)
    # posts every ~3.5 m
    ls = LineString(P); L = ls.length
    n = max(2, int(round(L / 3.5)))
    for k in range(n + 1):
        p = ls.interpolate(L * k / n)
        m.box("metal", (p.x, p.y, z[0] + 0 + (h + hb) / 2 - 0.1), (0.08, 0.08, h - hb + 0.2),
              0, col, bottom=False)
    # bars every 0.4 m
    nb = max(1, int(L / 0.4))
    for k in range(nb + 1):
        u = L * k / nb
        p = ls.interpolate(u)
        p2 = ls.interpolate(min(L, u + 0.1)) if u + 0.1 <= L else ls.interpolate(max(0, u - 0.1))
        dx, dy = p2.x - p.x, p2.y - p.y
        L2 = math.hypot(dx, dy) or 1
        nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        zz = float(ground(p.x, p.y)) + hb
        cb = RUST if r.random() < 0.15 else col
        m.quad("metal", (p.x - nx, p.y - ny, zz), (p.x + nx, p.y + ny, zz),
               (p.x + nx, p.y + ny, zz + h - hb), (p.x - nx, p.y - ny, zz + h - hb), cb)
        m.quad("metal", (p.x - nx, p.y - ny, zz + h - hb), (p.x + nx, p.y + ny, zz + h - hb),
               (p.x + nx, p.y + ny, zz), (p.x - nx, p.y - ny, zz), cb)
    _faces(m, "metal", P, z, h - 0.04, h + 0.01, col)


def _plaster_wall(m, P, z, h, r):
    col = r.choice(PLASTER)
    _faces(m, "plaster" if r.random() < 0.7 else "plaster_rough", P, z, -0.25, h, col)
    _cap(m, "concrete", P, z, h, 0.36, 0.09, "#a4a096")


def _picket_fence(m, P, z, h, r, palissade=True):
    col = r.choice(PALISSADE) if palissade else r.choice(WOOD)
    _faces(m, "wood", P, z, -0.15, 0.12, CONCRETE)
    ls = LineString(P); L = ls.length
    pitch = 0.24 if L < 40 else 0.34
    n = max(1, int(L / pitch))
    for k in range(n + 1):
        p = ls.interpolate(L * k / n)
        p2 = ls.interpolate(min(L, L * k / n + 0.1)) if L * k / n + 0.1 <= L else ls.interpolate(max(0, L * k / n - 0.1))
        dx, dy = p2.x - p.x, p2.y - p.y
        L2 = math.hypot(dx, dy) or 1
        nx, ny = -dy / L2 * 0.062, dx / L2 * 0.062
        zz = float(ground(p.x, p.y))
        m.quad("wood", (p.x - nx, p.y - ny, zz + 0.1), (p.x + nx, p.y + ny, zz + 0.1),
               (p.x + nx, p.y + ny, zz + h), (p.x - nx, p.y - ny, zz + h), col)
        m.quad("wood", (p.x - nx, p.y - ny, zz + h), (p.x + nx, p.y + ny, zz + h),
               (p.x + nx, p.y + ny, zz + 0.1), (p.x - nx, p.y - ny, zz + 0.1), col)
    _faces(m, "wood", P, z, h * 0.35, h * 0.35 + 0.09, "#6f5f4c")
    _faces(m, "wood", P, z, h * 0.8, h * 0.8 + 0.09, "#6f5f4c")


def _gate(m, x, y, ang, w, h, r, lod):
    """Two concrete posts in a fence gap, sometimes one metal leaf standing open."""
    if lod:
        return
    c, s = math.cos(ang), math.sin(ang)
    for u in (-w / 2, w / 2):
        xx, yy = x + u * c, y + u * s
        m.box("concrete", (xx, yy, float(ground(xx, yy)) + (h + 0.1) / 2 - 0.1),
              (0.12, 0.12, h + 0.2), math.degrees(ang), CONCRETE, bottom=False)
    if r.random() < 0.45:                                   # one leaf folded open, ~75 deg
        oa = ang + math.radians(75)
        oc, os_ = math.cos(oa), math.sin(oa)
        col = r.choice(("#42484d", "#4d545a", RUST))
        hw = w / 2 - 0.15
        x0, y0 = x - w / 2 * c, y - w / 2 * s
        z0 = float(ground(x0, y0))
        a = (x0, y0, z0 + 0.1); b = (x0 + hw * oc, y0 + hw * os_, z0 + 0.1)
        cc = (b[0], b[1], z0 + h - 0.15); d = (a[0], a[1], z0 + h - 0.15)
        m.quad("metal", a, b, cc, d, col)
        m.quad("metal", d, cc, b, a, col)
        for k in range(1, 4):                                # a few bars on the leaf
            t = k / 4
            px, py = x0 + hw * oc * t, y0 + hw * os_ * t
            m.quad("metal", (px, py, z0 + 0.15), (px + 0.04 * oc, py + 0.04 * os_, z0 + 0.15),
                   (px + 0.04 * oc, py + 0.04 * os_, z0 + h - 0.2), (px, py, z0 + h - 0.2), col)


def _clothesline(m, a, b, r, n_cloth=2):
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = float(ground(*a)), float(ground(*b))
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
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04],
               [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(CLOTH))


# ------------------------------------------------------------------ garden fences along the street
def _fence_run(m, run, lod, r, pathg, ctx, kind=None):
    """One fence run along a polyline: gaps where a worn path crosses, nothing in a lane."""
    ls = LineString(run); L = ls.length
    if L < 3:
        return
    gaps = []
    if pathg is not None:
        hit = ls.intersection(pathg)
        for q in getattr(hit, "geoms", [hit]) if hit is not None and not hit.is_empty else []:
            if q.is_empty:
                continue
            t = ls.project(q.centroid)
            gaps.append((max(0.3, t - GATE_W / 2), min(L - 0.3, t + GATE_W / 2)))
    gaps.sort()
    merged = []
    for a, b in gaps:
        if merged and a < merged[-1][1] + 0.5:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    kind = kind or r.choices(("bars", "wall", "hedge", "picket"), (42, 30, 18, 10))[0]
    h = {"hedge": 1.1 + r.uniform(-0.05, 0.15), "wall": r.uniform(1.5, 1.9),
         "bars": r.uniform(1.55, 1.8), "picket": r.uniform(1.3, 1.6)}[kind]
    # sample the run, drop steps in gaps / lanes / outside the cell
    n = max(2, int(round(L / STEP)))
    keep = []
    for k in range(n + 1):
        t = L * k / n
        p = ls.interpolate(t)
        bad = R.in_lane(p.x, p.y, 0.2) or not ctx["cb"].buffer(-1.0).covers(p)
        if not bad:
            for a, b in merged:
                if a < t < b:
                    bad = True; break
        keep.append((not bad, p))
    # build the kept stretches
    stretch = [p for ok, p in keep if ok]
    runs2 = []
    cur = []
    for (ok, p), q in zip(keep, keep[1:] + [(False, None)]):
        if ok:
            cur.append((p.x, p.y))
        else:
            if len(cur) > 1:
                runs2.append(cur)
            cur = []
    for P in runs2:
        P = np.asarray(P)
        if len(P) < 2:
            continue
        zz = np.asarray(ground(P[:, 0], P[:, 1]), float)
        if lod and kind != "hedge":
            col = {"hedge": "#4a6b33", "wall": r.choice(PLASTER), "bars": "#84898e", "picket": "#8fae94"}[kind]
            _faces(m, "flat", P, zz, 0, h, col)
            continue
        if kind == "hedge":
            kit.hedge(m, P, zz, h, lod, r)
        elif kind == "wall":
            _plaster_wall(m, P, zz, h, r)
        elif kind == "bars":
            _bar_fence(m, P, zz, h, r)
        else:
            _picket_fence(m, P, zz, h, r, palissade=r.random() < 0.6)
    # gate posts in every gap that borders a kept stretch
    for a, b in merged:
        t = (a + b) / 2
        c = ls.interpolate(t)
        p0, p1 = ls.interpolate(max(0, t - 0.8)), ls.interpolate(min(L, t + 0.8))
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        if R.in_lane(c.x, c.y, 0.2):
            continue
        _gate(m, c.x, c.y, ang, min(b - a, GATE_W), h, r, lod)


# ------------------------------------------------------------------ front gardens of the village houses
def _front_gardens(m, ctx, houses, streets, lod):
    """A small fenced front garden between the house and the street it faces:
    hedge or stake fence on three sides, the worn path leaves the gate open."""
    cb = ctx["cb"]
    made = 0
    for b in houses:
        if made >= 14:
            break
        c = b.poly().centroid
        if c.y > 5715:                                          # north of the village: workshops
            continue
        rr = rng(b.id, "fgarden")
        if rr.random() > 0.8:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = Point(mx + nx * 0.8, my + ny * 0.8)
        best = min(streets, key=lambda s: s.distance(start), default=None)
        if best is None:
            continue
        q = best.interpolate(best.project(start))
        d = start.distance(q)
        if not 5.0 <= d <= 17.0:
            continue
        # street direction at q, outward normal from the street to the house
        t = best.project(start)
        p0 = best.interpolate(max(0, t - 2)); p1 = best.interpolate(min(best.length, t + 2))
        px, py = p1.x - p0.x, p1.y - p0.y
        Lp = math.hypot(px, py) or 1
        px, py = px / Lp, py / Lp
        off = 6.0 / 2 + 0.9                                     # fence line just past the kerb
        bx, by = q.x + nx * off, q.y + ny * off
        w = 6.5 + 4.0 * rr.random()
        ca = (bx - px * w / 2, by - py * w / 2)
        cb2 = (bx + px * w / 2, by + py * w / 2)
        cc = (mx + nx * 0.6 + px * w / 2 * 0.75, my + ny * 0.6 + py * w / 2 * 0.75)
        cd = (mx + nx * 0.6 - px * w / 2 * 0.75, my + ny * 0.6 - py * w / 2 * 0.75)
        poly = Polygon([ca, cb2, cc, cd])
        if not cb.buffer(-2.0).covers(poly):
            continue
        if poly.intersection(ctx["hs"]).area > 4:
            continue
        if any(poly.buffer(-1.2).covers(Point(*t2)) for t2 in ctx["trees"]):
            continue                                            # a trunk in the middle: skip
        made += 1
        kind = rr.choices(("hedge", "hedge", "picket", "bars", "wall"), (38, 22, 20, 12, 8))[0]
        hg = {"hedge": 1.05 + rr.uniform(-0.05, 0.12), "picket": 1.25 + rr.uniform(-0.08, 0.1),
              "bars": 1.5 + rr.uniform(-0.1, 0.1), "wall": 1.5 + rr.uniform(-0.1, 0.2)}[kind]
        r2 = rng(b.id, "fgfence")
        for run in ([ca, cb2], [cb2, cc], [cd, ca]):            # street side, right, left
            _fence_run(m, run, lod, r2, None, ctx, kind=kind)
        # a dirt patch where the family walks in, and a flowerbed by the gate
        gate = LineString([ca, cb2]).interpolate(0.5)
        soil = poly.buffer(-0.5).intersection(LineString([gate, (mx, my)]).buffer(0.9, cap_style=1))
        if not soil.is_empty and soil.area > 1.5:
            m.drape("soil", soil, DZ_SOIL, 2.0, SOIL)


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell36")
    cb = ctx["cb"]

    # ---- gravel skin over the mapped unpaved carriageways ("369-та" and friends)
    for rd in D.in_cell("roads", cell):
        t = rd.get("tags") or {}
        if (t.get("surface") or "").lower() == "unpaved":
            poly = R.line(rd).buffer(rd["width"] / 2 + 0.2, cap_style=2).intersection(cb)
            if not poly.is_empty and poly.area > 20:
                m.drape("gravel", poly, DZ_ROAD_SKIN, 3.0)

    houses, utils = [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        if b["kind"] in ("house", "detached") or (b["kind"] == "yes" and (b.get("area") or 0) > 40):
            houses.append(b)
        elif b["kind"] in ("garage", "shed", "warehouse", "industrial"):
            utils.append(b)

    # ---- worn dirt paths: front door to the street, garage / shed doors to their apron
    paths = []
    streets = [R.line(rd) for rd in D.in_cell("roads", cell)
               if rd["width"] >= 5 and not (rd.get("tags") or {}).get("bridge")]
    for b in houses:
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 0.8, my + ny * 0.8)
        best = min(streets, key=lambda s: s.distance(Point(start)), default=None)
        if best is None:
            continue
        q = best.interpolate(best.project(Point(start)))
        if math.dist(start, (q.x, q.y)) > 30:
            continue
        if rng(b.id, "path").random() < 0.35:                # not every house wears a path
            continue
        ls = worn(m, ctx, [start, (q.x, q.y)], lod=lod)
        if ls is not None:
            paths.append(ls)
    for b in utils:
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.6, my + ny * 2.6, 2.2 + r.random())
    pathg = unary_union([p.buffer(1.3) for p in paths]) if paths else None

    # ---- street-side garden fences: yard edges that face the village street
    # (the shared _gardens fences the pavement side; here the other side)
    sf = ctx["sf"]
    yards = _polys(sf.get("yard"))
    pav = sf.get("pavement")
    pb = pav.buffer(1.2) if pav is not None and not pav.is_empty else None
    hp = [Polygon(b.ring) for b in houses]
    vstreet = [s for s in streets if s.distance(Point(-700, 5640)) < 60 or s.distance(Point(-790, 5700)) < 40]
    accepted = []
    for y in yards:
        if y.area < 60 or not y.intersects(cb):
            continue
        if not any(y.distance(h) < 14 for h in hp):
            continue
        segs = []
        bds = y.intersection(cb).boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                mid = LineString([p, q]).interpolate(0.5)
                if any(s.distance(mid) < 7.5 for s in vstreet) and \
                   (pb is None or LineString([p, q]).intersection(pb).length < 1.0):
                    segs.append((p, q))
        if not segs:
            continue
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3:
                continue
            if any(ls.distance(a) < 1.4 for a in accepted):
                continue
            accepted.append(ls)
            key = (round(run[0][0]), round(run[0][1]), round(run[-1][0]), round(run[-1][1]))
            _fence_run(m, run, lod, rng(cell, "garden", *key), pathg, ctx)

    # ---- fenced front gardens between the village houses and their street
    _front_gardens(m, ctx, houses, vstreet, lod)

    if lod:
        return

    # ---- clothes lines beside a few village houses
    for b in houses:
        if rng(b.id, "line").random() > 0.16:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        a = np.array([cx, cy]) + np.array([ny, -nx]) * (4.5 + 2 * r.random())
        bb = a + np.array([nx, ny]) * (6.0 + 2.5 * r.random())
        if (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))
                or R.in_lane(*a, .3) or R.in_lane(*bb, .3) or not cb.buffer(-3).covers(Point(*a))
                or not cb.buffer(-3).covers(Point(*bb))):
            continue
        _clothesline(m, a, bb, rng(b.id, "cloth"), 1 + int(rng(b.id, "cloth2").random() * 3))

    # ---- drums and pallet stacks around the workshops of the north-east corner
    for b in utils:
        if b.cell != cell or (b.poly().centroid.y < 5720):
            continue
        rr = rng(b.id, "yard")
        poly = b.poly()
        ring = list(poly.exterior.coords)
        n_dr = rr.randrange(2, 5)
        for k in range(n_dr + 2):
            i = rr.randrange(len(ring) - 1)
            p = np.asarray(ring[i], float); q = np.asarray(ring[i + 1], float)
            u = (q - p); L = float(np.hypot(*u))
            if L < 2:
                continue
            u = u / L
            n = np.array([-u[1], u[0]])
            if np.dot(_front(b)[1] if _front(b) else n, n) < 0:
                pass
            off = 1.4 + rr.random() * 1.8
            side = 1 if rr.random() < 0.5 else -1
            t = 0.2 + 0.6 * rr.random()
            x, y = p + u * (L * t) + n * side * off
            if R.in_lane(x, y, .5) or ctx["hs"].buffer(.3).covers(Point(x, y)) or not cb.buffer(-2).covers(Point(x, y)):
                continue
            z = float(ground(x, y))
            if k < n_dr:                                       # drum
                m.tube("metal", [(x, y, z - 0.05), (x, y, z + 0.88)], 0.29, 8, rr.choice(DRUM))
                m.tube("metal_dark", [(x, y, z + 0.55), (x, y, z + 0.62)], 0.30, 8, "#565b60")
            else:                                              # pallet stack
                hh = 0.14 * (1 + rr.randrange(3))
                m.box("wood", (x, y, z + hh / 2), (1.2, 0.8, hh), math.degrees(math.atan2(u[1], u[0])), "#8b765e")


def place(cell):
    """Parked cars: a few along the village street, a few by the workshops."""
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    free = unary_union([sf[n] for n in ("grass", "yard", "bare", "industrial")
                        if n in sf and not sf[n].is_empty])
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell]
    r = rng(cell, "cars")
    cars = []
    spots = []

    def ok(x, y):
        if not cb.buffer(-2.5).covers(Point(x, y)) or R.in_lane(x, y, .6):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        if not free.covers(Point(x, y)):
            return False
        if any(math.dist((x, y), t) < 1.8 for t in trees):
            return False
        if any(math.dist((x, y), c) < 6 for c in spots):
            return False
        return True

    # along 369-та / 368-ма: parallel to the kerb, on the yard side
    for rd in D.in_cell("roads", cell):
        nm = (rd.get("tags") or {}).get("name", "")
        if nm not in ("369-та", "368-ма"):
            continue
        ls = R.line(rd)
        for k in range(1, 12):
            if r.random() > 0.30:
                continue
            t = ls.length * (0.08 + 0.84 * r.random())
            p = ls.interpolate(t)
            p2 = ls.interpolate(min(ls.length, t + 1))
            ang = math.atan2(p2.y - p.y, p2.x - p.x)
            for sgn in (1, -1):
                x = p.x - math.sin(ang) * sgn * (rd["width"] / 2 + 1.4)
                y = p.y + math.cos(ang) * sgn * (rd["width"] / 2 + 1.4)
                if ok(x, y):
                    spots.append((x, y))
                    cars.append((r.choice(("punto", "hatch", "logan", "saloon", "wagon", "vaz", "compact", "suzuki")),
                                 round(x, 2), round(y, 2), round(float(ground(x, y)), 2),
                                 round((math.degrees(ang) + (0 if sgn > 0 else 180)) % 360, 1), 1.0))
                    break
    # a few by the workshop doors in the north-east
    for b in D.buildings:
        if b.cell != cell or b["kind"] not in ("warehouse", "industrial") or b.poly().centroid.y < 5740:
            continue
        if r.random() > 0.6:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        for dep in (4.0, 6.0, 8.0):
            x, y = mx + nx * dep + ny * (r.random() - 0.5) * 4, my + ny * dep - nx * (r.random() - 0.5) * 4
            if ok(x, y):
                spots.append((x, y))
                cars.append((r.choice(("ducato", "minivan", "merc", "tucson")), round(x, 2), round(y, 2),
                             round(float(ground(x, y)), 2), round(math.degrees(math.atan2(-nx, ny)), 1), 1.0))
                break
    for c in cars[:11]:
        yield "vehicles/" + c[0], *c[1:]