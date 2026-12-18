"""Best Western Plus Lozenets hotel, Св. Наум 23, Lozenets (cell c24_08, region r2_0).

A six-storey (21.9 m) renovated office block of the late socialist era, converted into a
mid-size hotel: 16 x 15 m square plan, flat roof with a low parapet, regular five-bay
facades on three sides (the east side is a party wall). The renovation reads as a hotel:
light warm-grey plaster, white aluminium windows with sills and a few French balconies,
a darker stone-plinth ground floor with tall lobby glazing, and on the Св. Наум facade
the entrance - a recessed glass portal under a steel canopy, steps up from the pavement,
the blue-and-gold "BEST WESTERN PLUS / LOZENETS" fascia above it and the street number
by the door. No invented logo: name lettering only.

Params: wall_color, wall_color2 (trim), accent (sign blue), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, walls, _tint
from parts.clutter import ac_unit, downpipe
from parts.windows import window as win_unit
from parts.roofs import flat_roof

WALL = "#ddd3c0"          # warm sun-faded plaster, renovated
TRIM = "#efece1"          # white trim, window surrounds
PLINTH = "#847f76"        # grey stone-plinth ground floor
BLUE = "#1d3d78"          # sign box
GOLD = "#d9b45c"          # sign lettering
WHITE = "#f0ede2"
GLASS = "#5d6d78"         # sky glass
SHOPGL = "#45525b"        # dark lobby glass
IRON = "#3a3d40"
STEEL = "#565b60"
CONC = "#b3aea4"

# levels above zg (m): tall lobby floor + five upper storeys, parapet top at 21.9
GZ = 0.0
FLOORS = [4.4, 7.8, 11.2, 14.6, 18.0]     # floor levels 1..5 above zg
EAVES = 21.4                              # roof deck
PARA = 0.55                               # parapet above the deck -> 21.9
WW, WH = 1.7, 1.9                         # upper-floor window
SILL = 0.95
LW, LH = 2.4, 3.34                        # ground-floor lobby glazing (head meets the string course)
EU, EW = 0.0, 2.6                         # entrance width (u set per wall)

GLYPH = {  # stroke letters, unit box h=1, for the sign and the number plate
    "B": [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .55, .85), (.55, .85, .55, .65), (.55, .65, .42, .52),
          (.42, .52, 0, .52), (.45, .52, .6, .38), (.6, .38, .6, .15), (.6, .15, .45, 0), (.45, 0, 0, 0)],
    "E": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .5, .45, .5), (0, 0, .55, 0)],
    "S": [(.55, .85, .12, .98), (.12, .98, 0, .75), (0, .75, .1, .58), (.1, .58, .5, .42),
          (.5, .42, .6, .22), (.6, .22, .48, .05), (.48, .05, .05, .15)],
    "T": [(0, 1, .62, 1), (.31, 1, .31, 0)],
    "W": [(0, 1, .14, 0), (.14, 0, .31, .6), (.31, .6, .48, 0), (.48, 0, .62, 1)],
    "R": [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .55, .85), (.55, .85, .55, .65), (.55, .65, .42, .52),
          (.42, .52, 0, .52), (.3, .52, .6, 0)],
    "N": [(0, 0, 0, 1), (0, 1, .55, 0), (.55, 0, .55, 1)],
    "P": [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .55, .85), (.55, .85, .55, .65), (.55, .65, .42, .5), (.42, .5, 0, .5)],
    "L": [(0, 1, 0, 0), (0, 0, .5, 0)],
    "U": [(0, 1, 0, .22), (0, .22, .27, 0), (.27, 0, .55, .22), (.55, .22, .55, 1)],
    "O": [(.27, 0, .45, .1), (.45, .1, .55, .5), (.55, .5, .45, .9), (.45, .9, .27, 1),
          (.27, 1, .09, .9), (.09, .9, 0, .5), (0, .5, .09, .1), (.09, .1, .27, 0)],
    "H": [(0, 0, 0, 1), (.55, 0, .55, 1), (0, .5, .55, .5)],
    "Z": [(0, 1, .55, 1), (.55, 1, 0, 0), (0, 0, .55, 0)],
    "2": [(0, .8, .1, .95), (.1, .95, .35, 1), (.35, 1, .55, .88), (.55, .88, .52, .68), (.52, .68, 0, .06),
          (0, .06, 0, 0), (0, 0, .55, 0)],
    "3": [(0, .88, .3, 1), (.3, 1, .55, .8), (.55, .8, .3, .52), (.3, .52, .58, .36), (.58, .36, .55, .12),
          (.55, .12, .3, 0), (.3, 0, .02, .12)],
}


def _adv(c):
    return .36 if c == " " else .74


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


def _glaze(m, w, u0, u1, v0, v1, r, door=False):
    """Lobby glazing: recessed dark glass, metal frame, mullions, (optional) door leaves."""
    g = -.1
    m.panel("glass_shop", w, u0, v0, u1 - u0, v1 - v0, g, _tint(SHOPGL, r.uniform(.92, 1.1)))
    m.block("metal", w, u0 - .05, v1 - .08, u1 - u0 + .1, .08, .0, .05, IRON)
    m.block("metal", w, u0 - .05, v0, .08, v1 - v0, .0, .05, IRON)
    m.block("metal", w, u1 - .03, v0, .08, v1 - v0, .0, .05, IRON)
    m.block("metal", w, u0, v0, u1 - u0, .1, .0, .04, IRON)
    for um in np.arange(u0 + 1.2, u1 - .5, 1.2):
        m.block("metal", w, um - .03, v0, .06, v1 - v0, .0, .04, IRON)
    m.block("metal", w, u0 - .05, v0 + 2.42, u1 - u0 + .1, .07, g, g + .05, IRON)      # transom bar
    m.block("metal", w, u0, v0, u1 - u0, .3, g + .01, g + .05, "#565b60")              # kick plate
    if door:
        uc = (u0 + u1) / 2
        m.block("metal", w, uc - .95, v0, 1.9, 2.3, .0, .06, IRON)
        m.panel("glass", w, uc - .9, v0 + .05, 1.8, 2.2, .02, _tint(GLASS, .9))
        m.block("metal_dark", w, uc - .03, v0, .06, 2.3, .01, .07, IRON)
        for s in (-1, 1):
            m.block("metal_dark", w, uc + s * .12 - .015, v0 + .8, .03, .6, .03, .09, "#8b8f92")


def _steps(m, w, uc, gz, gv, wd, depth=.32):
    """Steps from ground gz up to floor gv (wall-local v)."""
    if gv - gz < .06:
        return
    n = max(1, min(5, int(round((gv - gz) / .16))))
    rise = (gv - gz) / n
    for k in range(n):
        m.block("concrete", w, uc - wd / 2, gz + k * rise, wd, rise + .004, .04, .04 + (n - k) * depth, CONC)


def _sign(m, w, uc, v, bc, r):
    """Blue fascia band with the hotel name in gold/white lettering."""
    wd, h = 5.2, .82
    m.block("plastic", w, uc - wd / 2 - .05, v - .04, wd + .1, h + .08, .03, .14, "#2a2e33")
    m.block("plastic", w, uc - wd / 2, v, wd, h, .14, .28, bc)
    h1 = .36
    _text(m, w, uc - _tw(h1, "BEST WESTERN PLUS") / 2, v + .4, h1, "BEST WESTERN PLUS", GOLD, .29, .33)
    h2 = .19
    _text(m, w, uc - _tw(h2, "LOZENETS") / 2, v + .1, h2, "LOZENETS", WHITE, .29, .33)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0, z1 = b.zg, b.z0, b.z1
    gz = zg - z0                                   # floor level in wall-local v
    wc = P.get("wall_color") or WALL
    tc = P.get("wall_color2") or TRIM
    bc = P.get("accent") or BLUE
    rc = P.get("roof_color") or "#6e6a63"
    ws = walls(ring, None, z0, z1)

    # ==================================================== lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== lod 1: blocks + glass strips
    if lod == 1:
        m.prism("plaster", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        for i, (e, w) in enumerate(ws):
            if w.L < 1.2 or (e and e["party"] > .5):
                continue
            g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
            m.panel("concrete", w, 0, g0, w.L, gz - g0 + .02, .02, PLINTH)
            n = max(1, round(w.L / 3.2))
            for F in FLOORS:
                for k in range(n):
                    u = (k + .5) * w.L / n - WW / 2
                    m.panel("glass", w, u, gz + F + SILL, WW, WH, .02, GLASS)
            m.panel("glass_shop", w, .5, gz + .1, w.L - 1.0, LH, .02, SHOPGL)
            if i == 3:
                m.panel("plastic", w, w.L / 2 - 2.6, gz + 4.45, 5.2, .82, .05, bc)
                m.block("concrete", w, w.L / 2 - 1.7, gz + 2.6, 3.4, .14, .05, 1.5, STEEL)
        return

    # ==================================================== lod 0
    for i, (e, w) in enumerate(ws):
        party = bool(e and e["party"] > .5)
        col = _tint(wc, r.uniform(.97, 1.03))
        g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
        if w.L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        n = max(1, round(w.L / 3.2))
        ops = []
        if not party:
            for F in FLOORS:
                for k in range(n):
                    u = (k + .5) * w.L / n - WW / 2
                    ops.append(Opening(u, gz + F + SILL, WW, WH, .16))
            # ground floor: lobby glazing bays, entrance bay left free on the street side
            ent = (i == 3)
            eu = w.L / 2
            for k in range(n):
                u0 = (k + .5) * w.L / n - LW / 2
                if ent and abs((k + .5) * w.L / n - eu) < .1:
                    continue
                if u0 > .6 and u0 + LW < w.L - .6:
                    ops.append(Opening(u0, gz + .06, LW, LH, .18))
            if ent:
                ops.append(Opening(eu - EW / 2, gz, EW, 2.5, .3))
        m.wall("plaster", w, ops, col)
        if party:
            m.block("concrete", w, 0, g0, w.L, gz - g0 + .02, .005, .04, PLINTH)
            continue
        # ---- upper floors: windows, sills, variety
        for F in FLOORS:
            for k in range(n):
                u = (k + .5) * w.L / n - WW / 2
                v = gz + F + SILL
                win_unit(m, w, u, v, WW, WH, 0, "white", r, sill=True)
                if r.random() < .3:
                    _juliet(m, w, u + WW / 2, v, WW + .25)
                if r.random() < .22 and F > FLOORS[0]:
                    ac_unit(m, w, u + WW + .25, v + .1, r)
        # ---- renovation language: a white band under every floor + corner pilasters
        for F in FLOORS[1:]:
            m.block("plaster", w, 0, gz + F - .22, w.L, .18, .005, .05, TRIM)
        for uc in (.3, w.L - .3):
            m.block("plaster", w, uc - .22, g0, .44, gz + EAVES - g0, .005, .045, _tint(tc, .97))
        # ---- ground floor: plinth (split around the entrance), lobby glazing
        ent = (i == 3)
        eu = w.L / 2
        segs = [(0.0, w.L)]
        if ent:
            segs = [(0.0, eu - EW / 2 - .1), (eu + EW / 2 + .1, w.L)]
        for a, c in segs:
            if c - a > .3:
                m.block("concrete", w, a, g0, c - a, gz - g0 + .02, .005, .05, PLINTH)
        m.block("plaster", w, 0, gz + 3.4, w.L, .28, .005, .06, TRIM)     # string course over the lobby
        for k in range(n):
            u0 = (k + .5) * w.L / n - LW / 2
            if ent and abs((k + .5) * w.L / n - eu) < .1:
                continue
            if u0 > .6 and u0 + LW < w.L - .6:
                _glaze(m, w, u0, u0 + LW, gz + .06, gz + .06 + LH, r)
        # ---- entrance on the Sv. Naum facade
        if ent:
            _portal(m, w, eu, gz, g0, r, bc)
            _sign(m, w, eu, gz + 4.45, bc, r)
            m.block("plastic", w, eu + EW / 2 + .22, gz + 1.45, .36, .5, .01, .06, TRIM)   # number plate
            _text(m, w, eu + EW / 2 + .27, gz + 1.52, .32, "23", "#4a4438", .07, .1)
        # ---- downpipes at the free corners
        downpipe(m, w, .25, g0 + .2, gz + EAVES - .6)
        downpipe(m, w, w.L - .25, g0 + .2, gz + EAVES - .6)

    # ---- roof: deck behind a low parapet, stair house and kit on top
    flat_roof(m, b, z1 - PARA, lod, r, parapet=PARA, color=rc)


def _portal(m, w, uc, gz, g0, r, bc):
    """Recessed glass portal: back wall of glass, door leaves, steel canopy, steps."""
    g = -.34
    m.panel("glass_shop", w, uc - EW / 2, gz, EW, 2.5, g, _tint(SHOPGL, 1.05))
    m.block("metal", w, uc - EW / 2 - .08, gz, .08, 2.58, g, .04, IRON)
    m.block("metal", w, uc + EW / 2, gz, .08, 2.58, g, .04, IRON)
    m.block("metal", w, uc - EW / 2 - .08, gz + 2.5, EW + .16, .08, g, .04, IRON)
    # door: leaves of glass, slim bars in front of them (flat panels, no buried volumes)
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
    # steel canopy
    vc, dep = gz + 2.72, 1.5
    m.block("metal_dark", w, uc - 1.8, vc, 3.6, .12, .02, dep, STEEL)
    _steps(m, w, uc, g0, gz, 3.0)
    # side pilasters beside the portal
    for s in (-1, 1):
        u0 = uc + s * (EW / 2 + .15)
        m.block("plaster", w, u0 - (.12 if s > 0 else 0), gz, .12, 2.6, .005, .07, TRIM)