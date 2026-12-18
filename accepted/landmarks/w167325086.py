"""Храм „Света Троица“ (The Holy Trinity), Възраждане запад, 1928 / renov.

A small town parish church on a fenced plot: white plaster with sky-blue trim,
a U-shaped open porch (columns + semicircular arches, blue archivolts and
fascia) around the west front and both flanks, the nave under a terracotta
gabled roof, a square bell tower rising behind the front gable with an
octagonal belfry, dark ribbed dome and gold cross; a half-cylinder apse to
the east, a low sacristy annex at the south-east, tall arched windows with
blue surrounds on the nave walls, grey stone plinth, a side door with steps
and rails, and the name СВЕТА ТРОИЦА in white letters on the porch fascia.

Params: wall_color, accent (blue trim), roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, _tint
from arch.public import arch_win
from parts.clutter import ac_unit, downpipe

WALL = "#e9e6db"        # white plaster, a little warm
TRIM = "#82b3d9"        # the sky-blue trim: arches, surrounds, fascia, cornices
LETTER = "#f2efe4"      # white letters on the blue fascia
PLINTH = "#a29c90"      # grey stone base
ROOF = "#a3543a"        # terracotta tile
DOME = "#4b555d"        # dark slate dome
RIB = "#39424a"
GOLD = "#c7a144"
GLASS = "#3d4a56"       # dark church glass
DOOR = "#463527"
CONC = "#b1aca1"
DECKC = "#8e8b83"       # porch roof deck: grey membrane, like the real gutter line

# ---- nave / tower geometry (metres, local frame: u east-ish along the plot)
NW0, NE, NV0, NV1 = 4.0, 25.4, 6.8, 18.2       # nave walls (u, v)
VC = 12.5                                       # nave axis
EAVE, RIDGE, OV = 9.2, 12.2, 0.45               # above ground
APSE_R, APSE_TOP = 4.3, 9.0
TOW = (7.0, 12.5); TOW_H = 2.4                  # tower centre, half-width
SHAFT_TOP = 13.6
DRUM_R, DRUM_TOP = 2.15, 17.0
RING_R, RING_TOP = 2.42, 17.3
DOME_H = 2.5
PU, PV0, PV1 = 1.2, 3.0, 22.0                   # porch column lines (front v-range)
FACE = 1.03                                     # outer face of porch columns/arches
SPR = 2.95                                      # arch springing above ground
ARM_U = 11.3                                    # side porch arms end here
gv = 0.0                                        # ground line in wall coords (set in build)

# ---- stroke lettering (copied stencil hand, extended for the faculty names)
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((0, .52), (.5, .52)),
          ((.5, .52), (.5, 0)), ((0, 0), (.5, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.42, .5)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "Й": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93)),
          ((.15, 1.02), (.29, .95)), ((.43, 1.02), (.29, .95))],
    "Ж": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((.29, 0), (.29, .93)),
          ((0, .46), (.58, .46))],
    "З": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .52)), ((.08, .52), (.52, .52)),
          ((.52, .52), (.52, .08)), ((.06, .08), (.52, .08))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .62), (.29, .3)), ((.58, .62), (.29, .3)), ((.29, .32), (.13, -.02))],
    "Ф": [((.29, -.04), (.29, .97)),
          ((.56, .46), (.51, .75)), ((.51, .75), (.36, .87)), ((.36, .87), (.22, .87)),
          ((.22, .87), (.07, .75)), ((.07, .75), (.02, .46)), ((.02, .46), (.07, .17)),
          ((.07, .17), (.22, .05)), ((.22, .05), (.36, .05)), ((.36, .05), (.51, .17)),
          ((.51, .17), (.56, .46))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, 0)), ((.5, 0), (.7, 0))],
    "Щ": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93)),
          ((.58, 0), (.62, -.12)), ((.44, 0), (.44, -.12))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    "–": [((.05, .4), (.45, .4))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, ".": .34, "–": .5}
NAME = "СВЕТА ТРОИЦА"


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .14 * h, n, color)
        x += _adv(ch) * h


def _frame(ring):
    """Local (u, v) frame on the plot's long axis; u east-ish, v north-ish, min corner at 0."""
    poly = Polygon(ring).buffer(0)
    rc = list(poly.minimum_rotated_rectangle.exterior.coords)
    e0 = np.array(rc[1]) - np.array(rc[0]); e1 = np.array(rc[2]) - np.array(rc[1])
    u = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    u = u / (np.hypot(*u) or 1)
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    pr = np.array(rc[:-1])
    C = u * (pr @ u).min() + v * (pr @ v).min()
    return C, u, v


