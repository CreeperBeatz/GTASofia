"""Сатиричен театър „Алеко Константинов" (Satirical Theatre), Стефан Караджа 26, Sofia Centre.

A 1970s modernist 6-level theatre block. The reference photo (cityphotos/w297451491_1.jpg,
night, from the east along Стефан Караджа) shows the signature: a huge dark-green marquee
box with horizontal neon-green light lines wrapping the street corner (Стефан Караджа x
Луи Леже), white neon "Сатиричен театър" on the long leg and the white neon scorpion emblem
on the short leg; below it a ground floor of warm brown wood boarding with bronze-framed
glass doors, backlit poster cases and bracket lamps; above, the facade runs up in strong
vertical stripes - wide rough plaster piers with narrow recessed window strips. Past the
marquee end: the "Il teatro" restaurant frontage with its lit poster collage.

Params: wall_color, wall_color2 (marquee green), accent (neon), roof_color."""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _ccw, walls, _tint
from parts.roofs import flat_roof

# ---- colours ----
PLASTER = "#c9c1af"          # warm grey rough plaster, sun-faded (night photo reads orange)
PIER = "#cfc7b4"             # the vertical fins, a touch lighter
WOOD = "#7c4f36"             # ground-floor wood boarding, muted mahogany (photo)
BRONZE = "#4a3826"           # door / poster frames
PLINTH = "#9a958a"           # grey base band
GLASS = "#3e4b55"            # upper window glass, dark blue-grey
SHOPGL = "#5a5348"           # ground floor glass
POSTER = "#b39468"           # backlit poster cases, warm
POST_COLS = ["#b39468", "#9aa88f", "#c2a678", "#a8b0bd", "#c9b489"]   # poster content hues, dusty
MARQ = "#0e2a1c"             # the marquee box, near-black green
NEON_G = "#4dff9f"           # neon-green slat lines
NEON_W = "#fff6e0"           # neon-white text / emblem
LAMP = "#ffe9b8"             # warm downlights and bracket lamps
RED = "#a8322a"              # restaurant light box
ROOF = "#6b675f"
DARK = "#2c2a26"

# ---- levels above the ground floor (add G = zg - z0 for wall-local v) ----
GF_H = 3.9                   # ground floor / marquee underside
MQ_T = 7.7                   # marquee top (photo: tall box, ~3.8 m of fascia)
MQ_D = 3.0                   # marquee projection (photo: deep canopy)
TOP = 23.6                   # eaves
UF = 5                       # upper floors
UFL = (TOP - MQ_T) / UF      # 3.34 m per floor
WW, WH = 1.2, 2.55           # window strip: tall, narrow - the vertical stripes of the photo
WSILL = .55

# stroke glyphs for the neon name (unit box, y up)
GLYPH = {
    "С": [(.6, .95, .1, .95), (.1, .95, 0, .78), (0, .78, 0, .22), (0, .22, .1, .05), (.1, .05, .6, .05)],
    "А": [(0, 0, .31, 1), (.31, 1, .62, 0), (.14, .36, .48, .36)],
    "Т": [(0, 1, .62, 1), (.31, 1, .31, 0)],
    "И": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, 0, .62, 1)],
    "Р": [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .86), (.62, .86, .62, .64), (.62, .64, .5, .5), (.5, .5, 0, .5)],
    "Ч": [(0, 1, 0, .5), (0, .5, .28, .4), (.28, .4, .28, 0), (.28, .5, .62, .5)],
    "Е": [(.6, 1, .05, 1), (.05, 1, .05, 0), (.05, 0, .6, 0), (.05, .5, .45, .5)],
    "Н": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, .5, .62, .5)],
    "Ъ": [(.26, 1, .26, 0), (.26, 1, .9, 1), (.58, 1, .58, 0),
          (.26, .52, .5, .52), (.5, .52, .5, .14), (.5, .14, .26, .14)],
    " ": [],
}
WID = {"Ъ": .9}
LAT = {
    "I": [(.06, 0, .06, 1), (0, 1, .12, 1), (0, 0, .12, 0)],
    "L": [(0, 1, 0, 0), (0, 0, .5, 0)],
    "T": [(0, 1, .6, 1), (.3, 1, .3, 0)],
    "E": [(.55, 1, 0, 1), (0, 1, 0, 0), (0, 0, .55, 0), (0, .5, .42, .5)],
    "A": [(0, 0, .3, 1), (.3, 1, .6, 0), (.13, .36, .47, .36)],
    "R": [(0, 0, 0, 1), (0, 1, .45, 1), (.45, 1, .58, .86), (.58, .86, .58, .66), (.58, .66, .45, .52), (.45, .52, 0, .52), (.3, .52, .6, 0)],
    "O": [(.05, 0, .5, 0), (.5, 0, .6, .25), (.6, .25, .6, .75), (.6, .75, .5, 1), (.5, 1, .05, 1), (.05, 1, 0, .75), (0, .75, 0, .25), (0, .25, .05, 0)],
    " ": [],
}
LWID = {}

