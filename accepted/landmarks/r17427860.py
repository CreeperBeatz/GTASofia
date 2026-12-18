"""Къщата на архитекта Георги Фингов, Шипка 38 (r17427860, c30_16).

An interwar villa (built ~1920s, architect Georgi Fingov himself), culture
monument. From the panoramio photos (cityphotos/r17427860_1..5.jpg):
3 storeys under a steep red-tile hipped roof with skylights; whitish plaster
over a rough stone plinth; a square corner tower at the NW corner (Шипка x the
side street) rising above the eaves with a pyramidal tile cap, dark fascia and
a slim spire; segmental (rounded) gable projections breaking the roof - two on
the Шипка facade at its ends, one on the side facade; a polygonal oriel bay
with dark green trim and a low dark cap on the side facade; a long wooden
gallery balcony with posts, arch brackets, balustrade and slat screen along
the Шипка facade over three doors; a round-arched entrance portal with a
sculpted head corbel on the pier beside it and a second open round arch;
tall arched ground-floor windows; a small memorial plate on the pier.

Params: wall_color, roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.roofs import pitched_roof

WALL = "#e9e6dd"          # whitish sun-faded plaster
TRIM = "#f3f1e9"          # window surrounds, cornices
STONE = "#b3a88e"         # rough stone plinth, arch bands, corbels
STONE_D = "#9a8f74"
ROOF = "#9a4f3a"          # red tile
DARK = "#3f3a36"          # eaves fascia, cap fascia
GREEN = "#4d6052"         # oriel trim: faded dark green wood
GREEN_D = "#3b4b40"
GAL = "#ddd6c6"           # gallery woodwork: sun-bleached cream (photo 4)
GAL_D = "#c6bfae"
ACC = "#8a4a37"           # red-brown bracket tails and screen blocks
DOOR = "#cfc6b2"          # wooden door leaves, cream with glazed upper panes
PLATE = "#8d8676"         # memorial plate
PLATE_TX = "#33322c"

GF = 3.30                 # ground storey height
F2 = 6.40                 # top floor level above ground
TOWER = 3.3               # tower square side
GAL_U0, GAL_U1 = 3.7, 14.1        # gallery balcony along the front (edge 3), u from p3
ENT_U = 8.86                          # entrance, from the data (edge 3)
BAYS_F = (1.8, 5.4, ENT_U, 12.1)      # bay centres on the front facade
GBL_F = ((0.7, 4.5), (10.4, 14.2))    # rounded gables on the front facade
ORIEL = (6.4, 9.4)                    # oriel on the side facade (edge 0), u from p0
GBL_S = ((11.3, 15.3),)               # rounded gable on the side facade

# Cyrillic block letters (glyph set copied from the Зала България landmark,
# only the letters the plate needs)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4.5, 5, 6.5), (1, 3.2, 4, 4.2), (1, 0, 5, 1), (4, 0.5, 5, 2.5)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Щ": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
}
ADV = 6.0
PLATE_LINES = ["КЪЩАТА НА", "АРХИТЕКТА", "ГЕОРГИ ФИГОВ"]


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def walls(b):
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


# ---------------------------------------------------------------- arch-topped window / open arch
def arch_top(m, w, u, v, wd, rh, lod, open_arch=False, trim=STONE):
    """Fill the spandrels above a rectangular opening whose top is a semicircle
    (radius wd/2 springing at v+rh); voussoir ring; optional recessed gate."""
    a = wd / 2; cx, cy = u + a, v + rh
    K = 7
    arc = [(cx + a * math.cos(math.pi * k / K), cy + a * math.sin(math.pi * k / K)) for k in range(K + 1)]
    top = v + rh + a
    if open_arch:                                   # dark recess + iron gate
        m.panel("plaster", w, u, v, wd, rh, -.30, _tint(col_of(w), .38))
        for k in range(K):
            m.tri("plaster", [w.at(cx, cy, -.30), w.at(*arc[k], -.30), w.at(*arc[k + 1], -.30)], color=_tint(col_of(w), .38))
        if lod == 0:
            for k in range(1, 9):
                m.panel("metal_dark", w, u + k * wd / 9 - .013, v, .026, rh + a * .8, -.12, DARK)
            for k in range(1, 4):
                m.panel("metal_dark", w, u + .04, v + k * (rh + a * .7) / 4, wd - .08, .03, -.12, DARK)
        return
    for k in range(K):                                    # plaster spandrels rect-top..arc
        x0, y0 = arc[k]; x1, y1 = arc[k + 1]
        m.quad("plaster", w.at(x0, y0, .01), w.at(x1, y1, .01), w.at(x1, top, .01), w.at(x0, top, .01), WALL)
    for k in range(K):                                    # glazed fan, recessed
        x0, y0 = arc[k]; x1, y1 = arc[k + 1]
        m.tri("glass", [w.at(cx, cy, -.06), w.at(x0, y0, -.06), w.at(x1, y1, -.06)], color=GLASS)
    vous(m, w, arc, cx, cy, a, trim, lod)


def vous(m, w, arc, cx, cy, a, trim, lod):
    for k in range(len(arc) - 1):                                    # voussoir ring
        x0, y0 = arc[k]; x1, y1 = arc[k + 1]
        ax, ay = cx + (a + .16) * math.cos(math.pi * k / (len(arc) - 1)), cy + (a + .16) * math.sin(math.pi * k / (len(arc) - 1))
        bx, by = cx + (a + .16) * math.cos(math.pi * (k + 1) / (len(arc) - 1)), cy + (a + .16) * math.sin(math.pi * (k + 1) / (len(arc) - 1))
        m.quad("plaster", w.at(x0, y0, .045), w.at(x1, y1, .045), w.at(bx, by, .045), w.at(ax, ay, .045),
               trim if k % 2 == 0 else _tint(trim, 1.06))
    if lod == 0:
        m.block("plaster", w, cx - .11, cy + a - .02, .22, .24, .02, .09, _tint(trim, 1.1))   # keystone


_COL = {}


def col_of(w):
    return _COL.get("c", WALL)


# ---------------------------------------------------------------- rounded gable projection
def curved_gable(m, w, u0, u1, z_e, lod, r):
    """Segmental gable dormer flush with the wall, rising above the eaves z_e."""
    Wd = u1 - u0; hs = 2.15; K = 9
    pts = [(u0 + Wd * k / K, z_e + hs * math.sin(math.pi * k / K)) for k in range(K + 1)]
    zb = z_e - .6
    D = 1.7                                               # roof surface continues over the curve
    B = [(a, z + .3) for a, z in pts]
    for k in range(K):                                    # curved face: red tile, as in the photos
        a0, z0 = pts[k]; a1, z1 = pts[k + 1]
        b0, q0 = B[k]; b1, q1 = B[k + 1]
        m.quad("roof_tile", w.at(a0, z0, .02), w.at(b0, q0, -D), w.at(b1, q1, -D), w.at(a1, z1, .02),
               _tint(ROOF, .95) if k % 2 else _tint(ROOF, 1.02))
    m.quad("roof_tile", w.at(pts[0][0], zb, .02), w.at(pts[-1][0], zb, .02),
           w.at(pts[-1][0], pts[-1][1], .02), w.at(pts[0][0], pts[0][1], .02), _tint(ROOF, 1.0))
    for a, z, (bb, qb), sgn in ((pts[0][0], pts[0][1], B[0], 1), (pts[-1][0], pts[-1][1], B[-1], -1)):
        m.quad("plaster", w.at(a, zb, .02), w.at(a, z, .02), w.at(bb, qb, -D), w.at(a, zb, -D), WALL)
    # dark fascia bargeboard along the curve
    for k in range(K):
        a0, z0 = pts[k]; a1, z1 = pts[k + 1]
        o0 = w.at(a0, z0 + .14, .10); o1 = w.at(a1, z1 + .14, .10)
        i1 = w.at(a1, z1 - .06, .10); i0 = w.at(a0, z0 - .06, .10)
        m.quad("wood", i0, i1, o1, o0, DARK)
    # window band in the gable: centre window taller
    if lod == 0:
        for f, wh in ((.28, .85), (.5, 1.25), (.72, .85)):
            uc = u0 + Wd * f; vv = z_e + .55
            m.panel("glass", w, uc - .38, vv, .76, wh, .05, GLASS)
            m.panel("plaster", w, uc - .44, vv - .06, .88, .06, .06, TRIM)
            m.panel("plaster", w, uc - .44, vv + wh, .88, .07, .06, TRIM)
            m.panel("plaster", w, uc - .44, vv - .06, .06, wh + .13, .06, TRIM)
            m.panel("plaster", w, uc + .38, vv - .06, .06, wh + .13, .06, TRIM)
            m.panel("plaster", w, uc - .02, vv, .04, wh, .06, TRIM)


# ---------------------------------------------------------------- tower
def tower(m, corner, d_a, d_b, o, z0, z1, zg, gv, lod, r, col):
    """Square corner tower at `corner`, sides along d_a/d_b (unit vectors into
    the building), pushed out by o. Windows on the two street faces only."""
    T = TOWER
    pts = _ccw([corner + o * .35,
                corner + d_a * T + o * .35,
                corner + d_a * T + d_b * T + o * .35,
                corner + d_b * T + o * .35])
    zt = z1 + 1.7                                       # cap springing
    mat = "plaster" if lod < 2 else "flat"
    ws = [Wall(pts[i], pts[(i + 1) % 4], z0, zt) for i in range(4)]
    for w in ws:
        if w.L < .5:
            continue
        ops = []
        street = w.n[1] > .5 or w.n[0] < -.5
        if street and lod < 2:
            s = w.L
            ww, wh = min(1.35, s - 1.7), 1.85
            for vv in (gv + GF + .5 - z0, gv + F2 + .55 - z0):
                ops.append(Opening(s / 2 - ww / 2, vv, ww, wh, depth=.18))
            ops.append(Opening(s / 2 - .55, gv + .9 - z0, 1.1, 1.6, depth=.18))
        cut = m.wall(mat, w, ops, color=col)
        if lod == 0:
            for op in cut:
                window(m, w, op.u, op.v, op.w, op.h, lod, style="white", r=r, sill=True)
    if lod == 0:                                        # cornice band + dark fascia under the cap
        for w in ws:
            m.block(mat, w, 0, zt - z0 - .62, w.L, .26, 0, .20, TRIM)
            m.block("wood", w, 0, zt - z0 - .34, w.L, .34, 0, .26, DARK)
    # pyramidal tile cap with overhang + finial
    cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
    C = np.array([cx, cy])
    e = .65
    base = [C + d_a * (T / 2 + e) * sa + d_b * (T / 2 + e) * sb for sa in (-1, 1) for sb in (-1, 1)]
    base = _ccw(base)
    apex = (cx, cy, zt + 2.15)
    for i in range(4):
        p, q = base[i], base[(i + 1) % 4]
        m.tri("roof_tile" if lod < 2 else "flat", [(*p, zt), (*q, zt), apex], color=_tint(ROOF, .92))
    if lod == 0:
        m.tube("metal_dark", [(cx, cy, zt + 1.8), (cx, cy, zt + 2.9)], .035, 5, DARK)
        m.revolve("metal_dark", [(.001, 0), (.09, .05), (.11, .16), (.05, .26), (.001, .3)], (cx, cy, zt + 2.85), 8, DARK)
    return zt + 3.0


# ---------------------------------------------------------------- oriel (side facade)
def oriel(m, w, u0, u1, v0, v1, lod, r, col):
    """Polygonal bay on wall w: two chamfer facets + a flat front, green trim,
    low dark cap on top. (u0, u1) on w; v0, v1 above w.z0."""
    p = [w.at(u0, 0, 0), w.at(u0 + .8, 0, 1.05), w.at(u1 - .8, 0, 1.05), w.at(u1, 0, 0)]
    ring = _ccw([(q[0], q[1]) for q in p])
    ws = []
    for i in range(3):                                  # facet 0..2: chamfer, front, chamfer
        a, b = ring[i], ring[i + 1]
        ww = Wall(a, b, w.z0 + v0, w.z0 + v1)
        ws.append(ww)
    ops_by = []
    for ww in ws:
        ops = []
        if lod == 0:
            n = max(1, round(ww.L / 2.6)); s = ww.L / n
            ww_, wh = min(1.0, s - .8), 1.4
            for vv, hh in ((v0 + .5, 1.4), (v0 + 2.55, 1.15)):
                ops.append(Opening(s / 2 - ww_ / 2, vv, ww_, hh, depth=.16))
        cut = m.wall("plaster" if lod < 2 else "flat", ww, ops, color=col)
        if lod == 0:
            for op in cut:
                window(m, ww, op.u, op.v, op.w, op.h, 0, style="white", r=r, sill=True)
            # green trim: corner posts + head band
            m.block("wood", ww, 0, 0, .10, v1 - v0, 0, .17, GREEN)
            m.block("wood", ww, ww.L - .10, 0, .10, v1 - v0, 0, .17, GREEN)
            m.block("wood", ww, 0, v1 - v0 - .16, ww.L, .16, 0, .19, GREEN)
            m.block("wood", ww, 0, 0, ww.L, .14, 0, .19, GREEN_D)
        ops_by.append((ww, cut))
    # base corbel band + cone support below
    for ww in ws:
        m.block("plaster", ww, 0, -.18, ww.L, .18, -.02, .30, _tint(col, .92))
    cu = (ORIEL[0] + ORIEL[1]) / 2
    base = w.at(cu, v0, .45)
    if lod == 0:
        m.revolve("plaster", [(.02, 0), (.40, -.02), (.44, -.14), (.09, -.60)], (base[0], base[1], w.z0 + v0), 8,
                  _tint(col, .95), smooth=False)
        for k in range(4):                              # struts under the cone
            a = math.pi * (.25 + .5 * k)
            m.tube("wood", [(base[0] + .38 * math.cos(a), base[1] + .38 * math.sin(a), w.z0 + v0 - .05),
                            (base[0] + .10 * math.cos(a), base[1] + .10 * math.sin(a), w.z0 + v0 - .55)], .035, 4, GREEN_D)
    # low dark cap, slightly overhanging
    cen = np.mean([ring[i] for i in range(4)], axis=0)
    top = []
    for x, y in ring:
        dx, dy = np.array([x, y]) - cen; ln = math.hypot(dx, dy) or 1.0; dx, dy = dx / ln, dy / ln
        top.append((x + dx * .14, y + dy * .14, w.z0 + v1))
    ap = (float(cen[0]), float(cen[1]), w.z0 + v1 + .85)
    for i in range(4):
        a, b = top[i], top[(i + 1) % 4]
        m.tri("roof_metal" if lod < 2 else "flat", [a, b, ap], color=_tint(DARK, 1.15))
    return ws


# ---------------------------------------------------------------- entrance portal
def portal(m, w, uc, gv, lod, r, col, prh=2.05):
    """Round-arched portal: spandrels over the arc, recessed wooden doors,
    stone arch band, steps down to the ground."""
    pw = 1.9
    a = pw / 2; cx, cy = uc, gv + prh
    K = 7
    arc = [(cx + a * math.cos(math.pi * k / K), cy + a * math.sin(math.pi * k / K)) for k in range(K + 1)]
    top = gv + prh + a
    if lod == 0:
        for k in range(K):                                # plaster spandrels over the arc
            x0, y0 = arc[k]; x1, y1 = arc[k + 1]
            m.quad("plaster", w.at(x0, y0, .01), w.at(x1, y1, .01), w.at(x1, top, .01), w.at(x0, top, .01), col)
        vous(m, w, arc, cx, cy, a, TRIM, lod)
    # recessed dark door leaves with glazing bars
    d = -.32
    for k in range(K):
        m.tri("door", [w.at(cx, cy, d), w.at(*arc[k], d), w.at(*arc[k + 1], d)], color=_tint(DOOR, .8))
    m.panel("door", w, cx - a, gv, pw, prh, d, DOOR)
    if lod == 0:
        for sgn in (-1, 1):                               # two leaves, 4 glass panes each
            lu = cx + (0 if sgn > 0 else -a + .06)
            m.panel("wood", w, lu, gv + 1.35, a - .06, .06, d + .02, _tint(DOOR, 1.15))
            for k in range(2):
                m.panel("glass", w, lu + .08 + k * (a - .22) / 2, gv + 1.5, (a - .3) / 2, .95, d + .02, _tint(GLASS, .8))
        m.panel("wood", w, cx - .03, gv, .06, prh, d + .02, _tint(DOOR, .7))
        m.panel("stone", w, cx - a - .3, gv - .02, pw + .6, .18, .10, STONE)   # threshold step
    # steps down to the pavement
    gz = ground(w.at(uc, 0, 1.4)[0], w.at(uc, 0, 1.4)[1])
    drop = (w.z0 + gv) - gz
    if drop > .25 and lod < 2:
        nst = max(2, min(8, round(drop / .17)))
        rise = drop / nst
        for k in range(nst):
            zt = w.z0 + gv - rise * (k + 1)
            m.box("concrete", (w.at(uc, 0, 0)[0] + w.n[0] * (.3 + k * .34), w.at(uc, 0, 0)[1] + w.n[1] * (.3 + k * .34), zt - .08),
                  (pw + .8, .36, .16), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color="#b0aba0", bottom=False)


# ---------------------------------------------------------------- gallery balcony
def gallery(m, w, u0, u1, vf, lod, r):
    """Wooden gallery: slab with corbels, posts with arch brackets, balustrade
    and slat screen; three doors behind (drawn by the caller)."""
    L = u1 - u0
    m.block("wood", w, u0, vf - .20, L, .20, 0, 1.55, GAL_D)                         # slab
    m.block("wood", w, u0, vf - .34, L, .14, 1.35, 1.55, GAL)                        # slab nose
    if lod == 0:
        u = u0 + .18
        while u < u1 - .2:                                                           # corbels under the slab
            m.block("plaster", w, u - .07, vf - .34, .14, .14, 1.30, 1.50, TRIM)
            u += .55
    npst = 3
    doors = [cu for cu in BAYS_F if u0 < cu < u1]
    edges = [u0 + .02] + [x for cu in doors for x in (cu - .85, cu + .85)] + [u1 - .02]
    for a, b in zip(edges[0::2], edges[1::2]):                                       # dark recess between the doors
        if b > a:
            m.panel("plaster", w, a, vf, b - a, 2.85, -.28, _tint(col_of(w), .42))
    for k in range(npst + 1):
        u = u0 + .10 + (L - .20) * k / npst
        m.block("wood", w, u - .08, vf, .16, 2.85, 1.32, 1.48, GAL)                  # posts
        if k < npst:
            u2 = u0 + .10 + (L - .20) * (k + 1) / npst
            mid = (u + u2) / 2                                                       # shallow arch bracket
            m.quad("wood", w.at(u + .08, vf + 2.20, 1.36), w.at(u + .08, vf + 2.06, 1.36),
                   w.at(mid, vf + 2.30, 1.36), w.at(mid, vf + 2.44, 1.36), GAL)
            m.quad("wood", w.at(mid, vf + 2.44, 1.36), w.at(mid, vf + 2.30, 1.36),
                   w.at(u2 - .08, vf + 2.06, 1.36), w.at(u2 - .08, vf + 2.20, 1.36), GAL)
    m.block("wood", w, u0, vf + 2.85, L, .18, 1.30, 1.54, GAL_D)                     # head beam
    nb = max(2, int(L / .19))
    for k in range(1, nb):                                                           # balustrade
        u = u0 + L * k / nb
        m.panel("wood", w, u - .025, vf + .05, .05, .82, 1.40, GAL)
    m.block("wood", w, u0, vf + .87, L, .09, 1.36, 1.50, GAL)                        # rail
    m.block("wood", w, u0, vf + .02, L, .07, 1.36, 1.50, GAL_D)
    u = u0 + .12
    while u < u1 - .2:                                                               # vertical slat screen, top zone
        m.panel("wood", w, u, vf + 2.44, .05, .41, 1.42, GAL_D)
        u += .17
    for k in range(npst):                                                            # red-brown blocks in screen
        uc = u0 + .10 + (L - .20) * (k + .5) / npst
        m.panel("wood", w, uc - .06, vf + 2.44, .12, .41, 1.43, ACC)


def gallery_doors(m, w, cu, gv, lod):
    """Twin wooden doors with glazed upper panes behind the gallery."""
    v = gv + GF + .45
    if lod == 0:
        m.panel("wood", w, cu - .78, v - .06, 1.56, .10, -.02, TRIM)                 # lintel
        for sgn in (-1, 1):
            lu = cu + (0 if sgn > 0 else -.72)
            m.panel("wood", w, lu, v, .72, 2.45, -.06, DOOR)
            m.panel("glass", w, lu + .10, v + 1.25, .52, .95, -.04, _tint(GLASS, .85))
            m.panel("wood", w, lu + .08, v + .30, .56, .05, -.04, _tint(DOOR, 1.2))
    elif lod == 1:
        m.panel("glass", w, cu - .72, v, 1.44, 2.35, -.04, GLASS)


# ---------------------------------------------------------------- hood dormer on the front roof slope
def hood_dormer(m, w, uc, ve, lod, r):
    vb = ve + .48
    m.block("plaster", w, uc - 1.0, vb, 2.0, 1.55, -2.7, -1.0, col_of(w))             # solid body, top ve+2.03
    for ucw in (uc - .85, uc + .15):                                                  # two glazed windows
        m.panel("glass", w, ucw, ve + 1.00, .7, .95, -.98, GLASS)
        m.panel("plaster", w, ucw - .05, ve + .95, .8, .06, -.96, TRIM)
        m.panel("plaster", w, ucw - .05, ve + 1.00, .05, .95, -.96, TRIM)
        m.panel("plaster", w, ucw + .70, ve + 1.00, .05, .95, -.96, TRIM)
        m.panel("plaster", w, ucw - .05, ve + 1.95, .8, .06, -.96, TRIM)
        m.panel("plaster", w, ucw + .33, ve + 1.00, .04, .95, -.96, TRIM)
    m.quad("wood", w.at(uc - 1.15, ve + 2.45, -.95), w.at(uc - 1.15, ve + 2.04, -2.7),
           w.at(uc + 1.15, ve + 2.04, -2.7), w.at(uc + 1.15, ve + 2.45, -.95), DARK)   # sloped hood
    m.block("wood", w, uc - 1.15, ve + 2.22, 2.3, .23, -1.05, -.85, DARK)              # hood fascia


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    roofc = P.get("roof_color") or ROOF
    _COL["c"] = col
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0
    R = np.array(b.ring, float)
    p0, p1, p2, p3 = R[0], R[1], R[2], R[3]
    d3 = (p0 - p3) / np.linalg.norm(p0 - p3)          # along the front, p3 -> p0
    d0 = (p1 - p0) / np.linalg.norm(p1 - p0)          # along the side, p0 -> p1
    E = {e["i"]: e for e in b.edges}
    o = (np.array(E[3]["normal"]) + np.array(E[0]["normal"]))
    o = o / np.linalg.norm(o)                          # outward bisector at the p0 corner
    m.cover(b["id"])

    if lod == 2:                                      # far: flat blocks only
        for e, w in walls(b):
            if w.L < .05:
                continue
            m.wall("flat", w, color=STONE if w.z1 - z0 < gv + 1.2 else col)
        tower(m, p0, d0, -d3, o, z0, z1, zg, gv, 2, r, col)
        pitched_roof(m, b, z1, lod, r, "hipped", 38, .4, _tint(roofc, 1.1))
        return

    # ------------------------------------------------ facades
    for e, w in walls(b):
        L, i = w.L, (e or {}).get("i", -1)
        if L < .4:
            continue
        party = e is not None and e["party"] > .5
        front = (i == 3 and not party)
        side = (i == 0 and not party)
        ops, kinds = [], []
        if front:
            bays = BAYS_F
        elif side:
            bays = [4.87, 8.12, 11.37, 14.62]
        else:
            n = max(1, round(L / 3.4)); s = L / n
            bays = [(k + .5) * s for k in range(n)]
        for cu in bays:
            if party or (front and cu > L - TOWER - .5) or (side and cu < TOWER + .4):
                continue
            in_oriel = side and ORIEL[0] - .3 < cu < ORIEL[1] + .3
            # ground floor
            if front and abs(cu - ENT_U) < .6:
                ops.append(Opening(cu - .95, gv, 1.9, 3.0, depth=.2)); kinds.append("portal")
            elif front and cu > 11:
                ops.append(Opening(cu - .85, gv, 1.7, 2.9, depth=.2)); kinds.append("oarch")
            elif front and abs(cu - 5.4) < .6:
                ops.append(Opening(cu - .75, gv + .85, 1.5, 2.2, depth=.18)); kinds.append("arch")
            else:
                ops.append(Opening(cu - .7, gv + .85, 1.4, 1.5, depth=.18)); kinds.append("rect")
            # upper floors
            for f, (sv, wh) in enumerate(((GF + .45, 2.2), (F2 + .55, 1.75))):
                if in_oriel:
                    continue                              # the oriel has its own windows
                if front and f == 0 and GAL_U0 < cu < GAL_U1:
                    ops.append(Opening(cu - .78, gv + sv, 1.56, 2.45, depth=.18)); kinds.append("gdoor")
                else:
                    ops.append(Opening(cu - .67, gv + sv, 1.34, wh, depth=.18)); kinds.append("rect")
        cut = m.wall("plaster", w, ops, color=col)
        # stone plinth
        m.panel("stone", w, 0, gv - .85, L, 1.15, .035, STONE)
        m.panel("stone", w, 0, gv + .3, L, .06, .05, STONE_D)
        if lod == 0:
            for op, kd in zip(cut, kinds):
                u, v, wd, h = op.u, op.v, op.w, op.h
                if kd == "portal":
                    portal(m, w, u + wd / 2, gv, lod, r, col)
                elif kd == "oarch":
                    arch_top(m, w, u, v, wd, h - wd / 2, lod, open_arch=True)
                elif kd == "arch":
                    arch_top(m, w, u, v, wd, h - wd / 2, lod)
                    window(m, w, u, v, wd, h - wd / 2, 0, style="white", r=r, sill=True)
                elif kd == "gdoor":
                    gallery_doors(m, w, u + wd / 2, gv, lod)
                else:
                    window(m, w, u, v, wd, h, 0, style="white", r=r, sill=True)
                    t = .09
                    if int(round(cu * 2)) % 3:                     # plain surround
                        m.panel("plaster", w, u - t, v + h, wd + 2 * t, t, .03, TRIM)
                    else:                                          # small hood instead of full surround
                        m.block("plaster", w, u - .12, v + h, wd + .24, .10, .0, .09, TRIM)
                    m.panel("plaster", w, u - t, v - .02, t, h + .02, .03, TRIM)
                    m.panel("plaster", w, u + wd, v - .02, t, h + .02, .03, TRIM)
            # head corbel on the pier right of the portal + memorial plate
            hu = ENT_U + .95 + .50
            m.block("stone", w, hu - .17, gv + .3, .34, 2.35, .0, .20, _tint(STONE, 1.05))
            m.block("plaster", w, hu - .24, gv + 2.65, .48, .18, .0, .24, TRIM)
            m.block("stone", w, hu - .20, gv + 2.83, .40, .52, .0, .26, STONE)
            m.panel("flat", w, hu - .15, gv + 2.90, .30, .34, .27, _tint(STONE, .88))
            m.panel("flat", w, hu - .10, gv + 2.98, .08, .10, .28, STONE_D)
            m.panel("flat", w, hu + .02, gv + 2.98, .08, .10, .28, STONE_D)
            m.panel("flat", w, hu - .08, gv + 2.90, .16, .04, .28, STONE_D)
            px = 13.12
            pwid = max(sign_width(s, .09) for s in PLATE_LINES) + .20
            m.block("plaster", w, px, gv + 1.35, pwid, .74, .0, .05, PLATE)
            for k, s in enumerate(PLATE_LINES):
                sign_text(m, w, px + (pwid - sign_width(s, .09)) / 2, gv + 1.84 - k * .16, .09, s, PLATE_TX, .07)
        elif lod == 1:
            for op in cut:
                m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        # cornice + dark eaves fascia
        m.block("plaster", w, 0, z1 - z0 - .58, L, .28, 0, .13, TRIM)
        m.block("wood", w, 0, z1 - z0 - .30, L, .30, 0, .18, DARK)

        if front and lod == 0:
            gallery(m, w, GAL_U0, GAL_U1, gv + GF, lod, r)
        for g0, g1 in (GBL_F if front else GBL_S if side else ()):
            curved_gable(m, w, g0, g1, z1 - z0, lod, r)      # wall-local eaves height
        if side:
            oriel(m, w, ORIEL[0], ORIEL[1], 3.6, 7.6, lod, r, col)

    # ------------------------------------------------ roof and tower
    tower(m, p0, d0, -d3, o, z0, z1, zg, gv, lod, r, col)
    pitched_roof(m, b, z1, lod, r, "hipped", 38, .45, roofc, dormers=0, chimneys=1)
    if lod == 0:                                                                      # two hood dormers on the front slope
        for e, w in walls(b):
            if (e or {}).get("i") == 3:
                for uc in (6.6, 8.8):
                    hood_dormer(m, w, uc, z1 - z0, lod, r)
                break