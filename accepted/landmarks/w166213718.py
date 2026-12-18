"""Maison Sofia Hotel (w166213718), bul. Атанас Дуков 36, Krasno Selo (region r2_0).

A renovated socialist-era hotel block: a 42-point boomerang plan (a north-south wing with
a north-east wing) of 1500 m2, four floors, flat roof behind a low parapet. The renovation
reads as a quiet city hotel: cream sun-faded plaster, white string courses over the lobby
and between floors, a grey stone plinth, tall dark lobby glazing on every facade, and on
the long Атанас Дуков side the entrance - a recessed glass portal under a steel canopy,
steps up from the pavement, the charcoal fascia box with gold "MAISON SOFIA" / white
"HOTEL" and the street number by the door. No invented logo: name lettering only.

Params: wall_color, wall_color2 (trim), accent (sign), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, walls, _tint
from parts.clutter import ac_unit, downpipe, patch
from parts.windows import window as win_unit
from parts.roofs import flat_roof

WALL = "#d8ccb3"          # cream sun-faded plaster, renovated block
TRIM = "#efe9da"          # white trim: string courses, surrounds
PLINTH = "#7b7668"        # grey stone-plinth base
FASCIA = "#1a1b1d"        # charcoal-bronze sign box
GOLD = "#c9a24b"          # sign lettering
WHITE = "#f2efe6"
GLASS = "#5d6d78"         # sky glass
SHOPGL = "#45525b"        # dark lobby glass
IRON = "#3a3d40"
STEEL = "#565b60"
CONC = "#b3aea4"
ROOF = "#5f5c55"          # grey bitumen deck

# levels above zg (m): tall lobby floor + three upper storeys, parapet top at z1
FLOORS = [3.95, 7.60, 11.25]      # floor levels 1..3 above zg
EAVES = 14.9                              # wall head above zg (= z1 - z0 - gz)
PARA = 0.55                               # parapet above the deck -> top at z1
WW, WH = 1.7, 1.95                        # upper-floor window
SILL = 0.9
LW, LH = 2.6, 3.3                         # ground-floor lobby glazing
EW, EH = 2.6, 2.5                         # entrance bay width / height
NSHOW = 11                                # bays on the show facade (centre bay = door)

GLYPH = {  # stroke letters, unit box h=1, for the sign and the number plate
    "M": [(0, 0, 0, 1), (0, 1, .31, .48), (.31, .48, .62, 1), (.62, 1, .62, 0)],
    "A": [(0, 0, .31, 1), (.31, 1, .62, 0), (.135, .4, .485, .4)],
    "I": [(.23, 0, .23, 1)],
    "S": [(.55, .85, .12, .98), (.12, .98, 0, .75), (0, .75, .1, .58), (.1, .58, .5, .42),
          (.5, .42, .6, .22), (.6, .22, .48, .05), (.48, .05, .05, .15)],
    "O": [(.27, 0, .45, .1), (.45, .1, .55, .5), (.55, .5, .45, .9), (.45, .9, .27, 1),
          (.27, 1, .09, .9), (.09, .9, 0, .5), (0, .5, .09, .1), (.09, .1, .27, 0)],
    "N": [(0, 0, 0, 1), (0, 1, .55, 0), (.55, 0, .55, 1)],
    "F": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .52, .45, .52)],
    "H": [(0, 0, 0, 1), (.55, 0, .55, 1), (0, .5, .55, .5)],
    "T": [(0, 1, .62, 1), (.31, 1, .31, 0)],
    "E": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .5, .45, .5), (0, 0, .55, 0)],
    "L": [(0, 1, 0, 0), (0, 0, .5, 0)],
    "3": [(0, .88, .3, 1), (.3, 1, .55, .8), (.55, .8, .3, .52), (.3, .52, .58, .36), (.58, .36, .55, .12),
          (.55, .12, .3, 0), (.3, 0, .02, .12)],
    "6": [(.52, .9, .3, 1), (.3, 1, .12, .86), (.12, .86, .03, .55), (.03, .55, 0, .3),
          (0, .3, .14, .08), (.14, .08, .36, 0), (.36, 0, .54, .1), (.54, .1, .56, .32),
          (.56, .32, .42, .52), (.42, .52, .16, .5), (.16, .5, .02, .34)],
}


def _adv(c):
    return .38 if c == " " else (.46 if c == "I" else .74)


def _tw(h, s):
    return sum(_adv(c) * h for c in s)


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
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
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0, n1):
    t = .16 * h
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPH[ch]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += _adv(ch) * h
    return x


def _juliet(m, w, uc, v, wd=1.9, dep=.34):
    """French balcony: slab + slim metal rail in front of the window."""
    m.block("concrete", w, uc - wd / 2, v - .15, wd, .15, 0, dep, CONC)
    m.tube("metal_dark", [w.at(uc - wd / 2 + .03, v + .95, dep - .03), w.at(uc + wd / 2 - .03, v + .95, dep - .03)], .02, 4, IRON)
    for sx in (-1, 1):
        m.tube("metal_dark", [w.at(uc + sx * (wd / 2 - .03), v + .95, .02), w.at(uc + sx * (wd / 2 - .03), v + .95, dep - .03)], .02, 4, IRON)
    for u in np.arange(uc - wd / 2 + .1, uc + wd / 2 - .08, .15):
        m.block("metal_dark", w, u - .012, v + .02, .024, .93, dep - .05, dep - .02, IRON)


def _glaze(m, w, u0, u1, v0, v1, r):
    """Lobby glazing: recessed dark glass, metal frame, mullions."""
    g = -.1
    m.panel("glass_shop", w, u0, v0, u1 - u0, v1 - v0, g, _tint(SHOPGL, r.uniform(.92, 1.1)))
    m.block("metal", w, u0 - .05, v1 - .08, u1 - u0 + .1, .08, .0, .05, IRON)
    m.block("metal", w, u0 - .05, v0, .08, v1 - v0, .0, .05, IRON)
    m.block("metal", w, u1 - .03, v0, .08, v1 - v0, .0, .05, IRON)
    m.block("metal", w, u0, v0, u1 - u0, .1, .0, .04, IRON)
    for um in np.arange(u0 + 1.2, u1 - .5, 1.2):
        m.block("metal", w, um - .03, v0, .06, v1 - v0, .0, .04, IRON)
    m.block("metal", w, u0 - .05, v0 + 2.42, u1 - u0 + .1, .07, g, g + .05, IRON)      # transom bar
    m.block("metal", w, u0, v0, u1 - u0, .3, g + .01, g + .05, STEEL)                  # kick plate


def _steps(m, w, uc, gz, gv, wd, depth=.32):
    """Steps from ground gz up to floor gv (wall-local v)."""
    if gv - gz < .06:
        return
    n = max(1, min(5, int(round((gv - gz) / .16))))
    rise = (gv - gz) / n
    for k in range(n):
        m.block("concrete", w, uc - wd / 2, gz + k * rise, wd, rise + .004, .04, .04 + (n - k) * depth, CONC)


def _sign(m, w, uc, v, r):
    """Charcoal fascia box: gold MAISON SOFIA over white HOTEL."""
    h1, s1 = .46, "MAISON SOFIA"
    h2, s2 = .22, "HOTEL"
    wd = max(_tw(h1, s1), _tw(h2, s2)) + 1.5
    h = 1.2
    m.block("plastic", w, uc - wd / 2 - .06, v - .05, wd + .12, h + .1, .03, .13, _tint(FASCIA, .72))
    m.block("plastic", w, uc - wd / 2, v, wd, h, .13, .21, FASCIA)
    _text(m, w, uc - _tw(h1, s1) / 2, v + .58, h1, s1, GOLD, .22, .26)
    _text(m, w, uc - _tw(h2, s2) / 2, v + .16, h2, s2, WHITE, .22, .26)
    return wd


def _portal(m, w, uc, gz, g0, r):
    """Recessed glass portal: back wall of glass, door leaves, steel canopy, steps."""
    g = -.34
    m.panel("glass_shop", w, uc - EW / 2, gz, EW, EH, g, _tint(SHOPGL, 1.05))
    m.block("metal", w, uc - EW / 2 - .08, gz, .08, EH + .08, g, .04, IRON)
    m.block("metal", w, uc + EW / 2, gz, .08, EH + .08, g, .04, IRON)
    m.block("metal", w, uc - EW / 2 - .08, gz + EH, EW + .16, .08, g, .04, IRON)
    gl = -.28
    for s in (-1, 1):
        m.panel("glass", w, uc + s * .5 - .46, gz + .05, .92, 2.2, gl, _tint(GLASS, 1.3))
    fr = -.26
    for a, b, c, d in ((uc - 1.0, gz, uc - .94, gz + 2.32), (uc + .94, gz, uc + 1.0, gz + 2.32),
                       (uc - 1.0, gz + 2.26, uc + 1.0, gz + 2.32), (uc - .03, gz, uc + .03, gz + 2.32),
                       (uc - 1.0, gz, uc + 1.0, gz + .06)):
        m.panel("metal_dark", w, a, b, c - a, d - b, fr, IRON)
    for s in (-1, 1):
        m.block("metal_dark", w, uc + s * .14 - .02, gz + .85, .04, .55, -.25, -.18, "#9aa0a3")   # handles
    vc, dep = gz + 2.72, 1.5
    m.block("metal_dark", w, uc - 1.8, vc, 3.6, .12, .02, dep, STEEL)
    _steps(m, w, uc, g0, gz, 3.0)
    for s in (-1, 1):                                                              # side pilasters
        u0 = uc + s * (EW / 2 + .15)
        m.block("plaster", w, u0 - (.12 if s > 0 else 0), gz, .12, 2.6, .005, .07, TRIM)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0, z1 = b.zg, b.z0, b.z1
    gz = zg - z0                                   # floor level in wall-local v
    wc = P.get("wall_color") or WALL
    tc = P.get("wall_color2") or TRIM
    bc = P.get("accent") or FASCIA
    rc = P.get("roof_color") or ROOF
    ws = walls(ring, None, z0, z1)
    show = int(np.argmax([w.L for _, w in ws]))    # longest wall = the Атанас Дуков facade

    # ==================================================== lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== lod 1: blocks + glass strips
    if lod == 1:
        m.prism("plaster", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        for i, (e, w) in enumerate(ws):
            if w.L < 1.2:
                continue
            g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
            m.panel("concrete", w, 0, g0, w.L, gz - g0 + .02, .02, PLINTH)
            n = NSHOW if i == show else max(1, round(w.L / 3.2))
            bw = w.L / n
            ww = min(WW, bw - .9)
            for F in FLOORS:
                for k in range(n):
                    if ww >= .8:
                        m.panel("glass", w, (k + .5) * bw - ww / 2, gz + F + SILL, ww, WH, .02, GLASS)
            lw = min(LW, bw - .6)
            if lw >= 1.0:
                for k in range(n):
                    u0 = (k + .5) * bw - lw / 2
                    if i == show and k == n // 2:
                        continue
                    if u0 > .3 and u0 + lw < w.L - .3:
                        m.panel("glass_shop", w, u0, gz + .06, lw, LH, .02, SHOPGL)
            if i == show:
                m.block("plastic", w, w.L / 2 - 2.6, gz + 3.05, 5.2, 1.2, .05, .17, bc)
                m.block("metal_dark", w, w.L / 2 - 1.8, gz + 2.72, 3.6, .12, .05, 1.5, STEEL)
        return

    # ==================================================== lod 0
    for i, (e, w) in enumerate(ws):
        party = bool(e and e["party"] > .5)
        col = _tint(wc, r.uniform(.97, 1.03))
        g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
        if w.L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        is_show = (i == show) and not party
        n = NSHOW if is_show else max(1, round(w.L / 3.2))
        bw = w.L / n
        ww = min(WW, bw - .9)
        lw = min(LW, bw - .6)
        ops = []
        if not party:
            for F in FLOORS:
                if ww < .8:
                    continue
                for k in range(n):
                    ops.append(Opening((k + .5) * bw - ww / 2, gz + F + SILL, ww, WH, .16))
            ke = n // 2 if is_show else -1
            for k in range(n):
                u0 = (k + .5) * bw - lw / 2
                if k == ke or lw < 1.0 or u0 <= .3 or u0 + lw >= w.L - .3:
                    continue
                ops.append(Opening(u0, gz + .06, lw, LH, .18))
            if is_show:
                ops.append(Opening(w.L / 2 - EW / 2, gz, EW, EH, .3))
        m.wall("plaster", w, ops, col)
        if party:
            continue
        # ---- plinth (split around the entrance bay)
        eu = w.L / 2
        segs = [(0.0, w.L)]
        if is_show:
            segs = [(0.0, eu - EW / 2 - .1), (eu + EW / 2 + .1, w.L)]
        for a, c in segs:
            if c - a > .3:
                m.block("concrete", w, a, g0, c - a, gz - g0 + .02, .005, .05, PLINTH)
        # ---- renovation language: white string courses
        for v in (gz + 3.50, gz + 7.40, gz + 11.05):
            m.block("plaster", w, 0, v, w.L, .18, .005, .05, tc)
        # ---- upper floors: windows, sills, variety
        if ww >= .8:
            for F in FLOORS:
                for k in range(n):
                    u = (k + .5) * bw - ww / 2
                    v = gz + F + SILL
                    win_unit(m, w, u, v, ww, WH, 0, "white", r, sill=True)
                    if F >= FLOORS[1] and r.random() < .18:
                        _juliet(m, w, u + ww / 2, v, ww + .25)
                    if not is_show and F >= FLOORS[1] and r.random() < .12 and bw - ww >= 1.15:
                        ac_unit(m, w, u + ww + .18, v + .1, r)
        # ---- lobby glazing
        ke = n // 2 if is_show else -1
        for k in range(n):
            u0 = (k + .5) * bw - lw / 2
            if k == ke or lw < 1.0 or u0 <= .3 or u0 + lw >= w.L - .3:
                continue
            _glaze(m, w, u0, u0 + lw, gz + .06, gz + .06 + LH, r)
        # ---- entrance on the Атанас Дуков facade
        if is_show:
            g0e = ground(*w.at(eu, 0, .9)[:2]) - z0
            _portal(m, w, eu, gz, g0e, r)
            _sign(m, w, eu, gz + 3.05, r)
            m.block("plastic", w, eu + 1.52, gz + 1.28, .52, .52, .01, .05, tc)        # number plate
            _text(m, w, eu + 1.52 + (.52 - _tw(.28, "36")) / 2, gz + 1.39, .28, "36", "#4a4438", .06, .09)
        # ---- a few sun-bleached plaster patches on the upper walls
        if w.L >= 6 and r.random() < .3:
            F = FLOORS[r.randrange(len(FLOORS))]
            pw = r.uniform(1.2, 2.6)
            pu = r.uniform(.6, w.L - .6 - pw)
            patch(m, w, pu, pu + pw, gz + F + .08, gz + F + .80, _tint(col, r.uniform(.93, .975)), t=.05)
        # ---- downpipe on the long walls
        if w.L >= 10:
            downpipe(m, w, .35, g0 + .2, gz + EAVES - .8)

    # ---- roof: deck behind a low parapet, stair house and kit on top
    flat_roof(m, b, z1 - PARA, lod, r, parapet=PARA, color=rc)