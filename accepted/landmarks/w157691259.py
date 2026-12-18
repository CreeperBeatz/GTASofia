"""Гарнизонно стрелбище museum (cell c20_09, region r2_0, wikidata Q25478476).

A single-storey (82.2 x 18.7 m) historic garrison range building, renovated as a museum:
aged ochre plaster on a grey stone plinth, a row of 16 tall wooden box-window bays on
each long facade, and a low weathered grey-green metal gable roof (ridge 6.55 m above
the floor, standing seams, eave fascia, ridge cap). The main entrance faces the parade
ground on the south-east facade: stone surround, glazed double doors under a small
concrete canopy, four steps up from the ground, and the name plaque
"ГАРНИЗОННО СТРЕЛБИЩЕ" in dark stroke letters on a light band. The NW short side is a
party wall (plain), the SE gable end has two small windows. No invented logos.

Params: wall_color, wall_color2 (trim), roof_color."""
import math
import numpy as np
from ks import Opening, ground, rng
from arch.utility import _ccw, walls, _tint
from parts.clutter import downpipe
from parts.windows import window as win_unit

OCRE = "#c9bb92"          # aged ochre plaster
TRIM = "#ded5ba"          # light stone trim / window surrounds
PLINTH = "#8f8574"        # grey stone plinth
METAL = "#6b7266"         # weathered grey-green sheet metal roof
SEAM = "#7a8174"          # standing seams, a touch lighter
METAL_D = "#4e534b"       # eave fascia, rake boards
RIDGE_M = "#5a5f55"       # ridge cap
DOOR = "#3d463b"          # dark green joinery
GLASS = "#5d6d78"
CONC = "#b3aea4"
IRON = "#3a3d40"
PLAQUE = "#e0d9c0"        # name band
INK = "#39413a"           # plaque letters

# heights above zg (m)
PLATE = 3.46              # eave line (wall top is 3.40)
RIDGE = 6.55              # ridge
OVER = 0.38               # eave overhang
RAKE = 0.25               # roof overhang past the gable walls
WW, WH = 1.5, 2.2         # tall box windows
SILL = 0.9
NBAY = 16                 # bays per long facade
EW, EH = 2.4, 2.55        # entrance opening

GLYPH = {  # Cyrillic stroke letters, unit box ~0.62 wide, h=1
    "Г": [(0, 0, 0, 1), (0, 1, .62, 1)],
    "А": [(0, 0, .31, 1), (.31, 1, .62, 0), (0, .4, .62, .4)],
    "Р": [(0, 0, 0, 1), (0, 1, .42, 1), (.42, 1, .55, .85), (.55, .85, .55, .65), (.55, .65, .42, .52),
          (.42, .52, 0, .52)],
    "Н": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, .5, .62, .5)],
    "И": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, 0, .62, 1)],
    "З": [(0, .88, .3, 1), (.3, 1, .55, .8), (.55, .8, .3, .52), (.3, .52, .58, .36), (.58, .36, .55, .12),
          (.55, .12, .3, 0), (.3, 0, .02, .12)],
    "О": [(.27, 0, .45, .1), (.45, .1, .55, .5), (.55, .5, .45, .9), (.45, .9, .27, 1),
          (.27, 1, .09, .9), (.09, .9, 0, .5), (0, .5, .09, .1), (.09, .1, .27, 0)],
    "С": [(.58, .88, .28, 1), (.28, 1, .08, .85), (.08, .85, 0, .5), (0, .5, .08, .15), (.08, .15, .28, 0),
          (.28, 0, .58, .12)],
    "Т": [(0, 1, .62, 1), (.31, 1, .31, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .5, .45, .5), (0, 0, .55, 0)],
    "Л": [(0, 0, .2, 1), (.2, 1, .62, 1), (.62, 1, .62, 0)],
    "Б": [(0, 0, 0, 1), (0, 1, .58, 1), (0, .55, .48, .55), (.48, .55, .6, .4), (.6, .4, .6, .15),
          (.6, .15, .48, 0), (.48, 0, 0, 0)],
    "Щ": [(0, 0, 0, 1), (0, 0, .62, 0), (.31, 0, .31, 1), (.62, 0, .62, 1), (.5, 0, .6, -.22)],
}


def _adv(c):
    return .36 if c == " " else .74


