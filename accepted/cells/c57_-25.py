"""c57_-25 - the west edge of the district: orchard grass and forest, one village house
and the little stream (waterway=stream w436635112) that runs down the middle of the cell
into the ring-road valley. Nothing here draws the water (the bed is a dry grass depression)
and nobody fences the house plot, so this file lays the water ribbon on the bed and puts
a weathered wooden picket fence round the house yard, open to the footpath at the west.

Stream bed z (from the line record), clipped to the cell at y = -6600 / -6400:
  (9718.8,-6600.0,-4.93) (9718.4,-6567.6,-4.75) (9723.2,-6501.6,-3.82)
  (9743.3,-6432.1,-4.33) (9756.5,-6400.0,-6.23)
Water sits 16 cm above the bed, a dry-earth bank strip 7 cm above it: a shallow brook in
a ditch, not a canal. The house yard fence: 1.05 m pickets, posts every ~2.2 m, two rails.
"""
import math
import numpy as np
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

STREAM = [(9718.78, -6600.00, -4.93), (9718.41, -6567.56, -4.75), (9723.16, -6501.65, -3.82),
          (9743.33, -6432.06, -4.33), (9756.53, -6400.00, -6.23)]

# house m2962313590 plot: the house ring is (9617.4..9627.9, -6415.0..-6405.1);
# the yard keeps 2.5-3 m clear of it, gate gap on the west at y -6409..-6406
YARD = (9614.6, -6417.8, 9631.2, -6402.4)
GATE = (-6409.0, -6406.0)


def _stations(d, step):
    """Arc lengths 0..d[-1] every step, without float dust repeating the last one."""
    return np.r_[0.0, np.arange(step, d[-1] - 1e-6, step), d[-1]]


def _dense(pts, step=7.0):
    """Polyline (x, y, z) resampled every step metres, z interpolated."""
    P = np.asarray(pts, float)
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    s = _stations(d, step)
    return np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]), np.interp(s, d, P[:, 2])


def _pickets(m, runs, h, lod, r):
    """Weathered wooden picket fence along 2D polylines: posts, two rails, slats."""
    wood, dark = "#8a6f4d", "#6e5a41"
    for P in runs:
        P = np.asarray(P, float)
        if lod:
            d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            s = _stations(d, 5.0)
            Q = np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
            for a, b in zip(Q[:-1], Q[1:]):
                za, zb = ground(*a), ground(*b)
                m.quad("flat", (*a, za), (*b, zb), (*b, zb + h), (*a, za + h), wood)
            continue
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        s = _stations(d, 2.2)
        Q = np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
        Z = ground(Q[:, 0], Q[:, 1])
        for (x, y), z in zip(Q, Z):                                   # posts
            m.box("wood", (x, y, z + h / 2), (.14, .14, h + .12), 0, dark)
        for vz in (.38, h - .18):                                     # rails
            m.tube("wood", [(x, y, z + vz) for (x, y), z in zip(Q, Z)], .035, 4, dark)
        for i in range(len(Q) - 1):                                   # slats between posts
            a, b = Q[i], Q[i + 1]
            n = max(2, int(np.hypot(*(b - a)) / .55))
            for k in range(n):
                p = a + (b - a) * k / n
                zz = ground(*p)
                m.tube("wood", [(p[0], p[1], zz + .12), (p[0], p[1], zz + h - .04)], .028, 4, wood if k % 3 else dark, caps=False)


def build(cell, m, lod):
    r = rng(cell, "stream")
    P, Z = _dense(STREAM, 7.0)
    if lod == 0:
        m.ribbon("gravel", P, 3.4, Z + .07, "#8d8878")                # dry earth bank on the grass
        m.ribbon("water", P, 1.7, Z + .16, "#54707c")                 # muted slate water, not the white mirror
    else:
        m.ribbon("water", P, 1.9, Z + .16, "#54707c")
    X0, Y0, X1, Y1 = YARD
    runs = [[(X0, Y1), (X1, Y1)], [(X1, Y1), (X1, Y0)], [(X1, Y0), (X0, Y0)],
            [(X0, Y1), (X0, GATE[1])], [(X0, GATE[0]), (X0, Y0)]]
    _pickets(m, runs, 1.05, lod, r)


def place(cell):
    yield "furniture/bench", 9630.2, -6410.5, ground(9630.2, -6410.5), 180.0, 1.0