"""Под липите - the old corner restaurant of Sofia (Елин Пелин 1, Lozenets), since 1926.

A 3-storey ochre plastered corner house between Елин Пелин and Митрополит Кирил
Видински streets: rough stone ground floor, tall boarded windows with white
surrounds on the two upper floors, the big red name sign under the cornice and,
at the street corner, the famous wooden veranda: a chamfered porch that hugs the
corner with its sides parallel to the two streets, honey pine boards, full
lattice glazing over a wood wainscot, a gabled tile roof with deep bargeboards
and a pediment with a linden relief, "1926" and the "ПОДЪ ЛИПИТЕ" board.
The data gives one 10.9 x 10.4 m volume, 3 floors of 3.8 m to 11.4 m.

Params: wall_color, roof_color, accent (trim), accent2 (sign letters)."""
import math
from ks import Wall, Opening, rng
from parts.windows import window
from parts.roofs import pitched_roof
from parts.clutter import downpipe

OCHRE = "#d2b172"          # sun-faded ochre plaster of the upper floors
TRIM = "#e9e2d2"           # white surrounds and cornice
STONE = "#a59d92"          # rough stone of the ground floor
WOOD = "#b08444"           # veranda boards, warm old pine
WOOD_D = "#7d5a30"
WOOD_L = "#c8a468"         # name board
RED = "#b23a2e"            # the big sign letters
GLASS_D = "#414c55"
INK = "#4a2418"            # letters on the board
CREAM = "#e6d9b8"
CONC = "#b0aca3"
BLINDS = (None, None, .32, .45, .2)                 # curtain coverage fraction in some windows

# --------------------------------------------------------------- block letters
# glyphs on a 5 x 7 grid: ("r", x0, y0, x1, y1) rect, ("q", 4 corner points)
GL = {
    "А": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 6, 4, 7), ("r", 1, 2.8, 4, 3.8)],
    "Б": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 3.2, 4.4, 4.2), ("r", 3.4, 0, 4.4, 4.2), ("r", 1, 0, 4.4, 1)],
    "В": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.2, 7), ("r", 3.4, 3.6, 4.4, 7), ("r", 1, 3.2, 4.2, 4.2), ("r", 3.4, 0, 4.4, 3.6), ("r", 1, 0, 4.2, 1)],
    "Д": [("r", 0.8, 6, 4.2, 7), ("q", (0.8, 6), (1.8, 6), (1.0, 0), (0.0, 0)), ("q", (3.2, 6), (4.2, 6), (5.0, 0), (4.0, 0))],
    "Е": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 3.2, 4.0, 4.2), ("r", 1, 0, 4.4, 1)],
    "З": [("r", 0.6, 6, 4.4, 7), ("r", 3.4, 3.6, 4.4, 7), ("r", 1.4, 3.0, 4.4, 4.0), ("r", 3.4, 0, 4.4, 3.4), ("r", 0.6, 0, 4.4, 1)],
    "И": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0, 0), (1, 0), (5, 7), (4, 7))],
    "Й": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0, 0), (1, 0), (5, 7), (4, 7)), ("r", 1.6, 7.5, 3.4, 8.1)],
    "К": [("r", 0, 0, 1, 7), ("q", (1.0, 3.9), (2.1, 3.9), (5.0, 7.0), (3.9, 7.0)), ("q", (1.0, 3.1), (2.1, 3.1), (5.0, 0.0), (3.9, 0.0))],
    "Л": [("r", 4, 0, 5, 7), ("r", 0, 6, 5, 7), ("q", (0, 0), (1.0, 0), (1.9, 6), (0.9, 6))],
    "М": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0.4, 7), (1.5, 7), (2.9, 1.0), (2.0, 1.0)), ("q", (3.5, 7), (4.6, 7), (3.0, 1.0), (2.1, 1.0))],
    "Н": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 3, 4, 4)],
    "О": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 6, 4, 7), ("r", 1, 0, 4, 1)],
    "П": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 0, 6, 5, 7)],
    "Р": [("r", 0, 0, 1, 7), ("r", 1, 4, 4.2, 5), ("r", 3.4, 1.6, 4.4, 5), ("r", 1, 1.6, 4.4, 2.6)],
    "С": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 0, 4.4, 1)],
    "Т": [("r", 0, 6, 5, 7), ("r", 2, 0, 3, 6)],
    "У": [("q", (0, 7), (1.1, 7), (2.9, 2.6), (2.0, 2.6)), ("q", (3.9, 7), (5, 7), (3.0, 2.6), (2.1, 2.6)), ("r", 2, 0, 3, 3.2)],
    "Ъ": [("r", 0, 0, 1, 7), ("r", 1, 4.6, 2.4, 5.6), ("r", 1.4, 2.6, 2.4, 5.6), ("r", 2.4, 6, 5, 7), ("r", 3.2, 0, 4.2, 6)],
    "1": [("r", 2, 0, 3, 7), ("r", 1, 5.6, 2, 6.6)],
    "2": [("r", 0.6, 6, 4.4, 7), ("r", 3.4, 3.6, 4.4, 7), ("r", 1.4, 3.0, 4.4, 4.0), ("r", 0, 0, 1, 3.4), ("r", 0.6, 0, 4.4, 1)],
    "6": [("r", 0.6, 6, 4.4, 7), ("r", 0, 0, 1, 7), ("r", 0.6, 3.0, 4.4, 4.0), ("r", 3.4, 0, 4.4, 3.6), ("r", 0.6, 0, 4.4, 1)],
    "9": [("r", 0.6, 6, 4.4, 7), ("r", 0, 3.4, 1, 7), ("r", 3.4, 0, 4.4, 7), ("r", 0.6, 3.0, 4.4, 4.0)],
    "-": [("r", 1, 3.2, 4, 4.2)],
}


