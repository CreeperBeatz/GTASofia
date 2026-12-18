"""Place details for c-6_03 (Karpuzitsa south: the children's-lung-hospital
campus, the Борован house row and the ruined block by бул. Никола Петков):
a paved forecourt along the hospital's Евлия Челеби facade, a worn gravel path
around the campus lawn to the gate by the street, benches, the old boiler-house
stack at the "tower" point, clotheslines in the Борован gardens, and a sheet-metal
hoard around the abandoned block. Sizes in metres."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import D, ground, rng

PAVE = "#cfc9bd"
GRAVEL = "#c9c2b3"
CONC = "#b8b4aa"
CLOTH = ["#b9c4cc", "#c9b7a4", "#a8b0a0", "#c4c0b4"]
METAL = "#8d8e8a"
SHEET = "#9a9c98"
POST = "#6d6e6a"

# forecourt along edge 7 of w231305503 (37.5 m facade, Evliya Челеби side)
FORE_A = (-2893.3, -826.8)
FORE_B = (-2917.2, -855.6)


def _path(m, pts, w=1.5, dz=.04, col=GRAVEL):
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + dz, color=col)


def _clothesline(m, a, b, r, lod=0):
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z - .05), (p[0], p[1], z + 2.05)], .045, 5)
    h = max(za, zb) + 1.85
    t = np.linspace(0, 1, 9)
    m.tube("metal", [(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, h - .16 * math.sin(math.pi * q)) for q in t], .011, 4, caps=False)
    if lod: return
    n = max(2, int(math.dist(a, b) / 2.6))
    for i in range(n):
        if r.random() < .25: continue
        t0 = (i + .18 + r.random() * .2) / n
        t1 = min(t0 + (.5 + r.random() * .35) / n, .97)
        drop = .75 + r.random() * .35
        col = CLOTH[r.randrange(len(CLOTH))]
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        z0, z1 = h - .16 * math.sin(math.pi * t0), h - .16 * math.sin(math.pi * t1)
        m.quad("fabric", (p0[0], p0[1], z0), (p1[0], p1[1], z1), (p1[0], p1[1], z1 - drop), (p0[0], p0[1], z0 - drop), color=col)
        m.quad("fabric", (p0[0], p0[1], z0 - drop), (p1[0], p1[1], z1 - drop), (p1[0], p1[1], z1), (p0[0], p0[1], z0), color=col)


def _stack(m, x, y):
    """The old hospital boiler stack: tapered concrete shaft on a square plinth."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .12), (3.0, 3.0, .5))
    m.revolve("concrete", [(1.15, .3), (.9, .6), (.78, 5.5), (.66, 10.8), (.60, 11.5), (.70, 11.65), (.70, 11.95), (.48, 11.95)],
              (x, y, z), 14)
    m.polygon("metal_dark", [(x + .48 * math.cos(a), y + .48 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], z=z + 11.9)


def _hoard(m, bid, out=1.7, lod=0):
    """Site hoard of dented metal sheets around the abandoned block, gate gap south."""
    ring = list(Polygon(D.by_id[bid].ring).buffer(out, join_style=1).exterior.coords)[:-1]
    gate = (-2809.4, -819.6)
    pts = []
    n = len(ring)
    for i in range(n):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % n])
        k = max(1, int(np.linalg.norm(q - p) / 1.1))
        pts += [tuple(p + (q - p) * j / k) for j in range(k)]
    r = rng(bid, "hoard")
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        if math.dist(p, gate) < 1.4 or math.dist(q, gate) < 1.4: continue
        zp, zq = ground(*p), ground(*q)
        h = 1.75 + r.uniform(-.06, .06)
        m.quad("metal", (p[0], p[1], zp - .05), (q[0], q[1], zq - .05), (q[0], q[1], zq + h), (p[0], p[1], zp + h), color=SHEET)
        m.quad("metal", (p[0], p[1], zp + h), (q[0], q[1], zq + h), (q[0], q[1], zq - .05), (p[0], p[1], zp - .05), color=SHEET)
        if not lod and i % 2 == 0:
            m.tube("metal_dark", [(p[0], p[1], zp - .05), (p[0], p[1], zp + h + .1)], .04, 5)


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---- hospital forecourt: paving slabs 2 cm above the sidewalk, wall to kerb
    m.ribbon("paving_slab", [FORE_A, FORE_B], 2.6, lambda xs, ys: ground(xs, ys) + .15, color=PAVE)
    # ---- worn gravel path around the campus lawn, gate end by the street
    _path(m, [(-2892, -826.5), (-2884, -826), (-2877, -830), (-2874, -836), (-2872, -842), (-2870, -848),
              (-2862, -850), (-2854, -851), (-2846, -852), (-2840, -853), (-2836, -854)], w=1.4)
    _path(m, [(-2870, -848), (-2872, -854), (-2876, -860)], w=1.1)          # spur to the west lawn
    # ---- boiler stack at the tower point, across бул. Никола Петков
    _stack(m, -2831.48, -853.49)
    m.ribbon("concrete", [(-2831.48, -856.2), (-2831.48, -851.0)], 2.6, lambda xs, ys: ground(xs, ys) + .08, color=CONC)
    # ---- clotheslines in the Борован gardens
    _clothesline(m, (-2930, -965), (-2920, -965), r, lod)
    _clothesline(m, (-2942.5, -996), (-2936.5, -995), r, lod)
    # ---- hoard around the ruins
    _hoard(m, "w456249865", lod=lod)


def place(cell):
    z = lambda x, y: ground(x, y) + .02
    yield "furniture/bench", -2905.2, -841.2, z(-2905.2, -841.2), 130, 1.0     # forecourt, facing the entrance
    yield "furniture/bench_iron", -2913.6, -851.3, z(-2913.6, -851.3), 130, 0.95
    yield "furniture/bench", -2872.0, -843.5, z(-2872, -843.5), 60, 1.0        # lawn path bend
    yield "furniture/bench_iron", -2847.0, -855.0, z(-2847, -855), 40, 0.95    # campus gate end
    yield "furniture/bench", -2829.5, -856.0, z(-2829.5, -856), 320, 1.0       # by the stack
    yield "furniture/bench", -2872.0, -996.0, z(-2872, -996), 10, 0.95         # restaurant front, Борован