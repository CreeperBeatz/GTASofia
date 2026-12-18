"""c-6_15 (Овча купел NW2): the 8-floor panel on бул. Президент Линкълн with its back-yard
bins, the 1956 block behind its wall, and the village north of the boulevard: worn dirt
tracks between the houses along the service road and Монтевидео, yard fences, clothes
lines. Lod 1: nothing."""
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


def _track(m, r, a, b, bx, cut, w=1.8):
    """A worn dirt footpath: soil with a gravel core, gently crooked."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 3:
        return
    t = d / L; n = np.array([-t[1], t[0]])
    k = max(2, int(L / 6))
    pts = [tuple(a)] + [tuple(a + d * i / k + n * r.uniform(-.7, .7)) for i in range(1, k)] + [tuple(b)]
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .08, SOIL), ("gravel", w * .22, .105, GRAVEL)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty:
            continue
        parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in parts:
            if p.geom_type == "Polygon" and p.area >= .5:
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


def _fence(m, r, pts, h=1.0):
    """Low wire yard fence: metal posts, three wires."""
    pts = [np.asarray(p, float) for p in pts]
    for a, b in zip(pts, pts[1:]):
        d = b - a; L = float(np.hypot(*d))
        if L < .3:
            continue
        npost = max(2, int(L / 2.6) + 1)
        for i in range(npost):
            p = a + d * i / (npost - 1)
            z = ground(p[0], p[1])
            m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + h)], .03, 4, color=WIRE)
        for v in (.35 * h, .68 * h, .95 * h):
            m.tube("metal_dark", [(a[0], a[1], ground(a[0], a[1]) + v), (b[0], b[1], ground(b[0], b[1]) + v)], .012, 3, color=WIRE)


def _clothes(m, r, a, b, h=1.8):
    """Two wooden posts with a sagging line between."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = ground(a[0], a[1]), ground(b[0], b[1])
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(p[0], p[1], z), (p[0], p[1], z + h)], .05, 4, color=WOOD)
    mid = (a + b) / 2
    zm = ground(mid[0], mid[1]) + h - .15
    m.tube("metal_dark", [(a[0], a[1], za + h - .05), (mid[0], mid[1], zm), (b[0], b[1], zb + h - .05)], .008, 3, color=WIRE)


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


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    bx = cell_box(cell)
    cut = _cut(cell, bx)

    # worn tracks from the service road / Монтевидео to the village doors
    _track(m, r, (-2903, 1467), (-2890, 1469), bx, cut, 2.2)
    _track(m, r, (-2922, 1520), (-2884, 1519), bx, cut, 2.2)
    _track(m, r, (-2928, 1545), (-2925, 1556), bx, cut)
    _track(m, r, (-2933, 1566), (-2944, 1574), bx, cut)
    _track(m, r, (-2846, 1551), (-2839, 1554), bx, cut, 1.6)

    # yard fences and clothes lines in the village
    _fence(m, r, [(-2888, 1463), (-2878, 1465), (-2872, 1467)])
    _fence(m, r, [(-2884, 1594), (-2883.5, 1599)])
    _fence(m, r, [(-2874.5, 1585.5), (-2861.5, 1585.5)])
    _clothes(m, r, (-2885, 1463), (-2878, 1464.5))
    _clothes(m, r, (-2868, 1585), (-2862, 1586.5))
    _clothes(m, r, (-2872, 1514), (-2864, 1515))
    _bed(m, r, (-2880, 1464))


def place(cell):
    r = rng(cell, "props")
    # bins behind the panel block
    yield "furniture/container", -2910, 1455, ground(-2910, 1455) + .06, 30 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", -2916, 1453, ground(-2916, 1453) + .06, 20 + r.uniform(-15, 15), 1.0
    yield "furniture/trashbag", -2908, 1453, ground(-2908, 1453) + .06, r.uniform(0, 360), 1.0
    # warehouse and garage fronts
    yield "furniture/container_green", -2941, 1570, ground(-2941, 1570) + .06, -30 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", -2830, 1546, ground(-2830, 1546) + .06, r.uniform(-15, 15), 1.0
    # a bench on Монтевидео by the corner house
    yield "furniture/bench", -2812, 1567, ground(-2812, 1567) + .06, 40, 1.0
    yield "trees/shrub", -2812, 1569.5, ground(-2812, 1569.5) + .06, r.uniform(0, 360), 1.0
    # a shrub in the village by the service road
    yield "trees/shrub", -2852, 1597, ground(-2852, 1597) + .06, r.uniform(0, 360), .9