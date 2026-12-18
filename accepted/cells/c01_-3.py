"""Streets of cell c01_-3 (Витошко лале, Ген. Суворов, бул. Никола Петков, the big lawn).

The automatic garden pass (ground/barriers._gardens) only fences yard polygons that
touch the pavement. Here the plots whose front strip is grass get what the data does
not have: garden fences in three local types (painted plaster wall with stone coping,
plaster plinth with metal bars, wire on posts), a gate frame at the door bay and a
paved front path from gate to door. On the lawn side: a paved walk from the bus stop
to the playground, benches on the footway, and the stop shelter the furniture pass
skips.

lod 0 only; lod 1 and 2 get nothing (fences and paths are close-up detail).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO
from ks.build import arch_of

TRUNK = ("бул. Никола Петков",)
ROADCLS = ("carriageway", "pavement", "path_paved", "cycleway", "parking", "playground")
YARDCLS = ("grass", "yard", "bare", "path_unpaved")
WALLF = ["#d8d2c2", "#cfc8b8", "#e0dac8", "#c9c2b2", "#dcd6c6"]     # painted garden wall, lime white
STONEF = ["#a9a29a", "#b3aca2", "#9d968c"]                           # coping stone
METAL = "#5d6f63"                                                   # faded green bars
WIRE = "#7c8085"                                                     # galvanised wire
DARKM = "#4a4f54"
GATE_W = 1.7


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def _march(sf, mid, n, lo=1.0, hi=24.0):
    """first distance at which marching outward from a wall meets a road surface"""
    d = lo
    while d < hi:
        if _cls(sf, mid[0] + n[0] * d, mid[1] + n[1] * d) in ROADCLS: return d
        d += .25
    return None


def _polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _fenced(sf, houses):
    """the runs ground/barriers._gardens accepts: yard edges that touch the pavement"""
    yards, pav = sf.get("yard"), sf.get("pavement")
    out = []
    if yards is None or pav is None: return out
    pb = pav.buffer(0.9)
    hp = [Polygon(b.ring) for b in houses]
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        bl = y.boundary
        for ln in (bl.geoms if bl.geom_type == "MultiLineString" else [bl]):
            if ln.geom_type != "LineString": continue
            cs = list(ln.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: out.append(LineString([p, q]))
    return out


def _street_line(name):
    for road in D.in_cell("roads", _CELL[0]):
        if (road.get("tags") or {}).get("name") == name and len(road["pts"]) > 1:
            return LineString(road["pts"])
    return None


def _door_pt(b):
    """where the house archetype puts the front door: middle bay of the entrance edge"""
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if i is None: return None
    ring = b.ring; p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    L = float(np.linalg.norm(q - p))
    if L < 1.2: return None
    u = (q - p) / L
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b["area"] - 160) / 120)))))
    s = L / n
    return p + u * ((n // 2) * s + (s - 1.0) / 2 + .5)


def _plans(cell):
    """one fence plan per house whose front garden the ground pass left open"""
    box = cell_box(cell)
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house" and not b.get("parts")]
    done = _fenced(sf_cache(cell), houses)
    per = {}
    for b in houses:
        best = None
        for e in b.get("edges") or []:
            road = e.get("road")
            if not road or road in TRUNK or (e.get("party") or 0) > .5 or e["len"] < 4: continue
            i = e["i"]; ring = b.ring
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
            n = np.asarray(e["normal"], float); n = n / np.linalg.norm(n)
            mid = (p + q) / 2
            d = _march(sf_cache(cell), mid, n)
            if d is None or not 3.0 <= d <= 22.0: continue
            if best is None or d < best[0]: best = (d, e, mid, n)
        if best is None: continue
        d, e, mid, n = best
        ln = _street_line(e["road"])
        if ln is None: continue
        loc = ln.project(Point(mid))
        q0 = ln.interpolate(max(0.0, loc - .6)); q1 = ln.interpolate(min(ln.length, loc + .6))
        axis = np.asarray([q1.x - q0.x, q1.y - q0.y], float)
        if np.linalg.norm(axis) < 1e-9: continue
        axis /= np.linalg.norm(axis)
        side = 1.0 if axis[0] * n[1] - axis[1] * n[0] > 0 else -1.0
        per.setdefault((e["road"], side), []).append(dict(
            hb=b, d=d - 1.0, n=n, axis=axis, t=float(np.dot(mid, axis)), o=mid - axis * float(np.dot(mid, axis)),
            w=e["len"], dp=_door_pt(b)))
    out = []
    for grp in per.values():
        grp.sort(key=lambda h: h["t"])
        d_g = float(np.median([h["d"] for h in grp]))
        for k, h in enumerate(grp):
            lim = h["w"] / 2 + 6.0        # a plot never reaches a neighbour further than one frontage away
            tL = (grp[k - 1]["t"] + h["t"]) / 2 if k else h["t"] - 7
            tR = (h["t"] + grp[k + 1]["t"]) / 2 if k + 1 < len(grp) else h["t"] + 7
            h["a"] = max(tL, h["t"] - lim)
            h["b"] = min(tR, h["t"] + lim)
            h["d_g"] = d_g
            pts = [_pt(h, t) for t in np.arange(h["a"], h["b"] + .1, 2.5)]
            cov = sum(1 for pt in pts if any(shapely.distance(Point(pt), l) < 1.6 for l in done)) / max(1, len(pts))
            if cov > .55: continue                                   # the ground pass fenced this plot already
            h["gt"] = None
            if h["dp"] is not None and h["b"] - h["a"] > 3.4:
                gt = float(np.dot(h["dp"] - _pt(h, 0), h["axis"]))
                h["gt"] = min(max(gt, h["a"] + 1.4), h["b"] - 1.4)
            out.append(h)
    return out


_SFC = {}


def sf_cache(cell):
    if cell not in _SFC: _SFC[cell] = surfaces(cell)
    return _SFC[cell]


def _pt(h, t):
    return _dpt(h, t, h["d_g"])


def _dpt(h, t, d):
    return h["o"] + h["axis"] * t + h["n"] * d


def _ok(h, t, d, blds, cars, box):
    """is a fence sample at (t, d) free of roads, buildings and outside the cell?"""
    if not (.6 <= d <= h["d"] - .7): return False            # never into the road itself
    p = _dpt(h, t, d)
    x0, y0, x1, y1 = box.bounds
    if not (x0 + .4 <= p[0] <= x1 - .4 and y0 + .4 <= p[1] <= y1 - .4): return False
    if RO.in_lane(p[0], p[1], .2): return False             # what ks check calls a traffic lane
    if blds is not None and shapely.covers(blds, Point(p)): return False
    return True


def _best_d(h, t, blds, cars, box):
    """a straight base setback for the plot, nudged clear of buildings and roads"""
    base = min(h["d_g"], h["d"] - 1.0)
    for dd in (base, base + .6, base - .6, base + 1.2, base - 1.2,
               base + 2.0, base - 2.0, base + 3.0, base - 3.0, h["d"] - 1.0):
        if _ok(h, t, dd, blds, cars, box): return dd
    return None


def _wall_run(m, pts, h, col, cop):
    """solid plaster garden wall following the ground, with a stone coping"""
    m.sweep("plaster", [(-.11, -.35), (.11, -.35), (.11, h), (-.11, h), (-.11, -.35)], pts,
            z=lambda xs, ys: ground(xs, ys), color=col, caps=False)
    m.sweep("stone", [(-.17, h), (.17, h), (.17, h + .11), (-.17, h + .11), (-.17, h)], pts,
            z=lambda xs, ys: ground(xs, ys), color=cop, caps=False)


def _rail_run(m, pts, col):
    """plaster plinth, metal posts and vertical bars - the usual Sofia garden edge"""
    m.sweep("plaster", [(-.10, -.35), (.10, -.35), (.10, .45), (-.10, .45), (-.10, -.35)], pts,
            z=lambda xs, ys: ground(xs, ys), color=col, caps=False)
    P = np.asarray(pts)[:, :2]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    rot = math.degrees(math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0]))
    for t in np.arange(.15, s[-1], .30):
        q = (np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1]))
        m.tube("metal", [[q[0], q[1], ground(*q) + .45], [q[0], q[1], ground(*q) + 1.5]], .012, 4, color=METAL)
    for t in np.arange(0, s[-1], 2.4):
        q = (np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1]))
        m.box("metal_dark", [q[0], q[1], ground(*q) + .75], [.06, .06, 1.5], rot, DARKM)
    m.tube("metal", [[P[0, 0], P[0, 1], ground(*P[0]) + 1.5], [P[-1, 0], P[-1, 1], ground(*P[-1]) + 1.5]], .022, 6, color=METAL)


def _wire_run(m, pts):
    P = np.asarray(pts)[:, :2]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for t in np.arange(0, s[-1] + .1, 2.5):
        q = (np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1]))
        m.box("metal_dark", [q[0], q[1], ground(*q) + .7], [.07, .07, 1.4], 0, DARKM)
    for h in (.35, .6, .85, 1.1, 1.35):
        m.tube("metal", [[P[0, 0], P[0, 1], ground(*P[0]) + h], [P[-1, 0], P[-1, 1], ground(*P[-1]) + h]], .010, 4, color=WIRE)


def _gate(m, pt, u, r):
    gh = 1.5
    rot = math.degrees(math.atan2(u[1], u[0]))
    col = r.choice(WALLF)
    for s in (-1, 1):
        q = pt + u * (.86 * s)
        m.box("plaster", [q[0], q[1], ground(q[0], q[1]) + .8], [.14, .14, 1.7], rot, col)
    m.box("plaster", [pt[0], pt[1], ground(pt[0], pt[1]) + gh + .28], [1.86, .16, .16], rot, col)
    m.box("stone", [pt[0], pt[1], ground(pt[0], pt[1]) + .06], [GATE_W, .5, .12], rot, "#a9a29a")


def build(cell, m, lod):
    if lod: return                                                  # close-up detail only
    _CELL[0] = cell
    try:
        sf = sf_cache(cell)
        blds = sf.get("building"); cars = sf.get("carriageway")
        box = cell_box(cell)
        for h in _plans(cell):
            r = rng(h["hb"].id, "fence")
            kind = r.choices(("wall", "rail", "wire"), (.42, .36, .22))[0]
            col = r.choice(WALLF); cop = r.choice(STONEF)
            wh = 1.15 + r.uniform(0, .25)
            gt = h["gt"]
            runs = []; cur = []
            for t in np.arange(h["a"], h["b"] + .01, 1.5):
                if gt is not None and abs(t - gt) < 1.0: continue   # gate gap
                d = _best_d(h, t, blds, cars, box)
                if d is None: continue
                if cur and t - cur[-1][0] > 3.2: runs.append(cur); cur = []
                cur.append((t, _dpt(h, t, d)))
            if cur: runs.append(cur)
            for ru in [ru for ru in runs if ru[-1][0] - ru[0][0] > 2.0]:
                pts = [pt for (_, pt) in ru]
                if kind == "wall": _wall_run(m, pts, wh, col, cop)
                elif kind == "rail": _rail_run(m, pts, col)
                else: _wire_run(m, pts)
            if gt is not None and h["dp"] is not None:
                d = _best_d(h, gt, blds, cars, box)
                if d is not None:
                    pt = _dpt(h, gt, d)
                    if not any(RO.in_lane(q[0], q[1], .2)
                               for q in (pt, pt + h["axis"] * .9, pt - h["axis"] * .9)):
                        _gate(m, pt, h["axis"], r)
                        out = pt + h["n"] * .9
                        if RO.in_lane(out[0], out[1], .2): out = pt
                        m.ribbon("paving_slab", [out, pt, h["dp"] + h["n"] * .7], 1.24,
                                 lambda xs, ys: ground(xs, ys) + .09)
        _lawn_path(m, box)
    except Exception as e:
        m.notes.append(f"{cell}: fences: {type(e).__name__}: {e}")


def _lawn_path(m, box):
    """paved walk from the bus stop across the lawn to the playground"""
    pts = [(-1490.0, -2167.5), (-1510.0, -2168.5), (-1540.0, -2167.0), (-1565.0, -2163.0), (-1572.0, -2161.0)]
    ln = LineString(pts)
    sf = sf_cache(_CELL[0])
    for t in np.arange(0, ln.length + .1, 1.0):
        q = ln.interpolate(float(t))
        if not box.contains(q): return
        if _cls(sf, q.x, q.y) in ("building", "carriageway"): return   # pavement at the start is fine: the strip hides under it
    m.ribbon("paving_slab", pts, 1.6, lambda xs, ys: ground(xs, ys) + .09)


def _apron(m, box):
    """paved yard in front of the garage co-op so cars do not stand on the footway"""
    b = D.by_id.get("w484823845")
    if b is None or b.get("cell") != _CELL[0]: return
    for e in b.get("edges") or []:
        if not e.get("road"): continue
        i = e["i"]; ring = b.ring
        p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(e["normal"], float); n = n / np.linalg.norm(n)
        poly = Polygon([p, q, q + n * 4.6, p + n * 4.6]).intersection(box)
        if poly.is_empty: continue
        m.drape("paving_slab", poly, dz=.12, step=2)
        break


def _hoard(cell, m, box):
    """site hoarding around the construction plot at the south edge of the cell"""
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "landuse=construction": continue
        poly = Polygon(a["ring"]).intersection(box)
        if poly.is_empty or poly.area < 40: continue
        bl = poly.boundary
        for ln in (bl.geoms if bl.geom_type == "MultiLineString" else [bl]):
            if ln.geom_type != "LineString" or ln.length < 3: continue
            P = np.asarray(ln.coords)[:, :2]
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            gap = s[-1] * .5                                             # one opening, midway
            for u, v in ((0, gap - 1.5), (gap + 1.5, s[-1])):
                if v - u < 2: continue
                ts = np.arange(u, v + .01, 2.0)
                pts = [np.array([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]) for t in ts]
                m.sweep("metal", [(-.04, -.2), (.04, -.2), (.04, 2.2), (-.04, 2.2), (-.04, -.2)], pts,
                        z=lambda xs, ys: ground(xs, ys), color="#8b9094", caps=False)
            for t in np.arange(0, s[-1], 3.0):
                q = np.array([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
                m.box("metal_dark", [q[0], q[1], ground(q[0], q[1]) + 1.1], [.09, .09, 2.2], 0, DARKM)


def _near_road(g):
    """nearest point on g to a drivable road, with the road tangent there"""
    best = None
    for road in D.in_cell("roads", _CELL[0]):
        if road["kind"] not in ("residential", "service", "trunk", "unclassified"): continue
        ln = LineString(road["pts"])
        q = nearest_points(g, ln)[1]
        d = g.distance(ln)
        if best is None or d < best[0]:
            loc = ln.project(Point(q.x, q.y))
            q0 = ln.interpolate(max(0.0, loc - .6)); q1 = ln.interpolate(min(ln.length, loc + .6))
            best = (d, q, math.degrees(math.atan2(q1.y - q0.y, q1.x - q0.x)))
    return best


_CELL = [""]


def _footway_walk(cell):
    """the paved footway on the lawn side of Витошко лале, as a line to walk benches along"""
    for g in _polys(sf_cache(cell).get("path_paved") or []):
        if g.bounds[0] <= -1560 <= g.bounds[2] and g.bounds[1] <= -2170 <= g.bounds[3]:
            return LineString(list(g.exterior.coords))
    return None


def place(cell):
    """bus stop shelter and sign on the lawn-side footway, benches along it, a bin at
    the stop and at the playground, waste containers by the sheds behind the lawn"""
    _CELL[0] = cell
    sf = sf_cache(cell)
    stop = np.array([-1486.3, -2167.3])
    walk = _footway_walk(cell)
    tan = np.array([math.cos(math.radians(-65.5)), math.sin(math.radians(-65.5))])
    if walk is not None:
        q = nearest_points(Point(stop), walk)[1]
        p = np.asarray([q.x, q.y])
        face = math.degrees(math.atan2(stop[1] - p[1], stop[0] - p[0]))
        yield "furniture/shelter", p[0], p[1], ground(p[0], p[1]) + .13, face, 1.0
        s = p - tan * 2.2
        yield "furniture/bus_sign", s[0], s[1], ground(s[0], s[1]) + .13, face + 90, 1.0
        bs = p + tan * 1.6
        if _cls(sf, bs[0], bs[1]) == "path_paved":
            yield "furniture/bin_steel", bs[0], bs[1], ground(bs[0], bs[1]) + .13, face + 90, 1.0
        ring = LineString(list(walk.coords))
        c = np.asarray(Polygon(walk).centroid.coords)[0]
        car = sf.get("carriageway")
        for f in (.25, .5, .75):
            q = ring.interpolate(f * ring.length)
            b = np.asarray([q.x, q.y])
            inward = c - b
            if np.linalg.norm(inward) < 1e-6: continue
            b = b + inward / np.linalg.norm(inward) * .9
            if _cls(sf, b[0], b[1]) != "path_paved": continue
            rot = 0.0
            if car is not None:
                w = nearest_points(Point(b), car)[1]
                d = np.asarray([w.x - b[0], w.y - b[1]], float)
                if np.linalg.norm(d) > 1e-6: rot = math.degrees(math.atan2(d[1], d[0]))
            yield "furniture/bench_iron", b[0], b[1], ground(b[0], b[1]) + .13, rot, 1.0
    yield "furniture/bin_steel", -1569.5, -2161.5, ground(-1569.5, -2161.5) + .06, 20.0, 1.0
    for bid in ("w313018312", "w313018293", "w535357355"):
        b = D.by_id.get(bid)
        if b is None or b.get("cell") != cell: continue
        g = Polygon(b.ring); c = np.asarray(g.centroid.coords)[0]
        near = _near_road(g)
        if near is None: continue
        d, q, rot = near
        dirv = np.asarray([q.x - c[0], q.y - c[1]], float)
        if np.linalg.norm(dirv) < 1e-6: continue
        dirv /= np.linalg.norm(dirv)
        p = np.asarray([q.x, q.y]) + dirv * 2.6
        if _cls(sf, p[0], p[1]) not in YARDCLS: continue
        yield "furniture/container", p[0], p[1], ground(p[0], p[1]) + .06, rot, 1.0