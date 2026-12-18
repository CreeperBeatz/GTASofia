"""c-7_23 - village edge along Фортов път: fenced house plots, worn dirt paths to the
gate, clothes lines, wood piles, fruit trees and a car or two in the yard.
Everything sits on ground(x, y); nothing in the traffic lane, nothing in a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c-7_23"
STEP = 2.6                                    # fence post spacing, m
WALL_COL = ["#cfc8b8", "#c4bda9", "#b9b5aa", "#d3cbb8", "#c9c2b2"]
METAL_COL = ["#7d8288", "#6a7370", "#8a8f8c", "#77857b"]
WIRE_COL = "#5d666c"
POST_COL = "#b0aca0"
PATH_COL = "#b3a184"
WOOD_COL = ["#a8946f", "#9d8a68", "#b09a74"]
CARS = ["punto", "hatch", "logan", "saloon", "wagon", "compact", "vaz"]


def _box():
    return sbox(*D.cells[CELL]["bounds"])


def _lane():
    """drivable road + margin, so plots stay off the tarmac"""
    b = _box()
    ls = [R.line(r).buffer(r["width"] / 2 - .1 + .45, cap_style=2)
          for r in R.drivable() if R.line(r).intersects(b)]
    return unary_union(ls) if ls else Point(1e7, 1e7)


def _roads():
    return [LineString(r["pts"]) for r in D.in_cell("roads", CELL) if len(r.get("pts", [])) > 1]


def _sample(ring, step=STEP):
    """nodes along an open polyline, ~step apart"""
    out = []
    c = list(ring)
    for i in range(len(c) - 1):
        a, b = np.asarray(c[i], float), np.asarray(c[i + 1], float)
        n = max(1, int(round(math.dist(a, b) / step)))
        for k in range(n):
            out.append(tuple(a + (b - a) * (k / n)))
    out.append(tuple(np.asarray(c[-1], float)))
    return out


def _plot(b, lane):
    """house plot: footprint buffered, inside the cell, out of the traffic lane"""
    rr = rng(b.id, "yard")
    d = 5.0 + rr.random() * 5.0
    p = b.poly().buffer(d, quad_segs=2).intersection(_box()).difference(lane).difference(_others())
    if p.is_empty:
        return None, rr
    if p.geom_type == "MultiPolygon":
        p = max(p.geoms, key=lambda g: g.area)
    if p.area < 45:
        return None, rr
    return p, rr


_NB = {}


def _others():
    """neighbouring houses: our fences and paths must not run through them"""
    if CELL not in _NB:
        b = _box().buffer(40)
        _NB[CELL] = unary_union([q.poly().buffer(.6) for q in D.buildings if q.poly().intersects(b)])
    return _NB[CELL]


def _jitter(col, f):
    """small brightness shift so a long wall is not one flat sheet"""
    n = int(col[1:], 16)
    r_, g_, b_ = (n >> 16) & 255, (n >> 8) & 255, n & 255
    f2 = 1.0 + f
    return "#%02x%02x%02x" % (max(0, min(255, round(r_ * f2))), max(0, min(255, round(g_ * f2))), max(0, min(255, round(b_ * f2))))


def _beam(m, mat, a, b, thick, h, col=None):
    """one box lying along a-b (a wall, a rail, a post line), buried a little"""
    (x0, y0), (x1, y1) = a, b
    L = math.dist(a, b)
    if L < .05:
        return
    za, zb = ground(x0, y0), ground(x1, y1)
    z = min(za, zb) - .06
    m.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, z + (h + abs(za - zb) + .12) / 2),
          (L, thick, h + abs(za - zb) + .12), rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), color=col)


def _tube(m, mat, a, b, z0, z1, rad, col):
    m.tube(mat, [(a[0], a[1], z0), (b[0], b[1], z1)], rad, 4, col)


def _fence(m, pieces, style, rr, gate):
    """pieces: node lists of the plot boundary, already cut out of the traffic lane"""
    segs = []
    for nodes in pieces:
        for i in range(len(nodes) - 1):
            a, b = nodes[i], nodes[i + 1]
            if R.in_lane(a[0], a[1], -.15) or R.in_lane(b[0], b[1], -.15):
                continue
            mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if gate is not None and mid.distance(gate) < 1.7:
                continue
            segs.append((a, b))
    if not segs:
        return
    if style == "wall":
        h = .75 + rr.random() * .45
        col = rr.choice(WALL_COL)
        for a, b in segs:
            _beam(m, "plaster", a, b, .22, h, _jitter(col, rr.uniform(-.045, .045)))
    elif style == "metal":
        col = rr.choice(METAL_COL)
        posts = set()
        for a, b in segs:
            posts.add(a); posts.add(b)
        for p in sorted(posts):
            g = ground(*p)
            m.box("metal", (p[0], p[1], g + .55), (.07, .07, 1.25), color=col)
        for a, b in segs:
            _tube(m, "metal", a, b, ground(*a) + .55, ground(*b) + .55, .025, col)
            _tube(m, "metal", a, b, ground(*a) + 1.05, ground(*b) + 1.05, .025, col)
    else:                                                        # wire on concrete posts
        posts = set()
        for a, b in segs:
            posts.add(a); posts.add(b)
        for p in sorted(posts):
            g = ground(*p)
            m.box("concrete", (p[0], p[1], g + .6), (.09, .09, 1.35), color=POST_COL)
        for a, b in segs:
            for h in (.45, .8, 1.15):
                _tube(m, "metal_dark", a, b, ground(*a) + h, ground(*b) + h, .012, WIRE_COL)
    if gate is not None:                                        # gate posts, a little taller
        for nodes in pieces:
            for i in range(len(nodes) - 1):
                a, b = nodes[i], nodes[i + 1]
                mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if mid.distance(gate) < 1.7 and not R.in_lane(a[0], a[1], -.15):
                    g = ground(*a)
                    m.box("metal", (a[0], a[1], g + .75), (.1, .1, 1.6), color=METAL_COL[0])


def _path(m, pts, width=1.1):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    m.drape("soil", g, .09, 2.0, color=PATH_COL)


def build(cell, m, lod):
    if lod > 0:
        return
    lane, roads = _lane(), _roads()
    for b in D.in_cell("buildings", cell):
        if b.kind == "industrial":
            continue
        plot, rr = _plot(b, lane)
        if plot is None:
            continue
        ring = list(plot.exterior.coords)
        pieces = [_sample(pc) for pc in R.clear(ring, .3)]
        nodes = [p for pc in pieces for p in pc]
        c = np.asarray(b.poly().centroid.coords[0])
        # gate: the plot node closest to any road
        gate, gd = None, 1e9
        for p in nodes:
            for ln in roads:
                d = ln.distance(Point(p))
                if d < gd:
                    gd, gate = d, Point(p)
        if gate is None or gd > 45:
            gate = None
        style = rr.random()
        style = "wall" if style < .45 else ("metal" if style < .75 else "wire")
        _fence(m, pieces, style, rr, gate)
        # worn path gate -> house, and gate -> road if the plot starts back from it
        gp = (gate.x, gate.y) if gate is not None else None
        if gp:
            mid = tuple(np.asarray(gp) + (c - np.asarray(gp)) * .5 + np.asarray([rr.uniform(-1.5, 1.5), rr.uniform(-1.5, 1.5)]))
            ls = LineString([gp, tuple(c)])
            end = ls.interpolate(ls.length - 1.2)
            _path(m, [gp, mid, (end.x, end.y)])
            if gd > 9:
                # continue to the road edge, never into the lane
                u = (np.asarray(gp) - c) / max(np.linalg.norm(np.asarray(gp) - c), 1e-6)
                tgt = min(roads, key=lambda ln: ln.distance(Point(gp)))
                p = np.asarray(gp)
                for t in np.arange(1, 30, 1.0):
                    p = np.asarray(gp) + u * t
                    if tgt.distance(Point(*p)) < 3.2:
                        break
                _path(m, [gp, (round(p[0], 2), round(p[1], 2))], 1.0)
        # kitchen garden: a small tilled patch by the gate side
        if gp is not None and rr.random() < .6:
            f = np.asarray(gp) + (c - np.asarray(gp)) * .45
            q = np.asarray([-(c[1] - gp[1]), c[0] - gp[0]]) / max(math.dist(c, gp), 1e-6)
            f = f + q * rr.uniform(1.5, 3.0)
            p2 = Point(*f)
            if plot.contains(p2) and not b.poly().buffer(1.5).contains(p2) and not R.in_lane(f[0], f[1], .3):
                s = shapely.box(f[0] - 1.1, f[1] - .8, f[0] + 1.1, f[1] + .8)
                m.drape("soil", s.intersection(plot), .1, 1.5, color="#8a6f52")
        # clothes line in the side yard
        if gp is not None and rr.random() < .55:
            u = (c - np.asarray(gp)) / max(math.dist(c, gp), 1e-6)
            q = np.asarray([-u[1], u[0]])
            p0 = c + q * rr.uniform(2.5, 4.5)
            p1 = p0 + u * 4.0
            a, b2 = Point(*p0), Point(*p1)
            ok = plot.contains(a) and plot.contains(b2) and not R.in_lane(p0[0], p0[1], .3) and not R.in_lane(p1[0], p1[1], .3)
            ok = ok and not b.poly().buffer(1.0).intersects(a.buffer(.4)) and not b.poly().buffer(1.0).intersects(b2.buffer(.4))
            if ok:
                ga, gb = ground(*p0), ground(*p1)
                m.box("metal", (p0[0], p0[1], ga + 1.0), (.06, .06, 2.1), color=METAL_COL[2])
                m.box("metal", (p1[0], p1[1], gb + 1.0), (.06, .06, 2.1), color=METAL_COL[2])
                _tube(m, "metal", p0, p1, ga + 2.0, gb + 2.0, .01, "#8a8f8c")
                if rr.random() < .7:
                    for k in range(2):
                        t = .3 + .35 * k
                        p = np.asarray(p0) + (np.asarray(p1) - np.asarray(p0)) * t
                        z = ga + (gb - ga) * t + 2.0
                        col = ["#d8d4c6", "#8fa3b0", "#c9c2b2"][k % 3]
                        m.quad("fabric", (p[0], p[1], z), (p[0] + q[0] * .7, p[1] + q[1] * .7, z),
                               (p[0] + q[0] * .7, p[1] + q[1] * .7, z - .8), (p[0], p[1], z - .8), color=col)
        # wood / rubble pile by the house
        if gp is not None and rr.random() < .35:
            u = (c - np.asarray(gp)) / max(math.dist(c, gp), 1e-6)
            q = np.asarray([-u[1], u[0]])
            p0 = c + q * rr.uniform(2.0, 3.5) + u * rr.uniform(-3, 3)
            p2 = Point(*p0)
            if plot.contains(p2) and not b.poly().buffer(.8).contains(p2) and not R.in_lane(p0[0], p0[1], .3):
                for k in range(2):
                    m.box("wood", (p0[0] + q[0] * k * .5, p0[1] + q[1] * k * .5, ground(*p0) + .25 + k * .12),
                          (1.2, .4, .5), rot=math.degrees(math.atan2(q[1], q[0])), color=WOOD_COL[k % 3])


def _inside(plot, poly, p, clear):
    return plot.contains(Point(*p)) and not poly.buffer(clear).contains(Point(*p)) and not R.in_lane(p[0], p[1], .3)


def place(cell):
    lane = _lane()
    for b in D.in_cell("buildings", cell):
        if b.kind == "industrial":
            continue
        plot, rr = _plot(b, lane)
        if plot is None:
            continue
        poly = b.poly()
        c = np.asarray(poly.centroid.coords[0])
        x0, y0, x1, y1 = plot.bounds
        # fruit trees and shrubs in the yard
        rt = rng(b.id, "tree")
        for k in range(rt.randint(1, 2)):
            for _ in range(24):
                p = (rt.uniform(x0, x1), rt.uniform(y0, y1))
                if _inside(plot, poly, p, 2.5):
                    yield "trees/fruit", round(p[0], 2), round(p[1], 2), round(ground(*p), 2), round(rt.uniform(0, 360), 1), round(rt.uniform(.7, 1.0), 2)
                    break
        rs = rng(b.id, "shrub")
        for k in range(rs.randint(0, 3)):
            for _ in range(24):
                p = (rs.uniform(x0, x1), rs.uniform(y0, y1))
                if _inside(plot, poly, p, 1.6):
                    yield rs.choice(["trees/shrub", "trees/shrub_b"]), round(p[0], 2), round(p[1], 2), round(ground(*p), 2), round(rs.uniform(0, 360), 1), round(rs.uniform(.8, 1.3), 2)
                    break
        # a bench by the gate now and then
        rb = rng(b.id, "bench")
        if rb.random() < .25:
            gate, gd = None, 1e9
            for ln in _roads():
                for p in plot.exterior.coords:
                    d = ln.distance(Point(*p[:2]))
                    if d < gd:
                        gd, gate = d, Point(*p[:2])
            if gate is not None and gd < 45:
                g = np.asarray([gate.x, gate.y])
                p = g + (c - g) / max(math.dist(c, tuple(g)), 1e-6) * 1.6
                if _inside(plot, poly, p, 1.2):
                    yield "furniture/bench", round(p[0], 2), round(p[1], 2), round(ground(*p), 2), round(rb.uniform(0, 360), 1), 1.0
        # one car parked in the yard
        rc = rng(b.id, "car")
        if rc.random() < .45:
            for _ in range(24):
                p = (rc.uniform(x0, x1), rc.uniform(y0, y1))
                if _inside(plot, poly, p, 1.8):
                    yield "vehicles/" + rc.choice(CARS), round(p[0], 2), round(p[1], 2), round(ground(*p), 2), round(rc.uniform(0, 360), 1), 1.0
                    break