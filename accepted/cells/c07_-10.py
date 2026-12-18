"""c07_-10 - the forest patch east of Prolet: one industrial shed (Prolet 22) with two
construction plots around it. The map gives bare ground but no access: this lays the
gravel track and yard the vehicles actually use, and fences the smaller construction
plot with site hoarding, clipped to this cell."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box
from ks import roads as R

DZ_TRACK = .08
HOARD = ["#69756c", "#767b78", "#5f6a62", "#797e7f"]        # dusty site hoarding panels
PLOT = [[-366.47, -3457.28], [-420.77, -3414.56], [-433.09, -3431.0], [-378.03, -3473.44]]


def _clip_edge(p, q, x_min):
    """Part of segment p->q with x >= x_min, as (t0, t1)."""
    if p[0] >= x_min and q[0] >= x_min:
        return 0.0, 1.0
    if p[0] < x_min and q[0] < x_min:
        return None
    t = (x_min - p[0]) / (q[0] - p[0])
    return (t, 1.0) if q[0] > p[0] else (0.0, t)


def build(cell, m, lod):
    r = rng(cell, "details")
    lane = R._lane_area(0.0)
    lane6 = R._lane_area(.6)
    box = cell_box(cell).buffer(1.99)
    blocks = shapely.union_all([b.poly() for b in D.buildings
                                if b.poly().intersects(cell_box(cell).buffer(20))])

    def worn(line, wid, mat, dz, step):
        g = line.buffer(wid / 2, cap_style=2, join_style=1).difference(lane).difference(blocks).intersection(box)
        if not g.is_empty and getattr(g, "area", 0) > .4:
            m.drape(mat, g, dz, step, "#c8c4bc" if mat == "gravel" else None)

    step = 2.0 if lod == 0 else 4.0
    # gravel track from the cell edge to the shed, with a working yard in front of it
    worn(LineString([(-397.5, -3398.4), (-386, -3402), (-370, -3410), (-358, -3417)]), 3.5, "gravel", DZ_TRACK, step)
    yard = Point(-352, -3421).buffer(6.5, resolution=8).difference(blocks).difference(lane).intersection(box)
    if not yard.is_empty:
        m.drape("gravel", yard, DZ_TRACK - .01, step, "#c8c4bc")

    if lod:
        return
    # site hoarding around the smaller construction plot, only the part inside this cell
    x_min = cell_box(cell).bounds[0] + 1.0
    for i in range(len(PLOT)):
        p, q = PLOT[i], PLOT[(i + 1) % len(PLOT)]
        seg = _clip_edge(p, q, x_min)
        if not seg:
            continue
        a = np.array(p) + (np.array(q) - np.array(p)) * seg[0]
        b = np.array(p) + (np.array(q) - np.array(p)) * seg[1]
        L = float(np.hypot(*(b - a)))
        if L < 2:
            continue
        nb = max(1, round(L / 2.5))
        u = (b - a) / L
        prev = None
        for k in range(nb + 1):
            pt = a + u * (L * k / nb)
            if lane6.contains(Point(pt[0], pt[1])):   # never stand a post where a car may drive
                prev = None
                continue
            z = ground(pt[0], pt[1])
            m.box("metal", (pt[0], pt[1], z + .95), (.09, .09, 1.9), 0, "#565b58")
            if prev is not None:
                z0 = min(prev[1], z) + .12
                z1 = max(prev[1], z) + 1.78
                c = r.choice(HOARD)
                m.quad("metal", (prev[0][0], prev[0][1], z0), (pt[0], pt[1], z0),
                       (pt[0], pt[1], z1), (prev[0][0], prev[0][1], z1), color=c)
                m.quad("metal", (prev[0][0], prev[0][1], z0), (prev[0][0], prev[0][1], z1),
                       (pt[0], pt[1], z1), (pt[0], pt[1], z0), color=c)
            prev = (pt, z)