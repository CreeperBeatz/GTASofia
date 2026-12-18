"""Къща музей "Георги Димитров", Красно село (Опълченска 66).

The one-storey memorial house of Georgi Dimitrov: a clean 10 x 11 m parallelogram
on a stone plinth, cream plaster with white trim, steep red-tile gabled roof
with the gable end towards Опълченска (west, edge 2). Visible parts:
  - tall rectangular windows with white surrounds, sills and lintels, muted
    green shutters on some bays, on both long flanks;
  - the entrance on the street gable: double door with fanlight, small canopy
    on two brackets, three steps, and the sign board
    "КЪЩА МУЗЕЙ „Г. ДИМИТРОВ"" in white letters on a muted green board;
  - white rake boards along the gable rakes, ridge cap, one brick chimney;
  - low white plaster fence with piers and two gate posts along Опълченска,
    paved path from the gate to the porch.

Params: wall_color, accent, roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening

# ---- colours (muted)
WALL = "#e0d8c3"        # cream plaster
TRIM = "#efece2"        # white trim: surrounds, sills, rakes, fence
PLINTH = "#a29a89"      # grey stone base
ROOF = "#9a4f3a"        # red tile
RIB = "#874634"
DOOR = "#41584a"        # muted green door
SHUT = "#5c7261"        # muted green shutters
GLASS = "#4c5a66"
BOARD = "#41584a"       # sign board: muted green
LETTER = "#efeee4"      # off-white letters
CONC = "#b1aca1"
PAVE = "#b3ada1"
BRICK = "#a4573e"

# ---- house geometry (metres, local frame: s along the 10.14 m axis (A),
#      t along the 11.09 m axis (B); the street wall is at t = LT)
LS, LT = 10.14, 11.09
EAVE = 3.9              # eaves above ground
RISE = 2.75             # ridge above eaves (pitch ~28 deg)
OV = .38                # roof overhang
FENT = 1.8              # fence height
GATE0, GATE1 = 4.2, 6.0 # gate opening along the street wall (s)


# ---- stroke lettering (stencil hand, extended with М Ъ Г Д Х)
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Д": [((.1, .93), (.5, .93)), ((.1, .93), (.02, .18)), ((.5, .93), (.58, .18)),
          ((-.02, .18), (.62, .18)), ((.14, .18), (.14, 0)), ((.46, .18), (.46, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.42, .5)), ((0, 0), (.5, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.5, .93))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "Й": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93)),
          ((.15, 1.02), (.29, .95)), ((.43, 1.02), (.29, .95))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "М": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.29, .35)), ((.58, .93), (.29, .35))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .62), (.29, .3)), ((.58, .62), (.29, .3)), ((.29, .32), (.13, -.02))],
    "Ъ": [((0, .93), (.34, .93)), ((.34, .93), (.34, 0)), ((.34, .5), (.62, .5)),
          ((.62, .5), (.62, .05)), ((.62, .05), (.34, .05))],
    "З": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .52)), ((.08, .52), (.52, .52)),
          ((.52, .52), (.52, .08)), ((.06, .08), (.52, .08))],
    "Щ": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((.29, 0), (.29, .93)),
          ((0, .46), (.58, .46)), ((.44, 0), (.48, -.12)), ((.3, 0), (.34, -.12))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    "“": [((.03, .02), (.13, .24)), ((.19, .02), (.29, .24))],
    "-": [((.05, .4), (.45, .4))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, "“": .34, ".": .34, "-": .5}
NAME = "КЪЩА МУЗЕЙ „Г. ДИМИТРОВ“"


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _tri_out(m, mat, pts, outv, color):
    p0, p1, p2 = (np.asarray(p, float) for p in pts)
    if np.dot(np.cross(p1 - p0, p2 - p0), outv) < 0:
        p1, p2 = p2, p1
    m.tri(mat, np.array([p0, p1, p2]), None, color)


def _quad_out(m, mat, pts, outv, color):
    """Quad whose front face looks along outv (winding fixed)."""
    p = [np.asarray(q, float) for q in pts]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), outv) < 0:
        p = [p[0], p[3], p[2], p[1]]
    m.quad(mat, *p, color)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


def _rect_win(m, w, u, v, ww, wh, lod, shut=False):
    """Rectangular window: recessed glass, white surround, sill, lintel, shutters."""
    if lod == 2:
        m.panel("flat", w, u, v, ww, wh, .0, "#5a6672")
        return
    if lod == 1:
        m.panel("glass", w, u, v, ww, wh, .02, GLASS)
        return
    m.panel("glass", w, u, v, ww, wh, .02, GLASS)
    m.block("pvc", w, u - .09, v - .06, .09, wh + .12, .02, .07, TRIM)
    m.block("pvc", w, u + ww, v - .06, .09, wh + .12, .02, .07, TRIM)
    m.block("pvc", w, u - .09, v + wh, ww + .18, .09, .02, .07, TRIM)
    m.block("concrete", w, u - .14, v - .1, ww + .28, .1, .02, .1, TRIM)          # sill
    m.block("concrete", w, u - .12, v + wh + .09, ww + .24, .12, .02, .06, TRIM)  # lintel
    m.block("pvc", w, u + ww / 2 - .03, v, .06, wh, .03, .06, TRIM)               # centre mullion
    if shut:
        for s in (-1, 1):
            su = u - .09 - .34 if s < 0 else u + ww + .09
            m.block("plastic", w, su, v + .02, .32, wh - .04, .02, .05, SHUT)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    P0 = np.asarray(ring[0])
    A = (np.asarray(ring[1]) - P0); A /= np.linalg.norm(A)          # 10.14 m axis
    B = (np.asarray(ring[2]) - np.asarray(ring[1])); B /= np.linalg.norm(B)   # 11.09 m axis
    W = lambda s, t: tuple(P0 + A * s + B * t)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or WALL
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF

    # wall objects, each facing outwards (ring is CCW)
    walls = [Wall(W(0, 0), W(LS, 0), z0, Z(EAVE)),        # t=0, faces -B (back)
             Wall(W(LS, 0), W(LS, LT), z0, Z(EAVE)),      # s=LS, faces +A
             Wall(W(LS, LT), W(0, LT), z0, Z(EAVE)),      # t=LT, faces +B (street)
             Wall(W(0, LT), W(0, 0), z0, Z(EAVE))]        # s=0, faces -A
    # windows: 4 per long flank, 2 per back wall; street gable gets the entrance
    win_spec = {1: [.35, .62, .89], 3: [.18, .42, .66, .9]}   # fractions along the wall

    s0, s1 = -OV, LS + OV
    t0, t1 = -OV, LT + OV
    zm = Z(EAVE + RISE)
    if lod == 2:
        m.prism("flat", ring, z0, Z(EAVE), top=False, color=wc)
        m.polygon("flat", ring, Z(EAVE), (), rc)
        _tri_out(m, "flat", [(*W(s0, t0), Z(EAVE)), (*W(s0, t1), Z(EAVE)), (*W(LS / 2, t1), zm)],
                 np.array([-A[0], -A[1], .5]), rc)
        _tri_out(m, "flat", [(*W(s0, t0), Z(EAVE)), (*W(LS / 2, t1), zm), (*W(LS / 2, t0), zm)],
                 np.array([-A[0], -A[1], .5]), rc)
        _tri_out(m, "flat", [(*W(LS, t0), Z(EAVE)), (*W(LS, t1), Z(EAVE)), (*W(LS / 2, t1), zm)],
                 np.array([A[0], A[1], .5]), rc)
        _tri_out(m, "flat", [(*W(LS, t0), Z(EAVE)), (*W(LS / 2, t1), zm), (*W(LS / 2, t0), zm)],
                 np.array([A[0], A[1], .5]), rc)
        _tri_out(m, "flat", [(*W(0, 0), Z(EAVE)), (*W(LS, 0), Z(EAVE)), (*W(LS / 2, 0), zm)],
                 np.array([-B[0], -B[1], 0.0]), wc)
        _tri_out(m, "flat", [(*W(0, LT), Z(EAVE)), (*W(LS, LT), Z(EAVE)), (*W(LS / 2, LT), zm)],
                 np.array([B[0], B[1], 0.0]), wc)
        return

    # ---- walls
    for i, w in enumerate(walls):
        m.wall("plaster", w, [], wc)
        if lod == 0:
            m.block("stone", w, 0, 0, w.L, gv + .8, 0, .06, PLINTH)
            m.block("plaster", w, 0, Z(EAVE) - z0 - .3, w.L, .3, 0, .07, tc)   # cornice band
        else:
            m.block("stone", w, 0, 0, w.L, gv + .8, 0, .06, PLINTH)

    # ---- windows on the flanks and the back
    if lod < 2:
        for wi, fr in ((3, win_spec[3]), (1, win_spec[1])):
            w = walls[wi]
            n = len(fr)
            for j, f in enumerate(fr):
                u = f * w.L - .55
                shut = (j + wi) % 2 == 0
                _rect_win(m, w, u, gv + 1.0, 1.1, 1.6, lod, shut=shut)
        w = walls[0]                                   # back wall: two windows
        for f in (.3, .7):
            _rect_win(m, w, f * w.L - .55, gv + 1.0, 1.1, 1.6, lod, shut=False)

    # ---- gable roof: ridge along B, slopes to the s=0 / s=LS walls
    m.quad("roof_tile", (*W(s0, t0), Z(EAVE) - .06), (*W(LS / 2, t0), zm),
           (*W(LS / 2, t1), zm), (*W(s0, t1), Z(EAVE) - .06), rc)
    m.quad("roof_tile", (*W(LS, t0), Z(EAVE) - .06), (*W(LS, t1), Z(EAVE) - .06),
           (*W(LS / 2, t1), zm), (*W(LS / 2, t0), zm), rc)
    # gable-end wall triangles above the eaves
    _tri_out(m, "plaster", [(*W(0, 0), Z(EAVE)), (*W(LS, 0), Z(EAVE)), (*W(LS / 2, 0), zm)],
             np.array([-B[0], -B[1], 0.0]), wc)
    _tri_out(m, "plaster", [(*W(0, LT), Z(EAVE)), (*W(LS, LT), Z(EAVE)), (*W(LS / 2, LT), zm)],
             np.array([B[0], B[1], 0.0]), wc)
    m.tube("metal", [(*W(LS / 2, t0), zm + .02), (*W(LS / 2, t1), zm + .02)], .08, 5, RIB)
    if lod == 0:
        # white rake boards: thin strips lying in the gable planes, hanging below the roof rakes
        ah = np.array([A[0], A[1], 0.0])
        for tt, nw in ((t0, -B), (t1, B)):
            o = np.array([nw[0], nw[1], 0.0]) * .07
            for (sa, sb) in ((s0, LS / 2), (s1, LS / 2)):
                p1 = np.array([*W(sa, tt), Z(EAVE) - .05])
                p2 = np.array([*W(sb, tt), zm + .02])
                t3 = p2 - p1
                th, tz = float(t3 @ ah), float(t3[2])
                t3 /= np.linalg.norm(t3)
                d = tz * ah - th * np.array([0.0, 0.0, 1.0])       # in-plane perp, pointing down
                if d[2] > 0:
                    d = -d
                d /= np.linalg.norm(d)
                _quad_out(m, "plaster", [p1 + o, p2 + o, p2 + o + d * .26, p1 + o + d * .26], o, tc)
                _quad_out(m, "plaster", [p1 + o + d * .26, p2 + o + d * .26, p2 + d, p1 + d], d, tc)
        # chimney on the north slope
        cp = W(LS * .68, LT * .62)
        m.box("brick", (*cp, Z(EAVE) + 1.5), (.7, .7, 2.6), math.degrees(math.atan2(A[1], A[0])), BRICK)
        m.box("concrete", (*cp, Z(EAVE) + 2.85), (.86, .86, .12), math.degrees(math.atan2(A[1], A[0])), "#a9a49a")

    # ---- street gable: entrance, canopy, sign, gable window
    wS = walls[2]
    cu = wS.L / 2
    dw = 1.5
    if lod == 0:
        m.panel("door", wS, cu - dw / 2, gv, dw, 2.3, .03, DOOR)
        m.panel("glass", wS, cu - dw / 2 + .1, gv + 2.36, dw - .2, .4, .03, GLASS)
        m.block("metal_dark", wS, cu - .04, gv, .08, 2.3, .04, .08, "#2b352d")
        m.block("plaster", wS, cu - dw / 2 - .16, gv, .16, 2.76, .02, .1, tc)
        m.block("plaster", wS, cu + dw / 2, gv, .16, 2.76, .02, .1, tc)
        m.block("plaster", wS, cu - dw / 2 - .16, gv + 2.76, dw + .32, .16, .02, .1, tc)
        # canopy on two brackets
        m.block("concrete", wS, cu - 1.35, gv + 2.92, 2.7, .14, .02, 1.05, CONC)
        for s in (-1, 1):
            m.block("metal_dark", wS, cu + s * 1.1 - .04, gv + 2.5, .08, .42, .02, .5, "#3c4147")
        # sign board above the canopy
        hh = .26
        tw = _text_width(NAME, hh)
        bu = cu - tw / 2 - .28
        m.block("plastic", wS, bu - .06, gv + 3.16, tw + .68, hh + .5, .02, .1, BOARD)
        sign_text(m, wS, bu, gv + 3.28, hh, NAME, LETTER, .13)
        # small window in the gable, under the rake
        _rect_win(m, wS, cu - .5, gv + 4.35, 1.0, 1.0, 0, shut=False)
        for kk in range(2):                              # porch platform + one step
            m.block("concrete", wS, cu - 1.4 + .25 * kk, gv - .06 - .13 * kk, 2.8 - .5 * kk,
                    .13 + .02 * (1 - kk), .12 + .3 * kk, .45 + .3 * kk, CONC)
    elif lod == 1:
        m.panel("door", wS, cu - .75, gv, 1.5, 2.3, .02, DOOR)
        m.block("concrete", wS, cu - 1.35, gv + 2.92, 2.7, .14, .02, 1.05, CONC)
        m.block("plastic", wS, cu - _text_width(NAME, .26) / 2 - .34, gv + 3.16,
                _text_width(NAME, .26) + .68, .76, .02, .1, BOARD)

    # ---- fence along Опълченска: piers + low parapet + iron railing between
    #      them (as on the memorial houses of the quarter), gate posts, path
    if lod < 2:
        ft = LT + 2.5                                   # fence line 2.5 m out from the street wall
        PIER, MET = .36, "#3a4046"
        segs = [(0.0, GATE0), (GATE1, LS)]
        for (a0, a1) in segs:
            p, q = W(a1, ft), W(a0, ft)                 # reversed: wall normal faces the street
            w = Wall(p, q, z0, Z(FENT))
            if w.L < .4:
                continue
            m.block("plaster", w, 0, 0, w.L, .5, -.09, .09, WALL)           # low parapet
            m.block("plaster", w, -.03, .5, w.L + .06, .08, -.13, .13, tc)  # parapet coping
            npier = max(2, int(w.L / 2.1) + 1)
            piers = [min(max(i * (w.L - PIER) / (npier - 1), 0), w.L - PIER)
                     for i in range(npier)]
            for u in piers:
                m.block("plaster", w, u, 0, PIER, FENT + .06, -.17, .17, WALL)
                m.block("plaster", w, u - .05, FENT + .06, PIER + .1, .08, -.21, .21, tc)
            m.block("metal_dark", w, 0, 1.5, w.L, .05, -.025, .025, MET)    # top rail
            nb = int(w.L / .17)
            for j in range(nb + 1):
                u = j * w.L / nb
                if u < .05 or u > w.L - .05 or any(abs(u - pu) < PIER / 2 + .04 for pu in piers):
                    continue
                m.block("metal_dark", w, u, .56, .03, .96, -.017, .017, MET)
        for s in (GATE0, GATE1):                        # gate posts, a little taller
            p = W(s, ft)
            q = W(s - (.4 if s == GATE0 else -.4), ft)
            w = Wall(p, q, z0, Z(FENT + .3))
            m.block("plaster", w, 0, 0, w.L, FENT + .3, -.19, .19, WALL)
            m.block("plaster", w, -.06, FENT + .3, w.L + .12, .09, -.23, .23, tc)
        m.polygon("paving", [W(GATE0 - .8, LT + .1), W(GATE1 + .8, LT + .1),
                             W(GATE1 + .8, ft - .1), W(GATE0 - .8, ft - .1)],
                  zg + .1, (), PAVE)                    # entrance court gate -> porch, CCW so it faces up

    m.cover(b.id)