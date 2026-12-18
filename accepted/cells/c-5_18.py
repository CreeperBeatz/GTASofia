"""c-5_18 place details: the gravel street 746-та and its dirt service road.
Worn footpaths from every house to its street, low wooden garden fences with gate gaps
where the path meets the road, clotheslines in the backyards, bins and shrubs by the wall.
Ground patchwork (apron, yard) already comes from ground/terrain.py; everything here is
draped >= 2 cm above it and stays out of the traffic lanes."""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

PATH_DZ, PATH_W = .10, 1.5            # footpath above the terrain apron (.08), below the 0.2 m check line
FENCE_OFF, POST_H, POST_STEP = 2.0, 1.05, 2.6
WOOD = ["#8a7c66", "#7d7263", "#95897a", "#6f675a", "#87796a"]
SOIL, GRAVEL, SOIL2 = "#efe8d8", "#eae4d4", "#f2ecdd"


def _net(cell):
    """(cell roads as (record, line), drivable-lane union slightly wider than the mapped carriageway)."""
    roads = [(r, LineString([(p[0], p[1]) for p in r["pts"]])) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    lane = unary_union([L.buffer(r["width"] / 2 + .15, cap_style=2) for r, L in roads if r["kind"] in R.DRIVE] or [Point(1e9, 1e9)])
    return roads, lane


def _front(b, roads):
    """(centroid, nearest point on the nearest road, distance, road record, road line) or None."""
    C = b.poly().centroid
    best = min(((L.distance(C), r, L) for r, L in roads), key=lambda t: t[0], default=None)
    if best is None or best[0] > 60: return None
    d, r, L = best
    F = L.interpolate(L.project(C))
    return C, (F.x, F.y), d, r, L


def _tint(base, r, k=.07):
    """Lighten / darken a hex colour a little, per patch."""
    f = 1 + (r.random() * 2 - 1) * k
    c = [min(255, max(0, round(int(base[i:i + 2], 16) * f))) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(c)


def _fence_run(m, lod, L, s0, s1, side, off, gates, col, cb, polys):
    """One merged fence line parallel to the road: posts and two rails at lod0, a plain strip at lod1.
    Segments are dropped where a gate is, where a house stands on the line and outside the cell."""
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
        # worn footpath from the wall facing the street to the carriageway edge
        hit = LineString([C.coords[0], F]).intersection(P.boundary)
        if not hit.is_empty:
            q = min(getattr(hit, "geoms", [hit]), key=lambda g: math.dist(g.coords[0], F))
            p0 = q.coords[0]
            g = LineString([p0, F]).buffer(PATH_W / 2, cap_style=1).intersection(cb).difference(allb).difference(lane)
            if not g.is_empty and g.area > 1:
                r0 = rng(b["id"], "path")
                mat = "soil" if r0.random() < .6 else "gravel"
                m.drape(mat, g, PATH_DZ, step, _tint(SOIL if mat == "soil" else GRAVEL, r0))
        # garden fence along the street for about half of the houses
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
    # clotheslines in the backyards, away from the street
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
        if r.random() < .4:                                     # bin by the wall facing the street
            x, y = p0[0] + ux * 1.4, p0[1] + uy * 1.4
            if ok(x, y, .6): out.append(("furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0))
        if r.random() < .5:                                     # a shrub or two along the front
            for k in range(r.randint(1, 2)):
                t = (k - .5) * 3.4 + r.uniform(-.6, .6)
                x, y = p0[0] + ux * 2.8 - uy * t, p0[1] + uy * 2.8 + ux * t
                if ok(x, y, .9): out.append(("trees/shrub" if r.random() < .7 else "trees/shrub_b", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.7, 1.2)))
    # a bench and a picnic table where the track leaves the settlement for the meadow
    for name, x, y, rot in (("furniture/bench", -2707.5, 2186.5, 20.), ("furniture/picnic_table", -2711.5, 2183.0, -35.)):
        if ok(x, y, 1.2): out.append((name, x, y, ground(x, y), rot, 1.0))
    return out