"""Румънска православна църква "Св. Троица" (Romanian Orthodox church, 1908) -
modelled from the real 15-point footprint (rectangular body 21.4 x 15.5, two
corner towers 3.7 m deep flush with the west facade, recessed central bay,
east apse arc R 4.2) and the cityphotos:
  - whitish roughcast walls with ochre trim, grey plinth, gable roof;
  - west front: projecting 3-arch porch (dark glazed screens, ochre arch
    trims, cornice, three small gold domes, steps, name lettering on the
    central arch), tall arched windows with ochre surrounds, corbel arcatures
    under the eaves, big round-arch composition with alternating ochre/white
    voussoirs, gold medallion and two lancets, pediment with cross;
  - two corner towers: square base, octagonal louvered stage, cornices, pale
    gold domes with crosses; apse with half-dome.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall

WALL = "#e6e3da"      # whitish roughcast
WALL2 = "#d4d0c4"     # shaded white
OCHRE = "#cfa94f"     # trim
OCHRE_D = "#a8863a"
TRIMW = "#f1eee4"
PLINTH = "#b0ada2"
GLASS_D = "#242b31"
GOLD = "#c0a763"      # faded pale-gold domes
GOLD_D = "#9c8547"
ROOF = "#5b625c"      # grey-green metal roof
METAL = "#33383c"
PLATE = "#20262b"
TXTC = "#efeadd"

# local frame: origin at the SW MRR corner, u east along the nave (0..28.7),
# w north (0..15.55). Heights below are metres above b.zg.
_O = np.array([2572.17, 2477.09])
_U = np.array([0.98537, -0.17102])
_W = np.array([0.17102, 0.98537])

EAVE = 8.8            # eaves above ground
RIDGE = 12.2
VC = 7.77             # nave centre line
TW_W = 3.7            # tower depth (u)
APSE_C, APSE_R = (24.63, 7.55), 4.2

_Z0G = -39.0


def F(a, c, z):
    p = _O + _U * a + _W * c
    return (float(p[0]), float(p[1]), z)


def LW(a, c):
    p = _O + _U * a + _W * c
    return (float(p[0]), float(p[1]))


def _w3(want):
    """Normalise a `want` direction to 3D (2D inputs are horizontal)."""
    if want is None:
        return None
    v = np.asarray(want, float)
    return (float(v[0]), float(v[1]), float(v[2])) if v.size == 3 else (float(v[0]), float(v[1]), 0.0)


def tri3(m, mat, pts, color, want=None):
    a, b, c = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    w3 = _w3(want)
    if w3 is not None and float(np.dot(n, np.asarray(w3))) < 0:
        pts = (pts[0], pts[2], pts[1])
    m.tri(mat, pts, color=color)


def quad4(m, mat, pts, color, want=None):
    a, b, c, d = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, d - a)
    w3 = _w3(want)
    if w3 is not None and float(np.dot(n, np.asarray(w3))) < 0:
        pts = (pts[0], pts[3], pts[2], pts[1])
    m.quad(mat, *pts, color=color)


def bar(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .5)), ((0, .5), (.46, .5)),
          ((.46, .5), (.46, 0)), ((.46, 0), (0, 0))],
    "Т": [((.295, 0), (.295, .93)), ((0, .93), (.59, .93))],
    "М": [((0, 0), (0, .93)), ((.68, 0), (.68, .93)), ((0, .93), (.34, .12)), ((.34, .12), (.68, .93))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Ц": [((0, 0), (0, .93)), ((.5, -.1), (.5, .93)), ((0, .93), (.5, .93)), ((.42, .05), (.62, -.13))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.3, .93)), ((0, .46), (.42, .46)), ((.42, .46), (.42, 0)), ((.42, 0), (0, 0))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, 0))],
    "Ч": [((.56, 0), (.56, .93)), ((.56, .45), (.08, .45)), ((.08, .45), (.08, .93))],
    "„": [((.06, .9), (.15, .7)), ((.26, .9), (.35, .7))],
    # latin capitals for the Romanian lines (photo 2)
    "A": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "B": [((0, 0), (0, .93)), ((0, .93), (.44, .93)), ((.44, .93), (.44, .52)), ((.44, .52), (0, .52)),
          ((0, .52), (.5, .52)), ((.5, .52), (.5, 0)), ((.5, 0), (0, 0))],
    "C": [((.56, .93), (0, .93)), ((0, .93), (0, 0)), ((0, 0), (.56, 0))],
    "D": [((0, 0), (0, .93)), ((0, .93), (.40, .93)), ((.40, .93), (.56, .68)), ((.56, .68), (.56, .25)),
          ((.56, .25), (.40, 0)), ((.40, 0), (0, 0))],
    "E": [((.56, .93), (0, .93)), ((0, .93), (0, 0)), ((0, 0), (.56, 0)), ((0, .46), (.44, .46))],
    "F": [((.56, .93), (0, .93)), ((0, .93), (0, 0)), ((0, .46), (.44, .46))],
    "H": [((0, 0), (0, .93)), ((.56, 0), (.56, .93)), ((0, .46), (.56, .46))],
    "I": [((0, 0), (0, .93))],
    "M": [((0, 0), (0, .93)), ((0, .93), (.32, .10)), ((.32, .10), (.64, .93)), ((.64, .93), (.64, 0))],
    "N": [((0, 0), (0, .93)), ((0, .93), (.56, 0)), ((.56, 0), (.56, .93))],
    "O": [((0, 0), (0, .93)), ((0, .93), (.56, .93)), ((.56, .93), (.56, 0)), ((.56, 0), (0, 0))],
    "P": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .50)), ((.46, .50), (0, .50))],
    "R": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .50)), ((.46, .50), (0, .50)),
          ((.20, .50), (.56, 0))],
    "S": [((.56, .93), (0, .93)), ((0, .93), (0, .52)), ((0, .52), (.56, .52)), ((.56, .52), (.56, 0)),
          ((.56, 0), (0, 0))],
    "T": [((0, .93), (.56, .93)), ((.28, .93), (.28, 0))],
    "X": [((0, 0), (.56, .93)), ((0, .93), (.56, 0))],
    "Л": [((0, 0), (.10, .93)), ((.10, .93), (.56, .93)), ((.56, .93), (.56, 0))],
    ".": [((0, .03), (.1, .03))],
}


def text_width(s, h):
    adv = sum((.38 if ch == " " else (.8 if ch == "М" else .72)) * h for ch in s[:-1])
    return adv + .62 * h


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            bar(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += (.8 if ch == "М" else .72) * h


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


def mini_arcade(m, w, u0, u1, v, col=OCHRE):
    """Row of small corbel arches under the eaves."""
    n = max(1, int((u1 - u0) / 0.55))
    for k in range(n):
        uc = u0 + (k + 0.5) * (u1 - u0) / n
        wd = (u1 - u0) / n * 0.62
        rad = wd / 2
        m.quad("plaster", w.at(uc - rad - 0.05, v - 0.05, 0.05), w.at(uc - rad, v - 0.05, 0.05),
               w.at(uc - rad, v + 0.28, 0.05), w.at(uc - rad - 0.05, v + 0.28, 0.05), col)
        m.quad("plaster", w.at(uc + rad, v - 0.05, 0.05), w.at(uc + rad + 0.05, v - 0.05, 0.05),
               w.at(uc + rad + 0.05, v + 0.28, 0.05), w.at(uc + rad, v + 0.28, 0.05), col)
        for j in range(3):
            a0, a1 = math.pi * j / 3, math.pi * (j + 1) / 3
            q = lambda rr, a: w.at(uc + rr * math.cos(a), v + 0.28 + rr * math.sin(a), 0.05)
            m.quad("plaster", q(rad + 0.05, a0), q(rad + 0.05, a1), q(rad, a1), q(rad, a0), col)


def ngon(ac, cc, R, n, a0=0.0):
    return [F(ac + R * math.cos(a0 + 2 * math.pi * k / n), cc + R * math.sin(a0 + 2 * math.pi * k / n), 0)[:2]
            for k in range(n)]


def cross(m, x, y, z, h, t, color, rot=0.0):
    m.box("metal_dark", (x, y, z + h * 0.45), (t, t, h), rot, color)
    m.box("metal_dark", (x, y, z + h * 0.62), (h * 0.62, t, t), rot, color)


def build(b, m, lod, r, P):
    global _Z0G
    ring = [tuple(p) for p in b["ring"]]
    z0, zg = b.z0, b.zg
    _Z0G = z0
    col_w = P.get("wall_color") or WALL
    col_r = P.get("roof_color") or ROOF
    col_t = P.get("accent") or OCHRE

    if lod == 2:
        m.prism("flat", ring, z0, zg + EAVE, color=col_w, top=False)
        quad4(m, "flat", [F(3.7, -0.05, zg + EAVE - 0.05), F(25.2, -0.05, zg + EAVE - 0.05),
                          F(25.2, VC, zg + RIDGE), F(3.7, VC, zg + RIDGE)], col_r, want=(0, 0, 1))
        quad4(m, "flat", [F(3.7, 15.6, zg + EAVE - 0.05), F(3.7, VC, zg + RIDGE),
                          F(25.2, VC, zg + RIDGE), F(25.2, 15.6, zg + EAVE - 0.05)], col_r, want=(0, 0, 1))
        m.prism("flat", [F(-2.6, 4.2, 0)[:2], F(0.02, 4.2, 0)[:2], F(0.02, 11.35, 0)[:2], F(-2.6, 11.35, 0)[:2]],
                zg, zg + 4.95, color=col_w, top=True)
        m.polygon("flat", [F(-0.02, 4.4, 0)[:2], F(3.77, 4.4, 0)[:2], F(3.77, 11.08, 0)[:2], F(-0.02, 11.08, 0)[:2]],
                  zg + EAVE, color=col_w)
        for cc in (2.2, 13.31):
            m.prism("flat", [F(3.62, cc - 2.2, 0)[:2], F(7.5, cc - 2.2, 0)[:2], F(7.5, cc + 2.2, 0)[:2], F(3.62, cc + 2.2, 0)[:2]],
                    zg + EAVE - 0.2, zg + 12.2, color=col_w, top=True)
            cx, cy = LW(5.56, cc)
            m.revolve("flat", [(1.9, 0), (1.2, 1.6), (0.05, 2.3)], (cx, cy, zg + 12.2), sides=8, color=GOLD)
        cx, cy = LW(*APSE_C)
        m.revolve("flat", [(APSE_R + 0.05, 0), (3.0, 1.5), (1.2, 2.4), (0.05, 2.7)], (cx, cy, zg + EAVE), sides=8, color=GOLD)
        return

    # ---------------- body
    m.prism("plaster_rough", ring, z0, zg + EAVE, color=col_w, top=False)
    pl = list(Polygon(ring).buffer(0.02).exterior.coords)[:-1]
    m.prism("stone", pl, z0, zg + 0.55, color=PLINTH, top=True)
    # eaves cornice following the whole ring (incl. apse)
    cor = list(Polygon(ring).buffer(0.10).exterior.coords)[:-1]
    m.prism("plaster", cor, zg + EAVE - 0.25, zg + EAVE + 0.05, color=TRIMW, top=True)

    # ---------------- gable roof
    quad4(m, "roof_metal", [F(3.6, -0.08, zg + EAVE - 0.05), F(25.25, -0.08, zg + EAVE - 0.05),
                            F(25.25, VC, zg + RIDGE), F(3.6, VC, zg + RIDGE)], col_r, want=(0, 0, 1))
    quad4(m, "roof_metal", [F(3.6, 15.63, zg + EAVE - 0.05), F(3.6, VC, zg + RIDGE),
                            F(25.25, VC, zg + RIDGE), F(25.25, 15.63, zg + EAVE - 0.05)], col_r, want=(0, 0, 1))
    quad4(m, "roof_metal", [F(3.5, VC - 0.18, zg + RIDGE + 0.08), F(25.3, VC - 0.18, zg + RIDGE + 0.08),
                            F(25.3, VC + 0.18, zg + RIDGE + 0.08), F(3.5, VC + 0.18, zg + RIDGE + 0.08)],
          GOLD_D, want=(0, 0, 1))
    # east gable piece above the apse
    tri3(m, "plaster_rough", [F(25.18, -0.02, zg + EAVE - 0.05), F(25.18, 15.57, zg + EAVE - 0.05),
                              F(25.18, VC, zg + RIDGE - 0.05)], col_w, want=tuple(_U))

    # ---------------- central dome over the crossing (rises behind the pediment)
    dx, dy = LW(10.5, VC)
    m.prism("plaster", ngon(10.5, VC, 1.95, 12), zg + 11.0, zg + 13.4, color=col_w, top=False)
    if lod == 0:
        for k in range(6):                                       # drum windows
            t = 2 * math.pi * (k + 0.5) / 6
            px, py = dx + 1.95 * math.cos(t), dy + 1.95 * math.sin(t)
            wl = Wall((px - 0.5 * math.sin(t), py + 0.5 * math.cos(t)),
                      (px + 0.5 * math.sin(t), py - 0.5 * math.cos(t)), zg + 11.2, zg + 13.2)
            arch_glass(m, wl, wl.L / 2 - 0.3, 0.3, 0.6, 1.5, 0.05, GLASS_D, segs=4)
    m.prism("plaster", ngon(10.5, VC, 2.15, 12), zg + 13.4, zg + 13.65, color=col_t, top=True)
    m.revolve("roof_metal", [(2.2, zg + 13.65), (1.9, zg + 14.15), (1.35, zg + 14.6),
                             (0.5, zg + 14.85), (0.05, zg + 14.95)],
              (dx, dy, 0), sides=14 if lod == 0 else 8, color=GOLD)
    cross(m, dx, dy, zg + 14.95, 0.95, 0.08, METAL)

    # ---------------- apse half-dome
    cx, cy = LW(*APSE_C)
    m.revolve("roof_metal", [(APSE_R + 0.1, zg + 7.3), (APSE_R - 0.25, zg + 8.3),
                             (APSE_R - 1.2, zg + 9.3), (APSE_R - 2.5, zg + 10.0),
                             (0.7, zg + 10.4), (0.05, zg + 10.5)],
              (cx, cy, 0), sides=14 if lod == 0 else 10, color=GOLD)

    # ---------------- west facade (projecting central bay, front face at u~0)
    wF = Wall(LW(0.02, 11.07), LW(0.02, 4.4), zg, zg + EAVE + 0.1)
    uc, vc = wF.L / 2, 5.9                                           # arch centrelines
    q = lambda rr, t, nn: wF.at(uc + rr * math.cos(t), vc + rr * math.sin(t), nn)
    for k in range(12):                                          # plain ochre arch band, white rim
        t0, t1 = math.pi * k / 12, math.pi * (k + 1) / 12
        m.quad("plaster", q(1.95, t0, 0.07), q(2.62, t0, 0.07), q(2.62, t1, 0.07), q(1.95, t1, 0.07),
               TRIMW if k % 2 == 0 else col_t)
        m.quad("plaster", q(2.62, t0, 0.07), q(2.78, t0, 0.07), q(2.78, t1, 0.07), q(2.62, t1, 0.07), TRIMW)
    m.quad("plaster", wF.at(uc - 2.62, 4.95, 0.07), wF.at(uc - 1.95, 4.95, 0.07),
           wF.at(uc - 1.95, vc, 0.07), wF.at(uc - 2.62, vc, 0.07), col_t)
    m.quad("plaster", wF.at(uc + 1.95, 4.95, 0.07), wF.at(uc + 2.62, 4.95, 0.07),
           wF.at(uc + 2.62, vc, 0.07), wF.at(uc + 1.95, vc, 0.07), col_t)
    if lod == 0:
        for sgn in (-1, 1):                                      # pilaster strips at the bay corners
            m.block("plaster", wF, uc + sgn * 3.1 - 0.14, 0.0, 0.28, 7.9, 0, 0.07, TRIMW)
            m.block("plaster", wF, uc + sgn * 3.1 - 0.19, 7.65, 0.38, 0.25, 0, 0.1, col_t)
        mini_arcade(m, wF, 0.35, wF.L - 0.35, 8.4)               # corbel arcade under the eaves
    # inner field, medallion, lancets
    arch_glass(m, wF, uc - 1.95, 4.9, 3.9, 2.95, 0.04, WALL2, segs=8)
    for k in range(10):                                          # gold medallion
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        m.tri("plaster", [wF.at(uc, 6.55, 0.09),
                          wF.at(uc + 0.62 * math.cos(a0), 6.55 + 0.62 * math.sin(a0), 0.09),
                          wF.at(uc + 0.62 * math.cos(a1), 6.55 + 0.62 * math.sin(a1), 0.09)], color=GOLD)
    if lod == 0:
        for s in (-1, 1):                                        # two lancets
            uu = uc + s * 0.68
            arch_ring(m, wF, uu - 0.34, 4.95, 0.68, 1.6, 0.09, 0.05, 0.11, TRIMW, segs=4)
            arch_glass(m, wF, uu - 0.34, 4.95, 0.68, 1.6, 0.08, GLASS_D, segs=4)
        # ornamental cross relief in the pediment tympanum
        m.block("plaster", wF, uc - 0.07, 9.35, 0.14, 0.8, 0.06, 0.14, col_t)
        m.block("plaster", wF, uc - 0.32, 9.82, 0.64, 0.14, 0.06, 0.14, col_t)
    # pediment (plane just in front of the bay face)
    tri3(m, "plaster_rough", [F(-0.03, 11.3, zg + 8.85), F(-0.03, 4.25, zg + 8.85),
                              F(-0.03, VC, zg + RIDGE)], col_w, want=tuple(-_U))
    for s in (1, -1):                                            # raking cornice bands
        tri3(m, "plaster", [F(-0.08, VC, zg + RIDGE + 0.10), F(-0.08, VC + s * 3.75, zg + RIDGE - 3.32),
                            F(-0.08, VC + s * 3.52, zg + RIDGE - 3.32)], col_t, want=tuple(-_U))
    tri3(m, "plaster", [F(-0.08, VC, zg + RIDGE + 0.10), F(-0.08, VC + 3.75, zg + RIDGE - 3.32),
                        F(-0.08, VC + 3.52, zg + RIDGE - 3.32)], col_t, want=tuple(-_U))
    tri3(m, "plaster", [F(-0.08, VC, zg + RIDGE + 0.10), F(-0.08, VC - 3.52, zg + RIDGE - 3.32),
                        F(-0.08, VC - 3.75, zg + RIDGE - 3.32)], col_t, want=tuple(-_U))
    cross(m, *LW(-0.15, VC), zg + RIDGE + 0.05, 1.1, 0.09, METAL)

    # ---------------- side walls: tall arched windows, arcatures, pilasters
    # ring is CCW: south wall (v=0) runs u increasing, north wall u decreasing
    for cline, south in ((0.0, True), (15.55, False)):
        p0, p1 = (LW(4.3, cline), LW(24.6, cline)) if south else (LW(24.6, cline), LW(4.3, cline))
        ws = Wall(p0, p1, zg, zg + EAVE)
        n = 5
        for k in range(n):
            uu = 1.6 + (k + 0.5) * (ws.L - 3.2) / n
            if lod == 0:
                m.block("plaster", ws, uu - 0.72, 3.15, 1.44, 0.16, 0, 0.14, TRIMW)     # sill
                arch_ring(m, ws, uu - 0.55, 3.3, 1.1, 3.6, 0.13, 0.05, 0.11, col_t, segs=6)
                arch_glass(m, ws, uu - 0.55, 3.3, 1.1, 3.6, 0.06, GLASS_D, segs=6)
                if lod == 0:
                    m.quad("plastic", ws.at(uu - 0.55, 5.1, 0.075), ws.at(uu + 0.55, 5.1, 0.075),
                           ws.at(uu + 0.55, 5.16, 0.075), ws.at(uu - 0.55, 5.16, 0.075), TRIMW)
            else:
                arch_glass(m, ws, uu - 0.55, 3.3, 1.1, 3.6, 0.05, GLASS_D, segs=4)
        if lod == 0:
            mini_arcade(m, ws, 0.4, ws.L - 0.4, 8.35)
        for uu in (0.28, ws.L - 0.78):                          # corner pilasters
            m.block("plaster", ws, uu, 0.55, 0.5, EAVE - 1.0, 0, 0.09, TRIMW)
            m.block("plaster", ws, uu - 0.06, EAVE - 0.55, 0.62, 0.22, 0, 0.13, col_t)

    # ---------------- corner towers
    for cc, v0, v1 in ((2.2, 0.0, 4.4), (13.31, 11.07, 15.55)):
        tower(m, zg, lod, cc, col_w, col_t, col_r)

    # ---------------- porch
    porch(m, zg, lod, col_w, col_t)


def tower(m, zg, lod, cc, col_w, col_t, col_r):
    """One corner tower: square base (recessed at u 3.62..7.5) to the eaves,
    octagonal louvered stage, cornice, pale-gold dome and cross.
    Centre of the stage at local (5.56, cc)."""
    a0, a1 = 3.62, 7.5
    v0, v1 = cc - 2.2, cc + 2.2
    # square base already in the ring prism; add trim: cornice + west-face window
    m.prism("plaster", [F(a0 - 0.1, v0 - 0.1, 0)[:2], F(a1 + 0.1, v0 - 0.1, 0)[:2],
                        F(a1 + 0.1, v1 + 0.1, 0)[:2], F(a0 - 0.1, v1 + 0.1, 0)[:2]],
            zg + 8.45, zg + 8.95, color=TRIMW, top=True)
    wW = Wall(F(a0 - 0.02, v1 - 0.25, 0)[:2], F(a0 - 0.02, v0 + 0.25, 0)[:2], zg, zg + 8.5)
    if lod == 0:
        arch_ring(m, wW, wW.L / 2 - 0.6, 3.3, 1.2, 3.9, 0.13, 0.05, 0.11, col_t, segs=6)
        arch_glass(m, wW, wW.L / 2 - 0.6, 3.3, 1.2, 3.9, 0.06, GLASS_D, segs=6)
        mini_arcade(m, wW, 0.2, wW.L - 0.2, 7.9)
    else:
        arch_glass(m, wW, wW.L / 2 - 0.6, 3.3, 1.2, 3.9, 0.05, GLASS_D, segs=4)
    # octagonal louvered stage
    cx, cy = LW(5.56, cc)
    R = 1.92
    octs = ngon(5.56, cc, R, 8, math.pi / 8)
    m.prism("plaster", octs, zg + 8.95, zg + 12.2, color=col_w, top=False)
    for i in range(8):
        wl = Wall(octs[i], octs[(i + 1) % 8], zg + 8.95, zg + 12.2)
        if lod == 0:
            arch_ring(m, wl, wl.L / 2 - 0.5, 9.35 - 8.95, 1.0, 2.5, 0.1, 0.04, 0.09, col_t, segs=5)
            arch_glass(m, wl, wl.L / 2 - 0.5, 9.35 - 8.95, 1.0, 2.5, 0.05, GLASS_D, segs=5)
            for k in range(4):                                   # louver slats
                m.quad("plastic", wl.at(wl.L / 2 - 0.5, 9.75 - 8.95 + k * 0.42, 0.07),
                       wl.at(wl.L / 2 + 0.5, 9.75 - 8.95 + k * 0.42, 0.07),
                       wl.at(wl.L / 2 + 0.5, 9.83 - 8.95 + k * 0.42, 0.07),
                       wl.at(wl.L / 2 - 0.5, 9.83 - 8.95 + k * 0.42, 0.07), "#4a5158")
        else:
            arch_glass(m, wl, wl.L / 2 - 0.5, 9.35 - 8.95, 1.0, 2.5, 0.04, GLASS_D, segs=4)
    m.prism("plaster", ngon(5.56, cc, R + 0.22, 8, math.pi / 8), zg + 12.2, zg + 12.5, color=col_t, top=True)
    m.prism("plaster", ngon(5.56, cc, R - 0.06, 8, math.pi / 8), zg + 12.5, zg + 13.6, color=TRIMW, top=False)
    m.prism("plaster", ngon(5.56, cc, R + 0.10, 8, math.pi / 8), zg + 13.6, zg + 13.82, color=GOLD, top=True)
    m.revolve("plaster", [(R + 0.02, zg + 13.82), (R * 0.72, zg + 14.2), (R * 0.4, zg + 14.45),
                          (0.05, zg + 14.55)],
              (cx, cy, 0), sides=12 if lod == 0 else 8, color=TRIMW)
    cross(m, cx, cy, zg + 14.55, 1.0, 0.08, METAL)


def porch(m, zg, lod, col_w, col_t):
    """3-arch projecting porch in front of the central bay, front face at u=-2.6."""
    a0, a1 = -2.6, 0.02                                           # projects west of the bay face
    c0, c1 = 4.2, 11.35
    arches = ((4.64, 6.44), (6.88, 8.68), (9.12, 10.92))
    wP = Wall(LW(a0, c1), LW(a0, c0), zg, zg + 4.6)              # front face, u runs north->south
    m.prism("plaster_rough", [F(a0, c0, 0)[:2], F(a1, c0, 0)[:2], F(a1, c1, 0)[:2], F(a0, c1, 0)[:2]],
            zg, zg + 4.6, color=col_w, top=False)
    m.prism("stone", [F(a0 - 0.05, c0 - 0.05, 0)[:2], F(a1 + 0.05, c0 - 0.05, 0)[:2],
                      F(a1 + 0.05, c1 + 0.05, 0)[:2], F(a0 - 0.05, c1 + 0.05, 0)[:2]],
            _Z0G, zg + 0.7, color=PLINTH, top=True)
    # arches: dark glazed screens with ochre trims
    for k, (ca, cb) in enumerate(arches):
        wl = Wall(LW(a0, cb), LW(a0, ca), zg, zg + 4.6)
        if lod == 0:
            arch_ring(m, wl, wl.L / 2 - 0.9, 0.7, 1.8, 2.95, 0.13, 0.05, 0.12, col_t, segs=7)
        arch_glass(m, wl, wl.L / 2 - 0.78, 0.7, 1.56, 2.8, 0.06, GLASS_D, segs=7)
        if lod == 0:
            for j in (-0.38, 0.38):                               # glazing bars
                m.quad("metal_dark", wl.at(wl.L / 2 + j - 0.03, 0.75, 0.08), wl.at(wl.L / 2 + j + 0.03, 0.75, 0.08),
                       wl.at(wl.L / 2 + j + 0.03, 3.4, 0.08), wl.at(wl.L / 2 + j - 0.03, 3.4, 0.08), "#3c444b")
            for vv in (1.5, 2.3):
                m.quad("metal_dark", wl.at(wl.L / 2 - 0.77, vv, 0.08), wl.at(wl.L / 2 + 0.77, vv, 0.08),
                       wl.at(wl.L / 2 + 0.77, vv + 0.06, 0.08), wl.at(wl.L / 2 - 0.77, vv + 0.06, 0.08), "#3c444b")
    # piers with capitals + round column shafts at the front edge
    for cp, cw in ((4.2, 0.44), (6.44, 0.44), (8.68, 0.44), (10.92, 0.43)):
        wl = Wall(LW(a0, cp + cw), LW(a0, cp), zg, zg + 4.6)
        m.block("plaster", wl, 0, 2.45, cw, 0.3, 0, 0.12, col_t)  # capital band
        m.block("plaster", wl, -0.03, 4.3, cw + 0.06, 0.3, 0, 0.1, TRIMW)
        mx, my = LW(a0 + 0.02, cp + cw / 2)
        m.prism("plaster", [(mx + 0.27 * math.cos(2 * math.pi * k / 10), my + 0.27 * math.sin(2 * math.pi * k / 10))
                            for k in range(10)], zg + 0.7, zg + 4.35, color=TRIMW, top=True)
    # name lettering on the central arch glass (white on dark)
    wl = Wall(LW(a0, 8.68), LW(a0, 6.88), zg, zg + 4.6)
    lines = (("PATRIARCHIA ROMANA", 0.105, 2.90), ("„SF. TREIME", 0.13, 2.62),
             ("BISERICA ORTODOXA ROMANA", 0.08, 2.36), ("РЪМЪНСКА ПРАВОСЛАВНА ЦЪРКВА", 0.07, 2.14))
    for txt, hh, vv in lines:
        sign_text(m, wl, wl.L / 2 - text_width(txt, hh) / 2, vv, hh, txt, TXTC, 0.09)
    # cornice + flat roof
    m.prism("plaster", [F(a0 - 0.28, c0 - 0.28, 0)[:2], F(a1 + 0.05, c0 - 0.28, 0)[:2],
                        F(a1 + 0.05, c1 + 0.28, 0)[:2], F(a0 - 0.28, c1 + 0.28, 0)[:2]],
            zg + 4.6, zg + 4.95, color=col_t, top=True)
    m.prism("plaster", [F(a0 - 0.2, c0 - 0.2, 0)[:2], F(a1 + 0.05, c0 - 0.2, 0)[:2],
                        F(a1 + 0.05, c1 + 0.2, 0)[:2], F(a0 - 0.2, c1 + 0.2, 0)[:2]],
            zg + 4.95, zg + 5.1, color=TRIMW, top=True)
    # three small domes over the arches
    for (ca, cb) in arches:
        cx, cy = LW(-1.3, (ca + cb) / 2)
        m.revolve("roof_metal", [(0.8, zg + 5.1), (0.72, zg + 5.5), (0.45, zg + 5.85), (0.05, zg + 6.05)],
                  (cx, cy, 0), sides=10 if lod == 0 else 6, color=GOLD)
    # steps (three treads descending west from the podium, which is 0.7 m above zg)
    rot = math.degrees(math.atan2(_U[1], _U[0]))
    for k in range(3):
        top = zg + 0.7 - 0.24 * (k + 1)
        cz = (_Z0G + top) / 2.0
        p = F(a0 - 0.20 - 0.34 * k, VC, 0)
        m.box("concrete", (p[0], p[1], cz), (0.36, 3.4, top - _Z0G), rot, PLINTH)
