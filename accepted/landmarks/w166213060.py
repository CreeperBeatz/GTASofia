"""Света Параскева (St Paraskeva), Krasno Selo, cell c25_21 — a Serbian-Byzantine brick church.

From the reference photos (cityphotos/w166213060_1..5): buff brick body on a raised terrace,
one huge weathered-tin dome on a windowed drum with a green scalloped copper fringe, four
smaller scalloped domes at the roof corners, four pointed copper corner turrets, a wide west
porch of five arches on columns with curved copper hoods over every opening, a recessed stone
portal with carved wooden doors, clover-shaped blind niches with red-brick trim, copper "hood"
eyebrows over the tall arched windows and a broad shallow stair down to the street. The
entrance faces WEST (Georgi Benkovski); the apse is the rounded east end.

Local frame: origin at the middle of the west facade (ring edges 24+25), a = north along the
facade, b = east into the plot. The cadastre ring also carries low annex wings (parish centre);
they are modelled as a low ring extrusion so the footprint is fully covered.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _ccw, _tint

# ------------------------------------------------------------------ palette (from the photos)
BRICK = "#c9b394"       # buff brick, sun-faded (pale, slightly grey)
TRIM = "#d9cdb2"        # cream stone trim
STONE = "#9b9285"       # grey stone: plinth, steps, portal
REDB = "#9e5636"        # red-brick trim of the clover niches
COPPER = "#6f9c82"      # green patina copper: hoods, fringes, turret roofs
COPPER_D = "#547d66"    # darker patina
DOME = "#828a86"        # weathered zinc grey-green of the big domes
RUST = "#8d7057"        # rust streaks
GLASS = "#39424a"       # dark window glass
WOOD = "#5a3a29"        # carved dark-wood doors
CONC = "#b6b1a3"        # steps, landing
DARK = "#31363a"        # shadow gaps, crosses
SIGN_TX = "#4c4a45"     # dark grey stroke letters

# ------------------------------------------------------------------ levels
Z0 = -46.17             # b.z0, walls start below ground
TG = -44.15             # terrace / porch floor
ST = -45.5              # street at the porch
EV = -32.3              # eaves (b.z1)
ANNEX = -43.9           # top of the low terrace wall around the plot
SPR = -40.2             # arch springing of the porch
PT = -37.3              # top of the porch screen wall


def _frame(b):
    """(origin, A=north along west facade, B=east into plot) from the ring."""
    R = b["ring"]
    best = None
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 6 or dy / L > -0.9:
            continue
        if best is None or L > best[0]:
            best = (L, i)
    i = best[1]
    pn, ps = np.array(R[i], float), np.array(R[(i + 2) % len(R)], float)
    O = (pn + ps) / 2
    A = (pn - ps) / np.linalg.norm(pn - ps)
    B = np.array([A[1], -A[0]])
    return O, A, B


def build(b, m, lod, r, P):
    O, A, B = _frame(b)
    ang = math.degrees(math.atan2(B[1], B[0]))
    angA = math.degrees(math.atan2(A[1], A[0]))   # box rot so size-x runs along the facade

    def W(a, bb, z=0.0):
        return (O[0] + A[0] * a + B[0] * bb, O[1] + A[1] * a + B[1] * bb, z)

    def W2(a, bb):
        return (O[0] + A[0] * a + B[0] * bb, O[1] + A[1] * a + B[1] * bb)

    def facing(p, q, z0, z1, ox, oy):
        """Wall p..q whose outward normal points to (ox, oy) — fixes winding once, for good."""
        w = Wall(p, q, z0, z1)
        return w if w.n[0] * ox + w.n[1] * oy > 0 else Wall(q, p, z0, z1)

    brick = P.get("wall_color") or BRICK
    roofc = P.get("roof_color") or COPPER
    R = _ccw(b["ring"])
    det = lod == 0                       # small parts only at close range
    st = 8 if det else 5                 # arch tessellation steps

    # ---------------------------------------------------- helpers ----------------------------------------------------
    def arch_fill(w, u0, u1, vs, r, crown, n, mat, color, steps=8):
        """fill the spandrel between a semicircular arch (springing vs, radius r) and the crown line."""
        c = (u0 + u1) / 2
        for k in range(steps):
            xa = u0 + (u1 - u0) * k / steps
            xb = u0 + (u1 - u0) * (k + 1) / steps
            za = vs + math.sqrt(max(0.0, r * r - (xa - c) ** 2))
            zb = vs + math.sqrt(max(0.0, r * r - (xb - c) ** 2))
            m.quad(mat, w.at(xa, za, n), w.at(xb, zb, n), w.at(xb, crown, n), w.at(xa, crown, n), color)

    def arch_band(w, u0, u1, vs, r, n, width, mat, color, steps=8):
        """decorative band following the arch (voussoils / trim)."""
        c = (u0 + u1) / 2
        for k in range(steps):
            t0, t1 = math.pi * k / steps, math.pi * (k + 1) / steps
            p0 = (c + r * math.cos(t0), vs + r * math.sin(t0))
            p1 = (c + r * math.cos(t1), vs + r * math.sin(t1))
            q0 = (c + (r + width) * math.cos(t0), vs + (r + width) * math.sin(t0))
            q1 = (c + (r + width) * math.cos(t1), vs + (r + width) * math.sin(t1))
            m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n), color)

    def hood(w, uc, zt, ow, color=COPPER):
        """curved copper canopy over an opening: back at the wall, sloping out and drooping."""
        u0, u1 = uc - ow / 2, uc + ow / 2
        m.quad("roof_metal", w.at(u0, zt, .04), w.at(u1, zt, .04), w.at(u1, zt - .12, .5), w.at(u0, zt - .12, .5), color)
        m.quad("roof_metal", w.at(u0, zt - .12, .5), w.at(u1, zt - .12, .5), w.at(u1, zt - .5, .92), w.at(u0, zt - .5, .92), color)
        m.quad("roof_metal", w.at(u0, zt - .5, .92), w.at(u1, zt - .5, .92), w.at(u1, zt - .62, .92), w.at(u0, zt - .62, .92), _tint(color, .8))

    def clover(w, uc, v, rad=.5):
        """four-lobed blind niche with red-brick trim and a dark recess."""
        rl, dc = rad * .62, rad * .55
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            cx, cz = uc + dc * math.cos(t), v + dc * math.sin(t)
            for s in range(6):
                t0, t1 = s * math.pi / 3, (s + 1) * math.pi / 3
                p0 = (cx + rl * math.cos(t0), cz + rl * math.sin(t0))
                p1 = (cx + rl * math.cos(t1), cz + rl * math.sin(t1))
                q0 = (cx + (rl + .13) * math.cos(t0), cz + (rl + .13) * math.sin(t0))
                q1 = (cx + (rl + .13) * math.cos(t1), cz + (rl + .13) * math.sin(t1))
                m.quad("brick", w.at(*p0, .05), w.at(*p1, .05), w.at(*q1, .05), w.at(*q0, .05), REDB)
                if det:
                    m.tri("flat", [w.at(cx, cz, -.03), w.at(*p0, -.03), w.at(*p1, -.03)], None, DARK)
        if det:
            m.tri("flat", [w.at(uc, v, -.03), w.at(uc - rad * .5, v - rad * .5, -.03), w.at(uc + rad * .5, v + rad * .5, -.03)], None, DARK)

    def arch_win(w, uc, v0, ww, wh, wr, hooded=True, glassn=-.1):
        """tall arched window: spandrel fill, dark recessed glass, cream jambs, trim arch, hood."""
        u0, u1 = uc - ww / 2, uc + ww / 2
        vs = v0 + wh
        arch_fill(w, u0, u1, vs, wr, vs + wr, 0, "brick", _tint(brick, .97), st)
        m.panel("glass", w, u0 + .05, v0 + .05, ww - .1, wh - .05, glassn, GLASS)
        for s in range(7):
            t0, t1 = math.pi * s / 7, math.pi * (s + 1) / 7
            m.tri("glass", [w.at(uc, vs, glassn), w.at(uc + wr * math.cos(t0), vs + wr * math.sin(t0), glassn),
                            w.at(uc + wr * math.cos(t1), vs + wr * math.sin(t1), glassn)], None, GLASS)
        m.block("stone", w, u0 - .12, v0 - .12, ww + .24, .14, .0, .1, TRIM)
        m.block("stone", w, u0 - .12, v0, .12, wh, .0, .1, TRIM)
        m.block("stone", w, u1, v0, .12, wh, .0, .1, TRIM)
        arch_band(w, u0 - .14, u1 + .14, vs, wr + .14, .07, .18, "stone", TRIM, st)
        if hooded:
            hood(w, uc, vs + wr + .2, ww + .9)

    def drum_windows(cx, cy, z, rr, n, w, h, tint=1.0):
        for k in range(n):
            t = 2 * math.pi * k / n + math.pi / n
            tx, ty = W(rr * math.cos(t), cy + rr * math.sin(t))[:2]
            nx, ny = -math.sin(t), math.cos(t)
            a0, b0 = (tx - w / 2 * nx, ty - w / 2 * ny), (tx + w / 2 * nx, ty + w / 2 * ny)
            m.quad("glass", (*a0, z), (*b0, z), (*b0, z + h), (*a0, z + h), GLASS)
            m.quad("stone", (*a0, z + h), (*b0, z + h), (*b0, z + h + .12), (*a0, z + h + .12), _tint(TRIM, tint))

    # ---------------------------------------------------- lod 2: flat massing ----------------------------------------------------
    if lod == 2:
        m.prism("flat", R, Z0, ANNEX, color=brick)
        m.prism("flat", [W2(-7.9, .05), W2(7.9, .05), W2(7.9, 17), W2(-7.9, 17)], Z0, EV, walls=True, top=False, color=brick)
        eave = [W2(-8.3, 17.3), W2(8.3, 17.3), W2(8.3, -.3), W2(-8.3, -.3)]
        cxy = W2(0, 8.5)
        for k in range(4):
            p0, p1 = eave[k], eave[(k + 1) % 4]
            t0, t1 = math.atan2(p0[1] - cxy[1], p0[0] - cxy[0]), math.atan2(p1[1] - cxy[1], p1[0] - cxy[0])
            q0 = (cxy[0] + 6.2 * math.cos(t0), cxy[1] + 6.2 * math.sin(t0))
            q1 = (cxy[0] + 6.2 * math.cos(t1), cxy[1] + 6.2 * math.sin(t1))
            m.quad("flat", (*p0, EV - .5), (*p1, EV - .5), (*q1, EV + .15), (*q0, EV + .15), roofc)
        m.revolve("flat", [(6.0, 0), (6.0, 5.0)], W(0, 8.5, EV + .1), sides=6, color=DOME)
        m.revolve("flat", [(6.15, 0), (4.6, 2.6), (2.2, 4.6), (0, 5.9)], W(0, 8.5, EV + .1), sides=6, color=DOME)
        for aa, bb in ((5.6, 2.9), (-5.6, 2.9), (5.6, 14.1), (-5.6, 14.1)):
            m.revolve("flat", [(1.8, 0), (1.0, 1.5), (0, 2.2)], W(aa, bb, EV - .3), sides=6, color=DOME)
        ar = [W2(8 * math.cos(t), 17 + 8 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)]
        m.prism("flat", ar + [ar[0]], Z0, EV - .4, walls=True, top=True, color=brick)
        m.revolve("flat", [(8.0, 0), (5.6, 2.2), (2.6, 3.2), (0, 3.6)], W(0, 17, EV - .4), sides=6, color=roofc)
        m.box("flat", W(0, -2.4, (TG + PT) / 2 + .5), (19.6, 2.6, PT - TG - 1.0), rot=angA, color=brick)
        m.box("flat", W(0, -3.8, (ST + TG) / 2), (10.0, 2.8, TG - ST), rot=angA, color=CONC)
        m.cover(b["id"])
        return

    # ---------------------------------------------------- annex wings (ring extrusion) ----------------------------------------------------
    m.prism("stone", R, Z0, TG - .4, walls=True, top=False, color=_tint(STONE, .92))
    m.prism("brick", R, TG - .4, ANNEX, walls=True, top=False, color=brick)
    m.polygon("paving", R, ANNEX, color=_tint(CONC, .98))
    if det:
        m.sweep("stone", [(-.02, 0), (-.2, .14), (-.2, .4), (-.02, .48)], R, ANNEX - .4, closed=True, color=_tint(TRIM, .95))

    # ---------------------------------------------------- body ----------------------------------------------------
    body = [W2(-7.9, 17), W2(7.9, 17), W2(7.9, .05), W2(-7.9, .05)]     # world-ccw
    wW = facing(W2(7.9, .05), W2(-7.9, .05), TG, EV, -B[0], -B[1])      # west facade, u = 7.9-a
    wN = facing(W2(7.9, 17), W2(7.9, .05), TG, EV, A[0], A[1])
    wS = facing(W2(-7.9, .05), W2(-7.9, 17), TG, EV, -A[0], -A[1])
    wE = facing(W2(-7.9, 17), W2(7.9, 17), TG, EV, B[0], B[1])
    # west facade: central portal + side doors + windows + clovers (all symmetric in u)
    vs = SPR - TG
    m.wall("brick", wW, [Opening(5.8, 0, 4.2, vs + 2.1, depth=.3)], color=brick, reveal_color=_tint(brick, .8))
    arch_fill(wW, 5.8, 10.0, vs, 2.1, vs + 2.1, 0, "brick", _tint(brick, .96), st + 1)
    arch_band(wW, 5.65, 10.15, vs, 2.25, .1, .22, "stone", TRIM, st + 1)
    m.block("stone", wW, 5.5, 0, .3, vs, .0, .18, TRIM)
    m.block("stone", wW, 10.0, 0, .3, vs, .0, .18, TRIM)
    dn = -.35
    m.panel("door", wW, 5.92, 0, 1.93, 2.45, dn, WOOD)
    m.panel("door", wW, 7.95, 0, 1.93, 2.45, dn, _tint(WOOD, 1.12))
    m.block("wood", wW, 5.92, 2.45, 3.96, .1, dn - .02, dn + .06, _tint(WOOD, .7))
    for s in range(8):                       # carved lunette over the door
        t0, t1 = math.pi * s / 8, math.pi * (s + 1) / 8
        m.tri("stone", [wW.at(7.9, vs - .1, dn), wW.at(7.9 + 1.95 * math.cos(t0), vs - .1 + 1.95 * math.sin(t0), dn),
                        wW.at(7.9 + 1.95 * math.cos(t1), vs - .1 + 1.95 * math.sin(t1), dn)], None, TRIM)
    m.block("stone", wW, 7.83, vs + .35, .14, 1.2, dn, dn + .05, _tint(TRIM, .8))
    m.block("stone", wW, 7.5, vs + .75, .8, .14, dn, dn + .05, _tint(TRIM, .8))
    for uc in (2.3, 13.7):                   # side doors
        m.panel("door", wW, uc - .55, 0, 1.1, 2.3, -.12, _tint(WOOD, .9))
        m.block("stone", wW, uc - .67, 0, .12, 2.42, .0, .1, TRIM)
        m.block("stone", wW, uc + .55, 0, .12, 2.42, .0, .1, TRIM)
        m.block("stone", wW, uc - .67, 2.42, 1.34, .14, .0, .1, TRIM)
    wops = [Opening(uc - .575, 4.7, 1.15, 1.9 + .575, depth=.28) for uc in (3.3, 12.7)]
    m.wall("brick", wW, wops, color=brick, reveal_color=_tint(brick, .8))
    for uc in (3.3, 12.7):
        arch_win(wW, uc, 4.7, 1.15, 1.9, .575)
    m.wall("brick", wW, [Opening(7.9 - .8, 7.3, 1.6, 2.6 + .8, depth=.28), Opening(3.3 - .65, 7.55, 1.3, 2.0 + .65, depth=.28),
                         Opening(12.7 - .65, 7.55, 1.3, 2.0 + .65, depth=.28)], color=brick, reveal_color=_tint(brick, .8))
    arch_win(wW, 7.9, 7.3, 1.6, 2.6, .8)
    arch_win(wW, 3.3, 7.55, 1.3, 2.0, .65)
    arch_win(wW, 12.7, 7.55, 1.3, 2.0, .65)
    clover(wW, 1.5, 8.1, .45)
    clover(wW, 14.5, 8.1, .45)
    # north / south walls: five tall arched windows + clovers
    for w in (wN, wS):
        ops = [Opening(1.7 + 3.4 * k - .6, 4.55, 1.2, 2.0 + .6, depth=.28) for k in range(5)]
        m.wall("brick", w, ops, color=brick, reveal_color=_tint(brick, .8))
        for k in range(5):
            arch_win(w, 1.7 + 3.4 * k, 4.55, 1.2, 2.0, .6)
        clover(w, 5.1, 8.8, .45)
        clover(w, 11.9, 8.8, .45)
    # east wall: two windows + clover (symmetric u)
    m.wall("brick", wE, [Opening(4.3, 4.55, 1.2, 2.6, depth=.28), Opening(10.3, 4.55, 1.2, 2.6, depth=.28)],
           color=brick, reveal_color=_tint(brick, .8))
    arch_win(wE, 4.9, 4.55, 1.2, 2.0, .6)
    arch_win(wE, 10.9, 4.55, 1.2, 2.0, .6)
    clover(wE, 7.9, 8.8, .5)
    # cornice + corbel table under the eaves
    m.sweep("stone", [(-.02, 0), (-.3, .2), (-.3, .62), (-.02, .7)], body, EV - .75, closed=True, color=_tint(TRIM, .97))
    m.sweep("stone", [(-.02, 0), (-.14, .08), (-.14, .26), (-.02, .32)], body, TG + 4.2, closed=True, color=_tint(TRIM, .96))
    if det:
        for w in (wN, wS, wE):
            n = max(1, round(w.L / 1.6))
            for k in range(n):
                m.block("brick", w, w.L * (k + .5) / n - .16, w.H - .55, .32, .3, .0, .16, _tint(brick, 1.05))

    # ---------------------------------------------------- roof pyramid to the drum ----------------------------------------------------
    eave = [W2(-8.3, 17.3), W2(8.3, 17.3), W2(8.3, -.3), W2(-8.3, -.3)]
    cxy = W2(0, 8.5)
    per = []
    for k in range(4):
        p, q = eave[k], eave[(k + 1) % 4]
        for s in range(9):
            t = s / 9
            per.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    for i in range(len(per)):
        p0, p1 = per[i], per[(i + 1) % len(per)]
        t0 = math.atan2(p0[1] - cxy[1], p0[0] - cxy[0])
        t1 = math.atan2(p1[1] - cxy[1], p1[0] - cxy[0])
        q0 = (cxy[0] + 6.2 * math.cos(t0), cxy[1] + 6.2 * math.sin(t0))
        q1 = (cxy[0] + 6.2 * math.cos(t1), cxy[1] + 6.2 * math.sin(t1))
        m.quad("roof_metal", (*p0, EV - .5), (*p1, EV - .5), (*q1, EV + .15), (*q0, EV + .15),
               _tint(roofc, .9 + .09 * ((i * 5) % 3)))
    m.sweep("stone", [(-.05, -.1), (-.32, -.28), (-.32, -.62), (-.05, -.75)], eave, EV, closed=True, color=_tint(TRIM, .95))

    # ---------------------------------------------------- drum + main dome ----------------------------------------------------
    dz = EV + .1
    m.revolve("brick", [(6.0, 0), (6.0, 5.0)], W(0, 8.5, dz), sides=16, color=_tint(brick, 1.03), smooth=False)
    for k in range(8):
        t = k * math.pi / 4 + math.pi / 8
        px, py = W(6.0 * math.cos(t), 8.5 + 6.0 * math.sin(t))[:2]
        m.box("stone", (px, py, dz + 2.5), (.5, .4, 5.0), rot=math.degrees(t), color=_tint(TRIM, .95))
    drum_windows(0, 8.5, dz + 1.1, 6.05, 8, .9, 2.5)
    m.revolve("stone", [(6.2, 4.7), (6.35, 5.0), (6.2, 5.3)], W(0, 8.5, dz), sides=16, color=_tint(TRIM, .95), smooth=False)
    fr = 16 if det else 12                   # scalloped copper fringe at the dome base
    for k in range(fr):
        t0, t1 = 2 * math.pi * k / fr, 2 * math.pi * (k + 1) / fr
        tm = (t0 + t1) / 2
        p0 = W(6.2 * math.cos(t0), 8.5 + 6.2 * math.sin(t0))[:2]
        p1 = W(6.2 * math.cos(t1), 8.5 + 6.2 * math.sin(t1))[:2]
        pm = W(6.8 * math.cos(tm), 8.5 + 6.8 * math.sin(tm))[:2]
        m.quad("roof_metal", (*p0, dz + 5.3), (*p1, dz + 5.3), (*pm, dz + 4.35), (*p0, dz + 4.8), roofc)
        m.quad("roof_metal", (*p1, dz + 5.3), (*p0, dz + 5.3), (*p0, dz + 4.8), (*pm, dz + 4.35), _tint(roofc, .85))
    m.revolve("roof_metal", [(6.15, 0), (6.1, .7), (5.7, 1.8), (5.0, 3.0), (4.0, 4.1), (2.8, 5.0), (1.5, 5.6), (0.0, 5.9)],
              W(0, 8.5, dz + 5.2), sides=16 if det else 12, color=DOME)
    for k in range(6 if det else 0):         # rust streaks down the dome
        t = k * 1.1 + .4
        p0 = W(6.05 * math.cos(t), 8.5 + 6.05 * math.sin(t))[:2]
        p1 = W(4.7 * math.cos(t + .05), 8.5 + 4.7 * math.sin(t + .05))[:2]
        p2 = W(4.4 * math.cos(t + .12), 8.5 + 4.4 * math.sin(t + .12))[:2]
        p3 = W(5.8 * math.cos(t + .07), 8.5 + 5.8 * math.sin(t + .07))[:2]
        m.quad("roof_metal", (*p0, dz + 5.4), (*p1, dz + 7.7), (*p2, dz + 7.6), (*p3, dz + 5.5), RUST)
    cz = dz + 5.2 + 5.9                      # cupola + cross
    m.revolve("roof_metal", [(1.0, 0), (1.0, .8)], W(0, 8.5, cz - .3), sides=10, color=COPPER, smooth=False)
    m.revolve("roof_metal", [(1.15, 0), (1.0, .5), (.5, .95), (0, 1.1)], W(0, 8.5, cz + .5), sides=10, color=COPPER)
    xz = cz + 1.6
    m.box("metal_dark", W(0, 8.5, xz + .75), (.09, .09, 1.5), rot=ang, color=DARK)
    m.box("metal_dark", W(0, 8.5, xz + 1.05), (.8, .07, .07), rot=ang, color=DARK)
    m.revolve("metal", [(.16, 0), (.16, .2)], W(0, 8.5, xz - .25), sides=8, color=_tint(TRIM, .9))

    # ---------------------------------------------------- four corner domes ----------------------------------------------------
    for aa, bb in ((5.6, 2.9), (-5.6, 2.9), (5.6, 14.1), (-5.6, 14.1)):
        mz = EV - .3
        m.revolve("brick", [(1.7, 0), (1.7, 2.3)], W(aa, bb, mz), sides=10, color=_tint(brick, 1.02), smooth=False)
        if det:
            drum_windows(aa, bb, mz + .7, 1.75, 4, .6, 1.2)
        for k in range(10 if det else 0):
            t0, t1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            tm = (t0 + t1) / 2
            p0 = W(aa + 1.8 * math.cos(t0), bb + 1.8 * math.sin(t0))[:2]
            p1 = W(aa + 1.8 * math.cos(t1), bb + 1.8 * math.sin(t1))[:2]
            pm = W(aa + 2.25 * math.cos(tm), bb + 2.25 * math.sin(tm))[:2]
            m.quad("roof_metal", (*p0, mz + 2.3), (*p1, mz + 2.3), (*pm, mz + 1.55), (*p0, mz + 1.9), roofc)
            m.quad("roof_metal", (*p1, mz + 2.3), (*p0, mz + 2.3), (*p0, mz + 1.9), (*pm, mz + 1.55), _tint(roofc, .85))
        m.revolve("roof_metal", [(1.8, 0), (1.7, .5), (1.3, 1.3), (.7, 1.9), (0, 2.2)], W(aa, bb, mz + 2.2), sides=10 if det else 8, color=DOME)
        m.box("metal_dark", W(aa, bb, mz + 4.8), (.07, .07, .8), rot=ang, color=DARK)
        m.box("metal_dark", W(aa, bb, mz + 5.0), (.45, .06, .06), rot=ang, color=DARK)

    # ---------------------------------------------------- four corner turrets ----------------------------------------------------
    for aa, bb in ((7.6, .3), (-7.6, .3), (7.6, 16.7), (-7.6, 16.7)):
        mz = EV - 1.2
        m.revolve("brick", [(.9, 0), (.9, 2.8)], W(aa, bb, mz), sides=8, color=_tint(brick, 1.0), smooth=False)
        m.revolve("stone", [(1.05, 2.8), (1.1, 3.0)], W(aa, bb, mz), sides=8, color=TRIM, smooth=False)
        m.revolve("roof_metal", [(1.3, 0), (1.0, .6), (.55, 1.2), (0, 1.6)], W(aa, bb, mz + 3.0), sides=8, color=COPPER_D)
        if det:
            m.revolve("metal", [(.12, 0), (.12, .18)], W(aa, bb, mz + 4.6), sides=6, color=_tint(TRIM, .9))

    # ---------------------------------------------------- apse ----------------------------------------------------
    for k in range(12):
        t0 = -math.pi / 2 + k * math.pi / 12
        t1 = t0 + math.pi / 12
        p0 = W2(8 * math.cos(t0), 17 + 8 * math.sin(t0))
        p1 = W2(8 * math.cos(t1), 17 + 8 * math.sin(t1))
        om = W2(8 * math.cos((t0 + t1) / 2), 17 + 8 * math.sin((t0 + t1) / 2))
        w = facing(p0, p1, Z0, EV - .4, om[0] - W2(0, 17)[0], om[1] - W2(0, 17)[1])
        ops = []
        if k in (2, 4, 6, 8, 10):
            ops.append(Opening(w.L / 2 - .55, 4.6, 1.1, 2.6 + .55, depth=.3))
            m.wall("brick", w, ops, color=_tint(brick, .98), reveal_color=_tint(brick, .8))
            arch_win(w, w.L / 2, 4.6, 1.1, 2.6, .55, hooded=False, glassn=-.12)
        else:
            m.wall("brick", w, [], color=_tint(brick, .98))
    m.revolve("roof_metal", [(8.0, 0), (7.2, .9), (5.6, 1.8), (3.6, 2.6), (1.6, 3.0), (0, 3.2)], W(0, 17, EV - .4), sides=12, color=_tint(roofc, .95))
    for k in range(12):                   # scalloped copper fringe round the apse eaves
        t0 = -math.pi / 2 + k * math.pi / 12
        t1 = t0 + math.pi / 12
        tm = (t0 + t1) / 2
        p0 = W2(8.05 * math.cos(t0), 17 + 8.05 * math.sin(t0))
        p1 = W2(8.05 * math.cos(t1), 17 + 8.05 * math.sin(t1))
        pm = W2(8.45 * math.cos(tm), 17 + 8.45 * math.sin(tm))
        m.quad("roof_metal", (*p0, EV - .4), (*p1, EV - .4), (*pm, EV - 1.1), (*p0, EV - .7), roofc)
        m.quad("roof_metal", (*p1, EV - .4), (*p0, EV - .4), (*p0, EV - .7), (*pm, EV - 1.1), _tint(roofc, .85))
    if det:
        m.sweep("stone", [(-.02, 0), (-.24, .18), (-.24, .5), (-.02, .6)],
                [W2(8 * math.cos(t), 17 + 8 * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, 13)], EV - 1.0,
                color=_tint(TRIM, .95))

    # ---------------------------------------------------- west porch ----------------------------------------------------
    wS2 = facing(W2(9.8, -2.4), W2(-9.8, -2.4), TG, PT, -B[0], -B[1])   # u = 9.8 - a
    bays = [(1.0, 3.5, 1.25), (4.3, 6.9, 1.3), (7.7, 11.9, 2.1), (12.7, 15.3, 1.3), (16.1, 18.6, 1.25)]
    for u0, u1, rr in bays:
        m.wall("brick", wS2, [Opening(u0, 0, u1 - u0, vs + rr, depth=.35)], color=brick)
        arch_fill(wS2, u0, u1, vs, rr, vs + rr, 0, "brick", _tint(brick, .97), st)
        arch_band(wS2, u0 - .14, u1 + .14, vs, rr + .14, .08, .2, "stone", TRIM, st)
        hood(wS2, (u0 + u1) / 2, vs + rr + .3, (u1 - u0) + .8)
    for uc, pw in ((.5, 1.0), (3.9, .8), (7.3, .8), (12.3, .8), (15.7, .8), (19.1, 1.0)):
        cx, cy = wS2.at(uc, 0, .0)[:2]
        m.box("stone", (cx, cy, TG + .3), (pw + .15, pw + .15, .6), rot=ang, color=_tint(STONE, .95))
        m.revolve("plaster", [(.34, 0), (.36, .3), (.32, SPR - TG - .9)], (cx, cy, TG + .6), sides=8, color=_tint(STONE, 1.08), smooth=False)
        m.box("stone", (cx, cy, SPR - .15), (pw + .2, pw + .2, .35), rot=ang, color=_tint(STONE, 1.15))
    for s in (1, -1):                     # side returns closing the loggia onto the facade
        wR = facing(W2(s * 9.8, -2.4), W2(s * 9.8, .05), TG, PT, s * A[0], s * A[1])
        m.wall("brick", wR, [], color=_tint(brick, .97))
    m.box("brick", W(0, -1.18, PT - .16), (19.6, 2.5, .32), rot=angA, color=_tint(brick, 1.0))
    for u0, u1 in ((1.0, 3.5), (16.1, 18.6)):
        m.block("brick", wS2, u0 + .2, 0, u1 - u0 - .4, 1.0, -.1, .1, _tint(brick, 1.04))
        m.panel("plaster", wS2, u0 + .45, .25, u1 - u0 - .9, .5, .12, _tint(TRIM, .95))
    m.block("stone", wS2, 0, PT - TG - .8, 19.6, .5, -.05, .3, _tint(TRIM, .97))
    m.block("brick", wS2, 0, PT - TG - .3, 19.6, 1.15, -.05, .14, brick)
    m.block("plaster", wS2, 5.6, PT - TG - .12, 8.4, .95, .14, .2, _tint(TRIM, 1.0))
    sign_text(m, wS2, wS2.L / 2 - 2.99, PT - TG + .02, .62, "СВТА ПАРАСКЕВА", SIGN_TX, .22)

    # terrace landing + broad stair down to the street
    m.box("stone", W(0, -1.2, TG - .25), (19.6, 2.6, .5), rot=angA, color=_tint(CONC, .95))
    nr, td, wd = 8, .34, 10.0
    for k in range(nr):
        zt = TG - (k + 1) * (TG - ST) / nr
        m.box("concrete", W(0, -2.5 - td * (k + .5), zt - .12), (wd, td + .02, (TG - ST) / nr + .24), rot=angA,
              color=_tint(CONC, 1.0 - .04 * (k % 2)))
    for s in (-1, 1):
        m.box("stone", W(s * 5.6, -3.6, TG - .55), (.8, 2.6, 1.1), rot=ang, color=_tint(STONE, .95))
        m.box("hedge", W(s * 5.6, -3.6, TG + .15), (.6, 2.2, .5), rot=ang, color="#5d7a4a")
    m.cover(b["id"])


# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .46)), ((0, .46), (.5, .46)),
          ((.5, .46), (.5, 0)), ((0, 0), (.5, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.5, .45)), ((0, 0), (.55, 0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.6, .93)), ((.6, .93), (.6, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
}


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
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h