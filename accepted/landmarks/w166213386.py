"""Централна минерална баня (Central Mineral Baths, 1913, Beaux-Arts) - modelled
from the real 49-point footprint (big west block, full-width south gallery with
the central portal bay protruding to the street, jagged east courtyard side,
rounded west bulge) and the cityphotos:
  - two storeys of cream / faded-terracotta horizontal banding over a grey
    stone plinth, ochre panels with white-framed windows below, tall arched
    windows alternating with ornamental niches above, painted frieze + cornice;
  - central portal pavilion: giant semicircular arch (cream/tan voussoirs,
    radial-glazed fan), white stone portal with door, plaque with stroke
    lettering "ЦЕНТРАЛНА МИНЕРАЛНА БАНЯ", steps; striped attic, drum and a
    big ribbed red-brown dome with lantern and spike; small corner turrets;
  - round corner pavilions at both ends of the gallery: striped cylinder,
    ochre-panelled drum, ribbed dome; rounded west bulge with modest dome;
  - shallow red-tile hip roofs, tall tapered chimney behind the north roofline.
Params: wall_color, roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall

CREAM = "#e8e0cf"     # stripe light
TAN = "#c09a80"       # stripe dark, faded terracotta
TAN2 = "#a8846c"      # stripe dark, shaded
OCHRE = "#cf9f52"     # ochre panels
OCHRE_D = "#a67c3a"
TRIMW = "#efe9da"     # white stone trim
PLINTH = "#a5a094"    # grey stone plinth
STONE = "#b3ada0"
ROOF = "#85453a"      # red-brown tile
DOME = "#6f4034"      # dome metal, dark red-brown
DOME_D = "#57302a"    # dome ribs / shade
GLASS_D = "#2e3740"
CHIM = "#c9b795"
PLATE = "#2c3138"
TXTC = "#e9e3d3"
FRZ = ("#8d5347", "#5d6b74", "#cfc4ad")

# local frame: origin at the SW MRR corner, u along the south facade (0..74.3),
# w inward to the north (0..87). Heights below are metres above b.zg.
_O = np.array([2858.76, 2387.29])
_U = np.array([0.97941, -0.20196])
_W = np.array([0.20196, 0.97941])

PLAZA = 0.0           # portal ground level
_Z0G = -40.0          # absolute bottom, set in build() so helpers can reach it


def F(a, c, z):
    p = _O + _U * a + _W * c
    return (float(p[0]), float(p[1]), z)


def LW(a, c):
    p = _O + _U * a + _W * c
    return (float(p[0]), float(p[1]))


def tri3(m, mat, pts, color, want=None):
    """Triangle with outward normal; flip it if `want` (3D direction) fails."""
    a, b, c = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    if want is not None and float(np.dot(n, np.asarray(want, float))) < 0:
        pts = (pts[0], pts[2], pts[1])
    m.tri(mat, pts, color=color)


def quad4(m, mat, pts, color, want=None):
    a, b, c, d = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, d - a)
    if want is not None and float(np.dot(n, np.asarray(want, float))) < 0:
        pts = (pts[0], pts[3], pts[2], pts[1])
    m.quad(mat, *pts, color=color)


def bar(m, w, a, b, t, n, color):
    """Flat bar/quad on wall from a to b (wall uv metres), t thick, n out."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


# ---------------------------------------------------------------- stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height.
GLYPHS = {
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .5)), ((0, .5), (.46, .5)),
          ((.46, .5), (.46, 0)), ((.46, 0), (0, 0))],
    "Т": [((.295, 0), (.295, .93)), ((0, .93), (.59, .93))],
    "М": [((0, 0), (0, .93)), ((.68, 0), (.68, .93)), ((0, .93), (.34, .12)), ((.34, .12), (.68, .93))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Ц": [((0, 0), (0, .93)), ((.5, -.1), (.5, .93)), ((0, .93), (.5, .93)), ((.42, .05), (.62, -.13))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.46, .46)), ((.46, .46), (.46, 0)), ((.46, 0), (0, 0))],
    "Я": [((.59, 0), (.59, .93)), ((.59, .93), (.14, .93)), ((.14, .93), (.14, .5)), ((.14, .5), (.59, .5)), ((.3, .5), (.04, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.3, .93)), ((0, .46), (.42, .46)), ((.42, .46), (.42, 0)), ((.42, 0), (0, 0))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, 0))],
    "Ч": [((.56, 0), (.56, .93)), ((.56, .45), (.08, .45)), ((.08, .45), (.08, .93))],
    "„": [((.06, .9), (.15, .7)), ((.26, .9), (.35, .7))],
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
    """Arched dark-glass panel: rectangle + half-circle fan, n metres out."""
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
    """Arch surround: two legs + a half-ring band in front of the wall."""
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


