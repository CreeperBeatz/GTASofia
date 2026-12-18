"""Българска народна банка (Bulgarian National Bank), Sofia, пл. Княз Александър I 1.

Marho Markov, 1936-37: a severe limestone-clad office block on the square.
- three storeys of tall rectangular windows on a regular 3.55 m bay grid over a
  rusticated ground floor, white sills and lintel bands
- the inscription "БЪЛГАРСКА НАРОДНА БАНКА" in the frieze over the entrance
- a columnar portico: six square piers carrying an entablature, bronze doors,
  a broad stair up from the square
- a clock tower rising above the cornice at the north end of the main facade,
  clocks on the two street faces, Bulgarian flag on top
- cornice, flat roof, attic storey with small windows.
Photos: cityphotos/w23064423_1..2.jpg.

Params: wall_color, wall_color2 (plinth), roof_color, accent (lettering)."""
import math
import numpy as np
import os, sys                                                  # so the file also runs standalone: python gen/landmarks/ID.py
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
for _p in (_ROOT, os.path.join(_ROOT, "gen")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from ks import Wall, Opening
from arch.utility import _tint


def wallmap(b, z0, z1):
    """[(edge record, Wall)] for the outline, walls facing outwards."""
    ring = [tuple(p[:2]) for p in b.ring]
    edges = list(b.get("edges") or [])
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    if a < 0:                                            # clockwise stored: flip ring and edge order
        ring = ring[::-1]
        edges = [edges[(len(ring) - 1 - j) % len(ring)] for j in range(len(ring))] if edges else edges
    return ring, [(edges[i] if i < len(edges) else None,
                   Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)) for i in range(len(ring))]

WALL = "#e5ddc6"           # pale limestone facing
WALL2 = "#d9cfb2"          # ground floor, a shade deeper
TRIM = "#f0ead8"           # sills, lintels, cornice
DARK = "#4a463c"           # lettering, clock
GLASS = "#46525c"          # dark reflective glass
SHOPGL = "#333c44"
DOOR = "#3d3a33"           # bronze doors
ROOF = "#6b675f"
STONE = "#b9b2a2"          # steps, stylobate
FLAGG = "#1f7a3d"          # Bulgarian green
FLAGR = "#b8342c"

GF = 4.4                   # ground floor (portico) height, above zg
FL = 3.3                   # typical floor
BAY = 3.55                 # bay spacing
WW, WH = 1.6, 2.6          # tall windows (sill +.75)
AWW, AWH = 1.15, 1.3       # attic windows (sill +.75 above the last floor)
TOW = 13.0                 # clock tower width along each face
TOW_UP = 7.0               # tower rise above the cornice