def _tw(h, s):
    return sum(_adv(c) * h for c in s)


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, D)] + [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0, n1):
    t = .16 * h
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPH[ch]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += _adv(ch) * h
    return x


def _q(m, mat, P, color, ref):
    """Quad whose normal points towards ref."""
    P = [np.asarray(p, float) for p in P]
    if np.dot(np.cross(P[1] - P[0], P[3] - P[0]), ref) < 0:
        P = P[::-1]
    m.quad(mat, P[0], P[1], P[2], P[3], color)


def _tri(m, mat, P, color, ref):
    P = [np.asarray(p, float) for p in P]
    if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), ref) < 0:
        P = P[::-1]
    m.tri(mat, P, None, color)


def _steps(m, w, uc, gnd, flr, wd, depth=.32):
    """Steps from ground gnd up to floor flr (wall-local v)."""
    if flr - gnd < .06:
        return
    n = max(1, min(5, int(round((flr - gnd) / .16))))
    rise = (flr - gnd) / n
    for k in range(n):
        m.block("concrete", w, uc - wd / 2, gnd + k * rise, wd, rise + .004, .04, .04 + (n - k) * depth, CONC)


def _gable(m, w, col):
    """Plaster triangle over a gable-end wall, 6 cm proud so it never z-fights."""
    H = w.H
    P = [w.at(-.02, H - .30, .06), w.at(w.L + .02, H - .30, .06), w.at(w.L / 2, H + (RIDGE - 3.4), .06)]
    _tri(m, "plaster", P, col, [w.n[0], w.n[1], 0])


