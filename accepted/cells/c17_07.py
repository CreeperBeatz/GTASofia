"""c17_07: the north end of buil. Vitosha and the Kraishte tram corner: towers (23, Zabarde 1,
Vitosha 129), the 1960s blocks along the boulevard, the chitalishte, and the Ivan Vazov
memorial on the median of the boulevard. What the ground modules do not know: the paved
square around the memorial with planters and benches, the pavement terrace of the old
cafe "Starata Gospozha" (Vitosha 119) with its awning, and a few worn desire-lines
across the yard blocks. Standalone: nothing is imported from other cell files."""
import math
import numpy as np
from shapely.geometry import Point, LineString, box as sbox
from ks import Mesh, ground, rng, surfaces, cell_box

# ---- sizes (m)
PLANTER = 1.15        # planter box side at the memorial
PLANTER_H = 0.5       # planter box height
AWNING_D = 1.7        # cafe awning projection
AWNING_Z = 2.75       # awning top at the wall
TABLE_R = 0.38        # cafe table top radius

CAFE_A = (1757.4, -101.1)     # the west wall of Vitosha 119, from ...
CAFE_B = (1754.2, -112.4)     # ... to here (ring order, outward normal to the west)

CLOTH = ["#b0a89a", "#8a9aa8"]


def _z(cell, x, y):
    g = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        q = g.get(k)
        if q is not None and q.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _n_cafe():
    """Unit outward normal of the cafe wall (points west, to the boulevard)."""
    dx, dy = CAFE_B[0] - CAFE_A[0], CAFE_B[1] - CAFE_A[1]
    L = math.hypot(dx, dy)
    return np.array([dy / L, -dx / L])          # (-11.3, 3.2)/11.7 -> west-south-west


