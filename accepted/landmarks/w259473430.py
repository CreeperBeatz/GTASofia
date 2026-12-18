# -*- coding: utf-8 -*-
"""Landmark: църква "Света Богородица" (Holy Mother of God Church), cell c35_20.
Mapped outline is an L: the square tower block (10.9 x 16.6 m) on the west and the
nave (17.5 x 9.5 m) to the east. What the real church shows (cityphotos/w259473430_1,
taken from the south):

  * rough taupe render over the whole church, white trim everywhere: the tower rises
    in stages - main block to the first big white cornice, a square stage with one
    tall arched window per face, second cornice, then an octagonal belfry stage with
    arched louvre openings on all eight faces, a white cornice ring and a tall dark
    grey ribbed eight-gore dome with neck, ball and cross;
  * the tower south face carries two tiers of arched windows with wide white
    surrounds and a small white cross relief between them; below, the round-arched
    entrance portal with a white archivolt band carrying the curved inscription
    "СВ. БОГОРОДИЦА" and a dark grilled door;
  * the nave has a low gable roof (east-west ridge) with a white eaves cornice, big
    arched windows on the south face, a brick chimney with a little cross near the
    east end, and a small arched window on the east face;
  * a low white-plastered annex with an east-west gable roof joins the tower on the
    west;
  * everything stands on a raised stone terrace with a coping, a brown metal railing
    and a five-step stair at the portal.

Only the church and its terrace are modelled. The inscription uses the real name;
no invented logos.

Params: wall_color, trim, dome_color."""
import math
import numpy as np
from ks import Wall, ground
from arch.public import arch_win

# ------------------------------------------------------------------ colours (muted)
WALLC = "#a5948c"         # rough pinkish taupe render
WALL_D = "#928279"        # render in shade
TRIM = "#efece2"          # white surrounds, cornices, copings
DOME = "#4a4f54"          # dark grey dome
DOME_RIB = "#5c6267"      # dome ribs
ROOF = "#565b60"          # nave and annex roofs
DOOR = "#3b3128"          # dark brown door leaf
GLASSC = "#3d444b"        # dark window glass
LOUVER = "#26221e"        # belfry louvres
STONE = "#9b8d7e"         # terrace rubble stone
COPING = "#c9c2b4"        # terrace coping stones
RAIL = "#6a5340"          # brown metal railing
INSCR = "#7a3f32"         # inscription lettering on the portal band
METAL_D = "#33363a"

# ------------------------------------------------------------------ layout (m)
TX0, TX1 = 5220.80, 5231.66          # tower block
TY0, TY1 = 2569.29, 2585.84
NX0, NX1 = 5231.61, 5249.20          # nave (west wall tucked 5 cm into the tower)
NY0, NY1 = 2572.76, 2582.30
AX0, AX1 = 5215.60, 5220.85          # west annex
AY0, AY1 = 2572.90, 2582.20
EX0, EX1 = 5218.30, 5251.80          # stone terrace
EY0, EY1 = 2566.60, 2588.40
PCX = 5226.23                        # portal centre (tower south face)

T = 0.85                             # terrace top above ground
L_MAIN, L_STG0, L_STG1 = 7.90, 8.45, 11.35    # main block / square stage
L_BEL0, L_BEL1 = 11.75, 14.55                  # octagonal belfry stage
L_DOME0 = 14.95                        # belfry cornice top = dome base
R_BEL, R_DOME = 3.90, 3.85             # belfry / dome circumradius
DOME_H = 2.78                         # dome height above its base
L_NAV_E, L_NAV_R = 6.35, 9.15        # nave eaves / ridge
L_ANX_E, L_ANX_R = 4.15, 5.75        # annex eaves / ridge

