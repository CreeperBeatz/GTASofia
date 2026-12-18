"""Факултет „Пожарна безопасност и защита на населението“, Пиротска 171.

A socialist-era institutional block (1970s): one five-storey L-fanged plan with
the three south fingers reaching towards бул. Тодор Александров and a stair-tower
bump rising slightly above the flat roof; warm light-grey plaster, stone plinth,
regular grid of brown-framed windows, string course, cornice and parapet round
a grey roof deck. The main entrance sits mid-way along the long Пиротска facade:
a two-pier porch with canopy, a dark-blue sign board with white letters
„ФАКУЛЕТ ПО ПОЖАРНА БЕЗОПАСНОСТ / И ЗАЩИТА НА НАСЕЛЕНИЕТО“, recessed double
doors with sidelights and transom; a smaller side door on the Инджe войвода
facade. A few AC units and downpipes break the rhythm.

Params: wall_color, roof_color (deck), sign_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening
from parts.windows import facade, window, _style, GLASS
from parts.clutter import ac_unit, downpipe

WALLC = "#d6cfbf"       # warm light-grey plaster
PLINTHC = "#8f8a80"     # grey stone base
CORNC = "#e2dccd"       # lighter band colour (string course, cornice)
DECKC = "#8f8d87"       # grey roof deck
CAPC = "#a5a099"        # parapet cap
SIGNC = "#20405f"       # dark blue sign board
LETTER = "#f0ede2"      # white letters
DOORC = "#4a3629"       # dark brown doors
FRAME = "#5c4936"       # brown window frames

# ---- plan in the local frame (u east-ish, v north-ish, min corner at 0), 16 pts
RING = [(0.00, 13.56), (13.11, 13.57), (13.13, 24.47), (22.61, 24.48), (22.59, 4.36),
        (26.94, 4.37), (26.93, 0.00), (31.81, 0.00), (31.81, 4.37), (35.46, 4.37),
        (35.48, 24.54), (43.34, 24.54), (43.33, 12.41), (56.91, 12.42), (56.95, 40.90),
        (0.03, 40.90)]
BUMP = [(26.93, 0.00), (31.81, 0.00), (31.81, 4.37), (26.94, 4.37)]
H, STOREY, NFLOOR = 18.4, 3.68, 5           # block height, storey, floors
BUMP_TOP = 19.6
SILL = 1.1                                   # ground-floor sill above ground
# edge index -> (ring i, ring i+1, tag): tag 'bump' rises to BUMP_TOP; the north
# facade (ring edge 14) is built as three segments A|B|C around the entrance.
EDGES = {i: (RING[i], RING[(i + 1) % 16], "bump" if i in (5, 6, 7) else "")
         for i in range(16) if i != 14}

# ---- stroke lettering (own stencil hand; copied into this standalone file)
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((0, .52), (.5, .52)),
          ((.5, .52), (.5, 0)), ((0, 0), (.5, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.42, .5)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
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
    "Щ": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93)),
          ((.58, 0), (.62, -.12)), ((.44, 0), (.44, -.12))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, ".": .34}
NAME1 = "ФАКУЛЕТ „ПОЖАРНА БЕЗОПАСНОСТ"
NAME2 = "И ЗАЩИТА НА НАСЕЛЕНИЕТО"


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
    """Local (u, v) frame on the plot's long axis; u east-ish, v north-ish."""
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


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    C, u, v = _frame(b.ring)
    rot = math.degrees(math.atan2(u[1], u[0]))
    W = lambda a, bb: tuple(C + u * a + v * bb)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or WALLC
    dc = P.get("roof_color") or DECKC
    sc = P.get("sign_color") or SIGNC

    # ---------------------------------------------------------- lod 2: far massing
    if lod == 2:
        m.prism("flat", [W(*p) for p in RING], z0, Z(H), color=wc)
        m.prism("flat", [W(*p) for p in BUMP], z0, Z(BUMP_TOP), color=wc)
        m.box("flat", (*W(28.5, 42.3), zg + 4.42), (10.6, 3.0, .24), rot, wc)
        m.box("flat", (*W(28.5, 40.98), Z(5.55)), (11.2, .16, 1.7), rot, sc)
        m.cover(b.id)
        return

    # ---------------------------------------------------------- the walls
    ws = {i: Wall(W(*p), W(*q), z0, Z(BUMP_TOP if t == "bump" else H))
          for i, (p, q, t) in EDGES.items()}
    Pe, Pw = W(56.95, 40.90), W(0.03, 40.90)
    L14 = math.hypot(Pw[0] - Pe[0], Pw[1] - Pe[1])
    npt = lambda t: (Pe[0] + (Pw[0] - Pe[0]) * t, Pe[1] + (Pw[1] - Pe[1]) * t)
    wA = Wall(npt(0), npt(25.45 / L14), z0, Z(H))
    wB = Wall(npt(25.45 / L14), npt(31.45 / L14), z0, Z(H))
    wC = Wall(npt(31.45 / L14), npt(1.0), z0, Z(H))

    for i, w in ws.items():
        tag = EDGES[i][2]
        if tag == "bump":
            facade(m, w, lod, r, "plaster", wc, NFLOOR, 1, STOREY, gv, ww=.9, style="brown")
        elif i == 13:
            facade(m, w, lod, r, "plaster", wc, NFLOOR, 9, STOREY, gv, sillh=SILL,
                   style="brown", door_bays=(4,))
        else:
            facade(m, w, lod, r, "plaster", wc, NFLOOR, max(1, round(w.L / 3.1)),
                   STOREY, gv, sillh=SILL, style="brown")
    # north facade segments A / C: the bay behind the sign board keeps floor 1 blank
    facade(m, wA, lod, r, "plaster", wc, NFLOOR, 8, STOREY, gv, sillh=SILL, style="brown",
           skip=lambda f, b: f == 1 and b == 7)
    facade(m, wC, lod, r, "plaster", wc, NFLOOR, 8, STOREY, gv, sillh=SILL, style="brown",
           skip=lambda f, b: f == 1 and b == 0)
    ops = [Opening(1.5, gv, 3.0, 2.8, .2)]
    ops += [Opening(2.2, gv + f * STOREY + SILL, 1.6, 1.7, .16) for f in range(2, NFLOOR)]
    m.wall("plaster", wB, ops, color=wc)
    if lod == 0:
        fs = {f: _style(r, "brown") for f in range(2, NFLOOR)}
        for f in range(2, NFLOOR):
            window(m, wB, 2.2, gv + f * STOREY + SILL, 1.6, 1.7, 0, fs[f], r,
                   sill=r.random() < .8, blind=r.random() < .2)

    # ---------------------------------------------------------- base, bands, parapet
    def plinth(w, gaps=()):
        segs, uu = [], 0.0
        for g0, g1 in sorted(gaps):
            if g0 > uu:
                segs.append((uu, g0))
            uu = max(uu, g1)
        if uu < w.L - .02:
            segs.append((uu, w.L))
        for (u0, u1) in segs:
            m.block("stone", w, u0, 0, u1 - u0, gv + .9, 0, .05, PLINTHC)

    for i, w in ws.items():
        bump = EDGES[i][2] == "bump"
        plinth(w, {13: [(13.1, 15.3)]}.get(i, ()))
        if not bump:
            m.block("plaster", w, 0, Z(4.58) - z0, w.L, .16, 0, .04, CORNC)      # string course
            m.block("plaster", w, 0, Z(17.9) - z0, w.L, .35, 0, .09, CORNC)      # cornice
            m.block("plaster", w, 0, Z(H) - z0, w.L, .75, -.3, .05, wc)          # parapet
            m.block("concrete", w, 0, Z(H + .75) - z0, w.L, .12, -.36, .11, CAPC)
        else:
            m.block("plaster", w, 0, Z(BUMP_TOP - .3) - z0, w.L, .3, 0, .11, CORNC)
            m.block("plaster", w, 0, Z(BUMP_TOP) - z0, w.L, .55, -.28, .05, wc)
            m.block("concrete", w, 0, Z(BUMP_TOP + .55) - z0, w.L, .12, -.34, .11, CAPC)
    for w, gaps in ((wA, ()), (wC, ()), (wB, [(1.3, 4.7)])):
        plinth(w, gaps)
        m.block("plaster", w, 0, Z(4.58) - z0, w.L, .16, 0, .04, CORNC)
        m.block("plaster", w, 0, Z(17.9) - z0, w.L, .35, 0, .09, CORNC)
        m.block("plaster", w, 0, Z(H) - z0, w.L, .75, -.3, .05, wc)
        m.block("concrete", w, 0, Z(H + .75) - z0, w.L, .12, -.36, .11, CAPC)

    # roof deck + bump cap + a bit of roof clutter
    m.polygon("concrete", [W(*p) for p in RING], Z(H), color=dc)
    m.polygon("concrete", [W(*p) for p in BUMP], Z(BUMP_TOP), color=dc)
    if lod == 0:
        for (au, av) in ((8.0, 33.0), (30.0, 31.0), (48.0, 34.0)):
            x, y = W(au, av)
            m.box("concrete", (x, y, Z(H) + .3), (.5, .5, .6), rot, "#9b968c")
            m.box("concrete", (x, y, Z(H) + .64), (.66, .66, .08), rot, CAPC)
        m.box("concrete", (*W(17.0, 35.0), Z(H + .45)), (1.6, 1.2, .9), rot, "#9b968c")
        m.box("concrete", (*W(44.0, 20.0), Z(H + .45)), (1.2, 1.2, .9), rot, "#9b968c")
        m.panel("glass", ws[6], ws[6].L / 2 - .4, Z(18.15) - z0, .8, .95, .02, GLASS)

    # ---------------------------------------------------------- main entrance (north)
    cu = 3.0                                   # door centre on segment B (wall u)
    for s in (-1, 1):                          # piers + canopy + sign board
        m.box("plaster", (*W(28.5 + s * 4.6, 43.15), zg + 2.15), (.6, .6, 4.3), rot, "#c9c3b4")
    m.box("concrete", (*W(28.5, 42.3), zg + 4.42), (10.6, 3.0, .24), rot, "#c9c3b4")
    m.box("plastic", (*W(28.5, 43.72), zg + 4.32), (10.6, .14, .44), rot, sc)     # blue fascia
    m.box("plastic", (*W(28.5, 40.98), Z(5.55)), (11.2, .16, 1.7), rot, sc)       # sign board
    if lod == 0:
        tw = Wall(Pe, Pw, z0, Z(7.5))          # letters on the sign board
        w1 = _text_width(NAME1, .44)
        sign_text(m, tw, cu + 25.45 - w1 / 2, Z(5.78) - z0, .44, NAME1, LETTER, .18)
        w2 = _text_width(NAME2, .37)
        sign_text(m, tw, cu + 25.45 - w2 / 2, Z(5.02) - z0, .37, NAME2, LETTER, .18)
        # stone surround, recessed doors, sidelights, transom
        m.block("stone", wB, cu - 1.68, gv, .18, 3.0, 0, .07, "#c9c3b4")
        m.block("stone", wB, cu + 1.5, gv, .18, 3.0, 0, .07, "#c9c3b4")
        m.block("stone", wB, cu - 1.68, gv + 3.0, 3.36, .18, 0, .07, "#c9c3b4")
        m.panel("door", wB, cu - 1.44, gv, 1.39, 2.45, -.1, DOORC)
        m.panel("door", wB, cu + .05, gv, 1.39, 2.45, -.1, "#523c2d")
        m.block("metal_dark", wB, cu - .05, gv, .1, 2.45, -.13, -.02, "#2e2620")
        m.panel("glass", wB, cu - 1.44, gv + 2.5, 2.88, .24, -.08, GLASS)
        m.panel("glass", wB, cu - 1.44, gv, .3, 2.45, -.08, GLASS)
        m.panel("glass", wB, cu + 1.14, gv, .3, 2.45, -.08, GLASS)
    else:
        m.panel("door", wB, cu - 1.5, gv, 3.0, 2.8, .02, "#3a3f45")

    # ---------------------------------------------------------- side door (east, Инджe войвода)
    we = ws[13]
    if lod == 0:
        m.block("stone", we, 13.16, gv, .18, 2.8, 0, .07, "#c9c3b4")
        m.block("stone", we, 15.14, gv, .18, 2.8, 0, .07, "#c9c3b4")
        m.block("stone", we, 13.16, gv + 2.8, 2.16, .18, 0, .07, "#c9c3b4")
        m.panel("door", we, 13.44, gv, 1.6, 2.5, -.1, DOORC)
        m.panel("glass", we, 13.44, gv + 2.5, 1.6, .22, -.08, GLASS)
        m.box("concrete", (*W(57.5, 26.66), Z(3.06)), (1.3, 2.4, .12), rot, "#b8b3a8")
    else:
        m.panel("door", we, 13.34, gv, 1.8, 2.6, .02, "#3a3f45")

    # ---------------------------------------------------------- a few irregularities (lod 0)
    if lod == 0:
        for i in (3, 9, 11, 13):
            w = ws[i]
            for f in (1, 2, 3):
                if r.random() < .3:
                    ac_unit(m, w, .8 + r.random() * (w.L - 1.6), gv + f * STOREY + 2.95, r)
        for w, us in ((wA, (.5,)), (wC, (wC.L - .5,)), (we, (we.L - .5,))):
            for uu in us:
                downpipe(m, w, uu, gv + .2, Z(17.85) - z0)

    m.cover(b.id)