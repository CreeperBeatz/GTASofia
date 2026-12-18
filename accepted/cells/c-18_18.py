"""c-18_18 — the old village core of Suhodol (Sofia): houses of 1900-2009 around
the church of Sv. Georgi, the Komexspert shop on Traian Tanov, sheds and orchard.

The ground modules already pave the streets and fence the house yards that touch
the pavement. What is missing here is the village itself: the open grass frontages
between road and house get their own front fence (wall / bars / hedge / sheeted,
with a gate), a worn dirt path from the gate to the front door, kitchen gardens
and clothes lines in the yards, and draped paving for the church and shop
forecourts. lod 1 gets nothing: from 300 m the fences are not worth triangles.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

CELL = "c-18_18"

PAVE_Z = 0.13          # same level as the pavement module, kept 3 cm clear below
DIRT_Z = 0.08          # worn dirt path over the grass (grass sits at 0.06)
SOIL_Z = 0.09          # kitchen-garden beds
FENCE_LATER = 0.45     # fence stands this far behind the pavement edge
GATE_W = 2.0           # gate opening in a front fence
POST = 2.5             # fence post spacing

PLASTER = ("#cfc4b9", "#d8cfc2", "#b9ab9c", "#c6b9ab", "#aca093", "#d2c9bb")
BRICK = ("#9d5f4b", "#a76a52", "#8f5646")
BARS = "#84898e"
SHEET = ("#8a6f52", "#7c6a55", "#93795c", "#6f6152")
WOOD = "#7a6248"
METAL = "#6f7478"
CONCRETE = "#a09c94"
CLOTH = ("#b9b3a8", "#8f9aa3", "#a38f8f", "#9aa38f")


# ---------------------------------------------------------------- small helpers
def _roads(cell):
    """Every road whose line enters the cell box, as (LineString, width)."""
    bx = cell_box(cell)
    out = []
    for r in D.roads:
        if r.get("tunnel") or len(r.get("pts", [])) < 2:
            continue
        l = LineString(r["pts"])
        if l.intersects(bx):
            out.append((l, float(r["width"])))
    return out


def _houses(cell):
    """Dwellings with a front yard: the archetypes the ground module fences too."""
    from ks.build import arch_of
    return [b for b in D.in_cell("buildings", cell)
            if arch_of(b) == "house" and b["levels"] <= 3]


def _chain(segs):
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
                        step = (j, q)
                        break
                if step is None:
                    break
                j, q = step
                used[j] = True
                if which:
                    run.append(q)
                else:
                    run.insert(0, q)
        runs.append(LineString(run))
    return runs


def _garden_runs(cell):
    """The yard-edge runs the barriers module builds fences along (its own logic)."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None:
        return []
    hp = [Polygon(b.ring) for b in _houses(cell)]
    pb = pav.buffer(0.9)
    segs = []
    for y in (yards.geoms if yards.geom_type == "MultiPolygon" else [yards]):
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        if not any(y.distance(h) < 14 for h in hp):
            continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
    return [r for r in _chain(segs) if r.length >= 3]


def _pavement_outer(rl, p, n, sf):
    """How far the pavement reaches from the road centre line towards the house."""
    pav = sf.get("pavement")
    if pav is None:
        return 0.0
    outer = 0.0
    px, py = (p.x, p.y) if hasattr(p, "x") else p
    for o in np.arange(2.0, 9.0, 0.25):
        if pav.contains(Point(px + n[0] * o, py + n[1] * o)):
            outer = o
        elif outer:
            break
    return outer


# ---------------------------------------------------------------- fence pieces
def _seg_samples(m, a, b, step):
    """Points along a-b every <= step m, z from the terrain (fences follow ground)."""
    L = math.dist(a, b)
    n = max(1, int(math.ceil(L / step)))
    P = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    return [(x, y, ground(x, y)) for x, y in P]


