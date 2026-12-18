"""СБАЛ „Св. Лазар" (Hospital Saint Lazar), cell c28_-3.

A modern four-storey hospital (eaves 14.9 m above the yard): a white ground floor
set back 0.22 m under a terracotta fibre-cement upper volume with 0.55 m panel
joints; two stair volumes clad in the same white panels (the south-west corner
and the east core standing in the notch between the wings); tall 2.6 m window
rows on the south wing, three 1.9 m rows on the east wing above a gold-tinted
glazed ground floor screened by orange fins; an arched window and a narrow slot
on the south-east return; blue rooftop letters "БОЛНИЦА СВЕТИ ЛАЗАР" on the east
parapet and white letters "HOSPITAL / SAINT LAZAR" on the south facade; a stone
apron at the entrance. Flat roof: membrane deck, per-edge coloured parapet with
metal coping, white stair bulkhead, lattice mast, vent boxes.

Terrain around the site is flat at about 5.10..5.18 on the south side, the
entrance floor at zg = 5.18, so the entrance gets a low stone platform rather
than the deep flight the photo suggests (the ground there really is level).

No Params are honoured; every colour is fixed from the reference photo.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import walls, _tint
from parts.clutter import ac_unit

# ------------------------------------------------------------------ palette (from the photo)
WHITE = "#e0e0d7"        # white fibre-cement panels: ground floor, stair volumes
ORANGE = "#b05a2b"       # terracotta fibre-cement panels, sun-faded a touch
ORANGE_D = "#944a20"     # fins, louvre slats: same family, one shade darker
JOINT = 0.78             # joint shadow lines = wall colour x this
FRAME = "#e9e7de"        # window surrounds, white painted
GLASS = ("#93a3ad", "#a2b0b9", "#87979f", "#b2bcc3")     # bright reflective silver-blue, as in the photo
GOLD = ("#8f741c", "#9a7c22", "#7f6716")                 # gold-tinted glazing, east wing
DARK = "#3c4145"         # entrance / door frames
CONC = "#b6b2a7"         # sills, apron stone
STONE = "#b3a689"        # entrance platform, beige stone
BLUE = "#2f5a9e"         # rooftop letters
ROOF = "#6a6a64"         # membrane deck
COPING = "#93958e"       # parapet cap

GH0 = 3.9                # ground-floor height (white, recessed)
PAR = 1.0                # parapet above the roof deck
JSTEP = 0.55             # panel joint spacing
CORE = (1, 2, 3, 10)     # edges clad white full height (stair / service core)

# window rows, metres above zg
RA = (4.9, 7.5)          # tall rows, south wing (two of them)
RB = (9.2, 11.8)
R1 = (4.6, 6.5)          # shorter rows, east wing (three of them)
R2 = (7.4, 9.3)
R3 = (10.6, 12.5)

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .46), (.50, .46)), ((0, 0), (.50, 0)), ((.50, .93), (.50, .46)), ((.50, .46), (.50, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "З": [((0, .93), (.50, .93)), ((0, .46), (.50, .46)), ((0, 0), (.50, 0)), ((.50, .93), (.50, .46)), ((.50, .46), (.50, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "A": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "H": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "L": [((0, 0), (0, .93)), ((0, 0), (.50, 0))],
    "O": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "S": [((.55, .93), (0, .93)), ((0, .93), (0, .48)), ((0, .48), (.55, .48)), ((.55, .48), (.55, .05)), ((.55, .05), (0, .05))],
    "P": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .46), (.55, .93)), ((0, .46), (.55, .46))],
    "T": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "I": [((.21, 0), (.21, .93))],
    "N": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Z": [((0, .93), (.55, .93)), ((.55, .93), (0, 0)), ((0, 0), (.55, 0))],
    "R": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .46), (.55, .93)), ((0, .46), (.55, .46)), ((.28, .46), (.60, 0))],
}


def _adv(ch):
    return .38 if ch == " " else (.55 if ch == "I" else .72)


def _text_width(s, h):
    adv = sum(_adv(c) * h for c in s[:-1])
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
            x += _adv(ch) * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += _adv(ch) * h


# ------------------------------------------------------------------ facade helpers
def _joints(m, w, ops, color, v0=.35, step=JSTEP, hh=.03, n=.025, vertical=False):
    """Thin proud shadow lines between the cladding panels, split around openings."""
    if w.L < 1.2 or w.H < 1.0:
        return
    if not vertical:
        v = v0
        while v < w.H - .06:
            ov = [o for o in ops if o.v - 1e-6 < v + hh and v < o.v + o.h - 1e-6]
            xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in ov} | {max(0., min(o.u + o.w, w.L)) for o in ov})
            for a, b in zip(xs, xs[1:]):
                if b - a < .1:
                    continue
                mid = (a + b) / 2
                if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 for o in ov):
                    continue
                m.panel("concrete_panel", w, a, v, b - a, hh, n, _tint(color, JOINT))
            v += step
    else:
        u = v0
        while u < w.L - .06:
            ov = [o for o in ops if o.u - 1e-6 < u + .03 and u < o.u + o.w - 1e-6]
            ys = sorted({0.0, w.H} | {max(0., min(o.v, w.H)) for o in ov} | {max(0., min(o.v + o.h, w.H)) for o in ov})
            for a, b in zip(ys, ys[1:]):
                if b - a < .1:
                    continue
                mid = (a + b) / 2
                if any(o.v - 1e-6 < mid < o.v + o.h + 1e-6 for o in ov):
                    continue
                m.panel("concrete_panel", w, u, a, .03, b - a, n, _tint(color, JOINT + .14))
            u += 1.3


def win(m, w, u, v, wd, h, r, frame=FRAME, glass=None, mull=True, sill=True):
    """Window in an already-cut opening: white surround, recessed glass in one of
    four tones, centre mullion, thin sill. No two windows get the same glass."""
    gc = glass or r.choice(GLASS)
    if m is None:
        return
    m.block("pvc", w, u - .05, v + h - .02, wd + .10, .07, 0, .045, frame)          # head
    m.block("pvc", w, u - .05, v - .05, wd + .10, .07, 0, .045, frame)              # sill rail
    m.block("pvc", w, u - .05, v + .02, .07, h - .04, 0, .045, frame)               # jambs
    m.block("pvc", w, u + wd - .02, v + .02, .07, h - .04, 0, .045, frame)
    m.panel("glass", w, u + .02, v + .02, wd - .04, h - .04, -.10, gc)
    if mull:
        m.block("pvc", w, u + wd / 2 - .025, v + .02, .05, h - .04, 0, .035, frame)
    if sill:
        m.block("concrete", w, u - .08, v - .07, wd + .16, .06, 0, .07, CONC)


def build(b, m, lod, r, P):
    ring = list(b.ring)
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    zup = zg + GH0
    ws = [t[1] for t in walls(ring, holes, z0, z1)][:len(ring)]
    Ls = [w.L for w in ws]

    # ---------------------------------------------------------------- lod 2: two flat prisms
    if lod == 2:
        m.prism("flat", ring, z0, zup, [], color=WHITE)
        m.prism("flat", ring, zup, z1, [], color=ORANGE, top_color=ROOF)
        m.prism("flat", ring, z1, z1 + PAR, [], color=ORANGE)
        return

    # ---------------------------------------------------------------- openings per edge (zg-relative)
    OPS_UP, OPS_LOW = {}, {}

    def op(i, u, v, wd, h, depth=.22):
        w = ws[i]
        OPS_UP.setdefault(i, []).append(Opening(u, zg + v - zup, wd, h, depth=depth))

    def oplo(i, u, v, wd, h, depth=.22):
        OPS_LOW.setdefault(i, []).append(Opening(u, zg + v - z0, wd, h, depth=depth))

    # south facade (edge 13): two tall rows, group of three + group of two
    for u in (3.9, 5.7, 7.5, 10.7, 12.5):
        op(13, u, RA[0], 1.4, RA[1] - RA[0])
        op(13, u, RB[0], 1.4, RB[1] - RB[0])
    for u, wd in ((5.5, 1.1), (9.4, .9), (10.9, 1.2), (17.3, 1.3)):
        oplo(13, u, .9, wd, 2.1)
    oplo(13, 13.9, 0.0, 2.4, 3.1, depth=.35)                       # entrance portal
    # south-east return (edge 0): arched window + slot, louvre bay on the ground
    op(0, 5.75, 4.9, 1.0, 3.1)
    op(0, 7.0, RB[0], .5, RB[1] - RB[0])
    oplo(0, 1.7, .9, 1.0, 2.1)
    # east wing (edge 4): three short rows over the gold glass band
    for v0, v1 in (R1, R2, R3):
        for u in (2.5, 4.2, 7.0, 8.7):
            op(4, u, v0, 1.35, v1 - v0)
    oplo(4, 1.9, .35, 8.6, 3.0, depth=.18)                          # gold glazing
    # service faces
    op(7, 5.5, 4.9, 1.2, 2.0); op(7, 8.0, 4.9, 1.2, 2.0)
    oplo(7, 1.6, 0.0, 2.2, 2.6, depth=.2)
    for u in (3.0, 6.5, 10.0):
        op(8, u, 4.9, 1.2, 2.0); op(8, u, 9.2, 1.2, 2.0)
    op(11, 2.5, 4.9, 1.2, 2.0); op(11, 6.2, 4.9, 1.2, 2.0)
    oplo(11, 4.3, 0.0, 1.6, 2.4, depth=.2)
    op(12, 3.2, 4.9, 1.2, 2.0); op(12, 3.2, 9.2, 1.2, 2.0)
    oplo(12, 3.2, .9, 1.2, 2.1)

    # ---------------------------------------------------------------- walls, cladding, joints
    for i, w in enumerate(ws):
        ops_up = OPS_UP.get(i, [])
        ops_lo = OPS_LOW.get(i, [])
        if Ls[i] < 1.2:                                             # e9: plain white sliver, part of the core mass
            m.wall("concrete_panel", w, [], color=WHITE)
            continue
        if i in CORE:                                               # white full height
            m.wall("concrete_panel", w, [], color=WHITE)
            if lod == 0:
                _joints(m, w, [], WHITE, v0=.30)
            continue
        # tower segments (stair volume at the corners of edges 13 / 12)
        tw = (0.0, 2.7) if i == 13 else ((6.76, 9.46) if i == 12 else None)
        main = (2.7, Ls[13]) if i == 13 else ((0.0, 6.76) if i == 12 else (0.0, Ls[i]))
        if tw:
            m.wall("concrete_panel", w.sub(tw[0], tw[1], z0, z1), [], color=WHITE)
            if lod == 0:
                _joints(m, w.sub(tw[0], tw[1], z0, z1), [], WHITE, v0=.30)
            # cap the 0.22 m slot where the recessed ground floor runs into the tower
            if i == 13:
                m.wall("concrete_panel", Wall(w.at(2.7, 0, 0)[:2], w.at(2.7, 0, -.22)[:2], z0, zup), [], color=WHITE)
            else:
                m.wall("concrete_panel", Wall(w.at(6.76, 0, -.22)[:2], w.at(6.76, 0, 0)[:2], z0, zup), [], color=WHITE)
        mu0, mu1 = main
        wup = w.sub(mu0, mu1, zup, z1)
        wlow = w.sub(mu0, mu1, z0, zup, n=-0.22)
        sh = lambda o: Opening(o.u - mu0, o.v, o.w, o.h, depth=o.depth)
        ops_u = [sh(o) for o in ops_up if o.u >= mu0 - .01 and o.u + o.w <= mu1 + .01] if lod == 0 else []
        ops_l = [sh(o) for o in ops_lo if o.u >= mu0 - .01 and o.u + o.w <= mu1 + .01] if lod == 0 else []
        m.wall("concrete_panel", wup, ops_u, color=ORANGE)
        m.wall("concrete_panel", wlow, ops_l, color=WHITE)
        if lod == 0:
            _joints(m, wup, ops_u, ORANGE, v0=JSTEP * .6)
            _joints(m, wup, ops_u, ORANGE, v0=.65, vertical=True)
            _joints(m, wlow, ops_l, WHITE, v0=.30, vertical=True)
            # shadow soffit under the overhang
            vs = zup - z0
            m.quad("concrete_panel", w.at(mu0, vs, 0), w.at(mu0, vs, -.22), w.at(mu1, vs, -.22), w.at(mu1, vs, 0),
                   color=_tint(ORANGE, .8))

    # corner posts: fill the ~0.31 m slot between two recessed ground-floor walls
    # (only at band/band corners; band/full-height corners meet within a few mm)
    for vj in (0, 5, 6, 7, 8, 12):
        i = (vj - 1) % len(ring)
        C = np.array(ring[vj], float)
        da = C - np.array(ring[i], float); da /= np.linalg.norm(da)
        db = np.array(ring[(vj + 1) % len(ring)], float) - C; db /= np.linalg.norm(db)
        na, nb = np.asarray(ws[i].n, float), np.asarray(ws[vj].n, float)
        m.prism("concrete_panel", [tuple(C - .30 * da), tuple(C), tuple(C + .30 * db), tuple(C - .40 * (na + nb))],
                z0, zup, [], color=WHITE)

    # ---------------------------------------------------------------- windows (lod 0)
    if lod == 0:
        for i, w in enumerate(ws):
            if i in CORE or Ls[i] < 1.2:
                continue
            mu0, mu1 = (2.7, Ls[13]) if i == 13 else ((0.0, 6.76) if i == 12 else (0.0, Ls[i]))
            wup = w.sub(mu0, mu1, zup, z1)
            wlow = w.sub(mu0, mu1, z0, zup, n=-.22)
            for o in OPS_UP.get(i, []):
                if i == 0 and abs(o.u - 5.75) < .01:
                    continue                                        # arched window built below
                win(m, wup, o.u - mu0, o.v, o.w, o.h, r)
            for o in OPS_LOW.get(i, []):
                if i == 13 and o.u > 13.5 and o.u < 16.6:
                    continue                                        # portal built below
                win(m, wlow, o.u - mu0, o.v, o.w, o.h, r, mull=o.w > 1.0)
        # white insert panels between the grouped windows (local u: w13 starts at 2.7)
        w13 = ws[13].sub(2.7, Ls[13], zup, z1)
        for v0, v1 in (RA, RB):
            for u in (2.6, 4.4, 9.4):
                m.panel("concrete_panel", w13, u, zg + v0 - zup, .4, v1 - v0, .05, WHITE)
        w4 = ws[4].sub(0.0, Ls[4], zup, z1)
        for v0, v1 in (R1, R2, R3):
            for u in (3.85, 8.35):
                m.panel("concrete_panel", w4, u, zg + v0 - zup, .35, v1 - v0, .05, WHITE)
        # logo panel above the facade lettering
        m.panel("concrete_panel", w13, 13.75, zg + 9.75 - zup, 1.0, 1.0, .05, WHITE)
        # arched window on the south-east return
        w0 = ws[0].sub(0.0, Ls[0], zup, z1)
        uc, vr = 6.25, zg + 7.5 - zup
        m.panel("glass", w0, 5.77, zg + 4.92 - zup, .96, 2.56, -.10, r.choice(GLASS))
        for k in range(6):
            a0 = math.pi * k / 6; a1 = math.pi * (k + 1) / 6
            p0 = (uc + .48 * math.cos(a0), vr + .48 * math.sin(a0)); p1 = (uc + .48 * math.cos(a1), vr + .48 * math.sin(a1))
            m.tri("glass", [w0.at(uc, vr, -.10), w0.at(*p0, -.10), w0.at(*p1, -.10)], None, r.choice(GLASS))
            q0 = (uc + .56 * math.cos(a0), vr + .56 * math.sin(a0)); q1 = (uc + .56 * math.cos(a1), vr + .56 * math.sin(a1))
            m.quad("pvc", w0.at(*p0, .02), w0.at(*q0, .02), w0.at(*q1, .02), w0.at(*p1, .02), FRAME)
        m.block("pvc", w0, 5.68, zg + 4.85 - zup, .07, 2.63, 0, .045, FRAME)
        m.block("pvc", w0, 6.75, zg + 4.85 - zup, .07, 2.63, 0, .045, FRAME)
        m.block("concrete", w0, 5.66, zg + 4.83 - zup, 1.14, .06, 0, .07, CONC)
        # orange louvre fins over the ground-floor bay on edge 0
        w0l = ws[0].sub(0.0, Ls[0], z0, zup, n=-.22)
        for k in range(7):
            m.block("metal", w0l, 3.6 + k * .30, zg + .15 - z0, .09, 3.15, .02, .17, ORANGE_D)
        # gold glazing: mullions + orange fins in front
        w4l = ws[4].sub(0.0, Ls[4], z0, zup, n=-.22)
        m.panel("glass", w4l, 1.9, zg + .35 - z0, 8.6, 3.0, -.14, r.choice(GOLD))
        for k in range(1, 6):
            m.block("metal_dark", w4l, 1.9 + k * 1.433 - .03, zg + .35 - z0, .06, 3.0, -.12, -.02, DARK)
        for k in range(6):
            m.block("metal", w4l, .25 + k * .30, zg + .20 - z0, .10, 3.35, .02, .17, ORANGE_D)

    # ---------------------------------------------------------------- lod 0/1: entrance
    w13 = ws[13]
    nrm = np.array([w13.n[0], w13.n[1]])
    pre = Wall(tuple(np.array(w13.p, float) + w13.d * 13.9 - nrm * .57), tuple(np.array(w13.q, float) - (w13.q - w13.p) / Ls[13] * (Ls[13] - 16.3) - nrm * .57), z0, zup)
    # (storefront plane: portal u 13.9..16.3 pushed back .57 from the ring line)
    gu0, gu1 = 14.05, 16.15
    m.panel("flat", pre, gu0 - 13.9 - .1, zg + .08 - z0, 2.3, 2.9, -.25, "#2c2f31")     # dark backing
    m.panel("glass", pre, gu0 - 13.9, zg + .10 - z0, gu1 - gu0, 2.85, -.10, GLASS[1])
    f = .07
    m.block("metal_dark", pre, gu0 - 13.9 - f, zg + 2.95 - z0, gu1 - gu0 + 2 * f, f, 0, .05, DARK)
    m.block("metal_dark", pre, gu0 - 13.9 - f, zg + .03 - z0, gu1 - gu0 + 2 * f, f, 0, .05, DARK)
    m.block("metal_dark", pre, gu0 - 13.9 - f, zg + .10 - z0, f, 2.85, 0, .05, DARK)
    m.block("metal_dark", pre, gu1 - 13.9, zg + .10 - z0, f, 2.85, 0, .05, DARK)
    vt = zg + 2.45 - z0
    m.block("metal_dark", pre, gu0 - 13.9 + .05, vt - .03, gu1 - gu0 - .10, .06, .01, .06, DARK)
    dm = (gu0 + gu1) / 2 - 13.9
    m.block("metal_dark", pre, dm - .035, zg + .10 - z0, .07, 2.35, .01, .06, DARK)   # single centre mullion
    m.panel("door", pre, dm - .90, zg + .16 - z0, .86, 2.23, -.06, "#39424a")
    m.panel("door", pre, dm + .04, zg + .16 - z0, .86, 2.23, -.06, "#39424a")
    for du in (-.12, .12):
        m.block("metal_dark", pre, dm + du - .02, zg + .95 - z0, .04, .60, -.03, .02, "#8d9294")
    # stone platform at the entrance (the terrain here is level: a low podium, not a flight)
    a = w13.at(13.2, 0, -.22); bb = w13.at(17.0, 0, -.22)
    c = w13.at(17.0, 0, 1.35); dd = w13.at(13.2, 0, 1.35)
    m.prism("stone", [tuple(np.array(a)[:2]), tuple(np.array(bb)[:2]), tuple(np.array(c)[:2]), tuple(np.array(dd)[:2])],
            z0 + .1, zg + .02, [], color=STONE)
    # service doors
    for i, u, wd in ((7, 1.6, 2.2), (11, 4.3, 1.6)):
        wl = ws[i].sub(0.0, Ls[i], z0, zup, n=-.22)
        m.panel("metal", wl, u, zg - z0, wd, 2.5, -.06, "#7f8488")
        m.block("metal_dark", wl, u - .06, zg + 2.5 - z0, wd + .12, .06, 0, .04, DARK)
        m.block("metal_dark", wl, u - .06, zg - z0, .06, 2.5, 0, .04, DARK)
        m.block("metal_dark", wl, u + wd, zg - z0, .06, 2.5, 0, .04, DARK)

    # ---------------------------------------------------------------- facade lettering (south)
    w13up = ws[13].sub(2.7, Ls[13], zup, z1)
    h = .42
    sign_text(m, w13up, 12.55, zg + 8.55 - zup, h, "HOSPITAL", "#eef0ea", .07)
    sign_text(m, w13up, 12.55, zg + 7.95 - zup, h, "SAINT LAZAR", "#eef0ea", .07)

    # ---------------------------------------------------------------- roof: deck, parapet, coping
    m.polygon("roof_bitumen", ring, z1, holes, ROOF)
    segs = []
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        w = ws[i]
        col = WHITE if i in CORE else ORANGE
        if i == 13:
            segs.append((w.sub(0, 2.7, z1, z1 + PAR), WHITE)); segs.append((w.sub(2.7, Ls[13], z1, z1 + PAR), ORANGE))
        elif i == 12:
            segs.append((w.sub(0, 6.76, z1, z1 + PAR), ORANGE)); segs.append((w.sub(6.76, 9.46, z1, z1 + PAR), WHITE))
        else:
            segs.append((w.sub(0, Ls[i], z1, z1 + PAR), col))
    for wseg, col in segs:
        m.block("concrete_panel", wseg, 0, 0, wseg.L, PAR, -.24, 0, col)
        m.block("metal", wseg, 0, PAR - .02, wseg.L, .065, -.30, .06, COPING)

    # rooftop sign on the east parapet
    w4p = ws[4].sub(0.0, Ls[4], z1, z1 + PAR)
    txt = "БОЛНИЦА СВЕТИ ЛАЗАР"
    hh = .77
    sign_text(m, w4p, (Ls[4] - _text_width(txt, hh)) / 2, .14, hh, txt, BLUE, .06)

    # ---------------------------------------------------------------- roof furniture (lod 0)
    if lod == 0:
        m.prism("concrete_panel", [(3926.2, -2011.9), (3928.0, -2011.9), (3928.0, -2009.9), (3926.2, -2009.9)],
                z1, z1 + 2.4, [], color=WHITE)
        # lattice mast
        mx, my = 3925.4, -2011.0
        zt = z1 + 4.6
        for sx in (-.35, .35):
            for sy in (-.35, .35):
                m.tube("metal", [(mx + sx, my + sy, z1), (mx + sx, my + sy, zt)], .035, sides=4)
        for k in range(9):
            zz = z1 + .4 + k * .5
            m.tube("metal", [(mx - .35, my - .35, zz), (mx + .35, my - .35, zz), (mx + .35, my + .35, zz), (mx - .35, my + .35, zz), (mx - .35, my - .35, zz)], .022, sides=4)
        for sx, sy in ((-.35, -.35), (.35, -.35), (.35, .35), (-.35, .35)):
            m.tube("metal", [(mx + sx, my + sy, z1 + .2), (mx - sx, my - sy, z1 + 2.4)], .018, sides=4)
        m.tube("metal", [(mx, my, zt), (mx, my, zt + 1.2)], .02, sides=4)
        # antenna rod on the east wing roof
        m.tube("metal", [(3930.8, -2004.0, z1), (3930.8, -2004.0, z1 + 3.2)], .025, sides=4)
        m.tube("metal", [(3929.9, -2004.0, z1 + 2.6), (3931.7, -2004.0, z1 + 2.6)], .018, sides=4)
        # vent boxes
        for x, y in ((3927.5, -2001.5), (3931.0, -1999.0), (3919.0, -2017.5)):
            m.prism("concrete", [(x - .35, y - .3), (x + .35, y - .3), (x + .35, y + .3), (x - .35, y + .3)], z1, z1 + .55, [], color=_tint(ROOF, 1.5))
        # AC units on the service faces
        for i, us in ((7, (3.8, 8.6)), (8, (4.7, 8.2)), (11, (1.2, 7.4))):
            wup = ws[i].sub(0.0, Ls[i], zup, z1)
            for u in us:
                ac_unit(m, wup, u, zg + 7.75 - zup, r)
    else:
        m.tube("metal", [(3925.4, -2011.0, z1), (3925.4, -2011.0, z1 + 4.6)], .05, sides=4)

    # ---------------------------------------------------------------- lod 1: flat glass, no joinery
    if lod == 1:
        for i, w in enumerate(ws):
            if i in CORE or Ls[i] < 1.2:
                continue
            mu0, mu1 = (2.7, Ls[13]) if i == 13 else ((0.0, 6.76) if i == 12 else (0.0, Ls[i]))
            wup = w.sub(mu0, mu1, zup, z1)
            wlow = w.sub(mu0, mu1, z0, zup, n=-.22)
            for o in OPS_UP.get(i, []):
                m.panel("glass", wup, o.u - mu0, o.v, o.w, o.h, .02, r.choice(GLASS))
            for o in OPS_LOW.get(i, []):
                if i == 13 and 13.5 < o.u < 16.6:
                    m.panel("glass", wlow, o.u - mu0, o.v, o.w, o.h, .02, GLASS[1])
                elif i == 4:
                    m.panel("glass", wlow, o.u - mu0, o.v, o.w, o.h, .02, r.choice(GOLD))
                elif i in (7, 11) and o.v < 1.0:
                    m.panel("metal", wlow, o.u - mu0, o.v, o.w, o.h, .02, "#7f8488")
                else:
                    m.panel("glass", wlow, o.u - mu0, o.v, o.w, o.h, .02, r.choice(GLASS))