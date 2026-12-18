"""c48_12 - village edge of Hristo Botev SW: small 1-floor houses with big yards along
519-ta and a dry grass field to the south.

The generic modules leave the front yards bare: this file puts what a village street
actually has there - worn soil vegetable plots with rows of planting, clothes lines
(poles high enough to be seen over the garden walls), a few planters by the fence, and
two low-wire allotment plots with soil beds at the SE corner where the one mapped
footway ends.  Nothing in the carriageway, nothing floating: every z comes from
ground(x, y).  lod 1 and 2 get nothing (these are street-level textures).
"""
import math
import numpy as np

from shapely.geometry import Polygon, Point, LineString
from ks import Wall, D, ground, rng, surfaces, kit
from ks import roads as R


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]


def _fronts(cell):
    """houses with a free edge facing a pavement: (mid, edge dir, dir to pavement)"""
    sf = surfaces(cell)
    pav = _polys(sf.get("pavement"))
    out = []
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes") or b.levels > 3:
            continue
        best = None
        for i, (p, q) in enumerate(zip(b.ring, b.ring[1:] + b.ring[:1])):
            e = b.edges[i] if i < len(b.edges) else None
            if e and e["party"] > 0.5:
                continue
            d = np.array([q[0] - p[0], q[1] - p[1]])
            L = np.linalg.norm(d)
            if L < 2.5:
                continue
            d /= L
            mid = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
            for gp in pav:
                near = gp.exterior.interpolate(gp.exterior.project(Point(mid)))
                v = np.array([near.x, near.y]) - mid
                dv = np.linalg.norm(v)
                if dv < 14 and abs(v.dot(d)) < .75 * dv and (best is None or dv < best[0]):
                    best = (dv, mid, d, v / dv)
        if best:
            out.append((b, best[1], best[2], best[3]))
    return out


def _clear(ring, pad=.55):
    """True if ring/segment + its planting spread stays clear of every house"""
    poly = (Polygon(ring) if len(ring) > 2 else LineString(ring)).buffer(pad)
    return not any(Polygon(b.ring).buffer(pad).intersects(poly) for b in D.buildings)


def _bed(m, c, d, s, w, dp, r):
    """one vegetable plot: worn soil rectangle with three rows of low planting"""
    ring = [tuple(c - d * w / 2 - s * dp / 2), tuple(c + d * w / 2 - s * dp / 2),
            tuple(c + d * w / 2 + s * dp / 2), tuple(c - d * w / 2 + s * dp / 2)]
    if not _clear(ring):
        return
    for off in (-.45, 0, .45):
        p0 = c + s * off * dp / .85 - d * (w / 2 - .4)
        p1 = c + s * off * dp / .85 + d * (w / 2 - .4)
        if not _clear([tuple(p0), tuple(p1)], pad=.7):
            return
    m.drape("soil", Polygon(ring), dz=0.04, step=2.0, color=r.choice(("#6b5339", "#75604a", "#5f4c37")))
    for k, off in enumerate((-0.45, 0.0, 0.45)):
        p0 = c + s * off * dp / .85 - d * (w / 2 - .4)
        p1 = c + s * off * dp / .85 + d * (w / 2 - .4)
        P = np.array([p0, (p0 + p1) / 2, p1])
        z = np.array([ground(x, y) for x, y in P]) + 0.05
        kit.hedge(m, P, z, .22 + r.uniform(0, .10), 0, r, half=.2)


def _line(m, a, b):
    """clothes line: two poles, sagging wire"""
    for p in (a, b):
        z = ground(p[0], p[1])
        m.box("wood", (p[0], p[1], z + 1.0), (.07, .07, 2.0), color="#8a7c68")
    za, zb = ground(a[0], a[1]) + 1.92, ground(b[0], b[1]) + 1.92
    m.tube("metal_dark", [np.append(a, za), np.append((a + b) / 2, (za + zb) / 2 - .12), np.append(b, zb)], .012, 4, color="#565a60")


def _allot(m, c, w, h, ang, r):
    """allotment plot behind a low wire fence"""
    a = math.radians(ang)
    d = np.array([math.cos(a), math.sin(a)])
    s = np.array([d[1], -d[0]])
    ring = [tuple(c - d * w / 2 - s * h / 2), tuple(c + d * w / 2 - s * h / 2),
            tuple(c + d * w / 2 + s * h / 2), tuple(c - d * w / 2 + s * h / 2)]
    if not _clear(ring, pad=.75):
        return
    m.drape("soil", Polygon(ring), dz=0.05, step=2.0, color=r.choice(("#6b5339", "#75604a", "#5f4c37")))
    R_ = ring + [ring[0]]
    for p, q in zip(R_[:-1], R_[1:]):
        L = math.dist(p, q)
        k = max(1, int(L / 2.5))
        pts = [np.array(p) + (np.array(q) - np.array(p)) * i / k for i in range(k + 1)]
        for t in pts:
            m.box("wood", (t[0], t[1], ground(t[0], t[1]) + .45), (.06, .06, .95), color="#8a7c68")
        for hz in (.45, .8):
            m.tube("metal_dark", [np.append(t, ground(t[0], t[1]) + hz) for t in pts], .014, 4, color="#4c5056")
    _bed(m, c, d, s, w - 1.8, min(2.4, h - 1.4), r)