# ------------------------------------------------------------------ helpers
def _column(m, W, a, b, z0, h, r=.17):
    """Round porch column: shaft, base, capital."""
    ring = [(W(a + r * math.cos(t), b + r * math.sin(t))) for t in
            np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    m.prism("plaster", ring, z0, z0 + h, top=False, color=WALL)
    m.box("plaster", (*W(a, b), z0 + h + .08), (.34, .34, .16), 0, "#ded9cb", bottom=False)
    m.prism("stone", [(W(a + .21 * math.cos(t), b + .21 * math.sin(t))) for t in
                      np.linspace(0, 2 * math.pi, 8, endpoint=False)], z0, z0 + .14, color=PLINTH)


def _arch(m, w, cu, zs, ri, ro, n0, n1, front, soffit, seg=9):
    """Semicircular arch band on wall w: centre cu, springing zs, radii ri..ro,
    from n0 (inward) to n1 (front)."""
    aa = np.linspace(math.pi, 0, seg + 1)
    for i in range(seg):
        a0, a1 = aa[i], aa[i + 1]
        p = [(cu + ri * math.cos(a0), zs + ri * math.sin(a0), n1),
             (cu + ro * math.cos(a0), zs + ro * math.sin(a0), n1),
             (cu + ro * math.cos(a1), zs + ro * math.sin(a1), n1),
             (cu + ri * math.cos(a1), zs + ri * math.sin(a1), n1)]
        m.quad("plaster", w.at(*p[0]), w.at(*p[1]), w.at(*p[2]), w.at(*p[3]), front)
        q = [(cu + ro * math.cos(a0), zs + ro * math.sin(a0), n1),
             (cu + ro * math.cos(a0), zs + ro * math.sin(a0), n0),
             (cu + ro * math.cos(a1), zs + ro * math.sin(a1), n0),
             (cu + ro * math.cos(a1), zs + ro * math.sin(a1), n1)]
        m.quad("plaster", w.at(*q[0]), w.at(*q[1]), w.at(*q[2]), w.at(*q[3]), soffit)
        q = [(cu + ri * math.cos(a1), zs + ri * math.sin(a1), n1),
             (cu + ri * math.cos(a1), zs + ri * math.sin(a1), n0),
             (cu + ri * math.cos(a0), zs + ri * math.sin(a0), n0),
             (cu + ri * math.cos(a0), zs + ri * math.sin(a0), n1)]
        m.quad("plaster", w.at(*q[0]), w.at(*q[1]), w.at(*q[2]), w.at(*q[3]), soffit)
    # thin blue rim on the front edge
    for i in range(seg):
        a0, a1 = aa[i], aa[i + 1]
        p = [(cu + ro * math.cos(a0), zs + ro * math.sin(a0), n1 + .03),
             (cu + (ro + .14) * math.cos(a0), zs + (ro + .14) * math.sin(a0), n1 + .03),
             (cu + (ro + .14) * math.cos(a1), zs + (ro + .14) * math.sin(a1), n1 + .03),
             (cu + ro * math.cos(a1), zs + ro * math.sin(a1), n1 + .03)]
        m.quad("plaster", w.at(*p[0]), w.at(*p[1]), w.at(*p[2]), w.at(*p[3]), TRIM)


def _gable_roof(m, W, z_eave, z_ridge, color):
    """Gabled roof over the nave: two slopes, ridge cap, eave gutters."""
    a0, a1 = NW0 - OV, NE
    v0, v1, vc = NV0 - OV, NV1 + OV, VC
    A, B = W(a0, v0), W(a1, v0)
    C, D = W(a1, vc), W(a0, vc)
    m.quad("roof_tile", (*A, z_eave), (*B, z_eave), (*C, z_ridge), (*D, z_ridge), color)
    A, B = W(a0, vc), W(a1, vc)
    C, D = W(a1, v1), W(a0, v1)
    m.quad("roof_tile", (*A, z_ridge), (*B, z_ridge), (*C, z_eave), (*D, z_eave), color)
    m.tube("metal", [(*W(a0, vc), z_ridge + .02), (*W(a1, vc), z_ridge + .02)], .09, 5, _tint(color, .88))
    for vv, sgn in ((v0, -1), (v1, 1)):                     # gutters under the eaves
        w = Wall(W(a0, vv), W(a1, vv), z_eave - .3, z_eave + .04)
        m.block("concrete", w, 0, 0, w.L, .3, -.03, .1 if sgn > 0 else .1, "#c9c6bd")


def _rake(m, p1, p2, perp, color, tooth=True):
    """Bargeboard along an inclined rake: p1, p2 3D points, perp = up-outward unit."""
    p1, p2, perp = np.asarray(p1, float), np.asarray(p2, float), np.asarray(perp, float)
    t = p2 - p1; L = np.hypot(*t[:2]) or 1
    t3 = t / np.linalg.norm(t)
    nrm = np.cross(t3, [0, 0, 1.0]); nrm /= np.linalg.norm(nrm)      # out of the gable plane
    m.quad("plaster", p1, p2, p2 + perp * .46 + nrm * .08, p1 + perp * .46 + nrm * .08, color)
    m.quad("plaster", p1 + nrm * .08, p2 + nrm * .08, p2 + perp * .46 + nrm * .08,
           p1 + perp * .46 + nrm * .08, color)
    if tooth:
        k = max(2, int(L / .42))
        for i in range(k + 1):                                     # scallop teeth under the rake
            c = p1 + t * (i / k)
            a, b = c - perp * .02, c - perp * .34
            m.quad("plaster", a, b, b + nrm * .05, a + nrm * .05, color)
            m.quad("plaster", a, a + nrm * .05, b + nrm * .05, b, _tint(color, .92))


def _fence(m, W, z0, segs, h=1.5, piers=True, mat="plaster"):
    """Low churchyard wall along local segments [(a0,b0),(a1,b1)]."""
    for (a0, b0), (a1, b1) in segs:
        p, q = W(a0, b0), W(a1, b1)
        w = Wall(p, q, z0, z0 + h)
        if w.L < .3:
            continue
        m.block(mat, w, 0, 0, w.L, h, -.24, .0, WALL)
        m.block(mat, w, 0, h, w.L, .08, -.28, .05, "#a9a49a")
        if piers:
            k = max(1, int(w.L / 3.1))
            for i in range(k + 1):
                u = min(max(i * w.L / k, .0), w.L - .4)
                m.block(mat, w, u, 0, .4, h + .18, -.3, .09, WALL)
                m.block(mat, w, u - .05, h + .18, .5, .07, -.35, .14, "#a9a49a")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    global gv
    C, u, v = _frame(b.ring)
    rot = math.degrees(math.atan2(u[1], u[0]))
    W = lambda a, bb: tuple(C + u * a + v * bb)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h                                    # height above ground
    wc = P.get("wall_color") or WALL
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF

    # ---------------------------------------------------------- lod 2: far massing
    if lod == 2:
        m.prism("flat", [W(NW0, NV0), W(NE, NV0), W(NE, NV1), W(NW0, NV1)], z0, Z(EAVE), color=wc)
        a0, a1, v0, v1 = NW0 - OV, NE, NV0 - OV, NV1 + OV
        m.quad("flat", (*W(a0, v0), Z(EAVE)), (*W(a1, v0), Z(EAVE)), (*W(a1, VC), Z(RIDGE)), (*W(a0, VC), Z(RIDGE)), rc)
        m.quad("flat", (*W(a0, VC), Z(RIDGE)), (*W(a1, VC), Z(RIDGE)), (*W(a1, v1), Z(EAVE)), (*W(a0, v1), Z(EAVE)), rc)
        for uu in (NW0 - .02, NE + .02):        # gable triangles
            m.tri("flat", np.array([[*W(uu, NV0), Z(EAVE)], [*W(uu, NV1), Z(EAVE)], [*W(uu, VC), Z(RIDGE)]]), None, wc)
        m.prism("flat", [(W(NE + APSE_R * math.cos(t), VC + APSE_R * math.sin(t))) for t in
                         np.linspace(0, 2 * math.pi, 8, endpoint=False)], z0, Z(APSE_TOP), color=wc)
        m.revolve("flat", [(APSE_R + .25, 0), (.05, 2.4)], (*W(NE, VC), Z(APSE_TOP)), sides=8, color=rc)
        m.prism("flat", [(W(TOW[0] - TOW_H, TOW[1] - TOW_H)), (W(TOW[0] + TOW_H, TOW[1] - TOW_H)),
                         (W(TOW[0] + TOW_H, TOW[1] + TOW_H)), (W(TOW[0] - TOW_H, TOW[1] + TOW_H))],
                z0, Z(SHAFT_TOP), color=wc)
        m.revolve("flat", [(DRUM_R + .2, SHAFT_TOP + gv), (DRUM_R + .2, DRUM_TOP + gv), (RING_R + .2, RING_TOP + gv),
                           (RING_R * .7, RING_TOP + 1.6 + gv), (.05, RING_TOP + DOME_H + gv)],
                  (*W(*TOW), z0), sides=8, color=DOME)
        m.prism("flat", [W(.85, 2.55), W(4.25, 2.55), W(4.25, 22.45), W(.85, 22.45)], z0, Z(5.3), color=wc)
        for vb0, vb1 in ((18.2, 22.45), (2.55, 6.8)):
            m.prism("flat", [W(4.25, vb0), W(11.45, vb0), W(11.45, vb1), W(4.25, vb1)], z0, Z(5.3), color=wc)
        m.box("flat", (*W(27.4, 3.05), Z(3.1)), (4.4, 3.7, 6.8), rot, wc, bottom=False)
        _fence(m, W, z0, _FENCE_SEGS, h=1.5, piers=False, mat="flat")
        return

    # ---------------------------------------------------------- walls of the nave
    ws = {
        "S": Wall(W(NW0, NV0), W(NE, NV0), z0, Z(EAVE)),
        "N": Wall(W(NE, NV1), W(NW0, NV1), z0, Z(EAVE)),
        "W": Wall(W(NW0, NV1), W(NW0, NV0), z0, Z(EAVE)),
        "E": Wall(W(NE, NV0), W(NE, NV1), z0, Z(EAVE)),
    }
    opsS = [Opening(18.05, gv, 1.1, 2.3, .16)]              # side door, south wall
    opsW = [Opening(4.6, gv, 2.2, 2.7, .18)]                # entrance, west gable wall
    for k, w in ws.items():
        ops = {"S": opsS, "W": opsW}.get(k, [])
        m.wall("plaster", w, ops, wc)
    # gable triangles (west over the entrance, east behind the apse)
    for uu, sgn in ((NW0 - .02, -1), (NE + .02, 1)):
        tri = np.array([[*W(uu, NV0), Z(EAVE)], [*W(uu, NV1), Z(EAVE)], [*W(uu, VC), Z(RIDGE)]])
        n = np.array([u[0] * sgn, u[1] * sgn, 0.0])
        if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), n) < 0:
            tri = tri[::-1]
        m.tri("plaster", tri, None, wc)

    # ---- nave roof (both lods 0 and 1)
    _gable_roof(m, W, Z(EAVE), Z(RIDGE), rc)

    if lod == 0:
        # ---- nave wall details
        for k, w in ws.items():
            party = False
            m.block("stone", w, 0, 0, w.L, gv + 1.35, 0, .05, PLINTH) if k in ("N", "E") else None
            m.block("concrete", w, 0, Z(EAVE) - z0 - .42, w.L, .42, 0, .08, tc)   # blue cornice band
        # plinth split around the openings
        for k, gaps in (("S", [(17.75, 19.45)]), ("W", [(4.3, 7.1)])):
            w = ws[k]
            segs, uu = [], 0.0
            for (g0, g1) in gaps:
                if g0 > uu:
                    segs.append((uu, g0))
                uu = max(uu, g1)
            if uu < w.L:
                segs.append((uu, w.L))
            for (u0, u1) in segs:
                m.block("stone", w, u0, 0, u1 - u0, gv + 1.35, 0, .05, PLINTH)
        # tall arched windows, three per long side
        for k, skip in (("S", []), ("N", [])):
            w = ws[k]
            for cu in (4.5, 10.5, 16.5):
                arch_win(m, w, cu - .75, gv + 1.7, 1.5, 4.3, 0, frame=tc, glass=GLASS)
            if r.random() < .8:
                downpipe(m, w, 2.0, gv + .3, Z(EAVE) - z0 - .5)
                downpipe(m, w, w.L - 2.4, gv + .3, Z(EAVE) - z0 - .5)
            downpipe(m, w, 7.6, gv + .3, Z(EAVE) - z0 - .5)
            if k == "S":
                ac_unit(m, w, 13.2, gv + 6.6, r)
        # side door with steps and rails
        w = ws["S"]
        m.panel("door", w, 18.1, gv, .55, 2.25, -.12, "#3f5347")
        m.panel("door", w, 18.65, gv, .5, 2.25, -.12, _tint("#3f5347", .9))
        for s in (-1, 1):
            uu = 18.6 + s * .85
            m.block("concrete", w, uu - .5, gv - .5, 1.0 + (0 if s < 0 else .3), .5 - (0 if s < 0 else .17),
                    .1, 1.3, CONC)
            for nv in (.25, .85):
                m.tube("metal", [w.at(uu - .55, gv - .45 + .18 * (nv > .5), nv),
                                 w.at(uu + .55, gv - .45 + .18 * (nv > .5), nv)], .025, 5, "#70757a")
    elif lod == 1:
        for k, w in ws.items():
            m.panel("glass", w, w.L / 2 - 2.2, gv + 1.7, 1.5, 4.3, .02, GLASS)
            for cu in (4.5, 10.5, 16.5):
                m.panel("glass", w, cu - .7, gv + 1.8, 1.4, 4.0, .02, GLASS) if k in "SE" else None
            m.block("stone", w, 0, 0, w.L, gv + 1.35, 0, .05, PLINTH)
            m.block("concrete", w, 0, Z(EAVE) - z0 - .42, w.L, .42, 0, .08, tc)

    # ---- front gable: icon niche, flanking windows, bargeboards
    wg = ws["W"]
    if lod <= 1:
        arch_win(m, wg, 8.35, gv + 5.0, 1.05, 2.3, lod, frame=tc, glass=GLASS)
        arch_win(m, wg, 1.95, gv + 5.0, 1.05, 2.3, lod, frame=tc, glass=GLASS)
        if lod == 0:
            # icon niche with gold frame
            m.panel("flat", wg, 4.95, gv + 4.9, 1.5, 2.5, .03, "#4c5b70")
            for (uu, vv, ww2, hh) in ((4.87, gv + 4.82, 1.66, .08), (4.87, gv + 7.4, 1.66, .08),
                                      (4.87, gv + 4.82, .08, 2.66), (6.45, gv + 4.82, .08, 2.66)):
                m.block("plaster", wg, uu, vv, ww2, hh, .03, .09, GOLD)
            m.block("plaster", wg, 5.62, gv + 5.6, .16, .5, .04, .08, GOLD)     # little cross in the icon
            m.block("plaster", wg, 5.45, gv + 5.85, .5, .14, .04, .08, GOLD)
        # entrance arch band on the facade + doors
        cu = 5.7
        _arch(m, wg, cu, gv + 2.7, 1.12, 1.34, -.06, .04, _tint(wc, .9), tc)
        m.panel("door", wg, 4.66, gv, 1.02, 2.55, -.14, DOOR)
        m.panel("door", wg, 5.72, gv, 1.02, 2.55, -.14, _tint(DOOR, .92))
        m.block("metal_dark", wg, 5.66, gv, .12, 2.55, -.15, -.06, "#2e2620")
        m.panel("glass", wg, 4.72, gv + 2.62, 2.0, .32, -.1, GLASS)

    if lod == 0:
        # scalloped blue bargeboards along the front gable rakes
        p1s = np.array([*W(NW0 - .1, NV0 - .12), Z(EAVE) - .18])
        p2s = np.array([*W(NW0 - .1, VC), Z(RIDGE) + .1])
        perp = np.array([0, -.478, .878]); perp[0] = 0
        # perp in world: rotate (v,z)-plane perpendicular; build from u/v basis
        dv = np.array([v[0], v[1], 0.0]); dz = np.array([0, 0, 1.0])
        tdir = (p2s - p1s); tdir /= np.linalg.norm(tdir)
        perp = np.cross(tdir, np.array([1.0, 0, 0]) * 0 + np.cross(tdir, np.array([-u[0], -u[1], 0.0])))
        perp = np.cross(np.array([-u[0], -u[1], 0.0]), tdir)
        perp /= np.linalg.norm(perp)
        _rake(m, p1s, p2s, perp, tc)
        p1n = np.array([*W(NW0 - .1, NV1 + .12), Z(EAVE) - .18])
        p2n = np.array([*W(NW0 - .1, VC), Z(RIDGE) + .1])
        tdir = (p2n - p1n); tdir /= np.linalg.norm(tdir)
        perp = np.cross(np.array([-u[0], -u[1], 0.0]), tdir)
        perp /= np.linalg.norm(perp)
        _rake(m, p1n, p2n, perp, tc)

    # ---- porch (U-shaped open portico)
    cols = [(PU, vv) for vv in (PV0, 5, 7, 9, 11, 14, 16, 18, 20, PV1)]
    cols += [(uu, PV1) for uu in (3.65, 6.1, 8.55, ARM_U)]
    cols += [(uu, PV0) for uu in (3.65, 6.1, 8.55, ARM_U)]
    cols = list(dict.fromkeys(cols))
    if lod == 0:
        for (a, bb) in cols:
            _column(m, W, a, bb, Z(.13), SPR - .13)
        # face walls for the arch bands (outwards normals)
        Fw = Wall(W(FACE, PV1 + .4), W(FACE, PV0 - .4), z0, Z(5.3))
        Nw = Wall(W(ARM_U + .2, PV1 + .17), W(FACE - .18, PV1 + .17), z0, Z(5.3))
        Sw = Wall(W(FACE - .18, PV0 - .17), W(ARM_U + .2, PV0 - .17), z0, Z(5.3))
        # arches
        for cu in (4, 6, 8, 10, 15, 17, 19, 21):
            _arch(m, Fw, PV1 + .4 - cu, SPR, .8, 1.0, -.34, .01, _tint(wc, .9), tc)
        _arch(m, Fw, PV1 + .4 - 12.5, SPR, 1.25, 1.45, -.34, .01, _tint(wc, .9), tc)
        for cu in (2.42, 4.87, 7.32, 9.9):                    # side arms (u along the flank)
            _arch(m, Nw, cu - (FACE - .18), SPR, .95, 1.17, -.34, .01, _tint(wc, .9), tc)
            _arch(m, Sw, cu - (FACE - .18), SPR, .95, 1.17, -.34, .01, _tint(wc, .9), tc)
        # spandrel walls recessed behind the arches
        for (p0, p1, zq) in (((FACE + .55, PV0 - .4), (FACE + .55, PV1 + .4), None),):
            m.quad("plaster", W(*p0[:1], p0[1]) if False else (*W(FACE + .55, PV0 - .4), Z(SPR)),
                   (*W(FACE + .55, PV1 + .4), Z(SPR)), (*W(FACE + .55, PV1 + .4), Z(4.5)),
                   (*W(FACE + .55, PV0 - .4), Z(4.5)), _tint(wc, .95))
        for (vb, sgn) in ((PV1 + .17 - .55, 1), (PV0 - .17 + .55, -1)):
            m.quad("plaster", (*W(FACE, vb), Z(SPR)), (*W(ARM_U + .2, vb), Z(SPR)),
                   (*W(ARM_U + .2, vb), Z(4.5)), (*W(FACE, vb), Z(4.5)), _tint(wc, .95))
        # entablature + blue fascia + roof slab (front, then the two arms)
        for w, u0, u1 in ((Fw, 0, Fw.L), (Nw, 0, Nw.L), (Sw, 0, Sw.L)):
            m.block("plaster", w, u0, Z(4.5) - z0, u1 - u0, .28, 0, .14, _tint(wc, .98))
            m.block("plaster", w, u0, Z(4.78) - z0, u1 - u0, .3, 0, .1, tc)
        for (ua, ub, va, vb2) in ((.85, 4.25, 2.55, 22.45), (4.25, 11.45, 18.2, 22.45), (4.25, 11.45, 2.55, 6.8)):
            m.polygon("concrete", [W(ua, va), W(ub, va), W(ub, vb2), W(ua, vb2)], Z(5.08), color=DECKC)
            for (p, q) in (((ua, va), (ub, va)), ((ub, va), (ub, vb2)), ((ub, vb2), (ua, vb2)), ((ua, vb2), (ua, va))):
                m.quad("plaster", (*W(*p), Z(5.08)), (*W(*q), Z(5.08)), (*W(*q), Z(5.28)), (*W(*p), Z(5.28)), "#d9d5ca")
        # metal railing around the porch-roof terrace (outer edges only)
        for (a0, b0), (a1, b1) in (((.98, 2.68), (.98, 22.32)), ((.98, 2.68), (11.32, 2.68)),
                                   ((.98, 22.32), (11.32, 22.32)), ((11.32, 2.68), (11.32, 6.7)),
                                   ((11.32, 18.3), (11.32, 22.32))):
            for hh in (.55, .95):
                m.tube("metal", [(*W(a0, b0), Z(5.28) + hh), (*W(a1, b1), Z(5.28) + hh)], .022, 5, "#8a8f94")
            n = max(1, int(math.hypot(a1 - a0, b1 - b0) / 1.4))
            for i in range(n + 1):
                t = i / n
                pu, pv = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
                m.tube("metal", [(*W(pu, pv), Z(5.28)), (*W(pu, pv), Z(5.28) + .95)], .02, 5, "#8a8f94")
    elif lod == 1:
        # porch as solid walls, but with a gap for the entrance (u-wall v 4.2..7.2 open)
        for (va, vb2) in ((2.55, 4.2), (7.2, 22.45)):
            m.prism("plaster", [W(.85, va), W(1.75, va), W(1.75, vb2), W(.85, vb2)], Z(0), Z(5.28), color=wc)
        for (va, vb2) in ((18.2, 22.45), (2.55, 6.8)):
            m.prism("plaster", [W(1.75, va), W(11.45, va), W(11.45, vb2), W(1.75, vb2)], Z(0), Z(5.05), color=wc)
            m.block("plaster", Wall(W(11.45, va), W(1.75, va), z0, Z(5.3)), 0, Z(4.78) - z0, 9.7, .3, 0, .1, tc)
        m.block("plaster", Wall(W(FACE, PV1 + .4), W(FACE, PV0 - .4), z0, Z(5.3)), 0, Z(4.78) - z0, Fw_len := (PV1 - PV0 + .8), .3, 0, .1, tc)
        m.polygon("concrete", [W(.85, 2.55), W(4.25, 2.55), W(4.25, 22.45), W(.85, 22.45)], Z(5.08), color=DECKC)

    # name letters on the blue front fascia (lod0 only: at lod1 the porch wall hides them)
    if lod == 0:
        Fwf = Wall(W(FACE - .02, 12.5 + _text_width(NAME, .2) / 2), W(FACE - .02, 12.5 - _text_width(NAME, .2) / 2), z0, Z(5.3))
        sign_text(m, Fwf, 0, Z(4.83) - z0, .2, NAME, LETTER, .12)

    # ---- entrance steps + porch floor
    if lod <= 1:
        wg2 = ws["W"]
        for k in range(3):
            m.block("concrete", wg2, 4.35, gv - .15 * (k + 1), 2.7, .15 * (k + 1) + .02, .38 * k + .02, .38 * (k + 1), CONC)
        m.polygon("paving", [W(.85, 2.55), W(11.45, 2.55), W(11.45, 6.8), W(4.25, 6.8),
                             W(4.25, 18.2), W(11.45, 18.2), W(11.45, 22.45), W(.85, 22.45)], Z(.13), color="#c8c3b8")

    # ---- tower
    tr = [(W(TOW[0] - TOW_H, TOW[1] - TOW_H)), (W(TOW[0] + TOW_H, TOW[1] - TOW_H)),
          (W(TOW[0] + TOW_H, TOW[1] + TOW_H)), (W(TOW[0] - TOW_H, TOW[1] + TOW_H))]
    m.prism("plaster" if lod < 2 else "flat", tr, z0, Z(SHAFT_TOP), top=False, color=wc)
    if lod == 0:
        # stepped-crown blue outline on the shaft, pair of belfry windows below
        ww = Wall(W(TOW[0] - TOW_H, TOW[1] + TOW_H), W(TOW[0] - TOW_H, TOW[1] - TOW_H), z0, Z(SHAFT_TOP))
        crown = [((.55, 9.9), (.55, 12.2)), ((.55, 12.2), (1.0, 12.2)), ((1.0, 12.2), (1.0, 12.7)),
                 ((1.0, 12.7), (1.6, 12.7)), ((1.6, 12.7), (1.6, 13.1)), ((1.6, 13.1), (3.2, 13.1)),
                 ((3.2, 13.1), (3.2, 12.7)), ((3.2, 12.7), (3.8, 12.7)), ((3.8, 12.7), (3.8, 12.2)),
                 ((3.8, 12.2), (4.25, 12.2)), ((4.25, 12.2), (4.25, 9.9)), ((.55, 9.9), (4.25, 9.9))]
        for w2 in (ww, Wall(W(TOW[0] + TOW_H, TOW[1] - TOW_H), W(TOW[0] + TOW_H, TOW[1] + TOW_H), z0, Z(SHAFT_TOP))):
            for (u0, v0), (u1, v1) in crown:
                v0b, v1b = Z(v0) - z0, Z(v1) - z0
                if u0 == u1:
                    m.block("plaster", w2, u0 - .045, v0b, .09, v1b - v0b, 0, .04, tc)
                else:
                    m.block("plaster", w2, min(u0, u1), v0b - .045, abs(u1 - u0), .09, 0, .04, tc)
        arch_win(m, ww, 1.15, Z(10.7) - z0, .7, 1.7, 0, frame=tc, glass=GLASS)
        arch_win(m, ww, 3.05, Z(10.7) - z0, .7, 1.7, 0, frame=tc, glass=GLASS)
        m.prism("plaster", [(W(TOW[0] - TOW_H - .15, TOW[1] - TOW_H - .15)), (W(TOW[0] + TOW_H + .15, TOW[1] - TOW_H - .15)),
                            (W(TOW[0] + TOW_H + .15, TOW[1] + TOW_H + .15)), (W(TOW[0] - TOW_H - .15, TOW[1] + TOW_H + .15))],
                Z(SHAFT_TOP), Z(SHAFT_TOP + .35), color=_tint(wc, .98))
    dring = [(W(TOW[0] + (DRUM_R) * math.cos(t), TOW[1] + (DRUM_R) * math.sin(t))) for t in
             np.linspace(math.pi / 8, 2 * math.pi + math.pi / 8, 8, endpoint=False)]
    m.prism("plaster" if lod < 2 else "flat", dring, Z(SHAFT_TOP + .35), Z(DRUM_TOP), top=False, color=wc)
    if lod < 2:
        for i in range(8):
            w = Wall(dring[i], dring[(i + 1) % 8], Z(SHAFT_TOP + .35), Z(DRUM_TOP))
            arch_win(m, w, (w.L - .8) / 2, .62, .8, 2.0, lod, frame=tc, glass=GLASS)
            m.block("metal", w, w.L / 2 - .025, .7, .05, 1.85, .01, .05, "#565d63")
    rring = [(W(TOW[0] + RING_R * math.cos(t), TOW[1] + RING_R * math.sin(t))) for t in
             np.linspace(math.pi / 8, 2 * math.pi + math.pi / 8, 8, endpoint=False)]
    m.prism("plaster" if lod < 2 else "flat", rring, Z(DRUM_TOP), Z(RING_TOP), color=_tint(wc, .97))
    prof = [(RING_R - .04, 0), (RING_R - .1, .4), (RING_R - .32, .95), (RING_R - .7, 1.5),
            (RING_R - 1.22, 1.95), (RING_R - 1.87, 2.25), (.04, DOME_H)]
    m.revolve("roof_metal" if lod < 2 else "flat", prof, (*W(*TOW), Z(RING_TOP)),
              sides=16 if lod == 0 else 8, color=DOME, smooth=lod == 0)
    if lod == 0:
        for k in range(8):
            a = k * math.pi / 4
            pts = [(*W(TOW[0] + (rr - .02) * math.cos(a), TOW[1] + (rr - .02) * math.sin(a)), Z(RING_TOP) + hh + .02)
                   for (rr, hh) in prof]
            m.tube("roof_metal", pts, .035, 4, RIB)
        zc = Z(RING_TOP) + DOME_H
        m.tube("metal", [(*W(*TOW), zc - .05), (*W(*TOW), zc + 1.3)], .05, 6, GOLD)
        m.tube("metal", [(*W(TOW[0] - .28, TOW[1]), zc + .82), (*W(TOW[0] + .28, TOW[1]), zc + .82)], .04, 6, GOLD)
        m.tube("metal", [(*W(TOW[0] - .18, TOW[1]), zc + .48), (*W(TOW[0] + .18, TOW[1]), zc + .48)], .035, 5, GOLD)

    # ---- apse
    ap = [(W(NE + APSE_R * math.cos(t), VC + APSE_R * math.sin(t))) for t in
          np.linspace(0, 2 * math.pi, 18 if lod == 0 else 8, endpoint=False)]
    m.prism("plaster" if lod < 2 else "flat", ap, z0, Z(APSE_TOP), top=False, color=wc)
    if lod < 2:
        m.revolve("stone", [(APSE_R + .06, 0), (APSE_R + .06, 1.35)], (*W(NE, VC), z0), sides=18, color=PLINTH)
        m.revolve("plaster", [(APSE_R + .08, Z(APSE_TOP) - z0 - .5), (APSE_R + .08, Z(APSE_TOP) - z0 - .18)],
                  (*W(NE, VC), z0), sides=18, color=tc)
    m.revolve("roof_tile" if lod < 2 else "flat",
              [(APSE_R + .25, 0), (APSE_R - .9, .95), (APSE_R - 2.3, 1.85), (.05, 2.45)],
              (*W(NE, VC), Z(APSE_TOP)), sides=16 if lod == 0 else 8, color=rc)
    if lod == 0:
        m.tube("metal", [(*W(NE, VC), Z(APSE_TOP + 2.4)), (*W(NE, VC), Z(APSE_TOP + 4.0))], .03, 4, "#5a5f63")

    # ---- sacristy annex (south-east)
    m.box("plaster" if lod < 2 else "flat", (*W(27.4, 3.05), Z(3.4) - .3), (4.4, 3.7, 7.4), rot, wc, bottom=False)
    if lod < 2:
        m.box("stone", (*W(27.4, 3.05), Z(.7)), (4.5, 3.8, 1.4), rot, PLINTH, bottom=False)
        a0, a1, av, ar = 25.35, 29.45, 3.05, 1.85 + .2
        for s in (-1, 1):
            m.quad("roof_metal", (*W(a0, av + s * ar), Z(6.35)), (*W(a1, av + s * ar), Z(6.35)),
                   (*W(a1, av), Z(7.5)), (*W(a0, av), Z(7.5)), DOME)
        aw = Wall(W(a1, av - ar), W(a1, av + ar), 0, 0)  # gable ends hidden by box top; add small trim
        arch_win(m, Wall(W(25.4, 1.2), W(29.4, 1.2), z0, Z(6.9)), 1.55, gv + 2.2, .8, 1.6, lod, frame=tc, glass=GLASS)

    # ---- churchyard fence
    _fence(m, W, z0, _FENCE_SEGS, h=1.5, piers=(lod == 0))
    m.cover(b.id)


_FENCE_SEGS = [
    ((0.35, 0.35), (13.95, 0.35)), ((13.95, 0.35), (13.95, 4.95)),
    ((13.95, 4.95), (29.95, 4.95)), ((29.95, 4.95), (29.95, 19.55)),
    ((29.95, 19.55), (12.55, 19.55)), ((12.55, 19.55), (12.55, 23.85)),
    ((12.55, 23.85), (0.35, 23.85)), ((0.35, 0.35), (0.35, 2.4)), ((0.35, 21.8), (0.35, 23.85)),
]