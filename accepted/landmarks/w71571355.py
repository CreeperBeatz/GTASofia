"""Serdika Center mall, bul. Sitnyakovo 48 - photos cityphotos/w71571355_1..4.jpg.

A big solid wedge: a white podium with two round parking-ramp lobes at the west
end, wrapped on the south-east by the wavy brass screen with the arch portal at
the south tip and the red SERDIKA CENTER stroke letters; two green glass office
slabs and one round glass drum rise to the full 39.4 m behind it.
Photo 1: gold screen from the street - arch, letters, star engravings, tower.
Photo 2: white south facade (letters, recessed shadow gap), white ramp cylinder.
Photo 3: white->gold transition, folded bright end of the screen, shop curtain.
Photo 4: NE corner, letters on the curve, projecting canopy with dark soffit.

Params: none (fixed colours)."""
import math

import numpy as np
from shapely.geometry import Polygon

# ---- colours (muted except the signs)
GOLD = "#c1913f"      # brass composite panels
GOLD_HI = "#d9b467"   # panels / fold catching the sun
GOLD_LO = "#a0792f"   # panels in shade
GROOVE = "#6d5426"    # panel seams, shadow gaps, star engravings
RED = "#c8202b"       # SERDIKA CENTER letters
WHITE = "#e9e6df"     # sun-faded white render
WHITE2 = "#d9d6cf"    # cornices, caps
DARK = "#3e4247"      # metal_dark: canopies, mullions, doors
SHOPGL = "#374544"    # dark shop glass
TOWG = "#8fbfa6"      # green office glass
TOWS = "#cfe2d6"      # office spandrel bands
ROOF_C = "#70706a"    # warm grey roof deck
STORE = "#4e6165"     # bright shop glass
ARCHGL = "#7f9294"    # light reflecting glass in the arch
CONC = "#8f8d88"
LOUV = "#9aa0a4"      # ramp louver band
BACK = "#5c5a56"      # wall behind the gold screen
POST = ["#7a4a3a", "#3a5a70", "#6a6a52", "#704058"]   # muted posters in the arch

V_POD = 24.0          # top of the white podium (above b.z0)
V_G0 = 8.4            # gold screen starts above the tall shop glass
V_SHOP = 4.45         # shop glass height from b.zg (double-height atrium glass)
ARCH_HW = 19.0        # half width of the arch portal along the screen path
TEXT = "SERDIKA CENTER"

# ---- stroke lettering (bold geometric caps, unit em, cap .93)
GLYPHS = {
    "S": [[(.5, .9), (.12, .95), (.02, .75), (.12, .55), (.42, .5), (.52, .3), (.46, .08), (.1, .02)]],
    "E": [[(.5, .93), (.0, .93), (.0, 0), (.5, 0)], [(.0, .48), (.42, .48)]],
    "R": [[(.0, 0), (.0, .93)], [(.0, .93), (.38, .93), (.5, .75), (.38, .55), (.0, .55)],
          [(.28, .55), (.52, 0)]],
    "D": [[(.0, 0), (.0, .93)], [(.0, .93), (.3, .93), (.5, .7), (.5, .25), (.3, 0), (.0, 0)]],
    "I": [[(.0, .93), (.0, 0)]],
    "K": [[(.0, 0), (.0, .93)], [(.5, .93), (.02, .42)], [(.16, .52), (.52, 0)]],
    "A": [[(.0, 0), (.28, .93), (.56, 0)], [(.12, .36), (.44, .36)]],
    "C": [[(.52, .78), (.4, .93), (.12, .95), (.0, .7), (.0, .25), (.12, .02), (.4, .0), (.52, .15)]],
    "N": [[(.0, 0), (.0, .93)], [(.0, .93), (.5, 0)], [(.5, .93), (.5, 0)]],
    "T": [[(.0, .93), (.56, .93)], [(.28, .93), (.28, 0)]],
}
ADV = {"S": .58, "E": .56, "R": .6, "D": .62, "I": .22, "K": .58, "A": .6,
       "C": .58, "N": .62, "T": .56, " ": .3}


def text_width(s, h):
    return sum(ADV.get(c, .6) * h for c in s)


