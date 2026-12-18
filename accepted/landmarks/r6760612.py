"""Министерство на външните работи (Bulgarian MFA), Александър Жендов 2.

A state block of the early 1980s: a 75 x 73 m diamond ring with a courtyard,
8 floors / 28.9 m, pale sun-bleached beige concrete. The plaza side is the NE
facade (edge 4, service road 14 m off, ground ~2 m lower there): a wide granite
stair climbs to a terrace; there a flat cantilevered canopy carries the dark
letters "МИНИСТЕРСТВО НА ВЪНШНИТЕ РАБОТИ", behind it a recessed glass entrance;
to its right an open colonnade of square columns in front of recessed
storefront glass. The two floors above the podium line are ribbon windows,
above them five floors of deeply recessed rectangular windows one per bay
every ~3.1 m, split AC units under many of them, a shadow groove at each floor.
Flat roof with a low parapet, comms mast and a dish over the E corner; the
courtyard is an open void with plain inner walls. Flagpoles (EU blue, BG
tricolour, EU blue) on the lawn in front.

Params: wall_color, accent (canopy letters), roof_color."""
import math
from ks import Wall, Opening, ground
from parts.clutter import ac_unit, vent

WALL = "#c9c5bb"          # sun-bleached beige concrete
REVEAL = "#a29a8b"        # shadowed reveals, courtyard walls
GLASS = ("#49545e", "#535f69", "#3f4952")
FRAME = "#d9d5cb"
STONE = "#b4ac9f"         # terrace, steps
DECK = "#8e8a83"
INK = "#37332b"           # canopy letters
COL = "#c2b9ab"           # columns, a shade off the wall

GH = 4.6                  # ground floor (terrace level) height
RH = 3.4                  # the two ribbon-window floors
WH = 3.5                  # the five recessed-window floors
WIN_W, WIN_H, SILL = 1.9, 1.95, .9
BAY = 3.1
ENT0, ENT1 = 16.0, 32.0   # entrance zone on the plaza facade
COL0 = 33.0               # colonnade starts
ST0, ST1 = 11.0, 46.0     # stair width along the facade
TERR = 4.0                # terrace depth out from the facade
STEP_R, STEP_H = .32, .16

# --------------------------------------------------------------- block letters
GL = {
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.2, 7), (1.5, 7), (2.9, 2.3), (2.1, 2.3)],
          [(4.8, 7), (3.5, 7), (2.1, 2.3), (2.9, 2.3)]],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 0), (1.4, 0), (5, 7), (3.6, 7)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "С": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Е": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.2, 4.2), (0, 0, 4.6, 1)],
    "Р": [(0, 0, 1, 7), (0, 6, 4.4, 7), (0, 3.2, 4.4, 4.2), (3.4, 3.2, 4.4, 7)],
    "В": [(0, 0, 1, 7), (3.6, 0, 4.6, 7), (0, 6, 4.6, 7), (0, 3.2, 4.6, 4.2), (0, 0, 4.6, 1)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "А": [[(0, 0), (1.3, 0), (3.0, 7), (2.0, 7)], [(3.7, 0), (5, 0), (3.0, 7), (2.0, 7)],
          (1.0, 2.6, 4.0, 3.6)],
    "Ъ": [(2.6, 0, 3.6, 7), (0, 6, 3.6, 7), (0, 3.4, 1, 7), (0, 3.4, 3.6, 4.4)],
    "Ш": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1)],
    "Б": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.6, 4.2), (0, 0, 4.6, 1), (3.6, 0, 4.6, 4.2)],
}


def _ccw(q):
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    return q if a > 0 else q[::-1]


def _cw_area(q):
    return sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q))) < 0