def _vines(cell, m):
    """Climbing plants over the long blank garden walls the barrier module raises
    along the pavement side of the yards: patches of leaves at random thirds."""
    sf = surfaces(cell)
    pav, yard = sf.get("pavement"), sf.get("yard")
    if yard is None or yard.is_empty:
        return
    pb = pav.buffer(.9) if pav is not None and not pav.is_empty else None
    allb = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    r = rng(cell, "vines")
    n = 0
    for y in _polys(yard):
        if y.geom_type != "Polygon" or y.area < 40:
            continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString" or bl.length < 4:
                continue
            if pb is not None and LineString(bl.coords).intersection(pb).length < 1.0:
                continue
            hits = LineString(bl.coords).intersection(pb)
            for part in getattr(hits, "geoms", [hits]):
                if part.is_empty or part.geom_type != "LineString" or part.length < 5:
                    continue
                Lp = part.length
                u = r.uniform(0.5, 3.0)
                while u < Lp - 4.0 and n < 64:
                    if r.random() <= .75:
                        p0 = np.array(part.interpolate(u).coords[0])
                        p1 = np.array(part.interpolate(min(Lp, u + r.uniform(4.0, 8.0))).coords[0])
                        L = float(np.linalg.norm(p1 - p0))
                        if L > 1e-6:
                            u0, vw = L * r.uniform(.25, .75), 2.2 + r.uniform(0, 1.8)
                            foot = [p0 + (p1 - p0) / L * max(0, min(L, u0 - vw / 2)),
                                    p0 + (p1 - p0) / L * max(0, min(L, u0 + vw / 2))]
                            if not any(g.buffer(.6).contains(Point(p[0], p[1])) for g in allb for p in foot):
                                cp = p0 + (p1 - p0) / L * u0
                                z = ground(cp[0], cp[1])
                                w = Wall(p0, p1, z - .1, z + 1.6)
                                nb = min((g for g in (pav.geoms if pav.geom_type == "MultiPolygon" else [pav])),
                                         key=lambda g: g.distance(Point(cp[0], cp[1])))
                                sp = np.array(nb.exterior.interpolate(nb.exterior.project(Point(cp[0], cp[1]))).coords[0])
                                if w.n.dot(sp - cp) < 0:                    # leaves must face the street, not the yard
                                    w = Wall(p1, p0, z - .1, z + 1.6)
                                kit.vine(m, w, u0, .12, vw, r.uniform(1.2, 1.8), r=r, count=int(r.uniform(80, 140)))
                                n += 1
                    u += r.uniform(5.0, 9.0)


def build(cell, m, lod):
    if lod:
        return
    _vines(cell, m)
    fronts = _fronts(cell)
    if not fronts:
        return
    yd = surfaces(cell).get("yard")
    bpolys = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    free = lambda p, k=.5: not any(g.buffer(k).contains(Point(p[0], p[1])) for g in bpolys)
    np_ = 0
    for b, mid, d, s in fronts:
        rr = rng(b.id, "front")
        bed_c = mid + s * (2.7 + rr.uniform(0, 1.0))
        bedpoly = Polygon([tuple(bed_c - d * 3.2 - s * 1.0), tuple(bed_c + d * 3.2 - s * 1.0),
                           tuple(bed_c + d * 3.2 + s * 1.0), tuple(bed_c - d * 3.2 + s * 1.0)])
        fit = (yd is None or yd.is_empty or yd.contains(bedpoly)) and free(bed_c, 1.0)
        if fit and rr.random() < .8 and np_ < 11:
            _bed(m, bed_c, d, s, 5.0 + rr.uniform(-.8, 1.5), 1.6, rr)
            np_ += 1
        a, c = mid + s * 4.3 - d * 2.0, mid + s * 4.3 + d * 2.0
        if fit and free(a) and free(c) and rr.random() < .4 and np_ < 14:   # clothes line in the front yard
            _line(m, a, c)
        if fit and rr.random() < .3 and np_ < 16:              # planter by the fence
            p = mid + s * 4.4 + d * (rr.uniform(-3.0, 3.0))
            if free(p) and not R.in_lane(p[0], p[1], 0):
                kit.add(m, "prop/planter", 0, pos=(p[0], p[1], ground(p[0], p[1]) + .06),
                        rot=rr.uniform(0, 360), scale=rr.uniform(.9, 1.2))
    # SE corner: two allotment plots behind low wire fence on the open field
    # west of the footway end (the two spots nearer the houses collide with sheds)
    _allot(m, np.array([7981.0, 800.5]), 7.0, 4.0, 8, rng("allot", 1))
    _allot(m, np.array([7972.0, 807.5]), 5.5, 3.5, -10, rng("allot", 2))