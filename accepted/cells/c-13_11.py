"""c-13_11 — the villa quarter of Gorna banya NE2, east half: houses of 1948-2011 along
760-та and Николай Хрелков, the shop row at the north edge and the bus stop on 760-та.

What the shared modules leave empty and this file fills:
  * the fenced front garden of every house, with a gate on the axis of the front door
  * the worn gate path (gravel / slabs) from the gate across the grass to the pavement
  * yard gravel between house and its shed or garage, soil beds by the porch
  * the bus stop on 760-та: shelter, sign, bench and a bin (the mapped point is kind "stop",
    which no shared module picks up)
Place adds fruit trees and shrubs of the gardens, and the yard cars.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, Wall
from ks import roads as RO

CELL = "c-13_11"
BX = D.cells[CELL]["bounds"]
CELLBOX = sbox(BX[0], BX[1], BX[2], BX[3])

# ---- garden geometry (metres)
FRONT_D = (7.5, 11.0)        # garden depth towards the street
BACK_D = (4.5, 7.0)
SIDE_D = (2.0, 3.0)
GATE_W = 2.4                 # gap in the fence
PATH_W = 1.35

# ---- colours: sun-faded garden walls, weathered wood, calm metal
WALL_COLS = ["#d9cfb8", "#cfc6ae", "#d6ccb6", "#c9c0aa", "#ddd4c0", "#c4bba8", "#d3c7ae", "#c8b49a"]
BRICK_COLS = ["#a87e64", "#9e755c", "#ab8268", "#a07860"]
WOOD_COLS = ["#8a7355", "#7a6549", "#93805f", "#6f5d45"]
RAIL, POST, WIRE = "#565b5e", "#6d7073", "#7d766c"
COPING = "#b3aea5"
SLAB_TINTS = ["#c9c5bb", "#bfbab0", "#d0ccc2"]
GRAVEL_T = "#d8d4cb"

_ROADS = None


def _mrr(ring):
    """(origin, u dir, width, length) of an almost-rectangular outline, else None."""
    P = Polygon(ring); R = P.minimum_rotated_rectangle
    if P.area / R.area < .9: return None
    if R.difference(P.buffer(.5)).area > 1.5: return None
    c = list(R.exterior.coords)[:-1]
    if sum(c[i][0] * c[(i + 1) % 4][1] - c[(i + 1) % 4][0] * c[i][1] for i in range(4)) < 0: c = c[::-1]
    e = [math.dist(c[i], c[(i + 1) % 4]) for i in range(4)]
    i = 0 if e[0] >= e[1] else 1
    o = np.asarray(c[i], dtype=float); U = (np.asarray(c[(i + 1) % 4]) - o) / e[i]
    return o, U, e[(i + 1) % 4], e[i]


def _roads_of(cell):
    """road centre lines of this cell and its 8 neighbours (a garden may face a
    street whose centre lies just across the boundary)."""
    out, seen = [], set()
    cx, cy = (int(s) for s in cell[1:].split("_"))
    for a in (cx - 1, cx, cx + 1):
        for b in (cy - 1, cy, cy + 1):
            for r in D.in_cell("roads", f"c{a}_{b}"):
                if r["id"] in seen or len(r["pts"]) < 2: continue
                seen.add(r["id"])
                out.append((LineString(r["pts"]), (r.get("tags") or {}).get("name") or r["kind"]))
    return out


def _nearest_road(cen):
    """Unit vector from the building centre to the nearest road centre line."""
    global _ROADS
    if _ROADS is None: _ROADS = _roads_of(CELL)
    best, bd = None, 1e18
    for g, _nm in _ROADS:
        d = g.distance(Point(cen))
        if d < bd: bd, best = d, g
    if best is None: return np.array([1.0, 0.0])
    q = nearest_points(Point(cen), best)[1]
    v = np.array([q.x - cen.x, q.y - cen.y])
    n = math.hypot(*v)
    return v / n if n > .01 else np.array([1.0, 0.0])


def _door_point(b):
    """(point, outward normal) of the front door, from the entrances or the main edge."""
    ring = b["ring"]
    ed = b.get("entrances") or []
    if ed:
        e = ed[0]; i = e["edge"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        d = np.array(q) - np.array(p); L = math.hypot(*d)
        if L < .1: return None, None
        d /= L
        at = min(max(e.get("at", L / 2), .5), L - .5)
        p = np.array(p) + d * at
        return p, np.array([d[1], -d[0]])       # outline counter-clockwise: normal out
    e = b.main_edge()
    if not e: return None, None
    i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    mid = (np.array(p) + np.array(q)) / 2
    d = np.array(q) - np.array(p); L = math.hypot(*d) or 1; d /= L
    return mid, np.array([d[1], -d[0]])


def _plot(ring, to_road, r):
    """The garden plot: the house pushed out by front/side/back setbacks."""
    mrr = _mrr(ring)
    if mrr is None:
        return Polygon(ring).buffer(max(FRONT_D), join_style=2, resolution=1)
    org, U, Wd, L = mrr
    V = np.array([-U[1], U[0]])
    tr = np.asarray(to_road, dtype=float)
    n = {0: -V, 1: U, 2: V, 3: -U}
    corners = []
    for k in range(4):
        a = org + U * (L if k in (1, 2) else 0) + V * (Wd if k in (2, 3) else 0)
        t = float(np.dot(n[k], tr))
        d = r.uniform(*FRONT_D) if t > .55 else r.uniform(*BACK_D) if t < -.55 else r.uniform(*SIDE_D)
        corners.append(a + n[k] * d)
    return Polygon(corners)


def _post(m, p, zb, h, mat="metal", col=POST, s=.07):
    m.box(mat, (float(p[0]), float(p[1]), zb + h / 2), (s, s, h), 0, col)


def _seg(m, a, b, style, col):
    """One fence segment a->b, bottom buried 22 cm, top by style."""
    za, zb = float(ground(a[0], a[1])) - .22, float(ground(b[0], b[1])) - .22
    z0 = min(za, zb)
    if style == "rail":
        m.wall("plaster", Wall(a, b, z0, z0 + .77), color=col)
        for v in (.82, 1.2, 1.44):
            m.wall("metal", Wall(a, b, z0 + v, z0 + v + .05), color=RAIL)
        mid = (np.asarray(a) + np.asarray(b)) / 2
        if math.dist(a, b) > 3.2: _post(m, mid, float(ground(*mid)) - .1, 1.5)
    elif style == "solid":
        mat = "brick" if col in BRICK_COLS else "plaster"
        h = 1.55 if mat == "brick" else 1.22
        m.wall(mat, Wall(a, b, z0, z0 + h), color=col)
        m.wall("concrete", Wall(a, b, z0 + h, z0 + h + .09), color=COPING)
        if math.dist(a, b) > 2.6:                              # pilaster every ~3 m breaks the blank run
            mid = (np.asarray(a) + np.asarray(b)) / 2
            m.box(mat, (float(mid[0]), float(mid[1]), float(ground(*mid)) - .1 + (h + .09) / 2), (.24, .24, h + .09), 0,
                  "#96705a" if mat == "brick" else "#c6bda9")
    elif style == "wood":
        m.wall("wood", Wall(a, b, z0, z0 + 1.5), color=col)
        m.wall("wood", Wall(a, b, z0 + 1.5, z0 + 1.58), color=WOOD_COLS[0])
        mid = (np.asarray(a) + np.asarray(b)) / 2
        if math.dist(a, b) > 2.8: _post(m, mid, float(ground(*mid)) - .1, 1.62, "wood", WOOD_COLS[0], .09)
    elif style == "wire":
        for p in (a, b):
            _post(m, p, float(ground(p[0], p[1])) - .1, 1.35, "wood", col, .08)
        for v in (.55, .95, 1.3):
            m.quad("metal", [a[0], a[1], z0 + .22 + v], [b[0], b[1], z0 + .22 + v],
                   [b[0], b[1], z0 + .22 + v + .03], [a[0], a[1], z0 + .22 + v + .03], color=WIRE)


def _fence(m, ring, gate, lane, others, style, col, skipg=None):
    """Fence along the plot ring, with a gate gap around `gate`."""
    ring = orient(Polygon(ring), sign=1).exterior.coords[:]
    if ring[0] != ring[-1]: ring.append(ring[0])
    pts = []
    for a, b in zip(ring[:-1], ring[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(math.dist(a, b) / 2.2))
        pts += [a + (b - a) * k / n for k in range(n)]
    n = len(pts)
    bad = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mid = (a + b) / 2
        skip = lane.contains(Point(mid)) or others.contains(Point(mid))
        if skipg is not None and skipg.contains(Point(mid)): skip = True
        if gate is not None and min(math.dist(a, gate), math.dist(b, gate)) < GATE_W / 2: skip = True
        bad.append(skip)
    if all(bad): return
    run = []
    for i in range(n + 1):
        j = i % n
        if i < n and not bad[j]:
            if not run: run = [pts[j]]
            run.append(pts[(i + 1) % n])
        else:
            if len(run) >= 2: _run(m, run, gate, style, col)
            run = []
    if len(run) >= 2: _run(m, run, gate, style, col)


def _run(m, run, gate, style, col):
    for a, b in zip(run[:-1], run[1:]):
        _seg(m, a, b, style, col if style != "wire" else WOOD_COLS[0])
    # gate posts where the run touches the gate
    if gate is not None:
        for p in (run[0], run[-1]):
            if math.dist(p, gate) < GATE_W / 2 + 1.4:
                _post(m, p, float(ground(p[0], p[1])) - .1, 1.5, "concrete", "#b8b2a6", .16)


def _path(m, a, b, w, mat, tint, lod, clip=None):
    """Worn path strip a->b, a little above the grass; clipped to `clip` polygon."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if clip is not None:
        seg = LineString([tuple(a), tuple(b)]).intersection(clip)
        parts = [p for p in shapely.get_parts(seg) if p.geom_type == "LineString" and p.length > .4]
        if not parts: return
        if len(parts) > 1: parts = [max(parts, key=lambda p: p.length)]
        c = list(parts[0].coords)
        a, b = np.asarray(c[0], float), np.asarray(c[-1], float)
    d = b - a; L = math.hypot(*d)
    if L < .5: return
    d /= L; nn = np.array([-d[1], d[0]]) * w / 2
    steps = max(1, int(L / (2.0 if lod == 0 else 5.0)))
    for k in range(steps):
        p0 = a + d * L * k / steps; p1 = a + d * L * (k + 1) / steps
        m.polygon(mat, [tuple(p0 - nn), tuple(p1 - nn), tuple(p1 + nn), tuple(p0 + nn)],
                  lambda xs, ys: ground(xs, ys) + .08, color=tint)


