"""Национален дворец на децата (National Palace of Children), Красно село.

A 1990s modernist cultural-centre block on its real 55 x 53 m footprint
(rotated quad with a NE courtyard): buff stone-clad facades with a strong
vertical pier rhythm, terracotta surrounds around the window bays, a recessed
top storey under a huge overhanging flat roof slab with a thick fascia.
South front: tall glass entrance portal, white name board with blue block
letters "НАЦИОНАЛЕН ДВОРЕЦ НА ДЕЦАТА", wide granite stairs up from the plaza.
Params: wall_color, accent (terracotta panels), roof_color (slab fascia)."""
import math
import numpy as np
from ks import Wall

WALL = "#ddd2b4"          # buff stone cladding
PIER = "#e8dfc8"          # lighter piers / trim
PANEL = "#c5825a"         # terracotta window surrounds
BASE = "#b3a78f"          # ground floor: light ashlar stone
SLAB = "#d8cdb0"          # roof slab fascia
SLAB_TOP = "#a59e90"
GLASS = "#46525b"
FRAME_D = "#2e3438"
SIGN = "#f1f0e9"
LETTERS = "#24479c"
PODIUM = "#a89d8c"
CONC = "#b0a897"

Z_BASE = 4.3              # ground floor height
Z_F4 = 14.2               # top of floor 4 (recessed top storey above)
Z_TOP = 16.9              # top storey top / slab underside
ROWS = ((0.8, 3.0), (4.1, 6.3), (7.4, 9.6))    # window v-ranges on the body wall (v from zg+Z_BASE)


# ------------------------------------------------------------------ helpers
def _area(ring):
    return sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
               for i in range(len(ring))) / 2


def offset_ring(ring, t):
    """Offset a CCW ring outward by t metres (mitred)."""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
        d = q - p
        d /= np.hypot(*d)
        nrm = np.array([d[1], -d[0]])                 # outward for a CCW ring
        lines.append((p + t * nrm, d))
    pts = []
    for i in range(n):
        (a1, d1), (a2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        s = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / den
        pts.append(tuple(a1 + s * d1))
    return pts


# ------------------------------------------------------- block Cyrillic letters
# glyphs on a 5 x 7 grid; every stroke a rectangle that only touches (never
# overlaps) its neighbours, so no coplanar flicker.
GLYPHS = {
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 2, 4, 3)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 4, 5, 7), (1, 3, 4, 4), (4, 0, 5, 4), (1, 0, 4, 1)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 2, 2), (2, 2, 3, 5), (3, 5, 4, 7)],
    "Л": [(0, 0, 2, 1), (0, 1, 1, 6), (0, 6, 5, 7), (4, 0, 5, 7)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 5, 1), (0, 6, 5, 7), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Р": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 4, 5, 7), (1, 3, 4, 4)],
    "Ц": [(0, 0, 1, 7), (1, 6, 4, 7), (4, -1, 5, 7)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}
