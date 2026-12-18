"""c-13_-6, Kiliite Northeast villa quarter: streets Kalinka, Kopriva, Izgreve,
Gorska Temenuga, Akad. Mihail Arnaudov. Small houses (1-3 floors) on big green
plots, garage rows behind some of them, open grass blocks between.

What the shared modules leave empty, added here (lod 0 only; lod 1 keeps the
flat paths, lod 2 nothing):
  - worn dirt paths: front path where no garden fence blocks it, back/side path
    to every house, desire lines across the big grass blocks;
  - clothes lines with laundry in the back yards;
  - trimmed hedge strips along the street side of some houses;
  - gravel aprons in front of the garage rows;
  - place(): benches under trees and bins at the grass blocks.
Everything follows ground(x, y); nothing in a traffic lane, nothing inside a
building. Fence runs are replicated from ground/barriers._gardens so paths never
cross a fence that is already there.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, kit
from ks import roads as R
from ks.build import arch_of

CELL = "c-13_-6"
PATH_DZ = 0.075          # worn dirt a little above the yard/grass drape (0.06)
PATH_W = 1.0             # front path width
BACK_W = 0.8             # back path width
CLOTH = ["#b9c4cc", "#c9c2b2", "#aebdc4", "#d3d0c8", "#c4b8a8"]   # faded laundry


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    return [q for q in getattr(g, "geoms", [])]


def _gz(P):
    P = np.asarray(P)
    return ground(P[:, 0], P[:, 1])


def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints (copy of barriers helper)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]: continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q); break
                if step is None: break
                j, q = step
                used[j] = True
                if which: run.append(q)
                else: run.insert(0, q)
        runs.append(run)
    return runs


def _fence_runs(cell, yards, houses, pav):
    """The garden fence runs ground/barriers will build (same order, same accept
    rules), so the worn paths can stay clear of them."""
    pb = pav.buffer(0.9)
    hp = [Polygon(b.ring) for b in houses]
    accepted = []
    out = []
    for y in yards:
        if y.area < 60 or not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue
            accepted.append(ls)
            out.append(ls)
    return out


def _road_dir(b, road_lines):
    """Unit vector from the building centre to the nearest road, and the point."""
    c = Point(b.centre)
    best, bd = None, 1e18
    for ls in road_lines:
        p = ls.interpolate(ls.project(c))
        d = c.distance(p)
        if d < bd: bd, best = d, p
    v = np.array([best.x - b.centre[0], best.y - b.centre[1]])
    L = np.hypot(*v) or 1.0
    return v / L, best


def _hit(yard, start, v):
    """First point of the yard boundary from start along direction v."""
    ray = LineString([start, np.asarray(start) + np.asarray(v) * 40.0])
    inter = yard.boundary.intersection(ray)
    pts = []
    for g in (inter.geoms if hasattr(inter, "geoms") else [inter]):
        if g.is_empty: continue
        pts.extend(list(g.coords))
    if not pts: return None
    return min(pts, key=lambda p: (p[0] - start[0]) ** 2 + (p[1] - start[1]) ** 2)


def _ring_point(b, p):
    """Closest point of the building outline to p."""
    ring = LineString([tuple(q) for q in b.ring] + [tuple(b.ring[0])])
    p = ring.interpolate(ring.project(Point(p)))
    return (p.x, p.y)


def build(cell, m, lod):
    sf = surfaces(cell)
    yards = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon" and y.area >= 60]
    pav = sf.get("pavement")
    if pav is None: return
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    road_lines = [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", cell)]
    fences = _fence_runs(cell, yards, houses, pav)

    if lod == 0:
        for b in houses:
            r = rng(b.id, "yard")
            c = b.centre
            v, road_p = _road_dir(b, road_lines)
            my = min(yards, key=lambda y: y.distance(Point(c))) if yards else None
            if my is None: continue
            # ---- front worn path, only where no garden fence is in the way
            s0 = _hit(my, c, v)
            if s0 is not None:
                s1 = _ring_point(b, s0)
                mid = ((s0[0] + s1[0]) / 2 - v[1] * r.uniform(-1.5, 1.5),
                       (s0[1] + s1[1]) / 2 + v[0] * r.uniform(-1.5, 1.5))
                path = LineString([s0, mid, s1])
                if all(path.distance(f) > 1.0 for f in fences):
                    m.drape("soil", path.buffer(PATH_W / 2, cap_style=2), PATH_DZ, step=1.0)
            # ---- back / side path to the rear of the plot
            wb = -v
            s0b = _hit(my, c, wb)
            if s0b is not None:
                s1b = _ring_point(b, s0b)
                pathb = LineString([s0b, ((s0b[0] + s1b[0]) / 2 + wb[1] * r.uniform(-1.2, 1.2),
                                          (s0b[1] + s1b[1]) / 2 - wb[0] * r.uniform(-1.2, 1.2)), s1b])
                m.drape("soil", pathb.buffer(BACK_W / 2, cap_style=2), PATH_DZ, step=1.0)
                # ---- clothes line in the back yard
                if r.random() < 0.32:
                    a = np.array(midpoint(pathb, 0.65))
                    n = np.array([-wb[1], wb[0]])
                    p1, p2 = a - n * 2.0, a + n * 2.0
                    if my.contains(Point(*p1)) and my.contains(Point(*p2)) and not R.in_lane(*p1) and not R.in_lane(*p2):
                        for p in (p1, p2):
                            m.tube("concrete", [(p[0], p[1], ground(*p) - 0.1), (p[0], p[1], ground(*p) + 1.75)], 0.045, 6)
                        m.tube("metal_dark", [(p1[0], p1[1], ground(*p1) + 1.7), (p2[0], p2[1], ground(*p2) + 1.7)], 0.008, 4)
                        for t in (0.3, 0.62):
                            q = p1 + (p2 - p1) * t
                            w = 0.85 + 0.3 * r.random()
                            n2 = n * w / 2
                            za = ground(q[0], q[1]) + 1.68
                            hz = 1.1 + 0.2 * r.random()
                            m.quad("fabric", (q[0] - n2[0], q[1] - n2[1], za), (q[0] + n2[0], q[1] + n2[1], za),
                                   (q[0] + n2[0], q[1] + n2[1], za - hz),
                                   (q[0] - n2[0], q[1] - n2[1], za - hz), CLOTH[int(r.random() * len(CLOTH)) % len(CLOTH)])
            # ---- trimmed hedge along the street side of the house
            r2 = rng(b.id, "hedge")
            if r2.random() < 0.22:
                cand = [e for e in b.edges if e.get("road") and (e.get("party") or 0) <= 0.5 and e["len"] > 5]
                if cand:
                    e = max(cand, key=lambda e: e["len"])
                    i = e["i"]
                    p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
                    n = np.array([-(q - p)[1], (q - p)[0]], float)
                    n /= np.hypot(*n) or 1
                    if shapely.Point(*(p + q) / 2 + n).distance(Point(b.centre)) > shapely.Point(*(p + q) / 2 - n).distance(Point(b.centre)):
                        n = -n
                    L = e["len"] - 2.0
                    u = (q - p) / (np.hypot(*(q - p)) or 1)
                    a0 = p + u * 1.0 + n * 1.3
                    P = np.array([a0, a0 + u * L * 0.5, a0 + u * L])
                    ok = all(not R.in_lane(*pnt) and not any(Polygon(h.ring).contains(Point(*pnt)) for h in houses)
                             for pnt in P)
                    if ok:
                        kit.hedge(m, P, _gz(P), 0.9, lod, r2)

    # ---- garage aprons (lod 0 and 1)
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "utility" or (b.kind or "") not in ("garage", "garages"): continue
        ring = b.ring
        best, bl = None, -1
        for i in range(len(ring)):
            p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            L = np.hypot(*(q - p))
            if L > bl: bl, best = L, (p, q, i)
        p, q, i = best
        u = (q - p) / bl
        n = np.array([-u[1], u[0]])
        mid = (p + q) / 2
        if shapely.Point(*mid + n).distance(Point(b.centre)) > shapely.Point(*mid - n).distance(Point(b.centre)):
            n = -n
        if R.in_lane(*(mid + n * 2.0)): continue
        rr = rng(b.id, "apron")
        a = p + n * 1.6
        bpt = q + n * 1.6
        m.drape("gravel", LineString([a, (a + bpt) / 2 + n * rr.uniform(-.3, .3), bpt]).buffer(1.6, cap_style=2), PATH_DZ - .02, step=1.0)

    # ---- desire lines across the big grass blocks
    if lod == 0:
        for g in [y for y in _polys(sf.get("grass")) if y.geom_type == "Polygon" and y.area > 1200]:
            r = rng(cell, "desire", round(g.centroid.x), round(g.centroid.y))
            bpts = list(g.exterior.coords)
            for k in range(2):
                p0 = min(bpts, key=lambda p: min(ls.distance(Point(p)) for ls in road_lines))
                # far side: the boundary point farthest from p0
                p1 = max(bpts, key=lambda p: Point(p).distance(Point(p0)))
                if Point(p1).distance(Point(p0)) < 8: continue
                mid = ((p0[0] + p1[0]) / 2 + r.uniform(-4, 4), (p0[1] + p1[1]) / 2 + r.uniform(-4, 4))
                line = LineString([p0, mid, p1]).intersection(g)
                if line.is_empty: continue
                parts = getattr(line, "geoms", [line])
                for q in parts:
                    if q.length > 6:
                        m.drape("soil", q.buffer(0.45, cap_style=2), PATH_DZ, step=1.0)


def midpoint(ls, t):
    p = ls.interpolate(ls.length * t)
    return (p.x, p.y)


def place(cell):
    sf = surfaces(cell)
    for g in [y for y in _polys(sf.get("grass")) if y.geom_type == "Polygon" and y.area > 1200]:
        r = rng(cell, "furn", round(g.centroid.x))
        trees = [p for p in D.points["tree"] if p.get("cell") == cell and g.contains(Point(p["x"], p["y"]))]
        if not trees: continue
        t = trees[int(r.random() * len(trees))]
        x, y = t["x"] + r.uniform(-1.5, 1.5), t["y"] + r.uniform(-1.5, 1.5)
        if not g.contains(Point(x, y)): continue
        ang = math.degrees(math.atan2(g.centroid.y - y, g.centroid.x - x))
        yield "furniture/bench", x, y, ground(x, y) + 0.06, ang, 1.0
        if r.random() < 0.7:
            bx, by = x + r.uniform(-2, 2), y + r.uniform(-2, 2)
            if g.contains(Point(bx, by)):
                yield "furniture/bin_steel", bx, by, ground(bx, by) + 0.06, r.uniform(0, 360), 1.0