def _biggest(g):
    if g.is_empty: return None
    if g.geom_type == "Polygon": return g
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 25]
    return max(parts, key=lambda p: p.area) if parts else None


def _rand_in(poly, r):
    x0, y0, x1, y1 = poly.bounds
    for _ in range(12):
        p = Point(r.uniform(x0, x1), r.uniform(y0, y1))
        if poly.contains(p): return p
    return None


def _fence_far(m, ring, lane, others, col, skipg=None):
    """lod 1: every garden wall as one calm plaster ribbon, no posts."""
    ring = orient(Polygon(ring), sign=1).exterior.coords[:]
    if ring[0] != ring[-1]: ring.append(ring[0])
    step = 4.0 if Polygon(ring).length < 250 else 9.0      # long shared yard lines need no detail far away
    pts = []
    for a, b in zip(ring[:-1], ring[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(math.dist(a, b) / step))
        pts += [a + (b - a) * k / n for k in range(n)]
    for a, b in zip(pts, pts[1:]):
        mid = (a + b) / 2
        if lane.contains(Point(mid)) or others.contains(Point(mid)): continue
        if skipg is not None and skipg.contains(Point(mid)): continue
        za, zb = float(ground(a[0], a[1])) - .22, float(ground(b[0], b[1])) - .22
        m.wall("plaster", Wall(a, b, min(za, zb), min(za, zb) + 1.45), color=col)


def build(cell, m, lod):
    global _ROADS
    if _ROADS is None: _ROADS = _roads_of(cell)
    sf = surfaces(cell)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                        and RO.line(r).intersects(CELLBOX.buffer(30))])
    rs = [sf[k] for k in ("carriageway", "pavement", "path_paved", "cycleway", "tram_bed") if k in sf and sf[k] is not None]
    if rs: lane = unary_union([lane, *rs])
    shapely.prepare(lane)
    yards = sf.get("yard")
    if yards is not None: shapely.prepare(yards)
    pav = sf.get("pavement")
    pathg = None
    _pg = [sf[k] for k in ("path_paved", "path_unpaved") if sf.get(k) is not None and not sf[k].is_empty]
    if _pg:
        pathg = unary_union(_pg).buffer(1.0)
    blds = {}
    for b in D.buildings:
        if b.poly().intersects(CELLBOX.buffer(40)): blds[b["id"]] = Polygon(b["ring"])
    mine = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell)}
    drawn_yards = []                                    # one big shared yard is fenced once, not per house

    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garages", "shed", "garage") or (b.get("kind") == "yes" and b["levels"] == 1 and b["area"] < 45): continue
        try:
            r = rng(b["id"], "yard")
            poly = mine[b["id"]]
            cen = poly.centroid
            to_road = _nearest_road(cen)
            others = unary_union(list(blds.values())).buffer(.35)     # every house incl. this one, kept clear
            plot0 = _plot(b["ring"], to_road, r).intersection(CELLBOX.buffer(-1.0))
            plot = _biggest(plot0.difference(others).difference(lane.buffer(.45)))
            if plot is None or plot.area < 30: continue
            dp, dn = _door_point(b)

            # ---- a mapped yard polygon means ground.barriers already fenced it: don't double up
            ypoly = None
            if yards is not None:
                best = None
                for g in shapely.get_parts(yards):
                    if g.geom_type != "Polygon" or g.area < 60 or g.distance(poly) > 14: continue
                    if pav is not None and g.distance(pav) > 1.5: continue      # not street-facing: no barrier fence
                    if best is None or g.area > best.area: best = g
                ypoly = best

            # ---- fence
            wk = r.random()
            if wk < .42: style, scol = "rail", r.choice(WALL_COLS)
            elif wk < .68: style, scol = "solid", r.choice(WALL_COLS)
            elif wk < .82: style, scol = "solid", r.choice(BRICK_COLS)
            elif wk < .93: style, scol = "wood", r.choice(WOOD_COLS)
            else: style, scol = "wire", r.choice(WOOD_COLS)
            gate = None
            _sk = []
            if pav is not None: _sk.append(pav.buffer(.9))
            if pathg is not None: _sk.append(pathg)
            skipg = unary_union(_sk) if _sk else None
            ring = None
            if ypoly is None:
                if dp is not None:
                    q = nearest_points(Point(dp), plot0.boundary)[1]
                    if q.distance(Point(dp)) < 16 and not lane.contains(q) and not others.contains(q): gate = (q.x, q.y)
                ring = list(plot.exterior.coords)
            else:
                if dp is not None and pathg is not None:
                    hit = ypoly.boundary.intersection(pathg)
                    parts = [q for q in shapely.get_parts(hit) if not q.is_empty]
                    if parts:
                        q = min(parts, key=lambda q: q.distance(Point(dp)))
                        c = q.centroid
                        if q.distance(pav) < 2.0: gate = (c.x, c.y)     # the gate ground.barriers left in the hedge
                if not any(ypoly is d for d in drawn_yards):
                    ring = list(ypoly.exterior.coords)  # sides+back; the street side is ground.barriers' hedge
                    drawn_yards.append(ypoly)
            if ring is not None:
                if lod == 0:
                    _fence(m, ring, gate, lane, others, style, scol, skipg)
                else:
                    _fence_far(m, ring, lane, others, scol if scol in WALL_COLS else WALL_COLS[0], skipg)

            # ---- gate path: door -> gate -> toward the road
            if dp is not None and gate is not None:
                _path(m, dp + dn * .3, gate, PATH_W, "gravel", GRAVEL_T, lod, CELLBOX.buffer(-.3))
                if ypoly is None:
                    end = None
                    for t in np.arange(1.0, 30.0, .8):
                        p = np.array(gate) + to_road * t
                        if lane.contains(Point(p)) or not CELLBOX.buffer(-.5).covers(Point(p)):
                            end = p - to_road * 1.0; break
                    if end is None: end = np.array(gate) + to_road * 6
                    mat, tint = ("paving_slab", r.choice(SLAB_TINTS)) if r.random() < .3 else ("gravel", GRAVEL_T)
                    _path(m, gate, end, PATH_W, mat, tint, lod, CELLBOX.buffer(-.3))

            # ---- yard gravel between house and its shed / garage
            shed = None
            for gid, g in blds.items():
                if gid == b["id"]: continue
                if D.by_id[gid].get("kind") in ("shed", "garage", "garages") and g.distance(poly) < 22:
                    shed = g.centroid; break
            if shed is not None and r.random() < .75:
                a = np.array([cen.x, cen.y]); bp = np.array([shed.x, shed.y])
                d = bp - a; L = math.hypot(*d)
                if L > 5:
                    seg = LineString([tuple(a), tuple(bp)]).intersection(CELLBOX.buffer(-.5))
                    parts = [p for p in shapely.get_parts(seg) if p.geom_type == "LineString" and p.length > 2]
                    if parts:
                        c = list(max(parts, key=lambda p: p.length).coords)
                        a, bp = np.asarray(c[0], float), np.asarray(c[-1], float)
                        d = bp - a; L = math.hypot(*d)
                        d /= L; nn = np.array([-d[1], d[0]]) * .9
                        m0, m1 = a + d * min(3.0, L * .25), bp - d * min(2.0, L * .3)
                        m.polygon(r.choice(["gravel", "soil"]),
                                  [tuple(m0 - nn), tuple(m1 - nn), tuple(m1 + nn), tuple(m0 + nn)],
                                  lambda xs, ys: ground(xs, ys) + .09, color="#cfc9bd")
            # ---- soil bed by the porch
            if dp is not None and r.random() < .5:
                v = np.array([-dn[1], dn[0]]) * (1.7 if r.random() < .5 else -1.7)
                c0 = dp + dn * 1.3 + v
                u = dn * .8; w2 = v / (np.hypot(*v) or 1) * 1.0
                ring = [tuple(c0 - u - w2), tuple(c0 + u - w2), tuple(c0 + u + w2), tuple(c0 - u + w2)]
                if all(plot.contains(Point(p2)) and not lane.contains(Point(p2)) and not others.contains(Point(p2)) for p2 in ring):
                    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .1, color="#8a6f52")

            # ---- clothes line in the side yard
            if r.random() < .3 and lod == 0:
                for _try in range(6):
                    q = plot.exterior.interpolate(plot.length * r.random())
                    cand = np.array([q.x, q.y])
                    if poly.distance(Point(cand)) < 3.0 or lane.contains(Point(cand)) or others.contains(Point(cand)): continue
                    ang = r.uniform(0, math.pi)
                    u = np.array([math.cos(ang), math.sin(ang)]) * r.uniform(2.5, 4.0)
                    a2, b2 = cand - u, cand + u
                    if not all(plot.contains(Point(p2)) and poly.distance(Point(p2)) > 1.6 and not others.contains(Point(p2)) and not lane.contains(Point(p2)) for p2 in (a2, b2)): continue
                    za, zb = float(ground(*a2)) + .06, float(ground(*b2)) + .06
                    _post(m, a2, za, 2.3, "metal", "#8b8f92", .06)
                    _post(m, b2, zb, 2.3, "metal", "#8b8f92", .06)
                    for vv in (1.9, 2.15):
                        m.quad("metal", [a2[0], a2[1], za + vv], [b2[0], b2[1], zb + vv],
                               [b2[0], b2[1], zb + vv + .02], [a2[0], a2[1], za + vv + .02], color="#9a9a94")
                    break
        except Exception:
            m.notes.append(f"{b['id']}: plot skipped")


