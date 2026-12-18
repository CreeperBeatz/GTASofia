"""c57_-6 - the demolition plot where the old block stood: a site fence of worn sheet-metal panels
with a gate gap on the west, concrete rubble left inside; and the green strip east of бл. with
benches, a picnic table and an info board in the grass."""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

BX = D.cells["c57_-6"]["bounds"]

# ---- sizes (m)
FENCE_H = 1.8          # sheet-metal panel height
FENCE_T = 0.05         # panel thickness
PANEL_GAP = 0.07       # gap between panels
# plot corners (the old block's footprint + ~2.4 m)
FX0, FY0, FX1, FY1 = 9627.5, -2772.5, 9650.5, -2743.5
GATE_Y0, GATE_Y1 = -2760.0, -2756.0   # gate gap on the west side
PANELS = ("#6f7d86", "#75828a", "#68767f", "#7b868d")


def _surf_z(cell, x, y):
    """Standing height: +0.13 on pavement, +0.06 on grass/yard, +0.02 elsewhere."""
    z = ground(x, y)
    try:
        sf = surfaces(cell)
        p = shapely.Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return z + 0.13
    except Exception:
        pass
    return z + 0.06


def _fence_run(m, a, b, r, skip=None):
    """A run of sheet-metal panels from a to b; skip = (t0, t1) parameter range left open."""
    a = np.array(a, float); b = np.array(b, float)
    L = float(np.linalg.norm(b - a)); u = (b - a) / L
    n = max(1, int(round(L / 2.4)))
    pitch = L / n
    rot = math.degrees(math.atan2(u[1], u[0]))
    for i in range(n):
        t0, t1 = i * pitch / L, (i + 1) * pitch / L
        if skip and t1 > skip[0] and t0 < skip[1]:
            continue
        c = a + u * ((i + 0.5) * pitch)
        ln = pitch - PANEL_GAP
        zc = ground(c[0], c[1]) + FENCE_H / 2
        col = r.choice(PANELS)
        m.box("metal", (c[0], c[1], zc), (ln, FENCE_T, FENCE_H), rot=rot, color=col)


def _rubble(m, r):
    """Concrete chunks left from the demolition, in the strip between slab and fence."""
    for _ in range(9):
        x = r.uniform(FX0 + 0.6, FX1 - 0.6); y = r.uniform(FY0 + 0.6, FY1 - 0.6)
        # keep off the old footprint: sample until outside it
        poly = shapely.Polygon(D.by_id["w1027518029"]["ring"])
        k = 0
        while poly.contains(shapely.Point(x, y)) and k < 6:
            x = r.uniform(FX0 + 0.4, FX1 - 0.4); y = r.uniform(FY0 + 0.4, FY1 - 0.4); k += 1
        if poly.contains(shapely.Point(x, y)):
            continue
        s = r.uniform(0.3, 0.85); h = r.uniform(0.15, 0.4)
        rot = r.uniform(0, 180)
        m.box("concrete", (x, y, ground(x, y) + h / 2 - 0.02), (s, s * r.uniform(0.6, 1.0), h), rot=rot,
              color="#9a9a92" if r.random() < 0.5 else "#8f8f88")


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "site")
    # the site fence, gate gap on the west side
    _fence_run(m, (FX0, FY0), (FX1, FY0), r)                      # south
    _fence_run(m, (FX1, FY0), (FX1, FY1), r)                      # east
    _fence_run(m, (FX1, FY1), (FX0, FY1), r)                      # north
    _fence_run(m, (FX0, FY1), (FX0, FY0), r, skip=((FY1 - GATE_Y1) / (FY1 - FY0), (FY1 - GATE_Y0) / (FY1 - FY0)))  # west with gate
    _rubble(m, r)


def place(cell):
    B = [("furniture/bench", 9660, -2674, -60, 1.0),   # green strip, facing the picnic area
         ("furniture/bench", 9652, -2654, 30, 1.0),    # north end of the strip
         ("furniture/picnic_table", 9668, -2682, 25, 1.0),
         ("furniture/bench", 9666.6, -2681.2, 115, 1.0),
         ("furniture/bench", 9669.4, -2682.8, -65, 1.0),
         ("furniture/info_board", 9646, -2652, 180, 1.0)]
    for n, x, y, rot, sc in B:
        if R.in_lane(x, y):
            xy = R.push_out(x, y)
            if xy is None:
                continue
            x, y = xy
        yield n, x, y, _surf_z(cell, x, y), rot, sc