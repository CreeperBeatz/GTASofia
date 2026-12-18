"""c20_13 - courtyards between the Tsar Asen / Skobelev / Buzludzha blocks.

What the shared modules leave empty: the worn dirt lines residents actually walk
between the building doors and the middle of each yard, bare earth where everyone
steps out, a clothes line or two and a bench in the bigger yards. The mapped gate
points sit on the building line 30-150 m from the yard surface (the walk goes
through a passage), so the lines are anchored on the nearest facade point instead.
Nothing here stands in a traffic lane or inside a building; heights from ground()."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_DZ = .02                                   # unpaved path, as ground/paths.py
POLE_H = 2.2
LINE_REACH = 55.0                               # a facade further than this is not "the door"
FABRIC = ("#d8d4c8", "#c9c2b0", "#b9c2c6")      # sun-washed sheets, never white


def _parts(g):
    return list(getattr(g, "geoms", [g])) if g is not None else []


def _facades(cell, c):
    """Closest point on each building ring to c, nearest first: the yard's doors."""
    out = []
    for b in D.in_cell("buildings", cell):
        try:
            poly = Polygon(b["ring"])
            if not poly.is_valid: poly = poly.buffer(0)
        except Exception:
            continue
        d = poly.exterior.distance(c)
        if d < LINE_REACH:
            out.append((d, poly.exterior.interpolate(poly.exterior.project(c))))
    out.sort(key=lambda t: t[0])
    return out


def build(cell, m, lod):
    if lod: return                                       # lod 1: nothing, the yards read fine from far
    sf = surfaces(cell)
    cb = cell_box(cell)
    r = rng(cell, "yards")

    for g in _parts(sf.get("yard")):
        if g is None or g.area < 110: continue
        g = g.intersection(cb)
        if g.is_empty or g.area < 90: continue
        c = g.representative_point()
        fac = _facades(cell, c)
        if not fac: continue
        # ---- worn desire lines: door -> yard heart, trampled flat
        for d, q in fac[:3]:
            strip = LineString([q, (c.x, c.y)]).buffer(.6, cap_style=2).intersection(g)
            if not strip.is_empty and strip.area > 2:
                m.drape("soil", strip, SOIL_DZ, 2, "#c8bfa8")
            # ---- bare earth where everyone steps out of the door
            if d < 32 and r.random() < .6:
                patch = q.buffer(1.05).intersection(g)
                if not patch.is_empty and patch.area > 1:
                    m.drape("soil", patch, SOIL_DZ + .005, 2, "#c2b8a0")
        # ---- one clothes line in the middle of the bigger yards
        if g.area > 340 and r.random() < .8:
            inner = g.buffer(-6)
            if inner.is_empty: continue
            q = inner.representative_point()
            ang = r.uniform(0, math.pi)
            dx, dy = math.cos(ang) * 3.4, math.sin(ang) * 3.4
            p0, p1 = (q.x - dx, q.y - dy), (q.x + dx, q.y + dy)
            if not g.buffer(-1.5).covers(Point(*p0)) or not g.buffer(-1.5).covers(Point(*p1)): continue
            z0, z1 = ground(*p0), ground(*p1)
            for (px, py), pz in ((p0, z0), (p1, z1)):
                m.tube("metal_dark", [(px, py, pz), (px, py, pz + POLE_H)], .035, 5, "#565a5e")
            m.tube("metal_dark", [(p0[0], p0[1], z0 + POLE_H), (p1[0], p1[1], z1 + POLE_H)], .008, 4, "#8a8f94")
            if r.random() < .6:                         # a sheet or two still hanging
                for t in (r.uniform(.25, .45), r.uniform(.6, .8)):
                    x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
                    z = z0 + (z1 - z0) * t + POLE_H - .05
                    w = r.uniform(.45, .65); h = r.uniform(.55, .85)
                    col = r.choice(FABRIC)
                    ca, sa = -dy / 6.8, dx / 6.8
                    A, B = (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z)
                    C, Dd = (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h)
                    m.tri("fabric", [A, B, C, A, C, Dd, C, B, A, Dd, C, A], None, col)   # double-sided


def place(cell):
    """a bench by a door, a table deeper in the yard - never in a lane or a building"""
    sf = surfaces(cell)
    r = rng(cell, "place")
    for g in _parts(sf.get("yard")):
        if g is None or g.area < 150: continue
        g = g.intersection(cell_box(cell))
        if g.is_empty: continue
        c = g.representative_point()
        fac = _facades(cell, c)
        if not fac: continue
        d, q = fac[0]
        n = math.hypot(c.x - q.x, c.y - q.y) or 1.0
        ux, uy = (c.x - q.x) / n, (c.y - q.y) / n
        bx, by = q.x + ux * 2.2, q.y + uy * 2.2
        if g.buffer(-.8).contains(Point(bx, by)) and not R.in_lane(bx, by, .4):
            z = ground(bx, by) + .06
            rot = math.degrees(math.atan2(q.y - by, q.x - bx))   # face the door
            yield "furniture/bench_iron", bx, by, z, rot, 1.0
        # a table deeper in, only in a yard long enough to keep it apart from the bench
        if n > 12 and g.area > 420:
            x, y = q.x + ux * min(8.0, n * .6), q.y + uy * min(8.0, n * .6)
            if math.hypot(x - bx, y - by) > 3.5 and g.buffer(-.8).contains(Point(x, y)) and not R.in_lane(x, y, .4):
                yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0