def stripes(m, w, u0, u1, v0, v1, hs=0.62, n=0.045, light=CREAM, dark=TAN):
    """Alternating horizontal stripe bands over a wall (u0..u1, v0..v1 above ground)."""
    v, i = v0, 0
    while v < v1 - 0.06:
        h = min(hs, v1 - v)
        m.quad("plaster", w.at(u0, v, n), w.at(u1, v, n), w.at(u1, v + h, n), w.at(u0, v + h, n),
               light if i % 2 == 0 else dark)
        v += hs
        i += 1


def ngon(ac, cc, R, n, a0=0.0):
    return [F(ac + R * math.cos(a0 + 2 * math.pi * k / n), cc + R * math.sin(a0 + 2 * math.pi * k / n), 0)[:2]
            for k in range(n)]


def dome(m, cx, cy, z0, prof, sides, color, ribs=0, rib_col=None):
    """Ribbed dome: revolve + optional meridian ribs."""
    m.revolve("roof_metal", prof, (cx, cy, z0), sides=sides, color=color)
    if ribs:
        rr = [p[0] for p in prof]
        for k in range(ribs):
            t = 2 * math.pi * k / ribs
            pts = [(cx + r * math.cos(t), cy + r * math.sin(t), z0 + h) for (r, h) in prof[:-1]]
            m.tube("roof_metal", pts, 0.05, sides=4, color=rib_col or DOME_D)


