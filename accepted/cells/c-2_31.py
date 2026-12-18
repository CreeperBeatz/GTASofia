"""c-2_31 — Lyulin 8, blocks 814 / 814П / 815 and the retail row by Ген. Асен Николов / Ген. Никола Генев.

The courtyards of a 1980s panel estate: wide grass between the slabs, a diagonal car park,
worn desire lines from every stairwell to the footway, benches and steel bins by the paths,
clothes lines strung between poles where the sun is, one grey container by the car park.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ------------------------------------------------------------------ helpers (copied, cell files stand alone)
def _path(m, pts, w=2.0, mat="gravel", dz=.075, tint="#d9d4c8", step=4):
    """A worn desire line: gravel strip draped on the terrain, ends flat."""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step, tint)


def _clothes(m, p, q, r):
    """Two steel poles and a sagging wire with a few things on it."""
    x0, y0 = p; x1, y1 = q
    z0 = ground(x0, y0); z1 = ground(x1, y1)
    H = 2.2
    m.tube("metal", [(x0, y0, z0), (x0, y0, z0 + H)], .035, 6, "#7b7873")
    m.tube("metal", [(x1, y1, z0), (x1, y1, z1 + H)], .035, 6, "#7b7873")
    pts = []
    for t in np.linspace(0, 1, 9):
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        pts.append((x, y, z0 + (z1 - z0) * t + H - .3 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .007, 4, "#4b4843")
    COL = ["#c9c2b4", "#8fa0ac", "#b4574a", "#d8d2c2", "#6f7f88", "#a8b08c"]
    for t in [r.uniform(.12, .82) for _ in range(4)]:
        i = int(t * 8); t2 = min(1., t + .09)
        a = np.array([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + H - .3 * math.sin(math.pi * t)])
        b = np.array([x0 + (x1 - x0) * t2, y0 + (y1 - y0) * t2, z0 + (z1 - z0) * t2 + H - .3 * math.sin(math.pi * t2)])
        d = (b - a); d[2] = 0; L = np.hypot(d[0], d[1]) or 1; n = np.array([-d[1], d[0], 0]) / L
        h = r.uniform(.7, 1.1)
        col = r.choice(COL)
        m.quad("fabric", tuple(a), tuple(b), tuple(b - [0, 0, h]), tuple(a - [0, 0, h]), col)


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod > 1:
        return
    step = 4 if lod == 0 else 8
    # desire lines: 814П stairwells -> courtyard -> the two footways; car park -> 814; shops front
    _path(m, [(-2144, 4643), (-2132, 4653), (-2121, 4666), (-2108, 4675)], step=step)
    _path(m, [(-2108, 4675), (-2100, 4688), (-2094, 4699)], step=step)
    _path(m, [(-2150, 4691), (-2136, 4700), (-2122, 4707), (-2109, 4712)], step=step)
    _path(m, [(-2158, 4663), (-2163, 4674), (-2167, 4686)], step=step)
    _path(m, [(-2046, 4719), (-2043, 4738), (-2041, 4757)], step=step)
    if lod == 0:
        _clothes(m, (-2125, 4655), (-2117, 4659), r)
        _clothes(m, (-2146, 4701), (-2136, 4705), r)


def place(cell):
    sf = surfaces(cell)
    pav = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]) if any(sf.get(k) is not None for k in ("pavement", "path_paved")) else shapely.Polygon()
    shapely.prepare(pav)

    def z(x, y):
        return ground(x, y) + (.13 if pav.contains(shapely.Point(x, y)) else .06)

    out = [
        ("furniture/bench", -2117, 4674, 65), ("furniture/bench", -2099, 4689, 60),
        ("furniture/bench", -2128, 4697, 100), ("furniture/bench", -2046, 4731, 5),
        ("furniture/bench_iron", -2160, 4666, 115),
        ("furniture/bin_steel", -2122, 4668, 0), ("furniture/bin_steel", -2096, 4693, 0),
        ("furniture/bin_steel", -2149, 4693, 0), ("furniture/bin_steel", -2044, 4726, 0),
        ("furniture/bin_steel", -2044, 4742, 0),
        ("furniture/container", -2153, 4697, 45),
        ("furniture/bike_rack", -2044, 4730, 0), ("furniture/bike_rack", -2047, 4726, 0),
    ]
    for n, x, y, rot in out:
        yield n, x, y, z(x, y), rot, 1.0