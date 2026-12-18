"""Courtyard and street-level detail for cell c-4_08 (Ovcha Kupel South, villa quarter).

The ground modules already lay yards, grass and the garden fences along the
pavement side of the house plots (ground/barriers.py), and props/vehicles
parks cars at the kerbs and in the driveways.  What is missing at eye level is
everything between the fence and the front door: this module adds

  * a gate (posts + leaf) in the garden fence at the plot's front edge,
  * a concrete apron at the gate and a worn soil path from gate to front door,
  * a concrete apron in front of the garage row,
  * clothes lines between house and shed in some yards,
  * one transformer hut tucked beside the garages,
  * benches and bins on the pavement via place().

Sizes are in metres; everything takes its z from ground(x, y).
Deterministic: rng(cell, ...) only.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces
from ks.build import arch_of
from ks import roads as R

# ---------------------------------------------------------------- constants
GATE_W = 3.0             # gate opening (matches barriers.GATE_W)
POST = 0.14              # gate post section
GATE_H = 1.55            # gate leaf height
PATH_W = 1.1             # worn path width
APRON_Z = 0.10           # concrete pads: above yard (0.06), below pavement (0.13)
PATH_Z = 0.09
CONCRETE = "#a9a59b"
SOIL = "#b4a894"
WOOD = ("#8b765e", "#98826a", "#7d6b52")
METAL = "#7d8388"
METAL_D = "#666c72"
CLOTH = ("#c9c3b4", "#a8b0b8", "#b5908f", "#9aa892", "#d0c8b8")


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    return [q for q in getattr(g, "geoms", []) if not q.is_empty]


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _box(m, mat, x, y, zb, h, s, color=None, rot=0.0):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), rot=rot, color=color, bottom=False)


def _cell_roads(cell):
    cb = box(*D.cells[cell]["bounds"])
    out = []
    for r in D.roads:
        ls = LineString([p[:2] for p in r["pts"]])
        if ls.intersects(cb): out.append(ls)
    return out


def _front_point(poly, roads):
    """Point on the building outline nearest to the nearest road (door proxy)."""
    best, bd = None, 1e9
    ext = poly.exterior
    for ls in roads:
        rp = ls.interpolate(ls.project(poly.centroid))
        p = ext.interpolate(ext.project(rp))
        d = math.dist((p.x, p.y), (rp.x, rp.y))
        if d < bd: bd, best = d, (p.x, p.y)
    return best


def _fence_segs(y, pb):
    """Yard boundary pieces that touch the pavement buffer (where fences stand)."""
    segs = []
    bds = y.boundary
    for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
        if bl.geom_type != "LineString": continue
        cs = list(bl.coords)
        for p, q in zip(cs[:-1], cs[1:]):
            if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
    return segs


def _gate_at(y, segs, cx, cy):
    """Closest point of the fence to the house centre, with tangent and inward normal."""
    best = None
    for p, q in segs:
        ls = LineString([p, q])
        d = ls.distance(Point(cx, cy))
        if best is None or d < best[0]:
            t = ls.interpolate(ls.project(Point(cx, cy)))
            best = (d, (t.x, t.y), ls)
    if best is None: return None
    _, g, ls = best
    p, q = ls.coords[0], ls.coords[-1]
    L = math.dist(p, q) or 1.0
    t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (cx - g[0], cy - g[1])
    L2 = math.hypot(*n) or 1.0
    n = (n[0] / L2, n[1] / L2)
    return g, t, n


def _clothes(m, a, b, r):
    """Two poles, one wire, two cloths between wall point a and yard point b."""
    for (x, y) in (a, b):
        _box(m, "wood", x, y, ground(x, y) - 0.05, 1.75, 0.07, r.choice(WOOD))
    za, zb = ground(*a) + 1.7, ground(*b) + 1.7
    _ds(m, "metal", (a[0], a[1], za), (b[0], b[1], zb),
        (b[0], b[1], zb - 0.02), (a[0], a[1], za - 0.02), "#8a8a86")
    for k in (0.35, 0.62):
        if r.random() < 0.75:
            x = a[0] + (b[0] - a[0]) * k; y = a[1] + (b[1] - a[1]) * k
            z = za + (zb - za) * k
            w = 0.55; h = r.uniform(0.6, 0.9)
            dx, dy = (b[0] - a[0]), (b[1] - a[1])
            L = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / L * w / 2, dx / L * w / 2
            col = r.choice(CLOTH)
            _ds(m, "fabric", (x - nx, y - ny, z), (x + nx, y + ny, z),
                (x + nx, y + ny, z - h), (x - nx, y - ny, z - h), col)


def _garage_aprons(m, cell, roads):
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") not in ("garage", "garages"): continue
        poly = Polygon(b.ring)
        ext = poly.exterior
        cs = list(ext.coords)
        for p, q in zip(cs[:-1], cs[1:]):
            ls = LineString([p, q])
            if ls.length < 2.7: continue
            mid = ls.interpolate(0.5, normalized=True)
            if min(ls.distance(r) for r in roads) > 9.0: continue
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            ux, uy = dx / L, dy / L
            nx, ny = -uy, ux                       # outward: away from centroid
            c = poly.centroid
            if (mid.x - c.x) * nx + (mid.y - c.y) * ny < 0: nx, ny = -nx, -ny
            a = (mid.x - ux * (L / 2 - 0.1), mid.y - uy * (L / 2 - 0.1))
            bq = (mid.x + ux * (L / 2 - 0.1), mid.y + uy * (L / 2 - 0.1))
            pad = Polygon([a, bq, (bq[0] + nx * 2.2, bq[1] + ny * 2.2), (a[0] + nx * 2.2, a[1] + ny * 2.2)])
            m.drape("concrete", pad, APRON_Z, 3.0, CONCRETE)


def _transformer(m, cell, roads, buildings):
    """One small metal hut beside the garages, on free ground."""
    r = rng(cell, "transformer")
    g = [b for b in buildings if (b.get("kind") or "") in ("garage", "garages")]
    if not g: return
    c = g[0]["ring"]
    cx = sum(p[0] for p in c) / len(c); cy = sum(p[1] for p in c) / len(c)
    for k in range(24):
        ang = r.uniform(0, 2 * math.pi)
        d = r.uniform(4.0, 8.0)
        x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d
        if R.in_lane(x, y, 1.0): continue
        p = Point(x, y)
        if any(Polygon(b["ring"]).buffer(0.8).contains(p) for b in buildings): continue
        zb = ground(x, y)
        m.box("metal_dark", (x, y, zb + 0.95), (1.3, 0.9, 1.9), rot=math.degrees(ang), color="#6f7570")
        m.box("metal", (x, y, zb + 1.95), (1.4, 1.0, 0.1), rot=math.degrees(ang), color="#8a8f8b", bottom=False)
        return


def build(cell, m, lod):
    if lod: return                                  # far cells stay plain
    r = rng(cell, "yard")
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None: return
    roads = _cell_roads(cell)
    buildings = D.in_cell("buildings", cell)
    pb = pav.buffer(0.9) if pav is not None else None
    houses = [b for b in buildings if arch_of(b) == "house"]
    yps = [y for y in _polys(yards) if y.geom_type == "Polygon" and y.area >= 60]
    taken = []                                              # gate points already used
    for b in houses:
        poly = Polygon(b.ring)
        cand = [y for y in yps if poly.distance(y) < 6]
        if not cand: continue
        y = min(cand, key=lambda y: poly.distance(y))
        # fence runs only: the yard border along the house wall is not a fence
        segs = [s for s in _fence_segs(y, pb) if LineString(s).distance(poly) > 1.0] if pb is not None else []
        if not segs: continue
        door = _front_point(poly, roads)
        if door is None: continue
        # the gate goes in the fence run nearest the front door, and only if the
        # front yard is really that deep (shared grass yards get no gate)
        gate = _gate_at(y, segs, door[0], door[1])
        if gate is None: continue
        g, t, n = gate
        if math.dist(g, door) > 18: continue
        if any(math.dist(g, q) < 4 for q in taken): continue
        # never stand the gate in a neighbour's wall
        pts = [g, (g[0] + t[0] * 1.7, g[1] + t[1] * 1.7), (g[0] - t[0] * 1.7, g[1] - t[1] * 1.7)]
        if any(Polygon(b["ring"]).buffer(-0.25).contains(Point(x, y)) for b in buildings for x, y in pts): continue
        taken.append(g)
        ang = math.degrees(math.atan2(t[1], t[0]))
        zb = ground(*g)
        # concrete apron at the gate, inside the fence
        pa = (g[0] - t[0] * GATE_W / 2, g[1] - t[1] * GATE_W / 2)
        pbq = (g[0] + t[0] * GATE_W / 2, g[1] + t[1] * GATE_W / 2)
        pad = Polygon([pa, pbq, (pbq[0] + n[0] * 2.0, pbq[1] + n[1] * 2.0),
                       (pa[0] + n[0] * 2.0, pa[1] + n[1] * 2.0)])
        m.drape("concrete", pad.intersection(y).difference(poly), APRON_Z, 3.0, CONCRETE)
        # gate posts and leaf
        for u in (-GATE_W / 2 - 0.1, GATE_W / 2 + 0.1):
            x, y2 = g[0] + t[0] * u, g[1] + t[1] * u
            _box(m, "concrete", x, y2, ground(x, y2) - 0.1, 1.75, POST, "#b5b1a8", rot=ang)
        a = (g[0] - t[0] * GATE_W / 2 + n[0] * 0.08, g[1] - t[1] * GATE_W / 2 + n[1] * 0.08)
        bq = (g[0] + t[0] * GATE_W / 2 + n[0] * 0.08, g[1] + t[1] * GATE_W / 2 + n[1] * 0.08)
        if r.random() < 0.55:
            col = r.choice(WOOD)
            _ds(m, "wood", (a[0], a[1], zb + 0.05), (bq[0], bq[1], zb + 0.05),
                (bq[0], bq[1], zb + GATE_H), (a[0], a[1], zb + GATE_H), col)
            _ds(m, "wood", (a[0], a[1], zb + GATE_H * 0.5), (bq[0], bq[1], zb + GATE_H * 0.5),
                (bq[0], bq[1], zb + GATE_H * 0.5 + 0.09), (a[0], a[1], zb + GATE_H * 0.5 + 0.09), "#6f5f4c")
        else:
            col = METAL if r.random() < 0.5 else METAL_D
            _ds(m, "metal", (a[0], a[1], zb + GATE_H - 0.05), (bq[0], bq[1], zb + GATE_H - 0.05),
                (bq[0], bq[1], zb + GATE_H), (a[0], a[1], zb + GATE_H), col)
            for k in range(1, 9):
                u = -GATE_W / 2 + GATE_W * k / 9 + n[0] * 0.0
                x, y2 = g[0] + t[0] * u + n[0] * 0.08, g[1] + t[1] * u + n[1] * 0.08
                _ds(m, "metal", (x - 0.02, y2 - 0.02, zb + 0.1), (x + 0.02, y2 + 0.02, zb + 0.1),
                    (x + 0.02, y2 + 0.02, zb + GATE_H - 0.05), (x - 0.02, y2 - 0.02, zb + GATE_H - 0.05), col)
        # worn path gate -> front door
        if door:
            line = LineString([g, door]).buffer(PATH_W / 2).intersection(y.buffer(0.6)).difference(poly.buffer(0.05))
            if not line.is_empty and line.area > 1:
                m.drape("gravel", line, PATH_Z, 2.0, SOIL)
            # small pad in front of the door, towards the gate, never into the wall
            od = (g[0] - door[0], g[1] - door[1])
            Lo = math.hypot(*od) or 1.0
            ox, oy = od[0] / Lo, od[1] / Lo
            dp = Polygon([(door[0] - t[0] * 1.0, door[1] - t[1] * 1.0),
                          (door[0] + t[0] * 1.0, door[1] + t[1] * 1.0),
                          (door[0] + t[0] * 1.0 + ox * 1.4, door[1] + t[1] * 1.0 + oy * 1.4),
                          (door[0] - t[0] * 1.0 + ox * 1.4, door[1] - t[1] * 1.0 + oy * 1.4)])
            m.drape("concrete", dp.intersection(y).difference(poly), APRON_Z, 2.0, "#b0aca2")
            # clothes line: two poles out in the open yard, never near the facade
            if r.random() < 0.40:
                p1 = (g[0] + n[0] * r.uniform(4.0, 6.0) + t[0] * r.uniform(-2, 2),
                      g[1] + n[1] * r.uniform(4.0, 6.0) + t[1] * r.uniform(-2, 2))
                p2 = (p1[0] + t[0] * r.uniform(2.5, 4.0), p1[1] + t[1] * r.uniform(2.5, 4.0))
                if (y.contains(Point(p1)) and y.contains(Point(p2))
                        and poly.buffer(2.5).distance(Point(p1)) > 0.05
                        and poly.buffer(2.5).distance(Point(p2)) > 0.05):
                    _clothes(m, p1, p2, r)
    _garage_aprons(m, cell, roads)
    _transformer(m, cell, roads, buildings)


def _pavement_spot(pav, xy):
    """A point safely inside the pavement piece nearest to xy."""
    if pav is None: return None
    p = Point(xy)
    ps = [q for q in _polys(pav) if q.distance(p) < 25 and q.area > 60]
    if not ps: return None
    poly = min(ps, key=lambda q: q.distance(p))
    q = poly.buffer(-0.9)
    if q.is_empty: return None
    rp = q.representative_point() if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area).representative_point()
    return (rp.x, rp.y)


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    pav = sf.get("pavement")
    roads = _cell_roads(cell)
    for xy, kind in (((-2536.5, 70.0), "bench"), ((-2444.0, 118.0), "bench"),
                     ((-2527.0, 44.0), "bin"), ((-2436.0, 60.0), "bin")):
        q = _pavement_spot(pav, xy)
        if q is None: continue
        x, y = q
        if R.in_lane(x, y, 0.4):
            p = R.push_out(x, y, 0.6)
            if p is None or math.dist(p, (x, y)) > 4: continue
            x, y = p
        # face the nearest road
        ang = 0.0
        bd = 1e9
        for ls in roads:
            rp = ls.interpolate(ls.project(Point(x, y)))
            d = math.dist((x, y), (rp.x, rp.y))
            if d < bd:
                bd = d
                ang = math.degrees(math.atan2(rp.y - y, rp.x - x)) + 90
        yield ("furniture/" + kind, x, y, ground(x, y) + 0.13, ang, 1.0)