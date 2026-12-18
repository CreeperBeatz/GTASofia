"""Institute of Electrochemistry and Energy Systems "Academician Evgeni Budevski" (IEEEA-BAS),
bul. "Acad. Georgi Bonchev" 10, cell c41_07.

A Bulgarian Academy of Sciences research block of the same campus family as the
IICT slab next to it (block 2): six storeys, 21.9 m eaves, 3.65 m storeys, flat
roof behind a plaster parapet with a thin dark coping. The footprint is a chevron
bent at the street corner (a 41.5 m wing on the south-west, a 52.2 m wing on the
south-east, the north-east wing with a notched court), so the massing - not a
tower - is the landmark. Facade: sun-faded warm-grey plaster, a concrete plinth,
a thin string course at every floor line, punched window units ~2.4 x 1.7 m with
white frames and sills in 3.2 m bays, taller darker glazing at the ground floor,
a few AC units and dishes. The main entrance on the south-west street facade is
a projecting plaster portal with a recessed glass door, a canopy and the
institute name in dark lettering on the portal:
    ИНСТИТУТ ПО / ЕЛЕКТРОХИМИЯ И / ЕНЕРГИЙНИ СИСТЕМИ / АКАДЕМИК ЕВГЕНИ БУДЕВСКИ

Params: wall_color, roof_color, sign."""
import math
from ks import Wall, Opening, rng, ground
from parts.windows import window
from parts.clutter import ac_unit, satellite
from parts.roofs import flat_roof

# ------------------------------------------------------------------ palette (muted, sun-faded, cool campus grey)
WALL = "#d4d3ca"          # cool sun-faded plaster
JOINT = "#b0b0a7"         # string course / plinth shade
PLINTH = "#96968e"        # concrete plinth
BASE = "#5c6164"          # graphite-painted ground floor, like the campus siblings
BASE_FR = "#3f4448"       # dark ground-floor window frames
GLASS = "#5d7078"
GLASS_D = "#39434b"
FRAME = "#e9e7e0"
SILL = "#d6d6ce"
CANOPY = "#abaca3"
COPING = "#565a5e"
DECK = "#6b6862"
CURTAIN = "#d8d3c6"       # off-white curtain behind some windows
SIGN_TX = "#43474b"

STOREY = 3.65
BAY = 3.2
WW, WH, SILL_H = 2.4, 1.7, 1.0
GW, GH, GSILL = 2.4, 2.3, 0.75
ENT_EDGE = 1
ENT_U = 21.0
PORT_W, PORT_OUT, PORT_TOP = 6.5, 1.2, 4.6

SIGN1 = ["ИНСТИТУТ ПО", "ЕЛЕКТРОХИМИЯ И", "ЕНЕРГИЙНИ СИСТЕМИ"]
SIGN2 = "АКАДЕМИК ЕВГЕНИ БУДЕВСКИ"

