"""Capital Fort Business Center (bul. Tsarigradsko shose 90), the tower that has stood
under construction since ~2010: modelled AS A CONSTRUCTION SITE, the way the 2020 photo
shows it - a bare reinforced-concrete frame of slab edges and columns, the core running
a few metres ahead of it, two tower cranes on top, and the low-rise wings of the
complex still only as concrete shell. No glass, no cladding: dusty board-formed
concrete, a little rust on the formwork, grey sky on the slabs.

Parts used (from the data): w389111541 the 28-floor tower, w343902196 the 9-floor
wing, w651719761 the 2-floor base over the whole plot.

Params: wall_color, wall_color2, accent."""
import math
import numpy as np
from ks import rng
from arch.utility import _ccw, _tint

CONC = "#b0aca0"          # dusty board-formed concrete
CONC_D = "#98948a"        # shaded / older pours
CONC_L = "#c2beb2"        # fresh slab tops
CORE = "#a09c92"
STEEL = "#6d8296"         # crane steel, faded blue-grey (photo)
STEEL_D = "#52687a"
RUST = "#8a6a4d"

TOWER_ID, WING_ID, BASE_ID = "w389111541", "w343902196", "w651719761"
NF_T, H_T = 28, 98.9      # tower floors and eaves above zg (data: 28 levels, 98.9 m)
NF_W, H_W = 9, 26.6       # wing
NF_B, H_B = 2, 6.3        # base


# ------------------------------------------------------------------ helpers
def _scaled(ring, off):
    """Ring pushed `off` metres outwards (approximated by scaling about the centroid)."""
    c = np.mean(np.asarray(ring, float), axis=0)
    a = np.asarray(ring, float)
    d = a - c
    L = np.hypot(d[:, 0], d[:, 1])
    return [tuple(c + d[i] / L[i] * (L[i] + off)) for i in range(len(a))]


def _box(m, x, y, z0, z1, sx, sy, rot, color, mat="concrete"):
    m.box(mat, (x, y, (z0 + z1) / 2), (sx, sy, z1 - z0), rot, color)


