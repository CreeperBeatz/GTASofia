"""Базар „Гоце Делчев" (Krasno Selo's open-air market, amenity=marketplace) on the corner of
бул. Гоце Делчев / Княгиня Клементина: a single-storey strip, but the NE end is the old
open market HALL - a shallow segmental-arch steel truss across the full ~15 m width, a
weathered corrugated barrel roof behind it, an open front with stall boxes, crates and a
closed umbrella - while the SW two-thirds is a row of flat-roofed shop kiosks (florist,
shoes, books, goldsmith, toilets, vacant units behind shutters).

Look (from the survey photos): light segmental arch rib carrying blue stroke lettering
"ТЪРГОВСКИ ЦЕНТЪР" along the curve, a horizontal fascia beam under it with red
"БАЗАР НА КРАСНО СЕЛО", slim steel columns, open dark interior with goods; white kiosk
walls at the sides with posters and hand-painted tags; the kiosk row with aluminium
shopfronts, one coral roller-shutter unit and a grey fascia band under the roof line.

Params: none (fixed landmark)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, ground, rng
from arch.utility import _ccw, _weather
from parts.shops import shopfront
from parts.roofs import _parapet

# ------------------------------------------------------------------ layout of the strip
N = np.array([0.605, 0.796])          # strip axis, pointing NE (out of the hall front)
T = np.array([-0.8306, 0.5568])       # across the strip, C -> F (SE end -> NW end)
CUT = -113.0                          # projection along N: hall / shop-row split

ZE = 6.45                             # eaves / springing of the hall arch, above datum
HR = 1.35                             # rise of the segmental arc above the springing
SPAN = 15.05                          # C -> F, the open front
W2 = SPAN / 2
BAND = 0.90                           # depth of the curved arch fascia (carries the blue line)
BEAM_B, BEAM_T = 6.10, 6.45           # red name beam: bottom / top (= springing)
FR_N = (0.14, 0.38)                   # arch rib: back / front face, out from the C-F line
S_FRONT, S_BACK = -0.35, -12.4        # roof depth: s=0 on the front line, into the SW
ZE_SHOP = 6.30                        # kiosk row wall top / roof line
COLS = 7                              # steel columns across the open front

WALL = "#d8d3c6"                      # white-washed kiosk plaster
WALL2 = "#c9c3b4"                     # shaded / older white
REAR = "#6f685c"                      # dark hall rear wall
ROOFM = "#8a8177"                     # weathered corrugated iron, grey-brown
ROOFD = "#4d463c"                     # roof underside / shadow
SHUT = "#b4b8ba"                      # closed roller shutters
CORAL = "#a8502f"                     # the one orange shutter unit
BLUE = "#2a55a8"                      # sign lettering (saturated, only on signs)
RED = "#a83226"
GREEN = "#3f6d3f"
RIB = "#cfc9bb"                       # arch rib and fascia beam, light grey

# ------------------------------------------------------------------ stroke lettering
# Segments in units of the cap height, box ~0.58 wide x 0.93 tall (stencil style).
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.46, .5)),
          ((.46, .5), (.46, 0)), ((0, 0), (.46, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.48, .93))],
    "Д": [((.1, .93), (.48, .93)), ((.1, .93), (.02, 0)), ((.48, .93), (.56, 0)),
          ((0, 0), (.58, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "Ж": [((.29, 0), (.29, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93)),
          ((0, .93), (.29, .5)), ((.29, .5), (.58, .93)), ((0, 0), (.29, .5)), ((.29, .5), (.58, 0))],
    "З": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .52)), ((.1, .52), (.52, .52)),
          ((.52, .52), (.52, 0)), ((.06, 0), (.52, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .4)), ((.33, .4), (.66, .93))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .93), (.29, .36)), ((.58, .93), (.29, .36)), ((.29, .36), (.17, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((0, .46), (.4, .46)),
          ((.4, .46), (.4, 0)), ((0, 0), (.4, 0)), ((.62, 0), (.62, .93))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, 0)), ((.5, 0), (.7, 0))],
}
ADV = .74


def _text_width(s, h):
    return sum((.36 if c == " " else ADV) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the plane of wall w, from a to b (u, v metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def _qn(m, mat, a, b, c, d, nrm, color):
    """Quad with an explicit normal (for faces whose winding is easy to get wrong)."""
    m.tri(mat, [a, b, c, a, c, d], normals=[nrm] * 6, color=color)


def sign_text(m, w, u, v, h, s, color, n, rot_at=None):
    """Stroke lettering on the plane of wall w; rot_at(x) gives a rotation for curves."""
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h; continue
        rot = rot_at(x) if rot_at else 0.0
        cu, cv = x + .29 * h, v
        c, sn = math.cos(rot), math.sin(rot)
        for ga, gb in GLYPHS[ch]:
            q = []
            for pt in (ga, gb):
                du, dv = (pt[0] - .29) * h, pt[1] * h
                q.append((cu + du * c - dv * sn, cv + du * sn + dv * c))
            _stroke(m, w, q[0], q[1], .13 * h, n, color)
        x += ADV * h


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    A, B, C, D, E, F = [np.asarray(p, float) for p in ring[:6]]
    z0, zg = b.z0, b.zg
    d1 = (C - B) / np.linalg.norm(C - B)
    d5 = (A - F) / np.linalg.norm(A - F)
    u1 = (CUT - float(np.dot(B, N))) / float(np.dot(d1, N))       # cut point on edge B->C
    u5 = float(np.dot(F, N)) - CUT                                # cut point on edge F->A
    cut1, cut5 = B + d1 * u1, F + d5 * u5
    shop = [tuple(p) for p in (A, B, cut1, cut5)]
    hall = [tuple(p) for p in (cut1, C, D, E, F, cut5)]
    O = (C + F) / 2                                               # midpoint of the front line

    if lod == 2:
        m.prism("flat", ring, z0, ZE_SHOP, [], color=WALL, top_mat="flat", top_color=ROOFM)
        return

    # ------------------------------------------------ the market hall (NE end)
    zf = 3.0                                                      # v datum of the front plane
    wf = Wall(C, F, zf, 10.0)
    arc = lambda u: (ZE - zf) + HR * (1 - ((u - W2) / W2) ** 2)   # v of the roof edge
    slope = lambda u: -2 * HR * (u - W2) / (W2 * W2)              # d v / d u
    us = np.linspace(-W2, W2, 13)
    sb = CUT - float(np.dot(O, N))                                # s of the cut line
    up = lambda u: np.array([wf.d[0] * -slope(u), wf.d[1] * -slope(u), 1.0]) / math.hypot(slope(u), 1.0)

    def rp(u, s):
        p = O + T * u + N * s
        return p[0], p[1], ZE + HR * (1 - (u / W2) ** 2)

    # barrel roof: arc across the front, extruded from the front line back to the cut
    dn = lambda p: (p[0], p[1], p[2] - .06)
    for i in range(12):
        u0, u1_ = us[i], us[i + 1]
        p00 = rp(u0, S_FRONT); p01 = rp(u0, S_BACK); p10 = rp(u1_, S_FRONT); p11 = rp(u1_, S_BACK)
        nm = up((u0 + u1_) / 2)
        _qn(m, "roof_metal", p00, p10, p11, p01, nm, ROOFM)                    # top surface
        _qn(m, "roof_metal", dn(p00), dn(p01), dn(p11), dn(p10), [-x for x in nm], ROOFD)   # underside
        # eave boards at front and back edges
        _qn(m, "roof_metal", p10, p00, dn(p00), dn(p10), list(wf.n) + [0.0], ROOFM)
        _qn(m, "roof_metal", p01, p11, dn(p11), dn(p01), [-wf.n[0], -wf.n[1], 0.0], ROOFM)

    # arch rib across the front: band following the arc, standing proud of the front line
    n0, n1 = FR_N
    for i in range(12):
        u0, u1_ = us[i], us[i + 1] + 0.0
        w0, w1 = u0 + W2, u1_ + W2                                # wall u from C
        v0, v1 = arc(w0), arc(w1)
        m.quad("plastic", wf.at(w0, v0 - BAND, n1), wf.at(w1, v1 - BAND, n1),
               wf.at(w1, v1, n1), wf.at(w0, v0, n1), color=RIB)   # front face
        nm = up(w0)
        _qn(m, "plastic", wf.at(w0, v0, n0), wf.at(w0, v0, n1), wf.at(w1, v1, n1), wf.at(w1, v1, n0), nm, RIB)
        _qn(m, "plastic", wf.at(w0, v0 - BAND, n1), wf.at(w0, v0 - BAND, n0),
            wf.at(w1, v1 - BAND, n0), wf.at(w1, v1 - BAND, n1), [-x for x in nm], RIB)
    for ue in (0.0, SPAN):                                        # end caps
        ve = arc(ue)
        if ue == 0.0:
            m.quad("plastic", wf.at(ue, ve - BAND, n0), wf.at(ue, ve - BAND, n1),
                   wf.at(ue, ve, n1), wf.at(ue, ve, n0), color=RIB)
        else:
            m.quad("plastic", wf.at(ue, ve - BAND, n1), wf.at(ue, ve - BAND, n0),
                   wf.at(ue, ve, n0), wf.at(ue, ve, n1), color=RIB)

    # fascia beam under the arch, carrying the red line of the name (proud of the band)
    m.block("plastic", wf, -0.1, BEAM_B - zf, SPAN + .2, BEAM_T - BEAM_B, n0 + .05, n1 + .05, RIB)
    sign_text(m, wf, (SPAN - _text_width("БАЗАР НА КРАСНО СЕЛО", .30)) / 2, 6.15 - zf, .30,
              "БАЗАР НА КРАСНО СЕЛО", RED, n1 + .07)
    # blue lettering following the arch curve, on the deep fascia band
    h_b = .75
    tw = _text_width("ТЪРГОВСКИ ЦЕНТЪР", h_b)
    x = (SPAN - tw) / 2
    for ch in "ТЪРГОВСКИ ЦЕНТЪР":
        if ch == " ":
            x += .36 * h_b; continue
        rot = math.atan(slope(x + .29 * h_b))
        cu, cv = x + .29 * h_b, arc(x + .29 * h_b) - BAND + .10
        c, sn = math.cos(rot), math.sin(rot)
        for ga, gb in GLYPHS[ch]:
            q = []
            for pt in (ga, gb):
                du, dv = (pt[0] - .29) * h_b, pt[1] * h_b
                q.append((cu + du * c - dv * sn, cv + du * sn + dv * c))
            _stroke(m, wf, q[0], q[1], .13 * h_b, n1 + .02, BLUE)
        x += ADV * h_b

    # hall side walls (the two long edges of the hall part), white kiosk plaster
    for p, q in ((cut1, C), (F, cut5)):
        w = Wall(p, q, z0, ZE)
        m.wall("plaster", w, [], WALL)
        if lod == 0:
            _weather(m, w, r, WALL, zg)

    # hall rear wall at the cut line, following the arc profile; both faces
    for i in range(12):
        u0, u1_ = us[i], us[i + 1]
        za = ZE + HR * (1 - (u0 / W2) ** 2); zb = ZE + HR * (1 - (u1_ / W2) ** 2)
        p0 = (O + T * u0 + N * sb)[0], (O + T * u0 + N * sb)[1]
        p1 = (O + T * u1_ + N * sb)[0], (O + T * u1_ + N * sb)[1]
        q0 = (O + T * u0 + N * (sb - .04))[0], (O + T * u0 + N * (sb - .04))[1]
        q1 = (O + T * u1_ + N * (sb - .04))[0], (O + T * u1_ + N * (sb - .04))[1]
        m.quad("plaster", (*p0, z0), (*p1, z0), (*p1, zb), (*p0, za), color=REAR)     # hall side
        m.quad("plaster", (*q1, z0), (*q0, z0), (*q0, zb), (*q1, za), color=WALL2)    # street side

    # steel columns across the open front
    for k in range(COLS):
        uc = -W2 + 0.15 + k * (SPAN - 0.3) / (COLS - 1)
        px, py = O + T * uc + N * (n0 + n1) / 2
        g = ground(px, py)
        m.box("metal", (px, py, (g + 6.15) / 2), (.13, .13, 6.15 - g),
              math.degrees(math.atan2(T[1], T[0])), "#6b6f72")

    # open interior: floor slab, stall boxes, crates, closed umbrella
    if lod == 0:
        m.polygon("concrete", hall, 3.25, color="#7a756c")
        stalls = [(-4.6, -2.6), (-1.8, -3.4), (1.2, -2.4), (4.0, -3.6), (0.2, -6.4)]
        for (su, ss) in stalls:
            px, py = O + T * su + N * ss
            m.box("wood", (px, py, 3.25 + .45), (1.5, .7, .9), math.degrees(math.atan2(T[1], T[0])), "#8a7a5e")
            for k in range(3):
                cx = px + T[0] * (k - 1) * .45 + N[0] * .1
                cy = py + T[1] * (k - 1) * .45 + N[1] * .1
                m.box("flat", (cx, cy, 3.25 + .97), (.4, .3, .14), 0,
                      r.choice(["#7d4a2c", "#5f6d3a", "#8a6a2a", "#7d3a30"]))
        ux, uy = O + T * 0.6 + N * -3.2
        g = ground(ux, uy)
        m.tube("metal", [(ux, uy, g), (ux, uy, g + 2.25)], .03, 6, "#8a8578")
        m.revolve("fabric", [(.02, 0), (.10, .45), (.06, 1.0), (.015, 1.45)], (ux, uy, g + .75), 8, "#b5ab94")
        for k in range(6):
            su = r.uniform(-6, 6); ss = r.uniform(-2.0, -0.8)
            px, py = O + T * su + N * ss
            m.box("wood", (px, py, 3.25 + .16), (.5, .36, .32), r.uniform(0, 90), "#8a7a58")

    # hall sides: posters, painted tags, closed shutter panels at the old shop POIs
    if lod == 0:
        w = Wall(cut1, C, z0, ZE)
        for pu, pw in ((2.0, 1.1), (4.6, .9), (8.2, 1.3)):
            m.quad("flat", w.at(pu, 1.0, .03), w.at(pu + pw, 1.0, .03), w.at(pu + pw, 1.7, .03), w.at(pu, 1.7, .03),
                   r.choice(["#c8c2b4", "#b9ae9a", "#a8b0ac"]))
        for pu in (1.5, 5.5, 9.5):
            m.panel("metal", w, pu, 0.05, 1.7, 2.1, .03, SHUT)
            m.block("metal", w, pu - .06, 0.0, 1.82, .1, .02, .12, "#77716a")
        m.quad("flat", w.at(6.0, 2.2, .03), w.at(7.6, 2.2, .03), w.at(7.6, 2.62, .03), w.at(6.0, 2.62, .03), "#7d6a68")
        w = Wall(F, cut5, z0, ZE)
        sign_text(m, w, 1.2, 2.55, .30, "ДЕТСКИ", RED, .04)
        sign_text(m, w, 1.2, 1.80, .50, "ЦВЕТА", "#3a3a38", .04)
        sign_text(m, w, 1.2, 1.10, .38, "ОБУВКИ", GREEN, .04)
        for pu, pw in ((7.0, 1.0), (9.4, .8)):
            m.quad("flat", w.at(pu, 1.0, .03), w.at(pu + pw, 1.0, .03), w.at(pu + pw, 1.6, .03), w.at(pu, 1.6, .03),
                   r.choice(["#c8c2b4", "#b9ae9a"]))
        for pu in (1.0, 5.2):
            m.panel("metal", w, pu, 0.05, 1.7, 2.1, .03, SHUT)
            m.block("metal", w, pu - .06, 0.0, 1.82, .1, .02, .12, "#77716a")

    # ------------------------------------------------ the kiosk row (SW end)
    # three outer walls only: the cut line is the hall rear wall (already built)
    for p, q in ((A, B), (B, cut1), (cut5, A)):
        m.wall("plaster", Wall(p, q, z0, ZE_SHOP), [], WALL2)
    # deck + thin parapet, no stair house: the real kiosk row has a clean roof line
    m.polygon("roof_bitumen", shop, ZE_SHOP, color="#8b8a86")
    if lod == 0:
        _parapet(m, Polygon(shop), ZE_SHOP, .25, r)
    ws1 = Wall(B, cut1, z0, ZE_SHOP)
    ws5 = Wall(cut5, A, z0, ZE_SHOP)
    ws0 = Wall(A, B, z0, ZE_SHOP)
    # shopfronts at the map POIs (u along each wall); per-shop seeds keep the
    # part's random extras (awnings, shutter boxes) off the closed-shutter bays
    shopfront(m, ws1, 2.2, 4.8, .45, 3.3, lod, rng(b.id, "sw1"), name=None, kind="shop=florist")
    shopfront(m, ws1, 7.9, 10.4, .45, 3.3, lod, rng(b.id, "sw2"), name=None, kind="shop=shoes")
    shopfront(m, ws5, 0.3, 2.1, .45, 3.3, lod, rng(b.id, "sw3"), name=None, kind="shop=books")
    shopfront(m, ws5, 7.0, 9.2, .45, 3.3, lod, rng(b.id, "sw4"), name=None, kind="craft=goldsmith")
    if lod == 0:
        # hand-painted fascia words over each shopfront (the atlas cell is blank here)
        sign_text(m, ws1, 3.5 - _text_width("ЦВЕТА", .34) / 2, 3.00, .34, "ЦВЕТА", "#7a2e28", .30)
        sign_text(m, ws1, 9.15 - _text_width("ОБУВКИ", .30) / 2, 3.02, .30, "ОБУВКИ", "#2e4257", .30)
        sign_text(m, ws5, 1.2 - _text_width("КНИГА", .34) / 2, 3.00, .34, "КНИГА", "#2e4257", .30)
        sign_text(m, ws5, 8.1 - _text_width("ЗЛАТО", .34) / 2, 3.00, .34, "ЗЛАТО", "#7a2e28", .30)
        # vacant unit: closed shutter + posters between the shopfronts
        m.panel("metal", ws1, 5.0, .47, 2.6, 2.5, .03, "#a9adaf")
        m.block("metal", ws1, 4.94, .45, 2.72, .12, .02, .14, "#77716a")
        for pu in (5.3, 6.4):
            m.quad("flat", ws1.at(pu, 1.0, .04), ws1.at(pu + .8, 1.0, .04), ws1.at(pu + .8, 1.5, .04), ws1.at(pu, 1.5, .04),
                   r.choice(["#c8c2b4", "#b9ae9a", "#c2aea0"]))
        # the coral roller-shutter unit at the hall corner
        w = Wall(cut1 - d1 * 1.7, cut1, z0, ZE_SHOP)
        m.panel("metal", w, .05, .47, 1.6, 2.6, .03, CORAL)
        m.block("metal", w, 0, .45, 1.7, 2.75, .02, .16, "#8a4a2c")
        m.quad("flat", w.at(.2, 1.1, .05), w.at(1.2, 1.1, .05), w.at(1.2, 1.6, .05), w.at(.2, 1.6, .05), "#6d7460")
        # SW end wall: toilets door + two small windows, florist stall outside
        m.panel("door", ws0, 8.9, .45, .95, 2.05, .03, "#5c6b62")
        m.block("concrete", ws0, 8.8, .45, 1.15, .12, .02, .1, "#b9b5ac")
        for pu in (5.6, 6.6):
            m.panel("glass", ws0, pu, 1.5, .6, .7, .02, "#5a6a76")
        ab = (B - A) / np.linalg.norm(B - A)
        px, py = A + ab * 6.2 - N * 1.1
        m.box("wood", (px, py, 3.3 + .4), (1.6, .6, .8), math.degrees(math.atan2(ab[1], ab[0])), "#a89878")
        for k in range(4):
            cx = px + ab[0] * (k - 1.5) * .38
            cy = py + ab[1] * (k - 1.5) * .38
            m.box("flat", (cx, cy, 3.3 + .87), (.32, .26, .14), 0, r.choice(["#7d3a30", "#8a6a2a", "#5f6d3a"]))
        # downpipes on the kiosk corners
        for w in (ws0, ws1, ws5):
            m.block("metal", w, .12, 0, .09, w.H - .3, .03, .12, "#8e8b83")
        # street grime on every kiosk wall, plus posters/tags/boxes on the blank SW end
        for w in (ws0, ws1, ws5):
            _weather(m, w, r, WALL2, zg)
        for pu, pw in ((2.6, 1.2), (12.2, 1.0)):
            m.quad("flat", ws0.at(pu, 1.0, .03), ws0.at(pu + pw, 1.0, .03),
                   ws0.at(pu + pw, 1.75, .03), ws0.at(pu, 1.75, .03), r.choice(["#c8c2b4", "#b9ae9a", "#c2aea0"]))
        sign_text(m, ws0, 4.0, 2.30, .30, "ЦВЕТА", GREEN, .04)
        m.block("metal", ws0, 10.6, 2.1, .45, .60, .03, .18, "#8e8b83")
        m.panel("metal", ws0, 4.9, 2.6, .8, .5, .03, SHUT)

    # paving ring around the whole market: the real plaza is a wide slab apron
    if lod == 0:
        rpoly = Polygon([tuple(p) for p in ring])
        m.drape("paving", rpoly.buffer(4.2, join_style=2).difference(rpoly), .05, 2.0, "#8f8a80")