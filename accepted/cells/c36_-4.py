"""c36_-4: TU-Sofia campus core. Block 1 (serpentine, courtyard with flagpoles and
fountain), Block 2 (long bar), library, kiosk. Adds the paved campus courtyard between
the two blocks, entrance forecourts, the fountain plaza and three flagpoles."""
import math
from shapely.geometry import box, Polygon
from ks import D, ground, rng

def _pad(m, x0, y0, x1, y1, dz=.10, mat="paving_slab", step=4):
    m.drape(mat, box(x0, y0, x1, y1), dz, step)

def _flagpole(m, x, y, i):
    """Pole with a hanging Bulgarian tricolour, turned a little per pole."""
    z = ground(x, y)
    a = math.radians(rng(x, y, "flag").uniform(-24, 24) - 105)     # banner plane, mostly west
    C, S = math.cos(a), math.sin(a)
    m.box("concrete", (x, y, z + .06), (.55, .55, .16), 0, "#b9b5ac")
    m.tube("metal", [(x, y, z + .12), (x, y, z + 8.8)], .055, 6, "#c9cacc")
    top = z + 7.6
    w, bh = .80, .62
    for k, c in enumerate(("#e9e7e0", "#3a7d54", "#b03a3e")):
        v1, v0 = top - k * bh, top - (k + 1) * bh
        u0, u1 = .06, .06 + w
        a, b = (x + u0 * C, y + u0 * S, v0), (x + u1 * C, y + u1 * S, v0)
        c2, d = (x + u1 * C, y + u1 * S, v1), (x + u0 * C, y + u0 * S, v1)
        m.quad("fabric", a, b, c2, d, color=c)
        m.quad("fabric", d, c2, b, a, color=c)          # double sided, seen from both sides

def build(cell, m, lod):
    if lod:
        return
    # ---- paved campus courtyard between Block 2 and the west wing of Block 1
    # (two service roads cross it: one E-W at y~-2266, one N-S at x~5456)
    _pad(m, 5447, -2291, 5486, -2269)
    _pad(m, 5447, -2263, 5453.5, -2243)
    _pad(m, 5459, -2263, 5486, -2243)
    # ---- forecourts: Block 1 main entrance (rectorate), Block 2 east door, library
    _pad(m, 5486, -2276, 5490.3, -2260)
    _pad(m, 5445.3, -2272, 5448.8, -2262)
    # ---- fountain plaza in the Block 1 courtyard
    m.drape("paving_slab", box(5535, -2277, 5543, -2269), .09, 2)
    # ---- three flagpoles on the courtyard lawn
    for fx, fy in ((5530.3, -2284.0), (5531.3, -2284.9), (5532.3, -2286.1)):
        _flagpole(m, fx, fy, 0)

def place(cell):
    g = ground
    yield "furniture/fountain", 5539, -2273, g(5539, -2273) + .09, 0, 1.0
    yield "furniture/bench", 5534.6, -2281.5, g(5534.6, -2281.5) + .06, 224, 1.0
    yield "furniture/bench", 5527.5, -2277.5, g(5527.5, -2277.5) + .06, 21, 1.0
    yield "furniture/bench", 5470, -2290, g(5470, -2290) + .10, 0, 1.0
    yield "furniture/bench", 5470, -2250, g(5470, -2250) + .10, 180, 1.0