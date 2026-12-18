"""Kvadrat 500 (the old Military Committee building) at pl. Sveta Nedelya /
bul. Vasile Levski 165 - photos cityphotos/r2087604_1..4.jpg.

A long ivory plaster block around a courtyard, rotated ~10 deg. The ceremonial
west face (toward the cathedral square, photos 3+4) has: a rusticated ground
floor, a row of pedimented windows, and - in the recessed middle bay (edge 2,
22.5 m) - twin arched portals on granite steps, a giant-order screen of four
pilasters with white statues in niches at its sides, a segmental pediment with
an oval medallion, and two corner turrets with ogee domes and needle spires.
The wings carry blind arched niches with urns at the screen level. The four
corner pavilions carry big dark mansard "bell" roofs with oval oculi and
spikes; between them a lower mansard with oval dormers runs under the roof
cornice. The east/north sides sit 2-2.5 m lower (bul. Vasil Levski), so those
walls get a small basement window row.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening, ground
from arch.utility import _ccw, walls

WALL = "#e8e0cb"        # warm ivory plaster, sun-faded
TRIM = "#f2ecdb"        # cornices, frames, pediments
JOINT = "#d3cab4"       # rustication groove
NICHE = "#d9d1bb"       # shadowed niche interior
STATUE = "#f4f1e6"      # white limestone statues
ROOF = "#45514b"        # dark blue-grey-green mansard
ROOF_D = "#39443f"      # dormer frames, domes
GLASS = "#46525e"
GLASS_D = "#333d46"
DOOR = "#2b3036"
STONE = "#b4afa4"       # granite steps
LETTER = "#4a4438"
IRON = "#3a3b36"
BAY = 3.5

TEXT = "КВАДРАТ 500"

# ---------------------------------------------------- stroke lettering (copy of the NHM font, subset)
GLYPHS = {
    "К": [[(0, 0), (0, .93)], [(.58, .93), (.06, .42)], [(.14, .5), (.6, 0)]],
    "В": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.5, .72), (.4, .52), (0, .52)],
          [(0, .52), (.44, .52), (.54, .26), (.44, 0), (0, 0)]],
    "А": [[(0, 0), (.31, .93), (.62, 0)], [(.14, .34), (.48, .34)]],
    "Д": [[(.1, .8), (.1, 0)], [(.52, .8), (.52, 0)], [(.02, .8), (.6, .8)],
          [(.02, 0), (.2, 0)], [(.42, 0), (.6, 0)]],
    "Р": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)]],
    "Т": [[(0, .93), (.6, .93)], [(.3, .93), (.3, 0)]],
    "5": [[(.5, .93), (.08, .93), (.06, .55), (.3, .62), (.48, .52), (.52, .22), (.32, 0), (.06, .08)]],
    "0": [[(.26, 0), (.46, .12), (.52, .46), (.46, .82), (.26, .93), (.06, .82), (0, .46), (.06, .12), (.26, 0)]],
}


def _adv(c):
    return .36 if c == " " else .74


def _text_width(s, h):
    return sum(_adv(c) * h for c in s)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .14 * h, n, color)
        x += _adv(ch) * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


# ---------------------------------------------------- small geometry helpers
def resample(ring, n):
    P = np.asarray(ring, float)
    Q = np.roll(P, -1, 0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*(Q - P).T))])
    t = np.linspace(0, s[-1], n + 1)[:-1]
    xs = np.interp(t, s, np.concatenate([P[:, 0], [P[0, 0]]]))
    ys = np.interp(t, s, np.concatenate([P[:, 1], [P[0, 1]]]))
    return list(zip(xs.tolist(), ys.tolist()))


def band(m, mat, r0, z0, r1, z1, color):
    """Quad strip between two equal-length rings; rings must run so (d x up) = outward."""
    for i in range(len(r0)):
        j = (i + 1) % len(r0)
        m.quad(mat, (*r0[i], z0), (*r0[j], z0), (*r1[j], z1), (*r1[i], z1), color)


def flat_band(m, mat, r0, r1, z, color):
    for i in range(len(r0)):
        j = (i + 1) % len(r0)
        a, b, c, d = (*r0[i], z), (*r0[j], z), (*r1[j], z), (*r1[i], z)
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
            a, b, c, d = a, d, c, b
        m.quad(mat, a, b, c, d, color)


def oval(m, mat, c, t, rx, rz, color, seg=12, hole=None):
    """Ellipse (filled, or a ring when hole=(rx2,rz2)) in the vertical plane
    spanned by horizontal unit t and up; the face looks along t x up."""
    c = np.asarray(c, float)
    t = np.asarray(t, float)
    t = t / (np.linalg.norm(t) or 1)
    up = np.array([0.0, 0.0, 1.0])

    def pt(rx_, rz_, a):
        return tuple(c + t * (rx_ * math.cos(a)) + up * (rz_ * math.sin(a)))
    if hole is None:
        pts = []
        for k in range(seg):
            pts += [tuple(c), pt(rx, rz, 2 * math.pi * k / seg), pt(rx, rz, 2 * math.pi * (k + 1) / seg)]
        m.tri(mat, pts, color=color)
    else:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            b = 2 * math.pi * (k + 1) / seg
            m.quad(mat, pt(rx, rz, a), pt(rx, rz, b), pt(hole[0], hole[1], b), pt(hole[0], hole[1], a), color)


def arch_ring(m, mat, w, uc, vc, r0, r1, n, color, k=7, a0=0.0, a1=math.pi):
    for i in range(k):
        t0 = a0 + (a1 - a0) * i / k
        t1 = a0 + (a1 - a0) * (i + 1) / k
        p = lambda r, t: w.at(uc + r * math.cos(t), vc + r * math.sin(t), n)
        m.quad(mat, p(r0, t0), p(r0, t1), p(r1, t1), p(r1, t0), color)


def bar(m, mat, w, a, b, t, n0, n1, color):
    """Solid bar from (u,v) a to b, width t (perpendicular), depth n0..n1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    A = (a[0] - px, a[1] - py)
    B = (b[0] - px, b[1] - py)
    C = (b[0] + px, b[1] + py)
    D = (a[0] + px, a[1] + py)
    m.quad(mat, w.at(*A, n1), w.at(*B, n1), w.at(*C, n1), w.at(*D, n1), color)
    m.quad(mat, w.at(*D, n0), w.at(*C, n0), w.at(*B, n0), w.at(*A, n0), color)
    m.quad(mat, w.at(*A, n0), w.at(*B, n0), w.at(*B, n1), w.at(*A, n1), color)
    m.quad(mat, w.at(*C, n0), w.at(*D, n0), w.at(*D, n1), w.at(*C, n1), color)


