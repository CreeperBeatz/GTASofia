"""c56_-7 - Druzhba 2 back-yard: the courtyards between бл. 256/258/259, the tower on Излак,
the shop row on бул. Копенхаген. Worn dirt paths from the stair doors, benches, a clothes line
in the courtyard of бл. 256, a sandbox by the playground, a table by the pitch."""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

BX = D.cells["c56_-7"]["bounds"]

# ---- sizes (m)
CLOTH_H = 2.3          # clothes-line pole height
CLOTH_L = 6.0          # between poles
PATH_W = 1.1           # worn path width
PATH_DZ = 0.08         # above ground
SANDBOX = 2.2          # sandbox outer size
SANDBOX_H = 0.35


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


def _path(m, pts):
    """A worn dirt path people actually take."""
    m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#8d8172")


def _clothes_line(m, p, q, r):
    """Two steel poles with three lines and a couple of hung cloths."""
    p = np.array(p, float); q = np.array(q, float)
    for a in (p, q):
        m.tube("metal", [(a[0], a[1], ground(*a)), (a[0], a[1], ground(*a) + CLOTH_H)], 0.025, 5, "#8f9498")
    for h, sag in ((2.2, 0.12), (1.95, 0.10), (1.7, 0.08)):
        mid = (p + q) / 2
        pts = [(p[0], p[1], ground(*p) + h), (mid[0], mid[1], ground(*mid) + h - sag), (q[0], q[1], ground(*q) + h)]
        m.tube("metal_dark", pts, 0.006, 3, "#5a5e60")
    # two cloths on the top line
    for t, col in ((0.35, "#b9c4cc"), (0.62, "#c9b8a0")):
        a = p + (q - p) * t
        w = 0.55
        d = (q - p) / np.linalg.norm(q - p) * w / 2
        zt = ground(*p) + 2.2 - 0.12 * math.sin(math.pi * t) - 0.05
        zb = zt - 0.75
        m.quad("fabric", (a[0] - d[0], a[1] - d[1], zt), (a[0] + d[0], a[1] + d[1], zt),
               (a[0] + d[0], a[1] + d[1], zb), (a[0] - d[0], a[1] - d[1], zb), color=col)


def _sandbox(m, x, y, r):
    """Wooden sandbox with sand, by the playground."""
    z = ground(x, y)
    s, h, t = SANDBOX, SANDBOX_H, 0.06
    for dx, dy, sx, sy in ((0, -s / 2 + t / 2, s, t), (0, s / 2 - t / 2, s, t), (-s / 2 + t / 2, 0, t, s - 2 * t), (s / 2 - t / 2, 0, t, s - 2 * t)):
        m.box("wood", (x + dx, y + dy, z + h / 2), (sx, sy, h), color="#9a7d55")
    m.polygon("sand", [(x - s / 2 + t, y - s / 2 + t), (x + s / 2 - t, y - s / 2 + t), (x + s / 2 - t, y + s / 2 - t), (x - s / 2 + t, y + s / 2 - t)], z + h - 0.1)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "yard")
    # worn paths from the stair doors into the courtyards
    _path(m, [(9490, -2913), (9490, -2902), (9486, -2896)])          # tower west door -> pavement
    _path(m, [(9432, -2897), (9440, -2897), (9448, -2898)])          # бл. 256 east door
    _path(m, [(9470, -2977), (9470, -2968), (9469, -2963)])          # бл. 259 south door
    _path(m, [(9428, -2959), (9431, -2953), (9435, -2950)])          # бл. 258 south door
    _path(m, [(9438, -2940), (9442, -2938)])                          # through the 256 courtyard
    # clothes line in the courtyard of бл. 256
    _clothes_line(m, (9438, -2939), (9444, -2937), r)
    # sandbox at the playground corner
    _sandbox(m, 9414, -2998, r)


def place(cell):
    B = [("furniture/bench_iron", 9457, -2926, -90, 1.0),     # tower courtyard, facing the doors
         ("furniture/bench_iron", 9448, -2899, 0, 1.0),       # blk 256 east
         ("furniture/bench", 9435, -2950, 90, 1.0),           # blk 258 door, on the pavement
         ("furniture/bench", 9470, -2966, 0, 1.0),            # blk 259 south door
         ("furniture/picnic_table", 9444, -2810, 25, 1.0),    # by the pitch
         ("furniture/bench", 9442.6, -2809.2, 115, 1.0),
         ("furniture/bench", 9445.4, -2810.8, -65, 1.0)]
    for n, x, y, rot, sc in B:
        if R.in_lane(x, y):
            xy = R.push_out(x, y)
            if xy is None:
                continue
            x, y = xy
        yield n, x, y, _surf_z(cell, x, y), rot, sc