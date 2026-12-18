"""Nuclear Regulatory Agency of Bulgaria (Агенция за ядрено регулиране),
бул. Шипченски проход 69, cell c42_07 (region r4_0), north of the BAS Academic Town.

The real building (OSM: 9 storeys, 38.9 x 16 m parallelogram plan, 3.6 m storeys,
32.4 m eaves, flat roof; a government office block in the same 1970-80s slab family
as the neighbouring BAS institutes, cf. cityphotos w119668703_1.jpg): cool grey
prefabricated panels read as horizontal bands - window rows with white frames and
blue-grey glass on 3.2 m bays, a grey spandrel band and a thin shadow joint between
the rows; darker ground floor with office glazing and a grey plinth. Stair wells read
as slightly projecting bays at the ends of the back face. The north-east long edge
(party 0.92) is a plain shared wall. Entrance on the south-east long face (edge 2,
the "Иван Димитров-Куклата" side): recessed glass portal under a steel canopy, landing
and steps, the agency name in dark lettering on the spandrel above, a flag pole beside
it. No invented logo: name lettering only.

Params: wall_color, roof_color, sign (name text)."""
import math
from ks import Wall, Opening, ground, rng
from arch.utility import _tint
from parts.windows import window
from parts.clutter import ac_unit, satellite, vent, downpipe

# ------------------------------------------------------------------ palette (cool muted greys)
WALL = "#ced1cb"          # cool grey cladding panels
BAND = "#a9ada7"          # spandrel band between window rows
JOINT = "#6f736e"         # thin shadow joint at each floor
PLINTH = "#8b8e87"        # ground-floor band
PLINTH_D = "#6f726c"      # darker base: piers and kick under the office glazing
CURTAIN = "#c9c6b8"       # half-down fabric blind behind the glass
GLASS = "#5a6d78"         # blue-grey sky-reflecting glass
SHOPGL = "#45525b"        # dark ground-floor office glass
FRAME = "#e6e4dc"         # white window frames
SILL = "#d4d2ca"
CANOPY = "#7e8385"        # steel canopy
COPING = "#54585c"
DECK = "#585b58"          # bitumen roof deck
SIGN_TX = "#3e4246"       # dark grey lettering
ENT_EDGE = 2
ENT_U = 19.42             # centre of the 38.84 m edge

STOREY = 3.6
BAY = 3.2
WW, WH, SILL_H = 2.0, 1.85, 0.85     # upper-floor window
BAND_H = 1.2                          # spandrel band height
PROJ_W, PROJ_D = 3.4, 0.9             # stair-well projection: width, stand-off
EW, EH = 4.2, 3.0                     # entrance portal

SIGN = "АГЕНЦИЯ ЗА ЯДРЕНО РЕГУЛИРАНЕ"

# stair-well projections per edge: [(u0, u1)] in wall-local u
PROJS = {0: [(2.0, 2.0 + PROJ_W), (38.83 - 2.0 - PROJ_W, 38.83 - 2.0)]}

