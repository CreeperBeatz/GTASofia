"""c39_22 - Suhata reka NW: the head of Парк Герена where the ground falls away into the
ravine. The little church "Св. Георги" (w312344297) keeps its own fenced yard at the north-west
corner; the 14-storey бл.22A closes the south below Тодорини кукли; between them a park of
worn footways, benches and a staircase down to the ravine.

Standalone file (no imports from other gen/cells files)."""
import math
import numpy as np
import shapely

from ks import Mesh, ground, rng

# ---- named sizes (metres) -------------------------------------------------
FENCE_H = 1.35        # iron fence on the church yard
FENCE_R = 0.025       # post radius
GATE_W = 3.0          # gap in the fence for the path
PATH_DZ = 0.09        # worn dirt above the 0.06 yard drape
PAV = 0.13            # paving drape
LAWN = 0.06           # grass drape
FERRAIL = "#4a4741"   # dark iron
CHURCH_C = (6045.55, 2986.1)
CH_U = (0.803, 0.596)   # along the church's long axis
CH_V = (0.593, -0.805)  # across it
CH_A, CH_B = 10.5, 7.8   # fence half-sizes around the church


def _fence(m, p, q, gate=False):
    """One run of iron fence: posts every 1.6 m, two rails. Skip the middle if gate."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = float(np.hypot(*(q - p)))
    n = max(1, round(L / 1.6))
    pts = [p + (q - p) * (i / n) for i in range(n + 1)]
    zs = [ground(*e) for e in pts]
    if gate:
        # two stub runs leaving GATE_W in the middle
        cut0, cut1 = .5 - GATE_W / 2 / L, .5 + GATE_W / 2 / L
        runs = [(0, cut0), (cut1, 1)]
    else:
        runs = [(0, 1)]
    for t0, t1 in runs:
        i0, i1 = round(t0 * n), round(t1 * n)
        for i in range(i0, i1 + 1):
            e, z = pts[i], zs[i]
            m.tube("metal_dark", [(e[0], e[1], z + .04), (e[0], e[1], z + FENCE_H)], FENCE_R, sides=5, color=FERRAIL)
        for h in (.45, FENCE_H - .12):
            rail = [(pts[i][0], pts[i][1], zs[i] + h) for i in range(i0, i1 + 1)]
            m.tube("metal_dark", rail, .016, sides=5, color=FERRAIL)


def _church_yard(m):
    cx, cy = CHURCH_C
    u, v = CH_U, CH_V
    def C(a, b): return (cx + a * u[0] + b * v[0], cy + a * u[1] + b * v[1])
    # corners: +u+v, -u+v, -u-v, +u-v ; the gate is in the -u (south-west, park) side
    c = [C(CH_A, CH_B), C(-CH_A, CH_B), C(-CH_A, -CH_B), C(CH_A, -CH_B)]
    _fence(m, c[0], c[1])
    _fence(m, c[1], c[2], gate=True)
    _fence(m, c[2], c[3])
    _fence(m, c[3], c[0])
    # worn path: gate to the church door, then on south-west into the park footways
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    m.ribbon("gravel", [(6037.1, 2979.8), (6035.8, 2972), (6036.0, 2958), (6037.5, 2944)], 1.8, z)
    # two soil flowerbeds flanking the gate
    for fx, fy, r in ((6034.8, 2976.5, 1.4), (6038.8, 2982.8, 1.4)):
        bed = shapely.Point(fx, fy).buffer(r, quad_segs=6)
        m.drape("soil", bed, dz=.10, step=1.0)


def build(cell, m, lod):
    if lod > 0:
        return                                    # far view keeps the plain ground
    _church_yard(m)


def place(cell):
    gp = lambda x, y: ground(x, y) + PAV
    gl = lambda x, y: ground(x, y) + LAWN
    out = [
        # church yard: benches near the gate and along the north-west wall, shrubs in the beds
        ("furniture/bench_iron", 6037.8, 2977.0, gl(6037.8, 2977.0), 225, 1.0),
        ("furniture/bench_iron", 6040.5, 2990.5, gl(6040.5, 2990.5), 135, 1.0),
        ("trees/shrub", 6034.8, 2976.5, gl(6034.8, 2976.5), 0, 1.0),
        ("trees/shrub_b", 6038.8, 2982.8, gl(6038.8, 2982.8), 0, 1.0),
        # park footways: benches along the paths, the last one looks at the ravine steps
        ("furniture/bench", 6130.0, 2931.0, gp(6130.0, 2931.0), 0, 1.0),
        ("furniture/bench", 6094.0, 2951.0, gp(6094.0, 2951.0), 160, 1.0),
        ("furniture/bench", 6148.0, 2921.0, gp(6148.0, 2921.0), 0, 1.0),
        ("furniture/bench", 6135.0, 2982.0, gp(6135.0, 2982.0), 90, 1.0),
        ("furniture/bin_steel", 6094.0, 2849.0, gp(6094.0, 2849.0), 0, 1.0),
        ("furniture/info_board", 6096.5, 2853.0, gp(6096.5, 2853.0), 180, 1.0),
        ("furniture/bin_steel", 6112.0, 2941.0, gp(6112.0, 2941.0), 0, 1.0),
        # бл.22A entrance footway below Тодорини кукли
        ("furniture/bike_rack", 6130.0, 2819.0, gp(6130.0, 2819.0), 90, 1.0),
        ("furniture/bin_steel", 6135.0, 2819.0, gp(6135.0, 2819.0), 0, 1.0),
        ("furniture/bench_iron", 6141.0, 2819.5, gp(6141.0, 2819.5), 270, 1.0),
        # shop by Гаврил Кръстевич
        ("furniture/bin_steel", 6186.0, 2816.0, gp(6186.0, 2816.0), 0, 1.0),
    ]
    return iter(out)