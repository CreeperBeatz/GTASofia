"""Централни хали (The Central Hall, marketplace, бул. Княгиня Мария Луиза 25, 1909).

A one-storey market hall in the Neo-Renaissance manner: a long cream "limestone"
box (65 x 53 m) under a shallow red hipped roof (12 deg) with two glazed ridge
lanterns. The east facade (bul. Maria Louiza) carries the monumental central
avant-corps: three tall round-arched windows, a deeply recessed portal with
granite steps, a curved gable with dentils and a carved shield relief, and on
top a clock stage, open bell-cot and small dome. The wings have tall
round-arched windows separated by piers banded in cream and dark red; panels
under the windows, a row of medallions under the cornice, segmental pediments
on the corner and mid-bay pilasters. Rusticated base, granite string course.

Params: wall_color, roof_color."""
import math
import numpy as np
from ks import Opening
from arch.utility import _ccw, walls, _tint

STONE = "#ddd3ba"        # cream limestone, sun-faded
STONE_D = "#c9bd9f"      # darker cream (bands, returns)
RED = "#7b4136"          # dark red brick courses
PALE = "#d3c9b0"         # pale course between the red ones
ROOF = "#87422e"
GLASS = "#4a545c"        # market-hall glass, a touch lighter than soot
FRAME = "#31363a"
GRANITE = "#a49c8d"
DOORC = "#3a463e"        # dark green door leaves
DOME = "#59645d"
WHITE = "#e9e6da"

# ---- the building in metres, all heights above ground (zg) ----
EAVE = 11.15             # top of the wall / cornice band
BASE_H = 1.45            # rusticated base
SILL = 2.55              # wing window sill above ground
SPRING = 8.55            # wing arch springing above ground (radius 1.3 -> top 9.85)
CWD = 13.6               # central avant-corps width
PROJ = 0.9               # how far it sticks out of the facade
GAPE = 17.8              # top of the curved gable
PITCH = 12.0             # roof pitch, degrees
CLK = (17.0, 20.0)       # clock stage bottom/top
BELL_T = 22.55           # top of the bell-cot columns
DOME_TOP = 24.35
SPIRE_TOP = 25.6

