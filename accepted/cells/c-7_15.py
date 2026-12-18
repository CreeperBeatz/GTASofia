"""c-7_15 (Овча купел NW2): the little shop row on the service road, its gravel parking
with worn footpaths to the doors, the market canopy, and the lone village house to the
west with its yard fence and clothes line. Lod 1: nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = ("#9a9078", "#948a70", "#a09478", "#8e8568")
GRAVEL = ("#c4c0b8", "#b4b0a8", "#cecac2")
WOOD = "#8f7f63"
WIRE = "#6d6a63"


def _cut(cell, bx):
    """Union of every road surface (even one recorded in a neighbour cell) so that
    dirt drapes never lie on asphalt."""
    ls = []
    for rr in D.roads:
        if rr["kind"] == "steps":
            continue
        ln = LineString([tuple(p[:2]) for p in rr["pts"]])
        if ln.intersects(bx.buffer(2)):
            ls.append(ln.buffer(float(rr.get("width") or 4) / 2 + .2, cap_style=2))
    return unary_union(ls) if ls else None


def _track(m, r, a, b, bx, cut, w=1.8):
    """A worn dirt footpath: soil with a gravel core, gently crooked."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 3:
        return
    t = d / L; n = np.array([-t[1], t[0]])
    k = max(2, int(L / 5))
    pts = [tuple(a)] + [tuple(a + d * i / k + n * r.uniform(-.5, .5)) for i in range(1, k)] + [tuple(b)]
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .08, SOIL), ("gravel", w * .22, .105, GRAVEL)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty:
            continue
        parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in parts:
            if p.geom_type == "Polygon" and p.area >= .4:
                m.drape(mat, p, dz, 3, r.choice(tints))


def _bed(m, r, c, w=2.2, d=1.2):
    """A small fenced flower bed: soil patch with a low stone edge."""
    c = np.asarray(c, float)
    t = np.array([1.0, 0.0]); n = np.array([0.0, 1.0])
    ring = [tuple(c - t * w / 2 - n * d / 2), tuple(c + t * w / 2 - n * d / 2), tuple(c + t * w / 2 + n * d / 2), tuple(c - t * w / 2 + n * d / 2)]
    g = shapely.Polygon(ring)
    m.drape("soil", g, .10, 2, r.choice(SOIL))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        m.tube("stone", [(a[0], a[1], ground(a[0], a[1]) + .08), (b[0], b[1], ground(b[0], b[1]) + .08)], .06, 4, color="#a99d87")


def _fence(m, r, pts, h=1.1):
    """Low wooden yard fence: posts every ~2.2 m, two rails."""
    pts = [np.asarray(p, float) for p in pts]
    for a, b in zip(pts, pts[1:]):
        d = b - a; L = float(np.hypot(*d))
        if L < .3:
            continue
        npost = max(2, int(L / 2.2) + 1)
        for i in range(npost):
            p = a + d * i / (npost - 1)
            z = ground(p[0], p[1])
            m.tube("wood", [(p[0], p[1], z), (p[0], p[1], z + h)], .045, 4, color=WOOD)
        for v in (.45 * h, .92 * h):
            pp = [(p[0], p[1], ground(p[0], p[1]) + v) for p in (a, b)]
            m.tube("wood", pp, .03, 4, color="#a49377")


def _clothes(m, r, a, b, h=1.8):
    """Two wooden posts with a sagging line between."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = ground(a[0], a[1]), ground(b[0], b[1])
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(p[0], p[1], z), (p[0], p[1], z + h)], .05, 4, color=WOOD)
    mid = (a + b) / 2
    zm = ground(mid[0], mid[1]) + h - .15
    m.tube("metal_dark", [(a[0], a[1], za + h - .05), (mid[0], mid[1], zm), (b[0], b[1], zb + h - .05)], .008, 3, color=WIRE)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    bx = cell_box(cell)
    cut = _cut(cell, bx)

    # worn paths from the parking / service road to the shop doors
    _track(m, r, (-3046, 1407), (-3043, 1414), bx, cut, 1.6)
    _track(m, r, (-3067, 1409), (-3067, 1416), bx, cut, 1.6)
    _track(m, r, (-3094, 1403), (-3094.5, 1409.5), bx, cut, 1.5)
    _track(m, r, (-3060, 1404), (-3052, 1412), bx, cut, 1.4)

    # the village house to the west: yard fence on the open north side + clothes line
    _fence(m, r, [(-3184, 1409), (-3180, 1421), (-3172, 1423)])
    _clothes(m, r, (-3180, 1416), (-3176, 1418))
    _bed(m, r, (-3178, 1423))


def place(cell):
    r = rng(cell, "props")
    yield "furniture/container", -3058, 1412.5, ground(-3058, 1412.5) + .06, 15 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", -3050, 1409, ground(-3050, 1409) + .06, -10 + r.uniform(-15, 15), 1.0
    yield "furniture/trashbag", -3057.5, 1410.5, ground(-3057.5, 1410.5) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bench", -3054, 1404, ground(-3054, 1404) + .06, 90, 1.0
    yield "furniture/bench", -3079, 1408.5, ground(-3079, 1408.5) + .06, 120, 1.0
    yield "furniture/trashbag", -3049, 1408.5, ground(-3049, 1408.5) + .06, r.uniform(0, 360), 1.0
    yield "trees/fruit", -3181, 1414, ground(-3181, 1414) + .06, r.uniform(0, 360), .95
    yield "trees/shrub_b", -3169.5, 1422.5, ground(-3169.5, 1422.5) + .06, r.uniform(0, 360), .9
    yield "trees/shrub", -3052, 1409.8, ground(-3052, 1409.8) + .06, r.uniform(0, 360), .8