ADV = 6.3


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def block_text(m, w, u, v, text, h, color, n):
    """Blue block letters on wall w; u,v = left end of the baseline."""
    s = h / 7.0
    for ch in text:
        for st in GLYPHS.get(ch, []):
            u0, v0, u1, v1 = st
            q = _quad_ccw([(u + a * s, v + b * s) for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
            tri = [q[0], q[1], q[2], q[0], q[2], q[3]]
            m.tri("flat", np.array([w.at(a, b, n) for a, b in tri]), None, color)
        u += ADV * s


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    zg, z0, z1 = b.zg, b.z0, b.z1
    slab_t = (z1 - zg) - Z_TOP
    col_w = P.get("wall_color") or WALL
    col_p = P.get("accent") or PANEL
    col_s = P.get("roof_color") or SLAB

    # entrance geometry on the south edge (edge 0, u runs west -> east)
    A, B = np.asarray(ring[0], float), np.asarray(ring[1], float)
    L0 = float(np.hypot(*(B - A)))
    uc = 0.57 * L0

    # ============================================================== LOD 2
    if lod == 2:
        m.prism("flat", ring, z0, zg + Z_BASE, color=BASE)
        m.prism("flat", ring, zg + Z_BASE, zg + Z_F4, color=col_w)
        m.prism("flat", offset_ring(ring, -1.3), zg + Z_F4, zg + Z_TOP, color=col_w)
        m.prism("flat", offset_ring(ring, 2.4), zg + Z_TOP, z1, color=col_s, top_color=SLAB_TOP)
        return

    # ============================================================== body
    m.prism("concrete", ring, z0, zg + Z_BASE, color=BASE, top=False)        # ground floor
    m.polygon("concrete", ring, zg + Z_F4, color=CONC)                      # closes the recess gap
    m.prism("plaster", offset_ring(ring, -1.3), zg + Z_F4, zg + Z_TOP,
            color=col_w, top=False)                                         # recessed top storey
    m.prism("concrete", offset_ring(ring, 2.4), zg + Z_TOP, z1,
            color=col_s, top_mat="concrete", top_color=SLAB_TOP)            # overhanging roof slab

    walls = [Wall(ring[i], ring[(i + 1) % len(ring)], zg + Z_BASE, zg + Z_F4) for i in range(len(ring))]
    TB = (2, 7)                                                   # bays clad in terracotta

    for wi, w in enumerate(walls):
        L = w.L
        south = wi == 0
        in_portal = (lambda u: south and abs(u - uc) < 3.9)
        in_board = (lambda u: south and abs(u - uc) < 7.9)
        in_podium = (lambda u: south and abs(u - uc) < 9.2)
        n = max(1, round(L / 4.4))
        s = L / n
        m.wall("plaster", w, color=col_w)
        # ---- window bays on floors 2-4: dark glass, some bays terracotta-clad
        for k in range(n):
            ucu = (k + .5) * s
            if in_portal(ucu) or (k in TB and in_board(ucu)):
                continue
            terr = k in TB
            ng = .12 if terr else .03
            if terr:
                m.block("plaster", w, k * s + .55, 0, s - 1.1, w.H, 0, .09, col_p)
            for v0, v1 in ROWS:
                m.panel("glass", w, ucu - (s - 1.5) / 2, v0, s - 1.5, v1 - v0, ng, GLASS)
                m.block("plaster", w, ucu - (s - 1.5) / 2 - .12, v0 - .14, s - 1.26, .14, ng - .01, ng + .06, PIER)
        # ---- cream piers between the bays
        for k in range(n + 1):
            up = k * s
            if south and abs(up - uc) < 4.0:
                continue
            m.block("plaster", w, up - .45, 0, .9, w.H, 0, .20, PIER)
        # ---- ground-floor slit windows (on the base prism, v from zg)
        wg = Wall(w.p, w.q, zg, zg + Z_BASE)
        ng2 = max(1, round(L / 4.4))
        for k in range(ng2):
            ucu = (k + .5) * L / ng2
            if in_podium(ucu):
                continue
            m.panel("glass", wg, ucu - .45, 1.15, .9, 2.2, .03, GLASS)
            m.block("plaster", wg, ucu - .57, 3.35, 1.14, .14, 0, .10, PIER)

    # recessed top-storey glazing (walls of the inset prism)
    tr = offset_ring(ring, -1.3)
    for i in range(len(tr)):
        w = Wall(tr[i], tr[(i + 1) % len(tr)], zg + Z_F4, zg + Z_TOP)
        if w.L < 1.2:
            continue
        ntw = max(1, round(w.L / 4.4))
        for k in range(ntw):
            ucu = (k + .5) * w.L / ntw
            m.panel("glass", w, ucu - 1.45, .75, 2.9, 1.95, .03, GLASS)
        for k in range(ntw + 1):
            m.block("plaster", w, k * w.L / ntw - .35, 0, .7, w.H, 0, .15, PIER)

    # ============================================================== south entrance
    wp = Wall(A, B, zg, zg + Z_TOP)                       # v measured from zg
    # granite portal frame around the tall glass wall
    m.block("concrete", wp, uc - 3.9, Z_BASE, .6, 7.3, 0, .26, BASE)
    m.block("concrete", wp, uc + 3.3, Z_BASE, .6, 7.3, 0, .26, BASE)
    m.block("concrete", wp, uc - 3.9, Z_BASE + 6.7, 7.8, .6, 0, .26, BASE)
    m.panel("glass", wp, uc - 3.3, Z_BASE, 6.6, 6.7, .05, GLASS)
    for du in (-2.2, 0, 2.2):                             # mullions
        m.block("metal_dark", wp, uc + du - .06, Z_BASE, .12, 6.7, .05, .14, FRAME_D)
    m.block("metal_dark", wp, uc - 3.3, Z_BASE + 2.45, 6.6, .15, .05, .14, FRAME_D)
    # white name board with blue block letters
    m.block("plaster", wp, uc - 7.25, Z_BASE + 3.35, 14.5, 1.9, .18, .34, SIGN)
    h = .72
    for txt, vb in (("НАЦИОНАЛЕН", 4.32), ("ДВОРЕЦ НА ДЕЦАТА", 3.52)):
        tw = (len(txt) - 1) * ADV * h / 7.0 + 5 * h / 7.0
        block_text(m, wp, uc - tw / 2, Z_BASE + vb, txt, h, LETTERS, .36)
    # granite podium + wide stairs down to the plaza, low side walls
    m.block("concrete", wp, uc - 9.0, 0, 18.0, 1.05, 0, 3.2, PODIUM)
    for k in range(1, 8):
        m.block("concrete", wp, uc - 6.0, 0, 12.0, 1.05 - .15 * k, 3.2 + .30 * (k - 1), 3.2 + .30 * k, PODIUM)
    for su in (uc - 6.8, uc + 6.0):
        m.block("concrete", wp, su, 0, .8, 1.75, 0, 5.3, PODIUM)