def _text(m, w, u, v, h, s, color, n=.06):
    """Flat block-Cyrillic letters on a wall, u,v = lower left, h = cap height."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if st[0] == "r":
                    _, x0, y0, x1, y1 = st
                    q = [(x + x0 * sc, v + y0 * sc), (x + x1 * sc, v + y0 * sc),
                         (x + x1 * sc, v + y1 * sc), (x + x0 * sc, v + y1 * sc)]
                else:
                    q = [(x + p[0] * sc, v + p[1] * sc) for p in st[1:5]]
                    if _area(q) < 0:
                        q = q[::-1]
                m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else 6.0)
    return x - u - sc


def _text_w(s, h):
    return (len(s) * 6.0 - 1.0) * h / 7.0


def _area(q):
    return sum((q[i][0] - q[0][0]) * (q[(i + 1) % 4][1] - q[0][1])
               - (q[(i + 1) % 4][0] - q[0][0]) * (q[i][1] - q[0][1]) for i in range(4))


def _hex(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def _shade(c, k):
    return "#" + "".join(f"{min(255, round(x * (1 + k))):02x}" for x in _hex(c))


def _slab(m, mat, w, pts, n0, n1, color):
    """A flat board with thickness: front face at n1, back at n0, edges between.
    pts = (u, v) corners in order, CCW seen from outside."""
    if _area(pts) < 0:
        pts = pts[::-1]
    A, B = [(w.at(*p, n1)) for p in pts], [(w.at(*p, n0)) for p in pts]
    m.quad(mat, A[0], A[1], A[2], A[3], color)
    m.quad(mat, B[3], B[2], B[1], B[0], color)
    for i in range(4):
        j = (i + 1) % 4
        m.quad(mat, A[i], B[i], B[j], A[j], color)


def _fan(m, mat, w, pts, n, color):
    """Flat triangle fan through wall-plane points pts (u, v), offset n out."""
    for i in range(1, len(pts) - 1):
        m.tri(mat, [w.at(*pts[0], n), w.at(*pts[i], n), w.at(*pts[i + 1], n)], None, color)


def _bar(m, w, p, q, t, n, color):
    """A straight board of thickness t from (u,v) p to q, flat on the wall at n."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    px, py = -dy / L * t / 2, dx / L * t / 2
    sq = [(p[0] + px, p[1] + py), (q[0] + px, q[1] + py), (q[0] - px, q[1] - py), (p[0] - px, p[1] - py)]
    if _area(sq) < 0:
        sq = sq[::-1]
    m.quad("wood", w.at(*sq[0], n), w.at(*sq[1], n), w.at(*sq[2], n), w.at(*sq[3], n), color)


