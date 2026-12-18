# -*- coding: utf-8 -*-
"""Landmark: Стадион Виваком Арена – Георги Аспарухов (Vivacom Arena, home of PFC Levski
Sofia), cell c39_23. The mapped polygon is the MAIN STAND: a 126 x 42 m five-storey
concrete block (15.2 m to the top) on the south-west side of the bowl, field to the
north-east. What the real building shows (cityphotos 1..5):

  * south-west facade (edge 1, 126 m): white panel cladding on the ground floor with
    recessed gate bays (numbered 1 and 5), the glazed VIP lobby in the middle and
    turnstile grilles to the south-east; above, a dark fascia band, then three storeys
    of blue glass curtain wall in the middle bays, a faded blue photo-mural of the
    old club team to the north-west ("STADIUM GEORGI ASPARUHOV" in letters on top)
    and a second blue mural to the south-east under a black "ВИВАКОМ АРЕНА" band;
    the white parapet band carries the big blue name "СТАДИОН ГЕОРГИ АСПАРУХОВ";
  * the north-west cap (edge 0) carries the big blue video screen high on the wall;
  * the field side (edge 5): bare concrete with a row of dark vomitory portals at the
    mapped entrances, advertising boards along the base and floor joint lines;
  * flat roof with parapet, cap stones, a stair bulkhead, vents and small floodlights
    on the parapet; plain concrete end caps with the mapped side doors.

Only the building itself is modelled (the bowl, pitch and floodlight masts stand
outside the mapped footprint). No invented logos: sponsor boards are plain colour
panels, the name signs use the real names.

Params: wall_color, accent (name lettering), roof_color."""
import math
import numpy as np
from ks import Wall, ground

# ------------------------------------------------------------------ colours (muted)
WALL = "#cdcdc8"          # weathered light concrete
WALL_D = "#9d9992"        # concrete in shade / joints
WHITE = "#e8e9e4"         # off-white panel cladding and parapet band
DARK = "#43464b"          # dark grey frames, mullions, spandrels
BLACK = "#1a1b1d"         # the Vivacom band
GLASS = "#4c6f92"         # blue reflection glass
GLASS_D = "#3c5875"
SPAND = "#3568ae"         # the bright royal-blue spandrel bands
MURAL = "#5d87ab"         # faded blue photo mural
MURAL_D = "#4d7699"
MURAL_L = "#6d92b2"
ORANGE = "#e07b14"        # Vivacom orange (name lettering only)
NAME = "#2b5ea6"          # blue name letters
AD = ["#20486e", "#c9cbc6", "#a5652a", "#2c2f33", "#7c2f26", "#4a6b8a", "#8a8d88"]
SCREEN = "#17324e"
STEEL = "#8d9298"
ROOF = "#87857f"