GLYPHS = {
    "Б": (.62, [(0, 0, 0, 1), (0, 1, .62, 1), (0, .5, .62, .5), (.62, .5, .62, 0), (0, 0, .62, 0)]),
    "Ъ": (.78, [(.55, 0, .55, 1), (.06, .18, .06, .62), (.06, .18, .34, .18), (.34, .18, .34, .62),
                (.06, .62, .34, .62), (.34, .4, .55, .4)]),
    "Л": (.68, [(.04, 0, .17, 1), (.17, 1, .68, 1), (.68, 1, .68, 0)]),
    "Г": (.58, [(0, 0, 0, 1), (0, 1, .58, 1)]),
    "А": (.72, [(0, 0, .36, 1), (.36, 1, .72, 0), (.14, .36, .58, .36)]),
    "Р": (.62, [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .82), (.62, .82, .62, .66),
                (.62, .66, .5, .48), (.5, .48, 0, .48)]),
    "С": (.62, [(.6, .84, .42, 1), (.42, 1, .2, 1), (.2, 1, 0, .78), (0, .78, 0, .22),
                (0, .22, .2, 0), (.2, 0, .42, 0), (.42, 0, .6, .16)]),
    "К": (.62, [(0, 0, 0, 1), (.58, 1, .04, .48), (.04, .52, .62, 0)]),
    "Н": (.62, [(0, 0, 0, 1), (.62, 0, .62, 1), (0, .43, .62, .43)]),
    "О": (.62, [(0, .22, 0, .78), (0, .78, .2, 1), (.2, 1, .42, 1), (.42, 1, .62, .78),
                (.62, .78, .62, .22), (.62, .22, .42, 0), (.42, 0, .2, 0), (.2, 0, 0, .22)]),
    "Д": (.7, [(.14, .1, .26, 1), (.26, 1, .46, 1), (.46, 1, .58, .1), (.06, .1, .66, .1),
               (.14, .1, .14, -.14), (.58, .1, .58, -.14)]),
}


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke bar on a wall frame (x0,y0 -> x1,y1, thickness t, from n0 to n1 out)."""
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


def _text(m, w, u, v, h, s, color, n0=.02, n1=.09, gap=.26):
    """Text of stroke letters, centred on u, baseline at v, letter height h."""
    total = (sum(GLYPHS[ch][0] for ch in s if ch != " ") + gap * (len(s) - 1)) * h
    x = u - total / 2
    t = .15 * h
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPHS[ch][1]:
                _seg(m, w, x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += ((GLYPHS[ch][0] if ch in GLYPHS else .55) + gap) * h
    return total


def _disc(m, w, uc, vc, R, n, col):
    """Flat disc facing out of the wall."""
    nrm = [w.n[0], w.n[1], 0.0]
    for a in np.linspace(0, 2 * math.pi, 17)[:-1]:
        b = a + 2 * math.pi / 16
        m.tri("plastic", [w.at(uc, vc, n), w.at(uc + R * math.cos(b), vc + R * math.sin(b), n),
                          w.at(uc + R * math.cos(a), vc + R * math.sin(a), n)], color=col, normals=[nrm] * 3)


def _clock(m, w, uc, vc, R):
    """Wall clock: dark ring, pale face, hour ticks and hands."""
    _disc(m, w, uc, vc, R, .06, DARK)
    _disc(m, w, uc, vc, R * .86, .09, TRIM)
    for k in range(12):
        a = k * math.pi / 6
        _seg(m, w, uc + .68 * R * math.cos(a), vc + .68 * R * math.sin(a),
             uc + .8 * R * math.cos(a), vc + .8 * R * math.sin(a), .06, .1, .14, DARK)
    for a, L in ((math.pi * .55, .42), (math.pi * 1.7, .62)):      # hands ~10:10
        _seg(m, w, uc, vc, uc + L * R * math.cos(a), vc + L * R * math.sin(a), .08, .1, .15, DARK)


def _win(m, w, u, v, wd, h, r, attic=False):
    """One window: recessed glass, dark frame, white sill and lintel."""
    m.panel("glass", w, u + .03, v + .03, wd - .06, h - .06, -.09, _tint(GLASS, r.uniform(.85, 1.15)))
    f = .055
    m.panel("pvc", w, u, v, wd, f, -.04, DARK)
    m.panel("pvc", w, u, v + h - f, wd, f, -.04, DARK)
    m.panel("pvc", w, u, v, f, h, -.04, DARK)
    m.panel("pvc", w, u + wd - f, v, f, h, -.04, DARK)
    if not attic:
        m.panel("pvc", w, u + wd / 2 - .025, v, .05, h, -.05, DARK)
        m.panel("pvc", w, u, v + h * .62, wd, .05, -.05, DARK)
    m.block("concrete", w, u - .09, v - .07, wd + .18, .07, .005, .06, TRIM)
    m.block("concrete", w, u - .09, v + h, wd + .18, .08, .005, .04, TRIM)


def _flag(m, x, y, z, sx, cols, L=1.6):
    """Striped flag hanging from a pole top at (x,y,z), streaming towards +sx."""
    for k, c in enumerate(cols):
        h0, h1 = k * .36, (k + 1) * .36
        z0_, z1_ = z - h1, z - h0
        a = (x, y, z0_)
        bq = (x + sx * L * .92, y + .28, z0_ - .05)
        cq = (x + sx * L * .92, y + .28, z1_ - .05)
        dq = (x, y, z1_)
        m.quad("fabric", a, bq, cq, dq, c)
        m.quad("fabric", dq, cq, bq, a, c)


def build(b, m, lod, r, P):
    ring, ws = wallmap(b, b.z0, b.z1)
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    wc = P.get("wall_color") or WALL
    pc = P.get("wall_color2") or WALL2
    rc = P.get("roof_color") or ROOF
    lc = P.get("accent") or DARK
    n = len(ring)
    # levels above zg
    F1, F2, F3 = GF, GF + FL, GF + 2 * FL              # floor levels of the tall windows
    ATT, FRZ, CORN = F3 + FL + 1.3, F3 + FL + .25, 17.5  # attic sill, frieze, cornice base
    deck = [tuple(p) for p in ring] + [tuple(ring[0])]
    prof = [(0, 0), (.06, .02), (.06, .3), (.18, .46), (.3, .66), (.3, .9), (-.02, .9)]
    # the main (square) facade: the long edges with the same outward normal
    E = {e["i"]: e for e in b.get("edges") or []}
    nrm = np.array(E[2]["normal"], float)
    main = [i for i in range(n) if ws[i][0] and np.dot(np.array(ws[i][0]["normal"], float), nrm) > .9
            and ws[i][0].get("party", 0) < .5]
    main.sort(key=lambda i: -ws[i][1].L)
    fm = main[0]                                       # longest: portico, letters, tower
    L = ws[fm][1].L
    nb = max(2, round(L / BAY))
    bu = [(k + .5) * L / nb for k in range(nb)]
    # portico: 6 piers over 5 bays, centred on the facade
    k0 = nb // 2 - 2
    piers = [bu[k] - BAY / 2 for k in range(k0, k0 + 5)]
    puc = [piers[0] - BAY / 2] + piers + [piers[-1] + BAY / 2]
    pw = 1.05                # slender square piers, wide bays between
    # clock tower corner: end of the main facade where the next long edge starts
    i0, i1 = fm, (fm + 1) % n
    p_end = np.array(ring[i1], float)
    d2 = (p_end - np.array(ring[i0], float))
    d2 = d2 / np.linalg.norm(d2)
    nxt = i1
    while ws[nxt][1].L < 8:
        nxt = (nxt + 1) % n
    d3 = (np.array(ring[(nxt + 1) % n], float) - p_end)
    d3 = d3 / np.linalg.norm(d3)
    tower = [tuple(p_end), tuple(p_end - d2 * TOW), tuple(p_end - d2 * TOW + d3 * TOW), tuple(p_end + d3 * TOW)]
    tcx = sum(p[0] for p in tower) / 4
    tcy = sum(p[1] for p in tower) / 4
    s_off = 1 + .06 / TOW                        # 3 cm outward: prism faces clear the facade walls
    tower_o = [(tcx + (x - tcx) * s_off, tcy + (y - tcy) * s_off) for x, y in tower]
    tz0, tz1 = zg + CORN, zg + CORN + TOW_UP

    # ==================================================== lod 2
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        m.prism("flat", tower_o, zg + CORN - 1, zg + CORN + TOW_UP, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== lod 1
    if lod == 1:
        m.prism("plaster", ring, z0, zg + F1, [], top=False, color=_tint(pc, .99))
        m.prism("plaster", ring, zg + F1, zg + CORN, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        m.sweep("plaster", prof, deck, zg + CORN, closed=True, color=TRIM)
        m.prism("plaster", tower_o, zg + CORN, zg + CORN + TOW_UP, [], top_mat="roof_bitumen",
                color=wc, top_color=rc)
        for i in range(n):
            e, w = ws[i]
            if e and e.get("party", 0) > .5 or w.L < 1.2:
                continue
            Lw = w.L
            nbw = max(2, round(Lw / BAY))
            for F, wd, hh in ((F1, WW, WH), (F2, WW, WH), (F3, WW, WH), (ATT, AWW, AWH)):
                for k in range(nbw):
                    u = (k + .5) * Lw / nbw
                    m.panel("glass", w, u - wd / 2, F + .75 if F < ATT else F, wd, hh, .02, GLASS)
            m.panel("glass_shop", w, 0, .6, Lw, 3.2, .02, SHOPGL)
        return

    # ==================================================== lod 0
    def facade(w, i, main_face=False, tower_side=False):
        Lw = w.L
        nbw = max(2, round(Lw / BAY))
        buw = [(k + .5) * Lw / nbw for k in range(nbw)]
        col = _tint(wc, r.uniform(.98, 1.02))
        skip = lambda u: False                    # tower zone keeps its windows (photo _2)
        # ---- ground floor: deeper stone, tall openings between piers
        gw = Wall(w.p, w.q, z0, zg + F1)
        gops = [Opening(u - 1.05, gv + .4, 2.1, 3.4, .2) for u in buw if not skip(u)]
        m.wall("plaster", gw, gops, _tint(pc, r.uniform(.98, 1.02)))
        for u in buw:
            if skip(u):
                continue
            m.panel("glass_shop", gw, u - 1.0, gv + .45, 2.0, 3.3, -.08, _tint(SHOPGL, r.uniform(.9, 1.1)))
            m.block("concrete", gw, u - 1.1, gv + .4 + 3.4, 2.2, .1, .005, .05, TRIM)
        v = gv + .5
        while v < gv + F1 - .15:                        # rustication joints
            m.panel("plaster", gw, 0, v, Lw, .04, .012, _tint(pc, .8))
            v += .5
        # ---- upper floors: three tall rows + attic row
        uw = Wall(w.p, w.q, zg + F1, zg + CORN)
        uops = []
        for F in (F1, F2, F3):
            for u in buw:
                if not skip(u):
                    uops.append(Opening(u - WW / 2, F - F1 + .75, WW, WH, .18))
        for u in buw:
            if not skip(u):
                uops.append(Opening(u - AWW / 2, ATT - F1, AWW, AWH, .18))
        m.wall("plaster", uw, uops, col)
        for F in (F1, F2, F3):
            for u in buw:
                if not skip(u):
                    _win(m, uw, u - WW / 2, F - F1 + .75, WW, WH, r)
        for u in buw:
            if not skip(u):
                _win(m, uw, u - AWW / 2, ATT - F1, AWW, AWH, r, attic=True)
        if main_face:                                   # inscription + plaque in the frieze
            _text(m, uw, Lw / 2, FRZ - F1, .8, "БЪЛГАРСКА НАРОДНА БАНКА", lc, .02, .07, gap=.26)
            m.block("plaster", uw, Lw / 2 - .5, FRZ - F1 - 1.05, 1.0, .6, .005, .05, _tint(wc, .9))

    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("plaster", w, color=_tint(wc, .97))
            continue
        if e and e.get("party", 0) > .5:
            m.wall("plaster", w, color=_tint(wc, .96))
            continue
        facade(w, i, main_face=(i == fm), tower_side=(i == nxt))

    m.sweep("plaster", prof, deck, zg + CORN, closed=True, color=TRIM)
    m.polygon("roof_bitumen", ring, zg + CORN - .05, color=rc)
    # ---- coping band and roof furniture: the roof must not read as a bare sheet
    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2 or (e and e.get("party", 0) > .5):
            continue
        wcop = Wall(w.p, w.q, z1, z1 + .14)
        m.block("plaster", wcop, 0, 0, w.L, .14, -.07, .05, TRIM)
        if w.L <= 12:
            continue
        wd2 = Wall(w.p, w.q, zg + CORN - .05, zg + CORN + 2.6)
        lo, hi = 2.0, w.L - 2.0
        if i == fm:
            hi = w.L - TOW - 2.0
        if i == nxt:
            lo = TOW + 2.0
        if hi - lo > 4:
            nb = max(1, int((hi - lo) // 16))
            for k in range(nb):
                u = min(max(lo + (k + .5) * (hi - lo) / nb + r.uniform(-1.5, 1.5), lo + 1), hi - 1)
                bw = 2.6 + r.uniform(0, 1.4)
                bh = .9 + r.uniform(0, .7)
                m.block("plaster", wd2, u - bw / 2, .0, bw, bh, -6.0, -2.8, _tint(wc, .97))
                m.block("concrete", wd2, u - bw / 2 - .05, bh - .03, bw + .1, .09, -6.1, -2.7, TRIM)
        if i not in (fm, nxt):
            for k in range(2):
                u = w.L * r.uniform(.1, .9)
                m.block("metal", wd2, u - .3, .0, .6, .5 + r.uniform(0, .4), -2.2, -1.4, "#6a7076")
    # ---- stylobate and steps along the square facade
    for i in main:
        e, w = ws[i]
        m.block("stone", w, 0, gv - 1.15, w.L, 1.25, -.02, 1.7, STONE)
        if i == fm:
            sw = (puc[-1] - puc[0]) + 3.5
            for k in range(6):
                m.block("stone", w, L / 2 - sw / 2, gv - 1.15 - .17 * (k + 1), sw, .17,
                        1.7 + .32 * (k + 1), 1.7 + .32 * (k + 2), _tint(STONE, .97 + .01 * k))
    # ---- portico: piers, entablature, bronze doors
    e, w = ws[fm]
    pw0, pw1 = puc[0] - pw / 2, puc[-1] + pw / 2
    top_p = F1 - .2
    for u in puc:
        m.block("plaster", w, u - pw / 2, gv, pw, top_p, .1, 1.55, _tint(wc, 1.0))
        m.block("plaster", w, u - pw / 2 - .08, top_p - .2, pw + .16, .2, .08, 1.63, TRIM)
        m.block("metal_dark", w, u - .09, top_p + .1, .18, .34, 1.76, 1.9, "#2e2b26")
    m.block("plaster", w, pw0 - .3, top_p, pw1 - pw0 + .6, .5, .1, 1.75, _tint(wc, 1.02))
    m.block("plaster", w, pw0 - .45, top_p + .5, pw1 - pw0 + .9, .3, .08, 1.95, TRIM)
    for k in range(len(puc) - 1):
        u = (puc[k] + puc[k + 1]) / 2
        m.panel("door", w, u - .8, gv + .1, 1.6, 3.2, .02, _tint(DOOR, .9 + .12 * r.random()))
        m.block("metal_dark", w, u - .85, gv + .05 + 3.2, 1.7, .14, .0, .08, "#2e2b26")
    # ---- flags over the portico: poles from the entablature, raked out over the square
    for sx, cols in ((-1, ("#f4f1e6", FLAGG, FLAGR)), (1, ("#20308a", "#e8c447", "#20308a"))):
        fu = L / 2 + sx * (pw1 - pw0) * .3
        base = w.at(fu, top_p + .8, 1.9)
        tip = (base[0] + w.n[0] * 1.1, base[1] + w.n[1] * 1.1, base[2] + .8)
        m.tube("metal", [base, tip], .03, 5, "#8b8b86")
        _flag(m, tip[0], tip[1], tip[2], sx, cols)
    # ---- clock tower
    m.prism("plaster", tower_o, tz0, tz1, [], top_mat="roof_bitumen", color=wc, top_color=rc)
    m.sweep("plaster", prof, tower + [tower[0]], tz1 - .9, closed=True, color=TRIM)
    tw2 = Wall(tower[1], tower[0], tz0, tz1)            # face towards the square: the clock
    tw3 = Wall(tower[0], tower[3], tz0, tz1)            # face along the side street: window rows
    _clock(m, tw2, tw2.L / 2, tz1 - tz0 - 3.0, 1.55)
    # photo _2: three small windows high on the side face, two rows of larger ones below
    TUp = tz1 - tz0
    for f in (.66, .78, .90):
        u = tw3.L * f
        m.panel("glass", tw3, u - .35, TUp - 2.1, .7, 1.0, .05, _tint(GLASS, .8))
        m.panel("pvc", tw3, u - .4, TUp - 2.15, .8, .06, .06, DARK)
        m.panel("pvc", tw3, u - .4, TUp - 1.15, .8, .06, .06, DARK)
        m.panel("pvc", tw3, u - .4, TUp - 2.15, .06, 1.06, .06, DARK)
        m.panel("pvc", tw3, u + .34, TUp - 2.15, .06, 1.06, .06, DARK)
        m.block("concrete", tw3, u - .45, TUp - 2.22, .9, .07, .04, .1, TRIM)
    for row in (1.1, 3.0):
        for f in (.18, .38, .58, .78):
            u = tw3.L * f
            m.panel("glass", tw3, u - .55, row, 1.1, 1.6, .05, _tint(GLASS, r.uniform(.8, 1.05)))
            m.panel("pvc", tw3, u - .6, row - .05, 1.2, .06, .06, DARK)
            m.panel("pvc", tw3, u - .6, row + 1.6, 1.2, .06, .06, DARK)
            m.panel("pvc", tw3, u - .6, row - .05, .06, 1.7, .06, DARK)
            m.panel("pvc", tw3, u + .54, row - .05, .06, 1.7, .06, DARK)
            m.panel("pvc", tw3, u - .03, row, .06, 1.6, .06, DARK)
            m.block("concrete", tw3, u - .65, row - .12, 1.3, .07, .04, .1, TRIM)
    fx, fy = (tower[0][0] + tower[2][0]) / 2, (tower[0][1] + tower[2][1]) / 2
    m.tube("metal", [(fx, fy, tz1), (fx, fy, tz1 + 3.6)], .045, 5, "#8b8b86")
    _flag(m, fx, fy, tz1 + 3.5, 1, ("#f4f1e6", FLAGG, FLAGR), L=1.9)

def main():
    """Self-test: read the real building from the dataset, build it at all three LODs, check triangle counts."""
    from ks import D, Mesh, rng
    from ks.data import locate
    region, _cell = locate("w23064423", sample=False)
    if region:
        D.use(region)
    b = D.by_id["w23064423"]
    print(f"w23064423 BNB: ring {len(b.ring)} pts, {b.z1 - b.zg:.1f} m, {b['levels']} levels")
    for lod in (0, 1, 2):
        m = Mesh()
        build(b, m, lod, rng(b.id), {})
        print(f"  lod{lod}: {m.tris} triangles")


if __name__ == "__main__":
    main()
