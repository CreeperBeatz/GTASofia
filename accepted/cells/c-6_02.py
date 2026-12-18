"""Courtyard life for c-6_02 (Karpuzitsa, the north half of the quarter between
Любляна and Средорек): worn gravel desire lines from the playground across the
panel-block court towards the parking and the block entrances, clotheslines in
the courts of the 1962 brick blocks and the house gardens, low wire fences
around two house yards, and a few benches under the trees by the paths.

Everything sits on ground(x, y); paths are thin (dz 4 cm) so they read as worn
dirt, not pavement. Sizes in metres."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import D, ground, rng

GRAVEL = "#c9c2b3"          # worn dirt, a touch lighter than the grass shade
CLOTH = ["#b9c4cc", "#c9b7a4", "#a8b0a0", "#c4c0b4", "#8f9aa8"]   # faded sheets
METAL = "#8d8e8a"
POST = "#6d6e6a"


def _path(m, pts, w=1.5, dz=.04, col=GRAVEL):
    """Worn desire line: thin gravel ribbon hugging the terrain."""
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + dz, color=col)


def _clothesline(m, a, b, r, lod=0):
    """Two steel posts, a sagging wire and a few faded garments between them."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z - .05), (p[0], p[1], z + 2.05)], .045, 5)
    h = max(za, zb) + 1.85
    t = np.linspace(0, 1, 9)
    wire = [(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, h - .16 * math.sin(math.pi * q)) for q in t]
    m.tube("metal", wire, .011, 4, caps=False)
    if lod: return
    L = math.dist(a, b)
    n = max(2, int(L / 2.6))
    for i in range(n):
        if r.random() < .25: continue
        t0 = (i + .18 + r.random() * .2) / n
        t1 = min(t0 + (.5 + r.random() * .35) / n, .97)
        w0 = .55 + r.random() * .3
        drop = .75 + r.random() * .35
        col = CLOTH[r.randrange(len(CLOTH))]
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        z0 = h - .16 * math.sin(math.pi * t0)
        z1 = h - .16 * math.sin(math.pi * t1)
        m.quad("fabric", (p0[0], p0[1], z0), (p1[0], p1[1], z1),
               (p1[0], p1[1], z1 - drop), (p0[0], p0[1], z0 - drop), color=col)
        m.quad("fabric", (p0[0], p0[1], z0 - drop), (p1[0], p1[1], z1 - drop),
               (p1[0], p1[1], z1), (p0[0], p0[1], z0), color=col)


_BAD = []
def _bad():
    """Everything the fence must not touch: neighbouring footprints (as the checker sees them)."""
    if not _BAD:
        from shapely import union_all
        from shapely.geometry import box
        near = box(*D.cells["c-6_02"]["bounds"]).buffer(30)
        _BAD.append(union_all([b.poly().buffer(.5) for b in D.buildings if b.poly().intersects(near)]))
    return _BAD[0]


def _fence(m, bid, out=2.2, gate=None, h=1.05, lod=0):
    """Low wire fence around a house yard: metal posts, three wires, a gate gap.
    Where a neighbour sits on the yard edge the fence simply stops."""
    ring = list(Polygon(D.by_id[bid].ring).buffer(out, join_style=1).exterior.coords)[:-1]
    gate = gate or ((ring[0][0] + ring[1][0]) / 2, (ring[0][1] + ring[1][1]) / 2)
    bad = _bad()
    pts = []
    n = len(ring)
    for i in range(n):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % n])
        k = max(1, int(np.linalg.norm(q - p) / 1.2))
        for j in range(k):
            pts.append(tuple(p + (q - p) * j / k))
    segs, cur = [], []
    for p in pts:
        if math.dist(p, gate) < 1.3 or bad.contains(Point(p)):
            if len(cur) > 1: segs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: segs.append(cur)
    wires = (.38, .72, 1.0) if not lod else (.7,)
    step = 2 if not lod else 4
    for seg in segs:
        for zz in wires:
            m.tube("metal", [(p[0], p[1], ground(*p) + zz) for p in seg], .012, 4, caps=False)
        if lod: continue
        for i in range(0, len(seg), step):
            p = seg[i]
            m.tube("metal_dark", [(p[0], p[1], ground(*p) - .05), (p[0], p[1], ground(*p) + h)], .03, 5)


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---- worn desire lines: playground -> panel court -> parking / entrances
    _path(m, [(-2884, -1094), (-2876, -1097), (-2868, -1100), (-2860, -1104), (-2852, -1108), (-2846, -1112)])
    _path(m, [(-2846, -1112), (-2850, -1117), (-2856, -1122), (-2864, -1126), (-2872, -1128)], w=1.3)
    _path(m, [(-2884, -1090), (-2886, -1085), (-2889, -1081)], w=1.2)
    _path(m, [(-2862, -1146), (-2868, -1140), (-2874, -1134)], w=1.2)     # parking w939 -> w343 court
    _path(m, [(-2924, -1160), (-2916, -1156), (-2908, -1152)], w=1.2)     # brick row court -> Средорек side
    # ---- clotheslines in the brick-block courts and house gardens
    _clothesline(m, (-2931, -1158), (-2921, -1156), r, lod)
    _clothesline(m, (-2948, -1086), (-2940, -1084), r, lod)
    _clothesline(m, (-2946, -1012), (-2936, -1010), r, lod)
    _clothesline(m, (-2848, -1035), (-2838, -1035), r, lod)
    # ---- low wire fence around one house yard, gate towards the street
    # (w301894755 straddles the c-6_02/c-6_03 border, so its yard fence is left to c-6_03)
    _fence(m, "w224207858", gate=(-2825.5, -1003.4), lod=lod)   # gap on the Иван Ведър side


def place(cell):
    z = lambda x, y: ground(x, y) + .02
    yield "furniture/bench", -2881.0, -1090.5, z(-2881, -1090.5), 250, 1.0     # playground edge, facing the sand
    yield "furniture/bench_iron", -2872.0, -1096.5, z(-2872, -1096.5), 300, 0.95
    yield "furniture/bench", -2858.5, -1104.0, z(-2858.5, -1104), 300, 1.0
    yield "furniture/bench_iron", -2849.5, -1110.5, z(-2849.5, -1110.5), 200, 0.95
    yield "furniture/bench", -2880.0, -1125.0, z(-2880, -1125), 20, 1.0         # w343 entrance
    yield "furniture/bench_iron", -2924.0, -1145.0, z(-2924, -1145), 255, 0.95   # brick row court, facing the clotheslines