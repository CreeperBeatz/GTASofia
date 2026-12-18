# -*- coding: utf-8 -*-
"""Landmark: Institute of Mathematics and Informatics, BAS (6 levels, 21.9 m), cell c41_06.
Photo cityphotos/w119668703_1.jpg (and two zoom crops).

A 1970s research institute on a hexagonal plan, read from the photo as:
  * ground floor 4.6 m: dark slate-grey paint, white-framed windows with security
    bars, wall-mounted AC units below/beside them, two info plates near the door;
  * a light band (0.9 m) above the ground floor;
  * four upper storeys (3.7 m pitch): a ribbon of blue-green glass with a white
    mullion grid (~1.45 m bays), a grey spandrel band under each ribbon;
  * light corner pilasters (1.1 m) running the full height at every corner;
  * a white parapet fascia to 21.9 m with a thin metal coping;
  * on edge 5 (F->A) near the corner F: a full-height entrance volume protruding
    0.55 m, 10.6 m wide, with its own ribbon storeys, a recessed dark shopfront
    and a wide concrete stair with handrails leading to the doors;
  * a few AC units on the spandrels, blinds and darker panes for irregularity.
"""
import math
import numpy as np
from ks import Wall, Opening, rng
from parts.windows import window
from parts.clutter import ac_unit

# ------------------------------------------------------------------ colours (muted, sun-faded)
GF = "#5b6167"          # mid-grey slate ground floor (photo: not near-black)
WHITE = "#d4d7d8"       # band above the ground floor
PAR = "#ccd0d2"         # parapet fascia, a touch lighter
SPAN = "#82888d"        # grey spandrel band under each window row
FRAME = "#e3e1d9"       # white window frames
GLASSR = "#6f8a99"      # blue-green ribbon glass
GLASSD = "#465663"      # darker panes / ground-floor glass
GLASSL = "#7e99a8"      # lighter panes (sky reflection), toned down vs the sky
PIL = "#b4b8ba"         # light corner pilasters / entrance volume
PIL_S = "#a4a8aa"       # volume side cheeks
ROOF = "#74777a"
COP = "#90969a"         # metal coping
CONC = "#a9a79f"        # stair concrete
BLIND = "#cfccc2"       # roller blinds behind the glass
RAIL = "#3a4046"        # dark handrail steel

# heights above the ground floor (metres)
GF_H = 4.6
WBAND = 0.9
FL_H = 3.7              # floor pitch of the four ribbon storeys
WIN_H = 2.5
NF = 4
TOP = GF_H + WBAND + NF * FL_H        # 20.3, parapet goes on to 21.9
MULL = 1.45                          # ribbon mullion spacing

# entrance volume on edge 5 (measured along F->A)
EV_U0, EV_U1 = 2.0, 12.6
EV_OUT = 0.75                        # protrusion from the facade plane