def _slope(m, pts, color, ref):
    """Quad facing the way of ref (a 3-vector), flipping the winding if needed."""
    a, b, c = pts[0], pts[1], pts[2]
    d1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    d2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = d1[1] * d2[2] - d1[2] * d2[1]
    ny = d1[2] * d2[0] - d1[0] * d2[2]
    nz = d1[0] * d2[1] - d1[1] * d2[0]
    if nx * ref[0] + ny * ref[1] + nz * ref[2] < 0:
        pts = pts[::-1]
    mat = "roof_tile" if ref[2] else "flat"
    if len(pts) == 3:
        m.tri(mat, pts, None, color)
    else:
        m.quad(mat, *pts, color)


def _walls(ring, z0, z1):
    R = list(ring)
    for i in range(len(R)):
        yield Wall(R[i], R[(i + 1) % len(R)], z0, z1)


def _stone(m, w, z0, zb, r, lod, cut=()):
    """Rough stone ground floor: three courses of big dressed blocks over the
    plaster wall, cut around openings so nothing lands on a window."""
    if lod:
        return
    ranges = [(0, w.L)]
    for u0, u1 in cut:
        out = []
        for r0, r1 in ranges:
            if u1 <= r0 or u0 >= r1:
                out.append((r0, r1))
            else:
                if u0 - r0 > .1:
                    out.append((r0, u0))
                if r1 - u1 > .1:
                    out.append((u1, r1))
        ranges = out
    ch = (zb - z0) / 3.0
    for c in range(3):
        uw = 1.15 + r.random() * .75
        u = -uw * .5 * (c % 2)
        while u < w.L - .1:
            u0, u1 = max(u, 0), min(u + uw, w.L)
            u += uw + .03
            if u1 - u0 < .2 or any(u0 < q1 - .05 and u1 > q0 + .05 for q0, q1 in cut):
                continue
            m.block("stone", w, u0, z0 - w.z0 + c * ch + .02, u1 - u0, ch - .04, -.02, .05,
                    _shade(STONE, r.uniform(-.035, .03) - .03 * c))


def _lattice(m, w, u, v, wd, h, lod):
    """Wood lattice-glazed panel: recessed glass, frame and muntin bars in front."""
    m.panel("glass", w, u + .05, v + .05, wd - .1, h - .1, -.06, GLASS_D)
    if lod:
        return
    f = .07
    for a, b2, c, d in ((u, v, u + wd, v + f), (u, v + h - f, u + wd, v + h),
                        (u, v + f, u + f, v + h - f), (u + wd - f, v + f, u + wd, v + h - f)):
        m.block("wood", w, a, c, b2 - a, d - c, .0, .06, WOOD_D)
    for k in (1, 2, 3):
        m.block("wood", w, u + wd * k / 4.0 - .02, v + f, .04, h - 2 * f, .0, .05, WOOD_D)
    for k in (1, 2, 3, 4):
        m.block("wood", w, u + f, v + h * k / 5.0 - .02, wd - 2 * f, .04, .0, .05, WOOD_D)


def _surround(m, w, u, v, wd, h, tc, lod):
    """White architrave band and sill shelf around one opening."""
    if lod:
        return
    f = .13
    for u0, v0, u1, v1 in ((u - f, v, u, v + h), (u + wd, v, u + wd + f, v + h),
                           (u - f, v + h, u + wd + f, v + h + f), (u - f, v - f, u + wd + f, v)):
        m.block("plaster", w, u0, v0, u1 - u0, v1 - v0, 0, .055, tc)
    m.block("concrete", w, u - .1, v - .07, wd + .2, .07, 0, .1, _shade(tc, -.06))


