"""Арменска църква „Св. Богородица" (Armenian Apostolic church), Krasno selo.

A modern white plaster church (27.5 x 16.3 m, gable roof, ridge along the
long axis) with the entrance on the south-west short side:
  - white walls on a dark plinth, dark green-grey metal gable roof with
    white bargeboards;
  - glazed curtain wall across the front facade (u 2.2..14.1) with white
    mullions; the front gable is glazed with white X-braces;
  - tall arched windows (1.5 x 5.0 m, white frames) along both long sides,
    two on the back wall, round window in the back gable;
  - projecting entrance porch tower (u 5.75..10.55) to +9.0: dark wood
    double doors with gold crosses, khachkar cross panel above, wooden
    slat collar band (+3.65..+5.05) with the name in Bulgarian / English /
    Bulgarian, glazed octagonal belfry (+9.0..+12.0) on corner columns,
    cornice and a golden octagonal spire with cross to ~+18.6;
  - raised platform with steps and black railings, white columns with dark
    plinths flanking the porch;
  - secondary corner turret (front-left) with open belfry and grey spire
    to ~+15.3.
Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening

WHITE = "#ece9e1"       # sun-faded white plaster
TRIM = "#f2efe6"        # white mouldings / mullions
PLINTH = "#4e5053"      # dark plinth band
ROOF = "#4b544d"        # dark green-grey metal
GLASS_D = "#3d4a55"     # dark glass, sky-reflecting blue-grey
WOOD = "#6b4a2c"
WOOD_D = "#4a3220"
GOLD = "#a8862f"
SPIRE = "#ab8c35"       # golden spire metal
GREY = "#70767a"        # turret spire
BRONZE = "#35322c"      # khachkar cross
CONC = "#b3aea2"
BLACK = "#26282a"
ZE = 7.5                # eaves above ground
RIDGE = 10.9            # gable ridge above ground
UF, UW = 16.30, 8.15    # front edge length, porch / ridge axis
UB = 27.47              # building depth
PC = (8.15, 0.30)       # porch belfry axis (local u, v)


# ------------------------------------------------------------------ stroke letters
_GL = {}


def _init_glyphs():
    X0, X1, XM = .06, .60, .33
    YB, YM, YT = .04, .47, .94
    H = lambda y, a=X0, b=X1: (a, y, b, y)
    V = lambda x, a, b: (x, a, x, b)
    _GL.update({
        "А": (.54, [V(X0, .0, YT), V(X1, .0, YT), H(YM, X0 + .11, X1 - .11)]),
        "Б": (.54, [V(X0, .0, YT), H(YT), H(YM), V(X1, YB, YM), H(YB)]),
        "В": (.54, [V(X0, .0, YT), H(YT), V(X1, YM, YT), H(YM), V(X1, YB, YM), H(YB)]),
        "Г": (.54, [V(X0, .0, YT), H(YT)]),
        "Д": (.54, [V(X0 + .12, .18, YT), V(X1 - .12, .18, YT), H(YT), H(.18),
                    V(X0 + .12, .0, .18), V(X1 - .12, .0, .18)]),
        "Е": (.54, [V(X0, .0, YT), H(YT), H(YM, X0, X1 - .07), H(YB)]),
        "И": (.54, [V(X0, .0, YT), V(X1, .0, YT), (X0, .08, X1, .88)]),
        "К": (.54, [V(X0, .0, YT), (X0, YM, X1, YT), (X0, YM, X1, YB)]),
        "Л": (.54, [(X0, .02, X0 + .15, YT), (X0 + .06, YT, X1, YT), V(X1, .0, YT)]),
        "М": (.54, [V(X0, .0, YT), V(X1, .0, YT), (X0, YT, XM, .26), (XM, .26, X1, YT)]),
        "Н": (.54, [V(X0, .0, YT), V(X1, .0, YT), H(YM)]),
        "О": (.54, [V(X0, YB, YT), V(X1, YB, YT), H(YT), H(YB)]),
        "П": (.54, [V(X0, .0, YT), V(X1, .0, YT), H(YT)]),
        "Р": (.54, [V(X0, .0, YT), H(YT), V(X1, YM, YT), H(YM)]),
        "С": (.54, [V(X0, YB, YT), H(YT), H(YB)]),
        "Т": (.54, [H(YT), V(XM, .0, YT)]),
        "У": (.54, [(X0, YT, X0 + .24, .34), (X1, YT, X0 + .10, .0)]),
        "Ц": (.54, [V(X0, .06, YT), H(YT), V(X1, .06, YT), (X1 + .02, .10, X1 + .15, -.05)]),
        "Ъ": (.54, [V(X0 + .32, .0, YT), V(X0, .52, .86), H(.86, X0, X0 + .26),
                    H(.52, X0, X0 + .26), V(X0 + .26, .52, .86), H(.69, X0 + .26, X0 + .32)]),
        "A": (.54, [V(X0, .0, YT), V(X1, .0, YT), H(YM, X0 + .11, X1 - .11)]),
        "C": (.54, [V(X0, YB, YT), H(YT), H(YB)]),
        "D": (.54, [V(X0, .0, YT), H(YT, X0, X1 - .14), (X1 - .14, YT, X1, .70),
                    (X1, .70, X1 - .14, YB), H(YB, X0, X1 - .14)]),
        "E": (.54, [V(X0, .0, YT), H(YT), H(YM, X0, X1 - .07), H(YB)]),
        "F": (.54, [V(X0, .0, YT), H(YT), H(YM, X0, X1 - .07)]),
        "G": (.54, [V(X0, YB, YT), H(YT), H(YB), V(X1, YB, .44), H(.44, X0 + .30, X1)]),
        "H": (.54, [V(X0, .0, YT), V(X1, .0, YT), H(YM)]),
        "I": (.12, [V(XM, .0, YT)]),
        "K": (.54, [V(X0, .0, YT), (X0, YM, X1, YT), (X0, YM, X1, YB)]),
        "L": (.50, [V(X0, .0, YT), H(YB, X0, X1 - .06)]),
        "M": (.60, [V(X0, .0, YT), V(X1, .0, YT), (X0, YT, XM, .26), (XM, .26, X1, YT)]),
        "N": (.54, [V(X0, .0, YT), V(X1, .0, YT), (X0, YT, X1, .02)]),
        "O": (.54, [V(X0, YB, YT), V(X1, YB, YT), H(YT), H(YB)]),
        "P": (.54, [V(X0, .0, YT), H(YT), V(X1, YM, YT), H(YM)]),
        "R": (.54, [V(X0, .0, YT), H(YT), V(X1, YM, YT), H(YM), (X0 + .05, YM, X1, .0)]),
        "S": (.54, [H(YT, X0 + .04, X1), V(X0, .72, YT), H(.47, X0, X1 - .04),
                    V(X1, YB, .47), H(YB, X0 + .04, X1)]),
        "T": (.54, [H(YT), V(XM, .0, YT)]),
        "U": (.54, [V(X0, .34, YT), V(X1, .34, YT), (X0, .34, X0 + .10, YB),
                    H(YB, X0 + .10, X1 - .10), (X1 - .10, YB, X1, .34)]),
        "Y": (.54, [(X0, YT, XM - .03, .42), (X1, YT, XM + .03, .42), V(XM, .0, .42)]),
        ".": (.14, [(XM - .04, YB, XM + .04, YB)]),
    })


_init_glyphs()


def _rect(x0, y0, x1, y1, t):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    ax, ay = x0 - ex, y0 - ey; bx, by = x1 + ex, y1 + ey
    return [(ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)]


def _bar(m, w, cs, n0, n1, color, mat="plastic"):
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad(mat, K[0][1], K[1][1], K[2][1], K[3][1], color)
    m.quad(mat, K[3][1], K[2][1], K[2][0], K[3][0], color)
    m.quad(mat, K[0][0], K[1][0], K[1][1], K[0][1], color)
    m.quad(mat, K[0][0], K[0][1], K[3][1], K[3][0], color)
    m.quad(mat, K[1][1], K[1][0], K[2][0], K[2][1], color)


def sign_width(s, h):
    return sum(.38 * h if ch == " " else (_GL[ch][0] + .20) * h for ch in s)


def sign_text(m, w, u, v, h, s, color, n0=.03, n1=.085, lod=0):
    t = .16 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h; continue
        gw, segs = _GL[ch]
        if lod:
            cs = [c for sg in segs for c in _rect(x + sg[0] * h, v + sg[1] * h,
                                                  x + sg[2] * h, v + sg[3] * h, t)]
            xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
            m.block("plastic", w, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), n0, n1, color)
        else:
            for x0, y0, x1, y1 in segs:
                _bar(m, w, _rect(x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t), n0, n1, color)
        x += (gw + .20) * h
    return x - u


def cross(m, x, y, z, h=1.0, w=.05, color="#3a3d40"):
    m.box("metal_dark", (x, y, z + h * .5), (w, w, h), 0, color)
    m.box("metal_dark", (x, y, z + h * .62), (h * .5, w, w), 0, color)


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


def build(b, m, lod, r, P):
    ring = [tuple(p) for p in b.ring]
    zg, z0 = b.zg, b.z0
    ze, zr = zg + ZE, zg + RIDGE
    wc = P.get("wall_color") or WHITE
    rc = P.get("roof_color") or ROOF
    ZW = zg - z0                                           # wall v offset for z0-based walls
    ac = P.get("accent") or GOLD
    # local frame: u along the entrance edge (ring[3]->ring[0]), v inward
    O = np.asarray(ring[3], float)
    d = np.asarray(ring[0], float) - O
    d = d / np.hypot(*d)
    n = np.array([-d[1], d[0]])                      # inward normal
    F = lambda a, c, z: tuple(np.append(O + d * a + n * c, z))
    P2 = lambda a, c: (O + d * a + n * c)[:2]

    if lod == 2:
        m.prism("flat", ring, z0, ze, color=wc, top=True)
        por = [F(5.75, -.6, 0)[:2], F(10.55, -.6, 0)[:2], F(10.55, 1.2, 0)[:2], F(5.75, 1.2, 0)[:2]]
        m.prism("flat", por, z0, zg + 9.0, color=wc, top=True)
        c = F(PC[0], PC[1], 0)[:2]
        m.revolve("flat", [(2.45, zg + 12.35), (1.5, zg + 14.8), (.6, zg + 16.2), (.04, zg + 16.9)],
                  (c[0], c[1], 0), sides=8, color=SPIRE, smooth=False)
        t = [F(.4, -.6, 0)[:2], F(2.2, -.6, 0)[:2], F(2.2, 1.2, 0)[:2], F(.4, 1.2, 0)[:2]]
        m.prism("flat", t, z0, zg + 9.8, color=wc, top=True)
        ct = F(1.3, .3, 0)[:2]
        m.revolve("flat", [(1.5, zg + 11.55), (.8, zg + 13.2), (.04, zg + 14.3)],
                  (ct[0], ct[1], 0), sides=4, color=GREY, smooth=False)
        pl = [F(3.9, -2.9, 0)[:2], F(12.4, -2.9, 0)[:2], F(12.4, .05, 0)[:2], F(3.9, .05, 0)[:2]]
        m.prism("flat", pl, z0, zg + .75, color=CONC, top=True)
        return

    # ---- main body: real ring, white plaster to the eaves
    m.prism("plaster", ring, z0, ze, color=wc, top=False)
    # dark plinth band
    pl = list(Polygon(ring).buffer(0.03).exterior.coords)[:-1]
    m.prism("plaster", pl, z0, zg + 0.45, color=PLINTH, top=True)
    # ---- gable roof: ridge along v at u=UF/2
    ro = 0.35                                       # eave overhang
    rv = [F(-ro, -.45, 0)[:2], F(UF + ro, -.45, 0)[:2], F(UF + ro, UB + .45, 0)[:2], F(-ro, UB + .45, 0)[:2]]
    m.tri("roof_bitumen", [F(-ro, -.45, ze), F(UF / 2, -.45, zr), F(UF / 2, UB + .45, zr)], color=rc)
    m.tri("roof_bitumen", [F(-ro, -.45, ze), F(UF / 2, UB + .45, zr), F(-ro, UB + .45, ze)], color=rc)
    m.tri("roof_bitumen", [F(UF + ro, -.45, ze), F(UF + ro, UB + .45, ze), F(UF / 2, UB + .45, zr)], color=rc)
    m.tri("roof_bitumen", [F(UF + ro, -.45, ze), F(UF / 2, UB + .45, zr), F(UF / 2, -.45, zr)], color=rc)
    # white bargeboards on the gable ends + eave fascia
    for vv in (-.47, UB + .47):
        for su in (0, 1):
            ua = -ro if su == 0 else UF + ro
            w = Wall(F(ua, vv, 0)[:2], F(UF / 2, vv, 0)[:2], ze - .6, zr + .6)
            _bar(m, w, _rect(0, .62, w.L, zr - ze + .62, .26), -.06, .06, TRIM, mat="plaster")
    for uu in (-ro - .04, UF + ro + .04):
        w = Wall(F(uu, -.45, 0)[:2], F(uu, UB + .45, 0)[:2], ze - .30, ze - .02)
        m.block("plaster", w, 0, 0, w.L, .26, -.04, .04, TRIM)
    # gable end walls (white), front one carries the glazed section
    for vv in (0.03, UB - 0.03):
        sgn = 1 if vv < 1 else -1
        g = [F(0, vv, ze), F(UF, vv, ze), F(UF / 2, vv, zr)]
        m.tri("plaster", g if sgn > 0 else g[::-1], color=wc)

    # ---- front facade curtain wall (overlay, dark glass + white mullions)
    G0, G1, gz0, gz1 = 2.2, 14.1, zg + 0.5, ze - 0.12
    wF0 = Wall(F(G0, 0, 0)[:2], F(G1, 0, 0)[:2], zg, ze)
    m.quad("glass", F(G0, -.045, gz0), F(G1, -.045, gz0), F(G1, -.045, gz1), F(G0, -.045, gz1), color=GLASS_D)
    nf = 8
    for k in range(nf + 1):
        uu = G0 + (G1 - G0) * k / nf
        m.block("plastic", wF0, uu - G0 - .045, gz0 - zg, .09, gz1 - gz0, .02, .10, TRIM)
    for zz in (gz0, zg + 3.6, gz1 - .09):
        m.block("plastic", wF0, 0, zz - zg, G1 - G0, .09, .02, .10, TRIM)
    # front gable glazing with X-braces (inset in the white gable)
    wG = Wall(F(0, 0, 0)[:2], F(UF, 0, 0)[:2], ze, zr)
    tri = [(2.0, .18), (UF - 2.0, .18), (UF / 2, RIDGE - ZE - .35)]
    pts = [F(tri[0][0], -.045, ze + tri[0][1]), F(tri[1][0], -.045, ze + tri[1][1]),
           F(tri[2][0], -.045, ze + tri[2][1])]
    m.tri("glass", pts, color=GLASS_D)
    # frame + X braces as thin white bars on the gable wall
    def gbar(x0, y0, x1, y1, t=.10, n0=-.10, n1=-.02, color=TRIM):
        _bar(m, wG, _rect(x0, y0, x1, y1, t), n0, n1, color)
    gbar(tri[0][0], tri[0][1] + .05, tri[2][0], tri[2][1] + .05)
    gbar(tri[1][0], tri[1][1] + .05, tri[2][0], tri[2][1] + .05)
    gbar(tri[0][0] - .02, tri[0][1], tri[1][0] + .02, tri[1][1])
    gbar(tri[0][0] + .3, tri[0][1] + .15, tri[1][0] - .3, tri[2][1] - .55)
    gbar(tri[1][0] - .3, tri[0][1] + .15, tri[0][0] + .3, tri[2][1] - .55)

    # ---- tall arched windows on the long sides and the back wall
    def tall_window(w, uc, z0w=1.4, ww=1.5, wh=5.0):
        z0w += zg - z0                                    # wall v is measured from z0
        arch_ring(m, w, uc - ww / 2 - .14, z0w - .10, ww + .28, wh + .24, .14, 0, .09, TRIM)
        arch_glass(m, w, uc - ww / 2, z0w, ww, wh, .045, GLASS_D)
        if lod == 0:
            m.panel("plastic", w, uc - .03, z0w, .06, wh - ww / 2, .075, TRIM)
            m.panel("plastic", w, uc - ww / 2, z0w + wh - ww / 2 - .03, ww, .06, .075, TRIM)
            m.block("plastic", w, uc - ww / 2 - .10, z0w - .10, ww + .20, .10, 0, .12, TRIM)

    for uu in (0.0, UF):
        w = Wall(F(uu, UB, 0)[:2], F(uu, 0, 0)[:2], z0, ze) if uu == 0 else \
            Wall(F(uu, 0, 0)[:2], F(uu, UB, 0)[:2], z0, ze)
        for k in range(6):
            tall_window(w, 2.6 + k * 4.454)
        # pilaster strips between the windows: the real side walls are articulated, not flat
        for uc in (.62, 4.83, 9.28, 13.74, 18.19, 22.64, 26.85):
            m.block("plaster", w, uc - .15, ZW + .45, .30, 6.33, 0, .09, TRIM)
            m.block("plaster", w, uc - .23, ZW + .45 + 6.33, .46, .22, 0, .13, TRIM)
    wBk = Wall(F(UF, UB, 0)[:2], F(0, UB, 0)[:2], z0, ze)
    for uc in (5.6, 10.7):
        tall_window(wBk, uc)
    # round window in the back gable
    rw = Wall(F(UF, UB, 0)[:2], F(0, UB, 0)[:2], ze, zr)
    rcx, rcz = UF / 2, 1.35
    for k in range(12):
        a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        p = lambda rr, aa: rw.at(rcx + rr * math.cos(aa), rcz + rr * math.sin(aa), .05)
        m.quad("plaster", p(.55, a0), p(.55, a1), p(.78, a1), p(.78, a0), color=TRIM)
        m.tri("glass", [rw.at(rcx, rcz, .03), p(.55, a0), p(.55, a1)], color=GLASS_D)

    # ---- entrance porch tower (projecting from the front gable)

    def octpoly(cu, cv, R):
        return [F(cu + R * math.cos(math.radians(22.5 + 45 * k)),
                  cv + R * math.sin(math.radians(22.5 + 45 * k)), 0)[:2] for k in range(8)]

    def rev8(cxy, rings, color, mat="roof_metal"):
        """Octagonal revolve aligned with the belfry faces (vertices at 22.5+45k deg)."""
        ang = [math.radians(22.5 + 45 * k) for k in range(8)]
        rows = [np.array([[cxy[0] + r * math.cos(a), cxy[1] + r * math.sin(a), z]
                          for a in ang]) for r, z in rings]
        for i in range(len(rows) - 1):
            for k in range(8):
                j = (k + 1) % 8
                m.quad(mat, rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k], color)
        for k in range(8):
            m.tri(mat, [rows[-1][k], rows[-1][(k + 1) % 8],
                        (cxy[0], cxy[1], rings[-1][1] + .10)], color=color)

    por = [F(5.75, -1.1, 0)[:2], F(10.55, -1.1, 0)[:2], F(10.55, 1.7, 0)[:2], F(5.75, 1.7, 0)[:2]]
    m.prism("plaster", por, z0, zg + 8.70, color=wc, top=True)
    # cornice band under the belfry (covers the belfry footprint)
    m.prism("plaster", [F(5.50, -1.62, 0)[:2], F(10.80, -1.62, 0)[:2],
                        F(10.80, 1.82, 0)[:2], F(5.50, 1.82, 0)[:2]],
            zg + 8.70, zg + 9.0, color=TRIM, top=True)

    # ---- doors: dark wood double leaves with gold crosses, white frame
    wPf = Wall(F(5.75, -1.1, 0)[:2], F(10.55, -1.1, 0)[:2], z0, zg + 8.70)
    for su in (-1, 1):                                    # jambs
        m.block("plaster", wPf, 8.15 + su * 1.35 - (.2 if su < 0 else 0), ZW + .75, .2, 3.0, 0, .08, TRIM)
    m.block("plaster", wPf, 6.75, ZW + 3.55, 2.8, .2, 0, .08, TRIM)   # lintel
    m.quad("door", F(6.95, -1.13, zg + .75), F(9.35, -1.13, zg + .75),
           F(9.35, -1.13, zg + 3.55), F(6.95, -1.13, zg + 3.55), color="#241a10")
    wDr = Wall(F(6.95, -1.13, 0)[:2], F(9.35, -1.13, 0)[:2], zg + .75, zg + 3.55)
    for su in (-1, 1):
        u0 = 8.15 + su * .02 - (.0 if su > 0 else 1.18)
        m.quad("door", F(u0 + .02, -1.142, zg + .77), F(u0 + 1.16, -1.142, zg + .77),
               F(u0 + 1.16, -1.142, zg + 3.53), F(u0 + .02, -1.142, zg + 3.53), color="#5d4028")
        if lod == 0:
            m.panel("wood", wDr, u0 + .12 - 6.95, .12, .96, 2.5, .022, "#4a3423")
            for bw, bh, bu, bv in ((.06, .46, su * .55 - .03, 1.42), (.34, .06, su * .55 - .17, 1.62)):
                m.block("metal", wDr, bu + 1.2, bv, bw, bh, .05, .085, ac)

    # ---- khachkar cross panel above the doors
    m.block("plaster", wPf, 1.25, ZW + 5.70, 2.3, 1.7, 0, .12, TRIM)
    m.block("metal_dark", wPf, 2.32, ZW + 5.92, .16, 1.26, .13, .175, BRONZE)
    m.block("metal_dark", wPf, 1.75, ZW + 6.47, 1.0, .16, .13, .175, BRONZE)
    if lod == 0:
        for bu, bv, bw, bh in ((1.37, 5.82, 2.06, .05), (1.37, 7.23, 2.06, .05),
                               (1.37, 5.87, .05, 1.36), (3.38, 5.87, .05, 1.36)):
            m.block("metal_dark", wPf, bu, ZW + bv, bw, bh, .13, .155, BRONZE)

    # ---- wooden slat collar band with the church name (3 languages)
    CB0, CB1 = zg + 3.65, zg + 5.05
    col = [F(5.57, -1.28, 0)[:2], F(10.73, -1.28, 0)[:2], F(10.73, 1.88, 0)[:2], F(5.57, 1.88, 0)[:2]]
    m.prism("wood", col, CB0, CB1, color=WOOD, top=True)
    wCf = Wall(F(5.57, -1.28, 0)[:2], F(10.73, -1.28, 0)[:2], CB0, CB1)
    wCl = Wall(F(5.57, 1.88, 0)[:2], F(5.57, -1.28, 0)[:2], CB0, CB1)
    wCr = Wall(F(10.73, -1.28, 0)[:2], F(10.73, 1.88, 0)[:2], CB0, CB1)
    if lod == 0:                                          # slat texture
        for w, L in ((wCf, 5.16), (wCl, 3.16), (wCr, 3.16)):
            x = .10
            while x < L - .08:
                m.block("wood", w, x, 0, .055, 1.4, 0, .02, WOOD_D)
                x += .26
    hF = .40
    tw = sign_width("СВ. БОГОРОДИЦА", hF)
    sign_text(m, wCf, (wCf.L - tw) / 2, .43, hF, "СВ. БОГОРОДИЦА", "#f0e8d2", n0=.03, n1=.075)
    hS, pit = .24, .26
    for s, bl in zip(("ARMENIAN", "APOSTOLIC", "CHURCH", "HOLY MOTHER", "OF GOD"),
                     (1.10, .84, .58, .32, .06)):
        tw = sign_width(s, hS)
        sign_text(m, wCl, (wCl.L - tw) / 2, bl, hS, s, "#f0e8d2", n0=.03, n1=.07)
    for s, bl in zip(("АРМЕНСКА", "ЦЪРКВА", "СВ.", "БОГОРОДИЦА"), (1.10, .84, .58, .32)):
        tw = sign_width(s, hS)
        sign_text(m, wCr, (wCr.L - tw) / 2, bl, hS, s, "#f0e8d2", n0=.03, n1=.07)

    # ---- octagonal belfry on corner columns, cornice, golden spire
    cxy = F(PC[0], PC[1], 0)[:2]
    RB = 1.85
    octw = octpoly(PC[0], PC[1], RB)
    m.prism("plastic", octpoly(PC[0], PC[1], RB), zg + 8.94, zg + 9.01, color="#3a3630", top=True)
    openk = int(np.argmax([Wall(octw[k], octw[(k + 1) % 8], 0, 1).n @ (-n) for k in range(8)]))
    for k in range(8):
        w = Wall(octw[k], octw[(k + 1) % 8], zg + 9.0, zg + 12.0)
        m.wall("plaster", w, [Opening(.22, .42, w.L - .44, 2.20, .10)], color=TRIM)
        if k == openk:                       # street face left open, bell visible
            bc = w.at(w.L / 2, 0, -.12)
            m.revolve("metal", [(.06, zg + 11.55), (.20, zg + 11.32), (.28, zg + 10.95), (.33, zg + 10.78)],
                      (bc[0], bc[1], 0), sides=8, color="#8a6c3a", smooth=False)
        elif lod == 0:
            m.panel("plastic", w, .22, .42, w.L - .44, 2.20, -.16, "#171b1f")
            m.panel("glass", w, .22, .42, w.L - .44, 2.20, -.06, GLASS_D)
        else:
            m.panel("glass", w, .22, .42, w.L - .44, 2.20, .02, GLASS_D)
        if k != openk:
            m.block("plastic", w, w.L / 2 - .04, .42, .08, 2.20, .02, .07, TRIM)
            m.block("plastic", w, .22, 1.48, w.L - .44, .08, .02, .07, TRIM)
    for a in octw:
        m.tube("plastic", [(a[0], a[1], zg + 9.0), (a[0], a[1], zg + 12.0)], .10, 6, TRIM)
    m.prism("plaster", octpoly(PC[0], PC[1], 2.05), zg + 12.0, zg + 12.35, color=TRIM, top=True)
    rev8(cxy, [(1.95, zg + 12.35), (1.78, zg + 13.3), (1.28, zg + 14.7),
               (.70, zg + 15.9), (.25, zg + 16.6), (.03, zg + 16.9)], ac, mat="roof_metal")
    cross(m, cxy[0], cxy[1], zg + 16.9, h=1.7, w=.07)

    # ---- secondary corner turret (front-left) with grey spire
    tur = [F(.4, -.6, 0)[:2], F(2.2, -.6, 0)[:2], F(2.2, 1.2, 0)[:2], F(.4, 1.2, 0)[:2]]
    m.prism("plaster", tur, z0, zg + 9.8, color=wc, top=True)
    m.prism("plaster", [F(.28, -.72, 0)[:2], F(2.32, -.72, 0)[:2], F(2.32, 1.32, 0)[:2], F(.28, 1.32, 0)[:2]],
            zg + 9.8, zg + 10.05, color=TRIM, top=True)
    twr = [Wall(F(.4, -.6, 0)[:2], F(2.2, -.6, 0)[:2], zg + 10.05, zg + 11.55),
           Wall(F(2.2, -.6, 0)[:2], F(2.2, 1.2, 0)[:2], zg + 10.05, zg + 11.55),
           Wall(F(2.2, 1.2, 0)[:2], F(.4, 1.2, 0)[:2], zg + 10.05, zg + 11.55),
           Wall(F(.4, 1.2, 0)[:2], F(.4, -.6, 0)[:2], zg + 10.05, zg + 11.55)]
    for w in twr:
        if lod == 0:
            m.wall("plaster", w, [Opening(.35, .35, w.L - .70, .95, .10)], color=TRIM)
        else:
            m.wall("plaster", w, color=TRIM)
        m.panel("plastic", w, .35, .35, w.L - .70, .95, -.15, "#171b1f")
    m.prism("plaster", [F(.28, -.72, 0)[:2], F(2.32, -.72, 0)[:2], F(2.32, 1.32, 0)[:2], F(.28, 1.32, 0)[:2]],
            zg + 11.55, zg + 11.80, color=TRIM, top=True)
    apx = F(1.3, .3, zg + 14.3)
    bc = [F(.28, -.72, zg + 11.80), F(2.32, -.72, zg + 11.80), F(2.32, 1.32, zg + 11.80), F(.28, 1.32, zg + 11.80)]
    for k in range(4):
        m.tri("roof_metal", [bc[k], bc[(k + 1) % 4], apx], color=GREY)
    cross(m, F(1.3, .3, 0)[0], F(1.3, .3, 0)[1], zg + 14.3, h=1.0, w=.05)

    # ---- raised platform, steps, railings, porch columns
    m.prism("concrete", [F(3.9, -2.9, 0)[:2], F(12.4, -2.9, 0)[:2], F(12.4, .05, 0)[:2], F(3.9, .05, 0)[:2]],
            z0, zg + .75, color=CONC, top=True)
    for k, (va, vb, tz) in enumerate(((-3.2, -2.9, .50), (-3.5, -3.2, .25), (-3.8, -3.5, .02))):
        m.prism("concrete", [F(6.4, va, 0)[:2], F(9.9, va, 0)[:2], F(9.9, vb, 0)[:2], F(6.4, vb, 0)[:2]],
                z0, zg + tz, color="#b7b1a4", top=True)
    if lod == 0:
        for uu, d2 in ((3.98, -1), (12.32, 1)):
            w = Wall(F(uu, 0, 0)[:2], F(uu, -2.9, 0)[:2], zg + .75, zg + 1.62) if d2 < 0 else \
                Wall(F(uu, -2.9, 0)[:2], F(uu, 0, 0)[:2], zg + .75, zg + 1.62)
            m.block("metal_dark", w, 0, .80, w.L, .07, -.035, .035, BLACK)
            for vv in (-2.8, -1.75, -.7):
                m.tube("metal_dark", [(F(uu, vv, 0)[0], F(uu, vv, 0)[1], zg + .75),
                                      (F(uu, vv, 0)[0], F(uu, vv, 0)[1], zg + 1.62)], .025, 5, BLACK)
        for u0, u1 in ((3.9, 6.3), (10.0, 12.4)):
            w = Wall(F(u0, -2.87, 0)[:2], F(u1, -2.87, 0)[:2], zg + .75, zg + 1.62)
            m.block("metal_dark", w, 0, .80, w.L, .07, -.035, .035, BLACK)
            for uu in (u0 + .1, (u0 + u1) / 2, u1 - .1):
                m.tube("metal_dark", [(F(uu, -2.84, 0)[0], F(uu, -2.84, 0)[1], zg + .75),
                                      (F(uu, -2.84, 0)[0], F(uu, -2.84, 0)[1], zg + 1.62)], .025, 5, BLACK)
    for su in (-1, 1):
        cu = 8.15 + su * 2.6
        m.prism("plaster", [F(cu - .2, -1.7, 0)[:2], F(cu + .2, -1.7, 0)[:2],
                            F(cu + .2, -1.3, 0)[:2], F(cu - .2, -1.3, 0)[:2]],
                zg + .75, zg + 1.35, color=BLACK, top=True)
        m.tube("plastic", [(F(cu, -1.5, 0)[0], F(cu, -1.5, 0)[1], zg + 1.35),
                           (F(cu, -1.5, 0)[0], F(cu, -1.5, 0)[1], zg + 3.75)], .15, 8, TRIM)
        m.prism("plaster", [F(cu - .24, -1.74, 0)[:2], F(cu + .24, -1.74, 0)[:2],
                            F(cu + .24, -1.26, 0)[:2], F(cu - .24, -1.26, 0)[:2]],
                zg + 3.75, zg + 3.89, color=TRIM, top=True)

    # ---- downpipes at the corners
    for uu, vv in ((.25, -.07), (16.05, -.07), (.25, UB + .07), (16.05, UB + .07)):
        q = F(uu, vv, 0)[:2]
        m.tube("plastic", [(q[0], q[1], zg + .3), (q[0], q[1], ze - .3)], .055, 6, "#dcdad2")