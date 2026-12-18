"""Товарна гара Захарна фабрика - the sugar-factory freight station, Sofia (Krasno Selo,
near Sveta Troitsa, between the two rail tracks; the service road curls round the west end).

The old sugar-factory goods yard (c. 1900-1920): one long single-storey red-brick
goods warehouse, 95.6 m along the tracks, with a smaller dispatch-office wing
(15.8 x 24.6 m) sticking out to the north at the west end. Visible parts:
  - long brick hall, eaves ~6.6 m, gable roof (ridge along the tracks, ~9.4 m),
    weathered dark-grey steel sheet, ridge cap, four roof lights on the track slope;
  - wing block, eaves ~7.6 m, its own gable (ridge across the hall, ~10.6 m);
  - track-facing (south) facade: six big loading gates 4.2 x 4.3 m with segmental
    brick arches, faded green plank doors, tall windows with white lintels and sills
    between them, a concrete loading apron along the platform edge;
  - north facade: four loading gates and windows;
  - west gable end (the approach): main white double entrance with a small canopy
    and concrete landing, flanking windows, and the station name board
    "ТОВАРНА ГАРА / ЗАХАРНА ФАБРИКА" - dark board, white letters;
  - east gable end: one big gate and a window;
  - grey stone plinth, cornice band under the eaves, louvre vents, downpipes,
    rain grime under the cornice and a dust band at the base.

Params: wall_color, roof_color, accent."""
import math
from ks import Wall, Opening

BRICK = "#8a5642"        # muted sun-faded red brick (dusty, not orange)
ARCH = "#916049"         # slightly lighter brick of the segmental arches
TRIM = "#c6bda6"         # aged cream plaster: lintels, sills, cornice, entrance surround
PLINTH = "#a29c8e"       # grey stone plinth
CONC = "#a8a294"         # loading apron, landing
ROOF = "#5b6360"         # weathered grey-green steel sheet
ROOF2 = "#6a716c"        # ridge cap
DOOR = "#5e6e5f"         # faded green plank doors
DOOR_D = "#48544a"       # door shadow / frame
DARK = "#2e2c28"
GLASS = "#525e66"
INK = "#e9e5d8"          # sign letters
BOARD = "#39443c"        # dark green name board