# ------------------------------------------------------------------ stroke font
# unit box: x 0..0.64, y 0..1 (baseline 0); each stroke (x0, y0, x1, y1)
_G = {
    "С": (.64, [(.60, .88, .32, 1.), (.32, 1., .06, .84), (.06, .84, 0, .5), (0, .5, .06, .16), (.06, .16, .32, 0), (.32, 0, .60, .12)]),
    "В": (.62, [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .60, .86), (.60, .86, .60, .64), (.60, .64, .42, .52), (.42, .52, 0, .52),
                (.42, .52, .62, .38), (.62, .38, .62, .14), (.62, .14, .42, 0), (.42, 0, 0, 0)]),
    "Е": (.58, [(0, 0, 0, 1), (0, 1, .54, 1), (0, .5, .46, .5), (0, 0, .54, 0)]),
    "Т": (.60, [(0, 1, .60, 1), (.30, 1, .30, 0)]),
    "А": (.64, [(0, 0, .30, 1), (.30, 1, .64, 0), (.15, .40, .49, .40)]),
    "Б": (.62, [(0, 0, 0, 1), (0, 1, .44, 1), (.44, 1, .58, .88), (.58, .88, .58, .70), (.58, .70, .44, .58),
                (.44, .58, 0, .58), (.44, .58, .60, .44), (.60, .44, .60, .14), (.60, .14, .44, 0), (.44, 0, 0, 0)]),
    "О": (.66, [(0, .30, .32, 0), (.32, 0, .66, .30), (.66, .30, .66, .70), (.66, .70, .32, 1), (.32, 1, 0, .70), (0, .70, 0, .30)]),
    "Г": (.56, [(0, 0, 0, 1), (0, 1, .56, 1)]),
    "Р": (.62, [(0, 0, 0, 1), (0, 1, .44, 1), (.44, 1, .62, .82), (.62, .82, .62, .60), (.62, .60, .44, .46), (.44, .46, 0, .46)]),
    "Д": (.68, [(.14, .10, .54, .10), (.14, .10, .24, 1.), (.54, .10, .44, 1.), (.24, 1, .44, 1), (.02, .10, .66, .10), (.10, .10, .10, -.14), (.58, .10, .58, -.14)]),
    "И": (.64, [(0, 0, 0, 1), (.64, 0, .64, 1), (0, 1, .64, 0)]),
    "Ц": (.68, [(0, 0, 0, 1), (0, 1, .52, 1), (.52, 1, .52, 0), (.52, 0, .68, -.18)]),
    ".": (.30, [(.08, .02, .20, .02), (.20, .02, .20, .14), (.20, .14, .08, .14), (.08, .14, .08, .02)]),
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


def _arctext(m, w, cu, cv, R, h, s, color, n0=.10, n1=.16):
    """Letters standing on an arc, reading left to right over the top of the circle."""
    t = .17 * h
    th = math.radians(90.0) + _tw(s, h) / (2 * R)          # start left of top
    for ch in s:
        a = _adv(ch, h) / R
        thc = th - a / 2                                    # character centre angle
        px, py = cu + R * math.cos(thc), cv + R * math.sin(thc)
        ph = thc - math.pi / 2                              # glyph tilt
        ca, sa = math.cos(ph), math.sin(ph)
        for x0, y0, x1, y1 in (_G[ch][1] if ch != " " else ()):
            _seg(m, w,
                 px + (x0 * h) * ca - (y0 * h) * sa, py + (x0 * h) * sa + (y0 * h) * ca,
                 px + (x1 * h) * ca - (y1 * h) * sa, py + (x1 * h) * sa + (y1 * h) * ca,
                 t, n0, n1, color)
        th -= a


def _tint(c, f):
    r = min(255, max(0, int(int(c[1:3], 16) * f)))
    g = min(255, max(0, int(int(c[3:5], 16) * f)))
    b = min(255, max(0, int(int(c[5:7], 16) * f)))
    return "#%02x%02x%02x" % (r, g, b)


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return list(ring) if a > 0 else list(ring)[::-1]


def _octo(cx, cy, R):
    return [(cx + R * math.cos(math.radians(45 * k)), cy + R * math.sin(math.radians(45 * k))) for k in range(8)]