def place(cell):
    """Fruit trees and shrubs of the gardens, a car parked in a few of them."""
    global _ROADS
    if _ROADS is None: _ROADS = _roads_of(cell)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                        and RO.line(r).intersects(CELLBOX.buffer(30))])
    blds = {b["id"]: Polygon(b["ring"]) for b in D.buildings if b.poly().intersects(CELLBOX.buffer(40))}
    sf = surfaces(cell)
    yards = sf.get("yard")
    cars = ("compact", "hatch", "saloon", "wagon", "logan", "punto", "hatch5")
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garages", "shed", "garage"): continue
        r = rng(b["id"], "garden")
        poly = blds[b["id"]]
        to_road = _nearest_road(poly.centroid)
        ypoly = None
        if yards is not None:
            for g in shapely.get_parts(yards):
                if g.geom_type == "Polygon" and g.area > 60 and g.distance(poly) < 14 and (ypoly is None or g.area > ypoly.area):
                    ypoly = g
        if ypoly is not None:
            plot = _biggest(ypoly.difference(poly.buffer(.3)).difference(lane.buffer(.5)))
        else:
            plot = _biggest(_plot(b["ring"], to_road, r).intersection(CELLBOX.buffer(-2.0)))
            if plot is None: continue
            plot = plot.difference(unary_union(list(blds.values())).buffer(.3))
            plot = plot.difference(lane.buffer(.5))
            plot = _biggest(plot)
        if plot is None or plot.area < 25: continue
        inners = [g for g in (plot.buffer(-1.2, join_style=2), plot.buffer(-.4, join_style=2)) if not g.is_empty]
        # a fruit tree or a shrub per garden, two in the bigger ones
        for k in range(2 if (plot.area > 160 and r.random() < .5) else 1):
            for _try in range(20):
                p = _rand_in(r.choice(inners), r)
                if p is None: continue
                if poly.distance(p) < 2.5: continue
                nm = r.choices(["fruit", "shrub", "thuja"], [.55, .3, .15])[0]
                yield "trees/" + nm, p.x, p.y, float(ground(p.x, p.y)) + .06, r.uniform(0, 360), r.uniform(.6, 1.0)
                break
        # one car in the yard
        if r.random() < .22:
            inner2 = plot.buffer(-2.0, join_style=2)
            for _try in range(10):
                p = _rand_in(inner2, r)
                if p is None or poly.distance(p) < 4.0: continue
                yield "vehicles/" + r.choice(cars), p.x, p.y, float(ground(p.x, p.y)) + .05, r.uniform(0, 360), r.uniform(.9, 1.05)
                break

    # ---- the bus stop on 760-та: the mapped point is kind "stop", which no shared module places
    pav = sf.get("pavement")
    for p in D.points.get("stop", []):
        if p.get("cell") != cell: continue
        ang = math.radians(float(p.get("road_dir") or (p.get("tags") or {}).get("road_dir") or 0))
        along = np.array([math.cos(ang), math.sin(ang)])
        perp = np.array([-along[1], along[0]])
        base = np.array([p["x"], p["y"]])
        side = 1
        if pav is not None:
            if pav.contains(shapely.Point(*(base - perp * 4.6))) and not pav.contains(shapely.Point(*(base + perp * 4.6))): side = -1
        pos = base + perp * side * 4.6
        if pav is not None and not pav.contains(shapely.Point(*pos)): pos = base + perp * side * 3.9
        z = float(ground(*pos)) + .13
        rot = math.degrees(ang)

        def out_of_lane(pt):
            pt = np.asarray(pt, float)
            for _ in range(3):
                if not lane.contains(shapely.Point(*pt)): return pt
                pt = pt + perp * side * 1.0
            return None

        pos = out_of_lane(pos)
        if pos is None: continue
        yield "furniture/shelter", pos[0], pos[1], z, rot, 1.0
        for nm, off in (("bus_sign", along * 4.2), ("bench", perp * side * .35), ("bin_steel", along * 6.0)):
            q = out_of_lane(pos + off)
            if q is not None:
                yield "furniture/" + nm, q[0], q[1], float(ground(*q)) + .13, rot, 1.0