"""c33_03 (Izgrev, around Жетварка / Ф. Жолио-Кюри / Елемаг): the German embassy
plot gets its street fence (posts + two rails + bars, gate with leaves, the row of
steel bollards at the kerb like cityphotos/r18995247_1.jpg) and a paved walk from
the gate to the entrance; the villa rows get worn dirt paths from every front door
to the pavement, ending in an open garden gate at the fence line."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- small helpers (standalone copy)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
FENCE_H = 1.85           # embassy plot fence
VILLA_GATE_H = 1.4


def _cls(sf, x, y):
    """surface class under a point, None off the mapped areas"""
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _worn(m, cell, pts, w=1.25, dz=.075, mat="soil", color=None):
    """Worn path: ribbon of quads laid on the terrain, clipped to the cell box"""
    if len(pts) < 2: return
    g = LineString(pts).intersection(cell_box(cell))
    if g.is_empty: return
    out = []
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "LineString" and part.length > .5:
            out += [list(part.interpolate(t).coords)[0]
                    for t in np.linspace(0, part.length, max(2, int(part.length / 2) + 1))]
    if len(out) < 2: return
    m.ribbon(mat, out, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _route(door, t, corners, blocks, w):
    """Polyline door -> t whose whole width avoids buildings and roads: straight
    if free, otherwise around a corner of the own front edge."""
    cands = [[door, t]]
    for v, n in corners:
        wp = (v[0] + n[0] * 2.0, v[1] + n[1] * 2.0)
        if math.dist(wp, t) < 60: cands.append([door, wp, t])
    for pts in cands:
        if not LineString(pts).buffer(w / 2 + .15).intersects(blocks): return pts
    return None


def _flat(m, mat, ring, dz, color=None):
    m.polygon(mat, ring, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _bar_fence(m, P, h=FENCE_H, pitch=.3, color="#4a4e52"):
    """Vertical metal bars on concrete posts with two rails, along a polyline"""
    P = np.asarray(P, float)
    for i in range(len(P) - 1):
        p, q = P[i], P[i + 1]
        L = math.dist(p, q)
        if L < .2: continue
        d = (q - p) / L
        ang = math.degrees(math.atan2(d[1], d[0]))
        zm = (ground(p[0], p[1]) + ground(q[0], q[1])) / 2
        for zz in (.18, h - .12):
            m.box("metal_dark", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zm + zz), (L, .05, .07), rot=ang, color=color)
        n = max(1, int(round(L / 2.5)))
        for k in range(n + 1):
            t = p + (q - p) * k / n
            m.box("concrete", (t[0], t[1], ground(t[0], t[1]) + h / 2), (.13, .13, h + .12))
        nb = max(1, int(L / pitch))
        for k in range(1, nb):
            t = p + (q - p) * k / nb
            z0 = ground(t[0], t[1]) + .2
            a = (t[0] - d[0] * .03, t[1] - d[1] * .03)
            b = (t[0] + d[0] * .03, t[1] + d[1] * .03)
            m.quad("metal_dark", (*a, z0), (*b, z0), (*b, z0 + h - .2), (*a, z0 + h - .2), color)
            m.quad("metal_dark", (*b, z0), (*a, z0), (*a, z0 + h - .2), (*b, z0 + h - .2), color)


def _gate(m, c, ang, into, w=2.6, h=1.5, color="#5a5e63"):
    """Two posts across an opening at c (fence direction ang deg) + one leaf swung
    open into the yard side `into` (a 2D direction)."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for u in (-w / 2, w / 2):
        x, y = c[0] + ca * u, c[1] + sa * u
        m.box("concrete", (x, y, ground(x, y) + (h + .15) / 2), (.16, .16, h + .15))
    best = None
    for op in (90, -90, 115, -115, 70, -70):
        a = math.radians(ang + op)
        if math.cos(a) * into[0] + math.sin(a) * into[1] > .3:
            best = a; break
    if best is None: best = math.radians(ang + 90)
    p0 = (c[0] - ca * w / 2, c[1] - sa * w / 2)
    p1 = (p0[0] + math.cos(best) * (w - .2), p0[1] + math.sin(best) * (w - .2))
    zg = ground(*p0)
    for zz in (.5, h - .25):
        m.box("metal_dark", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zg + zz),
              (w - .2, .06, .06), rot=math.degrees(best), color=color)
    for k in range(4):
        t = (k + .5) / 4
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        m.box("metal_dark", (x, y, zg + h / 2), (.05, .05, h - .3), rot=math.degrees(best), color=color)