# ------------------------------------------------------------------ stroke lettering (Cyrillic caps)
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.50, .93))],
    "Д": [((0, .10), (.55, .10)), ((.06, .10), (.06, .93)), ((.49, .10), (.49, .93)), ((.06, .93), (.49, .93)), ((.02, .10), (.02, 0)), ((.53, .10), (.53, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "З": [((.52, .90), (.30, 1.0)), ((.30, 1.0), (.10, .98)), ((.10, .98), (0, .80)),
          ((0, .80), (.10, .62)), ((.10, .62), (.45, .50)), ((.45, .50), (.55, .30)),
          ((.55, .30), (.42, .10)), ((.42, .10), (.10, .02)), ((.10, .02), (0, .16))],
    "И": [((0, 0), (0, .93)), ((0, .93), (.59, 0)), ((.59, 0), (.59, .93))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Н": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, .46)), ((.59, .46), (0, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14)), ((.30, .30), (.10, .30)), ((.10, .30), (.02, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Я": [((.44, 0), (.44, .93)), ((.10, .93), (.44, .93)), ((.10, .93), (.10, .52)), ((.10, .52), (.44, .52)), ((.10, .52), (0, 0))],
}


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


# ------------------------------------------------------------------ facade
def _complement(spans, a, b):
    """[a,b] minus the union of (lo,hi) spans, as list of (lo,hi)."""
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


def _face(m, w, e, ctx):
    lod, r = ctx["lod"], ctx["r"]
    vg, levels = ctx["vg"], ctx["levels"]
    col = ctx["col"]
    if w.L < 1.2 or (e and e.get("party", 0) > .5):
        m.wall("flat" if lod == 2 else "concrete_panel", w, color=col)
        return
    n = max(1, round(w.L / BAY))
    bay = w.L / n
    ww = min(WW, bay - .9)
    projs = ctx.get("projs", {}).get(ctx.get("edge_i", -1), [])
    is_ent = ctx.get("ent") is not None and w is ctx["ent_w"]
    # upper-floor window rects, and the ground-floor office glazing rects
    ups, gnd = [], []
    for f in range(1, levels):
        zf = vg + f * STOREY
        for k in range(n):
            uc = (k + .5) * bay
            if any(p0 - .2 < uc < p1 + .2 for p0, p1 in projs):
                continue
            ups.append((uc - ww / 2, zf + SILL_H, uc + ww / 2, zf + SILL_H + WH))
    gw = min(2.4, bay - .7)
    for k in range(n):
        uc = (k + .5) * bay
        if any(p0 - .3 < uc < p1 + .3 for p0, p1 in projs):
            continue
        if is_ent and abs(uc - ctx["ent"]) < 2.6:
            continue
        gnd.append((uc - gw / 2, vg + .45, uc + gw / 2, vg + 2.85))
    allr = ups + gnd
    if is_ent:
        eu = ctx["ent"]
        allr.append((eu - EW / 2, vg, eu + EW / 2, vg + EH))
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    ops = [Opening(a, b, c - a, d - b, depth=.30) for a, b, c, d in allr]
    m.wall("concrete_panel", w, ops, color=col)
    if lod:
        # far: one glass strip per floor + plinth, no bands or joints
        m.panel("glass_shop", w, .3, vg + .45, w.L - .6, 2.4, .03, SHOPGL)
        for f in range(1, levels):
            zf = vg + f * STOREY
            m.panel("glass", w, .3, zf + SILL_H - .05, w.L - .6, WH + .1, .03, GLASS)
        m.panel("concrete_panel", w, 0, vg - .55, w.L, .55, .03, PLINTH)
        return
    # ---- banded facade: spandrel band + shadow joint between the window rows
    for f in range(1, levels - 1):
        zf = vg + f * STOREY
        m.panel("concrete_panel", w, .05, zf + SILL_H + WH + .02, w.L - .1, BAND_H, .025, BAND)
        m.panel("concrete_panel", w, .05, zf + SILL_H + WH + .02 + BAND_H + .05, w.L - .1, .06, .03, JOINT)
    for a, b, c, d in ups:
        rr = rng(ctx["bid"], "win", round(a * 7, 1), round(b, 1))
        st = rr.choice(("white",) * 9 + ("brown", "dark"))     # a few replaced frames
        window(m, w, a, b, c - a, d - b, 0, style=st, r=rr)
        if rr.random() < .14:                                  # curtain half down behind the glass
            m.panel("fabric", w, a + .10, b + (d - b) * .45, c - a - .20, (d - b) * .50, -.055, CURTAIN)
        if rr.random() < .08:
            ac_unit(m, w, (a + c) / 2 - .4, b - .6, rng(ctx["bid"], "ac", round(a * 7, 1)))
    for a, b, c, d in gnd:
        _office_glaze(m, w, a, b, c - a, d - b)
    # darker base: piers and the kick band under the office glazing read as a stone plinth
    excl = [(a - .02, c + .02) for a, b, c, d in gnd]
    if is_ent:
        excl.append((ctx["ent"] - EW / 2 - .02, ctx["ent"] + EW / 2 + .02))
    for a, b in _complement(excl, .05, w.L - .05):
        if b - a > .1:
            m.panel("concrete_panel", w, a, vg + .45, b - a, 2.40, .02, PLINTH_D)
    kick = _complement([(ctx["ent"] - EW / 2, ctx["ent"] + EW / 2)] if is_ent else [], .05, w.L - .05)
    for a, b in kick:
        if b - a > .1:
            m.panel("concrete_panel", w, a, vg, b - a, .45, .02, PLINTH_D)
    _streaks(m, w, rng(ctx["bid"], "streak", round(w.p[0], 1)), col, vg, levels)
    if w.L > 30:
        satellite(m, w, w.L * .15, vg + 3 * STOREY + .4, rng(ctx["bid"], "dish", round(w.p[0], 1)))
    # plinth at the bottom of the wall
    m.panel("concrete_panel", w, 0, vg - .55, w.L, .55, .03, PLINTH)
    if w.L >= 10:
        downpipe(m, w, .35, vg - .4, vg + STOREY * (levels - 1) - .3)


def _streaks(m, w, r, col, vg, levels):
    """Rain-washed streaks under the eaves: the wall stops looking factory-clean."""
    vtop = vg + levels * STOREY
    for _ in range(r.randint(2, 4)):
        pw = r.uniform(.08, .20)
        hgt = r.uniform(.40, .70)
        pu = r.uniform(.2, max(.3, w.L - .2 - pw))
        m.panel("concrete_panel", w, pu, vtop - .05 - hgt, pw, hgt, .045, _tint(col, r.uniform(.80, .90)))


def _office_glaze(m, w, u, v, wd, h):
    """Ground-floor office window: recessed dark glass, slim white frame, pier between."""
    m.panel("glass_shop", w, u, v, wd, h, -.12, SHOPGL)
    f = .06
    m.panel("pvc", w, u, v, wd, f, .02, FRAME)
    m.panel("pvc", w, u, v + h - f, wd, f, .02, FRAME)
    m.panel("pvc", w, u, v, f, h, .02, FRAME)
    m.panel("pvc", w, u + wd - f, v, f, h, .02, FRAME)
    for k in range(1, max(2, int(round(wd / 1.2)))):
        um = u + wd * k / max(2, int(round(wd / 1.2)))
        m.panel("pvc", w, um - .03, v, .06, h, .02, FRAME)
    m.panel("concrete", w, u - .06, v - .06, wd + .12, .06, .05, SILL)


# ------------------------------------------------------------------ stair-well projection
def _proj(m, w, u0, u1, ctx):
    """A slightly projecting stair-well bay: solid box + its own small windows."""
    lod, vg, levels = ctx["lod"], ctx["vg"], ctx["levels"]
    if lod >= 2:
        return
    col = _tint(ctx["col"], 1.02)
    vt = vg + levels * STOREY + .50         # top of the projection = parapet top
    m.block("plaster", w, u0, vg - .6, u1 - u0, vt - (vg - .6), -.05, PROJ_D, col)
    if lod:
        return
    for f in range(1, levels):
        v = vg + f * STOREY + 1.0
        pw, ph = 1.0, 1.4
        uc = (u0 + u1) / 2
        m.panel("glass", w, uc - pw / 2, v, pw, ph, PROJ_D - .10, GLASS)
        fr = .06
        m.panel("pvc", w, uc - pw / 2, v, pw, fr, PROJ_D - .08, FRAME)
        m.panel("pvc", w, uc - pw / 2, v + ph - fr, pw, fr, PROJ_D - .08, FRAME)
        m.panel("pvc", w, uc - pw / 2, v, fr, ph, PROJ_D - .08, FRAME)
        m.panel("pvc", w, uc + pw / 2 - fr, v, fr, ph, PROJ_D - .08, FRAME)
        m.panel("pvc", w, uc - .03, v, .06, ph, PROJ_D - .08, FRAME)
        m.panel("concrete", w, uc - pw / 2 - .05, v - .05, pw + .1, .05, PROJ_D - .06, SILL)
    m.block("metal_dark", w, u0 - .04, vt, u1 - u0 + .08, .06, -.05, PROJ_D + .04, COPING)


# ------------------------------------------------------------------ roof
def _roof(m, b, z1, lod, r, col):
    ring = [tuple(p) for p in b.ring]
    if lod == 2:
        m.polygon("flat", ring, z1 + .02, color=_tint(DECK, 1.2))
        return
    m.polygon("roof_bitumen", ring, z1, color=DECK)
    t = .15
    m.sweep("plaster", [(-t, 0.), (-t, .50), (t, .50), (t, 0.)], ring, z1, closed=True, color=col)
    m.sweep("metal_dark", [(-.22, .48), (-.22, .56), (.22, .56), (.22, .48)], ring, z1, closed=True, color=COPING)
    if lod == 0:
        c = b.centre
        d = [ring[2][0] - ring[1][0], ring[2][1] - ring[1][1]]
        L = math.hypot(*d)
        d = (d[0] / L, d[1] / L)
        p = (c[0] - d[0] * (L / 2 - 9), c[1] - d[1] * (L / 2 - 9))
        ang = math.degrees(math.atan2(d[1], d[0]))
        m.box("plaster", (p[0], p[1], z1 + 1.3), (5.0, 3.0, 2.6), ang, _tint(col, .97))
        m.box("metal_dark", (p[0], p[1], z1 + 2.66), (5.2, 3.2, .12), ang, COPING)
        for i, (fx, fy) in enumerate(((.3, .5), (.6, .4), (.85, .6))):
            q = (ring[1][0] + (ring[2][0] - ring[1][0]) * fx, ring[1][1] + (ring[2][1] - ring[1][1]) * fy)
            vent(m, q[0], q[1], z1, rng(b.id, "vent", i), lod)
        # roof clutter: condensers by the stair house, a flue, pale repair patches
        dn = (-d[1], d[0])
        for i, (a1, a2) in enumerate(((3.0, 1.8), (5.2, -2.2), (7.6, 1.4))):
            q = (p[0] + d[0] * a1 + dn[0] * a2, p[1] + d[1] * a1 + dn[1] * a2)
            m.box("metal_dark", (q[0], q[1], z1 + .45), (1.1, .8, .9), ang + 90, "#8e9294")
            m.box("metal", (q[0], q[1], z1 + .93), (1.16, .86, .06), ang + 90, COPING)
        m.box("plaster", (p[0] - dn[0] * 3.0, p[1] - dn[1] * 3.0, z1 + .5), (.5, .5, 1.0), ang, _tint(col, .95))
        for i, (a1, a2, pw, pd) in enumerate(((-8., -2.5, 3.2, 1.6), (3., 3.5, 2.4, 1.2), (10., -4., 3.0, 1.4))):
            q = (c[0] + d[0] * a1 + dn[0] * a2, c[1] + d[1] * a1 + dn[1] * a2)
            m.box("roof_bitumen", (q[0], q[1], z1 + .025), (pw, pd, .03), ang, _tint(DECK, 1.3))


# ------------------------------------------------------------------ entrance (edge 2)
def _entrance(m, w, lod, ctx):
    if lod >= 2:
        return
    eu, vg = ctx["ent"], ctx["vg"]
    u0, u1 = eu - EW / 2, eu + EW / 2
    g = -.35
    m.panel("glass_shop", w, u0 + .05, vg + .05, u1 - u0 - .10, EH - .10, g, _tint(SHOPGL, 1.1))
    F = []

    def bar(a0, b0, a1, b1):
        F.append((w.at(a0, b0, g + .04), w.at(a1, b0, g + .04), w.at(a1, b1, g + .04), w.at(a0, b1, g + .04)))
    bar(u0 + .02, vg + .02, u1 - .02, vg + .08)
    bar(u0 + .02, vg + EH - .08, u1 - .02, vg + EH - .02)
    bar(u0 + .02, vg + .02, u0 + .08, vg + EH - .02)
    bar(u1 - .08, vg + .02, u1 - .02, vg + EH - .02)
    for x in (eu - 1.1, eu + 1.1):
        bar(x - .03, vg + .08, x + .03, vg + 2.2)
    bar(eu - .03, vg + .08, eu + .03, vg + 2.2)
    bar(u0 + .08, vg + 2.2, u1 - .08, vg + 2.26)
    m.tri("metal_dark", [q for quad in F for q in (quad[0], quad[1], quad[2], quad[0], quad[2], quad[3])], color="#3c4147")
    # steel canopy
    m.block("metal_dark", w, u0 - .6, vg + EH + .05, EW + 1.2, .14, -.02, 1.0, CANOPY)
    # landing + steps down to the terrain
    E = w.at(eu, 0., .75)
    gz = ground(E[0], E[1])
    top = w.z0 + vg - .05                      # world z of the floor just inside the door
    if top > gz - .2:
        m.box("concrete", (E[0], E[1], (top + gz - .25) / 2), (EW + 1.6, 2.4, max(.3, top - (gz - .25))), w.angle, CANOPY)
    # paved forecourt so the door does not open straight onto grass
    F = w.at(eu, 0., 2.9)
    fz = ground(F[0], F[1])
    m.box("concrete", (F[0], F[1], fz - .10), (EW + 5.0, 4.6, .30), w.angle, _tint(PLINTH, 1.18))
    # the name on a pale plate on the spandrel above the canopy
    h = .50
    tw = _text_width(SIGN, h)
    m.block("concrete", w, (w.L - tw) / 2 - .5, vg + EH + .33, tw + 1.0, .86, .012, .05, _tint(ctx["col"], 1.10))
    sign_text(m, w, (w.L - tw) / 2, vg + EH + .45, h, SIGN, SIGN_TX, .062)


# ------------------------------------------------------------------ entry point
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    ring = [tuple(p) for p in b.ring]
    ctx = dict(lod=lod, r=r, vg=b.zg - b.z0, levels=b.levels, col=col, bid=b.id, projs=PROJS)
    E = {e["i"]: e for e in (b.edges or [])}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1)
        e = E.get(i)
        ctx["edge_i"] = i
        ctx["col"] = _tint(col, r.uniform(.985, 1.015))   # a shade off per facade
        if i == ENT_EDGE and (e is None or e.get("party", 0) < .5):
            ctx["ent"] = ENT_U
            ctx["ent_w"] = w
        _face(m, w, e, ctx)
        if lod < 2:
            for p0, p1 in PROJS.get(i, []):
                if w.L > p1 + 1.0:
                    _proj(m, w, p0, p1, ctx)
    if lod < 2 and ctx.get("ent") is not None:
        _entrance(m, Wall(ring[ENT_EDGE], ring[(ENT_EDGE + 1) % len(ring)], b.z0, b.z1), lod, ctx)
    _roof(m, b, b.z1, lod, rng(b.id, "roof"), col)
    return m