def build(b, m, lod, r, P):
    global _Z0G
    ring = [tuple(p) for p in b["ring"]]
    z0, zg = b.z0, b.zg
    _Z0G = z0
    col_w = P.get("wall_color") or CREAM
    col_r = P.get("roof_color") or ROOF
    eave = zg + 7.5

    if lod == 2:
        m.prism("flat", ring, z0, eave, color=col_w, top=False)
        m.polygon("flat", ring, zg + 7.95, color="#6b675f")
        m.prism("flat", [LW(34.66, 0)[:2], LW(47.54, 0)[:2], LW(47.54, 10)[:2], LW(34.66, 10)[:2]],
                z0, zg + 9.9, color=col_w, top=False)
        for ac, cc in ((3.6, 6.0), (70.4, 6.6)):
            m.prism("flat", ngon(ac, cc, 4.05, 10), z0, zg + 8.3, color=col_w, top=False)
            px, py = LW(ac, cc)
            m.revolve("flat", [(3.45, 0), (2.6, 1.6), (1.6, 2.4), (0.05, 3.1)], (px, py, zg + 12.8),
                      sides=8, color=DOME)
        cx, cy = LW(41.1, 4.6)
        m.revolve("flat", [(3.2, 0), (2.4, 1.9), (1.4, 2.8), (0.05, 3.6)], (cx, cy, zg + 13.6),
                  sides=8, color=DOME)
        m.box("flat", F(48, 84.6, zg + 26), (2.6, 2.6, 34), 0, CHIM)
        quad4(m, "flat", [F(0.2, 0.15, zg + 7.9), F(74.1, 0.15, zg + 7.9), F(71, 8.6, zg + 9.95), F(3.3, 8.6, zg + 9.95)], col_r,
              want=(0, 0, 1))
        return

    # ---------------- body: the real footprint up to the eaves
    m.prism("plaster", ring, z0, eave, color=col_w, top=False)
    m.polygon("roof_bitumen", ring, zg + 7.95, color="#6b675f")
    pl = list(Polygon(ring).buffer(0.02).exterior.coords)[:-1]
    m.prism("stone", pl, z0, zg + 1.3, color=PLINTH, top=True)
    cor = list(Polygon(ring).buffer(0.10).exterior.coords)[:-1]
    m.prism("plaster", cor, zg + 7.45, zg + 7.90, color=TRIMW, top=True)   # eaves cornice all round

    # ---------------- south facade, three gallery segments + portal + ends
    segs = [((0.1, 4.21), (19.5, 4.21)), ((19.67, 5.77), (34.6, 5.77)), ((47.54, 3.38), (74.25, 3.38))]
    walls = {}
    for (a0, c0), (a1, c1) in segs:
        w = Wall(LW(a0, c0), LW(a1, c1), zg, zg + 8.2)
        walls[round(a0)] = (w, a0)
        stripes(m, w, 0, w.L, 1.35, 7.5)
        m.block("plaster", w, 0, 7.52, w.L, 0.33, 0, 0.17, TRIMW)          # eaves cornice
        m.block("plaster", w, 0, 4.42, w.L, 0.16, 0, 0.10, TRIMW)          # string course
        m.block("plaster", w, 0, 7.18, w.L, 0.32, 0, 0.06, "#7d6a55")      # frieze base
        if lod == 0:
            k = 0
            u = 0.3
            while u < w.L - 0.5:                                            # painted frieze squares
                m.quad("plastic", w.at(u, 7.24, 0.07), w.at(u + 0.3, 7.24, 0.07),
                       w.at(u + 0.3, 7.46, 0.07), w.at(u, 7.46, 0.07), FRZ[k % 3])
                u += 0.55
                k += 1
    # portal front + its side returns
    wP = Wall(LW(34.66, 0.02), LW(47.54, 0.02), zg, zg + 9.9)
    stripes(m, wP, 0, wP.L, 1.35, 9.6, light=col_w, dark=TAN)
    wSW = Wall(LW(34.66, 5.77), LW(34.66, 0.02), zg, zg + 8.2)
    wSE = Wall(LW(47.54, 0.02), LW(47.54, 3.34), zg, zg + 8.2)
    for w in (wSW, wSE):
        stripes(m, w, 0, w.L, 1.35, 7.5)
    wE = Wall(LW(74.3, 3.42), LW(74.3, 14.2), zg, zg + 7.5)
    stripes(m, wE, 0, wE.L, 1.35, 7.4)
    wW = Wall(LW(0.02, 18.6), LW(0.02, 4.19), zg, zg + 7.5)
    stripes(m, wW, 0, wW.L, 1.35, 7.4)

    # ---------------- window bays on the three gallery segments
    def put_bay(a0, a1, n):
        pitch = (a1 - a0) / n
        for i in range(n):
            uc = a0 + (i + 0.5) * pitch
            for key, (w, aw) in walls.items():
                if aw - 0.01 <= uc <= aw + w.L + 0.01:
                    u = uc - aw
                    if 1.35 < u < w.L - 1.35:
                        bay(m, w, u, i, lod)
                    break
    put_bay(8.2, 34.0, 7)
    put_bay(48.6, 66.6, 6)

    # ---------------- central portal pavilion
    uc = wP.L / 2                                             # 6.44
    spring, rin = 4.3, 3.5
    # glazed fan inside the big arch
    arch_glass(m, wP, uc - rin, 0.8, 2 * rin, (spring - 0.8) + rin, 0.06, "#9fabb6", mat="plastic", segs=14)
    if lod == 0:
        for k in range(1, 13):                                # radial mullions, light stone
            t = math.pi * k / 13
            bar(m, wP, (uc, spring), (uc + rin * math.cos(t), spring + rin * math.sin(t)), 0.07, 0.09, "#d9d2c2")
        m.quad("metal_dark", wP.at(uc - rin, spring - 0.04, 0.09), wP.at(uc + rin, spring - 0.04, 0.09),
               wP.at(uc + rin, spring + 0.04, 0.09), wP.at(uc - rin, spring + 0.04, 0.09), "#d9d2c2")
    # voussoir band: alternating cream / tan wedges, dark outer border
    for k in range(14):
        t0, t1 = math.pi * k / 14, math.pi * (k + 1) / 14
        q = lambda rr, t, nn: wP.at(uc + rr * math.cos(t), spring + rr * math.sin(t), nn)
        m.quad("plaster", q(rin, t0, 0.075), q(rin + 1.0, t0, 0.075), q(rin + 1.0, t1, 0.075), q(rin, t1, 0.075),
               CREAM if k % 2 == 0 else TAN)
        m.quad("plaster", q(rin + 1.0, t0, 0.075), q(rin + 1.0, t1, 0.075), q(rin + 1.35, t1, 0.075), q(rin + 1.35, t0, 0.075),
               "#6d5343")
        m.quad("plaster", q(rin + 1.35, t0, 0.075), q(rin + 1.6, t0, 0.075), q(rin + 1.6, t1, 0.075), q(rin + 1.35, t1, 0.075),
               TRIMW)
    # white stone portal under the arch
    m.block("plaster", wP, uc - 2.6, 0.75, 5.2, 0.55, 0, 0.16, STONE)            # pedestal band
    for s in (-1, 1):
        m.block("plaster", wP, uc + s * 1.75 - (0.4 if s > 0 else 0), 0.75, 0.4, 2.75, 0, 0.14, TRIMW)   # columns
        m.block("plaster", wP, uc + s * 1.75 - 0.5, 3.5, 1.0, 0.28, 0, 0.2, TRIMW)                        # capitals
    m.block("plaster", wP, uc - 2.3, 3.78, 4.6, 0.3, 0, 0.2, TRIMW)               # entablature
    m.block("plaster", wP, uc - 0.6, 4.08, 1.2, 0.42, 0, 0.12, TRIMW)             # cartouche
    for s in (-1, 1):
        m.block("plaster", wP, uc + s * 1.5 - 0.5, 4.08, 1.0, 0.22, 0, 0.1, TRIMW)
    # door + transom
    m.panel("door", wP, uc - 0.8, 0.75, 1.6, 2.3, 0.05, "#4a3626")
    arch_glass(m, wP, uc - 0.8, 3.05, 1.6, 0.62, 0.05, GLASS_D, segs=6)
    # plaque with the name in stroke lettering, in front of the glass
    m.block("plastic", wP, uc - 1.62, 4.62, 3.24, 0.5, 0.1, 0.17, PLATE)
    tw = text_width("ЦЕНТРАЛНА МИНЕРАЛНА БАНЯ", 0.155)
    sign_text(m, wP, uc - tw / 2, 4.72, 0.155, "ЦЕНТРАЛНА МИНЕРАЛНА БАНЯ", TXTC, 0.19)
    # steps down to the plaza
    m.block("stone", wP, uc - 2.7, 0, 5.4, 0.75, 0, 0.55, STONE)
    for k in range(4):
        m.block("concrete", wP, uc - 2.2, 0, 4.4, 0.75 - 0.19 * (k + 1), 0.55 + 0.34 * k, 0.89 + 0.34 * k, "#b7b1a4")
    # pavilion top cornice, then attic drum + big dome behind it
    m.block("plaster", wP, -0.1, 9.55, wP.L + 0.2, 0.35, 0, 0.15, TRIMW)
    drum(m, zg, 41.1, 4.6, 9.85, 3.45, 13.35, 4)
    dcx, dcy = LW(41.1, 4.6)
    m.prism("plaster", ngon(41.1, 4.6, 3.75, 12), zg + 13.35, zg + 13.68, color=TRIMW, top=True)
    dome(m, dcx, dcy, zg + 13.68,
         [(3.9, 0), (3.6, 1.0), (2.85, 2.0), (1.7, 2.9), (0.55, 3.5), (0.05, 3.7)],
         16, DOME, ribs=8 if lod == 0 else 0, rib_col=DOME_D)
    m.prism("plaster", ngon(41.1, 4.6, 0.45, 8), zg + 17.35, zg + 17.9, color=TRIMW, top=True)
    m.revolve("roof_metal", [(0.55, zg + 17.9), (0.32, zg + 18.2), (0.05, zg + 18.4)],
              (dcx, dcy, 0), sides=8, color=DOME_D)
    m.tube("metal_dark", [(dcx, dcy, zg + 18.35), (dcx, dcy, zg + 20.0)], 0.05, sides=4, color="#3a3f45")

    # small turrets on the pavilion shoulders and the gallery
    for a, c, zb, zt, R in ((35.7, 1.0, 8.3, 10.9, 0.95), (46.5, 1.0, 8.3, 10.9, 0.95),
                            (12.2, 2.3, 7.95, 9.9, 0.8), (64.6, 2.3, 7.95, 9.9, 0.8)):
        px, py = LW(a, c)
        m.prism("plaster", ngon(a, c, R, 10), zg + zb - 0.6, zg + zt, color=col_w, top=False)
        m.prism("plaster", ngon(a, c, R + 0.18, 10), zg + zt, zg + zt + 0.18, color=TRIMW, top=True)
        dome(m, px, py, zg + zt + 0.18, [(R + 0.14, 0), (R * 0.75, 0.5), (R * 0.4, 0.9), (0.04, 1.12)],
             10, DOME)
        m.tube("metal_dark", [(px, py, zg + zt + 1.25), (px, py, zg + zt + 2.0)], 0.035, sides=4, color="#3a3f45")

    # ---------------- round corner pavilions
    for ac, cc in ((3.6, 6.0), (70.4, 6.6)):
        corner_pavilion(m, zg, ac, cc, col_w, lod)

    # ---------------- rounded west bulge (the ring already carries its walls)
    bx, by = LW(6.9, 42.9)
    dome(m, bx, by, zg + 7.9, [(6.3, 0), (5.4, 0.9), (3.6, 1.9), (1.7, 2.6), (0.05, 2.9)], 14, DOME)

    # ---------------- roofs: gallery hip + main-block hip
    quad4(m, "roof_tile", [F(0.2, 0.15, zg + 7.9), F(74.1, 0.15, zg + 7.9), F(71, 8.6, zg + 9.95), F(3.3, 8.6, zg + 9.95)],
          col_r, want=(0, 0, 1))
    quad4(m, "roof_tile", [F(3.3, 8.6, zg + 9.95), F(71, 8.6, zg + 9.95), F(74.1, 16.1, zg + 7.9), F(0.2, 16.1, zg + 7.9)],
          col_r, want=(0, 0, 1))
    quad4(m, "roof_tile", [F(0.3, 19.0, zg + 8.0), F(0.3, 80.2, zg + 8.0), F(16.9, 64.0, zg + 11.6), F(16.9, 35.5, zg + 11.6)],
          col_r, want=(0, 0, 1))
    quad4(m, "roof_tile", [F(33.4, 19.0, zg + 8.0), F(16.9, 35.5, zg + 11.6), F(16.9, 64.0, zg + 11.6), F(33.4, 80.2, zg + 8.0)],
          col_r, want=(0, 0, 1))
    tri3(m, "roof_tile", [F(0.3, 80.2, zg + 8.0), F(33.4, 80.2, zg + 8.0), F(16.9, 64.0, zg + 11.6)], col_r, want=(0, 0, 1))
    tri3(m, "roof_tile", [F(0.3, 19.0, zg + 8.0), F(16.9, 35.5, zg + 11.6), F(33.4, 19.0, zg + 8.0)], col_r, want=(0, 0, 1))

    # ---------------- tall chimney behind the north roofline
    cx, cy = LW(48, 84.6)
    m.prism("plaster", [(cx - 1.45 * _U[0] - 1.45 * _W[0], cy - 1.45 * _U[1] - 1.45 * _W[1]),
                        (cx + 1.45 * _U[0] - 1.45 * _W[0], cy + 1.45 * _U[1] - 1.45 * _W[1]),
                        (cx + 1.45 * _U[0] + 1.45 * _W[0], cy + 1.45 * _U[1] + 1.45 * _W[1]),
                        (cx - 1.45 * _U[0] + 1.45 * _W[0], cy - 1.45 * _U[1] + 1.45 * _W[1])],
            zg + 9.5, zg + 30, color=CHIM, top=False)
    m.prism("plaster", [(cx - 1.1 * _U[0] - 1.1 * _W[0], cy - 1.1 * _U[1] - 1.1 * _W[1]),
                        (cx + 1.1 * _U[0] - 1.1 * _W[0], cy + 1.1 * _U[1] - 1.1 * _W[1]),
                        (cx + 1.1 * _U[0] + 1.1 * _W[0], cy + 1.1 * _U[1] + 1.1 * _W[1]),
                        (cx - 1.1 * _U[0] + 1.1 * _W[0], cy - 1.1 * _U[1] + 1.1 * _W[1])],
            zg + 30, zg + 42.5, color=CHIM, top=False)
    m.box("plaster", (cx, cy, zg + 42.85), (2.6, 2.6, 0.7), 0, "#8a7a62")
    m.tube("metal_dark", [(cx, cy, zg + 43.2), (cx, cy, zg + 46.5)], 0.06, sides=4, color="#4a4f55")


