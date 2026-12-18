"""c-1_31 — Lyulin 9, blocks 914 / 914Б / 915А / 915 / 915Б / 916 / 917 / 918.

Eight slabs of the 1980-87 build-out (БС-69 and Земляне series) around wide grass courts.
What the map leaves empty: the desire lines the residents actually walk between the
stairwells and the footways, benches and bins at the path junctions, clothes lines
in the sheltered corner by 915А, and a couple of grey containers at the court edges.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as RO


def _path(m, pts, w=2.0, mat="gravel", dz=.075, tint="#d9d4c8", step=4):
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step, tint)


def _clothes(m, p, q, r):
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
        t2 = min(1., t + .09)
        f = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + H - .3 * math.sin(math.pi * t))
        a = np.array(f(t)); b = np.array(f(t2))
        h = r.uniform(.7, 1.1)
        m.quad("fabric", tuple(a), tuple(b), tuple(b - [0, 0, h]), tuple(a - [0, 0, h]), r.choice(COL))


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod > 1:
        return
    step = 4 if lod == 0 else 8
    # south court: 914 / 914Б / 915А
    _path(m, [(-1946, 4628), (-1932, 4634), (-1918, 4641), (-1906, 4647)], step=step)
    _path(m, [(-1906, 4647), (-1892, 4658), (-1878, 4666)], step=step)
    # middle court: 918 / 915 / 915Б
    _path(m, [(-1922, 4679), (-1908, 4689), (-1894, 4697)], step=step)
    _path(m, [(-1894, 4697), (-1878, 4700), (-1862, 4703)], step=step)
    _path(m, [(-1862, 4660), (-1848, 4672), (-1834, 4684)], step=step)
    # north court: 917 / 916
    _path(m, [(-1948, 4739), (-1934, 4747), (-1920, 4752)], step=step)
    _path(m, [(-1902, 4749), (-1884, 4756), (-1866, 4761)], step=step)
    if lod == 0:
        _clothes(m, (-1942, 4652), (-1934, 4656), r)
        _clothes(m, (-1885, 4700), (-1875, 4704), r)


def place(cell):
    sf = surfaces(cell)
    pav = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]) if any(sf.get(k) is not None for k in ("pavement", "path_paved")) else shapely.Polygon()
    shapely.prepare(pav)

    def z(x, y):
        return ground(x, y) + (.13 if pav.contains(shapely.Point(x, y)) else .06)

    out = [
        ("furniture/bench", -1929, 4637, 25), ("furniture/bench", -1908, 4656, 55),
        ("furniture/bench", -1919, 4682, 20), ("furniture/bench", -1896, 4698, 75),
        ("furniture/bench", -1933, 4749, 40), ("furniture/bench", -1899, 4752, 10),
        ("furniture/bench", -1872, 4748, 0),
        ("furniture/bin_steel", -1926, 4640, 0), ("furniture/bin_steel", -1901, 4695, 0),
        ("furniture/bin_steel", -1936, 4747, 0), ("furniture/bin_steel", -1873, 4746, 0),
        ("furniture/container", -1944, 4733, 30), ("furniture/container", -1851, 4706, 60),
        ("furniture/bike_rack", -1917, 4644, 15),
    ]
    for n, x, y, rot in out:
        yield n, x, y, z(x, y), rot, 1.0