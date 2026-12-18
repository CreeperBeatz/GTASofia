"""Покров Богородичен (Intercession of the Mother of God), Krasno selo: a
Neo-Byzantine cream roughcast church on the corner of Георгий Данчов - Зографина.

Built from the real footprint (22.4 x 24.8 m rectangle with a
half-round apse R 5.74 on the NE side, 13-point ring) and the street photos:
  - cream roughcast walls to eaves +7.0 m on a stone plinth, white eaves
    cornice and corbel frieze;
  - tall front section (u 6.3..16.1) rising above the eaves behind a wavy
    white-moulded parapet, carrying the carved white portal arch with gold
    mosaic tympanum and dark wood doors, a gold quatrefoil window, a small
    arched niche and the bell tower;
  - bell tower: square transition with corner cornices, open octagonal belfry
    on corner columns with arch bands and bronze bells, white cornice and a
    scalloped eight-lobe crown with boss and cross to ~20.9 m;
  - central crossing dome: 12-sided drum with arched windows, white cornice,
    weathered 8-lobed dome and cross; two silver ribbed side domes on cream
    drums at the front corners; zinc half-dome over the apse with two round
    windows; arched windows with white surrounds on the wings and sides.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening
from ks.data import rng

WALL = "#c9bfa9"        # sun-faded cream roughcast
TRIM = "#e6e1d3"        # white mouldings
TRIM2 = "#d8d2c2"       # shaded white
STONE = "#a29a8b"       # plinth stone
ZINC = "#9ba1a3"        # apse half-dome / roof deck
DOME = "#a89f8d"        # weathered central dome
SILVER = "#b4b8ba"      # side dome cladding
GLASS_D = "#2c363e"     # dark church glass
WOOD = "#5d4028"
BRONZE = "#77704a"
GOLD = "#a8862f"
SIGN = "#7a2e28"
ZE = 7.0                # eaves above ground
UC = 11.2               # front-section centre / portal / tower axis
APSE_C, APSE_R = 23.24, 5.74
DC = (11.46, 14.46)     # central dome axis (local)


# ------------------------------------------------------------------ stroke letters
_GL = {}


def _init_glyphs():
    X0, X1 = .07, .59
    YB, YM, YT = .05, .49, .93
    H = lambda y, a=X0, b=X1: (a, y, b, y)
    V = lambda x, a, b: (x, a, x, b)
    _GL.update({
        "П": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YT)]),
        "О": (.59, [V(X0, YB, YT), V(X1, YB, YT), H(YT), H(YB)]),
        "К": (.59, [V(X0, 0, YT), (X0, YM, X1, YT), (X0, YM, X1, YB)]),
        "Р": (.59, [V(X0, 0, YT), H(YT), V(X1, YM, YT), H(YM)]),
        "В": (.59, [V(X0, 0, YT), H(YT), V(X1, YM, YT), H(YM), V(X1, YB, YM), H(YB)]),
        "Б": (.59, [H(YT), V(X0, 0, YT), H(YM), V(X1, 0, YM)]),
        "Г": (.59, [H(YT), V(X0, 0, YT)]),
        "Д": (.59, [V(X0, .22, YT), V(X1, .22, YT), H(YT), H(.22), V(X0 + .12, 0, .22), V(X1 - .12, 0, .22)]),
        "И": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .10, X1, .90)]),
        "Ч": (.59, [V(X1, 0, YT), H(YM), V(X0, 0, YM)]),
        "Е": (.59, [H(YT), V(X0, 0, YT), H(YM), H(YB)]),
        "Н": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YM)]),
    })


_init_glyphs()


def _rect(x0, y0, x1, y1, t):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    ax, ay = x0 - ex, y0 - ey; bx, by = x1 + ex, y1 + ey
    return [(ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)]


def _bar(m, w, cs, n0, n1, color):
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad("plastic", K[0][1], K[1][1], K[2][1], K[3][1], color)
    m.quad("plastic", K[3][1], K[2][1], K[2][0], K[3][0], color)
    m.quad("plastic", K[0][0], K[1][0], K[1][1], K[0][1], color)
    m.quad("plastic", K[0][0], K[0][1], K[3][1], K[3][0], color)
    m.quad("plastic", K[1][1], K[1][0], K[2][0], K[2][1], color)


def sign_width(s, h):
    return sum(.40 * h if ch == " " else (_GL[ch][0] + .21) * h for ch in s)


def sign_text(m, w, u, v, h, s, color, n0=.03, n1=.085, lod=0):
    t = .17 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .40 * h; continue
        gw, segs = _GL[ch]
        if lod:
            cs = [c for sg in segs for c in _rect(x + sg[0] * h, v + sg[1] * h,
                                                  x + sg[2] * h, v + sg[3] * h, t)]
            xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
            m.block("plastic", w, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), n0, n1, color)
        else:
            for x0, y0, x1, y1 in segs:
                _bar(m, w, _rect(x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t), n0, n1, color)
        x += (gw + .21) * h
    return x - u


# ------------------------------------------------------------------ helpers
def arch_glass(m, w, u, v, wd, h, n, color, mat="glass", segs=6):
    rad = wd / 2
    cy = v + h - rad
    m.quad(mat, w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, cy, n), w.at(u, cy, n), color)
    cx = u + rad
    p0 = w.at(cx, cy, n)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        m.tri(mat, [p0, w.at(cx + rad * math.cos(a0), cy + rad * math.sin(a0), n),
                    w.at(cx + rad * math.cos(a1), cy + rad * math.sin(a1), n)], color=color)


def arch_ring(m, w, u, v, wd, h, t, n0, n1, color, mat="plaster", segs=6):
    rad = wd / 2
    cy = v + h - rad
    cx = u + rad
    r1 = rad + t
    m.block(mat, w, u - t, v, t, cy - v, n0, n1, color)
    m.block(mat, w, u + rad, v, t, cy - v, n0, n1, color)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        q = lambda rr, a, nn: w.at(cx + rr * math.cos(a), cy + rr * math.sin(a), nn)
        m.quad(mat, q(r1, a0, n1), q(r1, a1, n1), q(rad, a1, n1), q(rad, a0, n1), color)
        m.quad(mat, q(r1, a0, n0), q(r1, a0, n1), q(r1, a1, n1), q(r1, a1, n0), color)


def crown_scallop(m, mat, cxy, r_bot, z_bot, z_cusp, z_lobe, caps, sides=40, color=None):
    """Crown with a wavy top edge: 8 rounded lobes between pointed cusps."""
    t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    lob = (0.5 + 0.5 * np.cos(8 * t)) ** 0.8
    zw = z_cusp + (z_lobe - z_cusp) * lob
    rings = [np.column_stack([cxy[0] + r_bot * np.cos(t), cxy[1] + r_bot * np.sin(t), np.full(sides, z_bot)])]
    rings.append(np.column_stack([cxy[0] + (r_bot + .07) * np.cos(t), cxy[1] + (r_bot + .07) * np.sin(t), zw]))
    for r, dz in caps:
        rings.append(np.column_stack([cxy[0] + r * np.cos(t), cxy[1] + r * np.sin(t), np.full(sides, z_bot + dz)]))
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            m.quad(mat, rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k], color)
    zt = z_bot + caps[-1][1] + .18
    for k in range(sides):
        m.tri(mat, [rings[-1][k], rings[-1][(k + 1) % sides], (cxy[0], cxy[1], zt)], color=color)


def lobed_dome(m, mat, cxy, rings, lobes=8, amp=.06, sides=36, color=None):
    """Dome whose radius waves with angle: 8 vertical lobes (trefoil dome)."""
    t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    mod = 1 + amp * np.cos(lobes * t)
    P = [np.column_stack([cxy[0] + r * mod * np.cos(t), cxy[1] + r * mod * np.sin(t),
                          np.full(sides, z)]) for r, z in rings]
    for i in range(len(P) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            m.quad(mat, P[i][k], P[i][j], P[i + 1][j], P[i + 1][k], color)
    r, z = rings[-1]
    for k in range(sides):
        m.tri(mat, [P[-1][k], P[-1][(k + 1) % sides], (cxy[0], cxy[1], z + .12)], color=color)


def cross(m, x, y, z, h=1.0, w=.05, color="#3a3d40"):
    m.box("metal_dark", (x, y, z + h * .5), (w, w, h), 0, color)
    m.box("metal_dark", (x, y, z + h * .62), (h * .5, w, w), 0, color)


def build(b, m, lod, r, P):
    ring = [tuple(p) for p in b.ring]
    zg, z0 = b.zg, b.z0
    ze = zg + ZE
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ZINC
    ac = P.get("accent") or SIGN
    # local frame: u along the front facade edge (ring[11]->ring[12]), v inward
    O = np.asarray(ring[11], float)
    d = np.asarray(ring[12], float) - O
    d = d / np.hypot(*d)
    n = np.array([-d[1], d[0]])                      # inward normal
    F = lambda a, c, z: tuple(np.append(O + d * a + n * c, z))
    L2 = lambda a, c: (O + d * a + n * c)[:2]

    if lod == 2:
        m.prism("flat", ring, z0, ze, color=wc, top=True)
        sq = [F(UC - 1.8, .8, 0)[:2], F(UC + 1.8, .8, 0)[:2], F(UC + 1.8, 4.4, 0)[:2], F(UC - 1.8, 4.4, 0)[:2]]
        m.prism("flat", sq, zg + 6.9, zg + 12.15, color=wc, top=True)
        c = F(UC, 2.6, 0)[:2]
        m.revolve("flat", [(2.5, zg + 16.9), (1.6, zg + 18.6), (.2, zg + 19.9)], (c[0], c[1], 0), sides=8, color=TRIM, smooth=False)
        c = F(DC[0], DC[1], 0)[:2]
        m.revolve("flat", [(4.7, zg + 11.5), (2.4, zg + 15.0), (.2, zg + 16.5)], (c[0], c[1], 0), sides=10, color=DOME, smooth=False)
        for su in (4.3, 18.1):
            c = F(su, 2.3, 0)[:2]
            m.revolve("flat", [(2.0, zg + 9.6), (1.2, zg + 12.2), (.15, zg + 13.5)], (c[0], c[1], 0), sides=8, color=SILVER, smooth=False)
        return

    # ---- main body: real ring, roughcast to the eaves
    m.prism("plaster_rough", ring, z0, ze, color=wc, top=False)
    m.polygon("roof_metal", ring, ze, color="#828a8c")
    pl = list(Polygon(ring).buffer(0.03).exterior.coords)[:-1]
    m.prism("plaster", pl, z0, zg + 0.85, color="#a79e8f", top=True)
    cb = list(Polygon(ring).buffer(0.10).exterior.coords)[:-1]
    m.prism("plaster", cb, ze - 0.45, ze + 0.02, color=TRIM, top=True)

    wFL = Wall(F(0.08, 24.82, 0)[:2], F(0, 0, 0)[:2], z0, ze)      # left wall, faces out (-u)
    wFR = Wall(F(22.39, 0, 0)[:2], F(22.47, 24.81, 0)[:2], z0, ze)  # right wall, faces out (+u)
    wF = Wall(F(0, 0, 0)[:2], F(22.39, 0, 0)[:2], z0, ze)          # front facade

    if lod == 0:
        def corbels(w, u0, u1, step=.5):
            u = u0
            while u < u1 - .1:
                m.block("plaster", w, u, ze - zg - 0.85, .22, .30, 0, .07, TRIM)
                u += step
        corbels(wF, 0.4, 6.1)
        corbels(wF, 16.4, 22.0)
        corbels(wFL, 1.0, wFL.L - 1.0, .55)
        corbels(wFR, 1.0, wFR.L - 1.0, .55)

    # ---- front central section: slab + wavy parapet crest
    CS0, CS1 = 6.3, 16.1
    slab = [F(CS0, -0.30, 0)[:2], F(CS1, -0.30, 0)[:2], F(CS1, 0.05, 0)[:2], F(CS0, 0.05, 0)[:2]]
    m.prism("plaster_rough", slab, z0, zg + 9.6, color=wc, top=False)
    N = 26
    us = np.linspace(CS0, CS1, N + 1)
    tt = (us - UC) / 4.9
    ztop = 9.6 + 2.05 * np.maximum(0, 1 - tt ** 2) ** 0.8 + 0.55 * np.abs(tt) ** 6
    for i in range(N):
        u0, u1 = us[i], us[i + 1]
        za, zb = ztop[i], ztop[i + 1]
        ha, hb = za - 9.6, zb - 9.6
        if max(ha, hb) < .03:
            continue
        fa = min(.32, ha); fb = min(.32, hb)
        m.quad("plaster_rough", F(u0, -0.32, zg + 9.6), F(u1, -0.32, zg + 9.6),
               F(u1, -0.32, zg + zb - fb), F(u0, -0.32, zg + za - fa), color=wc)
        m.quad("plaster", F(u0, -0.32, zg + za - fa), F(u1, -0.32, zg + zb - fb),
               F(u1, -0.32, zg + zb), F(u0, -0.32, zg + za), color=TRIM)
        m.quad("plaster", F(u0, -0.32, zg + za), F(u1, -0.32, zg + zb),
               F(u1, 0.05, zg + zb), F(u0, 0.05, zg + za), color=TRIM)
        m.quad("plaster_rough", F(u1, 0.05, zg + 9.6), F(u0, 0.05, zg + 9.6),
               F(u0, 0.05, zg + za), F(u1, 0.05, zg + zb), color=wc)

    # ---- portal: platform, steps, carved arch, gold tympanum, wood doors
    wP = Wall(F(CS0, -0.32, 0)[:2], F(CS1, -0.32, 0)[:2], z0, zg + 9.6)
    gb = 0.55
    m.block("concrete", wP, UC - 2.6, -gb, 5.2, gb + 0.02, 0, 1.60, TRIM2)
    if lod == 0:
        for k in range(3):
            m.block("concrete", wP, UC - 2.2, -gb + .18 * (k + 1), 4.4, .18, 1.60 + .30 * k, 1.90 + .30 * k, "#b7b1a4")
    dw = 1.9
    arch_ring(m, wP, UC - dw / 2 - .55, gb, dw + 1.1, 2.75, .38, 0, .14, TRIM)
    arch_ring(m, wP, UC - dw / 2 - .18, gb, dw + .36, 2.55, .16, 0, .20, TRIM)
    arch_glass(m, wP, UC - dw / 2, gb, dw, 2.30, .06, "#8a6c2a", mat="plaster")
    m.quad("door", wP.at(UC - dw / 2, gb, .05), wP.at(UC + dw / 2, gb, .05),
           wP.at(UC + dw / 2, gb + 1.35, .05), wP.at(UC - dw / 2, gb + 1.35, .05), color=WOOD)
    for su in (-1, 1):
        m.block("door", wP, UC + su * .05 - (.9 if su < 0 else 0), gb, .85, 1.30, .04, .09, "#6b4a2f")
        if lod == 0:
            m.panel("wood", wP, UC + su * .05 + (.08 if su > 0 else -.82), gb + .12, .74, 1.05, .10, "#4a3423")
    for su in (-1, 1):
        m.block("plaster", wP, UC + su * 1.62 - .17, gb, .34, 2.75, 0, .12, TRIM)
        m.block("plaster", wP, UC + su * 1.62 - .26, gb + 2.75, .52, .28, 0, .16, TRIM2)
    arch_ring(m, wP, UC - 2.5, gb + 2.2, 5.0, 3.4, .28, 0, .10, TRIM)
    # gold quatrefoil window
    qz = gb + 6.55
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        p = lambda rr, a: wP.at(UC + rr * math.cos(a), qz + rr * math.sin(a), .06)
        m.quad("plaster", p(1.15, a0), p(1.15, a1), p(1.55, a1), p(1.55, a0), color=TRIM)
        m.tri("metal", [wP.at(UC, qz, .04), p(1.15, a0), p(1.15, a1)], color=GOLD)
    for bw, bh in ((.16, 1.9), (1.9, .16)):
        m.block("metal_dark", wP, UC - bw / 2, qz - bh / 2, bw, bh, .05, .10, "#3c3325")
    # small arched niche above
    arch_ring(m, wP, UC - .55, gb + 8.6, 1.1, 1.5, .16, 0, .12, TRIM)
    arch_glass(m, wP, UC - .42, gb + 8.6, .84, 1.35, .04, "#8d8676", mat="plaster")

    # ---- arched windows on wings and side walls
    def arched_window(w, uc, z0w=2.1, ww=1.1, wh=2.5):
        arch_ring(m, w, uc - ww / 2 - .16, z0w - .12, ww + .32, wh + .28, .16, 0, .10, TRIM)
        arch_glass(m, w, uc - ww / 2, z0w, ww, wh, .05, GLASS_D)
        if lod == 0:
            m.panel("plaster", w, uc - .03, z0w, .06, wh - ww / 2, .08, TRIM)
            m.panel("plaster", w, uc - ww / 2, z0w + wh - ww / 2 - .03, ww, .06, .08, TRIM)
            m.block("plaster", w, uc - ww / 2 - .12, z0w - .12, ww + .24, .12, 0, .14, TRIM2)

    for uc in (3.2, 19.2):
        arched_window(wF, uc)
    for w in (wFL, wFR):
        for uc in (4.5, 10.0, 15.5):
            arched_window(w, uc)

    # notice board + name plate beside the portal
    m.block("plastic", wP, UC + 1.95, gb + 1.1, 1.7, 1.15, 0, .07, "#e9e6da")
    m.block("plastic", wP, UC + 1.95, gb + 1.1, 1.7, .06, 0, .09, "#5a5f63")
    if lod == 0:
        for k in range(3):
            m.panel("plastic", wP, UC + 2.05, gb + 1.28 + k * .32, 1.5, .02, .08, "#8d8676")
    hN = .21
    nw = sign_width("БОГОРОДИЧЕН", hN)
    m.block("plastic", wP, UC - 2.35 - nw, gb + 1.45, nw + .3, .66, 0, .06, "#e9e6da")
    sign_text(m, wP, UC - 2.2 - nw, gb + 1.68, hN, "ПОКРОВ", ac, n0=.06, n1=.10)
    sign_text(m, wP, UC - 2.2 - nw, gb + 1.68 - .30, hN, "БОГОРОДИЧЕН", ac, n0=.06, n1=.10)

    # ---- bell tower on the front section
    TC = (UC, 2.6)
    sq = [F(TC[0] - 1.8, TC[1] - 1.8, 0)[:2], F(TC[0] + 1.8, TC[1] - 1.8, 0)[:2],
          F(TC[0] + 1.8, TC[1] + 1.8, 0)[:2], F(TC[0] - 1.8, TC[1] + 1.8, 0)[:2]]
    m.prism("plaster_rough", sq, zg + 6.9, zg + 12.15, color=wc, top=False)
    for i in range(4):
        w = Wall(sq[i], sq[(i + 1) % 4], zg + 11.3, zg + 12.15)
        m.block("plaster", w, w.L / 2 - .55, .55, 1.1, .25, 0, .16, TRIM)
    cxy = F(TC[0], TC[1], 0)[:2]
    R8 = 2.05
    octs = [(cxy[0] + R8 * math.cos(math.pi / 8 + k * math.pi / 4),
             cxy[1] + R8 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    TOW = "#d5cab3"       # tower plaster: one shade lighter than the facade, still beige
    for i in range(8):
        w = Wall(octs[i], octs[(i + 1) % 8], zg + 12.15, zg + 16.7)
        if lod == 0:
            m.wall("plaster", w, [Opening(w.L / 2 - .62, .40, 1.24, 3.30, .12)], color=TOW)
        else:
            m.wall("plaster", w, color=TOW)
            m.panel("metal_dark", w, w.L / 2 - .62, .40, 1.24, 3.30, .02, "#241f1a")
        m.block("plaster", w, 0, 0, w.L, .40, 0, .10, TRIM)
        arch_ring(m, w, w.L / 2 - .62, .40, 1.24, 3.30, .14, 0, .10, TOW)
        if lod == 0:
            cv = octs[i]
            m.tube("plaster", [(cv[0], cv[1], zg + 12.15), (cv[0], cv[1], zg + 16.55)], .12, 6, TOW)
            m.block("plaster", w, -.16, 4.10, .32, .22, .02, .14, TRIM2)
        m.quad("metal_dark", w.at(.10, .40, -.30), w.at(w.L - .10, .40, -.30),
               w.at(w.L - .10, 3.80, -.30), w.at(.10, 3.80, -.30), color="#241f1a")
        if lod == 0:
            bc = w.at(w.L / 2, 0, -.14)
            m.revolve("metal", [(0.05, zg + 15.55), (0.30, zg + 15.45), (0.42, zg + 15.05), (0.46, zg + 14.85)],
                      (bc[0], bc[1], 0), sides=8, color=BRONZE, smooth=False)
    m.revolve("plaster", [(2.35, zg + 16.55), (2.42, zg + 16.75), (2.30, zg + 16.95)],
              (cxy[0], cxy[1], 0), sides=8, color=TOW, smooth=False)
    crown_scallop(m, "plaster", cxy, 2.40, zg + 16.95, zg + 18.15, zg + 19.35,
                  [(1.90, 2.30), (1.20, 2.60), (.40, 2.80)], color=TOW)
    m.revolve("metal_dark", [(0.0, zg + 19.60), (0.14, zg + 19.67), (0.16, zg + 19.80), (0.05, zg + 19.93)],
              (cxy[0], cxy[1], 0), sides=8, color="#3a3d40", smooth=False)
    cross(m, cxy[0], cxy[1], zg + 19.90, h=1.0, w=.06)

    # ---- central crossing dome
    dcxy = F(DC[0], DC[1], 0)[:2]
    DV = [(dcxy[0] + 4.55 * math.cos(2 * math.pi * k / 12), dcxy[1] + 4.55 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    for k in range(12):
        w = Wall(DV[k], DV[(k + 1) % 12], zg + 6.9, zg + 11.3)
        if lod == 0:
            m.wall("plaster_rough", w, [Opening(w.L / 2 - .40, 1.30, .80, 1.90, .12)], color=wc)
            arch_ring(m, w, w.L / 2 - .40, 1.30, .80, 2.60, .10, 0, .08, TRIM)
            arch_glass(m, w, w.L / 2 - .30, 1.40, .60, 2.40, .04, GLASS_D)
        else:
            m.wall("plaster_rough", w, color=wc)
            m.panel("glass", w, w.L / 2 - .40, 1.30, .80, 2.60, .02, GLASS_D)
    m.revolve("plaster", [(4.75, zg + 11.25), (4.85, zg + 11.45), (4.60, zg + 11.65)],
              (dcxy[0], dcxy[1], 0), sides=12, color=TRIM, smooth=False)
    lobed_dome(m, "roof_metal", dcxy,
               [(4.70, zg + 11.60), (4.78, zg + 12.50), (4.55, zg + 13.50), (4.05, zg + 14.40),
                (3.25, zg + 15.20), (2.15, zg + 15.90), (1.00, zg + 16.35), (.35, zg + 16.55)],
               amp=.09, color=DOME)
    m.revolve("metal_dark", [(0.0, zg + 16.50), (0.12, zg + 16.57), (0.13, zg + 16.69), (0.04, zg + 16.79)],
              (dcxy[0], dcxy[1], 0), sides=8, color="#3a3d40", smooth=False)
    cross(m, dcxy[0], dcxy[1], zg + 16.75, h=1.0, w=.055)

    # ---- silver ribbed side domes on the front corners
    for su in (4.3, 18.1):
        p = F(su, 2.3, 0)[:2]
        m.revolve("plaster", [(1.95, zg + 6.9), (2.0, zg + 9.30)], (p[0], p[1], 0), sides=12, color=wc, smooth=False)
        m.revolve("plaster", [(2.10, zg + 9.25), (2.16, zg + 9.43), (2.02, zg + 9.60)], (p[0], p[1], 0), sides=12, color=TRIM, smooth=False)
        m.revolve("roof_metal", [(1.98, zg + 9.55), (2.10, zg + 10.2), (1.95, zg + 11.0), (1.50, zg + 11.9),
                                 (0.85, zg + 12.65), (0.28, zg + 13.1), (0.05, zg + 13.25)],
                  (p[0], p[1], 0), sides=12, color=SILVER, smooth=False)
        cross(m, p[0], p[1], zg + 13.2, h=.8, w=.05)

    # ---- apse half-dome with two round windows
    ax, ay = F(11.56, APSE_C, 0)[:2]
    th0, th1 = math.radians(70.0), math.radians(-70.0)
    prof = [(5.74, 6.90), (5.60, 7.75), (5.05, 8.65), (4.10, 9.55), (2.70, 10.30), (1.25, 10.75), (0.06, 10.95)]
    S = 14
    angs = np.linspace(th1, th0, S)
    rows = [np.array([[ax + r * math.sin(a), ay + r * math.cos(a), zg + zz] for a in angs]) for r, zz in prof]
    for i in range(S - 1):
        for k in range(len(prof) - 1):
            m.quad("roof_metal", rows[k][i + 1], rows[k][i], rows[k + 1][i], rows[k + 1][i + 1], color=rc)
    for i in range(S - 1):
        m.tri("roof_metal", [rows[-1][i + 1], rows[-1][i], (ax, ay, zg + 11.02)], color=rc)
    for i0, flip in ((0, True), (S - 1, False)):   # closure in the end planes, dome colour
        base = np.array([ax, ay, zg + 6.90])
        for k in range(len(prof) - 1):
            tri = [base, rows[k][i0], rows[k + 1][i0]]
            m.tri("roof_metal", tri[::-1] if flip else tri, color=rc)
    for sgn in (-1, 1):
        a = math.radians(28 * sgn)
        cxp = ax + APSE_R * math.sin(a); cyp = ay + APSE_R * math.cos(a)
        w = Wall((cxp + .9 * math.cos(a), cyp - .9 * math.sin(a)), (cxp - .9 * math.cos(a), cyp + .9 * math.sin(a)),
                 zg + 3.0, zg + 6.4)
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            p = lambda rr, aa: w.at(w.L / 2 + rr * math.cos(aa), 1.7 + rr * math.sin(aa), .06)
            p2 = lambda aa: w.at(w.L / 2 + 1.02 * math.cos(aa), 1.7 + 1.02 * math.sin(aa), .12)
            m.quad("plaster", p(.55, a0), p(1.02, a0), p(1.02, a1), p(.55, a1), color=TRIM)
            m.quad("plaster", p(.92, a0), p2(a0), p2(a1), p(.92, a1), color=TRIM)
            m.tri("glass", [w.at(w.L / 2, 1.7, .03), p(.55, a0), p(.55, a1)], color=GLASS_D)

    # weathered colour patches on the apse wall (the real plaster is mottled, photo 4)
    RA = rng(b.id, "apse")
    qa = lambda aa, zz: (ax + (APSE_R + .03) * math.sin(aa), ay + (APSE_R + .03) * math.cos(aa), zz)
    for _ in range(9):
        a0 = math.radians(RA.uniform(-58, 52))
        a1 = a0 + math.radians(RA.uniform(8, 16))
        za0 = zg + RA.uniform(1.1, 3.0)
        za1 = za0 + RA.uniform(1.2, 2.8)
        col = RA.choice(("#b6aa92", "#c0b49c", "#cec4ac"))
        m.quad("plaster", qa(a0, za0), qa(a0, za1), qa(a1, za1), qa(a1, za0), color=col)

    # ---- downpipes at the front corners
    for uu in (0.18, 22.21):
        q = F(uu, -0.06, 0)[:2]
        m.tube("plastic", [(q[0], q[1], zg + 0.3), (q[0], q[1], ze - 0.5)], .06, 6, TRIM2)