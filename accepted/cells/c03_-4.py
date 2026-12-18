"""Cell c03_-4, the eastern industrial end (old workshops, Buxton south slope).

Hand-made detail:
  * the Casa Verde restaurant (w1445814805) gets a small wooden terrace with
    parasol, tables and planters on its south-east facade;
  * the utility garage (w428808488) stands on bare ground with no road within
    reach, so it gets a gravel apron / drive clipped to this cell.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, cell_box, kit

# ------------------------------------------------------------------ helpers

def _ring(b):
    """Outline as a list of 2D points, counter-clockwise."""
    R = [tuple(p[:2]) for p in b["ring"]]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))
    return R if a > 0 else R[::-1]

def _edge_frame(b, i, at=None):
    """Point on stored ring edge i at `at` metres along it, with unit direction
    u along the edge and n pointing OUT of the building (either winding)."""
    R = [tuple(p[:2]) for p in b["ring"]]
    a = sum(R[k][0] * R[(k + 1) % len(R)][1] - R[(k + 1) % len(R)][0] * R[k][1] for k in range(len(R)))
    p, q = np.array(R[i], float), np.array(R[(i + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d)); u = d / L
    n = np.array([u[1], -u[0]]) if a > 0 else np.array([-u[1], u[0]])
    t = L / 2 if at is None else float(np.clip(at, 0.2, L - 0.2))
    return p + u * t, u, n, L

# ------------------------------------------------------------------ terrace kit

def _parasol(m, x, y, z, col):
    m.tube("metal", [(x, y, z), (x, y, z + 2.42)], 0.028, 6, "#8f9294")
    m.revolve("fabric", [(1.32, 2.04), (0.03, 2.44)], (x, y, z), 10, col)
    m.revolve("fabric", [(0.03, 2.40), (1.28, 2.00)], (x, y, z), 10, "#a89f8a")

def _table(m, x, y, z, col="#8d9294"):
    m.revolve("metal", [(0.30, 0.0), (0.30, 0.035), (0.055, 0.06), (0.055, 0.72),
                        (0.44, 0.735), (0.44, 0.765), (0.06, 0.765)], (x, y, z), 10, col)

def _chair(m, x, y, z, rot, col="#7c8890"):
    r = math.radians(rot); ca, sa = math.cos(r), math.sin(r)
    P = lambda du, dv: (x + du * ca - dv * sa, y + du * sa + dv * ca)
    m.box("plastic", (*P(0, 0), z + 0.43), (0.42, 0.42, 0.05), rot, col)
    m.box("plastic", (*P(-0.19, 0), z + 0.66), (0.05, 0.42, 0.42), rot, col)
    for s in (-1, 1):
        m.box("plastic", (*P(0.02, s * 0.19), z + 0.21), (0.36, 0.04, 0.40), rot, col)

def _planter(m, x, y, z, rot, L, lod, r):
    """Wood box with a clipped shrub (kit hedge) along its long axis."""
    m.box("wood", (x, y, z + 0.24), (L, 0.45, 0.48), rot, "#7d6547")
    a = math.radians(rot)
    e = [(x - math.cos(a) * (L / 2 - 0.10), y - math.sin(a) * (L / 2 - 0.10)),
         (x + math.cos(a) * (L / 2 - 0.10), y + math.sin(a) * (L / 2 - 0.10))]
    kit.hedge(m, e, [z + 0.36, z + 0.36], 0.38, lod, r, half=0.15)

# ------------------------------------------------------------------ entry point

def build(cell, m, lod):
    if lod > 1: return
    b = D.by_id

    # ---- Casa Verde terrace (restaurant door on edge 4, 1.42 m along it).
    # The facade bends into a notch just before the door, so the deck runs
    # from 1.0 m before the door to 3.4 m along it - never into the building.
    bw = b["w1445814805"]
    p, u, n, L = _edge_frame(bw, 4, 1.42)               # p = the door point
    length, depth = 4.4, 2.2
    tc = 1.18                                           # deck centre along the edge, from p
    c = p + u * tc + n * (depth / 2 + 0.12)
    z = float(ground(c[0], c[1]))
    rot = math.degrees(math.atan2(u[1], u[0]))
    W = lambda t, s: (float((p + u * t + n * s)[0]), float((p + u * t + n * s)[1]))
    m.box("wood", (c[0], c[1], z + 0.05), (length, depth, 0.16), rot, "#a98a5f")
    m.box("wood", (c[0], c[1], z - 0.07), (length - 0.12, depth - 0.12, 0.14), rot, "#6f5a3c", bottom=False)
    zd = z + 0.13
    x, y = W(2.3, 1.35)                        # table with parasol, door zone clear
    _table(m, x, y, zd)
    _parasol(m, x, y, zd, "#5f7a52")
    for cs in (-1, 1):
        cx, cy = W(2.3 + 0.62 * cs, 1.35)
        _chair(m, cx, cy, zd, rot + (180 if cs > 0 else 0), "#6d7a70")
    for t in (-0.78, 3.1):                     # planters at the deck ends
        _planter(m, *W(t, 0.42), zd, rot, 0.9, lod, rng("casa", "planter"))

    # ---- gravel apron around the garage (no road reaches it, so no drive)
    if lod == 0:
        g = Polygon(_ring(b["w428808488"])).buffer(2.4).intersection(cell_box(cell))
        if not g.is_empty:
            m.drape("gravel", g, 0.05, 2.0)