"""c03_14: the grounds of МБАЛ „Надежда".

The hospital sits in its own grove with a pond, but nothing marked the entrance:
this lays a paved forecourt along the two street faces, flowerbeds flanking it,
a bench and a bin for whoever waits there, and shrubs ringing the pond.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO
from props.trees import NOMINAL


def _forbid(cell, margin=.3):
    bx = D.cells[cell]["bounds"]; near = SBox(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane.buffer(margin), hs.buffer(margin)


def _safe(g, lane, hs, amin=1.0):
    q = g.intersection(SBox(*D.cells["c03_14"]["bounds"]))
    if q.is_empty: return None
    for f in (lane, hs):
        if shapely.intersects(f, q): q = q.difference(f)
    return q if (not q.is_empty and q.area > amin) else None


def _strip(a, b, n0, n1, lane, hs):
    """Paved strip from a to b, offset n0..n1 m to the outward side (n = right of a->b)."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L; nx, ny = uy, -ux
    ring = [(a[0] + nx * n0, a[1] + ny * n0), (b[0] + nx * n0, b[1] + ny * n0),
            (b[0] + nx * n1, b[1] + ny * n1), (a[0] + nx * n1, a[1] + ny * n1)]
    return _safe(_poly(ring), lane, hs)


def _poly(ring):
    from shapely.geometry import Polygon
    return Polygon(ring)


def build(cell, m, lod):
    lane, hs = _forbid(cell)
    r = rng(cell, "hospital")
    step = 4 if lod == 0 else 8
    H = D.by_id["w1551262337"]

    # forecourts along the two faces that meet the streets (ring edge 8-9-10)
    faces = [((-1140.8, 1227.0), (-1122.3, 1225.2)), ((-1122.3, 1225.2), (-1107.9, 1258.0))]
    for a, b in faces:
        q = _strip(a, b, .15, 3.4 if lod == 0 else 2.2, lane, hs)
        if q is not None:
            m.drape("paving_slab", q, .13, step)
            if lod == 0:                                       # kerb line along the outer edge
                pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 8)]
                dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
                out = [(x + uy * 3.4, y - ux * 3.4) for x, y in pts]
                m.sweep("kerb", [(-.09, 0), (-.09, .16), (.09, .16), (.09, 0)], out, lambda xs, ys: ground(xs, ys) + .13, caps=False)

    if lod == 0:
        # flowerbeds flanking the south forecourt
        a, b = faces[0]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; nx, ny = uy, -ux
        for t0, wd in ((.14, 3.0), (.62, 3.4)):
            cx, cy = a[0] + dx * (t0 + wd / 2 / L) + nx * 1.7, a[1] + dy * (t0 + wd / 2 / L) + ny * 1.7
            rot = math.degrees(math.atan2(dy, dx))
            g = SBox(cx - wd / 2, cy - .6, cx + wd / 2, cy + .6)
            q = _safe(g, lane, hs, .5)
            if q is None: continue
            m.drape("soil", q, .18, 2)
            for i in range(int(wd / .5)):                        # flowers
                fx = cx - wd / 2 + .3 + i * .5 + r.uniform(-.08, .08)
                fy = cy + r.uniform(-.35, .35)
                c = r.choice(["#a63d5e", "#b0562e", "#b08a2e", "#8d5b8c", "#c0453a"])
                m.box("plastic", (fx, fy, ground(fx, fy) + .3), (.16, .16, .24), color=c)
            for s in (-1, 1):                                    # concrete edging
                ex, ey = cx, cy + s * .62
                m.box("concrete", (ex, ey, ground(ex, ey) + .22), (wd, .12, .16))

    # small plaza where the two faces meet, towards the parking
    a, b = faces[1]
    q = _safe(SBox(b[0] + 1.5, b[1] - 6, b[0] + 10, b[1] + 4), lane, hs, 2)
    if q is not None and lod == 0:
        m.drape("paving_slab", q, .12, 2)


def place(cell):
    lane, hs = _forbid(cell)
    r = rng(cell, "court")
    # benches and a bin on the forecourt, facing the hospital
    for (x, y, rot, kind) in [(-1134.5, 1223.6, 78, "bench_iron"), (-1127.5, 1222.9, 83, "bench_iron"),
                              (-1141.5, 1224.8, 0, "bin_steel"), (-1112.5, 1252.0, 168, "bench_iron")]:
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "furniture/" + kind, x, y, ground(x, y) + .13, rot, 1.0
    # shrubs ringing the pond and softening the forecourt corners
    for _ in range(14):
        ang = r.uniform(0, 2 * math.pi); rad = r.uniform(7.5, 11.0)
        x, y = -1170.3 + rad * math.cos(ang), 1261.5 + rad * math.sin(ang)
        if not SBox(*D.cells["c03_14"]["bounds"]).buffer(-2).contains(Point(x, y)): continue
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        n = "shrub" if r.random() < .55 else "shrub_b"
        yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.3)
    for (x, y) in [(-1146, 1222), (-1119, 1221), (-1105, 1256)]:
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "trees/thuja", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.7, .95)