"""c20_12 - the courtyards behind the Vitosha / Shandor Petefi / Buzludzha blocks.

What the shared modules leave empty: the worn desire lines residents walk from the
mapped gates to the yard hearts (the terrain mottle is random, these lines are not),
the bare earth where everyone steps out, a clothes line or two in the bigger yards,
and the benches the map has no points for. Nothing here stands in a traffic lane
or inside a building; all heights are ground(x, y) + dz and the overlays clear the
terrain yard patches (max dz .06) by >= 2 cm."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c20_12"
SOIL_DZ = .085                 # worn path over the yard patches (grass_dry .06 + 2.5 cm)
GATE_DZ = .09                  # the bare step-out patch, one shade higher
LINE_TINT = "#a6bdd2"          # same cool tint family as terrain's soil, so the line
GATE_TINT = "#98b0c6"          # reads as the same dusty earth, not a black ribbon
POLE_H = 2.2                   # clothes-line posts
GATE_KINDS = ("gate", "lift_gate")


def _parts(g):
    return list(getattr(g, "geoms", [g])) if g is not None and not g.is_empty else []


def _footprints(cell):
    """building footprints inside the cell: the mapped yard can overlap them by a few cm"""
    cb = cell_box(cell)
    out = []
    for b in D.buildings:
        c = b.center or shapely.Polygon(b.ring).centroid.coords[0]
        if cb.contains(Point(c[0], c[1])):
            out.append(shapely.Polygon(b.ring, b.holes or []))
    return shapely.union_all(out) if out else None


def _anchors(cell):
    """mapped courtyard gates, de-duplicated (the data has pairs 30 cm apart)"""
    out = []
    for kind in GATE_KINDS:
        for p in D.points.get(kind, []):
            if p.get("cell") != cell: continue
            q = (p["x"], p["y"])
            if not any(math.dist(q, o) < 2.5 for o in out): out.append(q)
    return out


def build(cell, m, lod):
    if cell != CELL: return
    if lod: return                                    # lod 1: the yards read fine from far
    sf = surfaces(cell)
    cb = cell_box(cell)
    fp = _footprints(cell)
    anchors = _anchors(cell)
    r = rng(cell, "yards")

    for g in _parts(sf.get("yard")):
        g = g.intersection(cb)
        if fp is not None: g = g.difference(fp)
        if g.is_empty or g.area < 90: continue
        c = g.representative_point()
        near = [p for p in anchors if g.buffer(9).contains(Point(*p))]
        # ---- worn desire lines: gate -> yard heart, trampled flat
        if near:
            lines = [LineString([p, (c.x, c.y)]) for p in near]
            net = shapely.union_all([ln.buffer(.62, cap_style=2) for ln in lines]).intersection(g.buffer(-.4))
            if not net.is_empty and net.area > 2:
                m.drape("soil", net, SOIL_DZ, 2, LINE_TINT)
            # ---- bare earth where everyone steps out of the gate
            for p in near:
                d = Point(*p).buffer(1.15).intersection(g)
                if not d.is_empty and d.area > 1:
                    m.drape("soil", d, GATE_DZ, 2, GATE_TINT)
        # ---- a clothes line or two in the middle of the bigger yards
        if g.area > 380 and r.random() < .8:
            inner = g.buffer(-7)
            if inner.is_empty: continue
            q = inner.representative_point()
            ang = r.uniform(0, math.pi)
            for k in range(2 if r.random() < .5 else 1):
                a = ang + k * .35
                dx, dy = math.cos(a) * 3.6, math.sin(a) * 3.6
                p0, p1 = (q.x - dx, q.y - dy), (q.x + dx, q.y + dy)
                z0, z1 = ground(*p0), ground(*p1)
                for (px, py), pz in ((p0, z0), (p1, z1)):
                    m.tube("metal_dark", [(px, py, pz), (px, py, pz + POLE_H)], .035, 5, "#565a5e")
                m.tube("metal_dark", [(p0[0], p0[1], z0 + POLE_H), (p1[0], p1[1], z1 + POLE_H)], .008, 4, "#8a8f94")
                if r.random() < .7:                   # a sheet or two still hanging
                    for t in (r.uniform(.25, .45), r.uniform(.6, .8)):
                        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
                        z = z0 + (z1 - z0) * t + POLE_H - .05
                        w, h = r.uniform(.5, .8), r.uniform(.7, 1.1)
                        col = r.choice(("#e8e6df", "#c9d4da", "#d9cbb0"))
                        ca, sa = -dy / 7.2, dx / 7.2
                        m.quad("fabric", (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
                               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)


def place(cell):
    """a bench by each gate and a picnic table in the biggest reachable yard"""
    if cell != CELL: return
    sf = surfaces(cell)
    fp = _footprints(cell)
    r = rng(cell, "place")
    for g in _parts(sf.get("yard")):
        g = g.intersection(cell_box(cell))
        if fp is not None: g = g.difference(fp)
        if g.is_empty or g.area < 120: continue
        near = [p for p in _anchors(cell) if g.buffer(12).contains(Point(*p))]
        if not near: continue
        c = g.representative_point()
        gx, gy = near[0]
        for dist, want_table in ((2.8, False), (6.5, g.area > 420)):
            n = math.hypot(c.x - gx, c.y - gy) or 1.0
            x, y = gx + (c.x - gx) / n * dist, gy + (c.y - gy) / n * dist
            if not g.buffer(-.8).contains(Point(x, y)): continue
            if R.in_lane(x, y, .4):
                q = R.push_out(x, y, .6)
                if q is None: continue
                x, y = q
            if R.in_lane(x, y, .4): continue
            z = ground(x, y) + .06
            if want_table:
                yield "furniture/picnic_table", x, y, z, r.uniform(0, 180), 1.0
            else:
                rot = math.degrees(math.atan2(c.y - y, c.x - x))
                yield "furniture/bench_iron", x, y, z, rot, 1.0