def _gate_free(c, ang, into, w, blocks):
    """True when the posts and the swung leaf of a gate at c clear all buildings"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for u in (-w / 2, 0, w / 2):
        if blocks.contains(Point(c[0] + ca * u, c[1] + sa * u)): return False
    best = None
    for op in (90, -90, 115, -115, 70, -70):
        a = math.radians(ang + op)
        if math.cos(a) * into[0] + math.sin(a) * into[1] > .3: best = a; break
    if best is None: best = math.radians(ang + 90)
    p0 = (c[0] - ca * w / 2, c[1] - sa * w / 2)
    p1 = (p0[0] + math.cos(best) * (w - .2), p0[1] + math.sin(best) * (w - .2))
    for k in range(5):
        t = k / 4
        if blocks.contains(Point(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)): return False
    return True


def _split_at(run, s0, s1):
    """Polyline (list of (x,y)) without the part between arc lengths s0..s1"""
    ls = LineString(run)
    pieces = []
    for a, b in ((0.0, s0), (s1, ls.length)):
        if b - a < .3: continue
        pieces.append([list(ls.interpolate(t).coords)[0]
                       for t in np.linspace(a, b, max(2, int((b - a) / 2.5) + 1))])
    return pieces


# ---------------------------------------------------------------- the embassy plot
def _embassy(cell, m, sf):
    """Bar fence along the back edge of the pavement (plot|pavement boundary, as in
    cityphotos/r18995247_1.jpg), a gate in front of the entrance and a paved walk
    from the gate to the door."""
    b = D.by_id.get("r18995247")
    if b is None: return
    poly = Polygon(b.ring)
    cb = cell_box(cell).buffer(-.3)
    car = sf.get("carriageway")
    tram = sf.get("tram_bed")
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return
    plot = shapely.union_all([sf[k] for k in ("grass", "yard", "flowerbed")
                              if sf.get(k) is not None and not sf[k].is_empty]).intersection(poly.buffer(30.0))
    runs = []
    fence = plot.boundary.intersection(pav.buffer(.3))
    for part in getattr(fence, "geoms", [fence]):
        if part.is_empty or part.geom_type != "LineString" or part.length < 2: continue
        g = part.intersection(cb)
        for seg in getattr(g, "geoms", [g]):
            if seg.is_empty or seg.geom_type != "LineString" or seg.length < 2: continue
            cs = [list(seg.interpolate(t).coords)[0]
                  for t in np.linspace(0, seg.length, max(2, int(seg.length * 2) + 1))]
            ok = [not ((car is not None and car.contains(Point(c))) or
                       (tram is not None and tram.contains(Point(c))) or
                       R.in_lane(c[0], c[1], .5)) for c in cs]
            run = []
            for c, g2 in zip(cs, ok):
                if g2: run.append(c)
                elif len(run) > 1: runs.append(run); run = []
            if len(run) > 1: runs.append(run)
    # gate: the point of the fence line nearest the middle of the street facade
    e = b.main_edge()
    i = e["i"]
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    fm = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    gate_c, gate_run = None, None
    for run in runs:
        ls = LineString(run)
        c = ls.interpolate(ls.project(Point(*fm)))
        if not cb.contains(Point(c.x, c.y)): continue
        d = math.hypot(c.x - fm[0], c.y - fm[1])
        if gate_c is None or d < gate_run[0]: gate_run = (d, run, c)
    if gate_run is not None: gate_c = (gate_run[2].x, gate_run[2].y)
    for run in runs:
        pieces = [run]
        if gate_c is not None:
            ls = LineString(run)
            s = ls.project(Point(*gate_c))
            if 2.0 < s < ls.length - 2.0 and shapely.distance(ls, Point(*gate_c)) < 1.5:
                pieces = _split_at(run, s - 1.8, s + 1.8)
        for pc in pieces:
            if len(pc) > 1: _bar_fence(m, pc)
    if gate_c is not None:
        ls = LineString(gate_run[1])
        s = ls.project(Point(*gate_c))
        a = ls.interpolate(max(0, s - 1))
        bb = ls.interpolate(min(ls.length, s + 1))
        ang = math.degrees(math.atan2(bb.y - a.y, bb.x - a.x))
        into = (fm[0] - gate_c[0], fm[1] - gate_c[1])
        _gate(m, gate_c, ang, into, w=3.2, h=1.8, color="#6b7075")
        # paved walk from the gate to the entrance, stopping short of the wall
        t = nearest_points(Point(*gate_c), poly.boundary)[1]
        u = (t.x - gate_c[0], t.y - gate_c[1])
        L = math.hypot(*u) or 1.0
        u = (u[0] / L, u[1] / L)
        door = (t.x - u[0] * .8, t.y - u[1] * .8)
        mid = ((gate_c[0] + door[0]) / 2 - u[1] * 1.0, (gate_c[1] + door[1]) / 2 + u[0] * 1.0)
        _worn(m, cell, [gate_c, mid, door], w=2.2, dz=.1, mat="paving")
        _flat(m, "paving", [(gate_c[0] + u[0] * a - u[1] * v, gate_c[1] + u[1] * a + u[0] * v)
                            for a, v in ((-1.5, -2.5), (1.5, -2.5), (1.5, 2.5), (-1.5, 2.5))], .1)


def _embassy_bollards(cell):
    """The row of steel bollards at the kerb in front of the plot (near side only)"""
    b = D.by_id.get("r18995247")
    if b is None: return []
    poly = Polygon(b.ring)
    cb = cell_box(cell)
    sf = surfaces(cell)
    pav, car = sf.get("pavement"), sf.get("carriageway")
    if pav is None or car is None: return []
    out = []
    curb = pav.boundary.intersection(car.buffer(.3))
    for part in getattr(curb, "geoms", [curb]):
        if part.is_empty or part.geom_type != "LineString" or part.length < 3: continue
        ls = part
        mid = ls.interpolate(ls.length / 2)
        if poly.distance(Point(mid.x, mid.y)) > 40 or not cb.contains(Point(mid.x, mid.y)): continue
        d = np.array((poly.centroid.x - mid.x, poly.centroid.y - mid.y))
        d = d / (np.hypot(*d) or 1)
        if _cls(sf, mid.x + d[0] * 2.5, mid.y + d[1] * 2.5) not in ("grass", "yard", "flowerbed"): continue
        for t in np.linspace(1.0, ls.length - 1.0, max(2, int(ls.length / 1.7))):
            c = ls.interpolate(t)
            x, y = c.x + d[0] * .5, c.y + d[1] * .5
            if not cb.contains(Point(x, y)) or R.in_lane(x, y, -.2): continue
            out.append((x, y))
    return out


# ---------------------------------------------------------------- villa rows
def _house_paths(cell, m, sf, width=1.25):
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    tgt = [g for g in (pav, pp) if g is not None and not g.is_empty]
    if not tgt: return
    tgt = shapely.union_all(tgt)
    blocks = shapely.union_all([sf[k] for k in ("building", "carriageway", "tram_bed")
                                if sf.get(k) is not None and not sf[k].is_empty])
    yards = sf.get("yard")
    yparts = [g for g in getattr(yards, "geoms", [yards]) if g.geom_type == "Polygon"] if yards is not None else []
    from ks.build import arch_of
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "house": continue
        own = Polygon(b.ring)
        e = b.main_edge()
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        fm = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e.get("normal") or (0.0, -1.0)
        door = (fm[0] + n[0] * .5, fm[1] + n[1] * .5)
        t = nearest_points(Point(*door), tgt)[1]
        t = (t.x, t.y)
        L = math.hypot(t[0] - door[0], t[1] - door[1])
        if not 3.0 < L < 42.0: continue
        r = rng(b.id, "path")
        pts = _route(door, t, [(p, n), (q, n)], blocks.difference(own), width)
        if pts is None: continue
        line = LineString(pts)
        cands = []
        for y in yparts:
            if y.distance(own) > 2.0 or y.distance(Point(*door)) > 22: continue
            hit = line.intersection(y.boundary)
            for h2 in getattr(hit, "geoms", [hit]):
                if h2.is_empty: continue
                c = (h2.centroid.x, h2.centroid.y)
                dc = line.project(Point(*c))
                if not 3.0 < dc < line.length - .5: continue
                if blocks.contains(Point(*c)) or R.in_lane(*c, .5): continue
                cands.append((dc, c))
        u = ((t[0] - door[0]) / L, (t[1] - door[1]) / L)
        gate = None
        for dc, c in sorted(cands):
            ang = math.degrees(math.atan2(u[1], u[0])) + 90.0
            if _gate_free(c, ang, (-u[0], -u[1]), 2.4, blocks): gate = (dc, c); break
        _worn(m, cell, pts, width, color="#cfc4ad" if r.random() < .5 else None)
        if gate:
            c = gate[1]
            ang = math.degrees(math.atan2(u[1], u[0])) + 90.0
            _gate(m, c, ang, (-u[0], -u[1]), w=2.4, h=VILLA_GATE_H)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            _flat(m, "gravel", [(c[0] + ca * a - sa * v, c[1] + sa * a + ca * v)
                                for a, v in ((-1.7, -1.2), (1.7, -1.2), (1.7, 1.2), (-1.7, 1.2))], .07)


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    _embassy(cell, m, sf)
    _house_paths(cell, m, sf)


def place(cell):
    sf = surfaces(cell)
    got = set()
    for x, y in _embassy_bollards(cell):
        k = (round(x, 1), round(y, 1))
        if k in got: continue
        got.add(k)
        if not R.in_lane(x, y, .3):
            yield "furniture/bollard", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), 0.0, 1.0