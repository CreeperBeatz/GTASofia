"""Institute of Information and Communication Technologies (IICT-BAS),
bul. "Acad. Georgi Bonchev" 2, cell c41_07.

The real building (cityphotos/w34407910_1.jpg, BAS block 2): a long 6-storey
(21.9 m eaves, 3.65 m storeys) prefabricated-concrete research slab, 64.6 x 16.1 m,
rotated ~45 deg to the street grid. Light warm-grey cladding panels with fine
horizontal joint lines every ~0.6 m and vertical joints at half-bay; punched
window units ~2.3 x 1.75 m, white frames, two sashes, sills, in 3.2 m bays
(20 bays on the long faces, 5 on the ends); taller darker glazing at the ground
floor; a plain fascia band and a thin dark coping at the flat roof. Main
entrance on the south-west long face (edge 0, at 29.3 m): recessed glass door,
concrete canopy, landing, and the institute name in dark lettering on the
spandrel above it.

Params: wall_color, roof_color, sign (name text)."""
import math
from ks import Wall, Opening, rng, ground
from parts.windows import window
from parts.clutter import ac_unit, satellite
from parts.roofs import flat_roof

# ------------------------------------------------------------------ palette (muted, sun-faded, cool campus grey)
WALL = "#d9d9d2"          # light cool-grey cladding, sun-bleached
JOINT = "#b2b2ab"         # recessed-look joint lines
PLINTH = "#a3a39c"        # ground-floor band
GLASS = "#5d7078"         # blue-grey sky-reflecting glass
GLASS_D = "#39434b"       # darker ground-floor glass (low reflectance, like the photos)
FRAME = "#e9e7e0"         # white window frames
SILL = "#d6d6ce"
CANOPY = "#b5b1a8"
COPING = "#565a5e"        # thin dark roof cap line
DECK = "#6b6862"          # bitumen roof deck (weathered grey, as parts.roofs)
CONDUIT = "#4a4842"       # cable conduit under the window rows
CURTAIN = "#d8d3c6"       # off-white curtain behind some windows
SIGN_TX = "#4a4e52"       # dark grey lettering
ENT_EDGE = 0
ENT_U = 29.33

STOREY = 3.65
BAY = 3.229               # 64.58 / 20
WW, WH, SILL_H = 2.3, 1.75, 1.05
GW, GH, GSILL = 2.4, 2.3, 0.75
JH_STEP = 0.60            # horizontal cladding joint pitch
JW_STEP = BAY / 2         # vertical joint pitch
FASCIA = 0.85             # plain band above the top window row

SIGN = "ИНСТИТУТ ПО ИНФОРМАЦИОННИ И КОМУНИКАЦИОННИ ТЕХНОЛОГИИ"

