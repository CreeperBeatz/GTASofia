"""c33_02 (Izgrev, Акад. Илия Петров / Тинтява / Самоков): the villa and garage
rows get worn dirt paths from every front door to the pavement, ending in an open
garden gate at the fence line; the garages get gravel aprons in front of their
doors; the office slab's empty forecourt on Тинтява gets benches between the
mapped trees and bike racks by the entrances."""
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


# ---------------------------------------------------------------- villa rows and garages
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
        if arch_of(b) not in ("house", "retail"): continue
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


def _garage_aprons(cell, m, sf):
    """Gravel apron in front of every garage door + a worn path from it to the pavement"""
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    tgt = [g for g in (pav, pp) if g is not None and not g.is_empty]
    if not tgt: return
    tgt = shapely.union_all(tgt)
    blocks = shapely.union_all([sf[k] for k in ("building", "carriageway", "tram_bed")
                                if sf.get(k) is not None and not sf[k].is_empty])
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("garages", "garage"): continue
        own = Polygon(b.ring)
        e = b.main_edge()
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        n = e.get("normal") or (0.0, -1.0)
        L = math.dist(p, q)
        if L < 2.0: continue
        a = (p[0] + n[0] * 3.5, p[1] + n[1] * 3.5)
        bq = (q[0] + n[0] * 3.5, q[1] + n[1] * 3.5)
        _flat(m, "gravel", [p, q, bq, a], .07, color="#d8d2c6")
        fm = ((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2)
        t = nearest_points(Point(*fm), tgt)[1]
        t = (t.x, t.y)
        if math.dist(fm, t) < 1.5: continue
        pts = _route(fm, t, [(p, n), (q, n)], blocks.difference(own), 1.2)
        if pts is None: continue
        _worn(m, cell, pts, 1.2, color="#c9beaa")


# ---------------------------------------------------------------- office forecourt
def _forecourt(cell):
    """Benches between the mapped trees on the Тинтява pavement in front of the
    office slab, bike racks by the two entrances. Only on pavement, out of the lane."""
    b = D.by_id.get("w65154119")
    if b is None: return
    poly = Polygon(b.ring)
    e = [e for e in b.edges if e.get("road") and e["party"] < .5]
    if not e: return
    e = min(e, key=lambda e: e["road_dist"])
    i = e["i"]
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    n = e["normal"]
    out = []
    # benches along the facade, in the gaps between the mapped trees
    trees = [(t["x"], t["y"]) for t in D.points.get("tree", []) if t["cell"] == cell]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    for s in (0.18, 0.38, 0.62, 0.82):
        c = (p[0] + u[0] * L * s + n[0] * 3.0, p[1] + u[1] * L * s + n[1] * 3.0)
        if _cls(surfaces(cell), *c) != "pavement": continue
        if any(math.dist(c, t) < 2.2 for t in trees): continue
        if R.in_lane(*c, .25): continue
        rot = math.degrees(math.atan2(n[1], n[0]))         # the sitter looks at the street
        out.append(("furniture/bench_iron", c[0], c[1], rot))
    for s in (0.30, 0.70):
        c = (p[0] + u[0] * L * s + n[0] * 2.2, p[1] + u[1] * L * s + n[1] * 2.2)
        if _cls(surfaces(cell), *c) != "pavement": continue
        if any(math.dist(c, t) < 1.6 for t in trees): continue
        if R.in_lane(*c, .25): continue
        out.append(("furniture/bike_rack", c[0], c[1], math.degrees(math.atan2(u[1], u[0])) - 90.0))
    return out


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    _house_paths(cell, m, sf)
    _garage_aprons(cell, m, sf)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in _forecourt(cell):
        yield name, x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), rot, 1.0