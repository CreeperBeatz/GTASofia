"""c09_-9 (Trichkova mogila / Sveti Sava / Polk. Anton Krastev villa quarter): yard life
between house and street fence - worn paths, clothes lines, kitchen gardens - waste containers
at the yard fronts, cars in the yards and in the small service court behind Polk. Anton Krastev.
Shared modules leave the yards empty grass; nothing here touches a driving lane or a house."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CLOTH = ["#b9c4c9", "#c9b8a6", "#a65f52", "#7d8a99", "#d8d4c6", "#8a9a7b", "#c2bcae"]
WOOD = "#8b765e"
METAL = "#7d8388"
PATH_W = 1.1          # worn door-to-gate path
LINE_HALF = 2.2       # clothes line half length
POLE_H = 2.1


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    out = []
    for q in getattr(g, "geoms", []): out += _polys(q)
    return out


def _door_point(h):
    """A point on the facade that has the front door, or the middle of the main edge."""
    ring = h.ring
    ed = h.get("entrances") or []
    if ed:
        i = ed[0].get("edge") or 0
        a, b = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
        u = (b - a) / max(1e-6, np.linalg.norm(b - a))
        return tuple(a + u * float(ed[0].get("at") or np.linalg.norm(b - a) / 2))
    me = h.main_edge() or {}
    i = me.get("i") or 0
    a, b = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
    return tuple((a + b) / 2)


def _fronts(cell, houses):
    """(yard, street-side boundary segment, house) triples: where the shared garden fence stands.
    Every house gets the fence segment of its own yard that lies closest to its door."""
    sf = surfaces(cell)
    pav, yards = sf.get("pavement"), sf.get("yard")
    if pav is None or yards is None: return []
    pb = pav.buffer(0.9)
    yp = [p for p in _polys(yards) if 40 < p.area < 3000]
    segs = {}                                                        # yard index -> street-side boundary segments
    for i, y in enumerate(yp):
        s = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: s.append(((p[0], p[1]), (q[0], q[1])))
        if s: segs[i] = s
    out, used = [], set()
    for h in houses:
        hp, dp = h.poly(), np.asarray(_door_point(h))
        best, bs = None, None
        for i, y in enumerate(yp):
            if i not in segs or y.distance(hp) > 3: continue
            for s in segs[i]:
                key = (round(s[0][0], 1), round(s[0][1], 1), round(s[1][0], 1), round(s[1][1], 1))
                if key in used: continue
                d = LineString([s[0], s[1]]).distance(Point(dp))
                if best is None or d < bs: best, bs, bi = (y, s, h), d, i
        if best is None or bs > 40: continue
        used.add((round(best[1][0][0], 1), round(best[1][0][1], 1), round(best[1][1][0], 1), round(best[1][1][1], 1)))
        out.append(best)
    return out


def _line(m, a, b, z):
    m.tube("metal", [(a[0], a[1], z), (b[0], b[1], z)], .012, 4, color=METAL)


def build(cell, m, lod):
    if lod: return                                   # lod 1: nothing, the props carry the street
    houses = [b for b in D.in_cell("buildings", cell) if b.kind in ("house", "apartments", "yes")]
    fronts = _fronts(cell, houses)
    hp = [b.poly() for b in D.in_cell("buildings", cell)]

    def free(y, p):
        """p inside this yard and clear of every building footprint"""
        q = Point(float(p[0]), float(p[1]))
        return y.contains(q) and not any(b.contains(q) for b in hp)

    for k, (y, (fa, fb), h) in enumerate(fronts):
        r = rng(cell, "yard", k)
        fl = LineString([fa, fb])
        dp = np.asarray(_door_point(h))
        fp = np.asarray(fl.interpolate(fl.project(Point(dp))).coords[0])
        v = fp - dp
        d = np.linalg.norm(v)
        if d < 4.5: continue
        n = v / d
        t = np.array([-n[1], n[0]])
        ang = math.degrees(math.atan2(t[1], t[0]))

        def keep(g):
            """clip a footprint to the yard, away from the buildings"""
            g = g.intersection(y)
            for b in hp: g = g.difference(b)
            return g

        # worn path door -> fence (stops at the fence: the gate leaf belongs to the fence module)
        p0, p1 = dp - n * .3, fp - n * .15
        a, b = p0 + t * PATH_W / 2, p0 - t * PATH_W / 2
        c, e = p1 - t * PATH_W / 2, p1 + t * PATH_W / 2
        for q in _polys(keep(Polygon([a, b, c, e]))):
            if q.area > .5: m.drape("soil", q, .02, 1.0)
        if r.random() < .55 and d > 7:                                   # clothes line in the middle of the yard
            cc = dp + n * d * .55
            pa = (cc[0] + t[0] * LINE_HALF, cc[1] + t[1] * LINE_HALF)
            pb_ = (cc[0] - t[0] * LINE_HALF, cc[1] - t[1] * LINE_HALF)
            if free(y, pa) and free(y, pb_):
                za = ground(pa[0], pa[1])
                zb = ground(pb_[0], pb_[1])
                m.box("metal", (pa[0], pa[1], za + POLE_H / 2), (.06, .06, POLE_H), ang, METAL)
                m.box("metal", (pb_[0], pb_[1], zb + POLE_H / 2), (.06, .06, POLE_H), ang, METAL)
                zw = max(za, zb) + POLE_H - .12
                _line(m, pa, pb_, zw)
                for j in range(3):
                    s = (j - 1) * .55 + r.uniform(-.06, .06)
                    q = cc + t * s * LINE_HALF
                    if not free(y, q + t * .5) or not free(y, q - t * .5): continue
                    zq = ground(q[0], q[1]) + zw - ground(cc[0], cc[1])
                    hgt = r.uniform(.75, 1.1)
                    col = CLOTH[int(r.random() * len(CLOTH))]
                    m.quad("fabric", (q[0] - t[0] * .5, q[1] - t[1] * .5, zq), (q[0] + t[0] * .5, q[1] + t[1] * .5, zq),
                           (q[0] + t[0] * .45, q[1] + t[1] * .45, zq - hgt), (q[0] - t[0] * .45, q[1] - t[1] * .45, zq - hgt), col)
        if r.random() < .5:                                               # kitchen garden bed inside the fence
            bc = fp - n * 2.3 + t * r.choice((-1, 1)) * r.uniform(2.5, 4.5)
            bl_, bw_ = 3.0, 1.4
            corners = [bc + t * bl_ / 2 + n * bw_ / 2, bc - t * bl_ / 2 + n * bw_ / 2,
                       bc - t * bl_ / 2 - n * bw_ / 2, bc + t * bl_ / 2 - n * bw_ / 2]
            for q in _polys(keep(Polygon(corners))):
                if q.area < .8: continue
                m.drape("soil", q, .05, 1.0)
            for s in (-1, 1):
                w = bc + n * s * bw_ / 2
                if free(y, w + t * bl_ / 2) and free(y, w - t * bl_ / 2):
                    m.box("wood", (w[0], w[1], ground(w[0], w[1]) + .14), (bl_, .07, .28), ang, WOOD)


def place(cell):
    """Waste containers at the yard fronts, cars in the yards and in the service court north."""
    houses = [b for b in D.in_cell("buildings", cell) if b.kind in ("house", "apartments", "yes")]
    fronts = _fronts(cell, houses)
    hp = [b.poly() for b in D.in_cell("buildings", cell)]
    r = rng(cell, "place")
    for k, (y, (fa, fb), h) in enumerate(fronts):
        fl = LineString([fa, fb])
        fm = np.asarray(fl.interpolate(.5).coords[0])
        n = np.asarray(y.representative_point().coords[0]) - fm
        n = n / max(1e-6, np.linalg.norm(n))
        ang = math.degrees(math.atan2(fb[1] - fa[1], fb[0] - fa[0]))
        if r.random() < .25:                                              # container group just outside the fence
            x, y_ = fm[0] - n[0] * 2.3, fm[1] - n[1] * 2.3
            if R.in_lane(x, y_):
                q = R.push_out(x, y_)
                if q is None: continue
                x, y_ = q
            if any(b.contains(Point(x, y_)) for b in hp): continue
            yield "furniture/container", x, y_, ground(x, y_) + .13, ang + r.uniform(-5, 5), 1.0
            if r.random() < .6:
                x2, y2 = x + math.cos(math.radians(ang)) * 1.7, y_ + math.sin(math.radians(ang)) * 1.7
                if any(b.contains(Point(x2, y2)) for b in hp): continue
                yield "furniture/container_green" if r.random() < .3 else "furniture/container", x2, y2, ground(x2, y2) + .13, ang + r.uniform(-6, 6), 1.0
        if r.random() < .35:                                              # a car on its own yard
            dp = np.asarray(_door_point(h))
            fp = np.asarray(fl.interpolate(fl.project(Point(dp))).coords[0])
            v = fp - dp
            d = np.linalg.norm(v)
            if d < 8: continue
            nn = v / d
            tt = np.array([-nn[1], nn[0]])
            c, placed = None, False
            for off in (2.4, 1.4):
                for side in (1, -1):
                    q = dp + nn * d * .42 + tt * side * off
                    if y.contains(Point(float(q[0]), float(q[1]))) and not any(p.contains(Point(q[0], q[1])) for p in hp) and not R.in_lane(q[0], q[1]):
                        c, placed = q, True; break
                if placed: break
            if not placed: continue
            name = r.choice(["punto", "hatch", "logan", "wagon", "compact", "saloon", "hatch5"])
            yield "vehicles/" + name, c[0], c[1], ground(c[0], c[1]), ang + r.uniform(-8, 8), 1.0
    # cars beside the service court behind Polk. Anton Krastev (the loop north of the houses)
    for i, (x, y, a) in enumerate([(37.7, -3206.3, 99), (31.9, -3207.1, 99), (61.7, -3205.7, -81), (55.9, -3206.5, -81)]):
        if R.in_lane(x, y): continue
        if any(p.contains(Point(x, y)) for p in hp): continue
        yield "vehicles/" + r.choice(["punto", "hatch", "logan", "compact"]), x, y, ground(x, y), a + r.uniform(-6, 6), 1.0