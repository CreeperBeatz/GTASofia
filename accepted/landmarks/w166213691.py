"""Национална музикална академия (National Academy of Music), cell c33_17.

The 1970s modernist home of the music academy: an L-shaped block (50.5 m west facade on the
boulevard, a north wing behind it) with a rusticated stone ground floor (the site falls away
to the west, so ~3.3 m of stone shows) carrying four floors of continuous white steel ribbon
windows, a thin parapet at the eaves and, at the north (boulevard) corner, a white stair
TOWER: flush with the facade line, filling the setback notch, rising 2.3 m above the parapet,
its top cut by a ~50 degree chamfer that drops toward the north. Under the tower the ground
floor is an open porch: stone piers, a white soffit, two broad steps and a recessed
white-framed glass screen (double door + sidelights + transom) standing back in the notch.
The name is set in dark-grey stroke lettering on the tower face above the porch.

Reference: photos/landmarks/w166213691_1.jpg (camera west of the facade looking east; left
of the image is north). Colours sampled from it: warm white plaster, grey-taupe stone,
dark sky glass, white frames.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _ccw, walls, _Shim, _tint, _deck
from parts.clutter import ac_unit

# ------------------------------------------------------------------ palette (sampled from the photo)
WHITE = "#e7e5dc"        # sun-warm white plaster, the four upper floors
WHITE_S = "#d8d5cb"      # shaded white: soffit, returns
STONE = "#7e766a"        # dark grey-taupe rusticated ground floor (the photo reads dark)
GLASS = "#3a464e"        # dark blue-grey ribbon glass; the photo glass is almost black
FRAME = "#e9e7e0"        # white steel band frames
MULL = "#ddd9cf"         # mullions / transoms, a touch greyer than the frame
CONC = "#c4c0b4"         # steps, porch slabs
DARK = "#343a3e"         # shadow slots, door furniture
ROOF = "#61605a"         # bitumen deck: dark from above, not a bare light-grey sheet
SIGN_TX = "#4a4e52"      # dark grey lettering straight on the white plaster

STONE_DZ = 2.85          # stone ground floor: zg .. zg+2.85 (top of the rustication)
BAND_H = 1.80            # ribbon glass height
BAND_SILL = 1.02         # glass starts this far above each floor line
TOWER_UP = 3.60          # tower rises this far above the eaves
CHAMFER = 2.80           # chamfer drops this far toward the north
SOFF_DZ = 0.30           # porch soffit sits this far below the stone top
PF_DZ = -1.00            # porch floor: zg - 1.0 (steps come down to the falling street)
S_WIN_V = -46.85         # one horizontal sill line for all stone-floor windows

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "Д": [((0, .10), (.55, .10)), ((.06, .10), (.06, .93)), ((.49, .10), (.49, .93)), ((.06, .93), (.49, .93)), ((.02, .10), (.02, 0)), ((.53, .10), (.53, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "З": [((.55, 0), (.55, .93)), ((.02, .93), (.55, .93)), ((.08, .465), (.55, .465)), ((.02, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "М": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14))],
    "Ф": [((.295, -.06), (.295, .99)), ((0, .24), (.59, .24)), ((0, .72), (.59, .72)), ((0, .24), (0, .72)), ((.59, .24), (.59, .72))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Я": [((.44, 0), (.44, .93)), ((.10, .93), (.44, .93)), ((.10, .93), (.10, .52)), ((.10, .52), (.44, .52)), ((.10, .52), (0, 0))],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the wall from a to b (wall uv, metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h


# ------------------------------------------------------------------ geometry frame on the west facade
class Geo:
    """Origin at ring[2] (north end of the west facade). a = station along the facade,
    positive south; e = depth, positive east (into the block); the facade plane is e = 0."""
    def __init__(s, ring):
        s.O = np.array(ring[2], float)
        s.eu = np.array(ring[3], float) - s.O            # south along the facade
        s.eu /= np.linalg.norm(s.eu)
        s.en = np.array([-s.eu[1], s.eu[0]])             # east, into the building
    def P(s, a, e, z=0.0):
        p = s.O + s.eu * a + s.en * e
        return (float(p[0]), float(p[1]), float(z))


def tower_solid(m, G, z_lo, z_top, mat, col):
    """The stair tower: west face 3 cm out of the facade plane, filling the notch to the
    north, top cut by a chamfer dropping CHAMFER m toward the north. Returns (s0, s1)."""
    s0, s1 = -4.90, 1.20               # north / south ends along the facade
    e0, e1 = -0.03, 3.63               # west face (flush), east face (inside the block)
    sc = s0 + 2.00                     # chamfer starts here; flat top runs sc..s1
    zc = z_top - CHAMFER
    P = lambda a, e, z: G.P(a, e, z)
    B1, B2, B3, B4 = P(s0, e0, z_lo), P(s1, e0, z_lo), P(s1, e1, z_lo), P(s0, e1, z_lo)
    Tw1, Tw2, Tw3 = P(s0, e0, zc), P(sc, e0, z_top), P(s1, e0, z_top)
    Te1, Te2, Te3 = P(s0, e1, zc), P(sc, e1, z_top), P(s1, e1, z_top)
    m.tri(mat, [B1, B2, Tw3, B1, Tw3, Tw2, B1, Tw2, Tw1], color=col)       # west face
    m.tri(mat, [B3, B4, Te1, B3, Te1, Te2, B3, Te2, Te3], color=col)       # east face
    m.quad(mat, B4, B1, Tw1, Te1, col)                                       # north face
    m.quad(mat, B2, B3, Te3, Tw3, col)                                       # south face
    m.quad(mat, Tw2, Tw3, Te3, Te2, col)                                     # flat top
    m.quad(mat, Tw2, Te2, Te1, Tw1, col)                                     # chamfer
    return s0, s1, e0, e1


def ribbon(m, w, u0, u1, v0, v1, lod):
    """One continuous steel ribbon window on wall w (already cut): white surround 4 cm out,
    mullions at ~0.85 m, transom at 55%, glass recessed 10 cm."""
    L = u1 - u0
    if L < 1.2 or v1 - v0 < 0.5:
        return
    if lod >= 1:
        m.panel("glass", w, u0, v0, L, v1 - v0, .02, GLASS)
        return
    f = .07
    m.block("pvc", w, u0 - f, v1, L + 2 * f, f, 0, .045, FRAME)             # head
    m.block("pvc", w, u0 - f, v0 - f, L + 2 * f, f, 0, .045, FRAME)         # sill
    m.block("pvc", w, u0 - f, v0, f, v1 - v0, 0, .045, FRAME)               # left
    m.block("pvc", w, u1, v0, f, v1 - v0, 0, .045, FRAME)                   # right
    n = max(1, round(L / 0.85))
    for k in range(1, n):                                                   # mullions
        u = u0 + L * k / n
        m.panel("pvc", w, u - .032, v0, .064, v1 - v0, .03, MULL)
    vt = v0 + (v1 - v0) * .55                                               # transom
    m.panel("pvc", w, u0 + f, vt - .03, L - 2 * f, .06, .03, MULL)
    m.panel("glass", w, u0 + f, v0 + f, L - 2 * f, v1 - v0 - 2 * f, -.10, GLASS)


def sash(m, w, u, v, wd, h, lod, r):
    """One white-framed window in the stone floor: thin frame 5 cm out, dark glass recessed
    10 cm, centre mullion + transom, small concrete sill. Local copy: parts.windows glass is
    too light for this building's dark photo."""
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)
        return
    f = .06
    m.block("pvc", w, u, v + h - f, wd, f, 0, .05, FRAME)                   # head
    m.block("pvc", w, u, v, wd, f, 0, .05, FRAME)                           # sill rail
    m.block("pvc", w, u, v + f, f, h - 2 * f, 0, .05, FRAME)                # jambs
    m.block("pvc", w, u + wd - f, v + f, f, h - 2 * f, 0, .05, FRAME)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.10, GLASS)
    m.block("pvc", w, u + wd / 2 - .03, v + f, .06, h - 2 * f, 0, .04, MULL)
    m.block("pvc", w, u + f, v + h * .58, wd - 2 * f, .06, 0, .04, MULL)
    m.block("concrete", w, u - .05, v - .05, wd + .10, .05, 0, .07, _tint(CONC, .95))


