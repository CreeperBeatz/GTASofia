"""c58_-24 - the forest cell behind the Малина street corner: 216 trees, one asphalt
track running south into the wood, and two things the map has but nothing draws.

The 220 kV line "Панчарево" (w1499569693) crosses the cell between two towers that
stand outside it, so only the three conductors are drawn here: flat configuration,
3.4 m apart, hanging at ~20 m on a shallow catenary between the unseen spans.
The little stream (w436635112, same brook as c57_-25) cuts diagonally across the
south-west of the cell in a depression the grass covers over: water ribbon 16 cm
above the bed, dry-earth bank 7 cm above it, so it reads as a brook in a ditch.
At the track head a bench and an information board for walkers into the forest.
"""
import math
import numpy as np
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# 220 kV line w1499569693: towers at (9499.18,-6329.43) and (10215.53,-6249.90),
# both outside the cell; conductors clipped to the cell edge x 9800.5 .. 9999.5
LW = (9499.18, -6329.43)
LE = (10215.53, -6249.90)
SPAN = math.hypot(LE[0] - LW[0], LE[1] - LW[1])          # 720.75 m between towers
UDIR = ((LE[0] - LW[0]) / SPAN, (LE[1] - LW[1]) / SPAN)
PERP = (-UDIR[1], UDIR[0])
X0 = (9800.5 - LW[0]) / UDIR[0]                          # drawn part starts 302.9 m in
XDRAW = (9999.5 - 9800.5) / UDIR[0]                      # ... and ends 503.2 m in
PHASES = (-3.4, 0.0, 3.4)                                # flat configuration, m
HANG = 26.5                                              # conductor height at the towers
SAG = 6.5                                                # mid-span sag of the big span

# stream w436635112 clipped to the cell (it crosses x = 9800 at y -6341.66), bed z from the line record
STREAM = [(9800.00, -6341.66, -7.04), (9811.02, -6327.34, -7.19), (9847.33, -6274.47, -7.46),
          (9899.39, -6200.00, -6.66)]


def _dense(pts, step=7.0):
    """Polyline (x, y, z) resampled every step metres, z interpolated."""
    P = np.asarray(pts, float)
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    s = np.r_[0.0, np.arange(step, d[-1] - 1e-6, step), d[-1]]
    return np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]), np.interp(s, d, P[:, 2])


def _sag(x):
    """Catenary depth at x metres from the west tower of the span."""
    return SAG * 4.0 * x * (SPAN - x) / (SPAN * SPAN)


def build(cell, m, lod):
    n = 11 if not lod else 5
    for off in PHASES:
        pts = []
        for t in np.linspace(0.0, 1.0, n):
            x = LW[0] + UDIR[0] * (X0 + XDRAW * t) + PERP[0] * off
            y = LW[1] + UDIR[1] * (X0 + XDRAW * t) + PERP[1] * off
            pts.append((x, y, ground(x, y) + HANG - _sag(X0 + XDRAW * t)))
        m.tube("metal", pts, .035, 4, "#6e7276", caps=False)
    P, Z = _dense(STREAM, 7.0)
    if lod == 0:
        m.ribbon("gravel", P, 3.4, Z + .07, "#8d8878")    # dry earth bank on the grass
        m.ribbon("water", P, 1.7, Z + .16, "#54707c")     # muted slate water, not the white mirror
    else:
        m.ribbon("water", P, 1.9, Z + .16, "#54707c")


def place(cell):
    yield "furniture/bench", 9955.6, -6226.0, ground(9955.6, -6226.0), 90.0, 1.0
    yield "furniture/info_board", 9962.6, -6218.0, ground(9962.6, -6218.0), 90.0, 1.0