def bay(m, w, u, k, lod):
    """One facade bay: ochre panel, two framed windows below / arched window or niche above."""
    if lod == 1:
        m.panel("glass", w, u - 1.0, 1.7, 2.0, 2.35, 0.07, GLASS_D)
        m.panel("glass", w, u - 0.7, 4.95, 1.4, 2.1, 0.07, GLASS_D)
        return
    m.panel("plaster", w, u - 1.35, 1.35, 2.7, 3.1, 0.07, OCHRE)
    for s in (-1, 1):
        m.panel("plaster", w, u + s * 0.55 - 0.475, 1.6, 0.95, 2.5, 0.09, TRIMW)
        m.panel("glass", w, u + s * 0.55 - 0.375, 1.72, 0.75, 2.26, 0.10, GLASS_D)
        m.quad("plastic", w.at(u + s * 0.55 - 0.375, 3.5, 0.11), w.at(u + s * 0.55 + 0.375, 3.5, 0.11),
               w.at(u + s * 0.55 + 0.375, 3.56, 0.11), w.at(u + s * 0.55 - 0.375, 3.56, 0.11), TRIMW)
    if k % 2:                                                    # ornamental blind niche
        m.panel("plaster", w, u - 1.05, 4.62, 2.1, 2.7, 0.07, OCHRE)
        arch_ring(m, w, u - 0.45, 5.0, 0.9, 1.7, 0.1, 0.08, 0.16, TRIMW, segs=4)
        arch_glass(m, w, u - 0.35, 5.1, 0.7, 1.5, 0.14, OCHRE_D, mat="plaster", segs=4)
    else:                                                        # tall arched window
        m.panel("plaster", w, u - 1.05, 4.62, 2.1, 2.7, 0.07, OCHRE)
        arch_ring(m, w, u - 0.7, 4.85, 1.4, 2.35, 0.13, 0.08, 0.16, TRIMW, segs=6)
        arch_glass(m, w, u - 0.7, 4.85, 1.4, 2.35, 0.14, GLASS_D, segs=6)
        m.quad("plastic", w.at(u - 0.7, 6.0, 0.15), w.at(u + 0.7, 6.0, 0.15),
               w.at(u + 0.7, 6.06, 0.15), w.at(u - 0.7, 6.06, 0.15), TRIMW)


