"""Младежки театър „Николай Бинев" (Youth Theatre), бул. Княз Александър Дондуков 8-10, Sofia Centre.

No photo survives for this one, so it is built as a plain 1970s civic theatre block on the
data outline: 18 m, ground floor + four floors of punched windows on pale plaster, a long
shopfront glazing along the boulevard (edge 4), the main portal with a wide formal stair
(the street sits ~2.5 m below the lobby floor), a white neon name band over the portal and
the little "Alcohol & Tabakoff" shopfront at the west end of the frontage.

Params: wall_color, wall_color2 (sign fascia), accent (neon), roof_color."""
import math
import numpy as np
from ks import Wall, Opening
from ks.data import ground
from arch.utility import _ccw, walls, _tint
from parts.roofs import flat_roof

# ---- colours ----
PLASTER = "#cfc8b8"          # pale sun-faded plaster
PLASTER2 = "#bfb7a6"         # ground floor band, a touch darker
FRAME = "#d8d4c8"            # window frames
GLASS = "#3e4b55"            # upper window glass
SHOPGL = "#57504a"           # shopfront glass
DARK = "#2c2a26"
FASCIA = "#33302c"           # sign panel over the portal
NEON_W = "#fff6e0"           # neon name
LAMP = "#ffe9b8"
RED = "#8d3a30"              # shop sign, muted brick red
ROOF = "#6b675f"

GF_H = 4.2                   # ground floor height
UF = 4                       # upper floors
UFL = 3.45
TOP = GF_H + UF * UFL        # 18.0 = z1 - zg
ENT = 36.31                  # portal centre, u along edge 4
SHOP = 45.67                 # Alcohol & Tabakoff, u along edge 4
LOBBY = 26.07                # theatre lobby glazing centre

# stroke glyphs for the neon name (unit box, y up)
GLYPH = {
    "М": [(0, 0, 0, 1), (0, 1, .31, .5), (.31, .5, .62, 1), (.62, 1, .62, 0)],
    "Л": [(.06, 0, .22, 1), (.22, 1, .62, 1), (.62, 1, .62, 0)],
    "Д": [(.2, .25, .8, .25), (.2, .25, .2, .85), (.2, .85, .8, .85), (.8, .85, .8, .25),
          (.2, .25, .08, 0), (.8, .25, .92, 0)],
    "Е": [(.6, 1, .05, 1), (.05, 1, .05, 0), (.05, 0, .6, 0), (.05, .5, .45, .5)],
    "К": [(0, 0, 0, 1), (0, .45, .6, 1), (0, .45, .6, 0)],
    "Ж": [(.31, 0, .31, 1), (0, 1, .31, .62), (0, 0, .31, .38), (.62, 1, .31, .62), (.62, 0, .31, .38)],
    "И": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, 0, .62, 1)],
    "Т": [(0, 1, .62, 1), (.31, 1, .31, 0)],
    "А": [(0, 0, .31, 1), (.31, 1, .62, 0), (.14, .36, .48, .36)],
    "Ъ": [(.26, 1, .26, 0), (.26, 1, .9, 1), (.58, 1, .58, 0),
          (.26, .52, .5, .52), (.5, .52, .5, .14), (.5, .14, .26, .14)],
    "Р": [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .86), (.62, .86, .62, .64), (.62, .64, .5, .5), (.5, .5, 0, .5)],
    " ": [],
}
WID = {"Ъ": .9}
LAT = {
    "A": [(0, 0, .3, 1), (.3, 1, .6, 0), (.13, .36, .47, .36)],
    "L": [(0, 1, 0, 0), (0, 0, .5, 0)],
    "C": [(.6, .95, .1, .95), (.1, .95, 0, .78), (0, .78, 0, .22), (0, .22, .1, .05), (.1, .05, .6, .05)],
    "O": [(.05, 0, .5, 0), (.5, 0, .6, .25), (.6, .25, .6, .75), (.6, .75, .5, 1), (.5, 1, .05, 1), (.05, 1, 0, .75), (0, .75, 0, .25), (0, .25, .05, 0)],
    "H": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, .5, .62, .5)],
    "&": [(.55, 1, .1, .4), (.1, .4, .1, .16), (.1, .16, .45, 0), (.45, 0, .6, .25), (.6, .25, .18, .72)],
    "T": [(0, 1, .6, 1), (.3, 1, .3, 0)],
    "B": [(0, 0, 0, 1), (0, 1, .45, 1), (.45, 1, .58, .86), (.58, .86, .58, .64), (.58, .64, .45, .52), (.45, .52, 0, .52),
          (.45, .52, .6, .38), (.6, .38, .6, .14), (.6, .14, .45, 0), (.45, 0, 0, 0)],
    "K": [(0, 0, 0, 1), (0, .45, .6, 1), (0, .45, .6, 0)],
    "F": [(0, 0, 0, 1), (0, 1, .6, 1), (0, .5, .45, .5)],
    " ": [],
}


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color, mat="lamp"):
    """One oriented stroke as a thin box on the wall frame (neon tube / letter stroke)."""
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