def _crane(m, x, y, zbase, ztop, jib, dir_deg, lod):
    """Tower crane: lattice mast, jib with counter-jib and weight, apex and ties."""
    th = math.radians(dir_deg)
    ca, sa = math.cos(th), math.sin(th)

    def P(lw, n):           # lw along jib, n across, z
        return (x + lw * ca - n * sa, y + lw * sa + n * ca, z)

    def pt(lw, n, z):
        return (x + lw * ca - n * sa, y + lw * sa + n * ca, z)

    z = zbase
    M = "metal"
    col = STEEL
    if lod == 0:
        # lattice mast: 4 chords + rings every 4 m
        w = 1.05
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            m.tube(M, [pt(sx * w, sy * w, z), pt(sx * w, sy * w, ztop)], .22, 4, col)
        nl = int((ztop - z) // 4)
        for k in range(nl + 1):
            zz = z + k * 4
            if zz > ztop:
                break
            m.tube(M, [pt(-w, -w, zz), pt(w, -w, zz), pt(w, w, zz), pt(-w, w, zz), pt(-w, -w, zz)], .12, 4, col)
        jz = ztop
    else:
        _box(m, x, y, z, ztop, 2.1, 2.1, dir_deg, col, mat="metal")
        jz = ztop
    # slew + cab
    m.box(M, (x, y, jz + .9), (2.6, 2.6, 1.8), dir_deg, col)
    m.box(M, (x + 2.2 * ca + 1.6 * -sa, y + 2.2 * sa + 1.6 * ca, jz + .6), (1.6, 1.6, 1.5), dir_deg, STEEL_D)
    # jib: bottom chord + top chord + a few verticals
    if lod == 0:
        for n in (-.8, .8):
            m.tube(M, [pt(1.5, n, jz + .4), pt(jib, n * .3, jz + .4)], .17, 4, col)
            m.tube(M, [pt(1.5, n, jz + 2.6), pt(jib * .55, n * .15, jz + 1.1)], .12, 4, col)
        nk = int(jib // 4)
        for k in range(nk + 1):
            lw = 2 + k * 4
            if lw > jib:
                break
            h = 2.6 - 1.5 * (lw / jib)
            m.tube(M, [pt(lw, .8 - .5 * lw / jib, jz + .4), pt(lw, .8 - .5 * lw / jib, jz + .4 + h)], .08, 4, col)
        # counter jib + weight
        m.tube(M, [pt(-1.5, .8, jz + .4), pt(-13, .8, jz + .4)], .14, 4, col)
        m.tube(M, [pt(-1.5, -.8, jz + .4), pt(-13, -.8, jz + .4)], .14, 4, col)
        m.box(M, (pt(-11.5, 0, jz + .4)[0], pt(-11.5, 0, jz + .4)[1], jz - .8), (3.2, 2.2, 2.6), dir_deg, "#8d8a82")
        # apex + ties
        m.tube(M, [pt(0, 0, jz + 2.6), pt(0, 0, jz + 8.5)], .12, 4, col)
        for lw in (jib * .5, jib * .85):
            m.tube(M, [pt(0, 0, jz + 8.2), pt(lw, .25, jz + 1.6)], .07, 4, col)
        m.tube(M, [pt(0, 0, jz + 8.2), pt(-11, .5, jz + .6)], .07, 4, col)
    else:
        m.box(M, (pt(jib / 2, 0, jz + 1)[0], pt(jib / 2, 0, jz + 1)[1], jz + 1), (jib, 1.6, 1.4), dir_deg, col)
        m.box(M, (pt(-7, 0, jz + .6)[0], pt(-7, 0, jz + .6)[1], jz + .6), (12, 1.6, 1.2), dir_deg, col)
        m.box(M, (pt(-11.5, 0, jz - .4)[0], pt(-11.5, 0, jz - .4)[1], jz - .4), (3, 2, 2.2), dir_deg, "#8d8a82")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    wc = P.get("wall_color") or CONC
    cc = P.get("wall_color2") or CORE
    ac = P.get("accent") or STEEL
    parts = {p["id"]: p for p in b["parts"]}
    T = _ccw(parts[TOWER_ID]["ring"])
    W = _ccw(parts[WING_ID]["ring"])
    B = _ccw(parts[BASE_ID]["ring"])

    if lod == 2:
        m.prism("flat", B, z0, zg + H_B, color=_tint(wc, .95), top_mat="flat", top_color=_tint(wc, .9))
        m.prism("flat", W, z0, zg + H_W, color=wc, top_mat="flat", top_color=_tint(wc, .9))
        m.prism("flat", T, z0, zg + H_T, color=_tint(wc, 1.05), top_mat="flat", top_color=_tint(wc, .9))
        return

    # ------------------------------------------------------------------ base: 2-floor open frame
    fh_b = H_B / NF_B
    for f in range(NF_B + 1):
        zb = zg + f * fh_b
        m.prism("concrete", _scaled(B, .15), zb, zb + .4, color=_tint(wc, .95 if f else .88))
    ab = np.asarray(B, float)
    if lod == 0:
        for i in range(len(ab)):
            p, q = ab[i], ab[(i + 1) % len(ab)]
            d = q - p
            L = math.hypot(*d)
            if L < 3:
                continue
            n = max(1, round(L / 4.5))
            rot = math.degrees(math.atan2(d[1], d[0]))
            for f in range(NF_B):
                zb = zg + f * fh_b + .4
                for k in range(n):
                    t = (k + .5) / n
                    cx, cy = p + d * t
                    _box(m, cx, cy, zb, zb + fh_b - .4 + .02, .45, .45, rot, _tint(wc, r.uniform(.9, 1.05)))
        m.prism("concrete", _scaled(B, .18), zg + H_B, zg + H_B + .5, color=_tint(wc, .85))   # parapet
        c = np.mean(np.asarray(B, float), axis=0)
        m.box("concrete", (c[0] + 20, c[1] - 8, zg + H_B + .8), (6, 4, 1.6), 30, CONC_D)      # roof kit
        m.box("metal", (c[0] - 25, c[1] + 6, zg + H_B + .7), (4, 3, 1.4), -15, STEEL_D)

    # ------------------------------------------------------------------ wing: 9-floor open frame
    fh_w = H_W / NF_W
    for f in range(NF_W + 1):
        zb = zg + f * fh_w
        m.prism("concrete", _scaled(W, .12), zb, zb + .38, color=_tint(wc, 1.0 if f else .9))
    if lod == 0:
        a = np.asarray(W, float)
        for i in range(len(a)):
            p, q = a[i], a[(i + 1) % len(a)]
            d = q - p
            L = math.hypot(*d)
            n = max(1, round(L / 4.2))
            rot = math.degrees(math.atan2(d[1], d[0]))
            for k in range(n):
                t = (k + .5) / n
                cx, cy = p + d * t
                _box(m, cx, cy, zg + .38, zg + H_W - .1, .45, .45, rot, _tint(wc, r.uniform(.92, 1.05)))
    elif lod == 1:
        a = np.asarray(W, float)
        for i in range(len(a)):
            p, q = a[i], a[(i + 1) % len(a)]
            d = q - p
            L = math.hypot(*d)
            n = max(1, round(L / 8.4))
            rot = math.degrees(math.atan2(d[1], d[0]))
            for k in range(n):
                t = (k + .5) / n
                cx, cy = p + d * t
                _box(m, cx, cy, zg + .38, zg + H_W - .1, .45, .45, rot, wc)

    # ------------------------------------------------------------------ tower: 28-floor open frame
    fh = H_T / NF_T
    Ts = _scaled(T, .25)
    for f in range(NF_T + 1):
        zb = zg + f * fh
        m.prism("concrete", Ts, zb, zb + .45, color=_tint(wc, 1.0 if f % 2 else .95))
    a = np.asarray(T, float)
    if lod == 0:
        for i in range(len(a)):
            p, q = a[i], a[(i + 1) % len(a)]
            d = q - p
            L = math.hypot(*d)
            n = max(1, round(L / 4.3))
            rot = math.degrees(math.atan2(d[1], d[0]))
            for f in range(NF_T):
                zb = zg + f * fh + .45
                for k in range(n):
                    t = (k + .5) / n
                    cx, cy = p + d * t
                    _box(m, cx, cy, zb, zb + fh - .43, .62, .62, rot,
                         _tint(wc, r.uniform(.95, 1.05)) if f % 5 else _tint(CONC_D, 1.0))
    # core: rises ahead of the slabs, unfinished
    c = np.mean(np.asarray(T, float), axis=0)
    m.box("concrete", (c[0], c[1], (z0 + zg + H_T + 2.5) / 2), (11, 15, zg + H_T + 2.5 - z0),
          math.degrees(math.atan2(a[1][1] - a[0][1], a[1][0] - a[0][0])) - 90, cc)
    if lod == 0:
        # unfinished top: column stubs and a couple of forms
        for i in range(len(a)):
            p, q = a[i], a[(i + 1) % len(a)]
            d = q - p
            L = math.hypot(*d)
            n = max(1, round(L / 8.6))
            rot = math.degrees(math.atan2(d[1], d[0]))
            for k in range(n):
                t = (k + .5) / n
                cx, cy = p + d * t
                _box(m, cx, cy, zg + H_T, zg + H_T + r.uniform(.7, 1.3), .55, .55, rot, CONC_D)
        m.box("concrete", (c[0] - 6, c[1] + 4, zg + H_T + 2.9), (5, 3.4, .8), 20, _tint(CONC_D, .95))
        m.box("metal_dark", (c[0] + 5, c[1] - 5, zg + H_T + 2.8), (2.4, 1.8, .6), -30, STEEL_D)

    # ------------------------------------------------------------------ cranes
    tc = c
    _crane(m, 8770.9, -3380.6, zg, zg + H_T + 16, 45, -35, lod)
    if lod == 0:
        # the smaller second crane beside it, in the gap between tower and wing
        _crane(m, 8835, -3445, zg, zg + H_W + 20, 22, -35, 1)