# scorpion emblem, neon tubes (unit coords, y up, body centre at origin)
SCORP = [
    (-.02, .30, -.30, .62), (-.30, .62, -.54, .92), (-.30, .62, -.14, .98),
    (.02, .30, .30, .62), (.30, .62, .54, .92), (.30, .62, .14, .98),
    (0, .34, 0, -.28),
    (-.02, .06, -.34, -.02), (-.02, -.10, -.36, -.20), (-.02, -.24, -.30, -.38),
    (.02, .06, .34, -.02), (.02, -.10, .36, -.20), (.02, -.24, .30, -.38),
    (.03, -.28, .34, -.52), (.34, -.52, .56, -.80), (.56, -.80, .42, -1.02), (.42, -1.02, .18, -1.04),
]


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color, mat="lamp", shear=0.0):
    """One oriented stroke as a thin box on the wall frame (neon tube / letter stroke)."""
    x0 += shear * y0                                                 # slant -> cursive look
    x1 += shear * y1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, D)] + [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(nn, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, glyphs, widths, color, n0, n1, t=.16, adv=.76, mat="lamp", shear=0.0):
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in glyphs[ch]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t * h, n0, n1,
                     color, mat, shear)
        x += widths.get(ch, adv) * h
    return x


def _textw(s, h, widths, adv=.76):
    return sum(widths.get(c, adv) for c in s) * h


def _win(m, w, u, v, wd, h, r):
    """Recessed window strip: dark glass + thin frame, set into the pier wall."""
    g = -.10
    m.panel("glass", w, u + .02, v + .02, wd - .04, h - .04, g, _tint(GLASS, r.uniform(.85, 1.15)))
    f = .05
    m.block("pvc", w, u, v + h - f, wd, f, -.12, -.04, "#d8d4c8")
    m.block("pvc", w, u, v, wd, f, -.12, -.04, "#d8d4c8")
    m.block("pvc", w, u, v, f, h, -.12, -.04, "#d8d4c8")
    m.block("pvc", w, u + wd - f, v, f, h, -.12, -.04, "#d8d4c8")
    m.block("concrete", w, u - .06, v - .06, wd + .12, .06, .0, .05, PLINTH)   # sill


def _glassdoor(m, w, u, v, wd=1.6, h=2.55):
    """Bronze-framed double glass door with a transom (ground floor, as in the photo)."""
    m.block("metal", w, u - .09, v, .09, h + .09, .0, .09, BRONZE)
    m.block("metal", w, u + wd, v, .09, h + .09, .0, .09, BRONZE)
    m.block("metal", w, u - .09, v + h, wd + .18, .09, .0, .09, BRONZE)
    m.panel("glass_shop", w, u, v, wd, h, -.05, _tint(SHOPGL, 1.1))
    m.block("metal", w, u + wd / 2 - .03, v, .06, h, .0, .06, BRONZE)
    m.block("metal", w, u, v + h - .5, wd, .06, .0, .05, BRONZE)
    for s in (-1, 1):                                             # pull handles
        m.tube("metal", [w.at(u + wd / 2 + s * .12, v + .8, .07), w.at(u + wd / 2 + s * .12, v + 1.5, .07)], .02, 6, "#c8c2b4")


def _lightbox(m, w, u, v, wd=1.05, h=1.35, lamp=True, col=None):
    """Framed poster case on the wood piers (photo: small, backlit, eye level)."""
    m.block("metal", w, u - .07, v - .05, wd + .14, h + .1, .0, .1, BRONZE)
    m.panel("plaster", w, u, v, wd, h, .12, "#3b332a")               # dark case, photo
    m.panel("glass_shop", w, u + .09, v + .09, wd - .18, h - .18, .14, col or POSTER)
    if lamp:
        _lamp(m, w, u + wd / 2, v + h + .3)


def _lamp(m, w, u, v):
    """Small bracket lamp washing the wall (ground floor, photo)."""
    m.block("metal_dark", w, u - .05, v - .02, .1, .16, .0, .08, DARK)
    m.panel("lamp", w, u - .07, v - .05, .14, .1, .09, LAMP)