def build(b, m, lod, r, P):
    ring = list(b.ring)                       # outlines are counter-clockwise
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    ST = zg + STONE_DZ                        # top of the stone ground floor
    SOFFIT = ST - SOFF_DZ                     # porch soffit = bottom of the tower
    PF = zg + PF_DZ                           # porch floor
    G = Geo(ring)
    ws = {i: t[1] for i, t in enumerate(walls(ring, holes, z0, z1))}

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, ST, [], color=STONE)
        m.prism("flat", ring, ST, z1, [], color=WHITE)
        tower_solid(m, G, SOFFIT, z1 + TOWER_UP, "flat", WHITE)
        for i in (2, 18):
            w = ws[i]
            for k in range(4):
                v0 = (ST + k * (z1 - ST) / 4 - ST) + BAND_SILL
                m.panel("flat", w, 1.6, v0, w.L - 2.6, BAND_H, .02, "#3f4a52")
        return

    FL = (z1 - ST) / 4.0
    BANDS = {2, 18, 3, 6, 7, 17}              # edges carrying ribbon windows
    STWIN = {2, 18, 3, 6, 7, 17}              # edges with stone-floor windows

    # ---------------------------------------------------------------- walls: stone floor + white upstairs
    for i, w in ws.items():
        if w.L < 0.3:
            continue
        ops_lo, ops_hi = [], []
        if i in STWIN and lod == 0:
            n = max(1, round(w.L / 3.6))
            for k in range(n):
                uc = (k + .5) * w.L / n
                if i == 2 and uc < 6.2:
                    continue                  # porch zone
                if w.L / n < 1.7:
                    continue
                wd, hh = 1.25, 1.72
                ops_lo.append(Opening(uc - wd / 2, S_WIN_V - z0, wd, hh, depth=.26))
        if i == 0 and lod == 0:               # the porch opening goes through the notch wall
            ops_lo.append(Opening(1.36, PF - z0, 3.05, SOFFIT - PF, depth=.26))
        m.wall("stone", Wall(w.p, w.q, z0, ST), ops_lo, color=STONE)
        if i in BANDS and lod == 0:
            u0, u1 = (1.62 if i == 2 else 0.9), w.L - 0.9
            if u1 - u0 > 1.2:
                for k in range(4):
                    ops_hi.append(Opening(u0, BAND_SILL + k * FL, u1 - u0, BAND_H, depth=.15))
        pw = Wall(w.p, w.q, ST, z1)
        m.wall("plaster", pw, ops_hi, color=WHITE)
        if lod == 0:
            for o in ops_lo:                  # white-framed windows in the stone floor
                if o.w > 1.0 and o.v > 1.0:
                    sash(m, Wall(w.p, w.q, z0, ST), o.u, o.v, o.w, o.h, 0, r)
            if i in BANDS:
                u0, u1 = (1.62 if i == 2 else 0.9), w.L - 0.9
                for k in range(4):
                    ribbon(m, pw, u0, u1, BAND_SILL + k * FL, BAND_SILL + k * FL + BAND_H, 0)
        elif i in BANDS:
            for k in range(4):
                ribbon(m, pw, (1.62 if i == 2 else 0.9), w.L - 0.9,
                       BAND_SILL + k * FL, BAND_SILL + k * FL + BAND_H, 1)

    # a few AC units in the stone-floor windows of the main facade
    if lod == 0:
        w2 = ws[2]
        for uc in (12.5, 26.9, 41.3):
            ac_unit(m, Wall(w2.p, w2.q, z0, ST), uc - .4, S_WIN_V - z0 + .12, r)

    # ---------------------------------------------------------------- the tower and its porch
    s0, s1, e0, e1 = tower_solid(m, G, SOFFIT, z1 + TOWER_UP, "plaster", WHITE)
    if lod < 2:
        # soffit over the porch (and the hidden part over the facade corner)
        m.polygon("plaster", [G.P(s0, e0, 0), G.P(s1, e0, 0), G.P(s1, e1, 0), G.P(s0, e1, 0)],
                  SOFFIT, [], WHITE_S, up=False)
        # porch floor
        m.polygon("concrete", [G.P(s0, e0, 0), G.P(0.15, e0, 0), G.P(0.15, 2.45, 0), G.P(s0, 2.45, 0)],
                  PF, [], _tint(CONC, .96), up=True)
        # plaster pier closing the north side of the porch (white like the tower above it)
        m.prism("plaster", [G.P(s0, e0), G.P(-3.30, e0), G.P(-3.30, 2.45), G.P(s0, 2.45)],
                PF - 0.55, SOFFIT, [], color=WHITE)
        # north return wall under the tower (faces the north street)
        m.wall("plaster", Wall(G.P(s0, e0)[:2], G.P(s0, 2.45)[:2], PF - 0.55, SOFFIT), [], color=WHITE_S)
        # two broad steps down to the street
        m.prism("concrete", [G.P(-5.0, e0), G.P(0.3, e0), G.P(0.3, -0.55), G.P(-5.0, -0.55)],
                PF - 0.40, PF, [], color=CONC)
        m.prism("concrete", [G.P(-5.1, e0), G.P(0.4, e0), G.P(0.4, -1.05), G.P(-5.1, -1.05)],
                PF - 0.75, PF - 0.30, [], color=_tint(CONC, .97))
    if lod == 0:
        # recessed glass screen, 15 cm behind the notch wall plane
        W = 3.05                            # storefront: pier (-4.90..-3.30) | glass (-3.30..-0.25)
        fw = Wall(G.P(-3.30, 2.45)[:2], G.P(-0.25, 2.45)[:2], PF, SOFFIT)
        m.panel("glass", fw, 0, 0, W, SOFFIT - PF, 0, GLASS)
        f = .07
        m.block("pvc", fw, -f, (SOFFIT - PF) - f, W + 2 * f, f, 0, .045, FRAME)
        m.block("pvc", fw, -f, 0, W + 2 * f, f, 0, .045, FRAME)
        m.block("pvc", fw, -f, 0, f, SOFFIT - PF, 0, .045, FRAME)
        m.block("pvc", fw, W, 0, f, SOFFIT - PF, 0, .045, FRAME)
        for k in (1, 2, 3):                # three lights: sidelight | double door | sidelight
            u = W * k / 4
            m.panel("pvc", fw, u - .035, 0, .07, SOFFIT - PF, .03, MULL)
        vt = 2.50                          # transom bar
        m.panel("pvc", fw, f, vt - .03, W - 2 * f, .06, .03, MULL)
        m.panel("pvc", fw, W / 4, 1.02, W / 2, .06, .03, MULL)              # door rail
        for du in (-.07, .07):             # door handles at the meeting stiles
            m.block("metal_dark", fw, W / 2 + du - .02, 0.95, .04, .60, .03, .07, DARK)
    else:
        fw = Wall(G.P(-3.30, 2.45)[:2], G.P(-0.25, 2.45)[:2], PF, SOFFIT)
        m.panel("glass", fw, 0, 0, 3.05, SOFFIT - PF, 0, _tint(GLASS, .8))

    # tower west face: name lettering + two shadow slots near the top + a small monitor on the ridge
    sw = Wall(G.P(s0, e0)[:2], G.P(s1, e0)[:2], SOFFIT, z1 + TOWER_UP)
    txt = "НАЦИОНАЛНА МУЗИКАЛНА АКАДЕМИЯ"
    h = .24
    u0 = ((s1 - s0) - _text_width(txt, h)) / 2
    sign_text(m, sw, u0, ST + 0.15 - SOFFIT, h, txt, SIGN_TX, .03)
    if lod == 0:
        for a in (-4.35, -3.80):            # below the chamfer line at both stations
            m.panel("flat", sw, a - s0 - .05, z1 + TOWER_UP - 3.55 - SOFFIT, .10, 1.40, .03, DARK)
        zt = z1 + TOWER_UP
        m.prism("plaster", [G.P(-2.88, 0.90), G.P(-1.68, 0.90), G.P(-1.68, 2.10), G.P(-2.88, 2.10)],
                zt - 0.15, zt + 0.75, [], color=_tint(WHITE, .98))

    # ---------------------------------------------------------------- flat roof: deck + low parapet
    _deck(m, ring, holes, z1, lod, r, ROOF, wall=WHITE, parapet=.45)
    if lod == 0:
        # a few low vents so the deck is not a bare sheet from above (positions tested inside the ring)
        for a, e in ((8.0, 5.0), (20.0, 3.0), (32.0, 7.0)):
            m.prism("concrete", [G.P(a - .45, e - .35), G.P(a + .45, e - .35),
                                 G.P(a + .45, e + .35), G.P(a - .45, e + .35)],
                    z1 + .02, z1 + .55, [], color=_tint(ROOF, 1.45))