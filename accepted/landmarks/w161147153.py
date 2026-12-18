"""Inter Expo Center (bul. Tsarigradsko shose 147, 2010): the exhibition centre of the
7th kilometre. Two storeys of pale-grey panelled exhibition hall running along the
boulevard in a zig-zag, a blue trim on its roof edge, rows of small square windows and
shop glazing at street level, and above the middle of the front a five-storey office
block of blue glass with light-grey spandrels and panel piers, its front corner chamfered.
Red IEC letters stand on the roof, the red name "Интер Експо Център / INTER EXPO CENTER"
runs along the band above the columned glass entrance.

Params: wall_color, wall_color2, accent, roof_color."""
import math
import numpy as np
from ks import Wall
from arch.utility import _ccw, _tint

PANEL = "#d2d3ce"        # pale grey composite panels of the hall
PANEL_D = "#b7b8b3"
GLASS = "#5d8cb4"        # blue office glass
GLASS_D = "#41678c"
SPAND = "#dededa"        # spandrel bands of the curtain wall
MULL = "#494f56"         # mullion steel
TRIM = "#2e7ab8"         # the azure roof-edge trim
PARAP = "#c0c1bc"
RED = "#c3272b"          # IEC red
CONC = "#b5b1a8"
ROOF = "#a9aaa5"

UP_ID = "w392619013"
HALL_H = 9.6             # hall eaves above zg
BLK_TOP = 29.5           # top of the office block above zg (data part height)
GF0, GF1 = 0.4, 3.7      # street glazing
WR0, WR1 = 4.7, 6.7      # small window row
TB0, TB1 = 7.0, 9.0      # name band


# ------------------------------------------------------------------ block letters
GLYPHS = {
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 1.3), (1, 0), (5, 5.7), (4, 7)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 4.6, 7), (4.6, 4.4, 5.6, 7), (4.1, 3.4, 5.1, 4.4), (1, 3.4, 4.6, 4.4)],
    "К": [(0, 0, 1, 7), [(1, 3.2), (1, 4.4), (5, 7), (3.9, 7)], [(1, 2.6), (1, 3.8), (5, 0), (3.9, 0)]],
    "С": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1), (4, 5.6, 5, 7), (4, 0, 5, 1.4)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "Ц": [(0, 0, 1, 7), (3.2, 0, 4.2, 7), (0, 0, 4.2, 1), (3.8, -1.6, 4.8, 0.2)],
    "Ъ": [(0, 5.9, 0.9, 7), (0, 0, 1, 7), (1, 6, 4.3, 7), (3.9, 4.6, 4.9, 7), (3.5, 3.6, 4.5, 4.6), (1, 3.6, 4.3, 4.6), (4, 0, 5, 7)],
    "I": [(2, 0, 3, 7)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 5.7), (1, 7), (5, 1.3), (4, 0)]],
    "X": [[(0, 6), (1.3, 7), (5, 1), (3.7, 0)], [(0, 0), (1.3, 0), (5, 6), (3.7, 7)]],
    # latin look-alikes used by "INTER EXPO CENTER" and the roof "IEC"
    "C": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1), (4, 5.6, 5, 7), (4, 0, 5, 1.4)],
    "E": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "P": [(0, 0, 1, 7), (1, 6, 4.6, 7), (4.6, 4.4, 5.6, 7), (4.1, 3.4, 5.1, 4.4), (1, 3.4, 4.6, 4.4)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "O": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "R": [(0, 0, 1, 7), (1, 6, 4.6, 7), (4.6, 4.4, 5.6, 7), (4.1, 3.4, 5.1, 4.4),
          (1, 3.4, 4.6, 4.4), [(3.6, 0.0), (4.6, 0.0), (5.2, 3.4), (4.2, 3.4)]],
    " ": [],
}
ADV = 6.0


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