def _clad(m, w, gaps, v0, v1, n0=.005, n1=.05):
    """Wood boarding strips between openings (gaps = list of (u0, u1))."""
    cuts = sorted([0.0, w.L] + [x for g in gaps for x in g])
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        if any(g0 - .01 < mid < g1 + .01 for g0, g1 in gaps) or b - a < .05:
            continue
        for k in range(6):                                        # horizontal boards
            vb = v0 + (v1 - v0) * k / 6
            m.block("wood", w, a, vb + .012, b - a, (v1 - v0) / 6 - .024, n0, n1,
                    WOOD if k % 2 == 0 else _tint(WOOD, .9))


def _over(m, w, u0, u1, v0, v1):
    """Wood boards filling a cladding gap above/below an opening (no bare plaster left)."""
    if v1 - v0 < .05:
        return
    for k in range(6):
        vb = v0 + (v1 - v0) * k / 6
        m.block("wood", w, u0, vb + .012, u1 - u0, (v1 - v0) / 6 - .024, .005, .05,
                WOOD if k % 2 == 0 else _tint(WOOD, .9))


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    G = zg - z0                                                    # ground above wall base
    wc = P.get("wall_color") or PLASTER
    mq = P.get("wall_color2") or MARQ
    neon = P.get("accent") or NEON_G
    rc = P.get("roof_color") or ROOF
    E = {e["i"]: e for e in b.get("edges") or []}
    n = len(ring)
    ws = walls(ring, b.holes, z0, zg + TOP)
    party = {i for i, e in E.items() if e["party"] > .5}
    bands = [(MQ_T + k * UFL + WSILL, WH) for k in range(UF)]      # upper window bands

    # -------------------------------------------------- lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring, z0, zg + TOP, [], top_mat="flat", color=wc, top_color=rc)
        for i in (8, 9):                                           # marquee band, reads from afar
            _, w = ws[i]
            m.block("flat", w, .1, G + GF_H, (w.L - .2) if i == 8 else 26.9, MQ_T - GF_H, .02, MQ_D, mq)
        return

    # -------------------------------------------------- shared layout
    w9, w8 = ws[9][1], ws[8][1]
    n9 = max(1, round(w9.L / 3.0))
    n8 = max(1, round(w8.L / 3.0))
    b9 = [w9.L * (k + .5) / n9 for k in range(n9)]
    b8 = [w8.L * (k + .5) / n8 for k in range(n8)]
    doors9 = [4.8, 10.4, 16.0, 21.6]                               # ground-floor openings, edge 9
    boxes9 = [2.0, 7.6, 13.2, 18.8, 24.4]
    coll0, coll1 = 27.3, 31.3                                      # poster collage
    rest0, rest1 = 32.0, 41.0                                      # Il teatro frontage
    sid9 = 43.1
    doors8, boxes8 = [13.4], [4.6]
    ops = {9: [], 8: []}
    for i, bs in ((9, b9), (8, b8)):
        for v, h in bands:
            for u in bs:
                ops[i].append(Opening(u - WW / 2, G + v, WW, h, .16))
    for u in doors9:
        ops[9].append(Opening(u - .85, G + .02, 1.7, 2.62, .2))
    for u in boxes9:
        ops[9].append(Opening(u - .56, G + .98, 1.12, 1.39, .12))
    ops[9].append(Opening(coll0 + .3, G + .7, coll1 - coll0 - .6, 2.8, .12))
    ops[9].append(Opening(rest0 + .5, G + .3, rest1 - rest0 - 1.0, 2.7, .16))
    ops[9].append(Opening(sid9 - .55, G + .02, 1.1, 2.3, .16))
    for u in doors8:
        ops[8].append(Opening(u - .55, G + .02, 1.1, 2.3, .16))
    for u in boxes8:
        ops[8].append(Opening(u - .56, G + .98, 1.12, 1.39, .12))
    cw = {}                                                        # courtyard-side windows
    for i in range(n):
        if i in (8, 9) or i in party:
            continue
        _, w = ws[i]
        if w.L < 2.4:
            continue
        k = max(1, round(w.L / 3.4))
        cw[i] = [w.L * (j + .5) / k for j in range(k)]
        ops[i] = []
        for v, h in bands[1:]:
            for u in cw[i]:
                ops[i].append(Opening(u - .65, G + v + .15, 1.3, 1.8, .14))

    # -------------------------------------------------- lod 1
    if lod == 1:
        m.prism("plaster", ring, z0, zg + TOP, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        for i in (8, 9):
            _, w = ws[i]
            legL = (w.L - .2) if i == 8 else 26.9
            m.block("plastic", w, .1, G + GF_H, legL, MQ_T - GF_H, .02, MQ_D, mq)
            m.block("lamp", w, .1, G + 5.4, legL, .07, MQ_D - .04, MQ_D + .03, neon)
            for v, h in bands:
                for u in (b9 if i == 9 else b8):
                    m.panel("glass", w, u - WW / 2, G + v, WW, h, .02, GLASS)
            m.panel("wood", w, .2, G + .1, w.L - .4, GF_H - .2, .02, WOOD)
            m.panel("glass_shop", w, .5, G + .3, w.L - 1.0, 2.6, .03, SHOPGL)
        return

    # -------------------------------------------------- lod 0: walls + windows
    for i in range(n):
        _, w = ws[i]
        col = _tint(wc, r.uniform(.97, 1.03))
        if i in party:
            m.wall("plaster", w, color=_tint(wc, .9))
            continue
        m.wall("plaster", w, ops.get(i) or [], col)
        if i in (8, 9):
            for v, h in bands:
                for u in (b9 if i == 9 else b8):
                    _win(m, w, u - WW / 2, G + v, WW, h, r)
            nb = n9 if i == 9 else n8
            fw = 1.7
            for k in range(nb + 1):
                u = k * w.L / nb
                m.block("plaster_rough", w, u - fw / 2, G + MQ_T, fw, TOP - MQ_T, .01, .22,
                        _tint(PIER, r.uniform(.96, 1.04)))
            m.block("plaster_rough", w, 0, G + MQ_T - .12, w.L, .12, .01, .2, PIER)
        else:
            for u in (cw.get(i) or []):
                for v, h in bands[1:]:
                    m.panel("glass", w, u - .63, G + v + .17, 1.26, 1.76, -.06, _tint(GLASS, r.uniform(.85, 1.1)))
                    m.block("concrete", w, u - .72, G + v + .06, 1.44, .07, .0, .05, PLINTH)

    # ---- ground floor on the street legs: boarding, doors, poster cases
    for i in (9, 8):
        _, w = ws[i]
        if i == 9:
            gaps = ([(u - .95, u + .95) for u in doors9] + [(u - .6, u + .6) for u in boxes9]
                    + [(coll0, coll1), (rest0, rest1), (sid9 - .7, sid9 + .7)])
        else:
            gaps = [(u - .7, u + .7) for u in doors8] + [(u - .6, u + .6) for u in boxes8]
        _clad(m, w, gaps, G + .38, G + GF_H)
        m.block("concrete", w, 0, G, w.L, .38, .02, .09, PLINTH)   # base band
        for u in (doors9 if i == 9 else doors8):                   # board over/under every opening
            _over(m, w, u - .95, u + .95, G + 2.68, G + GF_H)
        for u in (boxes9 if i == 9 else boxes8):
            _over(m, w, u - .6, u + .6, G + .38, G + .96)
            _over(m, w, u - .6, u + .6, G + 2.41, G + GF_H)
        if i == 9:
            _over(m, w, coll0, coll1, G + 3.57, G + GF_H)
            _over(m, w, rest0, rest1, G + 3.05, G + GF_H)
            _over(m, w, sid9 - .7, sid9 + .7, G + 2.43, G + GF_H)
    for u in doors9:
        _glassdoor(m, w9, u - .8, G + .02, 1.6, 2.55)
    for k, u in enumerate(boxes9):
        _lightbox(m, w9, u - .525, G + 1.0, 1.05, 1.35, col=POST_COLS[k % len(POST_COLS)])
    for u in doors8:
        _glassdoor(m, w8, u - .55, G + .02, 1.1, 2.3)
    for k, u in enumerate(boxes8):
        _lightbox(m, w8, u - .525, G + 1.0, 1.05, 1.35, col=POST_COLS[(k + 2) % len(POST_COLS)])
    m.block("metal", w8, .35, G + .55, 2.2, 3.1, .02, .13, DARK)   # big theatre poster
    m.panel("glass_shop", w8, .45, G + .65, 2.0, 2.9, .14, "#b9ac8d")
    m.tube("metal", [w8.at(.12, G + .3, .1), w8.at(.12, G + TOP - .3, .1)], .06, 6, "#7a5a42")

    # ---- poster collage + Il teatro restaurant past the marquee end
    m.block("metal", w9, coll0, G + .6, coll1 - coll0, 2.95, .02, .1, DARK)
    for k in range(3):
        m.panel("glass_shop", w9, coll0 + .15 + k * 1.28, G + .75, 1.16, 2.65, .11, _tint(POSTER, (1.0, .88, .95)[k]))
    m.block("metal", w9, rest0, G + .15, rest1 - rest0, .35, .02, .12, BRONZE)
    m.panel("glass_shop", w9, rest0 + .5, G + .35, rest1 - rest0 - 1.0, 2.65, -.04, _tint(SHOPGL, 1.15))
    for k in range(4):
        m.block("metal", w9, rest0 + .5 + k * (rest1 - rest0 - 1.0) / 3 - .04, G + .35, .08, 2.65, .0, .07, BRONZE)
    m.block("plastic", w9, rest0 + 1.2, G + 3.05, 6.6, .72, .04, .22, RED)     # lit fascia
    _text(m, w9, rest0 + 1.8, G + 3.2, .42, "IL TEATRO", LAT, LWID, NEON_W, .23, .26, t=.14)
    _glassdoor(m, w9, rest0 + 3.6, G + .02, 1.6, 2.55)
    _glassdoor(m, w9, sid9 - .55, G + .02, 1.1, 2.3)

    # ---- the marquee: two legs wrapping the corner
    ext = .35                                                       # legs reach into the corner box
    for i, (u0, u1) in ((9, (-ext, 26.9)), (8, (.06, w8.L - .15 + ext))):
        _, w = ws[i]
        m.block("metal_dark", w, u0, G + GF_H, u1 - u0, MQ_T - GF_H, .02, MQ_D, mq)
        m.quad("lamp", w.at(u0 + .04, G + GF_H - .03, .1), w.at(u1 - .04, G + GF_H - .03, .1),
               w.at(u1 - .04, G + GF_H - .03, MQ_D - .1), w.at(u0 + .04, G + GF_H - .03, MQ_D - .1),
               "#caa273")                                           # warm-lit soffit (photo: bright)
        for k in range(10):                                         # neon-green slat lines
            m.block("lamp", w, u0 + .06, G + GF_H + .22 + k * .35, u1 - u0 - .12, .055, MQ_D - .06, MQ_D + .04, neon)
        for u in np.arange(.9, u1 - .6, 1.35):                      # underside downlights, a long row
            m.quad("lamp", w.at(u - .13, G + GF_H - .06, MQ_D * .25), w.at(u + .13, G + GF_H - .06, MQ_D * .25),
                   w.at(u + .13, G + GF_H - .06, MQ_D * .8), w.at(u - .13, G + GF_H - .06, MQ_D * .8), LAMP)
    # chamfer face across the corner: the slat lines turn it continuously (photo)
    X = w9.at(-1.2, 0, MQ_D)[:2]
    Y = w8.at(w8.L + 1.2, 0, MQ_D)[:2]
    Wc = Wall(X, Y, z0, zg + MQ_T)
    if float(np.dot(Wc.n, w8.n + w9.n)) < 0:
        Wc = Wall(Y, X, z0, zg + MQ_T)
    m.block("metal_dark", Wc, 0, G + GF_H, Wc.L, MQ_T - GF_H, -4.5, .02, mq)
    m.quad("lamp", Wc.at(.08, G + GF_H - .03, -4.0), Wc.at(Wc.L - .08, G + GF_H - .03, -4.0),
           Wc.at(Wc.L - .08, G + GF_H - .03, -.1), Wc.at(.08, G + GF_H - .03, -.1),
           "#caa273")
    for k in range(10):
        m.block("lamp", Wc, .1, G + GF_H + .22 + k * .35, Wc.L - .2, .055, -.02, .06, neon)
    s = "САТИРИЧЕН ТЕАТЪР"                                         # name neon, long leg
    h = 1.5
    tw = _textw(s, h, WID, adv=.70)
    _text(m, w9, 1.6, G + 5.5, h, s, GLYPH, WID, NEON_W, MQ_D + .02, MQ_D + .12, t=.13,
          adv=.70, shear=.38)                                       # slanted, cursive as in the photo
    _seg(m, w9, 2.2, G + 5.32, 1.6 + tw, G + 5.44, .11, MQ_D + .02, MQ_D + .1, NEON_W)  # swash underline
    sc = 1.8                                                       # scorpion emblem, short leg
    for x0, y0, x1, y1 in SCORP:
        _seg(m, w8, 8.4 + x0 * sc, G + 5.85 + y0 * sc, 8.4 + x1 * sc, G + 5.85 + y1 * sc,
             .15, MQ_D + .02, MQ_D + .1, NEON_W)
    m.block("lamp", w8, 8.4 + .1 * sc - .07, G + 5.85 - 1.12 * sc, .14, .14, MQ_D + .02, MQ_D + .1, NEON_W)

    # ---- roof
    flat_roof(m, b, zg + TOP, lod, r, parapet=.55, color=rc)