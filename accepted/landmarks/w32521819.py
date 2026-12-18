"""National Institute of Geophysics, Geodesy and Geography (ИГГ-БАН),
Акад. Георги Бончев бл. 3, BAS Academic Town, cell c42_07 (region r4_0).

The real building (OSM + the Academic Town family it belongs to, cf. cityphotos
w34407910_1.jpg / w119668703_1.jpg of the neighbouring BAS institutes): a 5-storey
(18.4 m eaves, 3.68 m storeys) prefabricated-concrete research slab, 69.4 x 14.5 m,
rotated ~45 deg to the street grid. Light warm-grey cladding panels with fine
horizontal joint lines every ~0.6 m and vertical joints at half-bay; punched window
units ~2.15 x 1.75 m in white frames on 3.15 m bays (22 bays on the long faces, 5 on
the ends); taller darker glazing at the ground floor over a grey plinth band; a plain
fascia band and a thin dark coping at the flat roof. Stair wells read as slightly
projecting bays at the ends of the long faces. Main entrance on the south-west long
face (edge 1, at 42.5 m): recessed glass portal, concrete canopy, landing, and the
institute name in dark lettering on the spandrel above it, in two lines.

Params: wall_color, roof_color, sign (name text)."""
import math
from ks import Wall, Opening, ground, rng
from arch.utility import _tint
from parts.windows import window
from parts.clutter import ac_unit, satellite, vent, downpipe

# ------------------------------------------------------------------ palette (muted, sun-faded)
WALL = "#d5d1c5"          # light warm-grey cladding panels
JOINT = "#9d998c"         # recessed-look joint lines
PLINTH = "#a09c92"        # ground-floor band
GLASS = "#5d7078"         # blue-grey sky-reflecting glass
GLASS_D = "#4b5761"       # darker ground-floor glass
CURTAIN = "#cfc9ba"       # half-down fabric blind behind the glass
FRAME = "#e9e7e0"         # white window frames
SILL = "#d9d5c9"
CANOPY = "#a5a199"
COPING = "#565a5e"        # thin dark roof cap line
DECK = "#5d5f5c"          # bitumen roof deck
SIGN_TX = "#3a3e42"       # dark grey lettering
ENT_EDGE = 1
ENT_U = 42.51

STOREY = 3.68
BAY = 3.15                # target bay pitch on the long faces
WW, WH, SILL_H = 2.15, 1.75, 1.0
GW, GH, GSILL = 2.2, 2.3, 0.7
JH_STEP = 0.60            # horizontal cladding joint pitch
FASCIA = 0.75             # plain band above the top window row
PROJ_W, PROJ_D = 3.6, 0.85   # stair-well projection: width, stand-off

SIGN1 = "НАЦИОНАЛЕН ИНСТИТУТ ПО"
SIGN2 = "ГЕОФИЗИКА, ГЕОДЕЗИЯ И ГЕОГРАФИЯ"

