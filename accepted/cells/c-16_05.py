"""c-16_05: villa quarter of Gorna banya West (ul. "Софийска панорама" and the gravel
side streets Есенна нощ / 745-та / Люлинска котловина / Вечерна прохлада).

1-3 floor houses of 1969-2005 with corrugated sheds, on deep plots behind the pavement.
The generic modules leave the plots as open lawn; this file gives them what a real
villa street has: a low front fence (hedge / metal bars / plaster wall) with a gate
gap, a worn path from the gate to the door, gravel drive pads to the shed, a
clothes line in the back yard, small fenced vegetable patches, benches under the
street trees. Everything follows ground(x, y); nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, kit

CELL = "c-16_05"

# ---- named sizes (metres)
FENCE_SETBACK = 7.0        # fence line this far before the road centre line (pavement edge sits ~4.7 out)
FENCE_MAX_DIST = 30.0      # houses further from any road keep their lawn open (corner plots)
GATE_W = 3.0               # gap in the fence where the path / drive goes through
HEDGE_H = 1.15
BARS_H, BAR_PITCH = 1.6, 0.24
WALL_H = 1.6
PATH_W = 1.3               # worn path width
DRIVE_W = 2.6
CLOTH_H = 2.3              # clothes line posts
PATCH = (4.0, 2.5)         # vegetable patch
PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3")
CAP = "#b5b1a8"
METAL = "#7d8388"
WOOD = ("#98826a", "#8b765e", "#a18d73")
WORN = ("#d8d6d0", "#cac8c2", "#bcbab4")


def _nrm(v):
    v = np.asarray(v, float); l = math.hypot(v[0], v[1]) or 1.0
    return v / l


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("residential",):
            out.append(LineString([p[:2] for p in r["pts"]]))
    return out


def _trees(cell):
    return [(p["x"], p["y"]) for p in (D.points.get("tree") or []) if p.get("cell") == cell]


def _gz(P):
    return np.array([ground(x, y) for x, y in np.asarray(P)[:, :2]])


def _tan(ls, s):
    a = ls.interpolate(max(0.0, s - .5)); b = ls.interpolate(min(ls.length, s + .5))
    return _nrm(np.array([b.x - a.x, b.y - a.y]))


def _bar_fence(m, P, z, r, lod):
    """Vertical metal bars on a low concrete base, posts every 2.5 m."""
    if lod:
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            m.quad("flat", (a[0], a[1], z[i]), (b[0], b[1], z[i + 1]),
                   (b[0], b[1], z[i + 1] + BARS_H), (a[0], a[1], z[i] + BARS_H), "#84898e")
        return
    t = _nrm(P[-1] - P[0])
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = np.array([t[1], -t[0]])
    # concrete base
    for i in range(len(P) - 1):
        m.quad("concrete", (P[i, 0], P[i, 1], z[i] + .14), (P[i + 1, 0], P[i + 1, 1], z[i + 1] + .14),
               (P[i + 1, 0] + n[0] * .12, P[i + 1, 1] + n[1] * .12, z[i + 1] + .14),
               (P[i, 0] + n[0] * .12, P[i, 1] + n[1] * .12, z[i] + .14), "#a5a199")
    L = s[-1]
    us = np.arange(0, L, BAR_PITCH)
    for u in us:
        q = np.array([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])])
        zz = float(np.interp(u, s, z))
        m.box("metal", (q[0], q[1], zz + .14 + (BARS_H - .3) / 2), (.045, .045, BARS_H - .3),
              math.degrees(math.atan2(t[1], t[0])), "#565b60")
    for u in np.arange(0, L + .1, 2.5):
        q = np.array([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])])
        zz = float(np.interp(u, s, z))
        m.box("concrete", (q[0], q[1], zz + BARS_H / 2), (.07, .07, BARS_H), math.degrees(math.atan2(t[1], t[0])), "#9d998f")
    for h in (.5, 1.0, BARS_H - .04):
        m.tube("metal", [(P[0, 0], P[0, 1], z[0] + h), (P[-1, 0], P[-1, 1], z[-1] + h)], .018, 4, "#4d5257")


def _wall_fence(m, P, z, r, lod):
    """Plaster wall with a concrete coping."""
    col = r.choice(PLASTER)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        if lod:
            m.quad("flat", (a[0], a[1], z[i]), (b[0], b[1], z[i + 1]), (b[0], b[1], z[i + 1] + WALL_H), (a[0], a[1], z[i] + WALL_H), col)
            continue
        m.quad("plaster", (a[0], a[1], z[i]), (b[0], b[1], z[i + 1]), (b[0], b[1], z[i + 1] + WALL_H), (a[0], a[1], z[i] + WALL_H), col)
        m.quad("plaster", (a[0], a[1], z[i] - .1), (b[0], b[1], z[i + 1] - .1), (b[0], b[1], z[i + 1] + .05), (a[0], a[1], z[i] + .05), "#9b968b")
        t = _nrm(b - a); n = np.array([t[1], -t[0]]) * .16
        m.quad("concrete", (a[0] - n[0], a[1] - n[1], z[i] + WALL_H + .07), (b[0] - n[0], b[1] - n[1], z[i + 1] + WALL_H + .07),
               (b[0] + n[0], b[1] + n[1], z[i + 1] + WALL_H + .07), (a[0] + n[0], a[1] + n[1], z[i] + WALL_H + .07), CAP)


def _extent(ring, d):
    """Width of the outline measured along direction d (metres)."""
    v = np.asarray(ring) @ np.asarray(d, float)
    return float(v.max() - v.min())


def _samples(A, B, step=2.0):
    L = math.dist(A, B)
    n = max(2, int(math.ceil(L / step)))
    return np.array([A + (B - A) * k / n for k in range(n + 1)])


def build(cell, m, lod):
    if lod >= 2:
        return
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    roads = _road_lines(cell)
    if not roads:
        return
    trees = _trees(cell)
    treeg = shapely.union_all([Point(*t).buffer(.45) for t in trees]) if trees else None
    sf = surfaces(cell)
    roadish = shapely.union_all([g for g in (sf.get("pavement"), sf.get("carriageway")) if g is not None and not g.is_empty]) if (sf.get("pavement") is not None or sf.get("carriageway") is not None) else None
    if roadish is not None:
        roadish = roadish.buffer(.6)
    hp = [Polygon(b.ring).buffer(.8) for b in D.in_cell("buildings", cell) if b["id"] != ""]
    house_union = shapely.union_all(hp) if hp else None
    from ks import classify
    houses = [b for b in D.in_cell("buildings", cell) if classify.arch(b) == "house"]
    sheds = [Polygon(b.ring) for b in D.in_cell("buildings", cell) if classify.arch(b) == "utility"]
    shed_union = shapely.union_all(sheds).buffer(.3) if sheds else None
    for b in houses:
        r = rng(b["id"], "yard")
        ring = [tuple(p) for p in b["ring"]]
        poly = Polygon(ring)
        c = np.array(poly.centroid.coords[0])
        best = min(roads, key=lambda ls: ls.distance(Point(c)))
        s = best.project(Point(c))
        proj = np.array(best.interpolate(s).coords[0])
        dist = float(best.distance(Point(c)))
        dirr = _nrm(proj - c)                          # from the house towards its street
        tan = _tan(best, s)                            # ... and along it
        ext_t = _extent(ring, tan); ext_r = _extent(ring, dirr)
        # fence parallel to the street, or just in front of the house when the plot is shallow
        A = B = None
        if dist <= FENCE_MAX_DIST:
            halfs = [min(11.0, max(4.0, ext_t / 2 + 3.0)), min(11.0, ext_t / 2 + 1.0)]
            f0s = [proj - dirr * FENCE_SETBACK, c + dirr * (ext_r / 2 + 2.0)]
            for half, f0 in zip(halfs, f0s):
                A, B = f0 - tan * half, f0 + tan * half
                if not (x0 + .5 < A[0] < x1 - .5 and x0 + .5 < B[0] < x1 - .5 and y0 + .5 < A[1] < y1 - .5 and y0 + .5 < B[1] < y1 - .5):
                    continue
                fl = LineString([A, B])
                if roadish is not None and fl.intersects(roadish):
                    continue
                if any(fl.intersects(h) for h in hp):
                    continue
                if treeg is not None and fl.intersects(treeg):
                    continue
                break
            else:
                A = None
        if A is None:
            # no fence (shallow plot or corner): still connect the door to the pavement
            # with a worn footpath across the lawn
            if lod == 0 and dist <= FENCE_MAX_DIST:
                g0 = proj - dirr * (FENCE_SETBACK + 1.0)
                door0 = np.array(poly.exterior.interpolate(poly.exterior.project(Point(g0))).coords[0])
                pl = LineString([g0, door0]).buffer(PATH_W / 2).intersection(shapely.box(x0, y0, x1, y1))
                if house_union is not None:
                    pl = pl.difference(house_union)
                if not pl.is_empty:
                    m.drape("gravel", pl, .10, 2, "#c9c7c1")
            continue
        kind = r.choices(("hedge", "bars", "wall"), (40, 35, 25))[0]
        # gate gap centred on the fence middle
        mid = (A + B) / 2
        ga, gb = mid - tan * (GATE_W / 2), mid + tan * (GATE_W / 2)
        runs = [(A, ga), (gb, B)]
        for A2, B2 in runs:
            if math.dist(A2, B2) < 1.2:
                continue
            P = _samples(A2, B2)
            z = _gz(P)
            if kind == "hedge":
                kit.hedge(m, P, z, HEDGE_H + r.uniform(-.05, .15), lod, r)
            elif kind == "bars":
                _bar_fence(m, P, z, r, lod)
            else:
                _wall_fence(m, P, z, r, lod)
        # worn path from the gate to the nearest point of the house
        door = np.array(poly.exterior.interpolate(poly.exterior.project(Point(mid))).coords[0])
        pl = LineString([mid, door]).buffer(PATH_W / 2)
        if house_union is not None:
            pl = pl.difference(house_union)
        mat, tint = r.choices((("paving_slab", WORN[0]), ("gravel", "#d0cec8"), ("soil", "#b5a68e")), (5, 3, 2))[0]
        if not pl.is_empty:
            m.drape(mat, pl, .10, 2, tint)
        # gravel drive pad to the nearest shed / garage, some houses
        if sheds and r.random() < .4:
            sp = min(sheds, key=lambda g: g.distance(Point(mid)))
            if sp.distance(Point(mid)) < 26:
                dr = LineString([mid, sp.representative_point()]).buffer(DRIVE_W / 2)
                if house_union is not None:
                    dr = dr.difference(house_union)
                if shed_union is not None:
                    dr = dr.difference(shed_union)
                if not dr.is_empty:
                    m.drape("gravel", dr, .09, 2, "#c4c2bc")
        if lod:
            continue
        # clothes line in a side yard (never across the front, corner plots face two streets)
        if r.random() < .4:
            for back in (c + tan * (ext_t / 2 + 3.5), c - tan * (ext_t / 2 + 3.5)):
                A2, B2 = back - dirr * 2.0, back + dirr * 2.0
                bl = LineString([A2, B2]).buffer(.2)
                if any(bl.intersects(h) for h in hp):
                    continue
                if roadish is not None and bl.intersects(roadish):
                    continue
                zA, zB = ground(*A2), ground(*B2)
                wc = r.choice(WOOD)
                for P2, zz in ((A2, zA), (B2, zB)):
                    m.box("wood", (P2[0], P2[1], zz + CLOTH_H / 2), (.09, .09, CLOTH_H), 0, wc)
                for h in (CLOTH_H - .05, CLOTH_H - .5):
                    m.tube("rail", [(A2[0], A2[1], zA + h), (B2[0], B2[1], zB + h)], .008, 3, "#8d8f91")
                break
        # small fenced vegetable patch on the side
        if r.random() < .3:
            sgn = 1 if r.random() < .5 else -1
            side = c + tan * sgn * (ext_t / 2 + PATCH[0] / 2 + 1.0)
            a = side - tan * PATCH[0] / 2
            bb = side + tan * PATCH[0] / 2
            Hp = np.vstack([a - dirr * PATCH[1] / 2, bb - dirr * PATCH[1] / 2, bb + dirr * PATCH[1] / 2, a + dirr * PATCH[1] / 2])
            pg = Polygon(Hp)
            if not any(pg.intersects(h) for h in hp) and (roadish is None or not pg.intersects(roadish)):
                z = _gz(Hp)
                m.drape("soil", pg, .09, 2, "#8f8878")
                kit.hedge(m, Hp, z, .5, 0, r)


def _free(x, y, bps):
    """Not in a traffic lane and not inside a building."""
    from ks import roads as R
    if R.in_lane(x, y):
        return False
    return not any(g.contains(Point(x, y)) for g in bps)


def place(cell):
    """Benches under the street trees, a table in one big back yard."""
    from ks import roads as R
    ls = _road_lines(cell)
    if not ls:
        return
    bps = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    best = max(ls, key=lambda q: q.length)
    trees = [(p["x"], p["y"]) for p in (D.points.get("tree") or []) if p.get("cell") == cell and best.distance(Point(p["x"], p["y"])) < 10]
    for x, y in trees[:4]:
        proj = best.interpolate(best.project(Point(x, y)))
        n = _nrm(np.array([proj.x - x, proj.y - y]))
        pos = np.array([x, y]) + n * 1.6
        if not _free(pos[0], pos[1], bps):
            q = R.push_out(pos[0], pos[1], .8)
            if q is None or not _free(q[0], q[1], bps):
                continue
            pos = np.array(q)
        rot = math.degrees(math.atan2(-n[1], -n[0]))
        yield "furniture/bench_iron", float(pos[0]), float(pos[1]), float(ground(*pos)), rot, 1.0
    # a table in the back yard of the big house
    b = D.by_id.get("w176146075")
    if b is not None:
        c = np.array(Polygon(b["ring"]).centroid.coords[0])
        near = min(ls, key=lambda q: q.distance(Point(c)))
        away = _nrm(c - np.array(near.interpolate(near.project(Point(c))).coords[0]))
        for k in (10, 14, 18):
            pos = c - away * k
            if _free(pos[0], pos[1], bps):
                yield "furniture/picnic_table", float(pos[0]), float(pos[1]), float(ground(*pos)), 20.0, 1.0
                break