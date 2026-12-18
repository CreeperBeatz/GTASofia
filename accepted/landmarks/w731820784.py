"""Embassy of Kazakhstan (Посолство на Република Казахстан), Св. Св. Кирил и Методий 37, Sofia.
A 1929 two-storey villa (cadastre: 2 floors, government) in the interwar Sofia villa manner:
cream sun-faded plaster with white trim, a grey plinth, tall white-framed windows in five
bays on the street facade with the entrance in the centre bay under a flat entablature
hood, a string course between floors, a big dentilled cornice and a low hipped roof of
muted red tile with one chimney. Behind a low iron fence: two flagpoles with the azure
Kazakhstan flag, and a three-line Cyrillic plaque beside the door.
No reference photo exists in the project; the type follows photos/landmarks/r17427860_2.jpg
(interwar villa) and w166203601_1.jpg (embassy: fence, flag, plaque).

Params: wall_color, wall_color2 (trim), roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, _tint
from parts.roofs import pitched_roof
from parts.clutter import downpipe

PLASTER = "#e6d9b6"          # cream sun-faded villa plaster
TRIM = "#f0ead6"             # white trim
PLINTH = "#9a958a"           # grey stone plinth
ROOF = "#8d4a38"             # muted red tile
GLASS = "#5d7183"            # sky-reflecting window glass
DOOR = "#4a3628"             # dark wood door
IRON = "#2a2c2e"             # fence iron
AZURE = "#00afca"            # Kazakhstan flag azure
GOLD = "#fec50c"             # Kazakhstan flag sun

# levels above zg (metres)
GF_H, F1_S, F1_H = 3.75, 4.35, 2.15
GW, GH = 1.35, 2.3           # ground-floor window
FW, FH = 1.25, 2.15          # first-floor window
SILL_G, SILL_F = 1.0, .62    # sills above zg
FENCE_D, FENCE_H = .95, 1.0  # fence offset from wall, height
POLE_H = 8.5

GLYPH = {  # stroke letters, unit box, for the embassy plaque
    "П": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "Л": [(0, 0, .22, 1), (.22, 1, .78, 1), (.78, 1, .78, 0), (.78, 0, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "В": [(0, 0, 0, 1), (0, 1, .55, 1), (.55, 1, .62, .9), (.62, .9, .62, .62), (.62, .62, .55, .52),
          (.55, .52, 0, .52), (.55, .52, .66, .42), (.66, .42, .66, .12), (.66, .12, .55, 0), (.55, 0, 0, 0)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "А": [(0, 0, .31, .98), (.31, .98, .62, 0), (.12, .38, .5, .38)],
    "Р": [(0, 0, 0, 1), (0, 1, .55, 1), (.55, 1, .62, .9), (.62, .9, .62, .62), (.62, .62, .55, .52),
          (.55, .52, 0, .52)],
    "Е": [(0, 0, 0, 1), (0, 1, 1, 1), (0, .5, .85, .5), (0, 0, 1, 0)],
    "Б": [(0, 0, 0, 1), (0, 1, .85, 1), (0, .5, .8, .5), (.8, .5, .8, 0), (.8, 0, 0, 0)],
    "У": [(0, 1, .5, 0), (1, 1, .5, 0), (.5, .4, .5, 0)],
    "И": [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)],
    "К": [(0, 0, 0, 1), (0, .5, .9, 1), (0, .5, .9, 0)],
    "З": [(0, 1, .75, 1), (.75, 1, .75, .55), (.75, .55, .3, .55), (.3, .55, .75, .45),
          (.75, .45, .75, 0), (.75, 0, 0, 0)],
    "Х": [(0, 0, 1, 1), (0, 1, 1, 0)],
}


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
        x += .78 * h
    return x


def _tw(h, s):
    return sum(.78 * h for _ in s)


# ------------------------------------------------------------------ facade furniture
def _surround(m, w, u, v, wd, h, t=.1, p=.04, col=TRIM):
    m.block("plaster", w, u - t, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u + wd, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u - t, v + h, wd + 2 * t, t, .005, p, col)


def _sill(m, w, u, v, wd, p=.06, col=TRIM):
    m.block("concrete", w, u - .09, v - .07, wd + .18, .07, .005, p, col)


def _win(m, w, u, v, wd, h, r, shut=False):
    """Frame, glass, glazing bars and sill of one already-cut opening."""
    g = -.09
    m.panel("glass", w, u + .02, v + .02, wd - .04, h - .04, g, _tint(GLASS, r.uniform(.9, 1.12)))
    f = .05
    m.panel("pvc", w, u, v, wd, f, -.03, TRIM)
    m.panel("pvc", w, u, v + h - f, wd, f, -.03, TRIM)
    m.panel("pvc", w, u, v, f, h, -.03, TRIM)
    m.panel("pvc", w, u + wd - f, v, f, h, -.03, TRIM)
    m.panel("pvc", w, u + wd / 2 - .022, v, .044, h, -.05, TRIM)
    m.panel("pvc", w, u, v + h * .72, wd, .044, -.05, TRIM)
    _sill(m, w, u, v, wd)
    _surround(m, w, u, v, wd, h)


def _steps(m, w, uc, gz, gv, wd):
    """Steps from pavement level gz up to the floor level gv (wall-local v)."""
    if gv - gz < .06:
        return
    nst = max(1, min(5, int(round((gv - gz) / .16))))
    rise = (gv - gz) / nst
    for k in range(nst):
        m.block("concrete", w, uc - wd / 2, gz + k * rise, wd, rise + .004, .04, .04 + (nst - k) * .28, "#b4afa5")


def _plaque(m, w, u, v):
    """White plaque, three stroke-Cyrillic lines, beside the door."""
    wd, hh = .95, .72
    m.block("plaster", w, u - .04, v - .04, wd + .08, hh + .08, .01, .035, _tint(TRIM, .98))
    m.block("plaster", w, u, v, wd, hh, .02, .03, "#f4f1e6")
    h = .115
    for k, s in enumerate(("ПОСОЛСТВО", "НА РЕПУБЛИКА", "КАЗАХСТАН")):
        _text(m, w, u + (wd - _tw(h, s)) / 2, v + hh - .17 - k * .2, h, s, "#3a3a3c", .04, .06)


def _flagpole(m, w, u, g0, r):
    """Pole with the azure Kazakhstan flag and its gold sun."""
    top = g0 + POLE_H
    m.tube("metal", [w.at(u, g0, FENCE_D), w.at(u, top, FENCE_D)], .06, 6, "#7d7a72")
    m.block("concrete", w, u - .12, g0, .24, .3, .0, .24, "#a9a49a")          # pole base
    v0 = top - 1.05
    m.quad("fabric", w.at(u + .06, v0, FENCE_D - .01), w.at(u + 1.75, v0, FENCE_D - .01),
           w.at(u + 1.75, top - .06, FENCE_D - .01), w.at(u + .06, top - .06, FENCE_D - .01), AZURE)
    cu, cv = u + .9, v0 + .5                                                  # gold sun
    for k in range(12):
        a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        m.tri("fabric", [w.at(cu, cv, FENCE_D), w.at(cu + .21 * math.cos(a0), cv + .21 * math.sin(a0), FENCE_D),
                         w.at(cu + .21 * math.cos(a1), cv + .21 * math.sin(a1), FENCE_D)], color=GOLD)
    for k in range(16):                                                       # rays
        a = 2 * math.pi * k / 16
        _seg(m, w, cu + .24 * math.cos(a), cv + .24 * math.sin(a),
             cu + .34 * math.cos(a), cv + .34 * math.sin(a), .022, FENCE_D - .005, FENCE_D + .01, GOLD)
    m.block("plastic", w, u + .06, v0, .05, 1.0, FENCE_D - .02, FENCE_D + .02, "#0090a8")  # hoist band


def _fence(m, w, g0, skip):
    """Low iron fence along the street: posts, two rails, vertical bars, gate gap."""
    u = 0.0
    while u < w.L:
        if not any(abs(u - c) < 1.3 for c in skip):
            m.block("metal_dark", w, u - .02, g0, .04, FENCE_H, FENCE_D - .02, FENCE_D + .02, IRON)
        u += 2.4
    m.tube("metal_dark", [w.at(0, g0 + FENCE_H, FENCE_D), w.at(w.L, g0 + FENCE_H, FENCE_D)], .022, 4, IRON)
    m.tube("metal_dark", [w.at(0, g0 + FENCE_H - .45, FENCE_D), w.at(w.L, g0 + FENCE_H - .45, FENCE_D)], .018, 4, IRON)
    u = .12
    while u < w.L:
        if not any(abs(u - c) < 1.25 for c in skip):
            m.block("metal_dark", w, u - .011, g0 + .12, .022, FENCE_H - .18, FENCE_D - .011, FENCE_D + .011, IRON)
        u += .24


# ------------------------------------------------------------------ the building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    gv = zg - z0
    wc = P.get("wall_color") or PLASTER
    tc = P.get("wall_color2") or TRIM
    rc = P.get("roof_color") or ROOF
    ws = walls(ring, None, z0, zg + 7.5)
    n = len(ring)
    bays = {5: [1.58, 4.73, 7.89, 11.05, 14.2],      # street facade, entrance in the middle bay
            3: [1.6, 4.6, 7.65, 10.7],               # south side
            4: [1.5, 4.4, 7.3, 10.1],                # east side
            2: [2.3], 1: [1.75]}                     # short sides
    door_u = 7.89
    prof = [(0, 0), (-.04, 0), (-.04, .09), (-.02, .09), (-.02, .26), (-.16, .34), (-.22, .45)]

    # ==================================================== lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring, z0, zg + 7.5, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== lod 1
    if lod == 1:
        m.prism("plaster", ring, z0, zg + 7.5, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        pitched_roof(m, b, zg + 7.5, lod, r, "hipped", 27, .5, rc, 0, 0)
        m.sweep("plaster", prof, ring, zg + 7.5 - .45, closed=True, color=tc)
        for i, bs in bays.items():
            if i not in ws or ws[i][1].L < 1.2:
                continue
            _, w = ws[i]
            for v, wd, h in ((zg + SILL_G - z0, GW, GH), (zg + F1_S - z0, FW, FH)):
                for u in bs:
                    m.panel("glass", w, u - wd / 2, v, wd, h, .02, GLASS)
            if i == 5:
                m.panel("door", w, door_u - .6, gv, 1.2, 2.2, .03, DOOR)
        return

    # ==================================================== lod 0
    for i in range(n):
        e, w = ws[i]
        col = _tint(wc, r.uniform(.97, 1.03))
        if i == 0 or w.L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        bs = bays.get(i)
        g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
        ops = []
        for u in bs:
            if i == 5 and abs(u - door_u) < .01:
                ops.append(Opening(u - .62, g0 + .02, 1.24, 2.42, .22))
            else:
                ops.append(Opening(u - GW / 2, gv + SILL_G, GW, GH, .16))
                ops.append(Opening(u - FW / 2, gv + F1_S, FW, FH, .16))
        m.wall("plaster", w, ops, col)
        # ---- window furniture
        for u in bs:
            if i == 5 and abs(u - door_u) < .01:
                continue
            _win(m, w, u - GW / 2, gv + SILL_G, GW, GH, r)
            _win(m, w, u - FW / 2, gv + F1_S, FW, FH, r)
            if i == 5 and r.random() < .3:
                m.block("plaster", w, u - .16, gv + F1_S + FH + .12, .32, .1, .005, .05, tc)  # little drip
        # ---- plinth, string course, cornice
        m.block("concrete", w, 0, g0, w.L, .5, .005, .045, PLINTH)
        m.block("plaster", w, 0, gv + 3.62, w.L, .22, .005, .04, tc)
        m.sweep("plaster", prof, [tuple(w.p), tuple(w.p + w.d * w.L)], zg + 7.5 - .45, color=tc)
        # ---- entrance on the street facade
        if i == 5:
            from parts.entrances import entrance
            entrance(m, w, door_u, gv, lod, "house", r)
            m.block("plaster", w, door_u - 1.15, gv + 2.5, 2.3, .34, .005, .5, tc)      # entablature hood
            m.block("plaster", w, door_u - 1.25, gv + 2.84, 2.5, .1, .005, .56, tc)     # hood coping
            for sx in (-1, 1):
                m.block("plaster", w, door_u + sx * 1.05 - .07, gv, .14, 2.5, .005, .12, tc)  # hood jambs
            _plaque(m, w, door_u + 1.35, g0 + 1.35)
            _steps(m, w, door_u, g0, gv, 2.0)
            _fence(m, w, g0, [door_u])
            _flagpole(m, w, door_u - 2.2, g0, r)
            _flagpole(m, w, door_u + 2.2, g0, r)
        if i in (5, 3, 4):
            downpipe(m, w, w.L - .3, g0 + .5, zg + 7.5 - .45, 0)

    # ---- roof: hipped red tile over everything
    pitched_roof(m, b, zg + 7.5, lod, r, "hipped", 27, .55, rc, 0, 1)