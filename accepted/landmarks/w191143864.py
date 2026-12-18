"""w191143864 — office tower SE of The Mall, cell c48_-2 (26 levels, 75 m).

No photos of this building exist, so the design is the standard Sofia 2000s
office idiom the rest of the district uses: a faceted prism following the real
8-point zigzag outline, blue-green curtain wall with concrete spandrel bands
per floor, thin continuous mullions, a darker glazed lobby at the bottom,
flat roof with parapet, plant box and mast.  The POI puts Hitachi Solutions
Europe on level 26, so the parapet band on the street-facing wall carries a
red "Hitachi" name sign (block letters, data-backed - no invented logo).

The zigzag ring gives the tower its recognisable silhouette: two long parallel
flanks (e0/e2) joined by a folded return at the SE and NW ends.  Sizes are
named constants; wall-local frame u along the wall, v up from b.z0.
"""
import math
import numpy as np
from ks import Wall

# ---- palette (muted, dusty - a 2000s office tower)
CONC    = "#c7c1b2"     # concrete spandrel / piers
CONC_D  = "#a9a496"     # shaded concrete, plinth
GLASS   = "#5d6d7a"     # blue-green office glass
GLASS_D = "#2f3a44"     # lobby glass (darker)
SPAND   = "#39434d"     # dark spandrel panel behind the ribbon glass
METAL   = "#565a5e"     # mullions, frames
METAL_D = "#33363a"     # coping, mast, sign board
ROOF    = "#57544c"     # bitumen roof
HITACHI = "#b03a30"     # muted brand red for the name sign
MIXED   = "#8b9096"     # lod2: one flat colour