# stair-well projections per edge: [(u0, u1)] in wall-local u
PROJS = {1: [(2.6, 2.6 + PROJ_W)], 3: [(69.36 - 2.6 - PROJ_W, 69.36 - 2.6)]}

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
    "П": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, .46)), ((.59, .46), (0, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14)), ((.30, .30), (.10, .30)), ((.10, .30), (.02, 0))],
    "Ф": [((.295, -.06), (.295, .99)), ((0, .24), (.59, .24)), ((0, .72), (.59, .72)), ((0, .24), (0, .72)), ((.59, .24), (.59, .72))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Я": [((.44, 0), (.44, .93)), ((.10, .93), (.44, .93)), ((.10, .93), (.10, .52)), ((.10, .52), (.44, .52)), ((.10, .52), (0, 0))],
    ",": [((.30, .12), (.22, -.06))],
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


def _streaks(m, w, r, col, vg, levels):
    """Rain-washed streaks under the eaves: the wall stops looking factory-clean."""
    vtop = vg + levels * STOREY
    for _ in range(r.randint(2, 4)):
        pw = r.uniform(.08, .20)
        hgt = r.uniform(.40, .70)
        pu = r.uniform(.2, max(.3, w.L - .2 - pw))
        m.panel("concrete_panel", w, pu, vtop - .05 - hgt, pw, hgt, .045, _tint(col, r.uniform(.80, .90)))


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


FRAME_MAT = "pvc"


# ------------------------------------------------------------------ facade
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
    eu = ctx["ent"] if is_ent else 0.0
    # window rects per floor (u0, v0, u1, v1, floor) in wall coords
    floors = []
    for f in range(levels):
        zf = vg + f * STOREY
        wu, vh, vs = (min(GW, bay - .75), GH, GSILL) if f == 0 else (ww, WH, SILL_H)
        rects = []
        for k in range(n):
            uc = (k + .5) * bay
            if any(p0 - .2 < uc < p1 + .2 for p0, p1 in projs):
                continue
            if f == 0 and is_ent and uc - wu / 2 < eu + 2.35 and uc + wu / 2 > eu - 2.35:
                continue                                      # the portal takes these bays
            rects.append((uc - wu / 2, zf + vs, uc + wu / 2, zf + vs + vh, f))
        floors.append(rects)
    allr = [(a, b, c, d) for fl in floors for a, b, c, d, f in fl]
    if is_ent:
        allr.append((eu - 2.3, vg, eu + 2.3, vg + 3.0))
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    ops = [Opening(a, b, c - a, d - b, depth=.30) for a, b, c, d in allr]
    m.wall("concrete_panel", w, ops, color=col)
    vtop = vg + (levels - 1) * STOREY + SILL_H + WH + .15
    if lod:
        # far: one glass strip per floor + plinth, no joint grid
        m.panel("glass", w, .3, vg + GSILL, w.L - .6, GH, .03, GLASS_D)
        for f in range(1, levels):
            zf = vg + f * STOREY
            m.panel("glass", w, .3, zf + SILL_H - .05, w.L - .6, min(WH + .1, STOREY - 1.0), .03, GLASS)
        m.panel("concrete_panel", w, 0, vg - .55, w.L, .55, .03, PLINTH)
        return
    v = vg + .35
    while v < vtop:
        for a, b in _complement([(a, c) for (a, b0, c, d) in allr if b0 - .03 < v < d + .03], .05, w.L - .05):
            if b - a > .08:
                m.panel("concrete_panel", w, a, v - .02, b - a, .04, .025, JOINT)
        v += JH_STEP
    k = 1
    while k * BAY / 2 < w.L - .1:
        u = k * BAY / 2
        for a, b in _complement([(b, d) for (a0, b, c, d) in allr if a0 - .03 < u < c + .03], vg + .2, vtop):
            if b - a > .08:
                m.panel("concrete_panel", w, u - .015, a, .03, b - a, .025, JOINT)
        k += 1
    for fl in floors:
        for a, b, c, d, f in fl:
            if f == 0:
                _ground_win(m, w, a, b, c - a, d - b)
            else:
                rr = rng(ctx["bid"], "win", round(a * 7, 1), round(b, 1))
                st = rr.choice(("white",) * 9 + ("brown", "dark"))     # a few replaced frames
                window(m, w, a, b, c - a, d - b, 0, style=st, r=rr)
                if rr.random() < .16:                                  # curtain half down behind the glass
                    m.panel("fabric", w, a + .10, b + (d - b) * .45, c - a - .20, (d - b) * .50, -.055, CURTAIN)
                if f >= 2 and rr.random() < .12:                       # sooty streak below the sill
                    ln, sw = rr.uniform(.8, 1.8), rr.uniform(.14, .28)
                    su = (a + c) / 2 - sw / 2 + rr.uniform(-.2, .2)
                    m.panel("concrete_panel", w, su, b - .08 - ln, sw, ln, .05, _tint(col, .90))
                if rr.random() < .09:
                    ac_unit(m, w, (a + c) / 2 - .4, b - .62, rng(ctx["bid"], "ac", round(a * 7, 1)))
    _streaks(m, w, rng(ctx["bid"], "streak", round(w.p[0], 1)), col, vg, levels)
    if w.L > 30:
        satellite(m, w, w.L * .12, vg + STOREY + .4, rng(ctx["bid"], "dish", round(w.p[0], 1)))
        satellite(m, w, w.L * .80, vg + 2 * STOREY + .6, rng(ctx["bid"], "dish2", round(w.p[0], 1)))
    # plinth at the bottom of the wall
    m.panel("concrete_panel", w, 0, vg - .55, w.L, .55, .03, PLINTH)
    if w.L >= 10:
        downpipe(m, w, w.L - .35, vg - .4, vg + STOREY * (levels - 1) - .3)


def _ground_win(m, w, u, v, wd, h):
    """Ground-floor window: darker recessed glass, slim frame, sill (no part frames)."""
    m.panel("glass", w, u, v, wd, h, -.14, GLASS_D)
    f = .07
    m.panel(FRAME_MAT, w, u, v, wd, f, .02, FRAME)
    m.panel(FRAME_MAT, w, u, v + h - f, wd, f, .02, FRAME)
    m.panel(FRAME_MAT, w, u, v, f, h, .02, FRAME)
    m.panel(FRAME_MAT, w, u + wd - f, v, f, h, .02, FRAME)
    m.panel(FRAME_MAT, w, u + wd / 2 - .03, v, .06, h, .02, FRAME)
    m.panel("concrete", w, u - .06, v - .06, wd + .12, .06, .05, SILL)


# ------------------------------------------------------------------ stair-well projection
def _proj(m, w, u0, u1, ctx):
    """A slightly projecting stair-well bay: solid box + its own small windows."""
    lod, vg, levels = ctx["lod"], ctx["vg"], ctx["levels"]
    if lod >= 2:
        return
    col = _tint(ctx["col"], 1.02)
    vt = vg + levels * STOREY + .50          # top of the projection = parapet top
    m.block("plaster", w, u0, vg - .6, u1 - u0, vt - (vg - .6), -.05, PROJ_D, col)
    if lod:
        return
    nf = levels
    for f in range(1, nf):
        v = vg + f * STOREY + .95
        pw, ph = 1.05, 1.35
        uc = (u0 + u1) / 2
        m.panel("glass", w, uc - pw / 2, v, pw, ph, PROJ_D - .10, GLASS_D)
        fr = .06
        m.panel(FRAME_MAT, w, uc - pw / 2, v, pw, fr, PROJ_D - .08, FRAME)
        m.panel(FRAME_MAT, w, uc - pw / 2, v + ph - fr, pw, fr, PROJ_D - .08, FRAME)
        m.panel(FRAME_MAT, w, uc - pw / 2, v, fr, ph, PROJ_D - .08, FRAME)
        m.panel(FRAME_MAT, w, uc + pw / 2 - fr, v, fr, ph, PROJ_D - .08, FRAME)
        m.panel(FRAME_MAT, w, uc - .03, v, .06, ph, PROJ_D - .08, FRAME)
        m.panel("concrete", w, uc - pw / 2 - .05, v - .05, pw + .1, .05, PROJ_D - .06, SILL)
    # cap slab at the top of the projection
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
        d = [ring[1][0] - ring[0][0], ring[1][1] - ring[0][1]]
        L = math.hypot(*d)
        d = (d[0] / L, d[1] / L)
        p = (c[0] - d[0] * (L / 2 - 10), c[1] - d[1] * (L / 2 - 10))
        ang = math.degrees(math.atan2(d[1], d[0]))
        m.box("plaster", (p[0], p[1], z1 + 1.3), (6.0, 3.0, 2.6), ang, _tint(col, .97))
        m.box("metal_dark", (p[0], p[1], z1 + 2.66), (6.2, 3.2, .12), ang, COPING)
        for i, (fx, fy) in enumerate(((.3, .5), (.55, .4), (.8, .6))):
            q = (ring[0][0] + (ring[1][0] - ring[0][0]) * fx, ring[0][1] + (ring[1][1] - ring[0][1]) * fy)
            vent(m, q[0], q[1], z1, rng(b.id, "vent", i), lod)
        # roof clutter: condensers by the stair house, a flue, pale repair patches
        dn = (-d[1], d[0])
        for i, (a1, a2) in enumerate(((3.2, 2.2), (5.6, -2.4), (8.2, 1.6))):
            q = (p[0] + d[0] * a1 + dn[0] * a2, p[1] + d[1] * a1 + dn[1] * a2)
            m.box("metal_dark", (q[0], q[1], z1 + .45), (1.1, .8, .9), ang + 90, "#8e9294")
            m.box("metal", (q[0], q[1], z1 + .93), (1.16, .86, .06), ang + 90, COPING)
        m.box("plaster", (p[0] - dn[0] * 3.2, p[1] - dn[1] * 3.2, z1 + .5), (.5, .5, 1.0), ang, _tint(col, .95))
        for i, (a1, a2, pw, pd) in enumerate(((-14., -3., 3.2, 1.6), (4., 4., 2.4, 1.2), (16., -4.5, 3.0, 1.4))):
            q = (c[0] + d[0] * a1 + dn[0] * a2, c[1] + d[1] * a1 + dn[1] * a2)
            m.box("roof_bitumen", (q[0], q[1], z1 + .025), (pw, pd, .03), ang, _tint(DECK, 1.3))


# ------------------------------------------------------------------ entrance (edge 1)
def _entrance(m, w, lod, ctx):
    if lod >= 2:
        return
    eu, vg = ctx["ent"], ctx["vg"]
    u0, u1, hh = eu - 2.3, eu + 2.3, 3.0
    g = -.45
    m.panel("glass_shop", w, u0 + .05, vg + .05, u1 - u0 - .10, hh - .10, g, _tint("#45525b", 1.1))
    F = []

    def bar(a0, b0, a1, b1):
        F.append((w.at(a0, b0, g + .04), w.at(a1, b0, g + .04), w.at(a1, b1, g + .04), w.at(a0, b1, g + .04)))
    bar(u0 + .02, vg + .02, u1 - .02, vg + .08)
    bar(u0 + .02, vg + hh - .08, u1 - .02, vg + hh - .02)
    bar(u0 + .02, vg + .02, u0 + .08, vg + hh - .02)
    bar(u1 - .08, vg + .02, u1 - .02, vg + hh - .02)
    for x in (eu - 1.22, eu + 1.22):
        bar(x - .03, vg + .08, x + .03, vg + 2.15)
    bar(eu - .03, vg + .08, eu + .03, vg + 2.15)
    bar(u0 + .08, vg + 2.15, u1 - .08, vg + 2.21)
    m.tri("metal_dark", [q for quad in F for q in (quad[0], quad[1], quad[2], quad[0], quad[2], quad[3])], color="#3c4147")
    # two door leaves in front of the recessed glass
    for s in (-1, 1):
        m.panel("glass", w, eu + s * .55 - .48, vg + .05, .96, 2.25, -.30, _tint(GLASS, 1.25))
        m.panel("metal_dark", w, eu + s * .55 - .48, vg + .05, .05, 2.25, -.28, "#3c4147")
        m.panel("metal_dark", w, eu + s * .55 + .43, vg + .05, .05, 2.25, -.28, "#3c4147")
        m.panel("metal_dark", w, eu + s * .55 - .48, vg + 2.25, .96, .05, -.28, "#3c4147")
    # door handles + kick plate, and a surround so the portal reads as an entrance
    for s in (-1, 1):
        m.block("metal_dark", w, eu + s * .16 - .02, vg + .85, .04, .55, -.32, -.26, "#9aa0a3")
    m.block("metal_dark", w, u0 + .05, vg, u1 - u0 - .1, .30, -.34, -.30, "#565b60")
    m.block("concrete", w, u0 - .35, vg, .35, hh + .30, .005, .07, PLINTH)
    m.block("concrete", w, u1, vg, .35, hh + .30, .005, .07, PLINTH)
    m.block("concrete", w, u0 - .35, vg + hh, (u1 - u0) + .7, .30, .005, .07, PLINTH)
    # canopy
    m.block("concrete", w, u0 - .7, vg + hh + .05, (u1 - u0) + 1.4, .24, -.02, .95, CANOPY)
    # landing + one step down to the terrain (site slopes a little)
    E = w.at((u0 + u1) / 2, 0., .75)
    gz = ground(E[0], E[1])
    top = w.z0 + vg - .05                      # world z of the floor just inside the door
    if top > gz - .2:
        m.box("concrete", (E[0], E[1], (top + gz - .25) / 2), (6.2, 2.6, max(.3, top - (gz - .25))), w.angle, CANOPY)
    # paved forecourt so the door does not open straight onto grass
    F = w.at((u0 + u1) / 2, 0., 2.8)
    fz = ground(F[0], F[1])
    m.box("concrete", (F[0], F[1], fz - .10), (8.6, 4.6, .30), w.angle, _tint(CANOPY, 1.06))
    # the name on a pale plate on the spandrel above the canopy, two lines, over the door
    h = .40
    tws = [_text_width(s, h) for s in (SIGN1, SIGN2)]
    pw = max(tws) + 1.0
    m.block("concrete", w, eu - pw / 2, vg + 3.44, pw, 1.14, .012, .05, _tint(ctx["col"], 1.10))
    for i, s in enumerate((SIGN1, SIGN2)):
        sign_text(m, w, eu - tws[i] / 2, vg + 3.54 + i * .52, h, s, SIGN_TX, .062)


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