"""c48_24 — the village slope east of Vasil Levski ( streets: Вера Златарева,
Петър Кунчев, Княгиня Тамара, service lanes ). The shared modules leave the
small-house district bare: plots have no boundary, no worn paths, no yard life,
and the mapped playground point east of the panel block stands empty.

Added here (lod 0):
  * front-garden fences parallel to the lane: low plaster wall, or metal tube
    railings on a concrete curb, with a gap at the gate (wall ~1.05 m, rail .95 m)
  * worn gravel path, 1.2 m wide, from the gate to each house door side
  * clothes poles (2.3 m) with faded sheets in some side yards
  * a small playground set (swing, slide, seesaw) on the playground point
  * benches under the roadside trees, two transformer cabinets
lod 1 keeps only the paths; lod 2 draws nothing.

Sizes are named constants; every spot is tested against traffic lanes (R.in_lane)
and building footprints before it is drawn.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng
from ks import roads as R

HOUSEK = ("house", "yes", "detached", "semidetached_house", "bungalow")
NORTH_Y = 3345.0                  # above this line the cell is apartment blocks, no garden fences
FENCE_O = 3.5                     # fence line distance from the lane centre, m
GATE_HW = 0.9                     # half width of the gate gap
STEP = 0.8                        # fence sampling step
WALL_H, CURB_H = 1.05, 0.26
RAIL_H = 0.55, 0.95
POST_STEP = 2.4
PATH_W = 1.2
WALLC = ["#d8d2c4", "#cfc8ba", "#c4bcac", "#dcd6c8", "#b9b2a4", "#d3c7ae"]   # sun-faded lime wash / render
CLOTH = ["#c8c2b4", "#8a949c", "#a8562e", "#5a675d", "#b4562e"]               # faded sheets
BENCH_SPOTS = [(7877.0, 3252.0), (7916.0, 3296.0), (7857.0, 3303.0), (7902.0, 3327.0)]
CAB_SPOTS = [(7899.0, 3261.0), (7836.0, 3341.0)]


def _roads_near(box):
    out = []
    for r in R.drivable():
        g = LineString([p[:2] for p in r["pts"]])
        if g.intersects(box):
            out.append((g, r["width"]))
    return out


def _bpolys(cell):
    out = []
    for b in D.buildings:
        if b.cell == cell or shapely.box(*D.cells[cell]["bounds"]).buffer(10).intersects(
                shapely.Point(b.centre[0], b.centre[1])):
            try:
                p = Polygon([tuple(q[:2]) for q in b.ring])
                if p.is_valid and p.area > 4:
                    out.append(p)
            except Exception:
                pass
    return out


def _free(x, y, bufs):
    if R.in_lane(x, y, 0.15):
        return False
    pt = Point(x, y)
    for p in bufs:
        if p.buffer(0.05).contains(pt):
            return False
    return True


def _village(cell):
    out = []
    for b in D.buildings:
        if b.cell != cell:
            continue
        if b.kind in HOUSEK and b.levels <= 3 and b.centre[1] < NORTH_Y:
            out.append(b)
    return out


def _fence_line(b, roads, bufs, bx):
    """(kept samples, gate point, door point, angle) for one house: the fence line
    parallel to its lane at FENCE_O, with a gap at the gate."""
    ring = [tuple(q[:2]) for q in b.ring]
    poly = Polygon(ring)
    c = poly.centroid
    best = None
    for g, w in roads:
        d = g.distance(c)
        if best is None or d < best[0]:
            best = (d, g, w)
    if best is None:
        return None
    d, g, w = best
    L = g.length
    s0c = g.project(c)
    q = g.interpolate(s0c)
    a1 = g.interpolate(max(0.0, s0c - 0.5)); a2 = g.interpolate(min(L, s0c + 0.5))
    t = np_norm((a2.x - a1.x, a2.y - a1.y))
    n = np_norm((t[1], -t[0]))
    side = 1.0 if (c.x - q.x) * n[0] + (c.y - q.y) * n[1] >= 0 else -1.0
    o = max(FENCE_O, w / 2 + 1.3)
    # door: ring edge midpoint nearest the lane
    me, bd = None, 1e18
    for i in range(len(ring)):
        p, qq = ring[i], ring[(i + 1) % len(ring)]
        mm = ((p[0] + qq[0]) / 2, (p[1] + qq[1]) / 2)
        dd = Point(mm).distance(q)
        if dd < bd:
            bd, me = dd, mm
    gs = g.project(Point(me))
    ang = math.degrees(math.atan2(t[1], t[0]))
    kept = []
    s = 0.0
    ss = [g.project(Point(v)) for v in ring]
    lo, hi = min(ss) - 0.8, max(ss) + 0.8
    s = lo
    while s <= hi + 1e-6:
        if abs(s - gs) > GATE_HW:
            p = g.interpolate(min(max(s, 0), L))
            x, y = p.x + n[0] * o * side, p.y + n[1] * o * side
            if bx[0] + 1.5 < x < bx[2] - 1.5 and bx[1] + 1.5 < y < bx[3] - 1.5 and _free(x, y, bufs):
                kept.append((x, y, s))
        s += STEP
    gp = g.interpolate(min(max(gs, 0), L))
    gp = (gp.x + n[0] * o * side, gp.y + n[1] * o * side)
    return kept, gp, me, ang, (t, n), (g, n, side, o, gs)


def np_norm(v):
    l = math.hypot(v[0], v[1]) or 1.0
    return (v[0] / l, v[1] / l)


def build(cell, m, lod):
    if lod > 1:
        return
    bx = D.cells[cell]["bounds"]
    roads = _roads_near(shapely.box(*bx).buffer(20))
    bufs = _bpolys(cell)
    houses = _village(cell)
    for b in houses:
      try:
        fl = _fence_line(b, roads, bufs, bx)
        if not fl:
            continue
        kept, gp, me, ang, (t, n), (g, n2, side, o, gs) = fl
        # ---- worn path gate -> door, clipped to the cell box
        dirv = np_norm((me[0] - gp[0], me[1] - gp[1]))
        wv = (-dirv[1] * PATH_W / 2, dirv[0] * PATH_W / 2)
        r0, r1 = (gp[0] + wv[0], gp[1] + wv[1]), (gp[0] - wv[0], gp[1] - wv[1])
        r2, r3 = (me[0] - wv[0], me[1] - wv[1]), (me[0] + wv[0], me[1] + wv[1])
        try:
            strip = Polygon([r0, r1, r3, r2]).buffer(0).intersection(shapely.box(*bx))
        except Exception:
            strip = None
        if strip is not None and not strip.is_empty:
            m.shape("gravel", strip, z=lambda xs, ys: ground(xs, ys) + 0.03)
        if lod > 0:
            continue
        # ---- fence
        r = rng(b.id, "fence")
        kind = r.random()
        col = r.choice(WALLC)
        seg = []
        for i in range(len(kept) - 1):
            ax, ay, as_ = kept[i]; bx2, by2, bs2 = kept[i + 1]
            if math.hypot(bx2 - ax, by2 - ay) <= STEP * 1.2:
                seg.append((ax, ay, bx2, by2))
        # gate posts at the two ends of the gap
        for s in (gs - GATE_HW, gs + GATE_HW):
            p = g.interpolate(min(max(s, 0), g.length))
            x, y = p.x + n2 * o * side, p.y + n2 * o * side
            if _free(x, y, bufs):
                m.box("concrete", (x, y, ground(x, y) + 0.6), (0.18, 0.18, 1.2), rot=ang, color="#a8a196")
        if kind < 0.62:                                   # low plaster wall
            h = WALL_H + r.uniform(-0.12, 0.2)
            for ax, ay, bx2, by2 in seg:
                L = math.hypot(bx2 - ax, by2 - ay)
                mx, my = (ax + bx2) / 2, (ay + by2) / 2
                m.box("plaster", (mx, my, ground(mx, my) + h / 2 - 0.04), (L + 0.06, 0.14, h),
                      rot=ang, color=col)
                m.box("concrete", (mx, my, ground(mx, my) + h - 0.02), (L + 0.06, 0.2, 0.07),
                      rot=ang, color="#9b9488")
        else:                                             # tube rails on a curb
            for ax, ay, bx2, by2 in seg:
                L = math.hypot(bx2 - ax, by2 - ay)
                mx, my = (ax + bx2) / 2, (ay + by2) / 2
                m.box("concrete", (mx, my, ground(mx, my) + CURB_H / 2 - 0.03), (L + 0.04, 0.16, CURB_H), rot=ang, color="#b5afa2")
            for k in range(0, len(kept), max(1, int(POST_STEP / STEP))):
                x, y, _ = kept[k]
                m.box("metal_dark", (x, y, ground(x, y) + 0.5), (0.07, 0.07, 1.0), rot=ang, color="#6d7377")
            for hgt in RAIL_H:
                pts = [(x, y, ground(x, y) + hgt) for x, y, _ in kept]
                for i in range(len(pts) - 1):
                    if math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) <= STEP * 1.2:
                        m.tube("metal_dark", [pts[i], pts[i + 1]], 0.022, 4, color="#787d80")
        # ---- clothes poles in the side yard, on some houses
        if r.random() < 0.4:
            ring = [tuple(q[:2]) for q in b.ring]
            poly = Polygon(ring)
            c = poly.centroid
            bi, bl = 0, 0
            for i in range(len(ring)):
                L = math.dist(ring[i], ring[(i + 1) % len(ring)])
                if L > bl:
                    bl, bi = L, i
            p, q = ring[bi], ring[(bi + 1) % len(ring)]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            dv = np_norm((q[0] - p[0], q[1] - p[1]))
            nv = (-dv[1], dv[0])
            if (mid[0] + nv[0] - c.x) ** 2 + (mid[1] + nv[1] - c.y) ** 2 < (mid[0] - nv[0] - c.x) ** 2 + (mid[1] - nv[1] - c.y) ** 2:
                nv = (-nv[0], -nv[1])
            sp = (mid[0] + nv[0] * 1.8, mid[1] + nv[1] * 1.8)
            a = (sp[0] - dv[0] * 1.1, sp[1] - dv[1] * 1.1); bq = (sp[0] + dv[0] * 1.1, sp[1] + dv[1] * 1.1)
            if all(bx[0] + 1.5 < p[0] < bx[2] - 1.5 and bx[1] + 1.5 < p[1] < bx[3] - 1.5 for p in (sp, a, bq)) \
                    and _free(*sp, bufs) and _free(*a, bufs) and _free(*bq, bufs):
                for e in (a, bq):
                    m.box("wood", (e[0], e[1], ground(*e) + 1.15), (0.08, 0.08, 2.3), rot=0, color="#8a7458")
                z0 = ground(*sp) + 2.2
                m.tube("metal_dark", [(a[0], a[1], z0), (bq[0], bq[1], z0)], 0.012, 4, color="#9a9a94")
                for k, cc in enumerate(r.sample(CLOTH, 2) if hasattr(r, "sample") else [CLOTH[0], CLOTH[1]]):
                    u0 = 0.25 + 0.5 * k
                    x0, y0 = a[0] + (bq[0] - a[0]) * u0, a[1] + (bq[1] - a[1]) * u0
                    w2 = 0.4
                    m.quad("fabric", (x0 - dv[0] * w2, y0 - dv[1] * w2, z0), (x0 + dv[0] * w2, y0 + dv[1] * w2, z0),
                           (x0 + dv[0] * w2, y0 + dv[1] * w2, z0 - 0.95), (x0 - dv[0] * w2, y0 - dv[1] * w2, z0 - 0.95), color=cc)
      except Exception:
        continue


def _in_house(x, y, bufs):
    pt = Point(x, y)
    return any(p.contains(pt) for p in bufs)


def place(cell):
    r = rng(cell, "place")
    bufs = _bpolys(cell)
    # playground set on the mapped point
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        q = R.push_out(x, y, 0.8)
        if q is None:
            continue
        x, y = q
        for nm, dx, dy, rot in (("swing", -2.6, 0.4, 30), ("slide", 1.8, 1.6, 120), ("seesaw", 0.6, -2.4, 200)):
            xx, yy = x + dx, y + dy
            if R.in_lane(xx, yy, 0.2) or _in_house(xx, yy, bufs):
                continue
            yield "furniture/" + nm, xx, yy, ground(xx, yy) + 0.06, rot + r.uniform(-15, 15), 1.0
    # benches under the roadside trees
    for x, y in BENCH_SPOTS:
        q = R.push_out(x, y, 0.7)
        if q is None:
            continue
        xx, yy = q
        if R.in_lane(xx, yy, 0.2) or _in_house(xx, yy, bufs):
            continue
        yield "furniture/bench", xx, yy, ground(xx, yy) + 0.06, r.uniform(0, 360), 1.0
    # transformer cabinets where the low voltage enters the village
    for x, y in CAB_SPOTS:
        q = R.push_out(x, y, 0.7)
        if q is None or R.in_lane(*q, 0.2) or _in_house(*q, bufs):
            continue
        yield "furniture/cabinet", q[0], q[1], ground(*q) + 0.0, r.uniform(0, 360), 1.0