# ---------------------------------------------------- facade pieces
def kwin(m, w, u, v, wd, h, ped, lod):
    """Window in a cut opening. ped: 0 none, 1 triangular, 2 segmental."""
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)
        return
    f = .09
    for a, b, c, d in (((u, v), (u + wd, v), (u + wd, v + f), (u, v + f)),
                       ((u, v + h - f), (u + wd, v + h - f), (u + wd, v + h), (u, v + h)),
                       ((u, v + f), (u + f, v + f), (u + f, v + h - f), (u, v + h - f)),
                       ((u + wd - f, v + f), (u + wd, v + f), (u + wd, v + h - f), (u + wd - f, v + h - f))):
        m.quad("concrete", w.at(*a, .04), w.at(*b, .04), w.at(*c, .04), w.at(*d, .04), TRIM)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.12, GLASS)
    m.block("pvc", w, u + wd / 2 - .025, v + f, .05, h - 2 * f, -.10, -.05, TRIM)
    m.block("concrete", w, u - .13, v - .11, wd + .26, .11, 0, .11, TRIM)
    if ped == 1:
        uc = u + wd / 2
        bar(m, "concrete", w, (u - .16, v + h + .05), (uc, v + h + .42), .12, .02, .12, TRIM)
        bar(m, "concrete", w, (uc, v + h + .42), (u + wd + .16, v + h + .05), .12, .02, .12, TRIM)
        m.tri("concrete", [w.at(u - .02, v + h + .02, .05), w.at(uc, v + h + .36, .05),
                           w.at(u + wd + .02, v + h + .02, .05)], color=JOINT)
    elif ped == 2:
        arch_ring(m, "concrete", w, u + wd / 2, v + h + .02, wd / 2 + .02, wd / 2 + .2, .1, TRIM, k=6)


