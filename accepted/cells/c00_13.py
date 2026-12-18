"""c00_13: Ovcha kupel North-East, Lilache / Ledentse streets.

Small-holdout quarter: houses with garden fences (barriers module builds those
from the yard data), and among them garages, sheds and two little warehouses.
This module adds what the data does not have: gravel aprons in front of the
garage and warehouse doors, a few clothes lines in the gardens, and the bench
and bin the bus stop on 747-ma street needs.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CLOTH = ["#d8d2c2", "#b9c3c6", "#c9b8a4", "#8fa0ac", "#cfc4ad", "#a4b0a0"]
WOOD = "#8b765e"; WIRE = "#5f6365"


def _polys(g):
    if g is None or g.is_empty: return []
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _t_road(mid, n, car, tmax=13.0):
    if car is None: return None
    for t in np.arange(0.6, tmax, 0.25):
        if car.contains(Point(mid[0] + n[0] * t, mid[1] + n[1] * t)): return float(t)
    return None


def _aprons(cell, m, lod):
    """Gravel aprons along the road-side edges of the non-house buildings."""
    S = surfaces(cell)
    car, pav = S.get("carriageway"), S.get("pavement")
    if car is not None: shapely.prepare(car)
    box = cell_box(cell)
    allb = [(b, Polygon(b.ring)) for b in D.in_cell("buildings", cell)]
    for b, poly_b in allb:
        if b.kind in ("house", "apartments"): continue
        tmax = 19.0 if b.kind in ("garages", "garage", "yes", "shed") else 9.5   # garage rows sit back on the lawn
        for e in b.edges:
            if not e.get("road") or e["party"] > 0.5 or e["len"] < 4.0: continue
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]; mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            t = _t_road(mid, (nx, ny), car, tmax)
            if not t or not (2.0 <= t <= tmax): continue
            dep = min(3.4, t - 0.8)
            ap = Polygon([p, q, (q[0] + nx * dep, q[1] + ny * dep), (p[0] + nx * dep, p[1] + ny * dep)]).intersection(box)
            cut = None
            for g in (car, pav):
                if g is None: continue
                cut = g.buffer(0.15) if cut is None else cut.union(g.buffer(0.15))
            for o, ob in allb:
                if ob is not poly_b and ob.distance(Point(mid)) < dep + 2: cut = ob.union(cut) if cut else ob
            ap = ap.difference(cut) if cut else ap
            if ap.area > 4: m.drape("gravel", ap, 0.09, step=2.0)


def _clothesline(m, x, y, ang, lod, r):
    """Two posts, one wire, a few pieces of laundry."""
    ca, sa = math.cos(ang), math.sin(ang)
    zb = ground(x, y)
    h = r.uniform(1.9, 2.2); half = 1.9
    ends = []
    for s in (-1, 1):
        px, py = x + s * half * ca, y + s * half * sa
        ends.append((px, py))
        if not lod: m.box("wood", (px, py, ground(px, py) + h / 2 - 0.1), (0.07, 0.07, h), rot=math.degrees(ang), color=WOOD)
    if lod: return
    m.tube("metal", [(ends[0][0], ends[0][1], zb + h), (ends[1][0], ends[1][1], zb + h)], 0.008, 4, color=WIRE)
    n = r.randint(2, 4)
    for k in range(n):
        u = (k + 0.5) / n + r.uniform(-0.08, 0.08)
        cx, cy = ends[0][0] + (ends[1][0] - ends[0][0]) * u, ends[0][1] + (ends[1][1] - ends[0][1]) * u
        w = r.uniform(0.8, 1.3); drop = r.uniform(0.6, 1.0)
        px, py = -sa * w / 2, ca * w / 2
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - px, cy - py, zb + h), (cx + px, cy + py, zb + h),
               (cx + px, cy + py, zb + h - drop), (cx - px, cy - py, zb + h - drop), col)


def _gardens(cell, m, lod):
    """A few clothes lines in the gardens near the front edges."""
    S = surfaces(cell)
    yard = S.get("yard")
    if yard is None: return
    shapely.prepare(yard)
    houses = [b for b in D.in_cell("buildings", cell) if b.kind == "house"]
    r = rng(cell, "garden")
    picks = r.sample(houses, min(5, len(houses))) if houses else []
    for b in picks:
        fr = [e for e in b.edges if e.get("road") and e["party"] < 0.5 and e["len"] >= 4]
        if not fr: continue
        e = fr[0]; p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        g = yard.intersection(Polygon(b.ring).buffer(10.0))
        if g.is_empty or g.area < 25: continue
        c = g.centroid
        if not g.contains(c): c = g.representative_point()
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        if lod == 0: _clothesline(m, c.x, c.y, ang, lod, rng(b.id, "laundry"))


def build(cell, m, lod):
    if lod >= 2: return
    _aprons(cell, m, lod)
    if lod == 0: _gardens(cell, m, lod)


def place(cell):
    """Bench and steel bin at the bus stop on 747-ma (ref 2032, shelter already there)."""
    pav = surfaces(cell).get("pavement")
    if pav is not None: shapely.prepare(pav)
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell or not (-1800 <= p["x"] <= -1600 and 1000 <= p["y"] <= 1200): continue
        if (p.get("tags") or {}).get("shelter") != "yes": continue
        for n, dx, dy, rot in (("furniture/bench_iron", -1.6, 0.9, 118.0), ("furniture/bin_steel", 1.8, -0.8, 0.0)):
            x, y = p["x"] + dx, p["y"] + dy
            z = ground(x, y) + (0.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)
            yield n, x, y, z, rot, 1.0