def _roof(m, w0, w2, ring, AZP, AZR, r, zg):
    """Two metal planes eave->ridge, rake boards, eave fascias, standing seams, ridge cap."""
    p0, p1, p2, p3 = [np.asarray(ring[i], float) for i in range(4)]
    A = (p1 + p2) / 2.0                                    # ridge ends = midpoints of the gable walls
    B = (p3 + p0) / 2.0
    ab = B - A
    lab = float(np.hypot(*ab))
    ab = ab / lab
    a_ext, b_ext = A - ab * RAKE, B + ab * RAKE
    d0, n0 = w0.d, w0.n
    d2, n2 = w2.d, w2.n
    e0a = p0 + n0 * OVER - d0 * RAKE
    e0b = p1 + n0 * OVER + d0 * RAKE
    e2a = p2 + n2 * OVER - d2 * RAKE
    e2b = p3 + n2 * OVER + d2 * RAKE
    mc = _tint(METAL, r.uniform(.97, 1.03))
    # ridge ends: A side = a_ext (next to gable wall edge 1), B side = b_ext (edge 3).
    # The eave line of edge 0 runs p0 -> p1, i.e. B side first, so its ridge parameter
    # runs b_ext -> a_ext; edge 2 runs the other way round. Getting this backwards
    # twists every strip across the roof.
    for (ea, eb, na, da, ra, rb) in ((e0a, e0b, n0, d0, b_ext, a_ext),
                                     (e2a, e2b, n2, d2, a_ext, b_ext)):
        # eight longitudinal strips, each with its own weathered tint
        ns = 8
        for k in range(ns):
            t0, t1 = k / ns, (k + 1) / ns
            E0, E1 = ea + (eb - ea) * t0, ea + (eb - ea) * t1
            R0, R1 = ra + (rb - ra) * t0, ra + (rb - ra) * t1
            _q(m, "roof_metal", [(*E0, AZP), (*E1, AZP), (*R1, AZR), (*R0, AZR)],
               _tint(METAL, r.uniform(.92, 1.08)), [na[0], na[1], 0.62])
        # rust / weather streaks running down the slope
        for k in range(5):
            t0 = r.uniform(.05, .92)
            tw = r.uniform(.06, .16) / float(np.hypot(*(eb - ea)))
            s1 = r.uniform(.4, .85)
            S = []
            for t, s in ((t0 - tw, 0.0), (t0 + tw, 0.0), (t0 + tw, s1), (t0 - tw, s1)):
                e = ea + (eb - ea) * t
                x = ra + (rb - ra) * t
                q = e + (x - e) * s
                S.append((q[0], q[1], AZP + (AZR - AZP) * s + .02))
            _q(m, "roof_metal", S, _tint(METAL, .8), [na[0], na[1], 0.62])
        # rake boards hanging under the sloping roof edges
        for (e, x, sgn) in ((ea, ra, -1.0), (eb, rb, 1.0)):
            Q = [(*e, AZP), (*x, AZR), (*x, AZR - .16), (*e, AZP - .16)]
            _q(m, "metal_dark", Q, METAL_D, [da[0] * sgn, da[1] * sgn, 0])
        # standing seams down the slope
        L = float(np.hypot(*(eb - ea)))
        n_seam = max(6, int(round(L / 1.7)))
        ht = .05 / L
        for i in range(1, n_seam):
            t0, t1 = i / n_seam - ht, i / n_seam + ht
            S = []
            for t, s in ((t0, 0.0), (t1, 0.0), (t1, 1.0), (t0, 1.0)):
                e = ea + (eb - ea) * t
                x = ra + (rb - ra) * t
                q = e + (x - e) * s
                S.append((q[0], q[1], AZP + (AZR - AZP) * s + .028))
            _q(m, "roof_metal", S, SEAM, [na[0], na[1], 0.62])
    # eave fascias along both long sides
    for w in (w0, w2):
        m.block("metal_dark", w, -RAKE - .06, w.H + (PLATE - 3.4) - .20, w.L + 2 * RAKE + .12, .22, .0, OVER + .06, METAL_D)
    # horizontal soffit under the overhang, facing down, so no sky shows through
    # at the eaves or the gable ends; the four quads meet edge-to-edge, never overlap
    ZS = AZP - .03
    SC = _tint(CONC, .88)
    for (pa, pb, qa, qb) in ((p0, p1, p0 + n0 * OVER, p1 + n0 * OVER),
                             (p2, p3, p2 + n2 * OVER, p3 + n2 * OVER)):
        _q(m, "plaster", [(*pa, ZS), (*pb, ZS), (*qb, ZS), (*qa, ZS)], SC, [0, 0, -1.0])
    _q(m, "plaster", [(*p1, ZS), (*p2, ZS), (*e2a, ZS), (*e0b, ZS)], SC, [0, 0, -1.0])
    _q(m, "plaster", [(*p3, ZS), (*p0, ZS), (*e0a, ZS), (*e2b, ZS)], SC, [0, 0, -1.0])
    # ridge cap
    mid = (A + B) / 2.0
    ang = math.degrees(math.atan2(ab[1], ab[0]))
    m.box("roof_metal", (mid[0], mid[1], zg + RIDGE + .06), (lab + 2 * RAKE + .3, .34, .2), ang, RIDGE_M)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0, z1 = b.zg, b.z0, b.z1
    gz = zg - z0                                   # floor level in wall-local v
    wc = P.get("wall_color") or OCRE
    tc = P.get("wall_color2") or TRIM
    rc = P.get("roof_color") or METAL
    ws = walls(ring, None, z0, z1)
    AZP, AZR = zg + PLATE, zg + RIDGE            # absolute eave / ridge heights

    # bay layout on the two long facades: entrance / service door replace bays
    L0, L2 = ws[0][1].L, ws[2][1].L
    sp0, sp2 = L0 / NBAY, L2 / NBAY
    eu = L0 / 2.0                                  # entrance at the centre pier
    ud = 3.5 * sp2                                 # service door in bay 3 of the back facade
    skip0 = {7, 8}                                 # central bays left blank for entrance + plaque
    skip2 = {3}

    # ==================================================== lod 2: flat block + roof planes
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        _roof_flat(m, ring, z1, AZR, wc, rc)
        return

    # ==================================================== lod 1: blocks + glass strips
    if lod == 1:
        m.prism("plaster", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        _roof_flat(m, ring, z1, AZR, _tint(wc, 1.05), rc)
        for i, (e, w) in enumerate(ws):
            if w.L < 1.2 or (e and e["party"] > .5):
                continue
            g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
            if gz - g0 > .05:
                m.panel("concrete", w, 0, g0, w.L, gz - g0 + .02, .02, PLINTH)
            if i == 0:
                for k in range(NBAY):
                    if k in skip0:
                        continue
                    uc = (k + .5) * sp0
                    m.panel("glass", w, uc - WW / 2, gz + SILL, WW, WH, .02, GLASS)
                m.panel("glass", w, eu - EW / 2, gz, EW, EH, .02, GLASS)
                m.panel("plastic", w, eu - 2.9, gz + 2.78, 5.8, .48, .05, PLAQUE)
                m.block("concrete", w, eu - 1.7, gz + 2.64, 3.4, .1, .02, .95, CONC)
            elif i == 2:
                for k in range(NBAY):
                    if k in skip2:
                        continue
                    uc = (k + .5) * sp2
                    m.panel("glass", w, uc - WW / 2, gz + SILL, WW, WH, .02, GLASS)
                m.panel("plastic", w, ud - .55, gz, 1.1, 2.15, .02, DOOR)
            elif i == 3:
                for u in (.3 * w.L, .7 * w.L):
                    m.panel("glass", w, u - .45, gz + 1.05, .9, 1.5, .02, GLASS)
        return

    # ==================================================== lod 0
    for i, (e, w) in enumerate(ws):
        party = bool(e and e["party"] > .5)
        col = _tint(wc, r.uniform(.96, 1.04))
        g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
        if w.L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        ops = []
        if not party:
            if i in (0, 2):
                skip = skip0 if i == 0 else skip2
                sp = sp0 if i == 0 else sp2
                for k in range(NBAY):
                    if k in skip:
                        continue
                    ops.append(Opening((k + .5) * sp - WW / 2, gz + SILL, WW, WH, .16))
                if i == 0:
                    ops.append(Opening(eu - EW / 2, gz, EW, EH, .3))
                else:
                    ops.append(Opening(ud - .55, gz, 1.1, 2.15, .2))
            elif i == 3:
                for u in (.3 * w.L, .7 * w.L):
                    ops.append(Opening(u - .45, gz + 1.05, .9, 1.5, .14))
        m.wall("plaster", w, ops, col)
        if party:
            m.block("concrete", w, 0, g0, w.L, gz - g0 + .02, .005, .04, PLINTH)
            continue
        # ---- plinth, split around the doors
        segs = [(0.0, w.L)]
        if i == 0:
            segs = [(0.0, eu - 1.5), (eu + 1.5, w.L)]
        elif i == 2:
            segs = [(0.0, ud - .7), (ud + .7, w.L)]
        for a, c in segs:
            if c - a > .3 and gz - g0 > .05:
                m.block("concrete", w, a, g0, c - a, gz - g0 + .02, .005, .05, PLINTH)
        # ---- corner pilasters: the long facades must not run bare into the corners
        if not party:
            for uc in (.3, w.L - .3):
                m.block("plaster", w, uc - .28, g0, .56, gz + 3.30 - g0, .005, .05, _tint(wc, 1.07))
        # ---- faded plaster patches on the piers, so the render is not one flat colour
        if i in (0, 2):
            skip = skip0 if i == 0 else skip2
            sp = sp0 if i == 0 else sp2
            for k in range(NBAY - 1):
                if k in skip or k + 1 in skip or r.random() > .55:
                    continue
                u0 = k * sp + WW / 2 + r.uniform(.15, sp - WW - 2.55)
                m.panel("plaster", w, u0, r.uniform(gz + .5, gz + 1.9), r.uniform(.9, 2.4), r.uniform(.5, 1.1),
                        .025, _tint(wc, r.uniform(.88, .98)))
        # ---- windows
        if i in (0, 2):
            skip = skip0 if i == 0 else skip2
            sp = sp0 if i == 0 else sp2
            for k in range(NBAY):
                if k in skip:
                    continue
                win_unit(m, w, (k + .5) * sp - WW / 2, gz + SILL, WW, WH, 0, "old", r, sill=True)
        elif i == 3:
            for u in (.3 * w.L, .7 * w.L):
                win_unit(m, w, u - .45, gz + 1.05, .9, 1.5, 0, "old", r, sill=True)
        # ---- entrance on the parade-ground facade
        if i == 0:
            _entrance(m, w, eu, g0, gz, r)
            g0e = ground(*w.at(eu, 0, .9)[:2]) - z0
            _steps(m, w, eu, g0e, gz, 3.2)
            # name plaque above the canopy
            h = .40
            tw = _tw(h, "ГАРНИЗОННО СТРЕЛБИЩЕ")
            m.block("plastic", w, eu - 2.9, gz + 2.78, 5.8, .48, .025, .055, PLAQUE)
            _text(m, w, eu - tw / 2, gz + 2.83, h, "ГАРНИЗОННО СТРЕЛБИЩЕ", INK, .075, .105)
        # ---- service door on the back facade
        if i == 2:
            m.panel("plastic", w, ud - .53, gz + .02, 1.06, 2.09, -.16, DOOR)
            for a, b2, c, d in ((ud - .58, gz, ud - .5, gz + 2.2), (ud + .5, gz, ud + .58, gz + 2.2),
                                (ud - .58, gz + 2.12, ud + .58, gz + 2.2)):
                m.panel("metal_dark", w, a, b2, c - a, d - b2, -.12, IRON)
            m.block("concrete", w, ud - .75, gz + 2.28, 1.5, .08, .02, .55, CONC)
            if gz - g0 > .05:
                m.block("concrete", w, ud - .7, g0, 1.4, gz - g0 + .02, .04, .5, CONC)
        # ---- downpipes at the corners of the long facades
        if i in (0, 2):
            downpipe(m, w, .45, g0 + .2, gz + 3.1)
            downpipe(m, w, w.L - .45, g0 + .2, gz + 3.1)

    # ---- gable triangles and the metal roof
    _gable(m, ws[1][1], _tint(wc, 1.02))
    _gable(m, ws[3][1], _tint(wc, 1.02))
    _roof(m, ws[0][1], ws[2][1], ring, AZP, AZR, r, zg)


def _roof_flat(m, ring, z1, RV, wc, rc):
    """Far LOD: walls already prised to z1; add plain roof planes + gable triangles."""
    p0, p1, p2, p3 = [np.asarray(ring[i], float) for i in range(4)]
    A = (p1 + p2) / 2.0
    B = (p3 + p0) / 2.0
    ab = B - A
    lab = float(np.hypot(*ab))
    ab = ab / lab
    a_ext, b_ext = A - ab * RAKE, B + ab * RAKE
    for (p, q, n) in ((p0, p1, _out_n(p0, p1)), (p2, p3, _out_n(p2, p3))):
        e = p + n * OVER
        e2 = q + n * OVER
        _q(m, "flat", [(*e, z1 + .06), (*e2, z1 + .06), (*b_ext, RV), (*a_ext, RV)], rc, [n[0], n[1], .62])
    for (p, q) in ((p1, p2), (p3, p0)):
        mid = (p + q) / 2.0
        n = _out_n(p, q)
        _tri(m, "flat", [(*p, z1 - .1), (*q, z1 - .1), (*mid, RV)], wc, [n[0], n[1], 0])


def _out_n(p, q):
    d = np.asarray(q, float) - np.asarray(p, float)
    L = float(np.hypot(*d)) or 1e-9
    return np.asarray([d[1] / L, -d[0] / L])


def _entrance(m, w, eu, g0, gz, r):
    """Stone surround, glazed double doors, concrete canopy with struts."""
    # surround
    for s in (-1, 1):
        m.block("plaster", w, eu + s * (EW / 2 + .22) - (.22 if s > 0 else 0), gz, .22, 2.62, .005, .09, TRIM)
    m.block("plaster", w, eu - EW / 2 - .26, gz + 2.62, EW + .52, .14, .005, .09, TRIM)
    # recessed glazing: dark glass, green joinery bars in front of it
    m.panel("glass", w, eu - EW / 2 + .04, gz + .04, EW - .08, EH - .09, -.26, _tint(GLASS, 1.18))
    fr = -.2
    for a, b2, c, d in ((eu - 1.18, gz, eu - 1.1, gz + 2.5), (eu + 1.1, gz, eu + 1.18, gz + 2.5),
                        (eu - 1.18, gz + 2.42, eu + 1.18, gz + 2.5), (eu - .03, gz, eu + .03, gz + 2.42),
                        (eu - 1.18, gz, eu + 1.18, gz + .06), (eu - 1.18, gz + .95, eu + 1.18, gz + 1.03)):
        m.panel("plastic", w, a, b2, c - a, d - b2, fr, DOOR)
    for s in (-1, 1):
        m.block("metal_dark", w, eu + s * .14 - .02, gz + .85, .04, .55, -.19, -.12, "#9aa0a3")   # handles
    # canopy + struts
    m.block("concrete", w, eu - 1.7, gz + 2.86 - .22, 3.4, .1, .02, .95, CONC)
    for s in (-1, 1):
        m.tube("metal", [w.at(eu + s * 1.45, gz + 2.16, .04), w.at(eu + s * 1.45, gz + 2.64, .88)], .022, 6, IRON)