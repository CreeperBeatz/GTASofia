"""c02_35: hand-made ground details of one village-suburb cell (Moderno predgradie,
streets Светла / 372-ра / Методи Македонски): dooryard concrete pads, garage aprons,
firewood stacks against side walls, clothes lines in the front yards and three fenced
vegetable plots in the open grass. place() adds two benches under the roadside trees
and two waste containers by the garage rows. Stands alone: no imports from other
gen/cells or gen/landmarks files."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks.data import D, ground, surfaces, rng
from ks import roads as R

PAD_DZ, APRON_DZ, SOIL_DZ, ROW_DZ = .09, .08, .09, .12   # above the terrain; yard 0.06, grass 0.06
GRASS_DZ, PAVE_DZ = .06, .13
WOOD = ("#7a5c3e", "#8a6a48", "#6e5238", "#93765a")
CLOTH = ("#a8433c", "#41628c", "#cfc8b8", "#7d8f6a")
CROP = "#4a6330"


def _parts(g):
    """Polygon parts of a surface, empty-safe."""
    if g is None or g.is_empty: return []
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon"]


def _fence(cell, houses):
    """The garden fence lines gen/ground/barriers.py raises: yard edges that touch the
    pavement. Used here only to keep dooryard pads and clothes lines off the fence."""
    sf = surfaces(cell)
    ys = [y for y in _parts(sf.get("yard")) if y.area >= 60]
    pav = sf.get("pavement")
    if not ys or pav is None: return None
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    segs = []
    for y in ys:
        if not any(y.distance(h) < 14 for h in hp): continue
        for bl in shapely.get_parts(y.boundary):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append(LineString([p, q]))
    return unary_union(segs) if segs else None


def _door(b):
    """(midpoint, outward unit normal, wall angle deg, edge index) of the front-door wall."""
    ed = b.entrances or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if i is None: return None
    ring = b.ring
    p, q = ring[i], ring[(i + 1) % len(ring)]
    e = next((e for e in b.edges or [] if e["i"] == i), None)
    if e is None: return None
    n = np.array(e["normal"], float)
    n = n / (np.linalg.norm(n) or 1)
    return Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), n, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), i


def _nbhood(cell):
    """Every building outline near this cell: nothing of ours may stand inside one."""
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    ps = [Polygon(b.ring) for b in D.buildings if Polygon(b.ring).intersects(bx)]
    return unary_union(ps) if ps else None


def _clip(g, cell):
    """Keep a dooryard pad inside the cell (the checker allows 2 m past the border)."""
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(1.9)
    q = g.intersection(bx)
    return q if not q.is_empty and q.area > 1.0 else None


def build(cell, m, lod):
    from ks.build import arch_of
    bs = D.in_cell("buildings", cell)
    houses = [b for b in bs if arch_of(b) == "house" and not b.get("parts")]
    fence = _fence(cell, houses)
    nb = _nbhood(cell)
    r = rng(cell, "details")
    for b in houses:
        d = _door(b)
        if not d: continue
        mid, n, ang, di = d
        t = np.array([-n[1], n[0]])
        clear = 1e9 if fence is None else fence.distance(mid)
        # ---- dooryard pad: concrete from the doorstep out, stopped short of any fence
        depth = min(1.7, clear - .35)
        if depth >= .9:
            corners = [(mid.x + t[0] * s + n[0] * u, mid.y + t[1] * s + n[1] * u)
                       for s, u in ((-1.15, .10), (1.15, .10), (1.15, depth), (-1.15, depth))]
            pad = _clip(Polygon(corners), cell)
            if pad is not None and not any(R.in_lane(x, y, .1) for x, y in pad.exterior.coords):
                m.drape("concrete", pad, PAD_DZ, 2, color="#b3aea3")
        # ---- firewood: a split stack against a free side wall, never on the door wall
        if not lod and r.random() < .45:   # lod 1 keeps pads and aprons only
            walls = [e for e in b.edges or [] if e["party"] < .5 and e["len"] >= 4 and e["i"] != di]
            if walls:
                e = r.choice(walls)
                p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
                u = np.array([q[0] - p[0], q[1] - p[1]], float); u /= np.linalg.norm(u) or 1
                w = np.array([e["normal"][0], e["normal"][1]], float); w /= np.linalg.norm(w) or 1
                c0 = np.array([p[0], p[1]]) + u * (e["len"] * r.uniform(.12, .3)) + w * .42
                rot = math.degrees(math.atan2(u[1], u[0]))
                zg = ground(c0[0], c0[1])
                if nb is None or not nb.contains(Point(c0[0], c0[1])):
                    wc = r.choice(WOOD)
                    m.box("wood", (c0[0], c0[1], zg + .27), (min(1.8, e["len"] * .4), .55, .5), rot, wc, bottom=False)
                    if r.random() < .7:
                        m.box("wood", (c0[0] + u[0] * .1, c0[1] + u[1] * .1, zg + .76), (min(1.5, e["len"] * .34), .5, .44), rot, r.choice(WOOD), bottom=False)
        # ---- clothes line in the front yard, only where the fence is far enough away
        p0 = Point(mid.x + n[0] * 2.6 - t[0] * 2.0, mid.y + n[1] * 2.6 - t[1] * 2.0)
        p1 = Point(mid.x + n[0] * 2.6 + t[0] * 2.0, mid.y + n[1] * 2.6 + t[1] * 2.0)
        pc = Point(mid.x + n[0] * 2.6, mid.y + n[1] * 2.6)
        line_ok = (nb is None or not (nb.contains(p0) or nb.contains(p1) or nb.contains(pc))) \
            and all(shapely.box(*D.cells[cell]["bounds"]).buffer(1.9).contains(p) for p in (p0, p1, pc))
        if not lod and clear >= 4.5 and r.random() < .5 and line_ok and not R.in_lane(pc.x, pc.y, .3):
            z0, z1 = ground(p0.x, p0.y), ground(p1.x, p1.y)
            for p, z in ((p0, z0), (p1, z1)):
                m.tube("metal", [(p.x, p.y, z - .1), (p.x, p.y, z + 2.1)], .035, 5, color="#84898e")
            sag = ground(pc.x, pc.y) + 1.95
            m.tube("metal", [(p0.x, p0.y, z0 + 2.05), (pc.x, pc.y, sag), (p1.x, p1.y, z1 + 2.05)], .008, 4, color="#6d7276")
            for s in r.uniform(.3, .45), r.uniform(.55, .75):
                a = np.array([p0.x + (p1.x - p0.x) * s, p0.y + (p1.y - p0.y) * s])
                za = sag - .06 * math.sin(math.pi * s)
                m.quad("fabric", (a[0], a[1], za), (a[0] + t[0] * .8, a[1] + t[1] * .8, za),
                       (a[0] + t[0] * .8, a[1] + t[1] * .8, za - .75), (a[0], a[1], za - .75), r.choice(CLOTH))
    # ---- concrete aprons in front of the garage / shed / workshop doors
    for b in bs:
        if b.get("kind") not in ("garage", "garages", "shed", "industrial", "garage_row", "roof"): continue
        d = _door(b)
        if not d: continue
        mid, n, ang, di = d
        e = next(e for e in b.edges or [] if e["i"] == di)
        if e.get("party", 0) > .5: continue
        t = np.array([-n[1], n[0]])
        wd = min(e["len"] - .8, 5.5)
        if wd < 1.5: continue
        dep = 2.2
        corners = [(mid.x + t[0] * s + n[0] * u, mid.y + t[1] * s + n[1] * u)
                   for s, u in ((-wd / 2, .12), (wd / 2, .12), (wd / 2, dep), (-wd / 2, dep))]
        apr = _clip(Polygon(corners), cell)
        if apr is None or any(R.in_lane(x, y, .1) for x, y in apr.exterior.coords): continue
        m.drape("concrete", apr, APRON_DZ, 2, color="#b3aea3")
    # ---- three vegetable plots in the open grass: soil, crop rows, stakes and one wire
    grass = [g for g in _parts(surfaces(cell).get("grass")) if g.area >= 80]
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell]
    rr = rng(cell, "plots")
    made = 3 if lod else 0                                   # lod 1 keeps pads and aprons only
    for y in grass:
        if made >= 3: break
        for _ in range(30):
            x0, y0, x1, y1 = y.bounds
            c = Point(rr.uniform(x0, x1), rr.uniform(y0, y1))
            if not y.buffer(-1.0).contains(c): continue
            mrr = y.minimum_rotated_rectangle
            cs = list(mrr.exterior.coords)
            e = max(((cs[i], cs[i + 1]) for i in range(len(cs) - 1)), key=lambda s: LineString(s).length)
            ang = math.degrees(math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0]))
            L, Wd = LineString(e).length, min(4.0, y.area / LineString(e).length * .35)
            a = math.radians(ang)
            u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]])
            Lp, Wp = min(7.0, L * .8), min(3.5, Wd)
            rect = Polygon([(c.x + u[0] * s + v[0] * w, c.y + u[1] * s + v[1] * w)
                            for s, w in ((-Lp / 2, -Wp / 2), (Lp / 2, -Wp / 2), (Lp / 2, Wp / 2), (-Lp / 2, Wp / 2))])
            if not y.buffer(-.6).contains(rect): continue
            if any(rect.distance(Polygon(b.ring)) < 3 for b in houses): continue
            if nb is not None and nb.intersects(rect): continue
            if trees and min(rect.distance(Point(t["x"], t["y"])) for t in trees) < 1.6: continue
            made += 1
            zg = [ground(*xy) for xy in rect.exterior.coords]
            m.drape("soil", rect, SOIL_DZ, 2)
            for k in range(5):
                s = (k - 2) * (Wp / 6)
                p0 = (c.x + u[0] * -Lp * .42 + v[0] * s, c.y + u[1] * -Lp * .42 + v[1] * s)
                p1 = (c.x + u[0] * Lp * .42 + v[0] * s, c.y + u[1] * Lp * .42 + v[1] * s)
                m.ribbon("grass", [p0, p1], .3, lambda xs, ys: ground(xs, ys) + ROW_DZ, CROP)
            for s, w in ((-Lp / 2 + .2, -Wp / 2 + .15), (Lp / 2 - .2, -Wp / 2 + .15), (Lp / 2 - .2, Wp / 2 - .15), (-Lp / 2 + .2, Wp / 2 - .15)):
                x, y2 = c.x + u[0] * s + v[0] * w, c.y + u[1] * s + v[1] * w
                m.tube("wood", [(x, y2, ground(x, y2) - .1), (x, y2, ground(x, y2) + 1.0)], .035, 5, color="#6e5238")
            loop = [(c.x + u[0] * s + v[0] * w, c.y + u[1] * s + v[1] * w) for s, w in
                    ((-Lp / 2 + .2, -Wp / 2 + .15), (Lp / 2 - .2, -Wp / 2 + .15), (Lp / 2 - .2, Wp / 2 - .15), (-Lp / 2 + .2, Wp / 2 - .15), (-Lp / 2 + .2, -Wp / 2 + .15))]
            m.tube("metal", [(x, y2, ground(x, y2) + .85) for x, y2 in loop], .01, 4, color="#84898e")
            break
    return


def place(cell):
    """Two benches under the roadside trees, two waste containers by the garage rows."""
    sf = surfaces(cell)
    pave = sf.get("pavement")
    def z_of(x, y):
        g = ground(x, y)
        if pave is not None and pave.contains(Point(x, y)): return g + PAVE_DZ
        return g + GRASS_DZ
    roads = [R.line(r) for r in R.drivable() if not r["bridge"]]
    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell]
    grassg = sf.get("grass")
    nb = _nbhood(cell)
    r = rng(cell, "place")
    # benches: 1.5 m from the trunk towards the street, seat facing the street
    taken = []
    for t in trees:
        if len(taken) >= 2: break
        p = Point(t["x"], t["y"])
        ls = min(roads, key=lambda l: l.distance(p), default=None)
        if ls is None or ls.distance(p) > 25: continue
        q = ls.interpolate(ls.project(p))
        v = np.array([q.x - p.x, q.y - p.y]); n = np.linalg.norm(v)
        if n < 2: continue
        v /= n
        x, y = p.x + v[0] * 1.5, p.y + v[1] * 1.5
        if R.in_lane(x, y, .3):
            w = R.push_out(x, y, .5)
            if w is None: continue
            x, y = w
        if any(math.dist((x, y), t2) < 60 for t2 in taken): continue
        if nb is not None and nb.contains(Point(x, y)): continue
        if not (pave is not None and pave.buffer(2.5).contains(Point(x, y))) and not (grassg is not None and grassg.contains(Point(x, y))): continue
        taken.append((x, y))
        yield "furniture/bench_iron", x, y, z_of(x, y), math.degrees(math.atan2(v[1], v[0])) + r.uniform(-6, 6), r.uniform(.92, 1.05)
    # containers: beside the garage rows, on the open side, out of the traffic lane
    bs = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("garages", "garage", "industrial")]
    for b in bs:
        if len(taken) >= 4: break
        d = _door(b)
        if not d: continue
        mid, n, ang, di = d
        for dep in (3.5, 5.0, 6.5):
            x, y = mid.x + n[0] * dep, mid.y + n[1] * dep
            if R.in_lane(x, y, .3):
                w = R.push_out(x, y, .5)
                if w is None: continue
                x, y = w
            if nb is not None and nb.contains(Point(x, y)): continue
            if any(math.dist((x, y), q) < 25 for q in taken): continue
            taken.append((x, y))
            yield "furniture/container_green", x, y, z_of(x, y), ang + r.uniform(-4, 4), r.uniform(.95, 1.05)
            break