def stroke3d(m, O, T, N, a, b, t, n0, n1, color):
    """Extruded stroke: O on the facade, T horizontal unit along, N outward unit,
    a/b in (along, up); front face at n1, sides down to n0."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    A = (a[0] - px, a[1] - py)
    B = (b[0] - px, b[1] - py)
    C = (b[0] + px, b[1] + py)
    D = (a[0] + px, a[1] + py)

    def P(p, n):
        return (O[0] + T[0] * p[0] + N[0] * n, O[1] + T[1] * p[0] + N[1] * n, O[2] + p[1])
    m.quad("plastic", P(A, n1), P(B, n1), P(C, n1), P(D, n1), color)
    for p, q in ((A, B), (B, C), (C, D), (D, A)):
        m.quad("plastic", P(p, n0), P(q, n0), P(q, n1), P(p, n1), color)


def sign_text(m, O, T, N, v, h, s, n0, n1, color):
    x = 0.0
    for ch in s:
        if ch == " ":
            x += ADV[" "] * h
            continue
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                stroke3d(m, O, T, N, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                         .16 * h, n0, n1, color)
        x += ADV.get(ch, .6) * h


def sign_along(m, z, h, s0, P, n0, n1, color):
    """Letters following the screen path: per-letter frame from the polyline."""
    x = 0.0
    for ch in TEXT:
        if ch == " ":
            x += ADV[" "] * h
            continue
        p, T, N, _ = path_frame(P, s0 + x + ADV.get(ch, .6) * h / 2)
        O = (p[0] + N[0] * n0, p[1] + N[1] * n0, z)
        off = ADV.get(ch, .6) * h / 2
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                stroke3d(m, O, T, N, (a[0] * h - off, a[1] * h), (b[0] * h - off, b[1] * h),
                         .16 * h, n0, n1, color)
        x += ADV.get(ch, .6) * h


def star(m, base, T, N, size, color):
    """Engraved 5-point star outline in the facade plane."""
    pts = []
    for k in range(10):
        rr = size if k % 2 == 0 else size * .45
        a = math.pi / 2 + k * math.pi / 5
        pts.append((rr * math.cos(a), rr * math.sin(a)))

    def P(p):
        return (base[0] + T[0] * p[0] + N[0] * .35, base[1] + T[1] * p[0] + N[1] * .35, base[2] + p[1])
    for i in range(10):
        a, b = pts[i], pts[(i + 1) % 10]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        px, py = -dy / L * .05, dx / L * .05
        m.quad("metal", P((a[0] - px, a[1] - py)), P((b[0] - px, b[1] - py)),
               P((b[0] + px, b[1] + py)), P((a[0] + px, a[1] + py)), color)


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def ring_pts(b):
    """Polyline of the gold screen: 60% along ring edge 9, ring points 10..18,
    8% along edge 18."""
    r = b.ring
    p, q = r[9], r[10]
    p18, q18 = r[18], r[19]
    return [tuple(p[i] + (q[i] - p[i]) * .60 for i in (0, 1)), *r[10:19],
            tuple(p18[i] + (q18[i] - p18[i]) * .08 for i in (0, 1))]


def fine(P, step=1.0):
    """Resampled polyline + cumulative length."""
    P = np.asarray(P, float)
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    c = np.r_[0, np.cumsum(seg)]
    t = np.arange(0, c[-1], step)
    xs = np.interp(t, c, P[:, 0])
    ys = np.interp(t, c, P[:, 1])
    return list(zip(xs.tolist(), ys.tolist())), c[-1]


def path_frame(P, s):
    """Point + tangent + outward normal at arclength s on polyline P (CCW -> right = out)."""
    P = np.asarray(P)
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    c = np.r_[0, np.cumsum(seg)]
    s = min(max(s, 0.0), c[-1] - 1e-6)
    i = int(np.searchsorted(c, s, "right")) - 1
    d = P[i + 1] - P[i]
    d = d / (np.linalg.norm(d) or 1)
    pt = P[i] + d * (s - c[i])
    return (float(pt[0]), float(pt[1])), (float(d[0]), float(d[1])), (float(d[1]), -float(d[0])), c


def s_of(Pf, pt):
    Pf = np.asarray(Pf)
    i = int(np.argmin(((Pf - np.asarray(pt)) ** 2).sum(1)))
    return i


def top_profile(t):
    ctl = np.array([[0, 19.8], [7, 17.0], [15, 18.9], [23, 16.9], [31, 20.0], [38, 22.4],
                    [44, 23.2], [52, 20.8], [64, 19.4], [84, 19.9], [112, 19.0], [142, 18.7],
                    [170, 19.5], [190, 21.4], [205, 22.6], [220, 22.3], [234, 20.2]])
    return float(np.interp(t, ctl[:, 0], ctl[:, 1]))


def arch_v(s, tc):
    u = s - tc
    if abs(u) >= ARCH_HW:
        return V_G0
    return V_G0 + 5.6 * max(0.0, 1 - (u / ARCH_HW) ** 2) ** .8


def facade_segs(b, P, Pf, tc):
    """Street-facing segments (p, q, zone, sa, sb); zone 'g' under the gold screen."""
    r = b.ring
    a1 = path_frame(P, tc - ARCH_HW)[0]
    a2 = path_frame(P, tc + ARCH_HW)[0]
    segs = []

    def add(p, q, zone):
        if math.dist(p, q) > .05:
            segs.append([p, q, zone, 0.0, 0.0])
    add(r[9], P[0], "w")
    add(P[0], a1, "g")
    add(a1, r[10], "g")
    add(r[10], r[11], "g")
    add(r[11], r[12], "g")
    add(r[12], a2, "g")
    add(a2, r[13], "g")
    for i in range(13, 18):
        add(r[i], r[i + 1], "g")
    add(r[18], P[-1], "g")
    add(P[-1], r[19], "w")
    for i in range(19, 43):
        add(r[i], r[(i + 1) % 43], "w")
    # arclength ranges of the gold segs: project BOTH endpoints on the fine path
    cum = np.r_[0, np.cumsum(np.hypot(*(np.asarray(Pf[1:]) - np.asarray(Pf[:-1])).T))]

    def s_end(pt, e0, e1):
        i = s_of(Pf, pt)
        return float(cum[i] + min(math.dist(Pf[i], pt), math.dist(Pf[-1], pt)))

    for sg in segs:
        if sg[2] == "g":
            s0, s1 = s_end(sg[0], None, None), s_end(sg[1], None, None)
            sg[3], sg[4] = min(s0, s1), max(s0, s1)
    return [tuple(sg) for sg in segs]


def _tower(m, ring, z0, vg, bands=True):
    m.prism("glass_curtain", ring, z0, z0 + 41.4, top=True, top_color=ROOF_C, color=TOWG)
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        w = np.asarray(q) - np.asarray(p)
        L = float(np.hypot(*w)) or 1
        d = w / L
        N = (d[1], -d[0])
        if bands:
            for k in range(1, 11):
                v = vg + k * 3.58
                m.quad("plaster", (p[0] + N[0] * .06, p[1] + N[1] * .06, z0 + v - 1.1),
                       (q[0] + N[0] * .06, q[1] + N[1] * .06, z0 + v - 1.1),
                       (q[0] + N[0] * .06, q[1] + N[1] * .06, z0 + v),
                       (p[0] + N[0] * .06, p[1] + N[1] * .06, z0 + v), TOWS)
            nb = max(1, round(L / 1.55))
            for k in range(nb):
                u0 = k * L / nb
                a = (p[0] + d[0] * u0 + N[0] * .06, p[1] + d[1] * u0 + N[1] * .06)
                c = (p[0] + d[0] * (u0 + .08) + N[0] * .06, p[1] + d[1] * (u0 + .08) + N[1] * .06)
                m.quad("plaster", (*a, z0 + vg), (*c, z0 + vg), (*c, z0 + 41.4), (*a, z0 + 41.4), WHITE)
        m.quad("plaster", (p[0] + N[0] * .25, p[1] + N[1] * .25, z0 + 41.9),
               (q[0] + N[0] * .25, q[1] + N[1] * .25, z0 + 41.9),
               (q[0] + N[0] * .25, q[1] + N[1] * .25, z0 + 42.57),
               (p[0] + N[0] * .25, p[1] + N[1] * .25, z0 + 42.57), WHITE2)
    m.prism("metal_dark", ring, z0 + 41.4, z0 + 42.0, top=False, color=DARK)


def _roof(m, b, P, z0, r):
    strip = Polygon([tuple(p) for p in P])
    roof = Polygon(b.ring).difference(strip.buffer(2.2))
    if roof.geom_type == "Polygon":
        m.shape("roof_bitumen", roof, z0 + V_POD, ROOF_C)
    for (bx, by, sx, sy) in ((5300, 1560, 6, 4), (5340, 1600, 8, 5), (5390, 1620, 5, 5),
                             (5288, 1608, 6, 3.5), (5297, 1608, 4, 3.5), (5345, 1610, 5, 3.5),
                             (5385, 1596, 4, 3), (5270, 1600, 4, 3),
                             (5312, 1574, 5, 3.5), (5362, 1602, 6, 4), (5374, 1608, 4, 3),
                             (5276, 1558, 5, 3.5), (5268, 1574, 4, 3), (5326, 1642, 5, 3.5),
                             (5352, 1622, 4, 3), (5290, 1590, 6, 4), (5310, 1588, 6, 4),
                             (5330, 1590, 6, 4), (5356, 1612, 6, 4), (5280, 1620, 6, 4),
                             (5310, 1640, 6, 4)):
        m.box("metal", (bx, by, z0 + V_POD + .8), (sx, sy, 1.6), color=LOUV)
    for (sx, sy, sw, sd) in ((5320, 1540, 10, 6), (5345, 1630, 10, 6), (5300, 1620, 8, 5), (5370, 1580, 7, 4.5),
                             (5280, 1600, 6, 4), (5386, 1604, 5, 3.5), (5360, 1640, 6, 4)):
        m.box("concrete", (sx, sy, z0 + V_POD + .25), (sw, sd, .5), color=WHITE2)
        m.quad("glass", (sx - sw / 2 + .3, sy - sd / 2 + .3, z0 + V_POD + .5),
               (sx + sw / 2 - .3, sy - sd / 2 + .3, z0 + V_POD + .5),
               (sx + sw / 2 - .3, sy + sd / 2 - .3, z0 + V_POD + .5),
               (sx - sw / 2 + .3, sy + sd / 2 - .3, z0 + V_POD + .5), SHOPGL)
    for (cx, cy, ln) in ((5310, 1560, 60), (5368, 1592, 32)):
        m.box("concrete", (cx, cy, z0 + V_POD + .12), (ln, 2.5, .24), color=WHITE2)
    for (x0, x1, yy) in ((5282, 5314, 1584), (5386, 5400, 1618)):
        m.box("concrete", ((x0 + x1) / 2, yy, z0 + V_POD + .18), (x1 - x0, 3.0, .36), color=WHITE2)
        m.quad("glass", (x0 + .3, yy - 1.2, z0 + V_POD + .38), (x1 - .3, yy - 1.2, z0 + V_POD + .38),
               (x1 - .3, yy + 1.2, z0 + V_POD + .38), (x0 + .3, yy + 1.2, z0 + V_POD + .38), SHOPGL)


def _lobes(m, z0):
    for (cx, cy, rr, htop) in ((5231.4, 1523.4, 11.15, 23.2), (5232.2, 1549.8, 11.05, 22.8)):
        m.prism("plaster", circle(cx, cy, rr), z0, z0 + 18.4, top=True, top_color=CONC, color=WHITE)
        m.prism("plaster", circle(cx, cy, rr + .3), z0 + 18.4, z0 + 19.1, top=False, color=WHITE2)
        m.prism("metal_dark", circle(cx, cy, rr - .1), z0 + 19.1, z0 + htop, top=True, top_color=CONC, color=LOUV)
        for a in np.linspace(0, 2 * math.pi, 28, endpoint=False):
            x, y = cx + (rr - .06) * math.cos(a), cy + (rr - .06) * math.sin(a)
            x2, y2 = cx + (rr - .06) * math.cos(a + .07), cy + (rr - .06) * math.sin(a + .07)
            m.quad("metal_dark", (x, y, z0 + 19.1), (x2, y2, z0 + 19.1), (x2, y2, z0 + htop), (x, y, z0 + htop), "#7d8387")
        for gv in (20.2, 21.3, 22.4):
            if gv < htop - .3:
                m.prism("metal_dark", circle(cx, cy, rr - .02), z0 + gv, z0 + gv + .12, top=False, color=GROOVE)
        m.tube("metal_dark", [(cx, cy, z0 + htop), (cx, cy, z0 + htop + 4.2)], .06, 6)
        arc = [200, 210, 220, 230, 240, 250, 260, 270]
        prev = None
        for a in arc:
            x, y = cx + (rr + .05) * math.cos(math.radians(a)), cy + (rr + .05) * math.sin(math.radians(a))
            if prev:
                m.quad("metal_dark", (prev[0], prev[1], z0 + 9.6), (x, y, z0 + 9.6), (x, y, z0 + 13.4),
                       (prev[0], prev[1], z0 + 13.4), DARK)
            prev = (x, y)
        m.tube("rail", [(cx + (rr + .12) * math.cos(math.radians(a)), cy + (rr + .12) * math.sin(math.radians(a)),
                         z0 + 11.4) for a in arc], .045, 4)


# ==================================================================== lod 0
def _lod0(m, b, r, P, vg, z0):
    tc = 41.2
    Pf, plen = fine(P)
    segs = facade_segs(b, P, Pf, tc)
    cum = np.r_[0, np.cumsum(np.hypot(*(np.asarray(P[1:]) - np.asarray(P[:-1])).T))]
    # ---- podium walls, parapet, shadow gap, shop curtain
    for p, q, zone, sa, sb in segs:
        w = np.asarray(q) - np.asarray(p)
        L = float(np.hypot(*w)) or 1
        d = w / L
        N = (d[1], -d[0])
        in_arch = sa >= tc - ARCH_HW - .01 and sb <= tc + ARCH_HW + .01 and sb > sa
        if zone == "w":
            m.quad("plaster", (*p, z0), (*q, z0), (*q, z0 + 22.7), (*p, z0 + 22.7), WHITE)
            if L > 8:
                for j in np.arange(2.1, L - 1.0, 4.2):
                    a = (p[0] + d[0] * j + N[0] * .03, p[1] + d[1] * j + N[1] * .03)
                    c = (p[0] + d[0] * (j + .06) + N[0] * .03, p[1] + d[1] * (j + .06) + N[1] * .03)
                    m.quad("plaster", (*a, z0 + vg), (*c, z0 + vg), (*c, z0 + 22.7), (*a, z0 + 22.7), WHITE2)
            if L > 3.5 and r.random() < .62:
                su = L * (.3 + .4 * r.random())
                sv = 12.0 + 7.0 * r.random()
                ww = min(2.3, L * .38)
                m.quad("glass", (p[0] + d[0] * (su - ww / 2) + N[0] * .04, p[1] + d[1] * (su - ww / 2) + N[1] * .04, z0 + sv),
                       (p[0] + d[0] * (su + ww / 2) + N[0] * .04, p[1] + d[1] * (su + ww / 2) + N[1] * .04, z0 + sv),
                       (p[0] + d[0] * (su + ww / 2) + N[0] * .04, p[1] + d[1] * (su + ww / 2) + N[1] * .04, z0 + sv + 1.5),
                       (p[0] + d[0] * (su - ww / 2) + N[0] * .04, p[1] + d[1] * (su - ww / 2) + N[1] * .04, z0 + sv + 1.5),
                       "#454c52")
            m.quad("plaster", (*p, z0 + 23.3), (*q, z0 + 23.3), (*q, z0 + V_POD), (*p, z0 + V_POD), WHITE)
            m.quad("metal_dark", (p[0] - N[0] * .12, p[1] - N[1] * .12, z0 + 22.7),
                   (q[0] - N[0] * .12, q[1] - N[1] * .12, z0 + 22.7),
                   (q[0] - N[0] * .12, q[1] - N[1] * .12, z0 + 23.3),
                   (p[0] - N[0] * .12, p[1] - N[1] * .12, z0 + 23.3), GROOVE)
            m.quad("plaster", (p[0] + N[0] * .16, p[1] + N[1] * .16, z0 + 23.3),
                   (q[0] + N[0] * .16, q[1] + N[1] * .16, z0 + 23.3),
                   (q[0] + N[0] * .16, q[1] + N[1] * .16, z0 + V_POD + .35),
                   (p[0] + N[0] * .16, p[1] + N[1] * .16, z0 + V_POD + .35), WHITE2)
            m.quad("plaster", (p[0] + N[0] * .16, p[1] + N[1] * .16, z0 + V_POD + .35),
                   (q[0] + N[0] * .16, q[1] + N[1] * .16, z0 + V_POD + .35),
                   (*q, z0 + V_POD + .35), (*p, z0 + V_POD + .35), WHITE2)
        else:
            top = top_profile((sa + sb) / 2) - .3
            n = -5.0 if in_arch else 0.0
            m.quad("concrete", (p[0] + N[0] * n, p[1] + N[1] * n, z0), (q[0] + N[0] * n, q[1] + N[1] * n, z0),
                   (q[0] + N[0] * n, q[1] + N[1] * n, z0 + top), (p[0] + N[0] * n, p[1] + N[1] * n, z0 + top), BACK)
        if not in_arch:
            m.quad("glass_shop", (p[0] + N[0] * .02, p[1] + N[1] * .02, z0 + vg),
                   (q[0] + N[0] * .02, q[1] + N[1] * .02, z0 + vg),
                   (q[0] + N[0] * .02, q[1] + N[1] * .02, z0 + vg + V_SHOP),
                   (p[0] + N[0] * .02, p[1] + N[1] * .02, z0 + vg + V_SHOP), STORE)
            fm = "plaster" if zone == "w" else "metal_dark"
            fc = WHITE if zone == "w" else "#57431f"
            m.quad(fm, (p[0] + N[0] * .10, p[1] + N[1] * .10, z0 + vg + V_SHOP),
                   (q[0] + N[0] * .10, q[1] + N[1] * .10, z0 + vg + V_SHOP),
                   (q[0] + N[0] * .10, q[1] + N[1] * .10, z0 + vg + V_SHOP + .68),
                   (p[0] + N[0] * .10, p[1] + N[1] * .10, z0 + vg + V_SHOP + .68), fc)
            m.quad("metal_dark", (p[0] + N[0] * .06, p[1] + N[1] * .06, z0 + vg + 1.32),
                   (q[0] + N[0] * .06, q[1] + N[1] * .06, z0 + vg + 1.32),
                   (q[0] + N[0] * .06, q[1] + N[1] * .06, z0 + vg + 1.42),
                   (p[0] + N[0] * .06, p[1] + N[1] * .06, z0 + vg + 1.42), "#6a7276")
            nb = max(1, round(L / 2.2))
            for k in range(nb):
                u0 = k * L / nb + .05
                u1 = u0 + .09
                a = (p[0] + d[0] * u0 + N[0] * .07, p[1] + d[1] * u0 + N[1] * .07)
                c = (p[0] + d[0] * u1 + N[0] * .07, p[1] + d[1] * u1 + N[1] * .07)
                m.quad("metal_dark", (*a, z0 + vg), (*c, z0 + vg), (*c, z0 + vg + V_SHOP), (*a, z0 + vg + V_SHOP), "#4a5055")
    # ---- tenant fascia light boxes at the mapped POIs
    for e in [e for e in b.pois if e.get("name")][:9]:
        i, at = e["edge"], e["at"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        w = np.asarray(q) - np.asarray(p)
        L = float(np.hypot(*w)) or 1
        d = w / L
        N = (d[1], -d[0])
        o = (p[0] + d[0] * at, p[1] + d[1] * at)
        wd = min(3.6, L * .45)
        c = [RED, "#d9d5c9", "#2e5a8c", "#6a6a6a"][int(r.random() * 4) % 4]
        m.quad("sign", (o[0] - d[0] * wd / 2 + N[0] * .3, o[1] - d[1] * wd / 2 + N[1] * .3, z0 + vg + 3.45),
               (o[0] + d[0] * wd / 2 + N[0] * .3, o[1] + d[1] * wd / 2 + N[1] * .3, z0 + vg + 3.45),
               (o[0] + d[0] * wd / 2 + N[0] * .3, o[1] + d[1] * wd / 2 + N[1] * .3, z0 + vg + 4.15),
               (o[0] - d[0] * wd / 2 + N[0] * .3, o[1] - d[1] * wd / 2 + N[1] * .3, z0 + vg + 4.15), c)
    # ---- gold screen: folded bright end, columns with seams
    T0 = np.asarray(P[1]) - np.asarray(P[0])
    T0 = T0 / np.linalg.norm(T0)
    N0 = (T0[1], -T0[0])
    f2 = (P[0][0] + N0[0] * 1.5 - T0[0] * 1.3, P[0][1] + N0[1] * 1.5 - T0[1] * 1.3)
    t0 = top_profile(0)
    m.quad("metal", (P[0][0] + N0[0] * .3, P[0][1] + N0[1] * .3, z0 + V_G0),
           (f2[0], f2[1], z0 + V_G0), (f2[0], f2[1], z0 + t0),
           (P[0][0] + N0[0] * .3, P[0][1] + N0[1] * .3, z0 + t0), GOLD_HI)
    picks = [r.random() for _ in range(400)]
    s = 0.0
    k = 0
    while s < cum[-1] - .01:
        s2 = min(s + 1.15, cum[-1])
        p, T, N, _ = path_frame(P, s)
        q, _, _, _ = path_frame(P, s2)
        tm = (s + s2) / 2
        v0 = arch_v(tm, tc) if tc - ARCH_HW < tm < tc + ARCH_HW else V_G0
        v1 = top_profile(tm)
        u = .5 * picks[k % 400] + .5 * (.5 + .5 * math.sin(s * .55))
        c = GOLD_HI if u > .72 else (GOLD_LO if u < .3 else GOLD)
        m.quad("metal", (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + v0), (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + v0),
               (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + v1), (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + v1), c)
        Lg = math.dist(p, q) or 1
        dx, dy = (q[0] - p[0]) / Lg * .06, (q[1] - p[1]) / Lg * .06
        m.quad("metal_dark", (p[0] + N[0] * .345, p[1] + N[1] * .345, z0 + v0),
               (p[0] + N[0] * .345 + dx, p[1] + N[1] * .345 + dy, z0 + v0),
               (p[0] + N[0] * .345 + dx, p[1] + N[1] * .345 + dy, z0 + v1),
               (p[0] + N[0] * .345, p[1] + N[1] * .345, z0 + v1), GROOVE)
        s = s2
        k += 1
    # ---- horizontal fold grooves following the wave (photos 3 and 1)
    for gv in (8.8, 10.4, 12.0):
        for st in np.arange(1.0, cum[-1] - 1.2, 1.15):
            tm = st + .575
            v = gv - .8 * max(0.0, st - 28) / 40
            if v < V_G0 + .5:
                continue
            if tc - ARCH_HW < tm < tc + ARCH_HW and v < arch_v(tm, tc) + .5:
                continue
            p, T, N, _ = path_frame(P, st)
            q, _, _, _ = path_frame(P, min(st + 1.15, cum[-1]))
            m.quad("metal_dark", (p[0] + N[0] * .32, p[1] + N[1] * .32, z0 + v),
                   (q[0] + N[0] * .32, q[1] + N[1] * .32, z0 + v),
                   (q[0] + N[0] * .32, q[1] + N[1] * .32, z0 + v + .34),
                   (p[0] + N[0] * .32, p[1] + N[1] * .32, z0 + v + .34), "#57431d")
    for rv in (15.4, 16.8):
        for st in np.arange(2.0, 26.0, 6.5):
            p, T, N, _ = path_frame(P, st)
            q, _, _, _ = path_frame(P, min(st + 4.0, cum[-1]))
            m.quad("metal_dark", (p[0] + N[0] * .335, p[1] + N[1] * .335, z0 + rv),
                   (q[0] + N[0] * .335, q[1] + N[1] * .335, z0 + rv),
                   (q[0] + N[0] * .335, q[1] + N[1] * .335, z0 + rv + .75),
                   (p[0] + N[0] * .335, p[1] + N[1] * .335, z0 + rv + .75), GROOVE)
    # ---- star engravings: dense cluster above the letters + a few on the west field
    for k in range(22):
        st = 24 + k * 2.9 + r.random() * 2.2
        if st > cum[-1] - 4:
            break
        v = top_profile(st) - .9 - r.random() * 2.2
        if 28 < st < 55 and v < 18.6:
            v = 18.6 + r.random() * .8
        p, T, N, _ = path_frame(P, st)
        base = (p[0] + N[0] * 0, p[1] + N[1] * 0, z0 + v)
        star(m, base, T, N, .5 + r.random() * .9, GROOVE)
    for k in range(5):
        st = 5 + k * 3.6 + r.random() * 1.5
        p, T, N, _ = path_frame(P, st)
        base = (p[0], p[1], z0 + top_profile(st) - 2.0 - r.random() * 2.5)
        star(m, base, T, N, .5 + r.random() * .7, GROOVE)
    # ---- arch portal: reveal, jambs, recessed wall, posters, doors
    prev = None
    for s in np.arange(tc - ARCH_HW, tc + ARCH_HW + .01, 1.15):
        p, T, N, _ = path_frame(P, s)
        v = arch_v(s, tc)
        f = (p[0] + N[0] * .3, p[1] + N[1] * .3)
        bk = (p[0] - N[0] * 4.5, p[1] - N[1] * 4.5)
        if prev:
            m.quad("metal_dark", (prev[0][0], prev[0][1], z0 + prev[2]), (prev[1][0], prev[1][1], z0 + prev[2]),
                   (bk[0], bk[1], z0 + v), (f[0], f[1], z0 + v), "#4a443c")
            m.quad("glass_shop", (prev[1][0], prev[1][1], z0 + vg), (bk[0], bk[1], z0 + vg),
                   (bk[0], bk[1], z0 + v + .6), (prev[1][0], prev[1][1], z0 + v + .6), ARCHGL)
        prev = (f, bk, v)
    for su in (tc - ARCH_HW, tc + ARCH_HW):
        p, T, N, _ = path_frame(P, su)
        f = (p[0] + N[0] * .3, p[1] + N[1] * .3)
        bk = (p[0] - N[0] * 4.5, p[1] - N[1] * 4.5)
        va = arch_v(su, tc) + .2
        if su < tc:
            m.quad("metal_dark", (*f, z0 + V_G0), (*bk, z0 + V_G0), (*bk, z0 + va), (*f, z0 + va), "#4a443c")
        else:
            m.quad("metal_dark", (*bk, z0 + V_G0), (*f, z0 + V_G0), (*f, z0 + va), (*bk, z0 + va), "#4a443c")
    # floor slab edge across the recessed glass so the portal reads as two storeys
    prev = None
    for s in np.arange(tc - ARCH_HW + 1.2, tc + ARCH_HW - 1.1, 1.2):
        p, T, N, _ = path_frame(P, s)
        bk = (p[0] - N[0] * 4.47, p[1] - N[1] * 4.47)
        if prev:
            m.quad("metal_dark", (prev[0], prev[1], z0 + 9.2), (bk[0], bk[1], z0 + 9.2),
                   (bk[0], bk[1], z0 + 10.0), (prev[0], prev[1], z0 + 10.0), "#2f3438")
        prev = bk
    for k, s in enumerate(np.arange(tc - 7.5, tc + 7.5, 3.0)):
        p, T, N, _ = path_frame(P, s)
        bk = (p[0] - N[0] * 4.44, p[1] - N[1] * 4.44)
        m.quad("metal_dark", (bk[0] - T[0] * .05, bk[1] - T[1] * .05, z0 + vg),
               (bk[0] + T[0] * .05, bk[1] + T[1] * .05, z0 + vg),
               (bk[0] + T[0] * .05, bk[1] + T[1] * .05, z0 + 12.5),
               (bk[0] - T[0] * .05, bk[1] - T[1] * .05, z0 + 12.5), DARK)
        if k in (1, 2, 4, 5):
            c = POST[k % 4]
            m.quad("plastic", (bk[0] - T[0] * 1.5 + N[0] * .02, bk[1] - T[1] * 1.5 + N[1] * .02, z0 + 7.0),
                   (bk[0] + T[0] * 1.5 + N[0] * .02, bk[1] + T[1] * 1.5 + N[1] * .02, z0 + 7.0),
                   (bk[0] + T[0] * 1.5 + N[0] * .02, bk[1] + T[1] * 1.5 + N[1] * .02, z0 + 10.8),
                   (bk[0] - T[0] * 1.5 + N[0] * .02, bk[1] - T[1] * 1.5 + N[1] * .02, z0 + 10.8), c)
    p, T, N, _ = path_frame(P, tc)
    bk = (p[0] - N[0] * 4.4, p[1] - N[1] * 4.4)
    for su in (-1.6, 1.6):
        m.quad("door", (bk[0] + T[0] * (su - 1.1), bk[1] + T[1] * (su - 1.1), z0 + vg),
               (bk[0] + T[0] * (su + 1.1), bk[1] + T[1] * (su + 1.1), z0 + vg),
               (bk[0] + T[0] * (su + 1.1), bk[1] + T[1] * (su + 1.1), z0 + vg + 3.0),
               (bk[0] + T[0] * (su - 1.1), bk[1] + T[1] * (su - 1.1), z0 + vg + 3.0), "#2c3136")
    m.quad("sign", (bk[0] - T[0] * 2.2 + N[0] * .03, bk[1] - T[1] * 2.2 + N[1] * .03, z0 + 6.6),
           (bk[0] + T[0] * 2.2 + N[0] * .03, bk[1] + T[1] * 2.2 + N[1] * .03, z0 + 6.6),
           (bk[0] + T[0] * 2.2 + N[0] * .03, bk[1] + T[1] * 2.2 + N[1] * .03, z0 + 7.5),
           (bk[0] - T[0] * 2.2 + N[0] * .03, bk[1] - T[1] * 2.2 + N[1] * .03, z0 + 7.5), RED)
    # ---- corner canopy (photo 4)
    s = 170.0
    while s < cum[-1] - .01:
        s2 = min(s + 1.15, cum[-1])
        p, T, N, _ = path_frame(P, s)
        q, _, _, _ = path_frame(P, s2)
        a1 = (p[0] + N[0] * .3, p[1] + N[1] * .3)
        a2 = (q[0] + N[0] * .3, q[1] + N[1] * .3)
        o1 = (p[0] + N[0] * 3.0, p[1] + N[1] * 3.0)
        o2 = (q[0] + N[0] * 3.0, q[1] + N[1] * 3.0)
        m.quad("metal", (*a1, z0 + 9.9), (*o1, z0 + 9.72), (*o2, z0 + 9.72), (*a2, z0 + 9.9), GOLD)
        m.quad("metal", (*o1, z0 + 9.72), (*o2, z0 + 9.72), (*o2, z0 + 8.5), (*o1, z0 + 8.5), GOLD_LO)
        m.quad("metal_dark", (*a1, z0 + 8.5), (*a2, z0 + 8.5), (*o2, z0 + 8.5), (*o1, z0 + 8.5), "#5a6067")
        s = s2
    # ---- letters: tip, NE corner, south white facade
    th = 3.0
    if text_width(TEXT, th) > 34:
        th *= 34 / text_width(TEXT, th)
    w = text_width(TEXT, th)
    sign_along(m, z0 + 15.0, th, tc - w / 2, P, .36, .8, RED)
    wc = text_width(TEXT, 2.7)
    sign_along(m, z0 + 11.3, 2.7, 208 - wc / 2, P, .36, .8, RED)
    p9, p10 = b.ring[9], b.ring[10]
    d = np.asarray(p10) - np.asarray(p9)
    d = d / np.linalg.norm(d)
    N = (d[1], -d[0])
    o = (p9[0] + d[0] * 14.0, p9[1] + d[1] * 14.0)
    sign_text(m, (o[0] + N[0] * .34, o[1] + N[1] * .34, z0 + 12.2), (d[0], d[1]), N, 0, 2.2, TEXT, .0, .36, RED)
    # ---- NE corner entrance door (edge 15)
    p, q = b.ring[15], b.ring[16]
    dd = np.asarray(q) - np.asarray(p)
    L = float(np.hypot(*dd)) or 1
    dd = dd / L
    NN = (dd[1], -dd[0])
    mid = ((p[0] + q[0]) / 2 + NN[0] * .08, (p[1] + q[1]) / 2 + NN[1] * .08)
    m.quad("door", (mid[0] - dd[0] * 1.7, mid[1] - dd[1] * 1.7, z0 + vg),
           (mid[0] + dd[0] * 1.7, mid[1] + dd[1] * 1.7, z0 + vg),
           (mid[0] + dd[0] * 1.7, mid[1] + dd[1] * 1.7, z0 + vg + 2.9),
           (mid[0] - dd[0] * 1.7, mid[1] - dd[1] * 1.7, z0 + vg + 2.9), "#2c3136")
    _lobes(m, z0)
    # ---- office towers + round drum (green glass to the eaves)
    for ring in (((5342.07, 1523.18), (5363.87, 1513.85), (5375.91, 1541.8), (5354.12, 1551.13)),
                 ((5359.97, 1563.86), (5381.78, 1554.54), (5393.82, 1582.5), (5372.02, 1591.82))):
        _tower(m, ring, z0, vg)
    oval = [(5317.2, 1640.1), (5315.5, 1638.2), (5314.2, 1635.2), (5312.9, 1631.9), (5312.9, 1627.6), (5314.4, 1623.4),
            (5318.9, 1621.5), (5323.3, 1620.7), (5328.7, 1622.3), (5332.0, 1624.8), (5335.1, 1627.6), (5337.4, 1630.1),
            (5338.7, 1633.5), (5338.6, 1637.0), (5336.6, 1640.4), (5333.5, 1643.5), (5330.7, 1644.8), (5326.9, 1644.7),
            (5322.3, 1644.1), (5321.0, 1646.3), (5315.4, 1643.2)]
    _tower(m, oval, z0, vg, bands=False)
    _roof(m, b, P, z0, r)
    # ---- red banners on poles along the south street (photo 1)
    p9, p10 = b.ring[9], b.ring[10]
    d = np.asarray(p10) - np.asarray(p9)
    d = d / np.linalg.norm(d)
    NN = (d[1], -d[0])
    for u in (18, 33, 48, 63, 78):
        o = (p9[0] + d[0] * u + NN[0] * 4.2, p9[1] + d[1] * u + NN[1] * 4.2)
        m.tube("metal_dark", [(*o, z0 + vg), (*o, z0 + vg + 7.6)], .07, 6)
        m.quad("plastic", (o[0] - d[0] * .12, o[1] - d[1] * .12, z0 + vg + 3.2),
               (o[0] + d[0] * .12, o[1] + d[1] * .12, z0 + vg + 3.2),
               (o[0] + d[0] * .12, o[1] + d[1] * .12, z0 + vg + 7.0),
               (o[0] - d[0] * .12, o[1] - d[1] * .12, z0 + vg + 7.0), RED)


# ==================================================================== lod 1
def _lod1(m, b, r, P, z0, vg):
    tc = 41.2
    Pf, _ = fine(P)
    segs = facade_segs(b, P, Pf, tc)
    for p, q, zone, sa, sb in segs:
        w = np.asarray(q) - np.asarray(p)
        N = ((w[1]) / (np.hypot(*w) or 1), -(w[0]) / (np.hypot(*w) or 1))
        if zone == "w":
            m.quad("plaster", (*p, z0), (*q, z0), (*q, z0 + V_POD), (*p, z0 + V_POD), WHITE)
        else:
            top = top_profile((sa + sb) / 2) - .3
            m.quad("concrete", (*p, z0), (*q, z0), (*q, z0 + top), (*p, z0 + top), BACK)
        m.quad("glass_shop", (p[0] + N[0] * .02, p[1] + N[1] * .02, z0 + vg),
               (q[0] + N[0] * .02, q[1] + N[1] * .02, z0 + vg),
               (q[0] + N[0] * .02, q[1] + N[1] * .02, z0 + vg + V_SHOP),
               (p[0] + N[0] * .02, p[1] + N[1] * .02, z0 + vg + V_SHOP), SHOPGL)
    cum = np.r_[0, np.cumsum(np.hypot(*(np.asarray(P[1:]) - np.asarray(P[:-1])).T))]
    s = 0.0
    while s < cum[-1] - .01:
        s2 = min(s + 7.5, cum[-1])
        p, T, N, _ = path_frame(P, s)
        q, _, _, _ = path_frame(P, s2)
        tm = (s + s2) / 2
        v0 = arch_v(tm, tc) if tc - ARCH_HW < tm < tc + ARCH_HW else V_G0
        v1 = top_profile(tm)
        m.quad("metal", (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + v0), (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + v0),
               (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + v1), (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + v1), GOLD)
        s = s2
    s = 170.0
    while s < cum[-1] - .01:
        s2 = min(s + 6.0, cum[-1])
        p, T, N, _ = path_frame(P, s)
        q, _, _, _ = path_frame(P, s2)
        m.quad("metal", (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + 9.9), (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + 9.9),
               (q[0] + N[0] * 3.0, q[1] + N[1] * 3.0, z0 + 9.72), (p[0] + N[0] * 3.0, p[1] + N[1] * 3.0, z0 + 9.72), GOLD)
        s = s2
    th = 3.0
    if text_width(TEXT, th) > 34:
        th *= 34 / text_width(TEXT, th)
    for (s0, h, v) in ((41.2 - text_width(TEXT, th) / 2, th, 15.0), (208 - text_width(TEXT, 2.7) / 2, 2.7, 11.3)):
        w = text_width(TEXT, h)
        p, T, N, _ = path_frame(P, s0)
        q, _, _, _ = path_frame(P, min(s0 + w, cum[-1]))
        m.quad("plastic", (p[0] + N[0] * .5, p[1] + N[1] * .5, z0 + v), (q[0] + N[0] * .5, q[1] + N[1] * .5, z0 + v),
               (q[0] + N[0] * .5, q[1] + N[1] * .5, z0 + v + h * .93), (p[0] + N[0] * .5, p[1] + N[1] * .5, z0 + v + h * .93), RED)
    p9, p10 = b.ring[9], b.ring[10]
    d = np.asarray(p10) - np.asarray(p9)
    d = d / np.linalg.norm(d)
    N = (d[1], -d[0])
    w = text_width(TEXT, 2.2)
    o = (p9[0] + d[0] * 14.0, p9[1] + d[1] * 14.0)
    m.quad("plastic", (o[0] + N[0] * .5, o[1] + N[1] * .5, z0 + 12.2),
           (o[0] + d[0] * w + N[0] * .5, o[1] + d[1] * w + N[1] * .5, z0 + 12.2),
           (o[0] + d[0] * w + N[0] * .5, o[1] + d[1] * w + N[1] * .5, z0 + 12.2 + 2.05),
           (o[0] + N[0] * .5, o[1] + N[1] * .5, z0 + 12.2 + 2.05), RED)
    _lobes(m, z0)
    for ring in (((5342.07, 1523.18), (5363.87, 1513.85), (5375.91, 1541.8), (5354.12, 1551.13)),
                 ((5359.97, 1563.86), (5381.78, 1554.54), (5393.82, 1582.5), (5372.02, 1591.82))):
        m.prism("glass_curtain", ring, z0, z0 + 42.57, top=True, top_color=CONC, color=TOWG)
    oval = [(5317.2, 1640.1), (5315.5, 1638.2), (5314.2, 1635.2), (5312.9, 1631.9), (5312.9, 1627.6), (5314.4, 1623.4),
            (5318.9, 1621.5), (5323.3, 1620.7), (5328.7, 1622.3), (5332.0, 1624.8), (5335.1, 1627.6), (5337.4, 1630.1),
            (5338.7, 1633.5), (5338.6, 1637.0), (5336.6, 1640.4), (5333.5, 1643.5), (5330.7, 1644.8), (5326.9, 1644.7),
            (5322.3, 1644.1), (5321.0, 1646.3), (5315.4, 1643.2)]
    m.prism("glass_curtain", oval, z0, z0 + 42.57, top=True, top_color=CONC, color=TOWG)
    strip = Polygon([tuple(p) for p in P])
    roof = Polygon(b.ring).difference(strip.buffer(2.2))
    if roof.geom_type == "Polygon":
        m.shape("roof_bitumen", roof, z0 + V_POD, ROOF_C)


# ==================================================================== lod 2
def _lod2(m, b, r, P, z0, vg):
    for i in range(len(b.ring)):
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        m.quad("flat", (*p, z0), (*q, z0), (*q, z0 + V_POD), (*p, z0 + V_POD), WHITE)
    strip = Polygon([tuple(p) for p in P])
    roof = Polygon(b.ring).difference(strip.buffer(2.2))
    if roof.geom_type == "Polygon":
        m.shape("flat", roof, z0 + V_POD, ROOF_C)
    cum = np.r_[0, np.cumsum(np.hypot(*(np.asarray(P[1:]) - np.asarray(P[:-1])).T))]
    s = 0.0
    while s < cum[-1] - .01:
        s2 = min(s + 30.0, cum[-1])
        p, T, N, _ = path_frame(P, s)
        q, _, _, _ = path_frame(P, s2)
        v1 = top_profile((s + s2) / 2)
        m.quad("flat", (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + V_G0), (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + V_G0),
               (q[0] + N[0] * .3, q[1] + N[1] * .3, z0 + v1), (p[0] + N[0] * .3, p[1] + N[1] * .3, z0 + v1), GOLD)
        s += 30.0
    for (cx, cy, rr, htop) in ((5231.4, 1523.4, 11.15, 23.2), (5232.2, 1549.8, 11.05, 22.8)):
        m.prism("flat", circle(cx, cy, rr, 8), z0, z0 + htop, top=True, top_color=CONC, color=WHITE)
    for ring in (((5342.07, 1523.18), (5363.87, 1513.85), (5375.91, 1541.8), (5354.12, 1551.13)),
                 ((5359.97, 1563.86), (5381.78, 1554.54), (5393.82, 1582.5), (5372.02, 1591.82))):
        m.prism("flat", ring, z0, z0 + 42.57, top=True, top_color=CONC, color=TOWG)
    oval = [(5317.2, 1640.1), (5314.2, 1635.2), (5312.9, 1627.6), (5318.9, 1621.5), (5328.7, 1622.3), (5335.1, 1627.6),
            (5338.7, 1633.5), (5336.6, 1640.4), (5330.7, 1644.8), (5322.3, 1644.1)]
    m.prism("flat", oval, z0, z0 + 42.57, top=True, top_color=CONC, color=TOWG)


def build(b, m, lod, r, P):
    z0 = b.z0
    vg = b.zg - z0
    Pth = ring_pts(b)
    if lod >= 2:
        _lod2(m, b, r, Pth, z0, vg)
    elif lod == 1:
        _lod1(m, b, r, Pth, z0, vg)
    else:
        _lod0(m, b, r, Pth, vg, z0)