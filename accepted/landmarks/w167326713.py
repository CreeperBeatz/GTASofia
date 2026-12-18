"""Дом на културата „Искър“, Красно село (бул. Кръстьо Пастухов 23).

A two-storey Stalinist-era house of culture (1950s): crimson-red plastered
block 54 x 31 m on a granite ashlar plinth, white eaves cornice with an
ornament frieze below, shallow dark-grey hipped roof. The boulevard front
(edge 2) carries a two-storey six-column Corinthian portico ~19 m wide with
an entablature whose red frieze carries the white name lettering
«ДОМ НА КУЛТУРАТА „ИСКЪР“», a dentil cornice, three arched doors, two arched
niche panels and small balustrades; broad concrete steps with granite
poster walls. The NE long side has arched ground-floor windows with Juliet
balustrades at the back half and a side entrance with an arched
«БИБЛИОТЕКА» canopy; the other sides get plain rectangular bays.

Params: wall_color (red plaster), accent (white trim), roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, rng
from parts.clutter import ac_unit

# ---- colours (muted, sun-faded)
RED = "#a63a33"          # crimson plaster, a little faded
RED2 = "#8e332d"         # darker red for the canopy
WHITE = "#e9e4d8"        # warm white trim
WHITE2 = "#d9d4c6"       # trim in shadow / frieze background
PLINTH = "#a49e92"       # granite ashlar
GRAN = "#9d9789"         # granite steps / cheek walls
CONC = "#b2ada2"         # concrete steps
ROOF = "#5a626a"         # dark grey hipped roof
GLASS = "#37424d"        # dark grey-blue glass
DOOR = "#43332a"         # dark brown doors
WOOD = "#6a4a32"         # library door brown
POST = ["#78828c", "#8b8f78", "#9a8e68", "#6f7f8c", "#8d7e6e"]

# ---- main heights above ground level (m)
PLINTH_H = 1.15          # top of granite plinth
EAVE = 7.5               # top of wall / cornice (b.height)
FRZ0, FRZ1 = 6.38, 6.92  # ornament frieze band
COR0, COR1 = 6.92, 7.24  # main cornice (red fascia band above, part of the roof edge)
S2 = 3.95                # storey-2 sill
WH2 = 1.85               # storey-2 window height
S1 = 1.2                 # storey-1 sill (side wings, above the plinth)
WH1 = 1.8
# ---- portico
COL_N = 1.35             # column axis, out from the facade
COL_OFF = [-8.75, -5.25, -1.75, 1.75, 5.25, 8.75]
STYLO = 0.75             # portico floor = top of steps
ENT0, ENT1 = 6.62, 6.98  # architrave
SBN0, SBN1 = 6.98, 7.78  # red sign band
PCOR0, PCOR1 = 7.78, 8.20
PC_W = 9.9               # portico half width

# ---- stroke lettering (serif-ish caps, stencil hand)
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.44, .93)), ((0, .5), (.44, .5)),
          ((.44, .5), (.44, 0)), ((0, 0), (.44, 0))],
    "Д": [((.1, .93), (.5, .93)), ((.1, .93), (.02, .18)), ((.5, .93), (.58, .18)),
          ((-.02, .18), (.62, .18)), ((.14, .18), (.14, 0)), ((.46, .18), (.46, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.42, .5)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, .93), (.5, .93)), ((0, .93), (.08, 0)), ((.5, .93), (.6, 0))],
    "Н": [((0, 0), (0, .93)), ((0, .46), (.58, .46)), ((.58, 0), (.58, .93))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)),
          ((0, .5), (.5, .5)), ((0, .5), (0, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .93), (.29, .47)), ((.58, .93), (.29, .47)), ((.33, .5), (.16, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((.44, 0), (.62, 0)),
          ((0, 0), (.44, 0))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "“": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
}
ADV = .74
NARROW = {"„": .34, "“": .34}
NAME = "ДОМ НА КУЛТУРАТА „ИСКЪР“"


def _adv(c):
    return NARROW.get(c, ADV)


def _text_w(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _shade(c, f):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(int(min(255, int(c[i:i + 2], 16) * f)) for i in (0, 2, 4))


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    """Straight line of stroke caps; u = left end, v = baseline (wall coords)."""
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS.get(ch, GLYPHS["О"]):
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


def sign_arc(m, w, cu, cv, R, s, h, color, n):
    """Letters standing on an arc of radius R about (cu, cv), centred on top."""
    tot = sum((.36 if c == " " else _adv(c)) for c in s) * h
    x = -tot / R / 2
    for ch in s:
        da = ((.36 if ch == " " else _adv(ch)) * h) / R
        th = x + da / 2
        x += da
        if ch == " ":
            continue
        st, ct = math.sin(th), math.cos(th)
        ox, oy = cu + R * st, cv + R * ct

        def P(ga, gb, ox=ox, oy=oy, st=st, ct=ct):
            return (ox + ga * h * ct + gb * h * st, oy - ga * h * st + gb * h * ct)
        for ga, gb in GLYPHS.get(ch, GLYPHS["О"]):
            _stroke(m, w, P(ga[0], ga[1]), P(gb[0], gb[1]), .13 * h, n, color)


# ------------------------------------------------------------------ helpers
def _expanded(ring, d):
    g = Polygon(ring).buffer(d, join_style=2)
    return list(g.exterior.coords)[:-1]


def _capital(m, x, y, z, color=WHITE):
    m.revolve("plaster", [(.36, 0), (.46, .1), (.58, .2), (.66, .3), (.62, .36)],
              (x, y, z), sides=12, color=color, smooth=False)
    m.box("plaster", (x, y, z + .42), (1.15, 1.15, .12), 0, color, bottom=False)


def _balustrade(m, w, u0, u1, v, n0, n1, color=WHITE, nb=6):
    """Juliet balustrade: rails + a row of small balusters, v = base level."""
    m.block("plaster", w, u0, v, u1 - u0, .12, n0, n1, color)
    m.block("plaster", w, u0, v + .8, u1 - u0, .1, n0, n1, color)
    for k in range(nb):
        uc = u0 + (u1 - u0) * (k + .5) / nb
        c = w.at(uc, v + .12, (n0 + n1) / 2)
        m.revolve("plaster", [(.06, 0), (.045, .3), (.07, .62)], c, sides=6, color=color, smooth=False)


def _fan(m, w, cu, vs, R, n, mat, color):
    """Semicircle fan (arch head) as a triangle fan."""
    aa = np.linspace(0, math.pi, 9)
    tri = []
    for i in range(8):
        tri += [w.at(cu, vs, n), w.at(cu + R * math.cos(aa[i]), vs + R * math.sin(aa[i]), n),
                w.at(cu + R * math.cos(aa[i + 1]), vs + R * math.sin(aa[i + 1]), n)]
    m.tri(mat, np.array(tri), None, color)


def _archivolt(m, w, cu, vs, R, color=WHITE):
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("plaster",
               w.at(cu + R * math.cos(ab[i]), vs + R * math.sin(ab[i]), .05),
               w.at(cu + (R + .17) * math.cos(ab[i]), vs + (R + .17) * math.sin(ab[i]), .05),
               w.at(cu + (R + .17) * math.cos(ab[i + 1]), vs + (R + .17) * math.sin(ab[i + 1]), .05),
               w.at(cu + R * math.cos(ab[i + 1]), vs + R * math.sin(ab[i + 1]), .05), color)


def _rect_win(m, w, u, v, wd, h, lod, r=None):
    """Rectangular window with white surround; the opening is cut by the caller."""
    if lod == 0:
        m.panel("glass", w, u + .08, v + .08, wd - .16, h - .16, -.15, GLASS)
        m.block("plaster", w, u, v, .1, h, .0, .07, WHITE)
        m.block("plaster", w, u + wd - .1, v, .1, h, .0, .07, WHITE)
        m.block("plaster", w, u, v + h - .12, wd, .12, .0, .07, WHITE)
        m.block("plaster", w, u, v, wd, .1, .0, .07, WHITE)
        m.block("plaster", w, u - .12, v - .06, wd + .24, .1, 0, .13, WHITE)
        if r and r.random() < .3:
            m.block("plaster", w, u + wd / 2 - .03, v + .1, .06, h - .2, .0, .05, WHITE)
    else:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)


def _arch_open(m, w, u, v, ww, rh, lod, kind, r=None, color=RED):
    """Arched opening drawn on a wall whose rectangular hole is already cut.
    v = bottom; the arch head (radius ww/2) rises above v+rh. kind: door|niche|win."""
    R = ww / 2
    cu = u + R
    vs = v + rh
    if lod == 0:
        g = -.16 if kind == "door" else -.09
        if kind == "niche":
            m.panel("plaster", w, u, v, ww, rh, g, WHITE)
            _fan(m, w, cu, vs, R, g, "plaster", WHITE)
            bw = ww * .62
            m.panel("plastic", w, cu - bw / 2, v + rh * .2, bw, rh * .85, g - .05,
                    POST[r.randrange(len(POST))])
        elif kind == "door":
            m.panel("door", w, u + .12, v, ww - .24, rh, g, DOOR)
            _fan(m, w, cu, vs, R - .12, g, "glass", GLASS)
        else:
            m.panel("glass", w, u + .1, v, ww - .2, rh, g, GLASS)
            _fan(m, w, cu, vs, R - .1, g, "glass", GLASS)
        _archivolt(m, w, cu, vs, R)
        m.block("plaster", w, u - .17, v, .17, rh, .02, .09, WHITE)
        m.block("plaster", w, u + ww, v, .17, rh, .02, .09, WHITE)
        m.block("plaster", w, u - .24, v - .07, ww + .48, .1, 0, .12, WHITE)
    else:
        m.panel("glass", w, u, v, ww, rh + R, .02, GLASS)


def _frieze_wave(m, w, v0, L, color):
    """A white wave ornament along the frieze band (cheap scroll pattern)."""
    period = .9
    n = max(6, int(L / (period / 6)))
    pts = []
    for k in range(n + 1):
        u = k * L / n
        pts.append((u, v0 + .11 * math.sin(2 * math.pi * u / period)))
    for k in range(n):
        a, b = pts[k], pts[k + 1]
        m.quad("plaster", w.at(a[0], a[1] - .05, .1), w.at(b[0], b[1] - .05, .1),
               w.at(b[0], b[1] + .05, .1), w.at(a[0], a[1] + .05, .1), color)


def _quad_out(m, mat, a, b, c, d, outv, color):
    """Quad a,b,c,d flipped so its normal faces outv."""
    p0, p1, p2 = (np.asarray(p, float) for p in (a, b, c))
    if np.dot(np.cross(p1 - p0, p2 - p0), outv) < 0:
        b, c = c, b
    m.quad(mat, a, b, c, d, color)


def _hip(m, ring, z, rise, ov, color, lod, fascia=None):
    """Shallow hipped roof on a rectangular ring."""
    if lod == 2:
        m.polygon("flat", _expanded(ring, ov), z, (), color)
        return
    e = _expanded(ring, ov)
    poly = Polygon(ring)
    rc = list(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    e0 = np.array(rc[1]) - np.array(rc[0]); e1 = np.array(rc[2]) - np.array(rc[1])
    lu = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    lu = lu / (np.hypot(*lu) or 1)
    lv = np.array([-lu[1], lu[0]])
    cen = np.array(poly.centroid.coords)[0]
    proj = (np.array(e) - cen) @ np.stack([lu, lv]).T
    umin, umax = proj[:, 0].min(), proj[:, 0].max()
    halfw = (proj[:, 1].max() - proj[:, 1].min()) / 2
    zridge = z + rise
    cA, cB, cC, cD = (umin, -halfw), (umin, halfw), (umax, halfw), (umax, -halfw)
    R0, R1 = (umin + halfw, 0), (umax - halfw, 0)
    up = np.array([0, 0, 1.0])

    def W3(uu, vv, zz):
        return (float(cen[0] + lu[0] * uu + lv[0] * vv), float(cen[1] + lu[1] * uu + lv[1] * vv), zz)
    # slopes
    _quad_out(m, "roof_metal", W3(*cB, z), W3(*cC, z), W3(*R1, zridge), W3(*R0, zridge),
              up + np.array([lv[0] * .3, lv[1] * .3, 0]), color)
    _quad_out(m, "roof_metal", W3(*cC, z), W3(*cB, z), W3(*R0, zridge), W3(*R1, zridge),
              up + np.array([-lv[0] * .3, -lv[1] * .3, 0]), color)
    # hips
    _quad_out(m, "roof_metal", W3(*cB, z), W3(*cA, z), W3(*R0, zridge), W3(*R0, zridge),
              up - np.array([lu[0] * .5, lu[1] * .5, 0]), color)
    _quad_out(m, "roof_metal", W3(*cC, z), W3(*cD, z), W3(*R1, zridge), W3(*R1, zridge),
              up + np.array([lu[0] * .5, lu[1] * .5, 0]), color)
    # fascia band under the eaves (painted like the wall in the photos)
    fc = fascia or _shade(color, .8)
    for (p, q, outv) in ((cA, cB, -lu), (cB, cC, lv), (cC, cD, lu), (cD, cA, -lv)):
        _quad_out(m, "roof_metal", W3(*p, z - .28), W3(*q, z - .28), W3(*q, z + .02), W3(*p, z + .02),
                  np.array([outv[0], outv[1], .15]), fc)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = b.ring
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    V = lambda h: gv + h                                  # height above ground -> wall v
    wc = P.get("wall_color") or RED
    tc = P.get("accent") or WHITE
    rc = P.get("roof_color") or ROOF

    ent = (b.entrances or [{}])[0]
    fe = ent.get("edge", 2)
    L = {i: Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))}
    Lf = L[fe]
    LF = Lf.L
    cu = LF / 2

    # ================= lod 2: flat massing only =================
    if lod == 2:
        m.prism("flat", R, z0, zg + EAVE, top=False, color=wc)
        m.prism("flat", _expanded(R, .06), z0, zg + PLINTH_H, top=False, color=PLINTH)
        m.prism("flat", _expanded(R, .3), zg + COR0, zg + COR1, top=False, color=tc)
        m.prism("flat", _expanded(R, .35), zg + COR1 - .02, zg + EAVE, top=False, color=_shade(wc, .85))
        m.block("flat", Lf, cu - PC_W, V(ENT0), 2 * PC_W, PCOR1 - ENT0, .3, 2.2, tc)
        m.block("flat", Lf, cu - PC_W, V(SBN0), 2 * PC_W, SBN1 - SBN0, .4, 2.0, wc)
        _hip(m, R, zg + EAVE, 2.5, .3, rc, 2, fascia=_shade(wc, .85))
        m.cover(b.id)
        return

    body = "plaster"

    # ---- plinth (granite ashlar) all around
    m.prism("stone", _expanded(R, .07), z0, zg + PLINTH_H, top=False, color=PLINTH)

    # ---- collect the openings, then cut them per wall
    open_map = {i: [] for i in range(len(R))}
    made = {i: [] for i in range(len(R))}

    def add_open(i, u, v, wd, h, tag):
        open_map[i].append(Opening(u, v, wd, h))
        made[i].append((u, v, wd, h, tag))

    # ---- front facade: wing windows + portico bays
    for uc in (cu - 12.2, cu + 12.2):
        add_open(fe, uc - .75, V(S1), 1.5, WH1, ("rect",))
        add_open(fe, uc - .75, V(S2), 1.5, WH2, ("rect",))
    kinds = ["niche", "door", "door", "door", "niche"]
    for k in range(5):
        mid = cu + (COL_OFF[k] + COL_OFF[k + 1]) / 2
        if kinds[k] == "niche":
            add_open(fe, mid - .75, V(STYLO), 1.5, 1.7, ("arch", "niche", mid))
        else:
            add_open(fe, mid - .85, V(STYLO), 1.7, 1.8, ("arch", "door", mid))
        add_open(fe, mid - .75, V(S2), 1.5, WH2, ("p2", mid))

    # ---- long sides: 16 bays; NE carries the library door + arched bays at the back
    ne, sw, bk = 1, 3, 0
    s_ne, s_sw, s_bk = L[ne].L / 16, L[sw].L / 16, L[bk].L / 9
    arch_bays = set(range(8, 13))
    for k in range(16):                                   # NE, bay 1 at the front corner
        u = L[ne].L - (k + .5) * s_ne
        bay = k + 1
        if bay == 6:
            add_open(ne, u - .8, V(1.0), 1.6, 2.4, ("lib", u))
            add_open(ne, u - .7, V(S2), 1.4, WH2, ("rect",))
        elif bay in arch_bays:
            add_open(ne, u - .65, V(S1), 1.3, 1.55, ("arch", "win", u))
            add_open(ne, u - .7, V(S2), 1.4, WH2, ("rect",))
        else:
            add_open(ne, u - .7, V(S1), 1.4, WH1, ("rect",))
            add_open(ne, u - .7, V(S2), 1.4, WH2, ("rect",))
    for k in range(16):                                   # SW: plain bays
        u = (k + .5) * s_sw
        add_open(sw, u - .7, V(S1), 1.4, WH1, ("rect",))
        add_open(sw, u - .7, V(S2), 1.4, WH2, ("rect",))
    for k in range(9):                                    # back: plain bays
        u = (k + .5) * s_bk
        add_open(bk, u - .7, V(S1), 1.4, WH1, ("rect",))
        add_open(bk, u - .7, V(S2), 1.4, WH2, ("rect",))

    for i in range(len(R)):
        if open_map[i]:
            m.wall(body, L[i], open_map[i], color=wc)

    # ---- fill the openings
    for i in range(len(R)):
        w = L[i]
        for (u, v, wd, h, tag) in made[i]:
            if tag[0] == "rect":
                _rect_win(m, w, u, v, wd, h, lod, r)
            elif tag[0] == "p2":
                _rect_win(m, w, u, v, wd, h, lod, r)
                m.block(body, w, u - .1, V(3.45), wd + .2, v - gv - 3.45, .0, .05, tc)
            elif tag[0] == "arch":
                _arch_open(m, w, u, v, wd, h - wd / 2, lod, tag[1], r, wc)
                if tag[1] == "win":
                    _balustrade(m, w, u - .8, u + .8, V(S1), 0, .45, WHITE, nb=8)
            elif tag[0] == "lib" and lod == 0:
                m.panel("door", w, u - .68, v + .05, 1.36, 2.3, -.12, WOOD)

    # ================= ornament =================
    # ---- main cornice + frieze band around the whole building
    for i in range(len(R)):
        w = L[i]
        m.block(body, w, -.02, V(FRZ0), w.L + .04, FRZ1 - FRZ0, .0, .07, tc)
        if lod == 0:
            _frieze_wave(m, w, V(FRZ0 + .27), w.L, _shade(WHITE2, .72))
        m.block(body, w, -.05, V(COR0), w.L + .1, COR1 - COR0, .0, .24, tc)

    # ---- portico ----
    f = Lf
    for uc in (cu + o for o in COL_OFF):
        c = f.at(uc, 0, COL_N)
        if lod == 0:
            m.revolve("plaster", [(.46, 0), (.5, .06), (.5, .16), (.42, .24), (.39, .6),
                                  (.36, 4.4), (.37, 5.2), (.4, 5.35)],
                      (c[0], c[1], zg + STYLO), sides=12, color=tc, smooth=False)
            _capital(m, c[0], c[1], zg + 6.10, tc)
        else:
            m.box("plaster", (c[0], c[1], zg + STYLO + (ENT0 - STYLO) / 2),
                  (.72, .72, ENT0 - STYLO), 0, tc, bottom=False)
    m.block(body, f, cu - PC_W, V(ENT0), 2 * PC_W, ENT1 - ENT0, .3, 2.0, tc)      # architrave
    m.block(body, f, cu - PC_W + .1, V(SBN0), 2 * PC_W - .2, SBN1 - SBN0, .4, 1.95, wc)  # sign band
    m.block(body, f, cu - PC_W, V(PCOR0), 2 * PC_W, PCOR1 - PCOR0, .3, 2.2, tc)   # cornice
    m.block(body, f, cu - PC_W - .1, V(PCOR1), 2 * PC_W + .2, .12, .2, 2.3, tc)   # cap
    if lod == 0:
        h = .62
        tw = _text_w(NAME, h)
        sign_text(m, f, cu - tw / 2, gv + SBN0 + .1, h, NAME, tc, 2.0)
        for k in (1, 3):
            mid = cu + (COL_OFF[k] + COL_OFF[k + 1]) / 2
            _balustrade(m, f, mid - 1.05, mid + 1.05, V(S2) - .03, .09, .5, tc, nb=9)
        mid = cu + (COL_OFF[2] + COL_OFF[3]) / 2
        m.block("plastic", f, mid - .65, V(2.95), 1.3, 1.0, .02, .12, "#d8d3c8")
        m.panel("plastic", f, mid - .55, V(3.05), 1.1, .8, .14, "#7a5a3a")
        m.panel("plastic", f, mid - .32, V(3.22), .64, .5, .15, "#a8894f")

    # ---- steps + granite poster walls + step cheeks
    if lod < 2:
        for k in range(6):
            m.block("concrete", f, cu - 8.0, 0, 16.0, gv + STYLO - .125 * k,
                    .3, 2.4 + .3 * (k + 1), CONC)
        if lod == 0:
            for sgn in (-1, 1):
                m.block("stone", f, cu + sgn * 8.0 - (.5 if sgn > 0 else 0), 0, .5,
                        gv + 1.35, 1.9, 3.4, GRAN)
                u0 = cu + sgn * 8.7 - (2.3 if sgn > 0 else 0)
                m.block("stone", f, u0, 0, 2.3, gv + 1.35, 2.7, 3.25, GRAN)
                for k in range(3):
                    pu = u0 + .3 + k * .68
                    m.block("plastic", f, pu, gv + .42, .6, .82, 3.25, 3.31, WHITE)
                    m.panel("plastic", f, pu + .05, gv + .48, .5, .7, 3.33,
                            POST[(k + (0 if sgn < 0 else 2)) % len(POST)])

    # ---- library canopy on the NE side
    if lod < 2:
        wn = L[ne]
        u = wn.L - 5.5 * s_ne
        R2, vs = 1.05, gv + 2.45
        ab = np.linspace(.12, math.pi - .12, 9)
        for i in range(8):
            m.quad("plaster",
                   wn.at(u + R2 * math.cos(ab[i]), vs + R2 * math.sin(ab[i]), .05),
                   wn.at(u + (R2 + .32) * math.cos(ab[i]), vs + (R2 + .32) * math.sin(ab[i]), .05),
                   wn.at(u + (R2 + .32) * math.cos(ab[i + 1]), vs + (R2 + .32) * math.sin(ab[i + 1]), .05),
                   wn.at(u + R2 * math.cos(ab[i + 1]), vs + R2 * math.sin(ab[i + 1]), .05), RED2)
        if lod == 0:
            ab2 = np.linspace(.05, math.pi - .05, 15)
            for i in range(14):                                   # white ribbon with the name
                m.quad("plaster",
                       wn.at(u + (R2 + .02) * math.cos(ab2[i]), vs + (R2 + .02) * math.sin(ab2[i]), .09),
                       wn.at(u + (R2 + .4) * math.cos(ab2[i]), vs + (R2 + .4) * math.sin(ab2[i]), .09),
                       wn.at(u + (R2 + .4) * math.cos(ab2[i + 1]), vs + (R2 + .4) * math.sin(ab2[i + 1]), .09),
                       wn.at(u + (R2 + .02) * math.cos(ab2[i + 1]), vs + (R2 + .02) * math.sin(ab2[i + 1]), .09), WHITE)
            sign_arc(m, wn, u, vs - .05, R2 + .08, "БИБЛИОТЕКА", .16, RED2, .13)
            m.block("stone", wn, u - 1.5, 0, .5, gv + 1.2, .1, .9, GRAN)
            m.block("stone", wn, u + 1.0, 0, .5, gv + 1.2, .1, .9, GRAN)
            for k in range(4):
                m.block("concrete", wn, u - 1.7, 0, 3.4, gv + .78 - .17 * k,
                        .8 + .3 * k, 1.1 + .32 * (k + 1), CONC)

    # ---- downpipes (galvanised grey, as in the photos)
    if lod < 2:
        pc = "#8b9096"
        for i in (fe, ne, sw, bk):
            w = L[i]
            us = [1.0, w.L - 1.0] if i == fe else [w.L * .25, w.L * .55, w.L * .85]
            for u in us:
                p = w.at(u, 0, .12)
                m.tube("metal_dark", [(p[0], p[1], zg + PLINTH_H), (p[0], p[1], zg + COR0)],
                       .07, 6, pc)

    # ---- roof + aerials
    _hip(m, R, zg + EAVE, 2.5, .35, rc, lod, fascia=_shade(wc, .85))
    if lod == 0:
        c = Polygon(R).centroid
        for (dx, dy), hh in [((-4, -2), 2.6), ((5, 3), 2.2), ((12, 0), 1.8)]:
            m.tube("metal_dark", [(c.x + dx, c.y + dy, zg + EAVE + 1.2),
                                  (c.x + dx, c.y + dy, zg + EAVE + 1.2 + hh)], .03, 4, "#777777")

    # ---- AC units
    if lod == 0:
        ac_unit(m, L[sw], L[sw].L * .18, V(S2 + WH2) - 2.7, r)
        ac_unit(m, L[ne], L[ne].L * .3, V(S2 + WH2) - 2.7, r)
        ac_unit(m, L[ne], L[ne].L * .62, V(S2 + WH2) - 2.7, r)

    m.cover(b.id)