def build(cell, m, lod):
    if lod > 1:
        return
    step = 4 if lod == 0 else 8
    r = rng(17, "c17_07")

    # ---- worn gravel desire-lines -------------------------------------------------
    for p0, p1 in (((1683.5, -150.2), (1678.0, -155.0)),          # tram stop to Kraishte 1
                   ((1660.5, -146.5), (1655.0, -150.0)),          # second stop, into the yard
                   ((1740.0, -24.0), (1732.0, -30.0))):           # block 23 yard, to the retail
        m.drape("gravel", LineString([p0, p1]).buffer(1.0, cap_style=2, join_style=2), 0.02, step)

    # ---- memorial square on the boulevard median (Ivan Vazov, 1714 -167) ----------
    sq = [(1709.2, -172.3), (1717.6, -170.8), (1718.8, -162.8), (1710.6, -164.2)]
    m.drape("paving_slab", LineString(sq + [sq[0]]).buffer(0.4, join_style=2), 0.13, step)
    if lod == 0:
        for x, y in ((1710.2, -171.4), (1717.0, -170.2), (1711.4, -163.9), (1717.8, -163.4)):
            z = ground(x, y)
            m.box("stone", (x, y, z + PLANTER_H / 2), (PLANTER, PLANTER, PLANTER_H), 12, color="#b8b2a4")
            m.drape("soil", sbox(x - 0.45, y - 0.45, x + 0.45, y + 0.45), PLANTER_H - 0.06, 2)

    # ---- cafe terrace "Starata Gospozha", Vitosha 119 -----------------------------
    n = _n_cafe()
    deck = [(CAFE_A[0] - 0.2 * n[0], CAFE_A[1] - 0.2 * n[1]),
            (CAFE_B[0] - 0.2 * n[0], CAFE_B[1] - 0.2 * n[1]),
            (CAFE_B[0] - 3.4 * n[0], CAFE_B[1] - 3.4 * n[1]),
            (CAFE_A[0] - 3.4 * n[0], CAFE_A[1] - 3.4 * n[1])]
    m.drape("paving_slab", LineString(deck + [deck[0]]).buffer(0.3, join_style=2), 0.13, step)
    if lod == 0:
        # awning over the wall: top edge on the wall, outer edge lower and out
        za, zb = ground(*CAFE_A), ground(*CAFE_B)
        a0 = np.array(CAFE_A) + (np.array(CAFE_B) - np.array(CAFE_A)) * 0.06
        a1 = np.array(CAFE_A) + (np.array(CAFE_B) - np.array(CAFE_A)) * 0.94
        t0, t1 = a0 + n * AWNING_D, a1 + n * AWNING_D
        m.quad("fabric", (*t0, za + AWNING_Z - 0.35), (*t1, zb + AWNING_Z - 0.35),
               (*a1, za + AWNING_Z), (*a0, za + AWNING_Z), color="#7c4a3e")
        m.quad("fabric", (*t0, za + AWNING_Z - 0.5), (*t1, zb + AWNING_Z - 0.5),
               (*t1, zb + AWNING_Z - 0.35), (*t0, za + AWNING_Z - 0.35), color="#6e4238")
        # three round tables with two stools each, on the deck
        for u, v in ((0.22, 1.9), (0.5, 2.1), (0.78, 1.85)):
            p = np.array(CAFE_A) + (np.array(CAFE_B) - np.array(CAFE_A)) * u + n * v
            z = ground(p[0], p[1]) + 0.13
            m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + 0.72)], 0.035, 6)
            m.revolve("metal", [(0, 0), (TABLE_R, 0.0), (TABLE_R, 0.045), (0, 0.05)], (p[0], p[1], z + 0.72), 10, color="#8f9294")
            for s in (-1, 1):
                q = p + n * (0.55 * s) + (np.array([n[1], -n[0]])) * 0.15
                m.box("metal", (q[0], q[1], z + 0.23), (0.32, 0.32, 0.05), 0, color="#6e7274")
                m.tube("metal_dark", [(q[0], q[1], z), (q[0], q[1], z + 0.44)], 0.03, 5)
        # A-frame menu board near the door
        p = np.array(CAFE_A) + (np.array(CAFE_B) - np.array(CAFE_A)) * 0.1 + n * 0.9
        z = ground(p[0], p[1]) + 0.13
        m.box("wood", (p[0], p[1], z + 0.4), (0.55, 0.06, 0.8), 20, color="#4a5d43")
        m.box("wood", (p[0] + 0.12, p[1] + 0.1, z + 0.4), (0.55, 0.06, 0.8), -160, color="#4a5d43")


def place(cell):
    out = []
    z = lambda x, y: _z(cell, x, y)
    # memorial square: iron benches facing the statue, a bin, shrubs in the planters
    for x, y, rot in ((1711.2, -169.6, 45), (1716.6, -165.2, 225), (1713.0, -163.6, 20)):
        out.append(("furniture/bench_iron", x, y, z(x, y), rot, 0.95))
    out.append(("furniture/bin_steel", 1715.4, -168.8, z(1715.4, -168.8), 0, 1))
    for x, y in ((1710.2, -171.4), (1717.0, -170.2), (1711.4, -163.9), (1717.8, -163.4)):
        out.append(("trees/shrub", x, y, ground(x, y) + 0.44, 0, 0.3))
    # cafe terrace benches
    for x, y, rot in ((1752.3, -106.2, 250), (1749.6, -111.0, 250)):
        out.append(("furniture/bench", x, y, z(x, y), rot, 0.92))
    # benches by the two tram stops on Kraishte
    for x, y, rot in ((1684.5, -151.2, 90), (1664.0, -137.6, 90)):
        out.append(("furniture/bench_iron", x, y, z(x, y), rot, 0.95))
    # block 23 corner and the kindergarten yard (Vitosha 111)
    out.append(("furniture/bench_iron", 1744.5, -24.5, z(1744.5, -24.5), 200, 0.95))
    out.append(("furniture/bench", 1776.0, -66.0, z(1776.0, -66.0), 180, 0.92))
    return out
