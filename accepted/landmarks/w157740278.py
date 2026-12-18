"""Министерски съвет (Council of Ministers), bul. "Knyaz Alexander Dondukov" 1, Sofia.

A 1920s neoclassical government palace: five bays deep, rusticated grey granite
ground floor with five round-arched portals, three storeys of pale plaster above
with tall window bays framed by pilasters, and a six-column Corinthian portico in
the middle carrying an entablature reading "МИНИСТЕРСКИ СЪВЕТ", an attic and a
triangular pediment with a relief; a Bulgarian flag flies from the apex.

Params: wall_color, stone_color, roof_color."""
import math
from ks import Wall, rng

# ------------------------------------------------------------------ constants
G0 = 4.5                     # top of the rusticated ground floor (string course)
R1 = (5.15, 7.85)            # window rows, v above ground floor level
R2 = (8.55, 11.05)
R3 = (11.75, 13.95)
Z_COR = (14.3, 15.15)        # main cornice
Z_FRZ = (15.15, 16.25)       # frieze with the inscription
Z_ATT = (16.25, 17.55)       # attic storey
Z_CAP = (17.55, 18.05)       # top cornice
Z_PAR = 18.45                # parapet top
UC = 54.69                   # portico centre along the front edge
HALF_P = 11.9                # portico half width
COL_N = 1.15                 # column axis, in front of the wall face
GRAN = "#8d8478"             # rusticated granite ground floor
GRAN_D = "#766d61"           # rustication joints
CREAM = "#e3dccb"            # pale plaster upper storeys
CREAM_L = "#f0ead9"          # cornice / frame stone
SHAD = "#9b9484"             # fake shadow line under projecting bands
COL_ST = "#a89f90"           # grey granite column shafts
DARK = "#262320"             # portal recess
GLASS = ["#4a545c", "#525c64", "#434c54"]
DOOR = "#3f3830"
GOLD = "#8a7a4a"
FLAG_W, FLAG_G, FLAG_R = "#f0efe9", "#3a7d54", "#b5493f"
MEDAL = "#d3ccba"

LINES = ("МИНИСТЕРСКИ СЪВЕТ",)