# stroke lettering (cap-height units), only the letters of "ЦЕНТРАЛНИ ХАЛИ"
GLYPHS = {
    "Ц": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, 0)),
          ((.59, .0), (.74, -.22))],
    "Е": [((0, 0), (.55, 0)), ((0, .93), (.55, .93)), ((0, 0), (0, .93)), ((0, .45), (.50, .45))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "Т": [((0, .93), (.59, .93)), ((.295, 0), (.295, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Л": [((0, 0), (.08, .93)), ((.08, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Х": [((0, .93), (.59, 0)), ((0, 0), (.59, .93))],
}


def _tw(s, h):
    return sum((.38 if c == " " else .72) * h for c in s[:-1]) + .62 * h


def _area2(pts):
    """Signed area of a flat polygon given as (u, v) pairs; >0 = CCW."""
    s = 0.0
    for (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1]):
        s += u0 * v1 - u1 * v0
    return s / 2


def _q2(m, mat, w, pts, n, color):
    """Quad on a wall plane at depth n, winding fixed to face outwards."""
    if _area2(pts) < 0:
        pts = pts[::-1]
    m.quad(mat, w.at(pts[0][0], pts[0][1], n), w.at(pts[1][0], pts[1][1], n),
           w.at(pts[2][0], pts[2][1], n), w.at(pts[3][0], pts[3][1], n), color)


def _fan2(m, mat, w, pts, n, color):
    """Flat fan over a polygon on a wall plane, winding fixed to face outwards."""
    if _area2(pts) < 0:
        pts = pts[::-1]
    c0 = pts[0]
    for a, b in zip(pts[1:-1], pts[2:]):
        m.tri(mat, [w.at(c0[0], c0[1], n), w.at(a[0], a[1], n), w.at(b[0], b[1], n)], None, color)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def name_sign(m, w, uc, v, text, n=.06):
    """Dark bronze plate with cream stroke lettering."""
    h = .34
    tw = _tw(text, h)
    m.block("metal_dark", w, uc - tw / 2 - .30, v - .13, tw + .60, .60, .01, n, "#4a4038")
    x = uc - tw / 2
    for ch in text:
        if ch == " ":
            x += .38 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .11 * h, n + .015, "#d9d2ba")
        x += .72 * h


def archwin(m, w, uc, vg, wd, hs, lod, glass=GLASS, band=True):
    """Round-arched window in an opening already cut to the springing (rect wd x hs).
    vg = sill v in the wall frame. Glass recessed, dark grid, half-round fan, stone archivolt."""
    u0 = uc - wd / 2
    m.panel("glass", w, u0, vg, wd, hs, -.14, glass)
    if lod >= 1:
        return
    # dark frame strips at the opening edge give the glass real depth
    fw = .10
    m.block("plastic", w, u0, vg, wd, fw, -.03, .03, FRAME)
    m.block("plastic", w, u0, vg + hs - fw, wd, fw, -.03, .03, FRAME)
    m.block("plastic", w, u0, vg + fw, fw, hs - 2 * fw, -.03, .03, FRAME)
    m.block("plastic", w, u0 + wd - fw, vg + fw, fw, hs - 2 * fw, -.03, .03, FRAME)
    for k in (1, 2):
        m.block("metal_dark", w, u0 + wd * k / 3 - .025, vg, .05, hs, -.16, -.12, FRAME)
    m.block("metal_dark", w, u0, vg + hs * .52, wd, .05, -.16, -.12, FRAME)
    m.block("metal_dark", w, u0, vg, wd, .05, -.16, -.12, FRAME)
    # fan of glass over the springing
    vs, rr = vg + hs, wd / 2
    pts = [(uc, vs)] + [(uc + rr * math.cos(t), vs + rr * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    _fan2(m, "glass", w, pts, -.14, glass)
    if not band:
        return
    # stone archivolt: front strip + inner reveal + keystone
    r1 = rr + .42
    arc = [(uc + rr * math.cos(t), vs + rr * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    arc1 = [(uc + (r1) * math.cos(t), vs + (r1) * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    for a, b, a1, b1 in zip(arc[:-1], arc[1:], arc1[:-1], arc1[1:]):
        _q2(m, "plastic", w, [a, b, b1, a1], .13, STONE_D)
        _q2(m, "plastic", w, [a, a1, b1, b], .0, _tint(STONE_D, .92))
    m.block("plastic", w, uc - .15, vs + rr - .04, .30, .46, .02, .17, STONE_D)
    # sill
    m.block("plastic", w, u0 - .12, vg - .13, wd + .24, .13, .0, .10, STONE_D)


def hall_door(m, w, uc, vg, lod):
    """Main portal: deep recess, granite jambs, dark green leaves with fanlight, steps."""
    dw, dh = 2.5, 3.2
    v0 = vg + .40
    u0 = uc - dw / 2
    if lod == 0:
        # granite jambs and head lining the recess (recess depth PROJ)
        m.block("plastic", w, u0 - .30, vg, .30, dh + .8, -PROJ + .03, .02, GRANITE)
        m.block("plastic", w, u0 + dw, vg, .30, dh + .8, -PROJ + .03, .02, GRANITE)
        m.block("plastic", w, u0 - .30, vg + dh + .4, dw + .60, .40, -PROJ + .03, .02, GRANITE)
    m.panel("door", w, u0, v0, dw, dh, -PROJ + .05, DOORC)
    if lod == 0:
        m.panel("glass", w, u0 + .10, v0 + dh - .62, dw - .20, .50, -PROJ + .07, "#54626b")
        m.block("door", w, uc - .03, v0, .06, dh - .6, -PROJ + .06, -PROJ + .08, _tint(DOORC, .8))
        for k in (1, 2):
            m.block("door", w, u0 + dw * k / 3 - .02, v0, .04, dh - .6, -PROJ + .06, -PROJ + .08, _tint(DOORC, .8))
        # granite steps down from the portal threshold to the pavement
        for k in range(3):
            n0 = .02 + .36 * k
            zt = w.z0 + vg + .40 - .14 * k
            m.box("plastic", tuple(np.array(w.at(uc, 0, n0 + .18))[:2]) + (zt - .09,),
                  (dw + .6 + .35 * k, .36, .18), w.angle, GRANITE, bottom=False)


def _disc(m, w, uc, v, rr, n, color):
    pts = [(uc, v)] + [(uc + rr * math.cos(t), v + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)]
    _fan2(m, "plastic", w, pts, n, color)


def _banded_pier(m, w, uc, pw, v0, v1):
    """Cream pier with three thin red courses at floor levels - the real piers
    are mostly cream with narrow red string courses, not a barcode."""
    m.block("plastic", w, uc - pw / 2, v0, pw, v1 - v0, .0, .05, _tint(PALE, .98))
    h = v1 - v0
    for f in (.16, .50, .84):
        m.block("plastic", w, uc - pw / 2 - .06, v0 + h * f - .15, pw + .12, .30, .0, .08, RED)


def _pediment(m, w, uc, v0, pw, rise, color):
    """Segmental (semi-ellipse) pediment relief with medallion and ball finial."""
    pts = [(uc, v0)] + [(uc - pw / 2 * math.cos(t), v0 + rise * math.sin(t))
                        for t in np.linspace(0, math.pi, 9)]
    _fan2(m, "plaster", w, pts, .07, color)
    _disc(m, w, uc, v0 + rise * .42, min(.30, rise * .30), .10, STONE_D)
    if pw > 2.0:
        ctr = w.at(uc, 0, .12)
        zt = w.z0 + v0 + rise
        m.tube("plastic", [(ctr[0], ctr[1], zt), (ctr[0], ctr[1], zt + .30)], .05, 6, STONE_D)
        m.revolve("plastic", [(.02, 0), (.16, .08), (.19, .18), (.14, .28), (.02, .33)],
                  (ctr[0], ctr[1], zt + .24), 8, STONE_D)


def _service_door(m, w, uc, vg, lod):
    """Modest side door: dark leaf, thin flush stone edging (no freestanding frame)."""
    dw, dh = 1.9, 2.6
    u0 = uc - dw / 2
    m.panel("door", w, u0, vg, dw, dh, -.04, "#3f4a44")
    if lod == 0:
        m.block("plastic", w, u0 - .18, vg, .18, dh + .22, .0, .05, _tint(GRANITE, .92))
        m.block("plastic", w, u0 + dw, vg, .18, dh + .22, .0, .05, _tint(GRANITE, .92))
        m.block("plastic", w, u0 - .18, vg + dh, dw + .36, .22, .0, .06, _tint(GRANITE, .92))


def Wall2(p, q, z0, z1):
    from ks import Wall
    return Wall(np.asarray(p)[:2], np.asarray(q)[:2], z0, z1)


def _gable_curve(cu, hw, v0, rise, N, pw=.72):
    """Curved-gable silhouette: steep at the sides, flattened at the top.
    Returned left-to-right (interior below)."""
    return [(cu - hw * math.cos(t), v0 + rise * math.sin(t) ** pw) for t in np.linspace(math.pi, 0, N + 1)]


def _gable(m, g, CWD, rise, zg, lod):
    """Curved gable above the avant-corps. g: Wall2 in the avant-corps plane,
    v=0 at its base (= eave). Solid: front fill + side cheeks 0..PROJ deep."""
    N = 24 if lod == 0 else 10
    cu = CWD / 2
    pts = _gable_curve(cu, CWD / 2, .02, rise, N)
    # front fill (flat face at n = PROJ)
    poly = [(0, 0)] + [(0, pts[0][1])] + pts + [(CWD, pts[-1][1]), (CWD, 0)]
    _fan2(m, "plaster", g, poly[::-1], PROJ, STONE)
    if lod == 0:
        # side cheeks from the facade plane (n=.02) to the front face (skip the bottom edge)
        for a, b in zip(poly[:-2], poly[1:-1]):
            m.quad("plaster", g.at(a[0], a[1], .02), g.at(a[0], a[1], PROJ),
                   g.at(b[0], b[1], PROJ), g.at(b[0], b[1], .02), _tint(STONE, .95))
        # curved cornice band + dentils along the arc
        cen = (cu, .02)
        for a, b in zip(pts[:-1], pts[1:]):
            oa = ((a[0] - cen[0]) * 1.06 + cen[0], (a[1] - cen[1]) * 1.0 + .42)
            ob = ((b[0] - cen[0]) * 1.06 + cen[0], (b[1] - cen[1]) * 1.0 + .42)
            _q2(m, "plastic", g, [a, b, ob, oa], PROJ + .02, STONE_D)
        for k in range(2, N, 2):
            u, v = pts[k]
            uu = cu + (u - cu) * 1.02
            m.block("plastic", g, uu - .14, v + .06, .28, .32, PROJ + .01, PROJ + .15, _tint(STONE_D, 1.02))
        # keystone at the apex
        m.block("plastic", g, cu - .17, rise - .30, .34, .55, PROJ + .01, PROJ + .16, STONE_D)
        # shield relief in the middle of the gable
        cz = rise * .42
        el = [(cu, cz)] + [(cu + 1.35 * math.cos(t), cz + 1.7 * math.sin(t))
                           for t in np.linspace(0, 2 * math.pi, 13)]
        _fan2(m, "plaster", g, el, PROJ + .03, _tint(STONE, 1.05))
        sh = [(cu - .5, cz + .75), (cu + .5, cz + .75), (cu + .5, cz - .15),
              (cu, cz - .75), (cu - .5, cz - .15)]
        _fan2(m, "plastic", g, sh, PROJ + .08, _tint(STONE_D, 1.06))
        m.block("plastic", g, cu - .34, cz + .75, .68, .20, PROJ + .03, PROJ + .12, _tint(STONE_D, .95))


def _tower(m, wE, c, zg, lod):
    """Slender clock lantern rising from the gable: small clock stage, open
    bell-cot and small dome - the real cupola is narrow, not a water tower."""
    ctr = wE.at(c, 0, PROJ / 2)
    ang = wE.angle
    HW = 1.15                                            # half-width of the clock stage
    # clock stage
    for k in range(4):
        a0 = k * math.pi / 2
        p = (ctr[0] + HW * math.cos(a0 + math.pi / 4), ctr[1] + HW * math.sin(a0 + math.pi / 4))
        q = (ctr[0] + HW * math.cos(a0 + 3 * math.pi / 4), ctr[1] + HW * math.sin(a0 + 3 * math.pi / 4))
        cw = Wall2(p, q, zg + CLK[0], zg + CLK[1])
        m.wall("plastic", cw, [], STONE)
        if lod == 0:
            _clock(m, cw, zg + (CLK[0] + CLK[1]) / 2 + .1)
    m.box("plastic", (ctr[0], ctr[1], zg + CLK[1] + .11), (HW * 2 + .5, HW * 2 + .5, .22), ang, STONE_D)
    if lod == 0:
        # open bell-cot: four corner columns, architrave, bell
        cb = HW - .28
        for k in range(4):
            a0 = k * math.pi / 2 + math.pi / 4
            p = (ctr[0] + cb * math.cos(a0), ctr[1] + cb * math.sin(a0))
            m.tube("plastic", [(p[0], p[1], zg + CLK[1] + .22), (p[0], p[1], zg + BELL_T)], .085, 8, STONE)
        m.box("plastic", (ctr[0], ctr[1], zg + BELL_T + .17), (HW * 2 + .3, HW * 2 + .3, .34), ang, STONE_D)
        m.revolve("metal_dark", [(.30, 0), (.26, .09), (.15, .36), (.05, .48)],
                  (ctr[0], ctr[1], zg + CLK[1] + .95), 8, "#6a5a3a")
        m.tube("metal_dark", [(ctr[0], ctr[1], zg + CLK[1] + 1.4), (ctr[0], ctr[1], zg + BELL_T + .05)], .028, 5, "#4a4a48")
    # dome and spire
    m.box("plastic", (ctr[0], ctr[1], zg + BELL_T + .40), (HW * 2 - .1, HW * 2 - .1, .12), ang, STONE_D)
    m.revolve("roof_metal", [(0.92, 0), (0.88, .16), (.66, .55), (.36, .86), (.12, 1.02), (.02, 1.08)],
              (ctr[0], ctr[1], zg + BELL_T + .46), 14, DOME)
    m.tube("metal_dark", [(ctr[0], ctr[1], zg + BELL_T + 1.45), (ctr[0], ctr[1], zg + SPIRE_TOP - .3)], .035, 6, "#3f4542")
    m.revolve("metal_dark", [(.001, 0), (.09, .04), (.11, .11), (.07, .17), (.001, .20)],
              (ctr[0], ctr[1], zg + SPIRE_TOP - .52), 8, "#4a504c")


def _tower_simple(m, wE, c, zg):
    ctr = wE.at(c, 0, PROJ / 2)
    m.box("flat", (ctr[0], ctr[1], zg + (CLK[0] + BELL_T + .5) / 2),
          (2.4, 2.4, BELL_T + .5 - CLK[0]), wE.angle, STONE)
    m.revolve("flat", [(1.0, 0), (.70, .6), (.18, 1.0), (.02, 1.08)],
              (ctr[0], ctr[1], zg + BELL_T + .45), 10, DOME)
    m.tube("flat", [(ctr[0], ctr[1], zg + BELL_T + 1.45), (ctr[0], ctr[1], zg + SPIRE_TOP - .3)], .04, 5, "#3f4542")


def _clock(m, w, v):
    rr = .82
    pts = [(w.L / 2, v)] + [(w.L / 2 + rr * math.cos(t), v + rr * math.sin(t))
                            for t in np.linspace(0, 2 * math.pi, 17)]
    _fan2(m, "concrete", w, pts, .04, WHITE)
    for a, b2 in zip(pts[1:-1], pts[2:]):
        aa = (w.L / 2 + (a[0] - w.L / 2) * 1.16, v + (a[1] - v) * 1.16)
        bb = (w.L / 2 + (b2[0] - w.L / 2) * 1.16, v + (b2[1] - v) * 1.16)
        _q2(m, "metal_dark", w, [a, aa, bb, b2], .05, "#2c3034")
    # hands
    for ang, ln in ((math.pi / 3, .55), (math.pi * 1.6, .38)):
        p2 = (w.L / 2 + ln * math.cos(ang), v + ln * math.sin(ang))
        _q2(m, "metal_dark", w, [(w.L / 2 - .03, v), (w.L / 2 + .03, v),
                                 (p2[0] + .02, p2[1]), (p2[0] - .02, p2[1])], .06, "#23272b")


def _hiproof(m, ring, zg, rc, lod):
    """Shallow hipped roof, ridge along the long axis. Returns ridge z."""
    R = np.array(_ccw(ring), float)
    R0 = R[0]
    d = R[1] - R[0]
    L = float(np.hypot(*d))
    d = d / L
    n_in = np.array([-d[1], d[0]])                       # towards the interior
    W = float(np.dot(R[3] - R[0], n_in))
    ov = .45
    rise = math.tan(math.radians(PITCH)) * W / 2
    zE = zg + EAVE
    zr = zE + rise

    def P(u, v, z=zE):
        return (R0[0] + d[0] * u + n_in[0] * v, R0[1] + d[1] * u + n_in[1] * v, z)

    A, B = P(-ov, -ov), P(L + ov, -ov)
    C, D = P(L + ov, W + ov), P(-ov, W + ov)
    Ra = P(.30 * L, W / 2, zr)
    Rb = P(.70 * L, W / 2, zr)
    m.quad("roof_tile", A, B, Rb, Ra, rc)
    m.quad("roof_tile", C, D, Ra, Rb, _tint(rc, 1.04))
    m.tri("roof_tile", [D, A, Ra], None, _tint(rc, .95))
    m.tri("roof_tile", [B, C, Rb], None, _tint(rc, .90))
    m.tube("roof_tile", [Ra, Rb], .10, 6, _tint(rc, .82))
    return zr


def _lanterns(m, ring, zg, zr, lod, rc):
    """Two glazed ridge lanterns: stone curb, corner posts, glass all round and
    a low hipped cap in the roof's own colour (as in the real photos)."""
    R = np.array(ring, float)
    ctr = R.mean(0)
    d0 = R[1] - R[0]
    d0 = d0 / np.hypot(*d0)
    n0 = np.array([-d0[1], d0[0]])
    ang = math.degrees(math.atan2(d0[1], d0[0]))
    LL, HW = 3.0, 1.35
    zb = zr - .06
    zt, zc = zb + 1.06, zb + 1.50          # glass top / cap ridge
    capc = _tint(rc, .92)
    for s_ in (-1, 1):
        p = ctr + d0 * s_ * 8.5
        m.box("plastic", (p[0], p[1], zb + .11), (LL * 2 + .3, HW * 2 + .3, .22), ang, STONE_D)
        if lod == 0:
            for su in (-1, 1):
                for sv in (-1, 1):
                    q = p + d0 * su * LL + n0 * sv * HW
                    m.tube("metal_dark", [(q[0], q[1], zb + .2), (q[0], q[1], zt)], .045, 5, FRAME)
            # corner blocks between the posts
            for su in (-1, 1):
                q = p + d0 * su * (LL - .18)
                m.box("plastic", (q[0], q[1], zb + .62), (.36, HW * 2 + .02, .84), ang, STONE)
        # glass: two long sides and two ends
        g = "#4b565e"
        for sv in (-1, 1):
            na = n0 * sv * HW
            a, bb = p - d0 * (LL - .36) + na, p + d0 * (LL - .36) + na
            if sv > 0:
                m.quad("glass", (*bb, zb + .22), (*a, zb + .22), (*a, zt), (*bb, zt), g)
            else:
                m.quad("glass", (*a, zb + .22), (*bb, zb + .22), (*bb, zt), (*a, zt), g)
        for su in (-1, 1):
            da = d0 * su * LL
            a, bb = p - n0 * (HW - .36) + da, p + n0 * (HW - .36) + da
            m.quad("glass", (*a, zb + .22), (*bb, zb + .22), (*bb, zt), (*a, zt), g)
        # low hipped cap in tile red: two slopes + two end triangles
        for sv in (-1, 1):
            e = n0 * sv * (HW + .18)
            e1, e2 = p - d0 * (LL + .18) + e, p + d0 * (LL + .18) + e
            r1, r2 = p - d0 * (LL + .18), p + d0 * (LL + .18)
            if sv > 0:
                m.quad("roof_tile", (*e2, zt), (*e1, zt), (*r1, zc), (*r2, zc), capc)
            else:
                m.quad("roof_tile", (*e1, zt), (*e2, zt), (*r2, zc), (*r1, zc), capc)
        for su in (-1, 1):
            e = d0 * su * (LL + .18)
            a, bb = p - n0 * (HW + .18) + e, p + n0 * (HW + .18) + e
            m.tri("roof_tile", [(*a, zt), (*bb, zt), (p[0] + e[0], p[1] + e[1], zc)], None, _tint(rc, .88))


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    vg = zg - z0                          # ground line in wall-v coords
    wc = P.get("wall_color") or STONE
    rc = P.get("roof_color") or ROOF
    z_eave = zg + EAVE
    ws = walls(ring, holes, z0, z_eave)
    ent = {}
    for e in b.get("entrances") or []:
        ent.setdefault(e.get("edge"), []).append(e)

    wE = next(w for _e, w in ws if np.allclose(w.p, ring[1], atol=1e-6))
    cE = wE.L / 2

    if lod == 2:
        # massing only: box + curved gable + tower, flat colours
        m.prism("flat", ring, z0, z_eave, [], color=wc, top_mat="flat", top_color=rc)
        g = Wall2(wE.at(cE - CWD / 2, 0, PROJ), wE.at(cE + CWD / 2, 0, PROJ), z_eave, zg + GAPE + .3)
        rise = GAPE - EAVE
        pts = _gable_curve(CWD / 2, CWD / 2, .02, rise, 8)
        poly = [(0, 0)] + [(0, pts[0][1])] + pts + [(CWD, pts[-1][1]), (CWD, 0)]
        _fan2(m, "flat", g, poly[::-1], 0, wc)
        ctr = wE.at(cE, 0, PROJ / 2)
        m.box("flat", (ctr[0], ctr[1], zg + (CLK[0] + BELL_T + .5) / 2),
              (2.4, 2.4, BELL_T + .5 - CLK[0]), wE.angle, wc)
        m.revolve("flat", [(1.05, 0), (.72, .62), (.20, 1.02), (.02, 1.10)],
                  (ctr[0], ctr[1], zg + BELL_T + .45), 10, DOME)
        return

    # ---------------- the four outer walls ----------------
    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            continue
        isE = np.allclose(w.p, ring[1], atol=1e-6)
        ops, extra = [], []
        if isE:
            # wings: 3 arch windows each (the central bays belong to the avant-corps)
            wing = (w.L / 2 - CWD / 2) / 3
            for side in (-1, 1):
                for k in range(3):
                    uc = cE + side * (CWD / 2 + wing * (k + .5))
                    ops.append(Opening(uc - 1.3, vg + SILL, 2.6, SPRING - SILL))
        else:
            n = 9 if w.L > 60 else 5
            pitch = w.L / n
            for k in range(n):
                uc = pitch * (k + .5)
                near = [e2 for e2 in ent.get(i, []) if abs(uc - e2["at"]) < 2.6]
                if near:
                    if near[0].get("kind") in ("emergency", "yes"):
                        ops.append(Opening(pitch * (k + .5) - .95, vg, 1.9, 2.6))   # service door
                    continue
                ops.append(Opening(uc - 1.3, vg + SILL, 2.6, SPRING - SILL))
        m.wall("plaster", w, ops, wc)
        for o in ops:
            if o.h > 3:
                archwin(m, w, o.u + o.w / 2, o.v, o.w, o.h, lod)
            else:
                _service_door(m, w, o.u + o.w / 2, vg, lod)
        if lod == 0:
            # base + string course + cornice with medallion row
            m.block("plastic", w, 0, 0, w.L, vg + BASE_H, .0, .06, GRANITE)
            m.block("plastic", w, 0, vg + BASE_H, w.L, .16, .0, .09, STONE_D)
            m.block("concrete", w, 0, w.H - .42, w.L, .42, .0, .30, _tint(wc, .97))
            ndisc = max(2, int(w.L / 1.35))
            for k in range(ndisc):
                _disc(m, w, (k + .5) * w.L / ndisc, w.H - .62, .15, .07, STONE_D)
            # panels under the windows, banded piers between them
            bays = sorted(o.u + o.w / 2 for o in ops if o.h > 3)
            doors = [o.u + o.w / 2 for o in ops if o.h <= 3]
            for uc in bays:
                m.block("plaster", w, uc - 1.45, vg + BASE_H + .28, 2.9, SILL - BASE_H - .55, .0, .05, _tint(wc, .96))
            for a, bb in zip(bays[:-1], bays[1:]):
                mid = (a + bb) / 2
                gap = bb - a - 2.6
                if gap > 3.0 and not any(abs(mid - dc) < 2.4 for dc in doors) \
                        and not (isE and abs(mid - w.L / 2) < CWD / 2 + 1.2):
                    _banded_pier(m, w, mid, 1.7, vg + BASE_H + .3, w.H - .62)
            # corner quions + pediments
            for uc in (1.7, w.L - 1.7):
                m.block("plaster", w, uc - .55, vg + BASE_H + .18, 1.1, w.H - vg - BASE_H - .8, .0, .08, _tint(wc, .97))
                _pediment(m, w, uc, w.H - .40, 2.2, 1.30, _tint(wc, 1.0))
            if w.L > 60:
                for uc in (w.L * .27, w.L * .73):
                    _pediment(m, w, uc, w.H - .40, 2.4, 1.40, _tint(wc, 1.0))

    # ---------------- east facade: avant-corps, gable, tower ----------------
    aw = Wall2(wE.at(cE - CWD / 2, 0, PROJ), wE.at(cE + CWD / 2, 0, PROJ), z0, z_eave)
    ops = [Opening(CWD / 2 - 2.5 / 2 - .02, vg + .38, 2.5 + .04, 3.62)]          # main portal recess
    for uc, wd, sl, sp in ((cE - CWD / 2 + 4.2, 1.8, 4.3, 8.3), (cE, 3.0, 4.9, 9.1), (cE + CWD / 2 - 4.2, 1.8, 4.3, 8.3)):
        uu = uc - (cE - CWD / 2)
        ops.append(Opening(uu - wd / 2, vg + sl, wd, sp - sl))
    m.wall("plaster", aw, ops, wc)
    for o in ops[1:]:
        archwin(m, aw, o.u + o.w / 2, o.v, o.w, o.h, lod)
    if lod == 0:
        # base, cornice, pilaster edges (base split around the portal)
        dw, duc = 2.5, CWD / 2
        u0p, u1p = duc - dw / 2 - .34, duc + dw / 2 + .34
        for a0, a1, hh in ((0, u0p, vg + BASE_H), (u0p, u1p, vg + .40), (u1p, CWD, vg + BASE_H)):
            if a1 - a0 > .05:
                m.block("plastic", aw, a0, 0, a1 - a0, hh, .0, .06, GRANITE)
                m.block("plastic", aw, a0, hh, a1 - a0, .16, .0, .09, STONE_D)
        m.block("concrete", aw, 0, aw.H - .42, CWD, .42, .0, .30, _tint(wc, .97))
        for ue in (0, CWD - .55):
            m.block("plaster", aw, ue, vg + BASE_H + .18, .55, aw.H - vg - BASE_H - .78, .0, .10, _tint(wc, .95))
        ndisc = int(CWD / 1.1)
        for k in range(ndisc):
            _disc(m, aw, (k + .5) * CWD / ndisc, aw.H - .62, .14, .07, STONE_D)
        hall_door(m, aw, duc, vg, lod)
        name_sign(m, aw, duc, vg + 4.15, "ЦЕНТРАЛНИ ХАЛИ", n=.05)
        # small urns flanking the gable base
        for ue in (.45, CWD - .45):
            m.block("plastic", aw, ue - .22, aw.H, .44, .5, .0, .30, STONE_D)
            ctr = aw.at(ue, 0, .15)
            zt = aw.z0 + aw.H + .5
            m.revolve("plastic", [(.02, 0), (.17, .10), (.20, .24), (.12, .40), (.05, .46), (.10, .52), (.01, .60)],
                      (ctr[0], ctr[1], zt), 8, STONE_D)
        # returns from the avant-corps sides back to the facade
        for s_ in (-1, 1):
            p1 = wE.at(cE + s_ * CWD / 2, 0, 0)
            p2 = wE.at(cE + s_ * CWD / 2, 0, PROJ)
            rw = Wall2(p2 if s_ > 0 else p1, p1 if s_ > 0 else p2, z0, z_eave)
            m.wall("plaster", rw, (), _tint(wc, .93))
        # pediments flanking the avant-corps
        for s_ in (-1, 1):
            _pediment(m, wE, cE + s_ * (CWD / 2 + 1.9), wE.H - .40, 2.6, 1.55, _tint(wc, 1.0))

    # ---------------- roof, gable, tower, lanterns ----------------
    zr = _hiproof(m, ring, zg, rc, lod)
    rise = GAPE - EAVE
    g = Wall2(wE.at(cE - CWD / 2, 0, PROJ), wE.at(cE + CWD / 2, 0, PROJ), z_eave, zg + GAPE + .3)
    _gable(m, g, CWD, rise, zg, lod)
    if lod >= 1:
        _tower_simple(m, wE, cE, zg)
        if lod == 1:
            _lanterns(m, ring, zg, zr, lod, rc)
        return
    _tower(m, wE, cE, zg, lod)
    _lanterns(m, ring, zg, zr, lod, rc)