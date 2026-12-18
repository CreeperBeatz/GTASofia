"""c12_-8: the commercial fringe of the Okolovrashten path: low retail boxes on a dirt
car-market lot ("Subaruland"), sheds and halls, a big fenced construction site and the
last village houses. Details: worn dirt paths gate-to-street, dirt ruts through the
market lot, rows of used cars for sale, a metal construction fence with a gate, bins
and a bench at the shops."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10
PATH_W = 1.2
ROAD_KINDS = ("residential", "service", "unclassified", "track", "tertiary", "primary")
CAR_NAMES = ["hatch", "logan", "saloon", "wagon", "compact", "punto", "merc", "tucson", "minivan", "vaz", "suzuki", "q7", "hatch5", "ducato"]


def _road_lines(cell, margin=60):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    out = []
    for r in D.roads:
        if r["kind"] not in ROAD_KINDS:
            continue
        p = np.asarray(r["pts"])
        if p[:, 0].max() < x0 - margin or p[:, 0].min() > x1 + margin: continue
        if p[:, 1].max() < y0 - margin or p[:, 1].min() > y1 + margin: continue
        out.append((LineString(r["pts"]), r))
    return out


def _near(ls, x, y):
    best, bd = None, 1e18
    for g, r in ls:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q, r)
    return best


def _outward(ring, i):
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    return (dy / L, -dx / L)


def _areas(cell, kinds):
    return [a for a in D.in_cell("areas", cell) if a["kind"] in kinds]


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cell")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cbox = box(x0, y0, x1, y1)
    blds = [b for b in D.in_cell("buildings", cell)]
    bpol = {b["id"]: Polygon(b["ring"]) for b in blds}

    # ---- worn dirt paths from the houses and shops to the street
    for b in blds:
        if b["kind"] in ("garage", "garages", "industrial", "transportation", "construction", "shed"): continue
        me = b.main_edge()
        if not me: continue
        rd = me.get("road_dist")
        if rd is None or not (1.5 < rd < 45): continue
        i = me["i"]
        nx, ny = _outward(b["ring"], i)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        mx, my = (p[0] + q[0]) / 2 + nx * .6, (p[1] + q[1]) / 2 + ny * .6
        near = _near(roads, mx, my)
        if not near: continue
        q0, rr = near
        dx, dy = mx - q0.x, my - q0.y
        d = math.hypot(dx, dy) or 1
        off = rr.get("width", 4) / 2 + .5
        ex, ey = q0.x + dx / d * off, q0.y + dy / d * off
        if math.hypot(ex - mx, ey - my) < 3: continue
        seg = LineString([(mx, my), (ex, ey)])
        if any(seg.intersects(poly.buffer(.3)) for oid, poly in bpol.items() if oid != b["id"]): continue
        seg = seg.intersection(cbox)
        if seg.is_empty or seg.length < 2.5: continue
        pts = [seg.interpolate(t).coords[0] for t in np.linspace(0, 1, 8)]
        m.ribbon("soil", pts, PATH_W + r.uniform(-.15, .25), lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b3a893")

    # ---- dirt ruts (cars) across the market lot, wide and shallow
    for a in _areas(cell, ("landuse=commercial",)):
        g = Polygon(a["ring"])
        if g.area < 300: continue
        mr = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
        e = np.diff(mr, axis=0)[:2]
        l = np.hypot(*e.T)
        k = int(l.argmax())
        U = e[k] / l[k]
        N = np.array([-U[1], U[0]])
        c = mr[:4].mean(0)
        for s in (-3.2, 3.0):
            p0 = c + N * s
            p1 = p0 + U * (l[k] * .9)
            pts = [p0 + (p1 - p0) * t for t in np.linspace(0, 1, 6)]
            poly = LineString(pts).buffer(2.0, cap_style=2).intersection(cbox)
            if poly.is_empty: continue
            m.drape("soil", poly, PATH_DZ - .01, 1.5, color="#a99d89")

    # ---- metal construction fence around the construction site, gate on the road side
    for a in _areas(cell, ("landuse=construction",)):
        g = Polygon(a["ring"])
        if g.area < 500: continue
        ring = list(g.exterior.coords)[:-1]
        ln = LineString(ring + [ring[0]])
        s = 0.0
        near_road = _near(roads, *g.representative_point().coords[0])
        gate = None
        while s < ln.length - 2.4:
            q = ln.interpolate(s)
            q2 = ln.interpolate(min(s + 2.4, ln.length))
            if not (x0 + .5 < q.x < x1 - .5 and y0 + .5 < q.y < y1 - .5):
                s += 2.4; continue
            if R.in_lane(q.x, q.y, .6) or (near_road and shapely.distance(Point(q.x, q.y), near_road[0]) < 3.5):
                s += 2.4; continue                      # gate: no fence across the entrance
            dx, dy = q2.x - q.x, q2.y - q.y
            L = math.hypot(dx, dy) or 1
            z = ground(q.x, q.y)
            col = r.choice(["#6e7d84", "#7d8288", "#68737a"])
            m.quad("flat", (q.x, q.y, z), (q2.x, q2.y, z), (q2.x, q2.y, z + 2.0), (q.x, q.y, z + 2.0), color=col)
            m.box("metal_dark", (q.x, q.y, z + 1.0), (.08, .08, 2.0), 0, "#4c4f52")
            s += 2.4
        # ---- the site itself: bare dirt and gravel, not a mown lawn
        inner = g.buffer(-1.2).intersection(cbox)
        if not inner.is_empty and inner.area > 25:
            m.drape("gravel", inner, .08, 2.5, color="#c8c4bc")
            gp = g.buffer(-3.5)
            if not gp.is_empty:
                bx0, by0, bx1, by1 = gp.bounds
                for _ in range(5):
                    q = Point(r.uniform(bx0, bx1), r.uniform(by0, by1))
                    if not gp.contains(q): continue
                    patch = q.buffer(r.uniform(1.5, 3.5)).intersection(cbox)
                    if not patch.is_empty and patch.area > 4:
                        m.drape("soil", patch, .10, 1.5, color="#a89a85")
            # two shallow ruts where the mixer truck turned
            mr2 = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
            e2 = np.diff(mr2, axis=0)[:2]
            l2 = np.hypot(*e2.T)
            k2 = int(l2.argmax())
            U2 = e2[k2] / l2[k2]
            N2 = np.array([-U2[1], U2[0]])
            c2 = mr2[:4].mean(0)
            for s in (-2.0, 2.5):
                p0 = c2 + N2 * s
                p1 = p0 + U2 * (l2[k2] * .8)
                pts = [p0 + (p1 - p0) * t for t in np.linspace(0, 1, 6)]
                poly = LineString(pts).buffer(1.4, cap_style=2).intersection(inner)
                if not poly.is_empty and poly.area > 4:
                    m.drape("soil", poly, .12, 1.5, color="#9c8f7b")


def place(cell):
    r = rng(cell, "place")
    roads = _road_lines(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    blds = [b for b in D.in_cell("buildings", cell)]
    bpol = [Polygon(b["ring"]) for b in blds]

    # ---- rows of used cars in the market lot
    for a in _areas(cell, ("landuse=commercial",)):
        g = Polygon(a["ring"])
        if g.area < 400: continue
        inb = g.buffer(-1.3)
        mr = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]
        e = np.diff(mr, axis=0)[:2]
        l = np.hypot(*e.T)
        k = int(l.argmax())
        U = e[k] / l[k]
        V = np.array([-U[1], U[0]])
        c = mr[:4].mean(0)
        ang = math.degrees(math.atan2(U[1], U[0]))
        n = 0
        # two rows along the long axis, cars every 2.7 m, alternating facing
        for band in (-2.8, 2.8):
            p0 = c + V * band
            for i in range(int(l[k] // 2.7)):
                q = p0 + U * (i * 2.7 + 1.4) + V * r.uniform(-.15, .15)
                qx, qy = float(q[0]), float(q[1])
                if not inb.contains(Point(qx, qy)): continue
                if any(poly.buffer(.4).contains(Point(qx, qy)) for poly in bpol): continue
                if R.in_lane(qx, qy, .5): continue
                if any(shapely.distance(LineString(g0), Point(qx, qy)) < r0.get("width", 4) / 2 + 1.2 for g0, r0 in roads): continue
                yield "vehicles/" + r.choice(CAR_NAMES), qx, qy, ground(qx, qy), ang + (180 if r.random() < .5 else 0) + r.uniform(-3, 3), 1.0
                n += 1
                if n > 26: break
            if n > 26: break

    # ---- bins and a bench at the retail front
    retail = [b for b in blds if b["kind"] == "retail"]
    for b in retail[:2]:
        me = b.main_edge()
        if not me: continue
        i = me["i"]
        nx, ny = _outward(b["ring"], i)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        el = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        ux, uy = (q[0] - p[0]) / el, (q[1] - p[1]) / el
        emx, emy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nbin = 0
        for t in (-1.4, 1.4):
            tx, ty = emx + nx * 1.1 + ux * t, emy + ny * 1.1 + uy * t
            if not (x0 + .6 < tx < x1 - .6 and y0 + .6 < ty < y1 - .6): continue
            if R.in_lane(tx, ty, .6): continue
            if any(poly.buffer(.2).contains(Point(tx, ty)) for poly in bpol): continue
            yield "furniture/bin_steel", tx, ty, ground(tx, ty), r.uniform(0, 360), 1.0
            nbin += 1
        if nbin == 0: continue
    cand = [t for t in roads if t[1]["kind"] in ("residential", "unclassified")
            and any(x0 + 3 < t[0].interpolate(u).x < x1 - 3 and y0 + 3 < t[0].interpolate(u).y < y1 - 3
                    for u in (.3, .5, .7))]
    main = max(cand, key=lambda t: len(t[0].coords), default=None)
    if main:
        ln = main[0]
        q = u = None
        for u2 in (.5, .4, .6, .3, .7):
            p = ln.interpolate(u2)
            if x0 + 2 < p.x < x1 - 2 and y0 + 2 < p.y < y1 - 2: q, u = p, u2; break
        if q is not None:
            p2 = ln.interpolate(min(u + .02, 1.0)) if u + .02 <= 1.0 else ln.interpolate(max(u - .02, 0.0))
            dx, dy = p2.x - q.x, p2.y - q.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            bx, by = q.x + nx * (main[1].get("width", 4) / 2 + 1.8), q.y + ny * (main[1].get("width", 4) / 2 + 1.8)
            if (x0 + 1 < bx < x1 - 1 and y0 + 1 < by < y1 - 1) and not any(poly.buffer(.5).contains(Point(bx, by)) for poly in bpol):
                if not R.in_lane(bx, by, .8):
                    yield "furniture/bench", bx, by, ground(bx, by), math.degrees(math.atan2(q.y - by, q.x - bx)), 1.0