def drum(m, zg, a, c, zb, R, zt, nwin):
    """Striped drum with small arched openings (main dome / pavilion drums)."""
    n = 12
    m.prism("plaster", ngon(a, c, R - 0.03, n), zg + zb - 0.5, zg + zt, color=CREAM, top=False)
    hs = (zt - zb) / 5
    v = zb
    for i in range(5):
        m.prism("plaster", ngon(a, c, R, n), zg + v, zg + min(v + hs, zt), color=CREAM if i % 2 == 0 else TAN,
                top=False, walls=True)
        v += hs
    cx, cy = LW(a, c)
    for k in range(nwin):
        t = -math.pi / 2 + math.pi * (2 * k + 1) / (2 * nwin)
        p = (cx + (R - 0.05) * math.cos(t - 0.21), cy + (R - 0.05) * math.sin(t - 0.21))
        q = (cx + (R - 0.05) * math.cos(t + 0.21), cy + (R - 0.05) * math.sin(t + 0.21))
        wl = Wall(p, q, zg + zb + 0.4, zg + zt - 0.3)
        arch_glass(m, wl, wl.L / 2 - 0.42, 0.55, 0.84, 1.9, 0.05, GLASS_D, segs=5)
        arch_ring(m, wl, wl.L / 2 - 0.52, 0.45, 1.04, 2.1, 0.1, 0.04, 0.09, TRIMW, segs=5)


