"""c54_-8: the western edge of Druzhba 2 - blk. 272 and 263 with their entrance paths,
bike racks and benches, and the hexagon car-repair shop with its oil drums and tyres.
Helpers copied on purpose (cell files stand alone)."""
import math
import numpy as np
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

METAL = "#7d8388"; METAL_D = "#666c72"; RUST = "#7d6b55"; CONCRETE = "#b2aea5"

# ------------------------------------------------------------------ helpers
def _resample(pts, step=2.5):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n; P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)

def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color); m.quad(mat, d, c, b, a, color)

def path(m, pts, w, mat="gravel", dz=0.08, color=None):
    """A worn / paved path strip draped over the terrain."""
    P = _resample(pts, 3.0)
    for a, b in zip(P[:-1], P[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        za, zb = float(ground(*a)) + dz, float(ground(*b)) + dz
        _ds(m, mat, (a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb),
            (b[0] + nx, b[1] + ny, zb), (a[0] + nx, a[1] + ny, za), color)

def _drum(m, x, y, color):
    """An oil drum, slightly rusty."""
    z = float(ground(x, y))
    m.revolve("metal", [(0.28, 0.0), (0.30, 0.04), (0.30, 0.86), (0.27, 0.90)], (x, y, z), 9, color)
    m.revolve("metal_dark", [(0.305, 0.28), (0.305, 0.33)], (x, y, z), 9, "#4c4438")
    m.revolve("metal_dark", [(0.305, 0.58), (0.305, 0.63)], (x, y, z), 9, "#4c4438")

def _tyres(m, x, y, n=3):
    """A stack of old tyres."""
    z = float(ground(x, y))
    for k in range(n):
        m.revolve("rubber", [(0.20, 0.0), (0.34, 0.04), (0.34, 0.17), (0.20, 0.21)],
                  (x, y, z + 0.02 + k * 0.21), 10, "#26282a")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod > 0: return
    # worn desire lines from the staircase entrances to the street and the parking
    path(m, [(9174.6, -3169.8), (9168.0, -3169.6), (9162.6, -3169.4)], 1.6, "soil", 0.07, "#847662")   # blk. 272 west
    path(m, [(9189.7, -3147.5), (9196.0, -3147.4)], 1.4, "soil", 0.07, "#847662")                        # blk. 272 east
    path(m, [(9192.6, -3078.4), (9186.0, -3078.2), (9179.6, -3077.8)], 1.6, "soil", 0.07, "#847662")     # blk. 263 west
    # the car-repair hexagon: drums and a tyre stack against its south-west facade
    _drum(m, 9107.2, -3126.1, RUST)
    _drum(m, 9108.1, -3127.6, "#5d5348")
    _tyres(m, 9123.8, -3135.8)
    _tyres(m, 9105.6, -3131.2, n=2)

def place(cell):
    # blk. 272, west entrance: bench, bike rack, bin beside the path
    yield "furniture/bench", 9173.0, -3167.6, float(ground(9173.0, -3167.6)) + 0.07, 270, 1.0
    yield "furniture/bike_rack", 9171.8, -3171.8, float(ground(9171.8, -3171.8)) + 0.07, 0, 1.0
    yield "furniture/bin_steel", 9173.9, -3171.7, float(ground(9173.9, -3171.7)) + 0.07, 0, 1.0
    # blk. 263, west entrance towards the parking
    yield "furniture/bench", 9190.8, -3076.3, float(ground(9190.8, -3076.3)) + 0.07, 270, 1.0
    yield "furniture/bike_rack", 9190.2, -3080.8, float(ground(9190.2, -3080.8)) + 0.07, 0, 1.0
    yield "furniture/bin_steel", 9191.6, -3080.7, float(ground(9191.6, -3080.7)) + 0.07, 0, 1.0
    # a bench by the car-repair shop, facing its door side
    yield "furniture/bench", 9136.5, -3128.0, float(ground(9136.5, -3128.0)) + 0.07, 250, 1.0
    yield "furniture/bin_steel", 9137.6, -3129.4, float(ground(9137.6, -3129.4)) + 0.07, 0, 1.0