# ------------------------------------------------------- block Cyrillic letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)], [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Ъ": [(0, 0, .9, 7), (0, 6.1, 3.1, 7), (2.2, 5.9, 5, 6.7), (4.1, 3.4, 5, 6.3), (2.2, 3.4, 5, 4.2)],
    ".": [(0, 0, 1.2, 1.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Block Cyrillic letters flat on a wall; u, v = lower-left, n = offset out."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def _fan(m, mat, w, uc, vc, rn, n, color, k=8):
    """Dark or stone-filled half disc / disc fan on a wall at offset n."""
    for i in range(k):
        a0 = math.pi * i / k
        a1 = math.pi * (i + 1) / k
        m.tri(mat, [w.at(uc, vc, n), w.at(uc + rn * math.cos(a0), vc + rn * math.sin(a0), n),
                    w.at(uc + rn * math.cos(a1), vc + rn * math.sin(a1), n)], None, color)


def _arch(m, w, uc, spring, r, lod):
    """Round-arched portal: dark recess, voussoir ring, impost blocks, keystone."""
    m.quad("flat", w.at(uc - r, 0, .02), w.at(uc + r, 0, .02), w.at(uc + r, spring, .02),
           w.at(uc - r, spring, .02), color=DARK)
    _fan(m, "flat", w, uc, spring, r, .02, DARK, k=10)
    for k in range(11):                                    # voussoirs
        a0 = math.pi * k / 11 + .03
        a1 = math.pi * (k + 1) / 11 - .03
        r0, r1 = r, r + .45
        p0 = (uc + r0 * math.cos(a0), spring + r0 * math.sin(a0))
        p1 = (uc + r0 * math.cos(a1), spring + r0 * math.sin(a1))
        p2 = (uc + r1 * math.cos(a1), spring + r1 * math.sin(a1))
        p3 = (uc + r1 * math.cos(a0), spring + r1 * math.sin(a0))
        m.quad("stone", w.at(*p0, .06), w.at(*p1, .06), w.at(*p2, .06), w.at(*p3, .06),
               color=CREAM_L if k == 5 else "#a29a8b")
    for s in (-1, 1):
        m.block("stone", w, uc + s * (r + .22) - .22, spring - .5, .44, .5, .02, .12, "#9a9184")
    m.block("stone", w, uc - .3, spring + r - .12, .6, .62, .02, .16, CREAM_L)   # keystone


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    zv = zg - z0
    wc = P.get("wall_color") or CREAM
    sc = P.get("stone_color") or GRAN
    ring = list(ring)
    n_e = len(ring)

    if lod == 2:
        m.prism("flat", ring, z0, zg + Z_PAR, color=wc, top_mat="flat", top_color=wc)
        return

    # ------------------------------------------------------- simple far masses
    if lod == 1:
        m.prism("flat", ring, z0, zg + G0, color=sc, top=False)
        m.prism("flat", ring, zg + G0, zg + Z_COR[0], color=wc, top=False)
        m.prism("flat", ring, zg + Z_COR[0], zg + Z_PAR, color=wc, top=True)
        w18 = Wall(ring[18], ring[19], zg, zg + 21.0)
        for e in range(n_e):                               # dark window quads
            w = Wall(ring[e], ring[(e + 1) % n_e], zg, zg + 14.3)
            if w.L < 1.2 or e in (1, 5, 17, 19):
                continue
            nb = max(1, round(w.L / 3.7))
            for row, (v0, v1) in enumerate((R1, R2, R3)):
                for k in range(nb):
                    uc = (k + .5) * w.L / nb
                    ww = min(1.7, w.L / nb * .48)
                    m.quad("flat", w.at(uc - ww / 2, v0, .03), w.at(uc + ww / 2, v0, .03),
                           w.at(uc + ww / 2, v1, .03), w.at(uc - ww / 2, v1, .03),
                           color="#3c474e")
        for k in range(6):                                 # portico: shafts + entablature
            u = UC + (k - 2.5) * 3.9
            c = w18.at(u, G0, COL_N)
            m.tube("flat", [c, w18.at(u, 14.3, COL_N)], .78, 6, COL_ST)
        m.block("flat", w18, UC - HALF_P - .6, 14.3, 2 * HALF_P + 1.2, 1.95, 0, .55, CREAM_L)
        m.tri("flat", [w18.at(UC - HALF_P - .6, 17.0, .05), w18.at(UC + HALF_P + .6, 17.0, .05),
                       w18.at(UC, 20.2, .05)], None, CREAM_L)
        return

    # ------------------------------------------------------ wall band helpers
    def bands(e):
        wG = Wall(ring[e], ring[(e + 1) % n_e], z0, zg + G0)
        wU = Wall(ring[e], ring[(e + 1) % n_e], zg + G0, zg + Z_COR[0])
        return wG, wU

    for e in range(n_e):
        wG, wU = bands(e)
        if wG.L < .3:
            continue
        party = e in (1, 5, 17, 19)
        m.wall("stone", wG, color=sc)
        m.wall("plaster", wU, color=wc)
        if not party:                                      # rustication joints
            for k in range(int(wG.L / .62)):
                v = zv + .35 + k * .62
                if v > zv + G0 - .25:
                    break
                m.quad("plaster_rough", wG.at(0, v, .03), wG.at(wG.L, v, .03), wG.at(wG.L, v + .045, .03),
                       wG.at(0, v + .045, .03), color=GRAN_D)
        # string course + cornice + frieze + attic + cap, all around
        for vb, pn in ((0, .24), (Z_COR[0] - G0, .45), (Z_CAP[0] - G0, .52)):
            m.quad("plaster", wU.at(0, vb - .07, .024), wU.at(wU.L, vb - .07, .024),
                   wU.at(wU.L, vb + .02, .024), wU.at(0, vb + .02, .024), color=SHAD)
        m.block("plaster", wU, 0, 0, wU.L, .24, 0, .24, CREAM_L)
        m.block("plaster", wU, 0, Z_COR[0] - G0, wU.L, Z_COR[1] - Z_COR[0], 0, .45, CREAM_L)
        m.wall("plaster", Wall(wU.p, wU.q, zg + Z_FRZ[0], zg + Z_FRZ[1]), color=wc)
        m.wall("plaster", Wall(wU.p, wU.q, zg + Z_ATT[0], zg + Z_ATT[1]), color=wc)
        m.block("plaster", wU, 0, Z_CAP[0] - G0, wU.L, Z_CAP[1] - Z_CAP[0], 0, .52, CREAM_L)
        m.wall("plaster", Wall(wU.p, wU.q, zg + Z_CAP[1], zg + Z_PAR), color=wc)

        if party or wG.L < 1.2:
            continue
        # ------------------------------------------------ upper-storey windows
        nb = max(1, round(wG.L / 3.7))
        sp = wG.L / nb
        ww = min(2.1, sp * .55)
        for row, (v0, v1) in enumerate((R1, R2, R3)):
            vv0, vv1 = v0 + G0, v1 + G0
            for k in range(nb):
                uc = (k + .5) * sp
                gc = r.choice(GLASS)
                m.quad("glass", wU.at(uc - ww / 2, vv0 - G0, .03), wU.at(uc + ww / 2, vv0 - G0, .03),
                       wU.at(uc + ww / 2, vv1 - G0, .03), wU.at(uc - ww / 2, vv1 - G0, .03), color=gc)
                m.block("plaster", wU, uc - ww / 2 - .30, vv1 - G0 + .04, ww + .60, .22, 0, .16, CREAM_L)
                m.block("plaster", wU, uc - ww / 2 - .36, vv0 - G0 - .20, ww + .72, .18, 0, .20, CREAM_L)
        if e in (4, 10, 12, 18, 20):                       # pilasters at bay lines
            for k in range(1, nb):
                m.block("plaster", wU, k * sp - .23, 0, .46, Z_COR[0] - G0, 0, .09, wc)
    # roof deck + a couple of rooftop boxes
    m.polygon("roof_bitumen", ring, z=zg + Z_CAP[1] + .05, up=True)
    w18 = Wall(ring[18], ring[19], zg, zg + 21.0)
    if lod == 0:
        for uc, wd in ((30.0, 3.0), (78.0, 2.4)):
            m.block("concrete", w18, uc, Z_CAP[1] + .05, wd, .9, -2.0, -6.0, "#9b968c")

    # ------------------------------------------------- front: arches and doors
    if lod == 0:
        for au in (27.3, 41.0, 54.7, 68.4, 82.1):
            _arch(m, w18, au, 2.55, 1.7, lod)
        # central portal: doors + coat-of-arms plaque inside the arch
        m.quad("door", w18.at(UC - 1.3, .02, .05), w18.at(UC + 1.3, .02, .05), w18.at(UC + 1.3, 2.55, .05),
               w18.at(UC - 1.3, 2.55, .05), color=DOOR)
        m.quad("flat", w18.at(UC - .62, 2.72, .06), w18.at(UC + .62, 2.72, .06), w18.at(UC + .62, 3.52, .06),
               w18.at(UC - .62, 3.52, .06), color="#5c6050")
        m.quad("plastic", w18.at(UC - .40, 2.86, .08), w18.at(UC + .40, 2.86, .08), w18.at(UC + .40, 3.38, .08),
               w18.at(UC - .40, 3.38, .08), color=GOLD)
        # court entrance left of the portico
        m.quad("door", w18.at(19.24 - .9, .02, .04), w18.at(19.24 + .9, .02, .04), w18.at(19.24 + .9, 2.4, .04),
               w18.at(19.24 - .9, 2.4, .04), color=DOOR)
        m.block("plaster", w18, 19.24 - 1.2, 2.44, 2.4, .26, 0, .14, CREAM_L)

    # ------------------------------------------------------------- the portico
    m.block("stone", w18, UC - HALF_P - .4, G0 - .0, 2 * HALF_P + .8, .35, 0, 2.0, "#a49b8c")   # stylobate
    for k in range(6):
        u = UC + (k - 2.5) * 3.9
        prof = [(.95, 0), (.88, .3), (.82, 2.8), (.76, 6.8), (.73, 8.9), (.78, 9.2), (.90, 9.5), (.97, 9.7), (.97, 9.8)]
        m.revolve("stone", prof, tuple(w18.at(u, G0, COL_N)), 10, COL_ST)
    for s in (-1, 1):                                      # side piers framing the portico
        m.block("plaster", w18, UC + s * (HALF_P - .9) - .9, G0, 1.8, Z_COR[0] - G0, 0, .18, wc)
    m.block("plaster", w18, UC - HALF_P - .6, Z_COR[0], 2 * HALF_P + 1.2, Z_COR[1] - Z_COR[0], 0, .55, CREAM_L)
    m.block("plaster", w18, UC - HALF_P - .6, Z_FRZ[0], 2 * HALF_P + 1.2, Z_FRZ[1] - Z_FRZ[0], 0, .45, wc)
    m.block("plaster", w18, UC - HALF_P - .6, Z_ATT[0], 2 * HALF_P + 1.2, .5, 0, .75, CREAM_L)
    if lod == 0:
        h = .72
        x0 = UC - sign_width(LINES[0], h) / 2
        sign_text(m, w18, x0, Z_FRZ[0] + .18, h, LINES[0], "#4a453c", n=.47)
        # pediment: tympanum, raking cornices, base band, relief
        zb, za = Z_ATT[0] + .5, 20.2
        m.tri("plaster", [w18.at(UC - HALF_P - .2, zb, .06), w18.at(UC + HALF_P + .2, zb, .06),
                          w18.at(UC, za - .3, .06)], None, "#d9d2c0")
        for s in (-1, 1):
            pts = [w18.at(UC + s * (HALF_P + .6), zb, .28), w18.at(UC, za, .28),
                   w18.at(UC, za - .45, .28), w18.at(UC + s * (HALF_P + .2), zb, .28)]
            m.quad("plaster", *pts if s > 0 else pts[::-1], color=CREAM_L)
            ue = UC + s * (HALF_P + .6)                    # eave-end return, hides the sliver
            ret = [w18.at(ue, zb, .04), w18.at(ue, zb, .28), w18.at(ue, zb + .5, .28), w18.at(ue, zb + .5, .04)]
            m.quad("plaster", *ret if s > 0 else ret[::-1], color=CREAM_L)
        m.block("plaster", w18, UC - HALF_P - .6, zb - .02, 2 * HALF_P + 1.2, .34, 0, .42, CREAM_L)
        # relief: shield, wreaths, two reclining figures as slabs
        m.block("plastic", w18, UC - .55, 17.6, 1.1, .95, .06, .22, "#b9b2a2")
        m.quad("plastic", w18.at(UC - .40, 17.72, .24), w18.at(UC + .40, 17.72, .24), w18.at(UC + .40, 18.3, .24),
               w18.at(UC - .40, 18.3, .24), color=GOLD)
        for s in (-1, 1):
            _fan(m, "plastic", w18, UC + s * 1.9, 17.85, .42, .08, "#c4bcaa", k=8)
            m.quad("plastic", w18.at(UC + s * .8, 17.55, .08), w18.at(UC + s * 3.4, 17.55, .08),
                   w18.at(UC + s * 3.1, 18.15, .08), w18.at(UC + s * 1.0, 18.15, .08), color="#c4bcaa")
        # flag on the apex
        m.tube("metal_dark", [w18.at(UC, za - .1, .2), w18.at(UC, za + 4.2, .2)], .06, 6, "#8f8b84")
        for j, fc in enumerate((FLAG_W, FLAG_G, FLAG_R)):
            fz = za + 3.0 + (2 - j) * .42
            m.quad("fabric", w18.at(UC + .06, fz, .2), w18.at(UC + 2.1, fz, .34), w18.at(UC + 2.1, fz + .42, .34),
                   w18.at(UC + .06, fz + .42, .34), color=fc)
        # two street flagpoles in front of the portals
        for u in (50.5, 58.9):
            g = w18.at(u, 0, 3.2)
            m.tube("metal_dark", [(g[0], g[1], z0 + .1), (g[0], g[1], zg + 8.0)], .06, 6, "#8f8b84")
            for j, fc in enumerate((FLAG_W, FLAG_G, FLAG_R)):
                fz = 6.7 + (2 - j) * .34
                m.quad("fabric", w18.at(u + .06, fz, 3.2), w18.at(u + 1.6, fz, 3.32), w18.at(u + 1.6, fz + .34, 3.32),
                       w18.at(u + .06, fz + .34, 3.32), color=fc)