def _plaster_wall(m, P, h, col, r):
    for (x0, y0, z0), (x1, y1, z1) in zip(P[:-1], P[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-9
        nx, ny = dy / L, -dx / L                       # right of the run
        t = 0.18
        for s in (t / 2, -t / 2):
            m.quad("plaster", (x0 + nx * s, y0 + ny * s, z0), (x1 + nx * s, y1 + ny * s, z1),
                   (x1 + nx * s, y1 + ny * s, z1 + h), (x0 + nx * s, y0 + ny * s, z0 + h),
                   color=col)
        m.quad("plaster", (x0, y0, z0 + h), (x1, y1, z1 + h),
               (x1 + nx * t, y1 + ny * t, z1 + h), (x0 + nx * t, y0 + ny * t, z0 + h),
               color=r.choice(("#bdb6ac", "#c9c2b6")))


def _bar_fence(m, P, h, r):
    for (x0, y0, z0), (x1, y1, z1) in zip(P[:-1], P[1:]):
        m.quad("concrete", (x0, y0, z0), (x1, y1, z1), (x1, y1, z1 + 0.22), (x0, y0, z0 + 0.22),
               color=CONCRETE)
        m.quad("metal", (x0, y0, z0 + h - 0.05), (x1, y1, z1 + h - 0.05),
               (x1, y1, z1 + h + 0.03), (x0, y0, z0 + h + 0.03), color=BARS)
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(L / 0.5)))
        for k in range(n):
            f = k / n
            x, y, z = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f
            m.quad("metal", (x - 0.025, y, z + 0.2), (x + 0.025, y, z + 0.2),
                   (x + 0.025, y, z + h), (x - 0.025, y, z + h), color=BARS)