def niche(m, w, u, v, lod, rh=1.35, statue=False, urn=False):
    """Arched niche; v = sill, rh = rect height (arch r .55 above). statue=True puts a
    white figure in it, urn=True a vase on the sill."""
    if lod:
        m.panel("plaster", w, u - .55, v, 1.1, rh, .03, NICHE)
        return
    m.panel("plaster", w, u - .55, v, 1.1, rh + .35, .03, NICHE)
    bar(m, "concrete", w, (u - .62, v), (u - .62, v + rh), .13, .02, .1, TRIM)
    bar(m, "concrete", w, (u + .62, v), (u + .62, v + rh), .13, .02, .1, TRIM)
    arch_ring(m, "concrete", w, u, v + rh, .55, .68, .06, TRIM, k=6)
    if statue:
        m.block("stone", w, u - .24, v, .48, .35, .05, .4, "#c8c1ae")
        m.block("plaster", w, u - .15, v + .35, .3, .95, .1, .34, STATUE)
        m.block("plaster", w, u - .08, v + 1.3, .16, .22, .12, .3, STATUE)
    elif urn:
        cx, cy, cz = w.at(u, 0, .16)
        m.revolve("plaster", [(.02, 0), (.14, .06), (.16, .18), (.08, .3), (.1, .34), (.05, .4)],
                  (cx, cy, cz + v), sides=8, color=STATUE)


def rusticate(m, w, v0, v1, ops, step=.62):
    iv = sorted((o.u - .1, o.u + o.w + .1, o.v - .08, o.v + o.h + .08) for o in ops)
    v = v0
    while v < v1:
        spans = [(0.0, w.L)]
        for u0, u1, sv0, sv1 in iv:
            if sv0 - .02 < v < sv1 + .05:
                nxt = []
                for a, b in spans:
                    if u1 <= a or u0 >= b:
                        nxt.append((a, b))
                    else:
                        if u0 - a > .15:
                            nxt.append((a, u0))
                        if b - u1 > .15:
                            nxt.append((u1, b))
                spans = nxt
        for a, b in spans:
            m.panel("plaster", w, a, v, b - a, .04, .025, JOINT)
        v += step


