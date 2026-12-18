"""Театрална работилница Сфумато (Sfumato Theatre Workshop), cell c32_19.

A modest two-storey civic building (717 m2, eaves 7.5 m) converted into an independent
theatre: sun-faded ochre-cream plaster over a grey stone plinth, a regular 3.2 m bay rhythm
with tall ground-floor windows (theatre/foyer light) and smaller upper-floor windows with
white surrounds, a thin cream string course between the floors and a cornice under the flat
roof. The entrance sits on the south face of the southern protrusion: a recessed portal with
a three-light glass storefront (narrow sidelights, 1.9 m double door, transom), a thin
concrete canopy, two broad low steps down to the yard, a theatre poster case beside the door
and the house name in dark-grey stroke letters above the canopy. On the protrusion's east
face the restaurant "Скарабар" has its own glazed front under an olive fascia board.
The long north and side walls carry a few AC units and lighter/darker plaster repair patches.

No reference photo exists for this building; colours follow the district's faded-plaster
palette (docs/SOFIA.md). Geometry comes from the cadastre ring; terrain around the site is
flat at about -47.9, the entrance floor at zg = -47.79.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import walls, _tint, _deck
from parts.clutter import ac_unit
from signs import sign_uv

# ------------------------------------------------------------------ palette (faded, muted)
PLASTER = "#cfc1a2"       # sun-faded warm ochre-cream plaster
TRIM = "#ddd3b8"          # cream: string course, cornice
STONE = "#827c73"         # grey stone plinth, reads clearly under the pale plaster
FRAME = "#e6e3da"         # white-painted window surrounds
GLASS_D = ("#3b464e", "#46525a", "#333d45")   # dark glass, three tones: real glazing never matches
DOOR = "#42514a"          # dark green entrance doors
CONC = "#c2beb2"          # canopy, steps
DARK = "#3a3f42"          # metal furniture, shadow gaps
SIGN_TX = "#4a4e52"       # dark grey stroke lettering on the plaster
FASCIA = "#46523f"        # muted olive restaurant fascia
FASCIA_TX = "#e7e1cf"     # cream letters on the fascia
ROOF = "#61605a"          # bitumen deck, dark from above

PL_H = 0.55               # stone plinth height above zg (visible over the yard)
FL = 3.75                 # storey height ((z1 - zg) / 2)
GW, GH, GV = 1.5, 2.25, 0.55      # ground-floor window w, h, sill above zg
UW, UH, UV = 1.4, 1.75, 0.95      # upper-floor window w, h, sill above the floor line
PC, PW, PH = 7.96, 3.0, 3.05      # entrance portal: centre, width, height on the south face
RECESS = 0.18             # storefront stands this far behind the wall face

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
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


def outward(w):
    """Unit outward normal of a Wall (ring is counter-clockwise)."""
    dx, dy = w.q[0] - w.p[0], w.q[1] - w.p[1]
    L = math.hypot(dx, dy) or 1.0
    return (dy / L, -dx / L)


# frame style -> (frame width, colour, material, how far it sticks out)
STYLES = {"white": (.055, "#ddd9cf", "pvc", .035),
          "old": (.085, "#8f8a7e", "wood", .12),
          "brown": (.050, "#5c4936", "metal", .035),
          "dark": (.050, "#363a3e", "metal_dark", .035)}


def win(m, w, u, v, wd, h, lod, r):
    """One window, local copy: painted frame whose style VARIES per opening, dark recessed
    glass in one of three tones, mullion + transom, concrete sill. parts.windows glass is a
    uniform light blue; here no two windows read the same."""
    f, fc, fmat, out = STYLES[r.choice(["white", "white", "old", "brown", "dark"])]
    gc = r.choice(GLASS_D)
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, gc)
        return
    m.block(fmat, w, u, v + h - f, wd, f, 0, out, fc)                       # head
    m.block(fmat, w, u, v, wd, f, 0, out, fc)                               # sill rail
    m.block(fmat, w, u, v + f, f, h - 2 * f, 0, out, fc)                    # jambs
    m.block(fmat, w, u + wd - f, v + f, f, h - 2 * f, 0, out, fc)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.08, gc)
    m.block(fmat, w, u + wd / 2 - .025, v + f, .05, h - 2 * f, 0, out - .012, fc)   # mullion
    m.block(fmat, w, u + f, v + h * .62, wd - 2 * f, .05, 0, out - .012, fc)        # transom
    m.block("concrete", w, u - .06, v - .05, wd + .12, .05, 0, .08, "#b6b1a6")      # sill


def build(b, m, lod, r, P):
    ring = list(b.ring)                       # outlines are counter-clockwise
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    E = {e["i"]: e for e in (b.get("edges") or [])}
    ws = {i: t[1] for i, t in enumerate(walls(ring, holes, z0, z1))}

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg + PL_H, [], color=STONE)
        m.prism("flat", ring, zg + PL_H, z1, [], color=PLASTER)
        return

    # ---------------------------------------------------------------- walls: plaster with all openings
    # per-edge plan: which bays carry windows, special ground-floor treatments
    ops_all = {}
    for i, w in ws.items():
        if w.L < 0.3:
            continue
        party = (E.get(i) or {}).get("party", 0.0) > 0.5
        ops_lo, ops_hi = [], []
        n = max(1, round(w.L / 3.2)) if w.L >= 2.4 else 0
        s = w.L / n if n else 0.0
        for k in range(n):
            uc = (k + .5) * s
            if party or s < 2.3:
                continue
            lo = True                                          # ground-floor bay usable?
            if i == 5 and abs(uc - PC) < PW / 2 + 0.8:
                lo = False                                     # the portal
            if i == 6:
                lo = False                                     # the whole face is the shopfront
            if lo and uc - GW / 2 > 0.25 and uc + GW / 2 < w.L - 0.25:
                ops_lo.append(Opening(uc - GW / 2, zg + GV - z0, GW, GH, depth=.30))
            if uc - UW / 2 > 0.25 and uc + UW / 2 < w.L - 0.25:
                ops_hi.append(Opening(uc - UW / 2, zg + FL + UV - z0, UW, UH, depth=.30))
        if i == 5 and not party:
            ops_lo.append(Opening(PC - PW / 2, zg - z0, PW, PH, depth=.35))
        if i == 6 and not party and w.L > 3.0:
            ops_lo.append(Opening(0.45, zg + 0.05 - z0, w.L - 0.90, 2.45, depth=.30))
        ops_all[i] = (ops_lo, ops_hi)
        m.wall("plaster", w, ops_lo + ops_hi, color=_tint(PLASTER, 1.0))

    # ---------------------------------------------------------------- stone plinth band
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        v1 = (zg + PL_H) - z0
        ops = ops_all[i][0]
        xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in ops} | {max(0., min(o.u + o.w, w.L)) for o in ops})
        for a, bb in zip(xs, xs[1:]):
            if bb - a < .08:
                continue
            mid = (a + bb) / 2
            if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 and o.v - 1e-6 < v1 for o in ops):
                continue
            m.panel("stone", w, a, 0.0, bb - a, v1, .045, _tint(STONE, .98))

    # ---------------------------------------------------------------- string course + cornice
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        m.panel("plaster", w, 0, (zg + FL - 0.18) - z0, w.L, 0.22, .06, TRIM)           # between floors
        m.panel("plaster", w, 0, (z1 - 0.55) - z0, w.L, 0.30, .09, TRIM)                # cornice under the eaves

    # ---------------------------------------------------------------- windows
    for i, w in ws.items():
        ops_lo, ops_hi = ops_all[i]
        for o in ops_lo:
            if o.v < (zg - z0) + 0.3 and i in (5, 6):
                continue                                        # portal / shopfront: built separately
            win(m, w, o.u, o.v, o.w, o.h, lod, r)
        for o in ops_hi:
            win(m, w, o.u, o.v, o.w, o.h, lod, r)

    # ---------------------------------------------------------------- plaster repair patches
    for i in (1, 3, 7, 5, 0):
        w = ws[i]
        for _ in range(2 if i == 1 else 1):
            u = r.uniform(1.5, max(1.6, w.L - 3.1))
            f = r.choice([1.12, 0.88, 1.06])
            m.panel("plaster", w, u, (zg + 3.05) - z0, 1.6, 1.6, .015, _tint(PLASTER, f))

    # ---------------------------------------------------------------- AC units between the floors
    if lod == 0:
        for i, us in ((2, (2.6, 8.9)), (7, (10.2,)), (1, (20.4, 41.5))):
            w = ws[i]
            for u in us:
                if u + 0.8 < w.L:
                    ac_unit(m, w, u, (zg + 2.93) - z0, r)

    # ---------------------------------------------------------------- entrance on edge 5 (south)
    w5 = ws[5]
    nrm = np.array(outward(w5))
    p5 = np.array(w5.p, float) - nrm * RECESS
    q5 = np.array(w5.q, float) - nrm * RECESS
    fw = Wall(tuple(p5), tuple(q5), z0, z1)                     # recessed storefront plane
    u0, u1 = PC - PW / 2 + 0.09, PC + PW / 2 - 0.09             # storefront between the portal returns
    vg0, vg1 = (zg + 0.10) - z0, (zg + 2.85) - z0
    m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
    f = .07
    m.block("pvc", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .05, FRAME)               # head
    m.block("pvc", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .05, FRAME)           # sill
    m.block("pvc", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .05, FRAME)                     # jambs
    m.block("pvc", fw, u1, vg0, f, vg1 - vg0, -.02, .05, FRAME)
    dm = (u0 + u1) / 2
    for du in (-PW / 4 + 0.02, PW / 4 - 0.02):                 # door sidelight mullions
        m.block("pvc", fw, dm + du - .035, vg0, .07, vg1 - vg0, .01, .06, FRAME)
    vt = (zg + 2.25) - z0                                      # transom over the doors
    m.block("pvc", fw, dm - PW / 4 + .05, vt - .03, PW / 2 - .10, .06, .01, .06, FRAME)
    m.panel("door", fw, dm - PW / 4 + .09, vg0 + .06, PW / 2 - .18, vt - vg0 - .12, .03, DOOR)   # double door
    m.block("metal_dark", fw, dm - .03, vg0 + .06, .06, vt - vg0 - .12, .03, .07, DARK)          # meeting stile
    for du in (-.10, .10):                                     # door handles
        m.block("metal_dark", fw, dm + du - .02, (zg + 1.00) - z0, .04, .55, .03, .09, DARK)

    if lod == 0:
        # thin concrete canopy over the portal
        m.block("concrete", w5, PC - 1.9, (zg + 2.85) - z0, 3.8, 0.12, -.04, 1.15, CONC)
        # two broad low steps: the yard is ~11 cm below the entrance floor
        def step(ua, ub, depth, top):
            a = np.array(w5.at(ua, 0, 0))[:2] + nrm * 0.0
            ringp = [tuple(np.array(w5.at(ua, 0, 0))[:2]), tuple(np.array(w5.at(ub, 0, 0))[:2]),
                     tuple(np.array(w5.at(ub, 0, 0))[:2] + nrm * depth), tuple(np.array(w5.at(ua, 0, 0))[:2] + nrm * depth)]
            m.prism("concrete", ringp, z0 + 0.1, top, [], color=_tint(CONC, .97))
        step(PC - 2.2, PC + 2.2, 0.85, zg - 0.11)
        step(PC - 2.0, PC + 2.0, 1.25, zg - 0.22)
        # theatre poster case beside the door
        pu0, pv0, pw2, ph2 = 5.50, (zg + 0.95) - z0, 0.95, 1.35
        m.block("metal_dark", w5, pu0, pv0 - .05, pw2, ph2 + .10, 0, .07, "#565b60")
        uv = sign_uv("poster_concert")
        m.quad("sign", w5.at(pu0 + .05, pv0, .095), w5.at(pu0 + pw2 - .05, pv0, .095),
               w5.at(pu0 + pw2 - .05, pv0 + ph2, .095), w5.at(pu0 + .05, pv0 + ph2, .095), uv=uv)
        # house name above the canopy
        txt = "ТЕАТРАЛНА РАБОТИЛНИЦА СФУМАТО"
        h = .26
        sw5 = Wall(w5.p, w5.q, z0, z1)
        sign_text(m, sw5, PC - _text_width(txt, h) / 2, (zg + 3.18) - z0, h, txt, SIGN_TX, .03)
    else:
        sw5 = Wall(w5.p, w5.q, z0, z1)
        txt = "ТЕАТРАЛНА РАБОТИЛНИЦА СФУМАТО"
        h = .26
        sign_text(m, sw5, PC - _text_width(txt, h) / 2, (zg + 3.18) - z0, h, txt, SIGN_TX, .03)

    # ---------------------------------------------------------------- restaurant "Скарабар" on edge 6
    w6 = ws[6]
    n6 = np.array(outward(w6))
    fw6 = Wall(tuple(np.array(w6.p, float) - n6 * 0.15), tuple(np.array(w6.q, float) - n6 * 0.15), z0, z1)
    sg0, sg1 = (zg + 0.12) - z0, (zg + 2.42) - z0
    m.panel("glass", fw6, 0.55, sg0, w6.L - 1.10, sg1 - sg0, 0, GLASS_D[0])
    f = .07
    m.block("pvc", fw6, 0.48, sg1, w6.L - 0.96, f, -.02, .05, FRAME)
    m.block("pvc", fw6, 0.48, sg0 - f, w6.L - 0.96, f, -.02, .05, FRAME)
    m.block("pvc", fw6, 0.48, sg0, f, sg1 - sg0, -.02, .05, FRAME)
    m.block("pvc", fw6, w6.L - 0.55, sg0, f, sg1 - sg0, -.02, .05, FRAME)
    dc = w6.L / 2
    for u in (dc - 0.45, dc + 0.45):                           # door mullions
        m.block("pvc", fw6, u - .035, sg0, .07, sg1 - sg0, .01, .06, FRAME)
    m.panel("door", fw6, dc - 0.38, sg0 + .05, 0.76, 2.05, .03, "#4a3f33")               # wood-toned door
    m.block("metal_dark", fw6, dc + 0.30, (zg + 1.00) - z0, .04, .50, .03, .09, DARK)    # handle
    m.block("pvc", fw6, 0.55, (zg + 2.17) - z0, w6.L - 1.10, .06, .01, .06, FRAME)       # transom
    if lod == 0:
        # fascia board with the restaurant name
        fb0, fb1 = (zg + 2.62) - z0, (zg + 3.30) - z0
        m.block("flat", w6, 0.20, fb0, w6.L - 0.40, fb1 - fb0, 0, .14, FASCIA)
        txt = "СКАРАБАР"
        h = .34
        sf6 = Wall(w6.p, w6.q, z0, z1)
        sign_text(m, sf6, (w6.L - _text_width(txt, h)) / 2, fb0 + (fb1 - fb0 - h) / 2, h, txt, FASCIA_TX, .16)

    # ---------------------------------------------------------------- flat roof: deck + low parapet
    _deck(m, ring, holes, z1, lod, r, ROOF, wall=PLASTER, parapet=.40)
    if lod == 0:
        # two low vents so the deck is not a bare sheet from above (tested inside the ring)
        for x, y in ((4704.0, 2271.0), (4738.0, 2271.0)):
            m.prism("concrete", [(x - .45, y - .35), (x + .45, y - .35), (x + .45, y + .35), (x - .45, y + .35)],
                    z1 + .02, z1 + .50, [], color=_tint(ROOF, 1.45))