def _unit(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    return (dx / L, dy / L)


def _vplan(b):
    """Plan of the corner veranda: a chamfered porch that hugs the corner at
    ring[3], its two sides parallel to the two street facades (offset slightly
    proud of them), the front wall cutting the corner square to the intersection."""
    R = [tuple(p)[:2] for p in b.ring]
    A = R[3]
    n2 = tuple(b["edges"][2]["normal"])
    n3 = tuple(b["edges"][3]["normal"])
    e3 = _unit(A, R[0])          # along edge 3, away from the corner
    g2 = _unit(A, R[2])          # along edge 2, away from the corner
    fx, fy = n2[0] + n3[0], n2[1] + n3[1]
    fl = math.hypot(fx, fy)
    F = (fx / fl, fy / fl)
    X = (A[0] + F[0] * .16, A[1] + F[1] * .16)      # where the two offset lines meet
    L3, L2 = 3.5, 3.0
    R3 = (X[0] + e3[0] * L3, X[1] + e3[1] * L3)
    R2 = (X[0] + g2[0] * L2, X[1] + g2[1] * L2)
    u = _unit(R2, R3)
    return dict(X=X, R2=R2, R3=R3, u=u, n=(u[1], -u[0]), n2=n2, n3=n3,
                L=math.hypot(R3[0] - R2[0], R3[1] - R2[1]), L3=L3, L2=L2)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    oc = P.get("wall_color") or OCHRE
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or "#8a4636"
    sc = P.get("accent2") or RED
    V = _vplan(b)
    ZE, ZR = zg + 3.6, zg + 5.45                 # veranda eaves, ridge
    ST = zg + 2.8                                 # top of the stone ground floor
    Corn = 0.24                                   # cornice height

    if lod == 2:                                  # far: massing and colours only
        m.prism("flat", ring, z0, z1, b.holes, color=oc)
        m.prism("flat", [V["R2"], V["R3"], V["X"]], z0, ZE, [], color=WOOD)
        mid = ((V["R2"][0] + V["R3"][0]) / 2, (V["R2"][1] + V["R3"][1]) / 2)
        n2, n3, n = V["n2"], V["n3"], V["n"]
        apexF = (mid[0] + n[0] * .3, mid[1] + n[1] * .3, ZR)
        apexB = (V["X"][0], V["X"][1], ZR)
        _slope(m, [(*_off(V["R3"], n3, .3), ZE), (*_off(V["X"], n3, .3), ZE), apexB, apexF], rc, (n3[0], n3[1], 0))
        _slope(m, [(*_off(V["R2"], n2, .3), ZE), (*_off(V["X"], n2, .3), ZE), apexB, apexF], rc, (n2[0], n2[1], 0))
        m.polygon("flat", ring, z1 + .02, b.holes, rc)
        return

    # ---- main walls: stone ground floor, plaster above, sign on the street faces
    ground = {3: [(3.75, 5.45), (6.35, 8.05), (8.75, 10.45)],
              2: [(1.35, 3.05), (3.95, 5.65), (6.05, 7.75)],
              1: [(1.35, 3.05), (4.59, 6.29), (7.83, 9.53)],
              0: [(1.75, 3.45), (6.95, 8.65)]}
    upper = {3: [(2.72, 4.08), (6.92, 8.28)],
             2: [(2.12, 3.48), (6.32, 7.68)],
             1: [(1.52, 2.88), (4.76, 6.12), (8.0, 9.36)],
             0: [(1.92, 3.28), (7.12, 8.48)]}
    for i, w in enumerate(_walls(ring, z0, z1)):
        wl = Wall(w.p, w.q, z0, ST)
        ops = [Opening(a, (zg + .8) - z0, b - a, 1.8, .16) for a, b in ground[i]]
        m.wall("stone", wl, ops, color=_shade(STONE, -.18))
        _stone(m, wl, z0, ST, r, lod, cut=ground[i])
        if not lod:
            for u0, u1 in ground[i]:
                window(m, wl, u0 + .06, (zg + .86) - z0, u1 - u0 - .12, 1.68, 0, "brown", r, sill=False, depth=.12)
        elif lod == 1:
            for u0, u1 in ground[i]:
                m.panel("glass", wl, u0, (zg + .8) - z0, u1 - u0, 1.8, .02, GLASS_D)
        up = Wall(w.p, w.q, ST, z1)
        ops = [Opening(a, (zg + 4.65) - ST, b - a, 1.9, .16) for a, b in upper[i]] + \
              [Opening(a, (zg + 8.45) - ST, b - a, 1.75, .16) for a, b in upper[i]]
        m.wall("plaster", up, ops, color=oc)
        for u0, u1 in upper[i]:
            for v, h in ((zg + 4.65, 1.9), (zg + 8.45, 1.75)):
                _surround(m, up, u0, v - ST, u1 - u0, h, _shade(tc, r.uniform(-.06, .02)), lod)
                if not lod:
                    window(m, up, u0 + .12, v - ST + .12, u1 - u0 - .24, h - .24, 0, "brown", r,
                           sill=False, blind=r.choice(BLINDS))
                elif lod == 1:
                    m.panel("glass", up, u0, v - ST, u1 - u0, h, .02, GLASS_D)
        if not lod and i in (2, 3):               # sun-faded plaster patches
            for _ in range(2):
                pu = r.uniform(.8, w.L - 2.6)
                m.panel("plaster", up, pu, (zg + 7.0) - ST, r.uniform(1.2, 2.0), 1.1, .03,
                        _shade(oc, r.uniform(-.05, .04)))
        for v in (zg + 6.75, zg + 8.25):          # string courses between floors
            m.block("plaster", up, .02, v - ST, w.L - .04, .15, 0, .06, _shade(oc, -.14))
        m.block("plaster", up, 0, z1 - Corn - ST, w.L, Corn, 0, .13, _shade(tc, -.10))
        if i in (2, 3):                           # the red name sign under the cornice
            s = "ПОДЪ ЛИПИТЕ"
            _text(m, up, (w.L - _text_w(s, .8)) / 2, (z1 - 1.06) - ST, .8, s, sc, n=.07)
        if not lod and i in (0, 1):
            downpipe(m, w, .12 if i else w.L - .12, z0 - w.z0, z1 - w.z0)

    pitched_roof(m, b, z1, lod, r, kind="hipped", pitch=30, overhang=.45, color=rc, chimneys=1)
    _veranda(m, b, lod, r, ZE, ZR, zg, rc)


def _veranda(m, b, lod, r, ZE, ZR, zg, rc):
    """The wooden corner veranda: chamfered porch, gabled tile roof with deep
    bargeboards, lattice front, pediment with the linden relief and the board."""
    V = _vplan(b)
    R2, R3, X, u, n = V["R2"], V["R3"], V["X"], V["u"], V["n"]
    L, L3, L2 = V["L"], V["L3"], V["L2"]
    n2, n3 = V["n2"], V["n3"]
    rot = math.degrees(math.atan2(u[1], u[0]))
    m.prism("concrete", [R2, R3, X], zg - .3, zg, [], color=CONC)     # porch floor slab
    gz = b.ground_min + .3                        # street level at the steps
    nst = max(3, math.ceil((zg - gz) / .19))
    mid = ((R2[0] + R3[0]) / 2, (R2[1] + R3[1]) / 2)
    for k in range(nst):
        top = zg - (k + 1) * (zg - gz) / nst
        c = (mid[0] + n[0] * (.15 + .3 * k), mid[1] + n[1] * (.15 + .3 * k))
        m.box("concrete", (*c, (top + gz - .2) / 2), (1.9, .3, top - gz + .2), rot, "#aaa69d")
    wF = Wall(R2, R3, zg, ZE)
    w3 = Wall(X, R3, zg, ZE)
    w2 = Wall(R2, X, zg, ZE)
    d0, d1 = L / 2 - .525, L / 2 + .525          # the doorway
    m.wall("wood", wF, [Opening(d0, 0, 1.05, 2.35, .12), Opening(d0, 2.45, 1.05, 1.15, .1),
                        Opening(.4, .95, .95, 2.7, .1), Opening(L - 1.35, .95, .95, 2.7, .1)], color=WOOD)
    m.wall("wood", w3, [Opening(.5, .95, 2.2, 2.7, .1)], color=WOOD)
    m.wall("wood", w2, [Opening(.45, .95, 1.9, 2.7, .1)], color=WOOD)
    for p in (R2, R3):                            # corner posts
        m.box("wood", (*p, (zg + ZE) / 2), (.18, .18, ZE - zg), rot, WOOD_D)
    if not lod:
        for w_, u0, u1 in ((wF, d0 - .025, d1 + .025),):
            for a, b2 in ((0, u0), (u1, L)):      # wainscot either side of the door
                m.block("wood", w_, a, 0, b2 - a, .9, 0, .05, WOOD_D)
                m.block("wood", w_, a - .02, .9, b2 - a + .04, .07, 0, .07, WOOD_L)
        for w_, wlen in ((w3, L3), (w2, L2)):
            m.block("wood", w_, 0, 0, wlen, .9, 0, .05, WOOD_D)
            m.block("wood", w_, 0, .9, wlen, .07, 0, .07, WOOD_L)
        _lattice(m, wF, .4, .95, .95, 2.7, lod)
        _lattice(m, wF, L - 1.35, .95, .95, 2.7, lod)
        _lattice(m, w3, .5, .95, 2.2, 2.7, lod)
        _lattice(m, w2, .45, .95, 1.9, 2.7, lod)
        m.panel("door", wF, L / 2 - .5, .02, 1.0, 2.3, -.05, WOOD_D)     # the open leaf
        m.panel("glass", wF, L / 2 - .4, 1.15, .8, .95, -.03, GLASS_D)
        m.block("wood", wF, L / 2 - .5, 1.08, 1.0, .07, 0, .03, WOOD_D)
        m.block("wood", wF, L / 2 - .03, .02, .06, 2.3, 0, .03, WOOD_D)
        m.panel("glass", wF, d0 + .06, 2.51, .93, .99, -.04, GLASS_D)    # door transom
    else:
        for w_, u0, wd in ((wF, .4, .95), (wF, L - 1.35, .95), (w3, .5, 2.2), (w2, .45, 1.9)):
            m.panel("glass", w_, u0, .95, wd, 2.7, .02, GLASS_D)
        m.panel("door", wF, L / 2 - .5, .02, 1.0, 2.3, -.03, WOOD_D)
    # ---- gabled tile roof: ridge runs back from the pediment apex over the corner
    E3a, E3b = (*_off(R3, n3, .3), ZE), (*_off(X, n3, .3), ZE)
    E2a, E2b = (*_off(R2, n2, .3), ZE), (*_off(X, n2, .3), ZE)
    apexF = (*_off(mid, n, .3), ZR)
    apexB = (*((E2b[0] + E3b[0]) / 2, (E2b[1] + E3b[1]) / 2), ZR)
    _slope(m, [E3a, E3b, apexB, apexF], rc, (n3[0] * .5, n3[1] * .5, 1))
    _slope(m, [E2a, E2b, apexB, apexF], rc, (n2[0] * .5, n2[1] * .5, 1))
    for Ea in (E3a, E2a):                         # deep bargeboards along the rake
        wB = Wall(Ea[:2], apexF[:2], ZE - .5, ZR + .3)
        za, zb = .48, ZR - ZE + .48
        _slab(m, "wood", wB, [(0, za - .02), (wB.L, zb - .02), (wB.L, zb - .34), (0, za - .34)],
              -.03, .05, WOOD_D)
    # ---- pediment: board at its base, "1926" above, the lit linden relief at the top
    wG = Wall(_off(R2, n, .03), _off(R3, n, .03), ZE, ZR + .12)
    m.tri("wood", [wG.at(0, 0), wG.at(L, 0), wG.at(L / 2, ZR - ZE + .06)], None, WOOD)
    cu = L / 2
    m.block("wood", wG, cu - 1.475, .02, 2.95, .54, .03, .18, WOOD_L)    # the name board
    _text(m, wG, cu - _text_w("ПОДЪ ЛИПИТЕ", .3) / 2, .12, .3, "ПОДЪ ЛИПИТЕ", INK, n=.2)
    _text(m, wG, cu - _text_w("1926", .2) / 2, .68, .2, "1926", CREAM, n=.06)
    cv = 1.02
    pts = [(cu, cv)] + [(cu + .72 * math.cos(math.radians(a)), cv + .72 * math.sin(math.radians(a)))
                        for a in range(0, 181, 15)]
    _fan(m, "plastic", wG, pts, .03, "#c9a86a")                     # lit semicircle panel
    _bar(m, wG, (cu, cv + .06), (cu, cv + .58), .07, .05, WOOD_D)    # trunk
    for dx, dy in ((-.48, .4), (.48, .4), (-.24, .56), (.24, .56), (-.62, .2), (.62, .2)):
        _bar(m, wG, (cu, cv + .5), (cu + dx, cv + .58 + dy), .05, .05, WOOD_D)


def _off(p, d, t):
    return (p[0] + d[0] * t, p[1] + d[1] * t)