def _arch_fan(m, w, cu, cv, R, n, color):
    """Semicircular head of an arch opening (7 chords), standing at n out."""
    aa = np.linspace(0, math.pi, 7)
    tri = []
    for i in range(6):
        tri += [w.at(cu, cv, n),
                w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), n),
                w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), n)]
    m.tri("plastic", np.array(tri), None, color)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg = b.z0, b.zg
    wc = P.get("wall_color") or WALLC
    tc = P.get("trim") or TRIM
    dc = P.get("dome_color") or DOME
    Z = lambda h: zg + h                             # height above ground -> world z
    tz = zg + T                                      # terrace top
    wt = _tint(wc, 1.0)

    # ============================================================ lod 2: flat massing
    if lod == 2:
        m.prism("flat", ring, z0, Z(L_MAIN), [], top_mat="flat", color="#8d8177", top_color="#8d8177")
        return

    # ============================================================ lod 1: massing only
    if lod == 1:
        m.prism("plaster", [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], z0, Z(L_MAIN), [], top_mat="flat", color=wt, top_color=wt)
        m.prism("plaster", [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], Z(L_STG0), Z(L_STG1), [], top_mat="flat", color=wt, top_color=wt)
        m.prism("plaster", _octo(5226.23, 2577.56, R_BEL), Z(L_BEL0), Z(L_BEL1), [], top_mat="flat", color=wt, top_color=wt)
        m.revolve("plaster", [(R_DOME, 0), (3.3, 1.05), (2.55, 1.75), (1.55, 2.35), (.62, 2.70), (0.0, DOME_H)], [5226.23, 2577.56, Z(L_DOME0)], 8, dc, smooth=False)
        m.prism("plaster", [(NX0, NY0), (NX1, NY0), (NX1, NY1), (NX0, NY1)], z0, Z(L_NAV_E), [], top_mat="flat", color=wt, top_color=wt)
        m.prism("plaster", [(AX0, AY0), (AX1, AY0), (AX1, AY1), (AX0, AY1)], z0, Z(L_ANX_E), [], top_mat="flat", color=wt, top_color=wt)
        m.prism("flat", [(EX0, EY0), (EX1, EY0), (EX1, EY1), (EX0, EY1)], z0, tz, [], top_mat="flat", color=STONE, top_color=COPING)
        # nave and annex gable roofs
        ym = (NY0 + NY1) / 2
        m.quad("plaster", [NX0 - .16, NY0 - .30, Z(L_NAV_E)], [NX1 + .16, NY0 - .30, Z(L_NAV_E)],
               [NX1 + .16, ym, Z(L_NAV_R)], [NX0 - .16, ym, Z(L_NAV_R)], ROOF)
        m.quad("plaster", [NX0 - .16, ym, Z(L_NAV_R)], [NX1 + .16, ym, Z(L_NAV_R)],
               [NX1 + .16, NY1 + .30, Z(L_NAV_E)], [NX0 - .16, NY1 + .30, Z(L_NAV_E)], ROOF)
        m.tri("plaster", np.array([[NX1, NY0, Z(L_NAV_E)], [NX1, NY1, Z(L_NAV_E)], [NX1, ym, Z(L_NAV_R)]]), None, wt)
        ym = (AY0 + AY1) / 2
        m.quad("plaster", [AX0 - .10, AY0 - .30, Z(L_ANX_E)], [AX1 + .02, AY0 - .30, Z(L_ANX_E)],
               [AX1 + .02, ym, Z(L_ANX_R)], [AX0 - .10, ym, Z(L_ANX_R)], ROOF)
        m.quad("plaster", [AX0 - .10, ym, Z(L_ANX_R)], [AX1 + .02, ym, Z(L_ANX_R)],
               [AX1 + .02, AY1 + .30, Z(L_ANX_E)], [AX0 - .10, AY1 + .30, Z(L_ANX_E)], ROOF)
        m.tri("plaster", np.array([[AX0, AY1 + .28, Z(L_ANX_E)], [AX0, AY0 - .28, Z(L_ANX_E)], [AX0, ym, Z(L_ANX_R)]]), None, wt)
        m.tube("metal_dark", [[5226.23, 2577.56, Z(L_DOME0 + DOME_H)], [5226.23, 2577.56, Z(L_DOME0 + DOME_H + 1.5)]], .05, 5, METAL_D)
        return

    # ============================================================ lod 0
    # ---- stone terrace, coping and stair
    m.prism("stone", [(EX0, EY0), (EX1, EY0), (EX1, EY1), (EX0, EY1)], z0, tz - .16, [], top_mat="stone", color=_tint(STONE, r.uniform(.97, 1.03)), top_color=STONE)
    for (p, q) in (((EX0, EY0), (EX1, EY0)), ((EX1, EY0), (EX1, EY1)), ((EX1, EY1), (EX0, EY1)), ((EX0, EY1), (EX0, EY0))):
        w = Wall(p, q, z0, tz)
        m.block("stone", w, -.04, w.H - .16, w.L + .08, .16, -.05, .10, _tint(COPING, r.uniform(.98, 1.02)))
    for i in range(5):                                       # five-step stair at the portal
        m.box("stone", (PCX, EY0 - .18 - i * .32, tz - .09 - i * .17), (3.0, .34, .18), 0, _tint(COPING, 1.0 - i * .02))
    # brown metal railing along the south terrace edge, gap at the stair
    for x0, x1 in ((EX0 + .5, PCX - 1.7), (PCX + 1.7, EX1 - .5)):
        m.tube("metal", [[x0, EY0 + .18, tz + 1.02], [x1, EY0 + .18, tz + 1.02]], .035, 6, RAIL)
        m.tube("metal", [[x0, EY0 + .18, tz + .55], [x1, EY0 + .18, tz + .55]], .022, 6, RAIL)
        n = max(2, int((x1 - x0) / .85))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            m.tube("metal", [[x, EY0 + .18, tz], [x, EY0 + .18, tz + 1.02]], .026, 6, RAIL)

    # ---- tower, square stage, octagonal belfry
    m.prism("plaster", [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], z0, Z(L_MAIN), [], top_mat="plaster",
            color=_tint(wc, r.uniform(.98, 1.02)), top_color=wt)
    m.prism("plaster", [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], Z(L_STG0), Z(L_STG1), [], top_mat="plaster",
            color=_tint(wc, r.uniform(.98, 1.02)), top_color=wt)
    octB = _octo(5226.23, 2577.56, R_BEL)
    m.prism("plaster", octB, Z(L_BEL0), Z(L_BEL1), [], top_mat="plaster",
            color=_tint(wc, r.uniform(.98, 1.02)), top_color=wt)
    # white cornices: first (big), second, and the octagonal ring under the dome
    for lv, hh, pr in ((L_MAIN, .55, .42), (L_STG1, .40, .36)):
        for (p, q) in (((TX0, TY0), (TX1, TY0)), ((TX1, TY0), (TX1, TY1)), ((TX1, TY1), (TX0, TY1)), ((TX0, TY1), (TX0, TY0))):
            w = Wall(p, q, z0, Z(lv + hh))
            m.block("plaster", w, -.10, w.H - hh, w.L + .20, hh, 0, pr, _tint(tc, r.uniform(.98, 1.02)))
    m.prism("plaster", _octo(5226.23, 2577.56, R_BEL + .28), Z(L_BEL1), Z(L_DOME0), [], top_mat="plaster", color=_tint(tc, 1.0), top_color=_tint(tc, 1.0))
    # ---- dome: eight gores with ribs, neck, ball and cross
    dz = Z(L_DOME0)
    m.revolve("plaster", [(R_DOME, 0), (R_DOME - .15, .5), (3.30, 1.1), (2.55, 1.8), (1.55, 2.4), (.60, 2.72), (0.0, DOME_H)], [5226.23, 2577.56, dz], 8, dc, smooth=False)
    for k in range(8):
        a = math.radians(45 * k)
        m.tube("plaster", [[5226.23 + R_DOME * math.cos(a), 2577.56 + R_DOME * math.sin(a), dz + .02],
                           [5226.23 + 2.55 * math.cos(a), 2577.56 + 2.55 * math.sin(a), dz + 1.8],
                           [5226.23 + .60 * math.cos(a), 2577.56 + .60 * math.sin(a), dz + 2.72],
                           [5226.23, 2577.56, dz + DOME_H + .02]], .07, 5, DOME_RIB)
    m.revolve("plaster", [(0.55, 0), (0.5, .3), (0.0, .34)], [5226.23, 2577.56, dz + DOME_H - .06], 8, dc, smooth=False)
    m.revolve("plaster", [(0.0, 0), (.20, .12), (.22, .26), (.10, .38), (0.0, .42)], [5226.23, 2577.56, dz + DOME_H + .26], 8, tc)
    cz = dz + DOME_H + .62
    m.tube("metal_dark", [[5226.23, 2577.56, cz], [5226.23, 2577.56, cz + 1.45]], .045, 6, METAL_D)
    m.tube("metal_dark", [[5226.23 - .34, 2577.56, cz + .95], [5226.23 + .34, 2577.56, cz + .95]], .035, 6, METAL_D)

    # ---- nave and annex volumes (the walls the facade details sit on)
    m.prism("plaster", [(NX0, NY0), (NX1, NY0), (NX1, NY1), (NX0, NY1)], z0, Z(L_NAV_E), [], top_mat="plaster",
            color=_tint(wc, r.uniform(.98, 1.02)), top_color=wt)
    m.prism("plaster", [(AX0, AY0), (AX1, AY0), (AX1, AY1), (AX0, AY1)], z0, Z(L_ANX_E), [], top_mat="plaster",
            color=_tint(wc, r.uniform(.98, 1.02)), top_color=wt)
    # ---- walls used for facade details
    wTs = Wall((TX0, TY0), (TX1, TY0), z0, Z(L_MAIN))       # tower south
    wNs = Wall((NX0, NY0), (NX1, NY0), z0, Z(L_NAV_E))      # nave south
    wNe = Wall((NX1, NY0), (NX1, NY1), z0, Z(L_NAV_E))      # nave east
    wNn = Wall((NX1, NY1), (NX0, NY1), z0, Z(L_NAV_E))      # nave north
    wAs = Wall((AX0, AY0), (AX1, AY0), z0, Z(L_ANX_E))      # annex south
    # ---- entrance portal: recessed dark door, white archivolt, curved inscription
    cu = PCX - TX0
    R0 = 1.15
    m.panel("plastic", wTs, cu - R0, Z(T) - z0, 2 * R0, Z(2.2) - Z(T), .03, DOOR)
    _arch_fan(m, wTs, cu, Z(2.2) - z0, R0, .03, DOOR)
    for k in range(5):                                      # grilled door leaf
        m.panel("metal", wTs, cu - .8 + k * .4, Z(T) - z0, .05, Z(2.2) - Z(T), .055, METAL_D)
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("plaster",
               wTs.at(cu + R0 * math.cos(ab[i]), Z(2.2) - z0, .04),
               wTs.at(cu + (R0 + .30) * math.cos(ab[i]), Z(2.2) - z0, .04),
               wTs.at(cu + (R0 + .30) * math.cos(ab[i + 1]), Z(2.2) - z0, .04),
               wTs.at(cu + R0 * math.cos(ab[i + 1]), Z(2.2) - z0, .04), tc)
    m.block("plaster", wTs, cu - R0 - .30, Z(T) - z0, .30, Z(2.2) - Z(T), .04, .10, tc)
    m.block("plaster", wTs, cu + R0, Z(T) - z0, .30, Z(2.2) - Z(T), .04, .10, tc)
    _arctext(m, wTs, cu, Z(2.2) - z0, R0 + .15, .24, "СВ. БОГОРОДИЦА", INSCR, n0=.12, n1=.17)

    # ---- tower south face: two tiers of arched windows + white cross relief
    arch_win(m, wTs, cu - .5, Z(3.6) - z0, 1.0, 1.6, 0, frame=tc, glass=GLASSC)
    arch_win(m, wTs, cu - .5, Z(6.0) - z0, 1.0, 1.6, 0, frame=tc, glass=GLASSC)
    for k in range(5):                                      # little white cross between
        m.block("plaster", wTs, cu - .06, Z(5.30) - z0 + (k * .12 if k < 3 else (k - 3) * .12 - .36), .12, .12, .04, .09, tc)
    m.block("plaster", wTs, cu - .30, Z(5.42) - z0, .60, .12, .04, .09, tc)
    # ---- nave south: narrow + two tall arched windows with glazing bars
    for (u, ww, wh) in ((1.5, .9, 2.0), (6.0, 2.5, 3.1), (12.2, 2.5, 3.1)):
        arch_win(m, wNs, u, Z(1.9) - z0, ww, wh, 0, frame=tc, glass=GLASSC)
        for k in range(1, int(ww / .65) + 1):
            m.panel("plaster", wNs, u + k * ww / (int(ww / .65) + 1) - .03, Z(1.9) - z0, .06, wh - ww / 2, .05, TRIM)
        m.panel("plaster", wNs, u, Z(1.9) - z0 + (wh - ww / 2) / 2, ww, .06, .05, TRIM)
    arch_win(m, wNe, 3.9, Z(2.0) - z0, 1.6, 2.4, 0, frame=tc, glass=GLASSC)
    for u in (4.5, 11.5):
        arch_win(m, wNn, u, Z(2.0) - z0, 1.6, 2.4, 0, frame=tc, glass=GLASSC)
    # ---- annex: arched window + small square window
    arch_win(m, wAs, 2.0, Z(1.5) - z0, 1.2, 1.8, 0, frame=tc, glass=GLASSC)
    m.block("plaster", wAs, 4.6, Z(1.8) - z0, .9, 1.1, .03, .09, tc)
    m.panel("plaster", wAs, 4.75, Z(1.95) - z0, .6, .8, .10, LOUVER)

    # ---- square stage above the first cornice: one tall arched window per face
    for (p, q) in (((TX0, TY0), (TX1, TY0)), ((TX1, TY0), (TX1, TY1)), ((TX1, TY1), (TX0, TY1)), ((TX0, TY1), (TX0, TY0))):
        w = Wall(p, q, z0, Z(L_STG1))
        arch_win(m, w, w.L / 2 - .55, Z(9.0) - z0, 1.1, 2.0, 0, frame=tc, glass=GLASSC)

    # ---- belfry: arched louvre openings on all eight faces of the octagon
    for k in range(8):
        w = Wall(octB[k], octB[(k + 1) % 8], Z(L_BEL0), Z(L_BEL1))
        arch_win(m, w, w.L / 2 - .65, .75, 1.3, 1.9, 0, frame=tc, glass=LOUVER)
        for j in range(3):
            m.panel("metal_dark", w, w.L / 2 - .55, .95 + j * .4, 1.1, .09, .04, METAL_D)

    # ---- nave roof: gable seated on the eaves cornice, ridge cap, chimney
    ym = (NY0 + NY1) / 2
    ze, zr = Z(L_NAV_E), Z(L_NAV_R)
    m.quad("plaster", [NX0 - .16, NY0 - .38, ze - .06], [NX1 + .16, NY0 - .38, ze - .06],
           [NX1 + .16, ym, zr], [NX0 - .16, ym, zr], ROOF)                       # south slope
    m.quad("plaster", [NX0 - .16, ym, zr], [NX1 + .16, ym, zr],
           [NX1 + .16, NY1 + .38, ze - .06], [NX0 - .16, NY1 + .38, ze - .06], ROOF)   # north slope
    m.tri("plaster", np.array([[NX1 + .03, NY0, ze], [NX1 + .03, NY1, ze], [NX1 + .03, ym, zr]]), None, wt)
    for (p, q) in (((NX0, NY0 - .05), (NX1, NY0 - .05)), ((NX1, NY1 + .05), (NX0, NY1 + .05))):
        w = Wall(p, q, z0, ze)
        m.block("plaster", w, 0, w.H - .34, w.L, .34, 0, .30, tc)
    m.box("plaster", ((NX0 + NX1) / 2, ym, zr - .02), (NX1 - NX0 + .2, .34, .14), 0, tc)
    m.box("plaster", (5246.8, ym, zr + .45), (.72, .56, 1.5), 0, _tint(wc, 1.02))
    m.box("plaster", (5246.8, ym, zr + 1.24), (.88, .72, .12), 0, tc)
    m.tube("metal_dark", [[5246.8, ym, zr + 1.3], [5246.8, ym, zr + 2.0]], .03, 5, METAL_D)
    m.tube("metal_dark", [[5246.8 - .2, ym, zr + 1.75], [5246.8 + .2, ym, zr + 1.75]], .025, 5, METAL_D)

    # ---- annex roof: gable, white bargeboards on the west rake
    ym = (AY0 + AY1) / 2
    ze, zr = Z(L_ANX_E), Z(L_ANX_R)
    m.quad("plaster", [AX0 - .10, AY0 - .30, ze - .05], [AX1 + .02, AY0 - .30, ze - .05],
           [AX1 + .02, ym, zr], [AX0 - .10, ym, zr], ROOF)                      # south slope
    m.quad("plaster", [AX0 - .10, ym, zr], [AX1 + .02, ym, zr],
           [AX1 + .02, AY1 + .30, ze - .05], [AX0 - .10, AY1 + .30, ze - .05], ROOF)  # north slope
    m.tri("plaster", np.array([[AX0 - .03, AY1 + .28, ze - .04], [AX0 - .03, AY0 - .28, ze - .04], [AX0 - .03, ym, zr]]), None, wt)
    x = AX0 - .12
    m.quad("plaster", [x, AY0 - .30, ze - .05], [x, ym, zr], [x, ym, zr - .22], [x, AY0 - .30, ze - .29], tc)
    m.quad("plaster", [x, ym, zr], [x, AY1 + .30, ze - .05], [x, AY1 + .30, ze - .29], [x, ym, zr - .22], tc)
    # ---- plain west tower wall gets the mapped side door
    wTw = Wall((TX0, TY1), (TX0, TY0), z0, Z(L_MAIN))
    m.panel("plastic", wTw, 8.2, Z(T) - z0, 1.6, 2.4, .03, DOOR)
    m.block("plaster", wTw, 8.0, Z(T) - z0, 2.0, .12, 0, .35, tc)