def corner_pavilion(m, zg, ac, cc, col_w, lod):
    R, n = 4.05, 16
    m.prism("plaster", ngon(ac, cc, R - 0.04, n), _Z0G, zg + 8.3, color=col_w, top=False)
    v, i = 1.35, 0
    while v < 8.25:
        h = min(0.7, 8.25 - v)
        m.prism("plaster", ngon(ac, cc, R, n), zg + v, zg + v + h, color=CREAM if i % 2 == 0 else TAN, top=False, walls=True)
        v += 0.7
        i += 1
    m.prism("stone", ngon(ac, cc, R + 0.02, n), _Z0G, zg + 1.3, color=PLINTH, top=True)
    m.prism("plaster", ngon(ac, cc, R + 0.26, n), zg + 8.3, zg + 8.72, color=TRIMW, top=True)
    # big arched windows on the street-facing sides
    cx, cy = LW(ac, cc)
    angs = (-math.pi / 2, -math.pi * 0.83, -math.pi * 0.17) if ac < 40 else (-math.pi / 2, math.pi * 0.83, math.pi * 0.17)
    for t in angs:
        p = (cx + (R - 0.05) * math.cos(t - 0.24), cy + (R - 0.05) * math.sin(t - 0.24))
        q = (cx + (R - 0.05) * math.cos(t + 0.24), cy + (R - 0.05) * math.sin(t + 0.24))
        wl = Wall(p, q, zg, zg + 8.3)
        if lod == 0:
            m.panel("plaster", wl, wl.L / 2 - 1.05, 1.5, 2.1, 4.3, 0.12, OCHRE)
        arch_ring(m, wl, wl.L / 2 - 0.85, 1.7, 1.7, 3.6, 0.14, 0.10, 0.20, TRIMW, segs=6)
        arch_glass(m, wl, wl.L / 2 - 0.85, 1.7, 1.7, 3.6, 0.15, GLASS_D, segs=6)
    # drum with ochre panels + arched openings
    Rd, nd = 3.3, 12
    m.prism("plaster", ngon(ac, cc, Rd - 0.04, nd), zg + 8.7, zg + 12.5, color=CREAM, top=False)
    v = 8.75
    while v < 12.45:
        m.prism("plaster", ngon(ac, cc, Rd, nd), zg + v, zg + min(v + 0.75, 12.45), color=CREAM if int((v - 8.75) / 0.75) % 2 == 0 else TAN,
                top=False, walls=True)
        v += 0.75
    for k in range(4):
        t = -math.pi / 2 + math.pi * (2 * k + 1) / 8
        p = (cx + (Rd - 0.05) * math.cos(t - 0.2), cy + (Rd - 0.05) * math.sin(t - 0.2))
        q = (cx + (Rd - 0.05) * math.cos(t + 0.2), cy + (Rd - 0.05) * math.sin(t + 0.2))
        wl = Wall(p, q, zg + 8.7, zg + 12.5)
        if lod == 0:
            m.panel("plaster", wl, wl.L / 2 - 0.85, 9.15 - 8.7, 1.7, 3.0, 0.12, OCHRE)
        arch_glass(m, wl, wl.L / 2 - 0.5, 1.15, 1.0, 2.0, 0.15, GLASS_D, segs=5)
        arch_ring(m, wl, wl.L / 2 - 0.6, 1.05, 1.2, 2.2, 0.09, 0.10, 0.18, TRIMW, segs=5)
    m.prism("plaster", ngon(ac, cc, Rd + 0.24, nd), zg + 12.5, zg + 12.85, color=TRIMW, top=True)
    dome(m, cx, cy, zg + 12.85, [(3.5, 0), (3.3, 0.7), (2.65, 1.6), (1.65, 2.4), (0.6, 2.9), (0.05, 3.05)],
         16, DOME, ribs=8 if lod == 0 else 0, rib_col=DOME_D)
    m.prism("plaster", ngon(ac, cc, 0.42, 8), zg + 15.9, zg + 16.42, color=TRIMW, top=True)
    m.revolve("roof_metal", [(0.5, zg + 16.42), (0.3, zg + 16.72), (0.05, zg + 16.9)], (cx, cy, 0), sides=8, color=DOME_D)
    m.tube("metal_dark", [(cx, cy, zg + 16.85), (cx, cy, zg + 18.1)], 0.04, sides=4, color="#3a3f45")