# ------------------------------------------------------------------ stroke font
# unit box: x 0..0.64, y 0..1 (baseline 0); each stroke (x0, y0, x1, y1)
_G = {
    "С": (.64, [(.60, .88, .32, 1.), (.32, 1., .06, .84), (.06, .84, 0, .5), (0, .5, .06, .16), (.06, .16, .32, 0), (.32, 0, .60, .12)]),
    "T": (.60, [(0, 1, .60, 1), (.30, 1, .30, 0)]),
    "А": (.64, [(0, 0, .30, 1), (.30, 1, .64, 0), (.15, .40, .49, .40)]),
    "Д": (.68, [(.14, .10, .54, .10), (.14, .10, .24, 1.), (.54, .10, .44, 1.), (.24, 1, .44, 1), (.02, .10, .66, .10), (.10, .10, .10, -.14), (.58, .10, .58, -.14)]),
    "И": (.64, [(0, 0, 0, 1), (.64, 0, .64, 1), (0, 1, .64, 0)]),
    "О": (.66, [(0, .30, .32, 0), (.32, 0, .66, .30), (.66, .30, .66, .70), (.66, .70, .32, 1), (.32, 1, 0, .70), (0, .70, 0, .30)]),
    "Н": (.64, [(0, 0, 0, 1), (.64, 0, .64, 1), (0, .5, .64, .5)]),
    "Г": (.56, [(0, 0, 0, 1), (0, 1, .56, 1)]),
    "Т": (.60, [(0, 1, .60, 1), (.30, 1, .30, 0)]),
    "Е": (.58, [(0, 0, 0, 1), (0, 1, .54, 1), (0, .5, .46, .5), (0, 0, .54, 0)]),
    "Р": (.62, [(0, 0, 0, 1), (0, 1, .44, 1), (.44, 1, .62, .82), (.62, .82, .62, .60), (.62, .60, .44, .46), (.44, .46, 0, .46)]),
    "П": (.64, [(0, 0, 0, 1), (0, 1, .64, 1), (.64, 1, .64, 0)]),
    "У": (.64, [(0, 1, .34, .30), (.64, 1, .34, .30), (.34, .30, .24, -.16)]),
    "Х": (.64, [(0, 0, .64, 1), (0, 1, .64, 0)]),
    "В": (.62, [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .60, .86), (.60, .86, .60, .64), (.60, .64, .42, .52), (.42, .52, 0, .52),
                (.42, .52, .62, .38), (.62, .38, .62, .14), (.62, .14, .42, 0), (.42, 0, 0, 0)]),
    "К": (.62, [(0, 0, 0, 1), (.58, 1, .08, .50), (.08, .50, .58, 0)]),
    "М": (.70, [(0, 0, 0, 1), (0, 1, .35, .28), (.35, .28, .70, 1), (.70, 1, .70, 0)]),
    "S": (.60, [(.05, 1, .57, 1), (.05, 1, .05, .55), (.05, .55, .57, .55), (.57, .55, .57, 0), (.57, 0, .05, 0)]),
    "A": (.64, [(0, 0, .30, 1), (.30, 1, .64, 0), (.15, .40, .49, .40)]),
    "D": (.64, [(0, 0, 0, 1), (0, 1, .34, 1), (.34, 1, .64, .70), (.64, .70, .64, .30), (.64, .30, .34, 0), (.34, 0, 0, 0)]),
    "I": (.30, [(.15, 0, .15, 1)]),
    "U": (.64, [(0, 1, 0, .26), (0, .26, .32, 0), (.32, 0, .64, .26), (.64, .26, .64, 1)]),
    "M": (.72, [(0, 0, 0, 1), (0, 1, .36, .30), (.36, .30, .72, 1), (.72, 1, .72, 0)]),
    "G": (.66, [(.60, .88, .32, 1), (.32, 1, .06, .84), (.06, .84, 0, .5), (0, .5, .06, .16), (.06, .16, .32, 0), (.32, 0, .60, .12),
                (.60, .12, .60, .46), (.60, .46, .34, .46)]),
    "E": (.58, [(0, 0, 0, 1), (0, 1, .54, 1), (0, .5, .46, .5), (0, 0, .54, 0)]),
    "O": (.66, [(0, .30, .32, 0), (.32, 0, .66, .30), (.66, .30, .66, .70), (.66, .70, .32, 1), (.32, 1, 0, .70), (0, .70, 0, .30)]),
    "R": (.62, [(0, 0, 0, 1), (0, 1, .44, 1), (.44, 1, .62, .82), (.62, .82, .62, .60), (.62, .60, .44, .46), (.44, .46, 0, .46)]),
    "H": (.64, [(0, 0, 0, 1), (.64, 0, .64, 1), (0, .5, .64, .5)]),
    "P": (.62, [(0, 0, 0, 1), (0, 1, .44, 1), (.44, 1, .62, .82), (.62, .82, .62, .60), (.62, .60, .44, .46), (.44, .46, 0, .46)]),
    "V": (.64, [(0, 1, .32, 0), (.32, 0, .64, 1)]),
    "W": (.80, [(0, 1, .16, 0), (.16, 0, .40, .62), (.40, .62, .64, 0), (.64, 0, .80, 1)]),
    "F": (.56, [(0, 0, 0, 1), (0, 1, .54, 1), (0, .52, .44, .52)]),
    "B": (.62, [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .60, .86), (.60, .86, .60, .64), (.60, .64, .42, .52), (.42, .52, 0, .52),
                (.42, .52, .62, .38), (.62, .38, .62, .14), (.62, .14, .42, 0), (.42, 0, 0, 0)]),
    "L": (.54, [(0, 1, 0, 0), (0, 0, .52, 0)]),
    "1": (.40, [(.06, .76, .24, 1), (.24, 1, .24, 0)]),
    "5": (.60, [(.56, 1, .10, 1), (.10, 1, .06, .56), (.06, .56, .36, .64), (.36, .64, .58, .48), (.58, .48, .58, .16), (.58, .16, .32, 0), (.32, 0, .06, .10)]),
}