# ------------------------------------------------------------------ stroke lettering (Cyrillic caps)
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((.42, .93), (.42, .55)), ((0, .55), (.42, .55)),
          ((0, .55), (.48, .55)), ((.48, .55), (.48, .06)), ((.48, .06), (0, .06))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.50, .93))],
    "Д": [((0, .10), (.55, .10)), ((.06, .10), (.06, .93)), ((.49, .10), (.49, .93)), ((.06, .93), (.49, .93)), ((.02, .10), (.02, 0)), ((.53, .10), (.53, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, 0), (.59, .93))],
    "Й": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, 0), (.59, .93)), ((.14, 1.02), (.295, .90)), ((.45, 1.02), (.295, .90))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "М": [((0, 0), (0, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93)), ((.59, .93), (.59, 0))],
    "Н": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, .46)), ((.59, .46), (0, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14)), ((.30, .30), (.10, .30)), ((.10, .30), (.02, 0))],
    "Х": [((0, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Я": [((.44, 0), (.44, .93)), ((.10, .93), (.44, .93)), ((.10, .93), (.10, .52)), ((.10, .52), (.44, .52)), ((.10, .52), (0, 0))],
}


def _shade(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _text_width(s, h):
    adv = sum((.40 if c == " " else .80) * h for c in s[:-1])
    return adv + .62 * h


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
            x += .40 * h
            continue
        for a, b in GLYPHS.get(ch, GLYPHS["О"]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .12 * h, n, color)
        x += .80 * h


def _complement(spans, a, b):
    spans = sorted(spans)
    out, cur = [], a
    for lo, hi in spans:
        lo, hi = max(lo, a), min(hi, b)
        if lo >= hi:
            continue
        if lo > cur:
            out.append((cur, lo))
        cur = max(cur, hi)
    if cur < b:
        out.append((cur, b))
    return out


# ------------------------------------------------------------------ facade
def _face(m, w, e, ctx):
    lod, r = ctx["lod"], ctx["r"]
    vg, levels = ctx["vg"], ctx["levels"]
    col = ctx["col"]
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else "plaster", w, color=col)
        return
    n = max(1, round(w.L / BAY))
    bay = w.L / n
    ww = min(WW, bay - .8)
    floors = []
    for f in range(levels):
        zf = vg + f * STOREY
        wu, vh, vs = (GW, GH, GSILL) if f == 0 else (ww, WH, SILL_H)
        fl = []
        for k in range(n):
            uc = (k + .5) * bay
            if f == 0 and ctx.get("ent_w") is w and abs(uc - ENT_U) < 2.8:
                continue                                          # the entrance portal takes this bay
            fl.append((uc - wu / 2, zf + vs, uc + wu / 2, zf + vs + vh, f))
        floors.append(fl)
    allr = [(a, b, c, d) for fl in floors for a, b, c, d, f in fl]
    if ctx.get("ent_w") is w:
        eu = ENT_U
        allr.append((eu - 2.3, vg, eu + 2.3, vg + 3.0))
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    ops = [Opening(a, b, c - a, d - b, depth=.30) for a, b, c, d in allr]
    m.wall("plaster", w, ops, color=col)
    bh = STOREY - .30                                    # graphite ground-floor base band
    gt, gb = vg + GSILL, vg + GSILL + GH                 # bottom / top of the ground window strip
    wspans = [(a, c) for fl in floors for a, b, c, d, f in fl if f == 0]
    if ctx.get("ent_w") is w:
        wspans.append((ENT_U - 2.3, ENT_U + 2.3))
    for a, bb in _complement(wspans, 0., w.L):           # piers between the ground windows
        if bb - a > .05:
            m.panel("plaster", w, a, gt, bb - a, gb - gt, .02, BASE)
    below = [(ENT_U - 2.3, ENT_U + 2.3)] if ctx.get("ent_w") is w else []
    for a, bb in _complement(below, 0., w.L):            # strip below the windows (not at the door)
        if bb - a > .05:
            m.panel("plaster", w, a, vg, bb - a, GSILL, .02, BASE)
    m.panel("plaster", w, 0, gb, w.L, vg + bh - gb, .02, BASE)   # strip above the windows
    if lod:
        for f in range(1, levels):
            zf = vg + f * STOREY
            m.panel("glass", w, .3, zf + SILL_H - .05, w.L - .6, min(WH + .1, STOREY - 1.0), .03, GLASS)
            m.panel("plaster", w, 0, zf + STOREY - .18, w.L, .18, .05, _shade(col, .90))   # string course
        m.panel("plaster", w, 0, vg - .55, w.L, .55, .03, PLINTH)
        return
    for f in range(1, levels):                                                 # string course at every floor
        zf = vg + f * STOREY
        m.panel("plaster", w, 0, zf + STOREY - .18, w.L, .18, .05, _shade(col, .90))
    for fl in floors:
        for a, b, c, d, f in fl:
            if f == 0:
                _ground_win(m, w, a, b, c - a, d - b)
                if r.random() < .12:                                           # AC clusters at the base
                    ac_unit(m, w, (a + c) / 2 - .4, b - .60, rng(ctx["bid"], "acg", round(a * 7, 1)))
            else:
                rr = rng(ctx["bid"], "win", round(a * 7, 1), round(b, 1))
                st = rr.choice(("white",) * 8 + ("brown", "dark"))             # a few replaced frames
                window(m, w, a, b, c - a, d - b, 0, style=st, r=rr)
                if rr.random() < .18:                                         # curtain half down
                    m.panel("fabric", w, a + .10, b + (d - b) * .42, c - a - .20, (d - b) * .52, -.055, CURTAIN)
                if r.random() < .14:
                    ac_unit(m, w, (a + c) / 2 - .4, b - .60, rng(ctx["bid"], "ac", round(a * 7, 1)))
    if w.L > 25:
        satellite(m, w, w.L * .2, vg + STOREY + .5, rng(ctx["bid"], "dish"))
    m.panel("plaster", w, 0, vg - .55, w.L, .55, .03, PLINTH)


def _ground_win(m, w, u, v, wd, h):
    """Ground-floor window on the graphite base: dark glass, dark slim frame, sill."""
    m.panel("glass", w, u, v, wd, h, -.14, GLASS_D)
    f = .07
    m.panel("metal_dark", w, u, v, wd, f, .045, BASE_FR)
    m.panel("metal_dark", w, u, v + h - f, wd, f, .045, BASE_FR)
    m.panel("metal_dark", w, u, v, f, h, .045, BASE_FR)
    m.panel("metal_dark", w, u + wd - f, v, f, h, .045, BASE_FR)
    m.panel("metal_dark", w, u + wd / 2 - .03, v, .06, h, .045, BASE_FR)
    for k in (1, 2):                                            # security grille bars
        m.panel("metal_dark", w, u + wd * k / 3 - .02, v + f, .04, h - 2 * f, .045, BASE_FR)
    m.panel("concrete", w, u - .06, v - .06, wd + .12, .06, .06, SILL)


# ------------------------------------------------------------------ roof
def _roof(m, b, z1, lod, col):
    # shared kit: two-tone deck with seam strips, gravel margin, parapet + cap,
    # stair house, vents, aerials, AC units, solar heaters
    flat_roof(m, b, z1, lod, rng(b.id, "roof"), parapet=.55, color=DECK)


# ------------------------------------------------------------------ entrance portal (edge 1)
def _entrance(m, w, lod, ctx):
    vg = ctx["vg"]
    if lod == 2:
        return
    u0, u1 = ENT_U - PORT_W / 2, ENT_U + PORT_W / 2
    # projecting plaster portal
    pw = w.sub(u0, u1, None, w.z0 + vg + PORT_TOP, PORT_OUT)
    for uu, order in ((u0, (0, 3, 2, 1)), (u1, (0, 1, 2, 3))):
        pts = [w.at(uu, vg, 0.), w.at(uu, vg, PORT_OUT), w.at(uu, vg + PORT_TOP, PORT_OUT), w.at(uu, vg + PORT_TOP, 0.)]
        m.quad("plaster", *[pts[i] for i in order], color=_shade(ctx["col"], .96))
    pts = [w.at(u0, PORT_TOP, 0.), w.at(u1, PORT_TOP, 0.), w.at(u1, PORT_TOP, PORT_OUT), w.at(u0, PORT_TOP, PORT_OUT)]
    m.quad("concrete", pts[0], pts[3], pts[2], pts[1], color=CANOPY)     # soffit facing down
    # recessed glass door in the portal front
    gwd, gh = 4.4, 2.6
    gu = (PORT_W - gwd) / 2
    m.wall("plaster", pw, [Opening(gu, vg, gwd, gh, depth=.5)], color=_shade(ctx["col"], .96))
    g = -.45
    m.panel("glass", pw, gu + .05, vg + .05, gwd - .10, gh - .10, g, GLASS)
    F = []

    def bar(a0, b0, a1, b1):
        F.append((pw.at(a0, b0, g + .04), pw.at(a1, b0, g + .04), pw.at(a1, b1, g + .04), pw.at(a0, b1, g + .04)))
    bar(gu + .02, vg + .02, gu + gwd - .02, vg + .08)
    bar(gu + .02, vg + gh - .08, gu + gwd - .02, vg + gh - .02)
    bar(gu + .02, vg + .02, gu + .08, vg + gh - .02)
    bar(gu + gwd - .08, vg + .02, gu + gwd - .02, vg + gh - .02)
    for x in (ENT_U - 1.1, ENT_U + 1.1):
        bar(x - .03, vg + .08, x + .03, vg + 2.15)
    bar(ENT_U - .03, vg + .08, ENT_U + .03, vg + 2.15)
    bar(gu + .08, vg + 2.15, gu + gwd - .08, vg + 2.21)
    m.tri("metal_dark", [q for quad in F for q in (quad[0], quad[1], quad[2], quad[0], quad[2], quad[3])], color="#3c4147")
    # canopy over the door
    m.block("concrete", pw, gu - .6, vg + gh + .15, gwd + 1.2, .20, -.02, PORT_OUT - .02, CANOPY)
    # the name on the portal front, four lines, top-to-bottom reading order,
    # all above the canopy so the street view never hides a line
    for s, vb in zip(SIGN1, (4.14, 3.82, 3.50)):
        tw = _text_width(s, .26)
        sign_text(m, pw, (PORT_W - tw) / 2, vg + vb, .26, s, SIGN_TX, .03)
    tw = _text_width(SIGN2, .22)
    sign_text(m, pw, (PORT_W - tw) / 2, vg + 3.14, .22, SIGN2, SIGN_TX, .03)
    # landing down to the terrain
    E = w.at(ENT_U, 0., PORT_OUT / 2)
    gz = ground(E[0], E[1])
    top = ctx["zgw"] - .05
    if top > gz - .2:
        m.box("concrete", (E[0], E[1], (top + gz - .25) / 2), (PORT_W + 1.0, 2.6, max(.3, top - (gz - .25))), w.angle, CANOPY)


# ------------------------------------------------------------------ entry point
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    ring = [tuple(p) for p in b.ring]
    ctx = dict(lod=lod, r=r, vg=b.zg - b.z0, zgw=b.zg, levels=b.levels, col=col, bid=b.id)
    E = {e["i"]: e for e in (b.edges or [])}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1)
        if i == ENT_EDGE and E.get(i, {}).get("party", 0) < .5:
            ctx["ent_w"] = w
        _face(m, w, E.get(i), ctx)
    _entrance(m, Wall(ring[ENT_EDGE], ring[(ENT_EDGE + 1) % len(ring)], b.z0, b.z1), lod, ctx)
    _roof(m, b, b.z1, lod, col)
    return m