def _hedge(m, P, h, r):
    for (x0, y0, z0), (x1, y1, z1) in zip(P[:-1], P[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(L / 1.05)))
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n
            ax, ay, az = x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0, z0 + (z1 - z0) * f0
            bx, by, bz = x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1, z0 + (z1 - z0) * f1
            m.quad("hedge", (ax, ay, az), (bx, by, bz), (bx, by, bz + h), (ax, ay, az + h),
                   uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _sheet_fence(m, P, r):
    h = 1.75
    for (x0, y0, z0), (x1, y1, z1) in zip(P[:-1], P[1:]):
        m.quad("wood", (x0, y0, z0 + 0.05), (x1, y1, z1 + 0.05), (x1, y1, z1 + h), (x0, y0, z0 + h),
               color=r.choice(SHEET))
        m.quad("wood", (x0, y0, z0 + h - 0.06), (x1, y1, z1 + h - 0.06),
               (x1, y1, z1 + h + 0.04), (x0, y0, z0 + h + 0.04), color=r.choice(("#5d4c3a", "#6b5a46")))
    for x, y, z in P[::2]:
        m.box("wood", (x, y, z + h / 2), (0.1, 0.1, h), color=WOOD, bottom=False)


def _gate(m, x, y, z, ang, w, kind, r):
    """Two posts and one leaf folded back along the fence."""
    ca, sa = math.cos(ang), math.sin(ang)
    for u in (-w / 2, w / 2):
        m.box("concrete", (x + u * ca, y + u * sa, z + 0.6), (0.16, 0.16, 1.2), color=CONCRETE)
    lx, ly = x + (w / 2) * ca, y + (w / 2) * sa
    a2 = ang + math.radians(75)
    ex, ey = lx + w * math.cos(a2), ly + w * math.sin(a2)
    for zz in (0.25, 1.05):
        m.quad(kind if kind != "wood" else "wood", (lx, ly, z + zz), (ex, ey, z + zz),
               (ex, ey, z + zz + 0.06), (lx, ly, z + zz + 0.06),
               color=WOOD if kind == "wood" else METAL)
    for f in (0.0, 0.5, 1.0):
        px, py = lx + (ex - lx) * f, ly + (ey - ly) * f
        m.quad(kind if kind != "wood" else "wood", (px - 0.02, py, z + 0.25), (px + 0.02, py, z + 0.25),
               (px + 0.02, py, z + 1.11), (px - 0.02, py, z + 1.11),
               color=WOOD if kind == "wood" else METAL)


def _front_fence(m, kind, F, r):
    """One fence run F = [(x, y)] with terrain-following samples."""
    P = _seg_samples(m, F[0], F[1], POST)
    if kind == "wall":
        _plaster_wall(m, P, r.uniform(0.85, 1.05), r.choice(PLASTER), r)
    elif kind == "bars":
        _bar_fence(m, P, r.uniform(1.45, 1.7), r)
    elif kind == "hedge":
        _hedge(m, P, r.uniform(1.05, 1.2), r)
    else:
        _sheet_fence(m, P, r)
    for x, y, z in P[::3]:
        if kind in ("bars", "sheet"):
            m.box("concrete" if kind == "bars" else "wood", (x, y, z + 0.6), (0.1, 0.1, 1.2),
                  color=CONCRETE if kind == "bars" else WOOD)


# ---------------------------------------------------------------- main build
def build(cell, m, lod):
    if lod >= 1:
        return
    sf = surfaces(cell)
    roads = _roads(cell)
    runs = _garden_runs(cell)
    hs = unary_union([Polygon(b.ring) for b in D.in_cell("buildings", cell)])
    bx = cell_box(cell)
    inner = sbox(bx.bounds[0] + 1.5, bx.bounds[1] + 1.5, bx.bounds[2] - 1.5, bx.bounds[3] - 1.5)
    r = rng(cell, "village")

    for b in _houses(cell):
        rg = rng(b.id, "front")
        poly = Polygon(b.ring)
        c = poly.centroid
        # nearest road and the footprint edge that faces it
        best = None
        for rl, w in roads:
            for e in _edges(poly):
                mid = e.centroid
                d = rl.distance(mid)
                if 4.0 < d < 22 and (best is None or d < best[0]):
                    best = (d, rl, w, e)
        if best is None:
            continue
        d_c, rl, w, e = best
        p = rl.interpolate(rl.project(c))                     # closest point on the road
        n = np.array([c.x - p.x, c.y - p.y], float)
        n /= np.linalg.norm(n) or 1
        outer = _pavement_outer(rl, p, n, sf) or w / 2 + 0.9
        t = max(w / 2 + 0.4, outer + FENCE_LATER)
        fd = d_c                                             # centre line -> front edge
        room = fd - t
        # fence line: front edge shifted towards the road so it stands at t
        sh = fd - t
        a = (e.coords[0][0] - n[0] * sh, e.coords[0][1] - n[1] * sh)
        bq = (e.coords[1][0] - n[0] * sh, e.coords[1][1] - n[1] * sh)
        fl = LineString([a, bq]).intersection(inner)
        parts = ([] if fl.is_empty else
                 [g for g in (fl.geoms if fl.geom_type == "MultiLineString" else [fl])
                  if g.geom_type == "LineString" and g.length >= 2.5])
        fenced = bool(parts) and min(run.distance(fl) for run in runs) < 3.0
        kind = rg.choices(("wall", "bars", "hedge", "sheet"), (38, 26, 22, 14))[0]
        ang_e = math.atan2(e.coords[1][1] - e.coords[0][1], e.coords[1][0] - e.coords[0][0])
        gp, ang = None, ang_e
        if room >= 1.4 and not fenced and parts:
            for pl in parts:
                gc = pl.project(Point(c.x, c.y))
                g0, g1 = max(0.0, gc - GATE_W / 2), min(pl.length, gc + GATE_W / 2)
                segs = [(0.0, g0), (g1, pl.length)] if g1 - g0 < pl.length - 0.3 else [(0.0, pl.length)]
                for u0, u1 in segs:
                    if u1 - u0 < 0.4:
                        continue
                    p0, p1 = pl.interpolate(u0), pl.interpolate(u1)
                    _front_fence(m, kind, [(p0.x, p0.y), (p1.x, p1.y)], rg)
                if 0.8 < gc < pl.length - 0.8 and g1 - g0 > 0.8 and gp is None:
                    gp = pl.interpolate(gc)
                    ang = math.atan2(pl.coords[-1][1] - pl.coords[0][1], pl.coords[-1][0] - pl.coords[0][0])
                    _gate(m, gp.x, gp.y, ground(gp.x, gp.y), ang, min(GATE_W, g1 - g0),
                          rg.choice(("wood", "metal")), rg)
        # worn dirt path: pavement edge -> gate -> front door (not across a
        # fence the ground module already built: it has no gate of its own)
        if not fenced:
            if gp is not None:
                s0 = (gp.x - n[0] * (outer + 0.15 - t), gp.y - n[1] * (outer + 0.15 - t))
            else:
                pg = rl.interpolate(rl.project(c))
                s0 = (pg.x + n[0] * (outer + 0.15), pg.y + n[1] * (outer + 0.15))
            door = poly.exterior.interpolate(poly.exterior.project(Point(s0[0], s0[1])))
            path = LineString([s0, (door.x, door.y)]).buffer(0.65, cap_style=2).intersection(inner)
            if not path.is_empty and path.area > 0.5:
                m.drape("soil", path, DIRT_Z, 2)
        # kitchen garden / clothes line in the yard, flower beds on tight frontages
        if room >= 3.5 and not fenced and parts and rg.random() < 0.4:
            _veg(m, parts[0], n, (t + fd) / 2, e.length, rg)
        elif gp is not None and rg.random() < 0.35:
            _clothes(m, gp, n, (t + fd) / 2, ang, rg)
        elif room < 1.4:
            _flowerbed(m, e, n, rg)

    # church and shop forecourts
    _forecourt(m, sf, hs, (-5396, 2098, -5366, 2112), "paving")
    _forecourt(m, sf, hs, (-5269, 2140.5, -5253, 2147.5), "paving")


def _edges(poly):
    cs = list(poly.exterior.coords)
    return [LineString([cs[i], cs[i + 1]]) for i in range(len(cs) - 1)]


def _veg(m, fl, n, dist, elen, r):
    """Three soil beds parallel to the fence, in the yard behind it."""
    a = fl.interpolate(fl.length / 2 - elen * 0.25)
    b = fl.interpolate(fl.length / 2 + elen * 0.25)
    for k in (-1.1, 0.0, 1.1):
        off = dist + k
        ax, ay = a.x - n[0] * off, a.y - n[1] * off
        bx, by = b.x - n[0] * off, b.y - n[1] * off
        bed = LineString([(ax, ay), (bx, by)]).buffer(0.42, cap_style=2)
        bed = bed.intersection(sbox(*cell_box(CELL).bounds).buffer(-1.5))
        if not bed.is_empty and bed.area > 0.3:
            m.drape("soil", bed, SOIL_Z, 2)


def _flowerbed(m, e, n, r):
    """A flower bed along the front wall where there is no room for a fence."""
    u0 = r.uniform(0.1, 0.35)
    p0 = e.interpolate(u0 * e.length)
    p1 = e.interpolate((u0 + 0.4) * e.length)
    q0 = (p0.x - n[0] * 0.55, p0.y - n[1] * 0.55)
    q1 = (p1.x - n[0] * 0.55, p1.y - n[1] * 0.55)
    bed = LineString([q0, q1]).buffer(0.35, cap_style=2)
    bed = bed.intersection(sbox(*cell_box(CELL).bounds).buffer(-1.5))
    if not bed.is_empty and bed.area > 0.3:
        m.drape("soil", bed, SOIL_Z, 2)


def _clothes(m, gp, n, dist, ang, r):
    """Two posts and a line with a couple of cloths, across the yard."""
    cx, cy = gp.x - n[0] * dist, gp.y - n[1] * dist
    ca, sa = math.cos(ang), math.sin(ang)
    for u in (-2.6, 2.6):
        x, y = cx + u * ca, cy + u * sa
        m.box("wood", (x, y, ground(x, y) + 0.8), (0.08, 0.08, 1.6), color=WOOD)
    z = ground(cx, cy) + 1.55
    m.quad("metal", (cx - 2.6 * ca, cy - 2.6 * sa, z), (cx + 2.6 * ca, cy + 2.6 * sa, z),
           (cx + 2.6 * ca, cy + 2.6 * sa, z + 0.02), (cx - 2.6 * ca, cy - 2.6 * sa, z + 0.02),
           color=METAL)
    for u, col in ((-1.2, r.choice(CLOTH)), (0.9, r.choice(CLOTH))):
        x, y = cx + u * ca, cy + u * sa
        m.quad("fabric", (x - 0.3 * ca, y - 0.3 * sa, z), (x + 0.3 * ca, y + 0.3 * sa, z),
               (x + 0.3 * ca, y + 0.3 * sa, z - 0.7), (x - 0.3 * ca, y - 0.3 * sa, z - 0.7),
               color=col)


def _forecourt(m, sf, hs, rect, mat):
    g = sbox(*rect).intersection(sbox(*cell_box(CELL).bounds).buffer(-1.5))
    for k in ("pavement", "carriageway"):
        q = sf.get(k)
        if q is not None:
            g = g.difference(q)
    g = g.difference(hs.buffer(0.2))
    if g.is_empty or g.area < 4:
        return
    m.drape(mat, g, PAVE_Z, 4)


def place(cell):
    g = ground
    yield "furniture/bench_iron", -5383.0, 2106.0, g(-5383.0, 2106.0) + PAVE_Z, 90, 1.0
    yield "furniture/bin_steel", -5389.5, 2106.0, g(-5389.5, 2106.0) + PAVE_Z, 0, 1.0
    yield "furniture/bench_iron", -5291.6, 2128.4, g(-5291.6, 2128.4) + PAVE_Z, 180, 1.0
    yield "furniture/bin_steel", -5257.5, 2145.3, g(-5257.5, 2145.3) + PAVE_Z, 0, 1.0