# ---------------------------------------------------- building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    holes = b.holes or []
    z0, zg = b.z0, b.zg
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0
    H = z1 - z0
    n = len(R)
    fp = Polygon(R, holes)
    for p in b.get("parts") or []:
        fp = fp.union(Polygon(p["ring"]))
    fp = fp.buffer(0)

    if lod == 2:
        m.prism("flat", R, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, holes, z0, z1)
    WDIR = np.array([-0.984, 0.177])           # outward normal of the west facade
    west = [i for i in range(n) if ws[i][1].n @ WDIR > 0.9]
    # the middle bay: of the west walls the one standing most proud (photo 4:
    # the screen casts shadows on the recessed wing faces)
    ris = None
    if west:
        ris = max(west, key=lambda i: float(ws[i][1].n @ ((ws[i][1].p + ws[i][1].q) / 2)))
        ris = ws[ris][1]
    c = ris.L / 2 if ris is not None else 0.0

    # level constants, v above z0 (wall top H = v0 + 9.5)
    SA0, SA1 = v0 + 3.4, v0 + 3.66             # string course over the ground floor
    GS, GH, GW = v0 + 0.8, 2.2, 1.5            # ground floor windows
    NS, NH, NW = v0 + 4.0, 2.4, 1.5            # piano nobile windows
    TB0, TB1 = v0 + 6.7, v0 + 6.95             # thin band under the screen
    RC0 = v0 + 9.1                             # roof cornice (wings)

    for i, (_e, w) in enumerate(ws):
        inner = i >= n
        if w.L < .4:
            continue
        gv = (ground(*w.p[:2]) + ground(*w.q[:2])) / 2 - z0
        ops, wins = [], []
        if (not inner) and w.L >= 3.0:
            nb = max(1, round(w.L / BAY))
            s = w.L / nb
            is_ris = ris is not None and w is ris
            front = w.n @ WDIR > 0.9
            if is_ris:
                ops.append(Opening(c - 2.6, GS - .15, 5.2, 2.9, .3))          # twin portal
                for k in (-1, 1):
                    for dk in (-1.7, 1.7):
                        wins.append((c + k * 3.2 + dk - NW / 2, NS, NW, NH, 0))
                for su in (2.2, w.L - 2.2):
                    wins.append((su - .6, GS, 1.2, 2.2, 0))                   # GF flanks
            else:
                for j in range(nb):
                    uc = j * s + s / 2
                    wins.append((uc - GW / 2, GS, GW, GH, 0))
                    wins.append((uc - NW / 2, NS, NW, NH, 1 + j % 2))
                    if front:
                        if j % 2 == 0:
                            wins.append((uc - .55, TB1 + .1, 1.1, 1.7, -1))  # blind niche + urn
                    if gv < v0 - 1.2:
                        wins.append((uc - .5, gv + 1.0, 1.0, .85, -2))         # basement row
            for (u, vv, ww, hh, kind) in wins:
                if kind == -1:
                    ops.append(Opening(u, vv, ww, hh, .1))
                elif kind == -2:
                    ops.append(Opening(u, vv, ww, hh, .12))
                else:
                    ops.append(Opening(u, vv, ww, hh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else (), wc)
        for (u, vv, ww, hh, kind) in wins:
            if kind == -1:
                niche(m, w, u + .55, vv, lod, statue=False, urn=True)
            elif kind == -2:
                if not lod:
                    kwin(m, w, u, vv, ww, hh, 0, lod)
            else:
                kwin(m, w, u, vv, ww, hh, kind, lod)
        if inner:
            continue
        # bands and cornices
        m.block("concrete", w, 0, SA0, w.L, SA1 - SA0, 0, .14, TRIM)
        m.block("concrete", w, 0, TB0, w.L, TB1 - TB0, 0, .18, TRIM)
        if not (ris is not None and w is ris):
            m.block("concrete", w, 0, RC0, w.L, H - RC0, 0, .3, TRIM)
        if lod == 0 and not inner:
            rusticate(m, w, max(gv, 0.0) + .05, SA0 - .02, tuple(ops))

    # ---- risalit: portals, steps, screen, statues, pediment, turrets
    if ris is not None:
        if lod == 0:
            for k in range(6):                                       # steps
                m.block("concrete", ris, c - 7.0 - .3 * k, v0 - .5, 14 + .6 * k,
                        (GS - .15) - (v0 - .5) - .167 * k, 0, .6 + .45 * (5 - k), STONE)
            # twin arched portals
            for pc in (c - 1.3, c + 1.3):
                for su in (pc - .95, pc + .83):
                    bar(m, "concrete", ris, (su + .06, GS - .15), (su + .06, v0 + 2.4), .24, 0, .12, TRIM)
                arch_ring(m, "concrete", ris, pc, v0 + 2.4, .83, 1.07, .1, TRIM, k=8)
                pts = []
                for k in range(8):
                    pts += [ris.at(pc, v0 + 2.4, -.3),
                            ris.at(pc + .81 * math.cos(math.pi * k / 8), v0 + 2.4 + .81 * math.sin(math.pi * k / 8), -.3),
                            ris.at(pc + .81 * math.cos(math.pi * (k + 1) / 8), v0 + 2.4 + .81 * math.sin(math.pi * (k + 1) / 8), -.3)]
                m.tri("glass", pts, color=GLASS_D)
                for k in range(1, 6):
                    a = math.pi * k / 6
                    bar(m, "metal_dark", ris, (pc, v0 + 2.4),
                        (pc + .79 * math.cos(a), v0 + 2.4 + .79 * math.sin(a)), .04, -.26, -.2, IRON)
                m.panel("door", ris, pc - .78, GS - .15, 1.56, 2.3, -.45, DOOR)
            bar(m, "concrete", ris, (c, GS - .15), (c, v0 + 3.5), .3, 0, .14, TRIM)   # pier between
            bar(m, "concrete", ris, (c - 2.6, v0 + 3.5), (c + 2.6, v0 + 3.5), .22, 0, .16, TRIM)
            # giant-order screen: pilasters, blank panels, statue niches at the sides
            for pu in (c - 5.0, c - 1.7, c + 1.7, c + 5.0):
                m.block("plaster", ris, pu - .4, TB1, .8, H - TB1, 0, .15, WALL)
                m.block("concrete", ris, pu - .52, H - .5, 1.04, .3, 0, .22, TRIM)
                m.block("concrete", ris, pu - .48, TB1, .96, .2, 0, .17, TRIM)
            for su in (c - 7.3, c + 7.3):
                niche(m, ris, su, TB1 + .1, lod, rh=1.7, statue=True, urn=False)
            # entablature + segmental pediment with lettering
            pw = 5.75
            m.block("concrete", ris, c - pw, H, 2 * pw, .6, 0, .14, TRIM)
            sign_text(m, ris, c - _text_width(TEXT, .34) / 2, H + .13, .34, TEXT, LETTER, .17)
            # curved face: vertical curtain of quads under a circular top edge
            s_half, v_s, v_t = 4.6, H + 1.3, H + 3.7
            Rc = (s_half ** 2 + (v_t - v_s) ** 2) / (2 * (v_t - v_s))
            vc = v_t - Rc
            yu = lambda u: vc + math.sqrt(max(Rc * Rc - (u - c) ** 2, 0.0))
            for i in range(12):
                u0, u1 = c - s_half + 2 * s_half * i / 12, c - s_half + 2 * s_half * (i + 1) / 12
                m.quad("plaster", ris.at(u0, H + .6, .06), ris.at(u1, H + .6, .06),
                       ris.at(u1, yu(u1), .06), ris.at(u0, yu(u0), .06), "#ece4d0")
                bar(m, "concrete", ris, (u0, yu(u0)), (u1, yu(u1)), .16, 0, .22, TRIM)
            bar(m, "concrete", ris, (c - 4.6, H + .6), (c - 4.6, H + 1.3), .2, .0, .24, TRIM)
            bar(m, "concrete", ris, (c + 4.6, H + .6), (c + 4.6, H + 1.3), .2, .0, .24, TRIM)
            for sgn in (-1, 1):
                bar(m, "concrete", ris, (c + sgn * 4.6, H + 1.3), (c + sgn * 5.35, H + .95), .16, 0, .2, TRIM)
                bar(m, "concrete", ris, (c + sgn * 5.35, H + .95), (c + sgn * 5.62, H + .62), .16, 0, .2, TRIM)
            tvec = (ris.d[0], ris.d[1], 0.0)
            mx, my, mz = ris.at(c, H + 1.85, .1)
            oval(m, "concrete", (mx, my, mz), tvec, .72, .92, TRIM, hole=(.55, .72))
            oval(m, "plaster", (mx, my, mz), tvec, .55, .72, "#e4dcc6", seg=10)
            for sgn in (-1, 1):
                arch_ring(m, "concrete", ris, c + sgn * 2.3, H + 1.5, .5, .64, .06, TRIM, k=6)
                pts = []
                for k in range(6):
                    pts += [ris.at(c + sgn * 2.3, H + 1.5, .05),
                            ris.at(c + sgn * 2.3 + .5 * math.cos(math.pi * k / 6),
                                   H + 1.5 + .5 * math.sin(math.pi * k / 6), .05),
                            ris.at(c + sgn * 2.3 + .5 * math.cos(math.pi * (k + 1) / 6),
                                   H + 1.5 + .5 * math.sin(math.pi * (k + 1) / 6), .05)]
                m.tri("plaster", pts, color="#ddd5bf")
            bar(m, "metal_dark", ris, (c, H + 3.05), (c, H + 3.85), .07, 0, .1, IRON)
            fx, fy, _ = ris.at(c, 0, .05)
            m.revolve("metal_dark", [(.001, 0), (.1, .11), (.001, .22)], (fx, fy, z0 + H + 3.35), sides=8, color=IRON)
        # turrets
        for tu in (2.2, ris.L - 2.2):
            tx, ty, _ = ris.at(tu, 0, .3)
            zb = z0 + (TB1 + H + 1.35) / 2
            m.box("plaster" if lod == 0 else "flat", (tx, ty, zb),
                  (2.2, 2.0, H + 1.35 - TB1), ris.angle, wc)
            if lod == 0:
                m.box("concrete", (tx, ty, z0 + H + 1.24), (2.5, 2.3, .22), ris.angle, TRIM)
            m.revolve("roof_metal" if lod == 0 else "flat",
                      [(1.17, 0), (1.23, .16), (1.08, .6), (.82, 1.07), (.51, 1.53),
                       (.25, 1.8), (.08, 1.95), (.02, 1.98)],
                      (tx, ty, z0 + H + 1.35), sides=10 if lod == 0 else 8, color=ROOF_D)
            m.revolve("metal_dark", [(.05, 0), (.04, 2.4), (.015, 3.0)], (tx, ty, z0 + H + 3.3), sides=6, color=IRON)
            m.revolve("metal_dark", [(.001, 0), (.09, .1), (.001, .2)], (tx, ty, z0 + H + 6.2), sides=6, color=IRON)

    # ---- mansard roof, courtyard, corner bells
    sk = resample(list(fp.exterior.coords)[:-1], 170 if lod == 0 else 60)
    cl = resample(list(fp.buffer(-.7).exterior.coords)[:-1], 170 if lod == 0 else 60)
    cp = fp.buffer(-2.6)
    cap = resample(list(cp.exterior.coords)[:-1], 170 if lod == 0 else 60)
    band(m, "roof_bitumen" if lod == 0 else "flat", sk, z1, cl, z1 + 1.6, rc)
    band(m, "roof_bitumen" if lod == 0 else "flat", cl, z1 + 1.6, cap, z1 + 4.2, rc)
    if lod == 0:
        pass  # CAPTEST
        # oval dormers on the skirt of the front and back walls
        for i in range(n):
            w = ws[i][1]
            if abs(w.n @ WDIR) < 0.9 or (ris is not None and w is ris):
                continue
            nb = max(1, round(w.L / BAY))
            for j in range(nb):
                if j % 2:
                    continue
                uc = j * w.L / nb + w.L / nb / 2
                px, py, _ = w.at(uc, 0, -.18)
                oval(m, "roof_metal", (px, py, z1 + 1.0), (-w.n[1], w.n[0], 0), .45, .6, ROOF_D, hole=(.3, .42))
                oval(m, "glass", (px, py, z1 + 1.0), (-w.n[1], w.n[0], 0), .3, .42, GLASS_D, seg=10)
        # courtyard: parapet, apron, dark paving
        hp = list(holes[0]) if holes else None
        if hp:
            a = sum(hp[k][0] * hp[(k + 1) % len(hp)][1] - hp[(k + 1) % len(hp)][0] * hp[k][1]
                    for k in range(len(hp)))
            if a > 0:
                hp = hp[::-1]
            hr = resample(hp, 72)
            band(m, "plaster", hr, z1, hr, z1 + .75, wc)
            rin = []
            for k in range(len(hr)):
                p0, p1 = np.array(hr[k]), np.array(hr[(k + 1) % len(hr)])
                d = p1 - p0
                d = d / (np.linalg.norm(d) or 1)
                rin.append(tuple(p0 - np.array([d[1], -d[0]]) * 1.0))
            flat_band(m, "roof_bitumen", hr, rin, z1 + .75, rc)
            m.drape("paving", Polygon(hp), 0.0, 2.0, "#8e897e")
        # corner pavilion bells
        uax = np.array([0.984, -0.177])
        vax = np.array([0.177, 0.984])
        for ci in (0, 5, 6, 13):
            p = np.array(R[ci], float)
            a = np.array(R[(ci - 1) % n], float)
            bq = np.array(R[(ci + 1) % n], float)
            d1 = (p - a) / (np.linalg.norm(p - a) or 1)
            d2 = (bq - p) / (np.linalg.norm(bq - p) or 1)
            bis = np.array([-d1[1], d1[0]]) + np.array([-d2[1], d2[0]])
            bis = bis / (np.linalg.norm(bis) or 1)
            cx, cy = (p + bis * 4.6).tolist()
            zb = z1 + .02
            m.revolve("roof_bitumen", [(4.6, 0), (4.75, .4), (4.55, 1.3), (3.9, 2.6), (2.9, 3.9),
                                       (1.9, 4.9), (1.1, 5.6), (.5, 6.2), (.15, 6.7), (.02, 7.0)],
                      (cx, cy, zb), sides=16, color=rc)
            m.revolve("metal_dark", [(.06, 0), (.045, 2.4), (.018, 3.3)], (cx, cy, zb + 6.8), sides=6, color=IRON)
            m.revolve("metal_dark", [(.001, 0), (.1, .12), (.001, .24)], (cx, cy, zb + 9.9), sides=6, color=IRON)
            for sgn, ax in ((1, uax), (-1, uax), (1, vax), (-1, vax)):
                ox, oy = (np.array([cx, cy]) + ax * sgn * 4.0).tolist()
                t = (-ax[1], ax[0], 0.0)
                oval(m, "roof_metal", (ox, oy, zb + 2.6), t, .42, .54, "#5a6660", hole=(.3, .4))
                oval(m, "glass", (ox, oy, zb + 2.6), t, .3, .4, GLASS_D, seg=10)
    else:
        m.shape("flat", cp, z1 + 4.2, color=rc)
        for ci in (0, 5, 6, 13):
            p = np.array(R[ci], float)
            a = np.array(R[(ci - 1) % n], float)
            bq = np.array(R[(ci + 1) % n], float)
            d1 = (p - a) / (np.linalg.norm(p - a) or 1)
            d2 = (bq - p) / (np.linalg.norm(bq - p) or 1)
            bis = np.array([-d1[1] - d2[1], d1[0] + d2[0]])
            bis = bis / (np.linalg.norm(bis) or 1)
            cx, cy = (p + bis * 4.6).tolist()
            m.revolve("flat", [(4.6, 0), (4.55, 1.3), (2.9, 3.9), (1.1, 5.6), (.02, 7.0)],
                      (cx, cy, z1), sides=8, color=rc)