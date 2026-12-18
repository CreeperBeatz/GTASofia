"""Царски дворец (Royal Palace), пл. Княз Александър I 1 - the 1884 Italian-Renaissance
palace of Prince Alexander I (Architect Volts / Fella, app. Malov).

Look (from the cityphotos): a long (~105 m) two-storey band on Tsar Osvoboditel blvd,
sun-faded yellow stucco over a rusticated ground storey, cream-white trim: tall arched
windows with balustrades on the piano nobile, rectangular windows with alternating
pediments above, a deep cornice and a dark-grey zinc MANSARD roof with dormers and
white chimneys. The palace stands ~2.5 m above the boulevard on a granite terrace;
the main entrance (data: edge 5) is an arched portal with a modern steel-and-glass
canopy and a straight flight of stone steps down to the square. Bulgarian flags on
poles in front.

Levels above b.zg: ground 0..4.6 (rusticated), piano nobile 4.6..9.7 (arched),
top storey 9.7..12.7, cornice ..13.2, mansard ..17.8.
Params: wall_color, roof_color, accent (trim)."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from parts.windows import window

WALL = "#e3c471"        # sun-faded yellow stucco
WALL_D = "#b3903c"      # rustication groove lines (darker)
TRIM = "#f2ecd9"        # cream-white trim, pilasters, dormers
STONE = "#c9bda1"       # window surrounds, balconies
BASE = "#8e877b"        # granite terrace / plinth (grey, as in the photos)
PAVE = "#b5ad9e"        # terrace paving
ROOF = "#575d61"        # dark zinc mansard
ROOF_D = "#4a5054"
GLASS = "#49566a"       # dark grey-blue glass behind white frames
DARKG = "#46525e"
DOOR = "#41483d"
STEEL = "#3e4448"
FLAG = ("#e8e6df", "#3d7d55", "#a84438")     # white, green, red

GF_TOP = 4.6            # top of the rusticated ground storey
PN_TOP = 9.7            # top of the piano nobile
ZE = 12.7               # eaves above zg
CORNI = 0.26            # cornice projection
M1, M1H = 1.3, 2.8      # mansard: lower band inset / height
M2, M2H = 3.0, 4.6      # mansard: upper band inset / ridge height

PN_V0, PN_H, PN_W = 5.0, 2.6, 1.5        # piano nobile window (rect part + fan above)
GF_V0, GF_H, GF_W = 0.9, 2.2, 1.15       # ground storey window
TP_V0, TP_H, TP_W = 10.15, 1.75, 1.35    # top storey window
ENT_I, ENT_W = 5, 2.3                    # entrance edge and door width


# ------------------------------------------------------------------ helpers
def offset_ring(ring, t):
    """Offset a CCW ring outward by t metres (mitred)."""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
        d = q - p
        d /= np.hypot(*d)
        nrm = np.array([d[1], -d[0]])                # outward for a CCW ring
        lines.append((p + t * nrm, d))
    pts = []
    for i in range(n):
        (a1, d1), (a2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        s = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / den
        pts.append(tuple(a1 + s * d1))
    return pts


def arch_fan(m, mat, w, cu, cv, R, n, color, n0=.03):
    """Semicircular fan (arch glass or tympanum) centred at (cu, cv) on wall w."""
    aa = np.linspace(0, math.pi, n + 1)
    tri = []
    for i in range(n):
        tri += [w.at(cu, cv, n0),
                w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), n0),
                w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), n0)]
    m.tri(mat, np.array(tri), None, color)


def arch_band(m, mat, w, cu, cv, R, t, n=10, color=TRIM, n0=.02, n1=.09):
    """Half-ring trim band around an arch: one quad per step."""
    aa = np.linspace(0, math.pi, n + 1)
    for i in range(n):
        m.quad(mat,
               w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), n0),
               w.at(cu + (R + t) * math.cos(aa[i]), cv + (R + t) * math.sin(aa[i]), n0),
               w.at(cu + (R + t) * math.cos(aa[i + 1]), cv + (R + t) * math.sin(aa[i + 1]), n0),
               w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), n0), color)


def pediment(m, w, u0, u1, v, rise, color=TRIM, n0=.03, t=.1):
    """Triangular pediment on wall w: tympanum + raking cornices."""
    cu = (u0 + u1) / 2
    m.tri("plaster", np.array([w.at(u0, v, n0), w.at(u1, v, n0), w.at(cu, v + rise, n0)]), None, color)
    for (a, b, va, vb) in ((u0, cu, v, v + rise), (cu, u1, v + rise, v)):
        du, dv = b - a, vb - va
        L = math.hypot(du, dv) or 1
        nu, nv = -dv / L * t, du / L * t
        m.quad("plaster", w.at(a, va, n0 + .012), w.at(b, vb, n0 + .012),
               w.at(b + nu, vb + nv, n0 + .012), w.at(a + nu, va + nv, n0 + .012), color)


def balustrade(m, w, u0, u1, v, h=.8, nb=6):
    """Stone balustrade: slab, balusters, rail."""
    m.block("stone", w, u0, v - .16, u1 - u0, .16, 0, .5, STONE)                  # slab
    m.block("stone", w, u0 - .04, v + h - .09, u1 - u0 + .08, .09, .06, .5, TRIM)  # rail
    for k in range(nb + 1):
        u = u0 + (u1 - u0) * k / nb
        m.block("stone", w, u - .045, v, .09, h - .09, .14, .36, STONE)


def side_of(nrm):
    """Classify an edge normal into front / back / se / nw (facade azimuths)."""
    n = np.asarray(nrm, float)
    d = {k: float(n @ np.array(v)) for k, v in
         (("front", (-.615, -.788)), ("back", (.615, .788)),
          ("se", (.785, -.619)), ("nw", (-.785, .619)))}
    return max(d, key=d.get)


# ------------------------------------------------------------------ facade pieces
def piano_win(m, w, uc):
    """Tall arched window of the piano nobile, drawn on the wall surface."""
    u, v = uc - PN_W / 2, PN_V0
    m.panel("glass", w, u, v, PN_W, PN_H, .035, GLASS)
    cu = uc
    arch_fan(m, "glass", w, cu, v + PN_H, PN_W / 2, 8, GLASS, .035)
    m.block("plaster", w, u - .14, v, .14, PN_H + .02, 0, .09, TRIM)               # jambs
    m.block("plaster", w, u + PN_W, v, .14, PN_H + .02, 0, .09, TRIM)
    arch_band(m, "plaster", w, cu, v + PN_H, PN_W / 2 + .005, .14, n=9, color=TRIM, n0=.02, n1=.09)
    m.block("plaster", w, uc - .09, v + PN_H + PN_W / 2 - .06, .18, .22, .02, .13, TRIM)  # keystone
    m.block("stone", w, u - .22, v - .1, PN_W + .44, .1, .02, .16, STONE)          # sill
    m.panel("glass", w, uc - .035, v + PN_H * .5, .07, PN_H * .5, .05, DARKG)      # mullion


def top_win(m, w, uc, ped):
    """Top storey window with alternating pediment."""
    u, v = uc - TP_W / 2, TP_V0
    m.panel("glass", w, u, v, TP_W, TP_H, .035, GLASS)
    m.block("plaster", w, u - .11, v - .05, .11, TP_H + .1, 0, .07, TRIM)
    m.block("plaster", w, u + TP_W, v - .05, .11, TP_H + .1, 0, .07, TRIM)
    m.block("plaster", w, u - .11, v + TP_H, TP_W + .22, .11, 0, .07, TRIM)
    if ped:
        pediment(m, w, u - .18, u + TP_W + .18, v + TP_H + .11, .4)
    else:
        m.block("plaster", w, u - .2, v + TP_H + .11, TP_W + .4, .09, 0, .1, TRIM)
        arch_band(m, "plaster", w, uc, v + TP_H + .1, TP_W / 2 + .18, .09, n=8, color=TRIM, n0=.02, n1=.09)
    m.block("stone", w, u - .17, v - .09, TP_W + .34, .09, .02, .13, STONE)


def rusticate(m, w, bays):
    """Continuous horizontal groove lines on the rusticated ground storey,
    broken only at the windows."""
    rows = np.arange(.32, GF_TOP - .3, .52)
    wins = sorted(((u0 + u1) / 2 - GF_W / 2 - .18, (u0 + u1) / 2 + GF_W / 2 + .18)
                  for (u0, u1) in bays)
    for v in rows:
        inwin = GF_V0 - .12 < v < GF_V0 + GF_H + .12
        segs, cur = [], .06
        for (a, b) in (wins if inwin else ()):
            if a > cur:
                segs.append((cur, a))
            cur = max(cur, b)
        if w.L - .06 > cur:
            segs.append((cur, w.L - .06))
        for (a, bb) in segs:
            if bb - a > .15:
                m.panel("flat", w, a, v, bb - a, .085, .03, WALL_D)


# ------------------------------------------------------------------ main
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    zg, z0 = b.zg, b.z0
    col_w = P.get("wall_color") or WALL
    trim = P.get("accent") or TRIM
    roof_c = P.get("roof_color") or ROOF
    ring1 = offset_ring(ring, -M1)
    ring2 = offset_ring(ring, -M2)
    terr = offset_ring(ring, 1.8)
    ze = zg + ZE
    ent_e = b.edges[ENT_I]
    ent_u = ent_e.get("at") or ent_e["len"] / 2

    # ================================================================ LOD 2
    if lod == 2:
        m.prism("flat", terr, z0, zg, top=False, color=BASE)
        m.polygon("flat", terr, zg, (), PAVE)
        m.prism("flat", ring, zg, ze, top=False, color=col_w)
        m.prism("flat", offset_ring(ring, CORNI), ze - .5, ze + .05, color=trim)
        for (ra, rb, za, zb) in ((ring, ring1, ze, ze + M1H), (ring1, ring2, ze + M1H, ze + M2H)):
            for i in range(len(ra)):
                j = (i + 1) % len(ra)
                m.quad("flat", (*ra[i], za), (*ra[j], za), (*rb[j], zb), (*rb[i], zb), roof_c)
        m.polygon("flat", ring2, ze + M2H + .02, (), roof_c)
        return

    # ================================================================ terrace
    m.prism("concrete", terr, z0, zg - .02, top=False, color=BASE)
    m.polygon("paving", terr, zg, (), PAVE)
    m.prism("kerb", terr, zg - .18, zg, top=False, color="#9d9587")
    if lod == 0:                                          # ashlar courses on the wall
        for i in range(len(terr)):
            wt = Wall(terr[i], terr[(i + 1) % len(terr)], z0, zg)
            if wt.L < 1.2:
                continue
            for v in np.arange(.5, zg - z0 - .35, .5):
                m.panel("flat", wt, .06, v, wt.L - .12, .07, .02, "#6b655a")

    if lod == 1:
        m.prism("plaster", ring, z0, ze, top=False, color=col_w)
        for i, ed in enumerate(b.edges):
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            w = Wall(p, q, zg, ze)
            if w.L < 2.4:
                continue
            n = max(1, round(w.L / 3.4))
            s = w.L / n
            for k in range(n):
                uc = (k + .5) * s
                if i == ENT_I and abs(uc - ent_u) < 2.6:
                    continue
                for (v0, hh, ww) in ((GF_V0, GF_H, GF_W), (PN_V0, PN_H + .7, PN_W), (TP_V0, TP_H, TP_W)):
                    m.panel("glass", w, uc - ww / 2, v0, ww, hh, .02, GLASS)
        m.prism("plaster", offset_ring(ring, CORNI), ze - .5, ze + .05, color=trim)
        for (ra, rb, za, zb) in ((ring, ring1, ze, ze + M1H), (ring1, ring2, ze + M1H, ze + M2H)):
            for i in range(len(ra)):
                j = (i + 1) % len(ra)
                m.quad("roof_metal", (*ra[i], za), (*ra[j], za), (*rb[j], zb), (*rb[i], zb), roof_c)
        m.polygon("roof_metal", ring2, ze + M2H + .02, (), ROOF_D)
        p, q = np.asarray(ring[ENT_I], float), np.asarray(ring[(ENT_I + 1) % len(ring)], float)
        w = Wall(p, q, zg, ze)
        u = min(max(ent_u, 2.8), w.L - 2.8)
        m.panel("door", w, u - ENT_W / 2, 0, ENT_W, 2.7, .05, DOOR)
        m.block("metal_dark", w, u - 2.3, 3.55, 4.6, .14, 0, 1.7, STEEL)
        return

    # ================================================================ walls (lod 0)
    for i, ed in enumerate(b.edges):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        w = Wall(p, q, zg, ze)
        if w.L < 1.2:
            continue
        side = side_of(ed["normal"])
        front = side == "front"
        pitch = 3.4 if side in ("front", "back") else 3.6
        n = max(1, round(w.L / pitch))
        s = w.L / n
        bays = [(k * s, (k + 1) * s) for k in range(n)]
        ops = []
        for k, (u0, u1) in enumerate(bays):
            uc = (u0 + u1) / 2
            if i == ENT_I and abs(uc - ent_u) < 2.6:
                continue
            ops.append(Opening(uc - GF_W / 2, GF_V0, GF_W, GF_H, .16))
            ops.append(Opening(uc - TP_W / 2, TP_V0, TP_W, TP_H, .16))
        m.wall("plaster", w, ops, col_w)
        for k, (u0, u1) in enumerate(bays):
            uc = (u0 + u1) / 2
            if i == ENT_I and abs(uc - ent_u) < 2.6:
                continue
            window(m, w, uc - GF_W / 2, GF_V0, GF_W, GF_H, lod=0, style="white",
                   r=rng(b.id, "win", i, k, 0))
            top_win(m, w, uc, ped=front and k % 2 == 0)
            if side in ("front", "back"):
                piano_win(m, w, uc)
                m.block("plaster", w, u0 - .2, GF_TOP + .1, .4, PN_TOP - GF_TOP - .35, 0, .08, trim)
                if front and k % 4 == 1:
                    balustrade(m, w, uc - .85, uc + .85, PN_V0 - .12)
        m.block("plaster", w, w.L - .2, GF_TOP + .1, .4, PN_TOP - GF_TOP - .35, 0, .08, trim)
        rusticate(m, w, bays)

    # ---- string courses and cornice (full ring)
    m.prism("plaster", offset_ring(ring, .1), zg + GF_TOP - .18, zg + GF_TOP + .12, color=trim)
    m.prism("plaster", offset_ring(ring, .12), zg + PN_TOP - .2, zg + PN_TOP + .12, color=trim)
    m.prism("plaster", offset_ring(ring, CORNI), ze - .5, ze + .06, color=trim)

    # ---- mansard roof
    zc = ze + .05
    for (ra, rb, za, zb) in ((ring, ring1, zc, zc + M1H), (ring1, ring2, zc + M1H, zc + M2H)):
        for i in range(len(ra)):
            j = (i + 1) % len(ra)
            m.quad("roof_metal", (*ra[i], za), (*ra[j], za), (*rb[j], zb), (*rb[i], zb), roof_c)
    m.polygon("roof_metal", ring2, zc + M2H + .02, (), ROOF_D)

    # ---- dormers on the front and back slopes
    for i, ed in enumerate(b.edges):
        side = side_of(ed["normal"])
        if side not in ("front", "back") or ed["len"] < 11:
            continue
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = (q - p) / np.linalg.norm(q - p)
        nrm = np.asarray(ed["normal"], float)
        nd = max(1, int(ed["len"] // 9))
        for k in range(nd):
            c = p + d * (ed["len"] * (k + .5) / nd) + nrm * (-.75)
            wd = 1.35
            pa = c - d * wd / 2 + nrm * .55
            qa = c + d * wd / 2 + nrm * .55
            dw = Wall(pa, qa, zc + .7, zc + 2.3)
            for (a, bb) in ((pa, pa - nrm * 1.3), (qa, qa - nrm * 1.3)):
                m.quad("plaster", (*a, zc + .7), (*bb, zc + .7), (*bb, zc + 2.3), (*a, zc + 2.3), trim)
            m.wall("plaster", dw, [Opening(.32, .55, .7, 1.1, .1)], trim)
            window(m, dw, .32, .55, .7, 1.1, lod=0, style="white", r=rng(b.id, "dorm", i, k))
            pediment(m, dw, -.05, wd + .05, 1.6 + .55, .5, n0=.02)

    # ---- chimneys on the ridge
    ctr = np.mean(ring, axis=0)
    for vi in (1, 5, 9, 13, 16):
        v = np.asarray(ring[vi % len(ring)], float)
        pos = v + (ctr - v) / np.linalg.norm(ctr - v) * 2.6
        m.box("plaster", (pos[0], pos[1], zc + M2H + .5), (.85, .85, 2.6), 0, trim)
        m.box("plaster", (pos[0], pos[1], zc + M2H + 1.85), (1.05, 1.05, .18), 0, trim)
        m.box("roof_metal", (pos[0], pos[1], zc + M2H + 2.0), (.5, .5, .2), 0, ROOF_D)

    # ================================================================ entrance
    p, q = np.asarray(ring[ENT_I], float), np.asarray(ring[(ENT_I + 1) % len(ring)], float)
    w = Wall(p, q, zg, ze)
    u = min(max(ent_u, 2.8), w.L - 2.8)
    DW, DH = ENT_W, 2.7                                    # arched portal
    m.panel("door", w, u - DW / 2, .02, DW, DH, .05, DOOR)
    arch_fan(m, "glass", w, u, DH, DW / 2, 8, DARKG, .05)
    m.block("stone", w, u - DW / 2 - .35, 0, .35, DH + .1, 0, .3, STONE)
    m.block("stone", w, u + DW / 2, 0, .35, DH + .1, 0, .3, STONE)
    arch_band(m, "stone", w, u, DH, DW / 2 + .01, .35, n=11, color=STONE, n0=.02, n1=.3)
    m.block("stone", w, u - DW / 2 - .55, DH + DW / 2 + .42, DW + 1.1, .3, 0, .16, TRIM)
    # steel + glass canopy with railing above (as in the photos)
    m.block("metal_dark", w, u - 2.3, 3.55, 4.6, .14, 0, 1.7, STEEL)
    m.panel("glass", w, u - 2.2, 3.69, 4.4, .85, 1.62, "#6d7d8a")
    for s in (-1, 1):
        top = w.at(u + s * 2.1, 0, 1.55)
        m.tube("metal", [[top[0], top[1], zg], [top[0], top[1], zg + 3.55]], .07, 6, STEEL)
    for k in range(9):
        uu = u - 2.2 + k * .55
        m.tube("metal", [w.at(uu, 3.69, 1.62), w.at(uu, 4.5, 1.62)], .025, 5, STEEL)
    m.tube("metal", [w.at(u - 2.25, 4.5, 1.62), w.at(u + 2.25, 4.5, 1.62)], .035, 5, STEEL)

    # ---- steps down from the terrace to the square
    mid = w.at(u, 0, 1.8)
    g = ground(mid[0] + w.n[0] * 3.5, mid[1] + w.n[1] * 3.5)
    ns = max(4, int((zg - g) / .17))
    rot = math.degrees(math.atan2(w.d[1], w.d[0]))
    for k in range(ns):
        top_z = zg - .17 * k
        c = w.at(u, 0, 1.8 + .3 * k + .15)
        hgt = max(.2, top_z - z0)
        m.box("concrete", (c[0], c[1], z0 + hgt / 2), (4.4, .3, hgt), rot, "#a59d8f")
    for s in (-1, 1):                                       # sloping cheek parapets
        nu = s * 2.35
        ntop = 4
        for k in range(0, ns, ntop):
            kk = min(k + ntop, ns)
            c = w.at(u + nu, 0, 1.8 + .3 * (k + kk) / 2)
            hgt = zg - (zg - .17 * kk) + .8                       # top follows steps + .8 m rail
            m.box("concrete", (c[0], c[1], zg + .8 - hgt / 2), (.26, .3 * (kk - k) + .04, hgt), rot, BASE)

    # ---- broad ornamental stair on the front (edge 3), as across the boulevard
    ei = 3
    pp, qq = np.asarray(ring[ei], float), np.asarray(ring[(ei + 1) % len(ring)], float)
    ws = Wall(pp, qq, zg, zg + 4)
    us = ws.L / 2
    smid = ws.at(us, 0, 0)
    sg = ground(smid[0] + ws.n[0] * 4.0, smid[1] + ws.n[1] * 4.0)
    if zg - sg > .25:
        ns2 = int((zg - sg) / .17)
        rot2 = math.degrees(math.atan2(ws.d[1], ws.d[0]))
        for k in range(ns2):
            c = ws.at(us, 0, 1.8 + .3 * k + .15)
            hgt = max(.2, zg - .17 * k - z0)
            m.box("concrete", (c[0], c[1], z0 + hgt / 2), (9.5, .3, hgt), rot2, "#a59d8f")
        for s in (-1, 1):                                   # sloping cheek parapets
            nu = s * 4.9
            for k in range(0, ns2, 4):
                kk = min(k + 4, ns2)
                c = ws.at(us + nu, 0, 1.8 + .3 * (k + kk) / 2)
                hgt = .17 * kk + .8
                m.box("concrete", (c[0], c[1], zg + .8 - hgt / 2), (.26, .3 * (kk - k) + .04, hgt), rot2, BASE)

    # ---- flag poles on the terrace
    for ei, fr in ((3, .07), (7, .5)):
        pp, qq = np.asarray(ring[ei], float), np.asarray(ring[(ei + 1) % len(ring)], float)
        ww = Wall(pp, qq, zg, zg + 1)
        uu = b.edges[ei]["len"] * fr
        c0 = ww.at(uu, 0, 1.1)
        m.tube("metal", [[c0[0], c0[1], zg], [c0[0], c0[1], zg + 6.2]], .06, 6, "#c9ccd0")
        zt = zg + 5.9
        for k, fc in enumerate(FLAG):
            m.quad("fabric", ww.at(uu - .9, zt - .4 - k * .4, 1.12),
                   ww.at(uu + .9, zt - .4 - k * .4, 1.12),
                   ww.at(uu + .9, zt - k * .4, 1.12),
                   ww.at(uu - .9, zt - k * .4, 1.12), fc)