def build(b, m, lod, r, P):
    ring = [np.asarray(p, float) for p in b.ring]
    z0, zg = b.z0, b.zg
    ZG = zg - z0                     # v in Wall.at/panel/block counts from z0
    z1 = b.z1
    wall_color = P.get("wall_color", SPAN)

    # ---------------------------------------------------------------- far away: plain massing
    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=wall_color)
        return

    def ribbon(w, zb, u0, u1):
        """One storey of ribbon glass with a white grid; the wall w starts at the glass bottom."""
        g0 = 0.0                                   # v counts from the wall's own z0
        nb = max(2, round((u1 - u0) / MULL))
        sp = (u1 - u0) / nb
        wp, wq = round(w.p[0], 1), round(w.p[1], 1)
        for k in range(nb):                                     # panes, a few darker / lighter
            t = rng(b["id"], "pane", wp, wq, zb, k).random()
            c = GLASSD if t < .10 else GLASSL if t > .96 else GLASSR
            m.panel("glass", w, u0 + k * sp, g0, sp, WIN_H, -.06, c)
        if lod:
            return
        for k in range(nb):                                     # blinds half down on a few panes
            if rng(b["id"], "bl", wp, wq, zb, k).random() < .10:
                hh = .5 + 1.1 * rng(b["id"], "bh", wp, wq, zb, k).random()
                m.panel("fabric", w, u0 + k * sp + .05, g0 + WIN_H - hh - .08, sp - .10, hh, -.02, BLIND)
        for k in range(nb + 1):                                  # white mullions, proud of the wall
            u = u0 + k * sp
            m.panel("metal", w, u - .065, g0, .13, WIN_H, .03, FRAME)
        for v in (g0 - .05, g0 + WIN_H - .05):                   # head and sill frames
            m.panel("metal", w, u0, v, u1 - u0, .16, .03, FRAME)

    # ---------------------------------------------------------------- the six facades
    for i in range(6):
        p, q = ring[i], ring[(i + 1) % 6]
        L = float(np.linalg.norm(q - p))
        Wt = Wall(p, q, z0, zg + TOP)                            # reference wall for the pilaster blocks
        Wg = Wall(p, q, z0, zg + GF_H)                           # ground floor
        Wb = Wall(p, q, zg + GF_H, zg + GF_H + WBAND)            # light band
        Wp = Wall(p, q, zg + TOP, z1)                            # parapet fascia

        # ---- ground floor: windows with bars and AC units (or a dark slot far away)
        n = max(1, round(L / 4.0))
        s = L / n
        ww = min(2.1, s - 1.4)
        ops, wins = [], []
        for k in range(n):
            u = k * s + (s - ww) / 2
            c = u + ww / 2
            if i == 5 and EV_U0 - 1.2 < c < EV_U1 + 1.2:         # entrance volume zone
                continue
            ops.append(Opening(u, ZG + 1.15, ww, 2.35, .16))
            wins.append(u)
        if lod:
            m.wall("concrete", Wg, color=GF)
            for u in wins:
                m.panel("glass", Wg, u, ZG + 1.15, ww, 2.35, .02, GLASSD)
        else:
            m.wall("concrete", Wg, ops, color=GF)
            for u in wins:
                window(m, Wg, u, ZG + 1.15, ww, 2.35, 0, "white",
                       rng(b["id"], "gw", i, round(u, 1)), sill=r.random() < .5, blind=False)
                for k in range(1, 5):                            # security bars in front of the glass
                    m.panel("metal_dark", Wg, u + ww * k / 5 - .02, ZG + 1.2, .04, 2.25, -.03, "#2b3136")
                if r.random() < .55:
                    ac_unit(m, Wg, u + ww + .12, ZG + 1.35, rng(b["id"], "ac", i, round(u, 1)), 0)

        # ---- light band, ribbon storeys, parapet
        m.wall("stone", Wb, color=WHITE)
        for f in range(NF):
            zb = GF_H + WBAND + f * FL_H
            Wf = Wall(p, q, zg + zb, zg + zb + FL_H)
            m.wall("concrete", Wf, [Opening(0.6, 0.0, L - 1.2, WIN_H, .14)], color=wall_color)
            ribbon(Wf, zb, 0.6, L - 0.6)
            if not lod and f < 2 and r.random() < .30:           # an AC unit on a spandrel now and then
                ac_unit(m, Wf, 1.0 + (L - 3.0) * rng(b["id"], "acs", i, f).random(), 2.62,
                        rng(b["id"], "ac2", i, f), 0)
        m.wall("stone", Wp, color=PAR)
        m.panel("metal", Wp, 0, z1 - zg - TOP - .28, L, .28, .05, COP)

        # ---- light pilasters at both ends of this edge (full height)
        for u0 in (0.0, L - 1.1):
            if lod:
                m.panel("concrete", Wt, u0, 0, 1.1, ZG + TOP, .04, PIL)
            else:
                m.block("concrete", Wt, u0, 0, 1.1, ZG + TOP, -.02, .07, PIL)

    m.polygon("roof_bitumen", ring, z1, color=ROOF)

    # ---------------------------------------------------------------- entrance volume, edge 5
    p, q = ring[5], ring[0]
    d = (q - p) / np.linalg.norm(q - p)
    n5 = np.asarray([d[1], -d[0]])
    pf = p + d * EV_U0 + n5 * EV_OUT
    qf = p + d * EV_U1 + n5 * EV_OUT
    WL = Wall(p + d * EV_U0, pf, z0, zg + TOP)                   # left cheek (faces the corner F)
    WR = Wall(qf, p + d * EV_U1, z0, zg + TOP)                   # right cheek
    Wv = Wall(pf, qf, z0, zg + TOP)
    Wvp = Wall(pf, qf, zg + TOP, z1)
    EVL = EV_U1 - EV_U0
    m.wall("concrete", WL, color=PIL_S)
    m.wall("concrete", WR, color=PIL_S)
    m.wall("stone", Wvp, color=PAR)
    m.panel("metal", Wvp, 0, z1 - zg - TOP - .28, EVL, .28, .05, COP)
    if lod:
        m.wall("concrete", Wv, color=PIL)
        m.panel("glass", Wv, 1.6, ZG + 0.05, EVL - 3.2, 3.35, .02, GLASSD)
    else:
        m.wall("concrete", Wv, [Opening(1.6, ZG + 0.05, EVL - 3.2, 3.35, .5)], color=PIL)
        # dark ground floor: sides and header around the recessed shopfront
        m.panel("concrete", Wv, 0, ZG, 1.6, GF_H, .01, GF)
        m.panel("concrete", Wv, EVL - 1.6, ZG, 1.6, GF_H, .01, GF)
        m.panel("concrete", Wv, 1.6, ZG + 3.4, EVL - 3.2, GF_H - 3.4, .01, GF)
        m.panel("glass", Wv, 1.6, ZG + 0.05, EVL - 3.2, 3.35, -.45, GLASSD)
        for k in range(3):                                       # door mullions and transom in the recess
            m.panel("metal_dark", Wv, 1.6 + (EVL - 3.2) * (k + 1) / 4 - .03, ZG + 0.05, .06, 3.35, -.42, "#20262b")
        m.panel("metal_dark", Wv, 1.6, ZG + 2.5, EVL - 3.2, .08, -.42, "#20262b")
        m.panel("stone", Wv, 0, ZG + GF_H, EVL, WBAND, .02, WHITE)
        for f in range(NF):                                      # ribbon storeys on the volume
            zb = GF_H + WBAND + f * FL_H
            Wvf = Wall(pf, qf, zg + zb, zg + zb + FL_H)
            m.wall("concrete", Wvf, [Opening(0.5, 0.0, EVL - 1.0, WIN_H, .14)], color=PIL)
            ribbon(Wvf, zb, 0.5, EVL - 0.5)
            if f:
                m.panel("stone", Wv, 0, ZG + zb - .06, EVL, .12, .02, "#c2c6c8")   # light line under each ribbon
        # info plates on the dark ground floor, left of the volume
        W5g = Wall(p, q, z0, zg + GF_H)
        m.panel("stone", W5g, 0.55, ZG + 2.3, 0.45, 0.62, .03, "#e6e6e2")
        m.panel("stone", W5g, 1.25, ZG + 2.1, 0.34, 0.5, .03, "#dcdcda")
        # the stair: five concrete steps in front of the doors
        st_u0, st_u1 = EV_U0 + 0.8, EV_U1 - 1.6
        for k in range(5):
            top = ZG - 0.85 + 0.17 * (k + 1)
            m.block("concrete", Wv, st_u0 - EV_U0, ZG - 0.85, st_u1 - st_u0, top - (ZG - 0.85),
                    EV_OUT + 0.3 * (4 - k), EV_OUT + 0.3 * (5 - k), CONC)
        # handrails on both sides: a sloped rail (three quads so both faces show) and three posts
        for uu in (st_u0 + .06, st_u1 - .12):
            base = p + d * uu
            Wr = Wall(base + n5 * (EV_OUT + 1.2), base + n5 * EV_OUT, z0, z1)   # u runs outwards -> inwards
            zrail = lambda nn: 0.16 + (EV_OUT + 1.15 - nn) / 1.10 * 0.53
            for off, rev in ((0.0, False), (0.025, True)):       # the two side faces of the rail
                q0 = base + n5 * (EV_OUT + 1.15) + d * off
                q1 = base + n5 * (EV_OUT + 0.05) + d * off
                pts = [(q0[0], q0[1], zg + 0.16), (q1[0], q1[1], zg + 0.69),
                       (q1[0], q1[1], zg + 0.63), (q0[0], q0[1], zg + 0.10)]
                if rev:
                    pts = pts[::-1]
                m.quad("metal_dark", *pts, RAIL)
            for t in (0.0, 0.5, 1.0):                            # posts on the step nosings
                nn = EV_OUT + 1.15 - 1.10 * t
                zb = zg - 0.85 + 0.85 * t
                m.block("metal_dark", Wr, (EV_OUT + 1.2) - nn - .03, zb - z0, .06,
                        zg + zrail(nn) - .03 - zb, -.03, .03, RAIL)

    m.cover(b["id"])