def _text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters, flat, on wall w at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    st = [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(x + p[0] * sc, v + p[1] * sc) for p in st])
                m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (2.7 if ch == " " else 5.9)
    return x - u


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    hole = [tuple(p[:2]) for p in b.holes[0]]
    z0, zg, z1 = b.z0, b.zg, b.z1
    vv = zg - z0                            # v of street level on the shell walls
    wc = P.get("wall_color") or WALL
    ink = P.get("accent") or INK
    deck = P.get("roof_color") or DECK
    w4 = Wall(ring[4], ring[0], z0, z1)     # plaza facade, E corner -> N corner
    n4 = w4.n

    # ------------------------------------------------------- far away: massing
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes=[hole], color=wc, top_color=deck)
        m.prism("flat", [ring[4], ring[0], ring[0] + n4 * TERR, ring[4] + n4 * TERR], z0, zg, color=STONE)
        return

    faces = [Wall(ring[i], ring[(i + 1) % 5], z0, z1) for i in range(5)]
    for i, w in enumerate(faces):
        if w.L < 1.2:
            m.wall("concrete", w, color=wc)
            continue
        nb = max(1, round(w.L / BAY))
        if lod == 0:
            ops, gl = [], []
            if i == 4:                               # plaza facade: entrance + colonnade voids
                ops.append(Opening(ENT0, vv, ENT1 - ENT0, GH - .4, depth=2.4))
                ops.append(Opening(COL0, vv, w.L - COL0 - 1.5, GH - .4, depth=2.6))
            else:                                    # a few recessed ground-floor windows
                nb2 = max(1, round(w.L / 6.2))
                for j in range(nb2):
                    cu = (j + .5) * w.L / nb2
                    ops.append(Opening(cu - .85, vv + 1.0, 1.7, 2.2, depth=.3))
                    gl.append((cu, vv + 1.0, 1.7, 2.2, -1))
            for j in range(2):                       # ribbon-window floors
                v0 = vv + GH + 1.1 + j * RH
                for k in range(nb):
                    cu = (k + .5) * w.L / nb
                    ops.append(Opening(cu - (w.L / nb - .35) / 2, v0, w.L / nb - .35, 1.7, depth=.4))
                    gl.append((cu, v0, w.L / nb - .35, 1.7, -2))
            for k in range(5):                       # recessed window floors
                v0 = vv + GH + 2 * RH + k * WH + SILL
                for j in range(nb):
                    cu = (j + .5) * w.L / nb
                    ops.append(Opening(cu - WIN_W / 2, v0, WIN_W, WIN_H, depth=.5))
                    gl.append((cu, v0, WIN_W, WIN_H, k))
            for k in range(1, 8):                    # shadow groove at each floor
                gv = vv + GH + k * RH if k <= 2 else vv + GH + 2 * RH + (k - 1) * WH
                ops.append(Opening(.15, gv - .05, w.L - .3, .10, depth=.12))
            m.wall("concrete", w, ops, color=wc, reveal_color=REVEAL)
            for cu, v0, ww, hh, k in gl:
                m.panel("plastic", w, cu - ww / 2 + .07, v0 + .07, ww - .14, hh - .14, -.32,
                        GLASS[int(r.random() * 3) % 3])
                m.panel("plastic", w, cu - ww / 2 + .05, v0 + .05, ww - .1, .07, -.30, FRAME)
                m.panel("plastic", w, cu - ww / 2 + .05, v0 + hh - .12, ww - .1, .07, -.30, FRAME)
                if k >= 1 and r.random() < .3:
                    ac_unit(m, w, cu - .35, v0 - .62, r=r)
        else:                                        # lod 1: plain walls + glass strips
            m.wall("concrete", w, color=wc)
            for k in range(7):
                v0 = vv + GH + k * (z1 - zg - GH) / 7
                m.panel("glass", w, .3, v0 + .5, w.L - .6, 1.6, .02, GLASS[0])

    if lod == 0:
        # recessed entrance glass + door frames behind the opening
        we = w4.sub(ENT0, ENT1)
        m.panel("plastic", we, .3, vv + .2, ENT1 - ENT0 - .6, GH - 1.2, -2.35, "#39434c")
        for k in range(4):
            m.panel("plastic", we, 1.2 + k * (ENT1 - ENT0 - 2.4) / 3, vv + .2, .12, GH - 1.2, -2.3, "#c9c5bb")
        # colonnade: recessed storefront, piers and square columns
        wcol = w4.sub(COL0, w4.L - 1.0)
        m.panel("plastic", wcol, .2, vv + .2, wcol.L - .4, GH - 1.0, -2.55, "#3d474f")
        u = 1.6
        while u < wcol.L - 1.0:
            m.panel("plastic", wcol, u, vv + .2, .14, GH - 1.0, -2.5, "#c9c5bb")
            u += 4.5
        k = 0
        while COL0 + 2.2 + k * 4.4 < w4.L - 3.0:
            uc = COL0 + 2.2 + k * 4.4
            p, q = w4.at(uc - .475, 0, -.55), w4.at(uc + .475, 0, -.55)
            m.box("concrete", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zg + (GH - .4) / 2),
                  (.95, .95, GH - .4), w4.angle, COL)
            k += 1
        # cantilevered canopy with the ministry name
        m.block("concrete", w4, ENT0 - 1.0, vv + GH, ENT1 - ENT0 + 2.0, 1.15, 0, 3.0, wc)
        pa, pb = w4.at(ENT0 - 1, 0, 3.02), w4.at(ENT1 + 1, 0, 3.02)
        tw = Wall(pa[:2], pb[:2], zg, zg + 8)
        s = "МИНИСТЕРСТВО НА ВЪНШНИТЕ РАБОТИ"
        twd = sum(2.7 if c == " " else 5.9 for c in s) * .55 / 7.0
        _text(m, tw, (tw.L - twd) / 2, GH + .42, .55, s, ink, n=.02)

    # ------------------------------------------------------ terrace and steps
    m.prism("concrete", [ring[4], ring[0], ring[0] + n4 * TERR, ring[4] + n4 * TERR], z0, zg, color=STONE)
    if lod <= 1:
        k = 1
        while zg - k * STEP_H > ground(*w4.at(ST0, 0, TERR + 6)[:2]) + .1 and k < 14:
            a, b2 = w4.at(ST0, 0, TERR + (k - 1) * STEP_R), w4.at(ST1, 0, TERR + (k - 1) * STEP_R)
            c2, d2 = w4.at(ST1, 0, TERR + k * STEP_R), w4.at(ST0, 0, TERR + k * STEP_R)
            m.prism("concrete", [a, b2, c2, d2], z0, zg - k * STEP_H, color=STONE)
            k += 1
        e = w4.at(ST0, 0, TERR + (k - 1) * STEP_R + .3)
        m.prism("concrete", [w4.at(ST0, 0, TERR + (k - 1) * STEP_R), w4.at(ST1, 0, TERR + (k - 1) * STEP_R),
                          w4.at(ST1, 0, TERR + (k - 1) * STEP_R + .3), w4.at(ST0, 0, TERR + (k - 1) * STEP_R + .3)],
                z0, ground(*e[:2]) + .12, color=STONE)

    # ------------------------------------------------------------- roof deck
    m.polygon("flat", ring, z1 - .55, holes=[hole], color=deck)
    cx = sum(p[0] for p in ring) / 5
    cy = sum(p[1] for p in ring) / 5
    mp = (ring[4][0] + (cx - ring[4][0]) * .18, ring[4][1] + (cy - ring[4][1]) * .18)
    if lod == 0:
        m.tube("metal_dark", [(*mp, z1 - .5), (*mp, z1 + 6.5)], .09, 6)
        for hz, ln in ((z1 + 3.2, 1.5), (z1 + 5.0, 1.0)):
            m.tube("metal_dark", [(mp[0] - ln, mp[1], hz), (mp[0] + ln, mp[1], hz)], .05, 5)
        m.revolve("metal_dark", [(0, 0), (.42, .1), (.5, .34)], (mp[0] + .9, mp[1], z1 + 2.2), sides=10)
        for k in range(3):
            vent(m, mp[0] - 3 + k * 2.4, mp[1] - 2.2, z1 - .55, r=r)

    # ------------------------------------------------------- courtyard inside
    # inner walls of the void: quads wound so their normals face INTO the hole
    # (m.prism would force the ring CCW and cull them from the courtyard)
    hc = hole if _cw_area(hole) else hole[::-1]
    for i in range(len(hc)):
        p, q = hc[i], hc[(i + 1) % len(hc)]
        m.quad("concrete", (*p, z0), (*q, z0), (*q, z1 - .55), (*p, z1 - .55), REVEAL,
               [(0, 0), (math.dist(p, q), 0), (math.dist(p, q), z1 - .55 - z0), (0, z1 - .55 - z0)])
    m.polygon("flat", hole, zg - .1, color="#9b968c")

    # ------------------------------------------------------------- flagpoles
    if lod == 0:
        for uu, nn, col in ((40, 11, "#003399"), (46, 12.5, "bg"), (52, 14, "#003399")):
            p = w4.at(uu, 0, nn)
            g0 = ground(p[0], p[1])
            m.tube("metal", [(p[0], p[1], g0 - .15), (p[0], p[1], g0 + 12)], .06, 6)
            E = w4.d * .92 + n4 * .38
            E = E / (math.hypot(*E) or 1)
            T = (p[0], p[1], g0 + 11.8)
            F = (T[0] + E[0] * 1.7, T[1] + E[1] * 1.7)
            stripes = (("#e8e6e0", "#009663", "#d62612") if col == "bg" else (col, col, col))
            for sk in range(3):
                zt, zb = T[2] - sk * .52, T[2] - (sk + 1) * .52
                m.quad("fabric", T, (*F, zt), (*F, zb), (T[0], T[1], zb), color=stripes[sk])
                m.quad("fabric", (T[0], T[1], zb), (*F, zb), (*F, zt), T, color=stripes[sk])