def _adv(c, h):
    return (.42 if c == " " else _G[c][0] + .16) * h


def _tw(s, h):
    return sum(_adv(c, h) for c in s)


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke of a letter as a thin box standing on the wall."""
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


def _text(m, w, u, v, h, s, color, n0=.06, n1=.14):
    t = .17 * h
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in _G[ch][1]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += _adv(ch, h)
    return x


def _tint(c, f):
    r = min(255, max(0, int(int(c[1:3], 16) * f)))
    g = min(255, max(0, int(int(c[3:5], 16) * f)))
    b = min(255, max(0, int(int(c[5:7], 16) * f)))
    return "#%02x%02x%02x" % (r, g, b)


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return list(ring) if a > 0 else list(ring)[::-1]


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    zp = z1 + .75                                   # parapet top
    wc = P.get("wall_color") or WALL
    nc = P.get("accent") or NAME
    rc = P.get("roof_color") or ROOF
    N = len(ring)
    W = [Wall(ring[i], ring[(i + 1) % N], z0, zp) for i in range(N)]
    gv = [min(ground(*w.at(u, 0, .4)[:2]) for u in (0, w.L * .5, w.L)) - z0 for w in W]   # ground in local v

    # ============================================================ lod 2: flat block
    if lod == 2:
        m.prism("flat", ring, z0, zp, [], top_mat="flat", color=wc, top_color=rc)
        w = W[1]
        m.panel("flat", w, 52, zg - z0 + 5.5, 32, 7.9, .02, GLASS)
        m.panel("flat", w, 8, zg - z0 + 13.4, 114, 1.9, .03, WHITE)
        m.panel("flat", w, 52, zg - z0 + 13.4, 32, 1.9, .035, WHITE)
        return

    # ============================================================ lod 1: bands only
    if lod == 1:
        m.prism("concrete", ring, z0, zp, [], top_mat="flat", color=_tint(wc, 1.0), top_color=rc)
        w = W[1]
        g0 = gv[1]
        m.panel("concrete_panel", w, 0, g0, w.L, 4.35 - g0, .03, WHITE)
        m.panel("concrete", w, 0, zg - z0 + 4.35, w.L, 1.15, .04, DARK)
        m.panel("glass", w, 8, zg - z0 + 2.9, 42, 9.3, .05, MURAL)
        m.panel("glass", w, 52, zg - z0 + 4.75, 32, 8.5, .05, GLASS)
        m.panel("glass", w, 86, zg - z0 + 6.6, 35, 6.8, .05, MURAL)
        m.panel("plastic", w, 86, zg - z0 + 4.35, 35, 2.2, .06, BLACK)
        m.panel("plastic", w, 0, zg - z0 + 13.4, w.L, 1.9, .06, WHITE)
        w5 = W[5]
        m.panel("concrete", w5, 0, zg - z0 + .2, w5.L, 1.0, .05, AD[0])
        for at in (21.2, 37.6, 54.5, 71.8, 88.2):
            m.panel("plastic", w5, at - 1.2, zg - z0, 2.4, 2.9, .04, "#26282b")
        return

    # ============================================================ lod 0
    m.prism("concrete", ring, z0, zp, [], top_mat="flat", color=_tint(wc, r.uniform(.97, 1.03)), top_color=rc)

    # ---- parapet cap stones all round
    for i, w in enumerate(W):
        m.block("concrete", w, -.03, w.H - .12, w.L + .06, .12, -.34, .07, _tint(wc, 1.06))

    # ==================================================== edge 1: the main facade
    w = W[1]
    L = w.L
    g0 = gv[1]
    F = zg - z0                                     # facade levels in local v
    ZF = lambda h: F + h                            # height above ground -> local v

    # ground floor: white at both ends, dark block in the middle
    m.panel("concrete_panel", w, 0, g0, 50.5, ZF(4.30) - g0, .03, _tint(WHITE, r.uniform(.98, 1.02)))
    m.panel("concrete", w, 50.5, g0, 35.5, ZF(13.4) - g0, .04, _tint(DARK, r.uniform(.95, 1.05)))
    m.panel("concrete_panel", w, 86.0, g0, L - 86.0, ZF(4.35) - g0, .03, _tint(WHITE, r.uniform(.98, 1.02)))
    for u in np.arange(4.0, 49.0, 5.2):
        m.panel("concrete", w, u, g0 + .1, .07, ZF(4.2) - g0 - .1, .045, _tint(WALL_D, .92))

    # ---- ground-floor bays: gates 5 and 1, VIP lobby, turnstiles
    def bay(u0, u1, glass=GLASS_D, door=True, slats=0):
        m.panel("concrete", w, u0 - .18, g0, .18, ZF(3.9) - g0, .06, DARK)
        m.panel("concrete", w, u1, g0, .18, ZF(3.9) - g0, .06, DARK)
        m.panel("concrete", w, u0 - .18, ZF(3.9) - g0, u1 - u0 + .36, .30, .06, DARK)
        m.panel("glass", w, u0, g0 + .05, u1 - u0, ZF(3.9) - g0 - .35, .05, glass)
        if slats:
            for k in range(slats):
                m.panel("metal", w, u0 + .1, g0 + .3 + k * (ZF(3.6) - g0) / slats, u1 - u0 - .2, .10, .07, STEEL)
        if door:
            uc = (u0 + u1) / 2
            m.panel("metal", w, uc - .03, g0 + .05, .06, ZF(2.2), .07, STEEL)

    bay(10.0, 14.6)
    bay(22.0, 26.6)
    bay(34.0, 38.6)
    # gate numbers on the piers
    for uc, s in ((9.1, "5"), (27.5, "1")):
        m.panel("plastic", w, uc - .28, ZF(2.75), .56, .72, .05, "#d8b62a")
        _text(m, w, uc - .17, ZF(2.86), .5, s, "#23211c", n0=.09, n1=.13)
    # VIP entrance: glazed lobby across the dark block's ground floor
    m.panel("glass", w, 52.0, g0 + .05, 32.0, ZF(3.7) - g0 - .05, .06, GLASS_D)
    for u in (56.0, 60.0, 64.0, 68.0, 72.0, 76.0, 80.0):
        m.panel("metal", w, u, g0 + .05, .07, ZF(3.7), .07, STEEL)
    _text(m, w, 66.3, ZF(2.5), .6, "VIP", "#e8e6de", n0=.09, n1=.13)
    # turnstile grilles on the south-east white ground floor
    bay(88.0, 103.0, glass="#3a4149", slats=7)
    bay(104.0, 118.0, glass="#3a4149", slats=7)
    # sponsor board strip on rails at ground level, in front of the gates
    m.panel("plastic", w, 6.0, ZF(1.15), 44.0, 1.5, .09, WHITE)
    k = 0
    for u in np.arange(6.6, 44.0, 4.6):
        m.panel("plastic", w, u, ZF(1.35), 4.2, 1.1, .10, AD[k % len(AD)])
        k += 1

    # ---- upper facade: mural A (NW), curtain wall (centre), mural B (SE)
    # mural A: faded team photos from just above the boards to the header
    m.panel("glass", w, 6.0, ZF(2.9), 44.0, 9.3, .05, _tint(MURAL, r.uniform(.97, 1.03)))
    for (u0, v0, wd, hh, c) in ((7.5, 3.3, 7, 6.0, MURAL_D), (16, 3.6, 6, 5.6, MURAL_L), (23.5, 3.2, 8, 6.2, MURAL_D),
                                (33, 3.5, 6.5, 5.8, MURAL_L), (41, 3.3, 5.5, 6.0, MURAL_D),
                                (10, 9.6, 9, 2.2, MURAL_L), (26, 9.6, 10, 2.2, MURAL_D), (38, 9.6, 8, 2.2, MURAL_L)):
        m.panel("glass", w, u0, ZF(v0), wd, hh, .065, c)
    m.panel("plastic", w, 4.0, ZF(12.2), 46.5, 1.2, .06, WHITE)
    _text(m, w, 8.0, ZF(12.4), .95, "STADIUM GEORGI ASPARUHOV", "#26282b", n0=.09, n1=.13)

    # curtain wall: 6 bays x 4 rows of blue glass over royal-blue spandrels
    cu0, cu1 = 52.0, 84.0
    nb = 6
    bw = (cu1 - cu0) / nb
    rows = ((4.75, 6.55), (7.05, 8.85), (9.35, 11.15), (11.65, 13.25))
    for k in range(nb):
        u0 = cu0 + k * bw
        for (v0, v1) in rows:
            m.panel("glass", w, u0 + .25, ZF(v0), bw - .5, v1 - v0, .07, _tint(GLASS, r.uniform(.9, 1.12)))
            m.panel("glass", w, u0 + .25, ZF((v0 + v1) / 2 - .04), bw - .5, .08, .08, DARK)
        m.panel("concrete", w, u0 - .12, ZF(4.5), .24, 8.9, .08, DARK)
    for v in (6.55, 8.85, 11.15):                  # blue spandrel bands between rows
        m.panel("concrete", w, cu0, ZF(v), cu1 - cu0, .5, .075, SPAND)

    # mural B: the single big portrait over the black Vivacom band
    m.panel("glass", w, 86, ZF(6.55), 35, 6.85, .05, _tint(MURAL, r.uniform(.97, 1.03)))
    m.panel("glass", w, 88.5, ZF(6.9), 6.0, 6.1, .065, _tint(MURAL, .96))
    m.panel("glass", w, 95.5, ZF(6.9), 9.5, 6.1, .065, _tint(MURAL_D, 1.08))
    m.panel("glass", w, 106.0, ZF(7.3), 13.0, 5.3, .065, _tint(MURAL_L, .97))
    m.panel("glass", w, 92, ZF(11.5), 17, 1.6, .065, _tint(MURAL_L, 1.02))
    m.panel("plastic", w, 86, ZF(4.35), 35, 2.2, .06, BLACK)
    for ub in (88.2, 118.8):                      # ball icons at the band ends
        m.tube("plastic", [w.at(ub, ZF(5.45), .10), w.at(ub, ZF(5.45), .17)], .8, 10, WHITE)
    tw = _tw("ВИВАКОМ", 1.5)
    _text(m, w, 103.5 - tw / 2, ZF(5.0), 1.5, "ВИВАКОМ", ORANGE, n0=.09, n1=.14)
    tw = _tw("WE ARE FOOTBALL", .48)
    _text(m, w, 103.5 - tw / 2, ZF(4.42), .48, "WE ARE FOOTBALL", "#d8d5cd", n0=.09, n1=.13)

    # white parapet name band + the big blue name
    m.panel("plastic", w, 0, ZF(13.4), L, w.H - ZF(13.4) - .12, .06, WHITE)
    nm = "СТАДИОН ГЕОРГИ АСПАРУХОВ"
    tw = _tw(nm, 1.15)
    _text(m, w, min(L - tw - 3, max(2.0, 103.5 - tw / 2)), ZF(13.85), 1.15, nm, nc, n0=.09, n1=.15)

    # small floodlights on the parapet
    for u in (10, 30, 50, 70, 90, 110):
        p = w.at(u, w.H - .1)
        m.tube("metal", [p, [p[0], p[1], p[2] + 1.1]], .05, 5, STEEL)
        q = w.at(u, w.H + .95, -.25)
        m.box("metal_dark", (q[0], q[1], q[2]), (.95, .5, .3), w.angle, "#33363a")

    # ==================================================== edge 5: the field side
    w5 = W[5]
    L5 = w5.L
    g5 = gv[5]
    # advertising boards along the base
    k = 0
    u = 0.0
    while u < L5 - 3:
        wd = min(8.6, L5 - u)
        m.panel("plastic", w5, u + .1, g5 + .05, wd - .2, 1.05, .06, AD[k % len(AD)])
        u += wd
        k += 1
    # floor joint lines
    for v in (4.35, 7.4, 10.4, 13.4):
        m.panel("concrete", w5, 0, ZF(v), L5, .12, .03, _tint(WALL_D, .9))
    # vomitory portals at the mapped entrances
    for at in (21.2, 37.6, 54.5, 71.8, 88.2):
        m.panel("concrete", w5, at - 1.5, g5, .3, ZF(3.3) - g5, .05, _tint(WALL_D, .95))
        m.panel("concrete", w5, at + 1.2, g5, .3, ZF(3.3) - g5, .05, _tint(WALL_D, .95))
        m.panel("concrete", w5, at - 1.5, ZF(3.3), 3.0, .35, .05, _tint(WALL_D, .95))
        m.panel("plastic", w5, at - 1.2, g5 + .02, 2.4, ZF(3.3) - g5 - .35, .04, "#26282b")

    # ==================================================== edge 0: NW cap, video screen
    w0 = W[0]
    sc_u = w0.L / 2
    m.block("metal_dark", w0, sc_u - 7.0, ZF(7.3), 14.0, 7.2, .08, .55, "#26282c")
    m.panel("glass", w0, sc_u - 6.7, ZF(7.6), 13.4, 6.6, .56, SCREEN)
    m.panel("glass", w0, sc_u - 6.7, ZF(7.6), 13.4, .5, .57, "#1d3f61")
    for at in (9.7, 19.4):                          # mapped side doors
        m.panel("plastic", w0, at - .9, g0 + .02, 1.8, 2.3, .05, "#2e3136")
        m.block("concrete", w0, at - 1.2, ZF(2.5), 2.4, .12, .05, .7, _tint(wc, 1.05))

    # ==================================================== the other caps: plain
    for i in (2, 3, 4, 6):
        wi = W[i]
        m.panel("concrete", wi, 0, gv[i], wi.L, .45, .04, _tint(WALL_D, .92))
    w3 = W[3]
    m.panel("plastic", w3, 7.5 - .9, gv[3] + .02, 1.8, 2.3, .05, "#2e3136")
    m.block("concrete", w3, 7.5 - 1.2, ZF(2.5), 2.4, .12, .05, .7, _tint(wc, 1.05))

    # ==================================================== roof
    m.polygon("flat", ring, z1, [], color=_tint(rc, .96))
    # stair / lift bulkhead over the middle of the stand
    ang = W[1].angle
    cx, cy = w.at(L * .52, 0)[:2]
    nx, ny = w.at(L * .52, 0, -6)[:2]
    m.box("concrete", (nx, ny, z1 + 1.1), (7.0, 4.0, 2.2), ang, _tint(wc, 1.02))
    m.box("concrete", (nx, ny, z1 + 2.28), (7.3, 4.3, .16), ang, _tint(wc, 1.08))
    # roof lights over the corridor
    for k in range(3):
        px, py = w.at(30 + k * 30, 0, -8)[:2]
        m.box("glass", (px, py, z1 + .06), (10.0, 1.7, .12), ang, "#9fb2bd")
    # vents and AC units
    for (u, n, s) in ((14, -5, (1.2, 1.2, .8)), (40, -12, (1.0, 1.0, .7)), (95, -6, (1.4, 1.0, .9)), (118, -14, (1.0, 1.4, .8))):
        px, py = w.at(u, 0, n)[:2]
        m.box("metal", (px, py, z1 + s[2] / 2 + .02), s, ang, STEEL)
    # maintenance walkway and a second AC row so the roof is not an empty slab
    px, py = w.at(L * .5, 0, -11)[:2]
    m.box("concrete", (px, py, z1 + .04), (L - 12, 1.5, .08), ang, _tint(rc, 1.08))
    for u in (22, 48, 74, 100):
        px, py = w.at(u, 0, -17)[:2]
        m.box("metal", (px, py, z1 + .48), (1.6, 1.1, .92), ang, STEEL)
    for k in range(4):
        px, py = w.at(20 + k * 28, 0, -16)[:2]
        m.tube("metal", [[px, py, z1], [px, py, z1 + 1.6]], .06, 5, STEEL)