# ------------------------------------------------------------------ stroke lettering (Cyrillic caps)
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((.42, .93), (.42, .55)), ((0, .55), (.42, .55)),
          ((0, .55), (.48, .55)), ((.48, .55), (.48, .06)), ((.48, .06), (0, .06))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.50, .93))],
    "Д": [((0, .10), (.55, .10)), ((.06, .10), (.06, .93)), ((.49, .10), (.49, .93)), ((.06, .93), (.49, .93)), ((.02, .10), (.02, 0)), ((.53, .10), (.53, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Ж": [((.295, 0), (.295, .93)), ((.295, .46), (0, .93)), ((.295, .46), (0, 0)),
          ((.295, .46), (.59, .93)), ((.295, .46), (.59, 0))],
    "И": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, 0), (.59, .93))],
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
    "Ф": [((.295, -.06), (.295, .99)), ((0, .24), (.59, .24)), ((0, .72), (.59, .72)), ((0, .24), (0, .72)), ((.59, .24), (.59, .72))],
    "Х": [((0, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Ч": [((0, .93), (0, .38)), ((0, .38), (.55, .38)), ((.55, .38), (.55, .93)), ((.55, .38), (.55, 0))],
    "Ъ": [((.30, .93), (.30, 0)), ((0, .93), (.30, .93)), ((0, .93), (0, .60)), ((0, .60), (.30, .60))],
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


# ------------------------------------------------------------------ facade
def _face(m, w, e, ctx):
    lod, r = ctx["lod"], ctx["r"]
    vg, levels = ctx["vg"], ctx["levels"]
    col = ctx["col"]
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else "concrete_panel", w, color=col)
        return
    n = max(1, round(w.L / BAY))
    bay = w.L / n
    ww = min(2.3, bay - .9)
    # window rects per floor (u0, v0, u1, v1) in wall coords
    floors = []
    for f in range(levels):
        zf = vg + f * STOREY
        if f == 0:
            wu, vh, vs = min(GW, bay - .9), GH, GSILL
        else:
            wu, vh, vs = ww, WH, SILL_H
        rects = []
        for k in range(n):
            uc = (k + .5) * bay
            if f == 0 and ctx.get("ent_w") is w and abs(uc - ctx["ent"]) < 2.6:
                continue                                          # the entrance portal takes this bay
            rects.append((uc - wu / 2, zf + vs, uc + wu / 2, zf + vs + vh, f))
        floors.append(rects)
    allr = [(a, b, c, d) for fl in floors for a, b, c, d, f in fl]
    if ctx.get("ent") is not None and w is ctx["ent_w"]:
        eu = ctx["ent"]
        allr.append((eu - 2.3, vg, eu + 2.3, vg + 3.0))
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    # cut the openings, then cladding joints and windows
    ops = [Opening(a, b, c - a, d - b, depth=.30) for a, b, c, d in allr]
    m.wall("concrete_panel", w, ops, color=col)
    vtop = vg + (levels - 1) * STOREY + SILL_H + WH + .15      # joints stop under the fascia
    # horizontal joint lines, split around the openings they cross (near only: the joint
    # grid is dozens of strips per wall and lod 1 has no budget for it)
    if lod:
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
    # vertical joint lines at half-bay, split around the openings
    k = 1
    while k * JW_STEP < w.L - .1:
        u = k * JW_STEP
        for a, b in _complement([(b, d) for (a0, b, c, d) in allr if a0 - .03 < u < c + .03], vg + .2, vtop):
            if b - a > .08:
                m.panel("concrete_panel", w, u - .015, a, .03, b - a, .025, JOINT)
        k += 1
    if lod == 0:
        for fl in floors:
            if fl and fl[0][4] >= 1:                         # cable conduit under each upper window row
                zb = fl[0][1]
                m.panel("metal_dark", w, .4, zb - .30, w.L - .8, .05, .04, CONDUIT)
            for a, b, c, d, f in fl:
                if f == 0:
                    _ground_win(m, w, a, b, c - a, d - b)
                else:
                    rr = rng(ctx["bid"], "win", round(a * 7, 1), round(b, 1))
                    st = rr.choice(("white",) * 8 + ("brown", "dark"))     # a few replaced frames
                    window(m, w, a, b, c - a, d - b, 0, style=st, r=rr)
                    if rr.random() < .18:                                 # curtain half down behind the glass
                        m.panel("fabric", w, a + .10, b + (d - b) * .42, c - a - .20, (d - b) * .52, -.055, CURTAIN)
                    if f >= 2 and rr.random() < .16:                      # sooty streak below the sill
                        ln, sw = rr.uniform(1.0, 2.2), rr.uniform(.16, .30)
                        su = (a + c) / 2 - sw / 2 + rr.uniform(-.25, .25)
                        m.panel("concrete_panel", w, su, b - .10 - ln, sw, ln, .06, _shade(col, .93))
                    if r.random() < .08:
                        ac_unit(m, w, (a + c) / 2 - .4, b - .62, rng(ctx["bid"], "ac", round(a * 7, 1)))
        # a couple of satellite dishes on the long facade
        if w.L > 30:
            satellite(m, w, w.L * .12, vg + STOREY + .4, rng(ctx["bid"], "dish"))
            satellite(m, w, w.L * .78, vg + 2 * STOREY + .6, rng(ctx["bid"], "dish2"))
    # plinth at the bottom of the wall
    m.panel("concrete_panel", w, 0, vg - .55, w.L, .55, .03, PLINTH)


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


FRAME_MAT = "pvc"


# ------------------------------------------------------------------ roof
def _roof(m, b, z1, lod, r, col):
    # shared kit: two-tone deck with seam strips, gravel margin, parapet + cap,
    # stair house, vents, aerials, AC units, solar heaters
    flat_roof(m, b, z1, lod, r, parapet=.55, color=DECK)


# ------------------------------------------------------------------ entrance (edge 0)
def _entrance(m, w, lod, ctx):
    eu = ENT_U
    vg = ctx["vg"]
    if lod == 2:
        return
    u0, u1, hh = eu - 2.3, eu + 2.3, 3.0
    g = -.45
    m.panel("glass", w, u0 + .05, vg + .05, u1 - u0 - .10, hh - .10, g, GLASS)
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
    # canopy
    m.block("concrete", w, u0 - .5, vg + hh + .05, (u1 - u0) + 1.0, .22, -.02, 1.5, CANOPY)
    # landing down to the terrain (site slopes a little)
    E = w.at((u0 + u1) / 2, 0., .75)
    gz = ground(E[0], E[1])
    top = ctx["zgw"] - .05                      # world z of the ground floor, minus a lip
    if top > gz - .2:
        m.box("concrete", (E[0], E[1], (top + gz - .25) / 2), (6.2, 2.6, max(.3, top - (gz - .25))), w.angle, CANOPY)
    # the name on the spandrel above the canopy
    h = .30
    tw = _text_width(SIGN, h)
    if tw < w.L - 2:
        sign_text(m, w, (w.L - tw) / 2, vg + 3.62, h, SIGN, SIGN_TX, .03)


# ------------------------------------------------------------------ entry point
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    ring = [tuple(p) for p in b.ring]
    ctx = dict(lod=lod, r=r, vg=b.zg - b.z0, zgw=b.zg, levels=b.levels, col=col, bid=b.id)
    E = {e["i"]: e for e in (b.edges or [])}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1)
        e = E.get(i)
        if i == ENT_EDGE and (e is None or e.get("party", 0) < .5):
            ctx["ent"] = ENT_U
            ctx["ent_w"] = w
        _face(m, w, e, ctx)
    _entrance(m, Wall(ring[ENT_EDGE], ring[(ENT_EDGE + 1) % len(ring)], b.z0, b.z1), lod, ctx) if lod < 2 else None
    _roof(m, b, b.z1, lod, rng(b.id, "roof"), col)
    return m