# ------------------------------------------------------------- block letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "З": [(.7, 6, 4.5, 7), (3.5, 5, 4.5, 6.4), (.7, 3.2, 4.5, 4.2), (3.5, .6, 4.5, 3.6), (.7, 0, 4.5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Б": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (4, 0, 5, 4), (1, 0, 4, 1)],
    "Ж": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "К": [(0, 0, 1, 7), (1, 4, 2, 5), (2, 5, 3, 6), (3, 6, 4, 7), (1, 2, 2, 3), (2, 1, 3, 2), (3, 0, 4, 1)],
    "Ф": [(2, 0, 3, 7), (0, 1, 1, 6), (0, 5, 2, 6), (0, 1, 2, 2), (4, 1, 5, 6), (3, 5, 5, 6), (3, 1, 5, 2)],
    " ": [],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left of the text."""
    sc = h / 7.0
    x = u
    for ch in s:
        if ch == "Х":                                   # two crossing diagonals
            for k, st in enumerate((((0, 6.5), (1.1, 7), (5, .5), (3.9, 0)),
                                    ((3.9, 7), (5, 6.5), (1.1, 0), (0, .5)))):
                q = _quad_ccw([(x + a * sc, v + c * sc) for a, c in st])
                m.quad("flat", w.at(*q[0], n + .014 * k), w.at(*q[1], n + .014 * k),
                       w.at(*q[2], n + .014 * k), w.at(*q[3], n + .014 * k), color)
        else:
            g = GL.get(ch)
            if g:
                for st in g:
                    if isinstance(st, tuple):
                        q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                             (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                    else:
                        q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                    if len(q) == 3:
                        m.tri("flat", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                    else:
                        m.quad("flat", w.at(*q[0], n), w.at(*q[1], n),
                               w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def _arcband(m, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=6):
    """Segmental-arch band (brick voussoirs) on a wall, centred (cu, cv)."""
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1),
              p(r1, ta, n1), p(r0, tb, n1), p(r0, ta, n1)]
    m.tri("brick", Q, color=color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg = b.z0, b.zg
    GV = zg - z0                                   # v of ground level on the walls
    wc = P.get("wall_color") or BRICK
    rc = P.get("roof_color") or ROOF
    tr = P.get("accent") or TRIM
    m.cover(b.id)

    O = ring[0]
    d = (ring[1][0] - O[0], ring[1][1] - O[1]); L = math.hypot(*d)
    D1 = (d[0] / L, d[1] / L); DD = (-D1[1], D1[0])        # along the tracks (ESE), inwards (NNW)

    def W(u, v):
        return (O[0] + u * D1[0] + v * DD[0], O[1] + u * D1[1] + v * DD[1])

    U1 = 95.6                    # hall length along u
    WU = 15.8                    # wing width along u
    VN = 19.2                    # hall depth (north wall of the hall)
    VN2 = 24.6                   # wing north wall
    EAVE_H, RIDGE_H = 6.6, 9.4
    WEAVE_H, WRIDGE_H = 7.6, 10.6
    OV = .45                     # roof overhang
    DOOR_W, DOOR_H = 4.2, 4.3

    def wall(i, j, ztop):
        return Wall(W(*i), W(*j), z0, ztop)

    # ------------------------------------------------ far away: massing only
    if lod == 2:
        m.prism("flat", [W(0, 0), W(U1, 0), W(U1, VN), W(0, VN)],
                z0, zg + EAVE_H, color=wc, top_mat="flat", top_color=rc)
        m.prism("flat", [W(0, VN), W(WU, VN), W(WU, VN2), W(0, VN2)],
                z0, zg + WEAVE_H, color=wc, top_mat="flat", top_color=rc)
        m.prism("flat", [W(WU + OV, 9.0), W(U1, 9.0), W(U1, 10.2), W(WU + OV, 10.2)],
                zg + EAVE_H - .2, zg + RIDGE_H - .6, color=rc, top_mat="flat", top_color=rc)
        m.prism("flat", [W(7.3, VN - OV), W(8.5, VN - OV), W(8.5, VN2 + OV), W(7.3, VN2 + OV)],
                zg + WEAVE_H - .2, zg + WRIDGE_H - .6, color=rc, top_mat="flat", top_color=rc)
        return

    # ------------------------------------------------ roofs
    e, g = zg + EAVE_H, zg + RIDGE_H
    US = WU + OV + .1                        # hall roof starts east of the wing eave
    seam = _tint(rc, .78)
    for vv, sgn in ((-OV, 1), (VN + OV, -1)):        # south and north slopes
        a0, a1 = W(US, vv), W(U1 + OV, vv)
        c0, c1 = W(US, 9.6), W(U1 + OV, 9.6)
        if sgn > 0:
            m.quad("roof_metal", (*a0, e - .05), (*a1, e - .05), (*c1, g), (*c0, g), rc)
        else:
            m.quad("roof_metal", (*c0, g), (*c1, g), (*a1, e - .05), (*a0, e - .05), rc)
        # standing-seam ribs down the slope (sheet-steel, one rib per ~1.6 m)
        uu = US + .4
        while uu < U1 + OV - .25:
            if sgn > 0:
                m.quad("roof_metal", (*W(uu, vv), e - .035), (*W(uu + .08, vv), e - .035),
                       (*W(uu + .08, 9.55), g - .02), (*W(uu, 9.55), g - .02), seam)
            else:
                m.quad("roof_metal", (*W(uu, 9.55), g - .02), (*W(uu + .08, 9.55), g - .02),
                       (*W(uu + .08, vv), e - .035), (*W(uu, vv), e - .035), seam)
            uu += 1.6
        # soffit strip under the overhanging eave
        m.quad("flat", (*a0, e - .05), (*W(US, vv + sgn * .35), e - .05),
               (*W(U1 + OV, vv + sgn * .35), e - .05), (*a1, e - .05), _tint(wc, .75))
    # valley flashing where the hall roof runs into the wing
    m.polygon("metal_dark", [W(WU - .15, -OV), W(US + .05, -OV), W(US + .05, VN + OV), W(WU - .15, VN + OV)],
              zg + EAVE_H - .02, color=ROOF2)
    # east gable triangle
    m.tri("brick", [(*W(U1, 0), e), (*W(U1, VN), e), (*W(U1, 9.6), g)], None, wc)

    we, wg = zg + WEAVE_H, zg + WRIDGE_H
    for uu, sgn in ((-OV, -1), (WU + OV, 1)):
        a0, a1 = W(uu, -OV), W(uu, VN2 + OV)
        c0, c1 = W(7.9, -OV), W(7.9, VN2 + OV)
        if sgn < 0:
            m.quad("roof_metal", (*c0, wg), (*c1, wg), (*a1, we - .05), (*a0, we - .05), rc)
        else:
            m.quad("roof_metal", (*a0, we - .05), (*a1, we - .05), (*c1, wg), (*c0, wg), rc)
        vv = -OV + .4
        while vv < VN2 + OV - .25:                      # seams run down the slope
            if sgn < 0:
                m.quad("roof_metal", (*W(7.9, vv), wg - .02), (*W(7.9, vv + .08), wg - .02),
                       (*W(uu, vv + .08), we - .035), (*W(uu, vv), we - .035), seam)
            else:
                m.quad("roof_metal", (*W(uu, vv), we - .035), (*W(uu, vv + .08), we - .035),
                       (*W(7.9, vv + .08), wg - .02), (*W(7.9, vv), wg - .02), seam)
            vv += 1.6
        m.quad("flat", (*a0, we - .05), (*W(uu + sgn * .35, -OV), we - .05),
               (*W(uu + sgn * .35, VN2 + OV), we - .05), (*a1, we - .05), _tint(wc, .75))
    # wing gable triangles (south one rises above the hall, north one is free)
    m.tri("brick", [(*W(0, 0), we), (*W(WU, 0), we), (*W(7.9, 0), wg)], None, wc)
    m.tri("brick", [(*W(0, VN2), we), (*W(WU, VN2), we), (*W(7.9, VN2), wg)], None, wc)
    # ridge caps
    m.quad("metal_dark", (*W(US, 9.32), zg + RIDGE_H + .05), (*W(U1 + OV, 9.32), zg + RIDGE_H + .05),
           (*W(U1 + OV, 9.88), zg + RIDGE_H + .05), (*W(US, 9.88), zg + RIDGE_H + .05), ROOF2)
    m.quad("metal_dark", (*W(7.62, -OV), zg + WRIDGE_H + .05), (*W(8.18, -OV), zg + WRIDGE_H + .05),
           (*W(8.18, VN2 + OV), zg + WRIDGE_H + .05), (*W(7.62, VN2 + OV), zg + WRIDGE_H + .05), ROOF2)

    # ------------------------------------------------ walls
    ops = {}
    ops["S"] = [Opening(WU + (U1 - WU) / 6 * (k + .5) - WU - DOOR_W / 2, GV + .05, DOOR_W, DOOR_H, .2)
                for k in range(6)]
    ops["S"] += [Opening(WU + (U1 - WU) / 6 * k - WU - .75, GV + 1.5, 1.5, 2.2, .18) for k in range(1, 6)]
    ops["N"] = [Opening(WU + (U1 - WU) / 4 * (k + .5) - WU - DOOR_W / 2, GV + .05, DOOR_W, DOOR_H, .2)
                for k in range(4)]
    ops["N"] += [Opening(WU + (U1 - WU) / 4 * k - WU - .75, GV + 1.5, 1.5, 2.2, .18) for k in range(1, 4)]
    ops["Ws"] = [Opening(4.5, GV + .05, 3.0, 3.6, .2), Opening(11.6 - .75, GV + 1.5, 1.5, 2.2, .18)]
    ops["W"] = [Opening(5.0 - .75, GV + 1.5, 1.5, 2.2, .18), Opening(10.8 - .75, GV + 1.5, 1.5, 2.2, .18)]
    ops["E"] = [Opening(9.6 - 1.3, GV + .05, 2.6, 3.2, .2), Opening(4.0 - .75, GV + 1.5, 1.5, 2.2, .18)]
    ops["Wst"] = [Opening(12.3 - 1.2, GV + .02, 2.4, 3.3, .2),
                  Opening(6.5 - .75, GV + 1.5, 1.5, 2.2, .18), Opening(18.1 - .75, GV + 1.5, 1.5, 2.2, .18)]
    ops["We"] = [Opening(2.7 - .75, GV + 1.5, 1.5, 2.2, .18)]

    wm = "brick" if lod == 0 else "flat"
    wS = wall((WU, 0), (U1, VN), zg + EAVE_H)
    wN = wall((U1, VN), (WU, VN), zg + EAVE_H)          # CCW ring order: outward normals
    wWs = wall((0, 0), (WU, 0), zg + WEAVE_H)
    wW = wall((WU, VN2), (0, VN2), zg + WEAVE_H)
    wE = wall((U1, 0), (U1, VN), zg + EAVE_H)
    wWst = wall((0, VN2), (0, 0), zg + WEAVE_H)
    wWe = wall((WU, VN), (WU, VN2), zg + WEAVE_H)
    WALL = {"S": wS, "N": wN, "Ws": wWs, "W": wW, "E": wE, "Wst": wWst, "We": wWe}
    for k, w in WALL.items():
        m.wall(wm, w, ops[k] if lod < 2 else [], wc)

    if lod == 1:
        for k, w in WALL.items():
            for o in ops[k]:
                m.panel("door" if o.h > 3 else "glass", w, o.u, o.v, o.w, o.h, .03,
                        DOOR if o.h > 3 else GLASS)
        return

    # ------------------------------------------------ lod 0: all the detail
    def loading_door(w, cu, wd=DOOR_W, h=DOOR_H, arch=True, tint=1.0):
        """Big plank gate with a segmental brick arch; cu = centre along the wall."""
        v0 = GV + .05
        m.block("flat", w, cu - wd / 2 - .1, v0, wd + .2, h + .14, -.06, .0, DARK)   # reveal shadow
        dc, dd = _tint(DOOR, tint), _tint(DOOR_D, tint)
        for s in (-1, 1):
            u0 = cu - wd / 2 if s < 0 else cu + .04
            lw = wd / 2 - .08
            m.block("door", w, u0, v0, lw, h, .0, .06, dc)
            for j in (1, 2, 3):                                   # plank shadow lines
                m.block("door", w, u0 + .08, v0 + h * j / 4, lw - .16, .06, .06, .08, dd)
            m.block("door", w, u0 + lw / 2 - .04, v0 + .2, .08, h - .4, .06, .08, dd)
        m.block("door", w, cu - wd / 2 - .18, v0 + h, wd + .36, .16, .02, .09, dd)   # lintel
        if arch:                                  # shallow segmental brick arch over the gate
            r = 2.9
            _arcband(m, w, cu, v0 + h - 1.75, r - .42, r, math.radians(28), math.radians(152),
                     .02, .09, ARCH, segs=7)

    def boarded(w, cu, v0=GV + 1.5, wd=1.5, h=2.2):
        """Window closed with plywood boards and battens - some bays are sealed off."""
        m.panel("flat", w, cu - wd / 2 + .04, v0 + .04, wd - .08, h - .08, -.03,
                _tint("#8a7a5c", r.uniform(.8, 1.0)))
        for f in (.3, .62):
            m.block("flat", w, cu - wd / 2 + .04, v0 + h * f, wd - .08, .13, -.02, .03,
                    _tint("#6f6046", r.uniform(.85, 1.0)))

    def win(w, cu, v0=GV + 1.5, wd=1.5, h=2.2):
        m.panel("glass", w, cu - wd / 2, v0, wd, h, -.04, GLASS)
        m.block("plaster", w, cu - wd / 2 - .14, v0, .14, h, .02, .09, tr)
        m.block("plaster", w, cu + wd / 2, v0, .14, h, .02, .09, tr)
        m.block("plaster", w, cu - wd / 2 - .22, v0 + h, wd + .44, .18, .02, .1, tr)    # lintel
        m.block("plaster", w, cu - wd / 2 - .22, v0 - .16, wd + .44, .16, .02, .12, tr)  # sill
        m.block("plaster", w, cu - .04, v0, .08, h, .0, .05, tr)                        # mullion
        m.block("plaster", w, cu - wd / 2, v0 + h / 2 - .04, wd, .08, .0, .05, tr)      # transom

    def trim(w, gaps=()):
        """Plinth band (split around the gates) and cornice under the eaves."""
        gs = sorted(gaps)
        u = 0.0
        for g0, g1 in gs + [(w.L, w.L)]:
            if g0 - u > .2:
                m.block("plaster", w, u, 0, g0 - u, GV + .95, .02, .07, PLINTH)
            u = max(u, g1)
        m.block("plaster", w, 0, w.H - .4, w.L, .34, .02, .13, _tint(tr, .9))   # slimmer cornice
        m.block("plaster", w, 0, w.H - .58, w.L, .16, .02, .07, _tint(wc, .96))  # shadow gap

    gap = lambda cu, wd: (cu - wd / 2 - .25, cu + wd / 2 + .25)
    trim(wS, [gap(WU + (U1 - WU) / 6 * (k + .5) - WU, DOOR_W) for k in range(6)])
    trim(wN, [gap(WU + (U1 - WU) / 4 * (k + .5) - WU, DOOR_W) for k in range(4)])
    trim(wWs, [gap(4.5, 3.0)])
    trim(wE, [gap(9.6, 2.6)])
    trim(wWst, [gap(12.3, 2.4)])
    trim(wW)
    trim(wWe)

    # south (track) facade: six loading gates, windows between - all a little different
    gv = [(DOOR_W * r.uniform(.9, 1.0), DOOR_H * r.uniform(.94, 1.05),
           r.uniform(.88, 1.06), r.random() < .78) for k in range(6)]
    for k in range(6):
        wd, h, tn, ar = gv[k]
        loading_door(wS, WU + (U1 - WU) / 6 * (k + .5) - WU, wd=wd, h=h, arch=ar, tint=tn)
    for k in range(1, 6):
        cu = WU + (U1 - WU) / 6 * k - WU
        boarded(wS, cu) if r.random() < .34 else win(wS, cu)
    # north facade: four gates, windows between
    gv = [(DOOR_W * r.uniform(.9, 1.0), DOOR_H * r.uniform(.94, 1.05),
           r.uniform(.88, 1.06), r.random() < .78) for k in range(4)]
    for k in range(4):
        wd, h, tn, ar = gv[k]
        loading_door(wN, WU + (U1 - WU) / 4 * (k + .5) - WU, wd=wd, h=h, arch=ar, tint=tn)
    for k in range(1, 4):
        cu = WU + (U1 - WU) / 4 * k - WU
        boarded(wN, cu) if r.random() < .34 else win(wN, cu)
    # wing south facade: small gate + window
    m.block("flat", wWs, 4.4, GV + .05, 3.2, 3.7, -.06, .0, DARK)
    m.block("door", wWs, 4.5, GV + .05, 3.0, 3.6, .0, .06, DOOR)
    m.block("door", wWs, 5.96, GV + .25, .08, 3.2, .06, .08, DOOR_D)
    for j in (1, 2):
        m.block("door", wWs, 4.58, GV + 3.6 * j / 3, 2.84, .06, .06, .08, DOOR_D)
    m.block("plaster", wWs, 4.28, GV + 3.65, 3.44, .2, .02, .1, TRIM)
    win(wWs, 11.6)
    # wing north facade and east wall
    for cu in (5.0, 10.8):
        win(wW, cu)
    win(wWe, 2.7)
    # east gable: big gate + window
    m.block("flat", wE, 9.6 - 1.42, GV + .05, 2.84, 3.32, -.06, .0, DARK)
    m.block("door", wE, 9.6 - 1.3, GV + .05, 2.6, 3.2, .0, .06, DOOR)
    m.block("door", wE, 9.56, GV + .25, .08, 3.0, .06, .08, DOOR_D)
    m.block("plaster", wE, 9.6 - 1.56, GV + 3.3, 3.12, .2, .02, .1, TRIM)
    win(wE, 4.0)
    # louvre vents high in the gable ends
    for (w, cu, v0) in ((wE, 9.6, GV + 6.9), (wWst, 12.3, GV + 6.75)):
        m.block("metal_dark", w, cu - .68, v0, 1.36, .82, .02, .06, DARK)
        for k in range(4):
            m.block("metal", w, cu - .6, v0 + .1 + .19 * k, 1.2, .07, .06, .085, _tint(wc, 1.25))
    # brick pilasters framing the blank east gable wall
    for pu in (.18, wE.L - .78):
        m.block("brick", wE, pu, 0, .6, GV + EAVE_H - .12, .02, .1, _tint(wc, 1.1))
        m.block("brick", wE, pu - .09, GV + EAVE_H - .5, .78, .3, .02, .13, _tint(wc, 1.05))
    # two wall lamps flanking the west entrance
    for pu in (12.3 - 2.3, 12.3 + 2.3):
        m.block("metal_dark", wWst, pu - .05, GV + 3.1, .1, .55, .02, .18, DARK)
        m.block("metal_dark", wWst, pu - .14, GV + 2.85, .28, .26, .18, .42, DARK)
    # downpipes on the north and wing facades too (not just the track side)
    for cu in (3.5, wN.L / 2, wN.L - 3.5):
        m.tube("metal_dark", [wN.at(cu, GV + 6.2, .1), wN.at(cu, GV + .15, .1)], .08, 6, _tint(wc, .7))
    # patchy brick: sun-bleached and replaced-brick patches on the long facades
    for w in (wS, wN):
        for k in range(9):
            pw = r.uniform(1.8, 4.6); ph = r.uniform(.9, 1.8)
            pu = r.uniform(.4, max(.5, w.L - pw - .4))
            pv = r.uniform(GV + 1.05, max(GV + 1.1, GV + 3.1 - ph))
            m.panel("brick", w, pu, pv, pw, ph, .012, _tint(wc, r.uniform(.8, 1.08)))

    # ------------------------------------------------ west facade: entrance + name board
    m.block("plaster", wWst, 12.3 - 1.4, GV + .02, .18, 3.5, .02, .1, tr)
    m.block("plaster", wWst, 12.3 + 1.22, GV + .02, .18, 3.5, .02, .1, tr)
    m.block("plaster", wWst, 12.3 - 1.56, GV + 3.52, 3.12, .22, .02, .12, tr)
    m.block("door", wWst, 12.3 - 1.18, GV + .04, 1.14, 3.3, .0, .06, TRIM)
    m.block("door", wWst, 12.3 + .04, GV + .04, 1.14, 3.3, .0, .06, TRIM)
    for s in (-1, 1):
        m.block("glass", wWst, 12.3 + s * .6 - .37, GV + 2.15, .74, .95, .06, .09, GLASS)
    # canopy over the entrance, on two brackets
    m.prism("metal_dark", [W(-1.0, 10.7), W(.05, 10.7), W(.05, 13.9), W(-1.0, 13.9)],
            zg + 3.6, zg + 3.72, color=ROOF2, top_mat="metal_dark", top_color=ROOF2)
    m.tube("metal_dark", [[*W(-.95, 11.2), zg + 3.6], [*W(-.05, 11.2), zg + 2.9]], .035, 5)
    m.tube("metal_dark", [[*W(-.95, 13.4), zg + 3.6], [*W(-.05, 13.4), zg + 2.9]], .035, 5)
    # concrete landing in front of the door
    m.prism("concrete", [W(-1.3, 10.3), W(.1, 10.3), W(.1, 14.3), W(-1.3, 14.3)],
            z0, zg + .1, color=CONC, top_mat="concrete", top_color=_tint(CONC, 1.06))
    # name board: "ТОВАРНА ГАРА / ЗАХАРНА ФАБРИКА"
    bw = 11.0
    m.block("flat", wWst, 12.3 - bw / 2, GV + 4.5, bw, 1.95, .04, .14, BOARD)
    t2, h2 = "ЗАХАРНА ФАБРИКА", .72
    t1, h1 = "ТОВАРНА ГАРА", .42
    sign_text(m, wWst, 12.3 - sign_width(t2, h2) / 2, GV + 4.72, h2, t2, INK, n=.16)
    sign_text(m, wWst, 12.3 - sign_width(t1, h1) / 2, GV + 5.74, h1, t1, INK, n=.16)

    # ------------------------------------------------ loading apron along the track side
    m.prism("concrete", [W(WU, -.9), W(U1 + .3, -.9), W(U1 + .3, .02), W(WU, .02)],
            z0, zg + .12, color=CONC, top_mat="concrete", top_color=_tint(CONC, 1.05))

    # ------------------------------------------------ roof lights on the track slope
    def slope_z(vv):
        return EAVE_H + (RIDGE_H - EAVE_H) * (vv + OV) / (9.6 + OV)
    for cu in (28.0, 46.0, 64.0, 82.0):
        v0, v1, hw = 3.0, 6.6, 1.6
        za, zb = zg + slope_z(v0) + .06, zg + slope_z(v1) + .06
        m.quad("metal_dark", (*W(cu - hw, v0), za), (*W(cu + hw, v0), za),
               (*W(cu + hw, v1), zb), (*W(cu - hw, v1), zb), DARK)
        m.quad("glass", (*W(cu - hw + .24, v0 + .26), za + .03), (*W(cu + hw - .24, v0 + .26), za + .03),
               (*W(cu + hw - .24, v1 - .2), zb + .03), (*W(cu - hw + .24, v1 - .2), zb + .03), GLASS)
        m.quad("metal_dark", (*W(cu - .06, v0 + .26), za + .05), (*W(cu + .06, v0 + .26), za + .05),
               (*W(cu + .06, v1 - .2), zb + .05), (*W(cu - .06, v1 - .2), zb + .05), _tint(rc, 1.15))

    # downpipes on the track facade
    for cu in (3.5, wS.L / 2, wS.L - 3.5):
        m.tube("metal_dark", [wS.at(cu, GV + 6.2, .1), wS.at(cu, GV + .15, .1)], .07, 6, _tint(wc, .7))

    # rain grime: faint streaks under the cornice, dust band at the base
    for w in (wS, wN, wWst, wE, wWs):
        for k in range(r.randint(1, 3)):
            pw = r.uniform(.08, .18); hgt = r.uniform(.6, min(1.6, w.H * .25))
            pu = r.uniform(.3, max(.4, w.L - .3 - pw))
            m.panel("brick", w, pu, w.H - hgt - .8, pw, hgt, .02, _tint(wc, r.uniform(.82, .94)))
        m.panel("brick", w, 0, 0, w.L, .32, .025, _tint(wc, 1.12))