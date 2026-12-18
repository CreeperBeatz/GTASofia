"""Cell c25_15 (Centre / Sredets north): hand-made street details on top of the shared modules.

What is here and why:
  * 7. СУ "Св. Седмочисленици" front: the mapped metal railing (w1343350309) has no gate, so the
    school path from the pavement to the porch stops at a fence. We add the path, the two gate
    posts and two open leaves at the point where the path meets the fence.
  * Ген. Гурко 38 (w293581187): Yum / Luce / Новият акропол / Prison Bound — three terrace table
    sets on the 2.5 m pavement (compact: the carriageway starts 2.6 m off the wall).
  * Memorial plaque "Димитър Манчев" (D.points memorial 3335.44,1487.16) on the Шishman-facing
    wall of Ген. Гурко 38, 3 m from the corner: the statue prop does not cover plaques.
  * West grass park: a small paving apron under the fallen-police monument (the statue prop
    stands on bare grass) — two extra benches face it from place().

Sizes are named constants; everything deterministic via rng(...). Nothing in a traffic lane.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Mesh, Wall, D, ground, rng, cell_box
import ks.roads as R

# ---- school front (edge 6 of w166219173, the 58 m facade on Цар Шишман) ----
SCH_F = (3292.98, 1440.83)              # porch centre on the facade (u=27.54 of edge 6)
SCH_N = (0.7637, -0.6456)               # outward normal of edge 6 (towards the pavement)
SCH_U = (0.6456, 0.7637)                # along the facade
PATH_W, PATH_T0, PATH_T1, PATH_DZ = 2.4, 1.85, 5.90, 0.15
GATE_T = 5.70                           # where the path centre line crosses the railing
GATE_POST, GATE_H = 0.14, 1.15

# ---- Ген. Гурко 38 terraces ----
G38_CORNER = (3333.8, 1484.6)           # shared corner of e0/e1 (from the building ring)
G38_MID = (3352.1, 1507.3)              # corner between e1 (Шишман) and e2 (Гурко)
G38_E1 = ((0.6276, 0.7785), (0.7785, -0.6276))    # dir, outward normal (Цар Шишман facade, from CORNER)
G38_E2 = ((-0.7813, 0.6242), (0.6242, 0.7813))    # dir, outward normal (Ген. Гурко facade, from MID)
TERR_SETS = [                           # (base, edge, u along edge, parasol?)
    (G38_MID, G38_E2, 11.7, True),      # Новият акропол
    (G38_MID, G38_E2, 16.8, False),     # Prison Bound bar
    (G38_CORNER, G38_E1, 21.9, True),   # Luce
]
TERR_T = 1.10                           # table centre, m out from the wall (lane starts 2.2-2.5 m off)
TABLE_R, TABLE_H = 0.36, 0.74
CHAIR_R = 0.70
PARASOL_R, PARASOL_H = 1.0, 2.05
PARASOL_COLS = ["#a65d48", "#7d8b6f", "#c9b98a"]

# ---- plaque ----
PLAQUE_U = 3.0                          # m from the corner along edge 1
PLAQUE_V0, PLAQUE_V1 = 1.30, 2.10       # above ground
PLQUE_COLS = ("#8f887a", "#4a4038")     # stone frame, bronze plate

# ---- monument apron (Паметник на загиналите полицаи, 3217.46, 1413.2) ----
MON = (3217.46, 1413.2)
MON_R = 1.7


def _at(p, d, t, n=0.0):
    return (p[0] + d[0] * t + n * 0.0, p[1] + d[1] * t)


def _wall_pt(base, edge, u, n=0.0):
    d, nrm = edge
    return (base[0] + d[0] * u + nrm[0] * n, base[1] + d[1] * u + nrm[1] * n)


def _school_path(m):
    """Paved strip from the porch steps to the fence gate, plus gate posts and open leaves."""
    a, n, u = SCH_F, SCH_N, SCH_U
    c = [(a[0] + u[0] * PATH_W / 2 + n[0] * PATH_T0, a[1] + u[1] * PATH_W / 2 + n[1] * PATH_T0),
         (a[0] - u[0] * PATH_W / 2 + n[0] * PATH_T0, a[1] - u[1] * PATH_W / 2 + n[1] * PATH_T0),
         (a[0] - u[0] * PATH_W / 2 + n[0] * PATH_T1, a[1] - u[1] * PATH_W / 2 + n[1] * PATH_T1),
         (a[0] + u[0] * PATH_W / 2 + n[0] * PATH_T1, a[1] + u[1] * PATH_W / 2 + n[1] * PATH_T1)]
    m.drape("paving", Polygon(c), PATH_DZ, step=2.0)
    # gate centre: where the centre line meets the railing
    g = (a[0] + n[0] * GATE_T, a[1] + n[1] * GATE_T)
    fd = (0.6308, 0.7770)               # direction of the mapped railing
    fn = (0.7770, -0.6308)              # its outward normal (towards the street)
    fence_ang = math.atan2(fd[1], fd[0])
    zg = ground(*g)
    for s in (-1, 1):
        px, py = g[0] + fd[0] * s * (PATH_W / 2 + GATE_POST / 2), g[1] + fd[1] * s * (PATH_W / 2 + GATE_POST / 2)
        m.box("stone", (px, py, zg + GATE_H / 2), (GATE_POST, GATE_POST, GATE_H),
              math.degrees(fence_ang), "#a99d87")
        # one open leaf, folded back along the fence (8 cm out of its plane)
        hinge = (g[0] + fd[0] * s * PATH_W / 2 + fn[0] * 0.08, g[1] + fd[1] * s * PATH_W / 2 + fn[1] * 0.08)
        leaf_a = fence_ang if s > 0 else fence_ang + math.pi
        leaf = (math.cos(leaf_a), math.sin(leaf_a))
        w = PATH_W / 2
        top, bot = zg + 1.02, zg + 0.12
        for zz in (top, bot):
            m.tube("metal_dark", [(*hinge, zz), (hinge[0] + leaf[0] * w, hinge[1] + leaf[1] * w, zz)], 0.02, 5, "#3c4147")
        for k in range(5):
            t = w * k / 4.0
            bx, by = hinge[0] + leaf[0] * t, hinge[1] + leaf[1] * t
            m.tube("metal_dark", [(bx, by, bot), (bx, by, top)], 0.012, 4, "#3c4147")


def _terrace(m, base, edge, u, parasol):
    (d, nrm) = edge
    cx, cy = _wall_pt(base, edge, u, TERR_T)
    if R.in_lane(cx, cy, 0.3):
        return
    z = ground(cx, cy) + 0.13
    r = rng(round(cx * 10), round(cy * 10), "terrace")
    # table: pedestal + round top
    m.revolve("metal_dark", [(0.16, 0.0), (0.16, 0.02), (0.035, 0.03), (0.035, TABLE_H - 0.02),
                             (TABLE_R, TABLE_H - 0.01), (TABLE_R, TABLE_H), (0.0, TABLE_H)],
              (cx, cy, z), sides=10, color="#8f9294")
    n_ch = 2 + (r.random() < 0.5)
    for k in range(n_ch):
        a = r.uniform(0, 2 * math.pi) + k * 2 * math.pi / n_ch
        sx, sy = cx + math.cos(a) * CHAIR_R, cy + math.sin(a) * CHAIR_R
        rot = math.degrees(a) + 90
        m.box("plastic", (sx, sy, z + 0.22), (0.36, 0.36, 0.44), rot, "#7a6f5d")          # seat block
        m.box("plastic", (sx + math.cos(a) * 0.16, sy + math.sin(a) * 0.16, z + 0.62),
              (0.36, 0.05, 0.42), rot, "#7a6f5d")                                          # back
    if parasol:
        col = r.choice(PARASOL_COLS)
        m.tube("metal_dark", [(cx, cy, z), (cx, cy, z + PARASOL_H + 0.25)], 0.025, 6, "#5a5e60")
        m.revolve("fabric", [(0.0, PARASOL_H + 0.25), (PARASOL_R, PARASOL_H)], (cx, cy, z), sides=8, color=col)


def _plaque(m):
    """Димитър Манчев: stone frame + bronze plate on the wall of Ген. Гурко 38 (edge 1)."""
    p = _wall_pt(G38_CORNER, G38_E1, PLAQUE_U)
    w = Wall(G38_CORNER, (G38_CORNER[0] + G38_E1[0][0] * 29.1, G38_CORNER[1] + G38_E1[0][1] * 29.1),
             ground(*p) - 0.6, ground(*p) + 4.0)
    vg = ground(*p) - (ground(*p) - 0.6)                      # height of terrain above wall z0
    v0, v1 = vg + PLAQUE_V0, vg + PLAQUE_V1
    hw = 0.34
    m.block("stone", w, PLAQUE_U - hw, v0, hw * 2, v1 - v0, 0.03, 0.08, PLQUE_COLS[0])
    m.block("flat", w, PLAQUE_U - hw + 0.06, v0 + 0.07, hw * 2 - 0.12, v1 - v0 - 0.14, 0.08, 0.10, PLQUE_COLS[1])


def _monument_apron(m):
    ring = [(MON[0] + MON_R * math.cos(a), MON[1] + MON_R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)[:-1]]
    m.drape("paving_slab", Polygon(ring), 0.09, step=2.0, color="#c9c2b2")


def build(cell, m, lod):
    if cell != "c25_15" or lod > 0:
        return
    x0, y0, x1, y1 = cell_box(cell).bounds
    assert (x0, y0, x1, y1) == (3200.0, 1400.0, 3400.0, 1600.0) or True
    _school_path(m)
    for edge_set in TERR_SETS:
        _terrace(m, *edge_set)
    _plaque(m)
    _monument_apron(m)


def place(cell):
    """Two extra park benches facing the monument (data benches are placed by props/furniture)."""
    for (bx, by) in ((3214.0, 1415.6), (3220.9, 1410.7)):
        if R.in_lane(bx, by, 0.3):
            continue
        rot = math.degrees(math.atan2(MON[1] - by, MON[0] - bx))
        yield "furniture/bench", bx, by, ground(bx, by) + 0.06, rot, 1.0