def block_text(m, w, u, v, text, h, color, n=0.0, depth=.10):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, "flat", w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ------------------------------------------------------------------ helpers
def hull(ring):
    """Convex hull (monotone chain) of the office-block ring, CCW."""
    pts = sorted(set(tuple(p) for p in ring))

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _scaled(ring, off):
    c = np.mean(np.asarray(ring, float), axis=0)
    a = np.asarray(ring, float)
    d = a - c
    L = np.hypot(d[:, 0], d[:, 1])
    return [tuple(c + d[i] / L[i] * (L[i] + off)) for i in range(len(a))]


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    pc = P.get("wall_color") or PANEL
    gc = P.get("accent") or GLASS
    rc = P.get("roof_color") or ROOF
    parts = {p["id"]: p for p in b["parts"]}
    ring = _ccw(b["ring"])
    up = hull(parts[UP_ID]["ring"])

    if lod == 2:
        m.prism("flat", ring, z0, zg + HALL_H, color=pc, top_mat="flat", top_color=rc)
        m.prism("flat", up, zg + HALL_H, zg + BLK_TOP, color=_tint(gc, .8), top_mat="flat", top_color=PARAP)
        return

    # ------------------------------------------------------------------ hall
    ws = [(i, Wall(ring[i], ring[(i + 1) % len(ring)], z0, zg + HALL_H)) for i in range(len(ring))]
    gv = zg - z0                      # wall v is measured from b.z0, floors from zg
    # the front wall: the one on the boulevard under the office block (ring pts 5-6)
    tgt = np.array([(8730.69 + 8759.12) / 2, (-3141.53 - 3174.77) / 2])
    fi = min(range(len(ws)), key=lambda i: np.hypot(*( (ws[i][1].p + ws[i][1].q) / 2 - tgt)))
    fw = ws[fi][1]
    n_f = np.array([fw.d[1], -fw.d[0]])       # outward normal of the front wall

    for i, w in ws:
        m.wall("concrete_panel", w, color=pc)
        if w.L < 1.2:
            continue
        n_w = np.array([w.d[1], -w.d[0]])
        facing = n_w @ n_f > .5               # only the boulevard-facing walls get shopfronts
        if facing:
            # street-level shop glazing
            m.panel("glass_shop", w, .3, gv + GF0, w.L - .6, GF1 - GF0, .02, _tint(gc, .8))
            nb = max(1, int((w.L - .6) // 1.7))
            for k in range(nb + 1):
                u = .3 + k * (w.L - .6) / nb
                m.block("metal_dark", w, u - .04, gv + GF0, .08, GF1 - GF0, .02, .07, MULL)
            m.block("metal_dark", w, .3, gv + GF1, w.L - .6, .12, .02, .08, MULL)
            # continuous white awning over the shops
            if w.L > 6:
                m.block("plastic", w, .2, gv + GF1 + .05, w.L - .4, .18, 0, 1.35, "#d6d7d2")
            # row of small square windows
            nw = max(1, round((w.L - 2) / 3.4))
            s = (w.L - 2) / nw
            if s > 1.2:
                for k in range(nw):
                    u = 1 + (k + .5) * s
                    if i == fi and abs(u - fw.L / 2) < 9.5:
                        continue                                   # entrance zone
                    m.panel("glass", w, u - .85, gv + WR0, 1.7, WR1 - WR0, .03, _tint(gc, .75))
                    m.block("plaster", w, u - .95, gv + WR0 - .12, 1.9, .12, .02, .06, PANEL_D)
        # azure roof-edge trim
        m.panel("metal", w, 0, gv + HALL_H - .6, w.L, .6, .04, TRIM)

    # ------------------------------------------------------------------ entrance (front wall)
    w = fw
    uc = w.L / 2
    hw = 8.0
    m.panel("glass", w, uc - hw, gv, 2 * hw, 5.6, .05, _tint(gc, .9))
    for k in range(-4, 5):
        m.block("metal_dark", w, uc + k * 1.8 - .05, gv, .1, 5.6, .05, .12, MULL)
    for k in (-3, -1.5, 0, 1.5, 3):                             # columns in front
        p = w.at(uc + k * 2.6, 0, 0)
        m.tube("concrete", [(p[0], p[1], z0), (p[0], p[1], zg + 5.2)], .38, 8, PANEL_D)
    m.block("concrete", w, uc - hw - 1.5, gv + 5.2, 2 * hw + 3, .35, 0, 2.6, "#c8c9c4")   # canopy
    # blue bridge railing in front
    p0, p1 = w.at(uc - 9, 0, 3.4), w.at(uc + 9, 0, 3.4)
    m.tube("metal", [(p0[0], p0[1], zg + 1.1), (p1[0], p1[1], zg + 1.1)], .05, 4, TRIM)
    m.tube("metal", [(p0[0], p0[1], zg + .6), (p1[0], p1[1], zg + .6)], .04, 4, TRIM)
    for k in range(10):
        m.block("metal", w, uc - 9 + k * 2 - .03, gv, .06, 1.1, 3.35, 3.45, TRIM)
    # flags
    for k in (-6.5, 0, 6.5):
        p = w.at(uc + k, 0, 2.2)
        m.tube("metal", [(p[0], p[1], zg), (p[0], p[1], zg + 7.4)], .05, 4, "#c9cac6")
        if k == 0:
            stripes = ("#efece2", "#3f7d46", "#bf2823")
        else:
            stripes = ("#efece2", "#0a3a7a", "#efece2")
        for j, c in enumerate(stripes):
            m.panel("plastic", w, uc + k + .06, gv + 7.0 - j * .35, 1.5, .35, 2.2, c)
    # red name band
    if lod == 0:
        t1 = "ИНТЕР ЕКСПО ЦЕНТЪР"
        t2 = "INTER EXPO CENTER"
        w1u, w2u = text_width(t1, 1.0), text_width(t2, 1.0)     # per 1 m of height
        h = min(1.45, (w.L - 3.4) / (w1u + w2u))
        w1, w2 = w1u * h, w2u * h
        gap = 3.0
        x0 = (w.L - w1 - w2 - gap) / 2
        block_text(m, w, x0, gv + TB0 + .55, t1, h, RED, n=.06, depth=.12)
        block_text(m, w, x0 + w1 + gap, gv + TB0 + .55, t2, h, RED, n=.06, depth=.12)

    # ------------------------------------------------------------------ office block on top
    bw = [(i, Wall(up[i], up[(i + 1) % len(up)], zg + HALL_H, zg + BLK_TOP)) for i in range(len(up))]
    for i, w in bw:
        m.wall("concrete_panel", w, color=PANEL_D)
        nf = 5
        fh = (BLK_TOP - HALL_H - 2.3) / nf
        for f in range(nf):
            v0 = f * fh
            m.panel("glass_curtain", w, 0, v0 + .55, w.L, fh - .55, .03, gc)
            m.panel("concrete_panel", w, 0, v0, w.L, .55, .06, SPAND)
        nm = max(1, int(w.L // 1.7))
        for k in range(nm + 1):
            u = k * w.L / nm
            m.block("metal_dark", w, u - .04, 0, .08, nf * fh, .04, .09, MULL)
        if w.L > 18:                                             # light piers divide the glass
            for k in (1, 2, 3):
                u = w.L * k / 4
                m.block("concrete_panel", w, u - .9, 0, 1.8, nf * fh + .2, .05, .16, PANEL)
        m.panel("concrete_panel", w, 0, nf * fh, w.L, BLK_TOP - HALL_H - nf * fh, .05, PARAP)
        n_w = np.array([w.d[1], -w.d[0]])
        if n_w @ n_f > .5 and w.L > 6:                       # blue sunshade fins at the base
            nfins = max(1, round((w.L - 4) / 3.5))
            for k in range(nfins):
                u = 2 + (k + .5) * (w.L - 4) / nfins
                m.block("metal", w, u - .7, .8, 1.4, .22, 0, .7, TRIM)
    # panel piers at the changed-direction corners
    a = np.asarray(up, float)
    for i in range(len(a)):
        d0 = a[i] - a[i - 1]
        d1 = a[(i + 1) % len(a)] - a[i]
        ang = math.degrees(abs(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0 @ d1)))
        if ang > 12:
            rot = math.degrees(math.atan2(d1[1], d1[0]))
            m.box("concrete_panel", (a[i][0], a[i][1], zg + (HALL_H + BLK_TOP) / 2),
                  (1.5, 1.5, BLK_TOP - HALL_H), rot, PANEL)
    m.polygon("flat", up, zg + BLK_TOP - 1.2, color=ROOF)

    # roof IEC letters, facing the boulevard and the west end: two sets
    a = np.asarray(up, float)
    scores = []
    for i in range(len(a)):
        dd = a[(i + 1) % len(a)] - a[i]
        dd = dd / np.hypot(dd[0], dd[1])
        scores.append((dd[1] * n_f[0] - dd[0] * n_f[1], i, dd))
    scores.sort(key=lambda t: -t[0])
    for (s, bi, dd0), hh in zip(scores[:2], (4.0, 3.4)):
        mid = (a[bi] + a[(bi + 1) % len(a)]) / 2
        n2 = np.array([dd0[1], -dd0[0]])
        dd = dd0 if dd0 @ np.array([-n2[1], n2[0]]) > 0 else -dd0
        w0 = Wall(tuple(mid - dd * 6), tuple(mid + dd * 6), zg + BLK_TOP, zg + BLK_TOP + .1)
        wt = 3 * 6 * hh / 7.0
        u0 = (12 - wt) / 2
        block_text(m, w0, u0, .5, "IEC", hh, RED, n=0, depth=.3)
        m.block("metal_dark", w0, u0 + .6, -1.4, 1.4, 1.5, 0, .35, MULL)
        m.block("metal_dark", w0, u0 + wt - 2.0, -1.4, 1.4, 1.5, 0, .35, MULL)
    # roof kit
    m.box("concrete_panel", (8770, -3126, zg + BLK_TOP + .5), (10, 6, 2.0), 40, PANEL_D)
    m.box("metal", (8752, -3151, zg + BLK_TOP + .5), (5, 3, 1.6), -50, "#9a9b96")

    if lod == 0:
        # advertising boards along the plain (non-facing) side walls
        for i, w in ws:
            if i == fi or w.L < 60:
                continue
            n_w = np.array([w.d[1], -w.d[0]])
            if n_w @ n_f > .5:
                continue
            for k in range(3):
                u = 8 + k * (w.L - 20) / 2
                c = ("#3f6f9f", "#7a8f3f", "#a04a3a")[k]
                m.panel("plastic", w, u, gv + .6, min(12, w.L / 4), 2.2, .05, _tint(c, .9))