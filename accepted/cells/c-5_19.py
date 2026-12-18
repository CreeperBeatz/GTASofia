"""c-5_19 place details: houses along the residential street in the south, and the floor of the
former military unit in the north: worn dirt tracks linking the warehouse, garages, office and
workshops, an old asphalt slab in front of the workshop, a concrete pad by the garage doors,
plus the usual footpaths, garden fences, clotheslines, bins, shrubs and a few containers."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

PATH_DZ, PATH_W = .10, 1.5
FENCE_OFF, POST_H, POST_STEP = 2.0, 1.05, 2.6
WOOD = ["#8a7c66", "#7d7263", "#95897a", "#6f675a", "#87796a"]
SOIL, GRAVEL, SOIL2 = "#efe8d8", "#eae4d4", "#f2ecdd"
# the yard tracks of the old unit: spine from the track road past garage, office to the workshops
SPINE = [(-2642, 2286), (-2650, 2310), (-2660, 2335), (-2666, 2352), (-2671, 2366), (-2674, 2380), (-2677, 2390)]
BRANCH = [(-2666, 2352), (-2652, 2365), (-2644, 2377)]
SPUR = [(-2756, 2247), (-2752, 2262), (-2749, 2277)]          # house street -> the lone warehouse west


def _net(cell):
    roads = [(r, LineString([(p[0], p[1]) for p in r["pts"]])) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    lane = unary_union([L.buffer(r["width"] / 2 + .15, cap_style=2) for r, L in roads if r["kind"] in R.DRIVE] or [Point(1e9, 1e9)])
    return roads, lane


def _front(b, roads):
    C = b.poly().centroid
    best = min(((L.distance(C), r, L) for r, L in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] > 60: return None
    d, r, L = best
    F = L.interpolate(L.project(C))
    return C, (F.x, F.y), d, r, L


def _tint(base, r, k=.07):
    f = 1 + (r.random() * 2 - 1) * k
    return "#%02x%02x%02x" % tuple(min(255, max(0, round(int(base[i:i + 2], 16) * f))) for i in (1, 3, 5))


def _fence_run(m, lod, L, s0, s1, side, off, gates, col, cb, polys):
    n = max(2, int(round((s1 - s0) / POST_STEP)) + 1)
    ss = [s0 + (s1 - s0) * i / (n - 1) for i in range(n)]
    pts = []
    for s in ss:
        p = L.interpolate(s)
        a, b = L.interpolate(max(0., s - .5)), L.interpolate(min(L.length, s + .5))
        dx, dy = b.x - a.x, b.y - a.y; l = math.hypot(dx, dy) or 1
        pts.append((p.x + (-dy / l) * side * off, p.y + (dx / l) * side * off, s))
    free = [not any(g0 - .3 < p[2] < g1 + .3 for g0, g1 in gates) and cb.contains(Point(p[0], p[1]))
            and not any(q.buffer(.35).contains(Point(p[0], p[1])) for q in polys) for p in pts]
    chains, cur = [], []
    for i, p in enumerate(pts):
        if not free[i]:
            len(cur) > 1 and chains.append(cur); cur = []; continue
        cur.append(p)
        if i == len(pts) - 1 and len(cur) > 1: chains.append(cur)
    for chain in chains:
        for part in R.clear([(x, y, 0.) for x, y, _ in chain]):
            part = [(q[0], q[1]) for q in part]
            if len(part) < 2: continue
            if lod == 0:
                for x, y in part:
                    g = ground(x, y)
                    m.box("wood", (x, y, g + POST_H / 2), (.09, .09, POST_H), 0, col)
                for (x0, y0), (x1, y1) in zip(part, part[1:]):
                    g0, g1 = ground(x0, y0), ground(x1, y1)
                    for h in (.55, .95):
                        m.tube("wood", [(x0, y0, g0 + h), (x1, y1, g1 + h)], .028, 4, col)
            else:
                for (x0, y0), (x1, y1) in zip(part, part[1:]):
                    g0, g1 = ground(x0, y0), ground(x1, y1)
                    m.quad("wood", (x0, y0, g0 + .05), (x1, y1, g1 + .05), (x1, y1, g1 + 1.), (x0, y0, g0 + 1.), col)


def build(cell, m, lod):
    cb = cell_box(cell)
    bs = D.in_cell("buildings", cell)
    roads, lane = _net(cell)
    polys = [b.poly() for b in bs]
    allb = unary_union(polys)
    step = 4 if lod == 0 else 8
    fences = {}
    for b in bs:
        fr = _front(b, roads)
        if fr is None: continue
        C, F, d, r, L = fr
        P = b.poly()
        hit = LineString([C.coords[0], F]).intersection(P.boundary)
        if not hit.is_empty:
            q = min(getattr(hit, "geoms", [hit]), key=lambda g: math.dist(g.coords[0], F))
            p0 = q.coords[0]
            g = LineString([p0, F]).buffer(PATH_W / 2, cap_style=1).intersection(cb).difference(allb).difference(lane)
            if not g.is_empty and g.area > 1:
                r0 = rng(b["id"], "path")
                mat = "soil" if r0.random() < .6 else "gravel"
                m.drape(mat, g, PATH_DZ, step, _tint(SOIL if mat == "soil" else GRAVEL, r0))
        if d < 30 and rng(b["id"], "fence").random() < .55:
            ss = [L.project(Point(x, y)) for x, y in P.exterior.coords]
            s0, s1 = max(0., min(ss) - 1.5), min(L.length, max(ss) + 1.5)
            if s1 - s0 > 3:
                mid = (s0 + s1) / 2
                a, b2 = L.interpolate(max(0., mid - 1)), L.interpolate(min(L.length, mid + 1))
                dx, dy = b2.x - a.x, b2.y - a.y; nl = math.hypot(dx, dy) or 1
                pm = L.interpolate(mid)
                side = 1 if (C.x - pm.x) * (-dy / nl) + (C.y - pm.y) * (dx / nl) >= 0 else -1
                gf = L.project(Point(*F))
                fences.setdefault((r["id"], side), [r, L, []])[2].append((s0, s1, (gf - 1.3, gf + 1.3)))
    for (rid, side), (r, L, ivs) in sorted(fences.items()):
        ivs.sort()
        merged = []
        for s0, s1, gate in ivs:
            if merged and s0 <= merged[-1][1] + 1.0:
                merged[-1][1] = max(merged[-1][1], s1); merged[-1][2].append(gate)
            else: merged.append([s0, s1, [gate]])
        off = r["width"] / 2 + FENCE_OFF
        col = WOOD[rng(rid, side, "col").randrange(len(WOOD))]
        for s0, s1, gates in merged:
            _fence_run(m, lod, L, s0, s1, side, off, gates, col, cb, polys)
    for b in bs:
        fr = _front(b, roads)
        if fr is None: continue
        C, F, d, r, L = fr
        if d > 35 or rng(b["id"], "line").random() > .3: continue
        P = b.poly()
        hit = LineString([F, C.coords[0]]).intersection(P.boundary)
        if hit.is_empty: continue
        rear = max(getattr(hit, "geoms", [hit]), key=lambda g: math.dist(g.coords[0], F)).coords[0]
        ux, uy = C.x - F[0], C.y - F[1]; l = math.hypot(ux, uy) or 1; ux, uy = ux / l, uy / l
        x, y = rear[0] + ux * 3.5, rear[1] + uy * 3.5
        px, py = -uy * 3.2, ux * 3.2
        q = [(x + px, y + py), (x - px, y - py)]
        if not all(cb.contains(Point(*v)) and not any(p2.buffer(.6).contains(Point(*v)) for p2 in polys)
                   and not lane.contains(Point(*v)) and not R.in_lane(*v, .2) for v in q + [(x, y)]): continue
        col = WOOD[rng(b["id"], "linecol").randrange(len(WOOD))]
        for v in q:
            g = ground(*v)
            m.box("wood", (v[0], v[1], g + .9), (.07, .07, 1.8), 0, col)
        m.tube("metal", [(q[0][0], q[0][1], ground(*q[0]) + 1.72), (q[1][0], q[1][1], ground(*q[1]) + 1.72)], .012, 3, "#b6b1a4")
    # ---- the floor of the former military unit: worn tracks, slab, pad
    def smooth(pts, r, jit=.8):
        L = LineString(pts); n = max(3, int(L.length / 3.5)); out = []
        for i in range(n + 1):
            s = L.length * i / n; p = L.interpolate(s)
            if 0 < i < n:
                a, b2 = L.interpolate(max(0., s - 1)), L.interpolate(min(L.length, s + 1))
                dx, dy = b2.x - a.x, b2.y - a.y; l = math.hypot(dx, dy) or 1
                j = (r.random() * 2 - 1) * jit
                p = Point(p.x - dy / l * j, p.y + dx / l * j)
            out.append((p.x, p.y))
        return out

    def track(pts, w, dz, mat, col, off=0.):
        if off: pts = [(x - off, y + off) for x, y in pts]
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cb).difference(allb)
        if not g.is_empty: m.drape(mat, g, dz, step, col)

    def road3(pts, seed, w):
        r = rng(cell, seed)
        s = smooth(pts, r)
        track(s, w + 1.6, .06, "gravel", _tint("#f0ebdf", r, .04))
        track(s, w * .38, .075, "soil", _tint("#f5efe1", r, .03), off=.22)

    road3(SPINE, "spine", 2.4)
    road3(BRANCH, "branch", 1.8)
    road3(SPUR, "spur", 1.8)
    for g, dz, mat, col in ((box(-2682, 2371, -2666, 2382), .055, "asphalt_old", "#7e7c74"),   # workshop slab
                            (box(-2670, 2331, -2658, 2337), .06, "concrete", "#b0aca0")):      # garage pad
        q = g.intersection(cb).difference(allb)
        if not q.is_empty: m.drape(mat, q, dz, step, col)


def place(cell):
    cb = cell_box(cell)
    bs = D.in_cell("buildings", cell)
    roads, lane = _net(cell)
    polys = [b.poly() for b in bs]

    def ok(x, y, gap=.7):
        p = Point(x, y)
        return cb.contains(p) and not lane.contains(p) and not R.in_lane(x, y, .2) and all(q.distance(p) > gap for q in polys)

    out = []
    for b in bs:
        r = rng(b["id"], "prop")
        fr = _front(b, roads)
        if fr is None: continue
        C, F, d, rr, L = fr
        if d > 40: continue
        P = b.poly()
        hit = LineString([C.coords[0], F]).intersection(P.boundary)
        if hit.is_empty: continue
        p0 = min(getattr(hit, "geoms", [hit]), key=lambda g: math.dist(g.coords[0], F)).coords[0]
        ux, uy = F[0] - p0[0], F[1] - p0[1]; l = math.hypot(ux, uy) or 1; ux, uy = ux / l, uy / l
        if r.random() < .4:
            x, y = p0[0] + ux * 1.4, p0[1] + uy * 1.4
            if ok(x, y, .6): out.append(("furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0))
        if r.random() < .5:
            for k in range(r.randint(1, 2)):
                t = (k - .5) * 3.4 + r.uniform(-.6, .6)
                x, y = p0[0] + ux * 2.8 - uy * t, p0[1] + uy * 2.8 + ux * t
                if ok(x, y, .9): out.append(("trees/shrub" if r.random() < .7 else "trees/shrub_b", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.7, 1.2)))
    # the unit's own clutter: containers by the warehouse, blocks and bags by the workshops
    for name, x, y, rot in (("furniture/container", -2785., 2240.5, 20.), ("furniture/container_green", -2781., 2243., -12.),
                            ("furniture/block", -2667., 2378.5, 15.), ("furniture/block", -2665.2, 2380., 60.),
                            ("furniture/trashbag", -2645.5, 2377., 0.), ("furniture/trashbag", -2646.8, 2379.2, 0.),
                            ("furniture/bin_steel", -2665.5, 2357.5, 30.), ("furniture/block", -2657.5, 2336., -20.)):
        if ok(x, y, 1.0): out.append((name, x, y, ground(x, y), rot, 1.0))
    return out