GFH    = 4.2            # lobby height above zg
FLOORS = 25             # upper floors above the lobby
PIER   = 0.6            # corner pier width
MULL   = 2.4            # mullion spacing target, m
BAND   = 1.95           # glass band height per floor
PARA   = 1.1            # parapet height


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ---------------------------------------------------------------- block letters
GLYPHS = {
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "i": [(2, 0, 3, 5), (1.5, 5.5, 3.5, 7)],
    "t": [(1.5, 2, 3.5, 7), (0.5, 2, 4.5, 3)],
    "a": [(0, 0, 4, 1), (0, 1, 1, 4), (3, 0, 4, 5), (1, 3, 4, 4), (1, 4, 3, 5)],
    "c": [(0, 1, 4, 2), (0, 1, 1, 4), (0, 4, 4, 5)],
}
ADV = 5.4


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for (u0, v0, u1, v1) in g:
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in
                               ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b["ring"]]
    N = len(ring)
    zt = z1                                   # eaves 68.98
    ws = [Wall(ring[i], ring[(i + 1) % N], z0, zt) for i in range(N)]
    uh = (z1 - zg - GFH) / FLOORS             # upper floor height

    # ---- lod 2: one flat prism
    if lod == 2:
        m.prism("flat", ring, z0, zt, [], top=True, color=MIXED)
        return

    # ---- per-floor glass tint jitter, same order for lod0/lod1
    jit = [[.94 + .12 * r.random() for _ in range(max(1, int(w.L / MULL)))]
           for w in ws for f in range(FLOORS)]

    if lod == 1:
        m.prism("concrete", ring, z0, zt, [], top=True, color=CONC, top_color=ROOF)
        for wi, w in enumerate(ws):
            nb = max(1, int(w.L / MULL))
            bay = w.L / nb
            # lobby band
            m.panel("plastic", w, .3, zg - z0 + .1, w.L - .6, GFH - .5, .05, GLASS_D)
            for f in range(FLOORS):
                v0 = zg - z0 + GFH + f * uh + .5
                m.panel("concrete", w, 0, v0 - .45, w.L, uh - .05, .03, _tint(SPAND, .9 + .2 * r.random()))
                m.panel("glass", w, .15, v0, w.L - .3, BAND - .1, .06, _tint(GLASS, jit[wi * FLOORS + f][0]))
            m.block("concrete", w, 0, zt - z0 - PARA, w.L, PARA, 0, .14, CONC_D)
        # name sign board + letters on the street wall e0
        w = ws[0]
        tw = text_width("Hitachi", 1.1)
        u0 = (w.L - tw) / 2
        v0 = zt - z0 - PARA - 1.7
        m.block("flat", w, u0 - .5, v0 - .3, tw + 1.0, 1.7, 0, .08, "#e8e4da")
        block_text(m, w, u0, v0, "Hitachi", 1.1, HITACHI, .10, depth=.10)
        return

    # ============================== lod 0 ==============================
    # ---- walls: concrete, piers, lobby, ribbon glass per floor
    for wi, w in enumerate(ws):
        m.wall("concrete", w, color=CONC)
        m.panel("concrete", w, 0, 0, w.L, zg - z0, .02, CONC_D)          # plinth below ground line
        m.block("concrete", w, 0, 0, PIER, zt - z0, 0, .10, _tint(CONC, 1.06))
        m.block("concrete", w, w.L - PIER, 0, PIER, zt - z0, 0, .10, _tint(CONC, 1.06))
        # lobby: dark glass + door + slim canopy
        lv = zg - z0
        m.panel("plastic", w, PIER, lv + .1, w.L - 2 * PIER, GFH - .4, .05, GLASS_D)
        nb = max(1, int((w.L - 2 * PIER) / MULL))
        for k in range(1, nb):
            m.panel("metal", w, PIER + k * (w.L - 2 * PIER) / nb - .05, lv + .1, .10, GFH - .4, .10, METAL)
        if w.L > 8:
            uc = w.L / 2
            m.panel("plastic", w, uc - 1.3, lv + .1, 2.6, 2.6, .12, "#46535d")
            m.block("metal_dark", w, uc - 2.0, lv + 3.0, 4.0, .16, 0, 1.2, METAL_D)
        # upper floors: spandrel + glass band + shadow lines + mullions
        for f in range(FLOORS):
            v0 = lv + GFH + f * uh + .5
            m.panel("concrete", w, PIER - .1, v0 - .55, w.L - 2 * PIER + .2, uh - .15, .03, _tint(SPAND, .88 + .16 * r.random()))
            for k in range(nb):
                u0 = PIER + k * (w.L - 2 * PIER) / nb
                bw = (w.L - 2 * PIER) / nb
                m.panel("glass", w, u0 + .06, v0, bw - .12, BAND - .1, .06,
                        _tint(GLASS, jit[wi * FLOORS + f][k]))
            m.panel("metal_dark", w, PIER, v0 - .12, w.L - 2 * PIER, .12, .08, METAL_D)
            m.panel("metal_dark", w, PIER, v0 + BAND, w.L - 2 * PIER, .12, .08, METAL_D)
        for k in range(1, nb):
            m.panel("metal", w, PIER + k * (w.L - 2 * PIER) / nb - .045, lv + GFH, .09, zt - lv - GFH - PARA, .11, METAL)
        # parapet + coping
        m.block("concrete", w, 0, zt - z0 - PARA, w.L, PARA, 0, .12, CONC)
        m.block("metal", w, 0, zt - z0 - PARA - .06, w.L, .10, 0, .16, METAL)

    # ---- roof: bitumen, plant box, mast, AC units
    m.polygon("roof_bitumen", ring, zt, color=ROOF)
    wA = ws[0]
    pb = wA.at(wA.L * .5, 0, -12.0)
    m.box("concrete", (pb[0], pb[1], zt + 1.1), (9.0, 6.0, 2.2), wA.angle, CONC_D)
    ms = wA.at(wA.L * .5 + 6.0, 0, -8.0)
    m.tube("metal_dark", [(ms[0], ms[1], zt + 1.5), (ms[0], ms[1], zt + 9.5)], .09, 6, METAL_D)
    for au, an in ((7.0, -16.0), (6.2, -20.0), (-8.0, -14.0)):
        ap = wA.at(au, 0, an)
        m.box("metal", (ap[0], ap[1], zt + .55), (1.5, 1.1, 1.1), wA.angle, METAL)

    # ---- Hitachi name sign on the street-facing wall (e0, road_dist 6 m)
    w = ws[0]
    h = 1.15
    tw = text_width("Hitachi", h)
    u0 = (w.L - tw) / 2
    v0 = zt - z0 - PARA - 1.75
    m.block("flat", w, u0 - .6, v0 - .35, tw + 1.2, h + .7, 0, .09, "#e8e4da")
    block_text(m, w, u0, v0, "Hitachi", h, HITACHI, .11, depth=.12)