def _text(m, w, u, v, h, s, glyphs, widths, color, n0, n1, t=.16, adv=.76, mat="lamp"):
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in glyphs[ch]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t * h, n0, n1, color, mat)
        x += widths.get(ch, adv) * h
    return x


def _textw(s, h, widths, adv=.76):
    return sum(widths.get(c, adv) for c in s) * h


def _win(m, w, u, v, wd, h, r):
    """Punched window: recessed glass, thin frame, concrete sill (civic slab rhythm)."""
    m.panel("glass", w, u + .02, v + .02, wd - .04, h - .04, -.09, _tint(GLASS, r.uniform(.82, 1.05)))
    f = .05
    m.block("pvc", w, u, v + h - f, wd, f, -.11, -.03, FRAME)
    m.block("pvc", w, u, v, wd, f, -.11, -.03, FRAME)
    m.block("pvc", w, u, v, f, h, -.11, -.03, FRAME)
    m.block("pvc", w, u + wd - f, v, f, h, -.11, -.03, FRAME)
    m.block("concrete", w, u - .06, v - .06, wd + .12, .06, .0, .05, PLASTER2)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    G = zg - z0
    wc = P.get("wall_color") or PLASTER
    fc = P.get("wall_color2") or FASCIA
    neon = P.get("accent") or NEON_W
    rc = P.get("roof_color") or ROOF
    E = {e["i"]: e for e in b.get("edges") or []}
    n = len(ring)
    ws = walls(ring, b.holes, z0, zg + TOP)
    party = {i for i, e in E.items() if e["party"] > .5}
    w4 = ws[4][1]
    floors = [G + GF_H + k * UFL for k in range(UF)]          # floor lines above ground

    # -------------------------------------------------- lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring, z0, zg + TOP, [], top_mat="flat", color=wc, top_color=rc)
        m.block("flat", w4, .5, G + 4.5, 11.5, 1.1, .02, .15, fc)
        return

    # -------------------------------------------------- shared layout
    ops, wins = {}, {}
    for i in range(n):
        if i in party:
            continue
        _, w = ws[i]
        if w.L < 1.2:
            continue
        ops[i] = []
        if i == 4:
            ops[4].append(Opening(ENT - 2.3, G, 4.6, 3.6, .3))          # portal recess
            for u0, u1 in ((1.0, 22.3), (22.6, 29.9), (30.2, 32.5), (40.2, 43.4), (SHOP - 2.1, SHOP + 2.1)):
                ops[4].append(Opening(u0, G + .25, u1 - u0, 2.6 if u0 > SHOP - 3 else 3.15, .12))
        bays = max(1, round(w.L / (3.3 if i in (4, 3) else 3.6)))
        wl = []
        for k in range(bays):
            u = w.L * (k + .5) / bays
            if i == 4 and (abs(u - ENT) < 3.2 or u > SHOP - 2.4 or u > w.L - 1.0):
                continue
            for v in floors:
                wl.append((u, v + .8))
                ops[i].append(Opening(u - .75, v + .8, 1.5, 1.9, .14))
        wins[i] = wl
        if i == 0:                                                     # west end: one service door
            ops[0].append(Opening(w.L - 3.0, G + .02, 1.1, 2.3, .16))

    # -------------------------------------------------- lod 1
    if lod == 1:
        m.prism("plaster", ring, z0, zg + TOP, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        m.panel("glass_shop", w4, 1.0, G + .2, 21.3, 3.2, .03, SHOPGL)
        m.panel("glass_shop", w4, 40.2, G + .2, 3.2, 3.2, .03, SHOPGL)
        m.block("plastic", w4, ENT - 3.4, G + 3.6, 6.8, .3, .02, 2.4, DARK)      # portal canopy
        m.block("plastic", w4, ENT - 6.0, G + 4.5, 12.0, 1.1, .02, .14, fc)      # sign fascia
        for i in (4, 3, 2, 0):
            _, w = ws[i]
            for u, v in wins.get(i, []):
                m.panel("glass", w, u - .75, v, 1.5, 1.9, .02, GLASS)
        return

    # -------------------------------------------------- lod 0: walls + windows
    for i in range(n):
        _, w = ws[i]
        col = _tint(wc, r.uniform(.97, 1.03))
        if i in party:
            m.wall("plaster", w, color=_tint(wc, .9))
            continue
        m.wall("plaster", w, ops.get(i) or [], col)
        for v in floors:                                               # floor band, civic rhythm
            m.block("concrete", w, .0, G + v - .14 - G, w.L, .2, .01, .06, _tint(PLASTER2, .97))
        for u, v in wins.get(i, []):
            _win(m, w, u - .75, v, 1.5, 1.9, r)
            if r.random() < .2:                                         # a few AC units
                m.block("metal", w, u + .9, v - .28, .48, .34, .02, .24, "#b9b6ac")
        if i != 4:
            continue
        # ---- ground floor shopfront on the boulevard frontage
        for u0, u1 in ((1.0, 22.3), (30.2, 32.5), (40.2, 43.4)):
            npan = max(1, round((u1 - u0) / 2.2))                   # panes with subtle tint drift
            for k in range(npan):
                pu = u0 + k * (u1 - u0) / npan
                m.panel("glass_shop", w, pu + .05, G + .68, (u1 - u0) / npan - .1, 2.72, -.05,
                        _tint(SHOPGL, r.uniform(.85, 1.3)))
            m.block("plastic", w, u0, G + .25, u1 - u0, .43, .04, .1, "#3d3831")   # kick spandrel
            for u in np.arange(u0 + .8, u1 - .4, 1.65):
                m.block("metal_dark", w, u - .04, G + .2, .08, 3.25, .0, .1, DARK)
            m.block("metal_dark", w, u0, G + 3.4, u1 - u0, .12, .0, .12, DARK)
        m.panel("glass_shop", w, 22.6, G + .25, 7.3, 3.15, -.05, _tint(SHOPGL, 1.3))   # lobby, lit deeper
        m.panel("lamp", w, 23.0, G + .5, 6.5, 2.6, -.03, LAMP)              # glow of the lit lobby
        for u in np.arange(23.0, 29.6, 1.3):                               # mullions in front of it
            m.block("metal_dark", w, u - .035, G + .35, .07, 2.9, -.01, .05, DARK)
        m.block("metal_dark", w, 23.0, G + 3.1, 6.5, .1, -.01, .05, DARK)   # head rail
        # shopfront: Alcohol & Tabakoff
        m.panel("glass_shop", w, SHOP - 2.1, G + .25, 4.2, 2.6, -.05, _tint(SHOPGL, .9))
        m.block("metal", w, SHOP - 2.2, G + .2, .1, 2.75, .0, .1, DARK)
        m.block("metal", w, SHOP + 2.1, G + .2, .1, 2.75, .0, .1, DARK)
        m.block("plastic", w, SHOP - 2.3, G + 2.95, 4.6, .75, .04, .2, RED)
        s = "ALCOHOL & TABAKOFF"
        tw = _textw(s, .4, {})
        _text(m, w, SHOP - tw / 2, G + 3.1, .4, s, LAT, {}, NEON_W, .21, .25, t=.14)

    # ---- the portal: recess, glass, canopy, sign, stair
    _, w = ws[4]
    m.panel("glass_shop", w, ENT - 2.25, G + .02, 4.5, 3.5, -.28, _tint(SHOPGL, 1.15))
    for s in (-1, 1):
        m.block("metal", w, ENT + s * .05 - (.04 if s > 0 else .0), G + .02, .08, 2.7, -.26, -.2, FRAME)
    m.block("metal", w, ENT - 1.15, G + .02, .06, 2.7, -.26, -.2, FRAME)
    m.block("metal", w, ENT + 1.09, G + .02, .06, 2.7, -.26, -.2, FRAME)
    m.block("metal", w, ENT - 1.15, G + 2.66, 2.3, .06, -.26, -.2, FRAME)
    for s in (-1, 1):                                                     # portal piers, project 25 cm
        m.block("concrete", w, ENT + s * 2.3 - (.8 if s > 0 else 0), G, .8, 3.6, .02, .25, PLASTER2)
        m.block("metal_dark", w, ENT + s * 2.7 - .05, G + 2.5, .1, .16, .25, .33, DARK)
        m.panel("lamp", w, ENT + s * 2.7 - .07, G + 2.48, .14, .1, .34, LAMP)   # pier bracket lamp
    m.block("concrete", w, ENT - 3.3, G + 3.6, 6.6, .35, .02, 2.6, PLASTER2)        # canopy, wider
    m.block("lamp", w, ENT - 3.0, G + 3.56, 6.0, .06, 1.7, 2.5, LAMP)              # canopy downlight
    m.block("plastic", w, ENT - 6.0, G + 4.5, 12.0, 1.1, .02, .14, fc)             # sign fascia
    s = "МЛАДЕЖКИ ТЕАТЪР"
    h = .82
    tw = _textw(s, h, WID)
    _text(m, w, ENT - tw / 2, G + 4.62, h, s, GLYPH, WID, neon, .15, .19, t=.13)
    # formal stair: the boulevard sits below the lobby floor
    p = w.at(ENT, 0, 4.6)
    gz = ground(p[0], p[1]) - z0
    nr = max(8, int(round((G - gz) / .175)))
    rise = (G - gz) / nr
    for k in range(nr):
        m.block("concrete", w, ENT - 3.0, gz - .35, 6.0, (k + 1) * rise + .35, .05, 4.6 - k * .3)
    for s in (-1, 1):
        u0 = ENT + s * 3.0 - (.65 if s > 0 else 0)
        ns = 6                                                          # parapet follows the pitch
        for k in range(ns):
            n0 = 4.7 - (k + 1) * (4.65 / ns)
            n1 = 4.7 - k * (4.65 / ns)
            top = gz + (G - gz) * (k + 1) / ns + 1.0
            m.block("concrete", w, u0, gz - .35, .65, top - gz + .35, n0, n1, _tint(PLASTER2, .97))
            m.block("concrete", w, u0 - .02, top, .69, .08, n0, n1, PLASTER)

    # ---- roof
    flat_roof(m, b, zg + TOP, lod, r, parapet=.6, color=rc)