"""Cell c01_-8 (Boyana East, x -1600..-1400, y -3200..-3000): the wooded south-west
corner of the cell - the park of Резиденция Бояна with its forest, crossed by the
service road, and on the road below one old single-floor house of the mahala with
the "Резиденция Бояна" bus stop at the crossing.

What is added here (the shared modules leave these empty):
  - a worn dirt path from the house front door to the service road and a gravel
    apron in front of it (the yard door opens onto bare dirt)
  - a low wooden fence along the house yard towards the road, with a gate gap
  - a bench and a bin by the bus stop, the shelter-free stop's waiting place
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.1
DZ_PATH = 0.09
DZ_SOIL = 0.08
SOIL = "#c9beaa"
GRAVEL_DZ = 0.10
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


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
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


def _house_front(b):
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


def _yard_fence(m, ctx, ring_pts, r):
    """Low wooden stake fence: stakes every ~1.8 m, two rails, gate gap left open."""
    P = [np.asarray(p, float) for p in ring_pts]
    gap = rng(r, "gap").randrange(len(P))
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
            bad = (i == gap) or ctx["hs"].buffer(.3).covers(Point(p[0], p[1]))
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


def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "house":
            continue
        f = _house_front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        if not ctx["paved"].is_empty:
            _, q = nearest_points(Point(start), ctx["paved"])
            if math.dist(start, (q.x, q.y)) < 80:
                worn(m, ctx, [start, (q.x, q.y)], lod=lod)
        pad(m, ctx, mx + nx * 2.4, my + ny * 2.4, 2.4)
        if lod >= 1:
            continue
        # yard fence: the plot outline, pushed out a little, gate gap towards the road
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        poly = b.poly().buffer(3.0, resolution=4)
        ring = list(poly.exterior.coords)[:-1]
        if len(ring) > 14:                                   # simplify so the fence stays cheap
            step = max(1, len(ring) // 12)
            ring = ring[::step]
        _yard_fence(m, ctx, ring, rng(b["id"], "yfence"))


def place(cell):
    """Bench and bin at the bus-free bus stop by the crossing."""
    r = rng(cell, "props")
    for p in D.points.get("bus_stop", ()):
        if p.get("cell") != cell:
            continue
        x, y = float(p["x"]), float(p["y"])
        bx, by = x + 2.2, y + 1.2
        q = R.push_out(bx, by, .6)
        if q is not None:
            bx, by = q
        z = float(ground(bx, by)) + 0.06
        ang = math.degrees(math.atan2(y - by, x - bx))       # open side towards the stop
        yield "furniture/bench_iron", bx, by, z, ang, 1.0
        yield "furniture/bin_steel", bx + 1.6, by + .8, z, 0.0, 1.0