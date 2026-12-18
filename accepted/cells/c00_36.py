"""c00_36: the Praktiker DIY box on bul. Панчо Владигеров, the 6-floor panel block on ул. 367-ма
and the loose cluster of village houses south of it. What the generic modules leave empty:
worn paths through the house yards, a clothes line or two, a transformer hut, benches, containers.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import Mesh, Wall

X0, Y0, X1, Y1 = -1800.0, 5600.0, -1600.0, 5800.0

# ---- surface heights (mirror of gen/ground modules) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "carriageway": 0., "parking": 0., "tram_bed": 0.}
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def zsurf(x, y, cell):
    """Height of the ground surface an object stands on."""
    for k, dz in _DZ.items():
        g = _sf(cell).get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


# ---- worn paths through the house yards (the way people actually walk) ----
PATHS = [
    # panel block staircase door -> 367-ма pavement
    ([(-1797.2, 5609.0), (-1795.2, 5606.5)], 1.6, "paved"),
    # panel block yard -> the first house (w518921393) west wall
    ([(-1774.0, 5610.0), (-1769.5, 5607.0)], 1.2, "dirt"),
    # house w518672714 doorstep -> west along the yard to w518672715
    ([(-1723.0, 5607.0), (-1726.0, 5604.0), (-1729.5, 5603.5)], 1.2, "dirt"),
    # house-to-house path east of w518672714 towards the small house
    ([(-1712.0, 5606.0), (-1699.5, 5604.0)], 1.2, "dirt"),
    # footway across the open ground north of the houses
    ([(-1764.0, 5616.0), (-1768.0, 5622.0), (-1771.0, 5628.0)], 1.2, "dirt"),
]


def _worn(m, pts, w, kind, cell, lod):
    ln = shapely.LineString(pts)
    g = ln.buffer(w / 2, cap_style=2, join_style=2).intersection(SBox(X0, Y0, X1, Y1))
    if g.is_empty:
        return
    if kind == "paved":
        m.drape("paving_slab", g, .14, 2, "#c9c4ba")
    else:
        m.drape("gravel", g, .09, 2, "#d8d2c4" if rng(round(pts[0][0]), "t").random() < .5 else "#cfc7b6")


def _clothes_line(m, p, q, z):
    """Two steel poles and a sagging wire, as in every Sofia yard."""
    a = np.array([p[0], p[1], z]); b = np.array([q[0], q[1], z])
    top = 2.1
    for e in (a, b):
        m.tube("metal", [e, e + np.array([0, 0, top])], .028, 6, "#8f9498")
    n = 8
    # the wires themselves: 3 strands along the sag
    for off in (-.0, .12, -.12):
        pts = []
        for k in range(n + 1):
            t = k / n
            e = a + (b - a) * t
            sag = .16 * math.sin(math.pi * t)
            pts.append((e[0] + off * .3, e[1] - off * .94, z + top - sag - abs(off) * .1))
        m.tube("metal_dark", pts, .006, 3, "#63666a", caps=False)


def _transformer(m, x, y, z, rot):
    """Grey metal transformer cabin with a louvered door - next to the houses."""
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca, z + v)
    w, d, h = 1.7, 1.15, 2.15
    ring = [P(-w / 2, -d / 2)[:2], P(w / 2, -d / 2)[:2], P(w / 2, d / 2)[:2], P(-w / 2, d / 2)[:2]]
    m.prism("metal", ring, z, z + h, top=True, color="#9aa09e", top_color="#7e8482")
    # door on the front (facing local -y), panel recessed 2 cm, vent grille
    wf = Wall(P(-w / 2, -d / 2)[:2], P(w / 2, -d / 2)[:2], z, z + h)
    m.panel("metal_dark", wf, .12, .15, w - .3, 1.55, .02, "#848a88")
    for k in range(5):
        m.panel("flat", wf, .25, .25 + k * .12, w - .6, .05, .03, "#565b59")
    # little concrete apron
    apr = shapely.LineString([P(-w / 2 - .3, 0)[:2], P(w / 2 + .3, 0)[:2]]).buffer(.9)
    m.drape("concrete", apr, .05, 2, "#c9c5bb")


def build(cell, m, lod):
    if lod:
        return                                    # nothing small at distance
    for pts, w, kind in PATHS:
        _worn(m, pts, w, kind, cell, lod)
    # clothes lines in two house yards
    _clothes_line(m, (-1774.5, 5606.5), (-1773.0, 5600.2), zsurf(-1773.7, 5603.0, cell))
    _clothes_line(m, (-1712.5, 5615.5), (-1711.0, 5609.0), zsurf(-1711.8, 5612.0, cell))
    # transformer hut in the yard between the houses and the footway
    _transformer(m, -1725.5, 5620.5, zsurf(-1725.5, 5620.5, cell), 160)


def place(cell):
    z = lambda x, y: zsurf(x, y, cell)
    # benches: one by the panel block staircase, one on the footway, one in the houses
    yield "furniture/bench", -1799.5, 5607.5, z(-1799.5, 5607.5), 245.0, 1.0
    yield "furniture/bench", -1740.5, 5630.5, z(-1740.5, 5630.5), 20.0, 1.0
    yield "furniture/bench", -1727.5, 5622.0, z(-1727.5, 5622.0), 115.0, 1.0
    # waste containers by the staircases of the panel block
    yield "furniture/container", -1797.7, 5608.3, z(-1797.7, 5608.3), -25.0, 1.0
    yield "furniture/container", -1795.9, 5607.4, z(-1795.9, 5607.4), -25.0, 1.0
    yield "furniture/container", -1753.0, 5619.0, z(-1753.0, 5619.0), 60.0, 1.0
    # single bins by the footway and the transformer
    yield "furniture/bin_steel", -1739.0, 5631.5, z(-1739.0, 5631.5), 0.0, 1.0
    yield "furniture/bin_steel", -1729.5, 5620.5, z(-1729.5, 5620.5), 0.0, 1.0
    # low shrubs along the panel block front and by the house doors (kit models, not cards)
    rs = rng(cell, "shrub")
    for x, y in [(-1776.5, 5604.0), (-1776.0, 5606.0), (-1725.0, 5606.0), (-1720.5, 5604.5), (-1698.8, 5605.5), (-1758.0, 5623.5)]:
        yield "trees/shrub_b", x, y, z(x, y), rs.uniform(0, 360), rs.uniform(.3, .45)