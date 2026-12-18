"""Държавна комисия по сигурността на информацията (State commission on information
security), Козлодуй 4, Oborishte - a modest four-storey government office block of the
1960s-70s (1002 m2 plan, eaves 11.4 m, storeys 2.85 m).

Look: a plain institutional slab on the cadastre ring - pale sun-faded grey-beige
plaster over a grey stone plinth, a very regular 3.2 m bay rhythm with taller
ground-floor office windows and smaller upper ones (white/old/brown frames, dark
recessed glass in three tones), thin string courses on every floor line and a
cornice under the flat roof. The main entrance stands in the middle of the long
south face (edge 2, Козлодуй): a recessed dark-glass portal with a double door,
a thin concrete canopy, broad low steps down to the pavement and the house name
in two lines of dark stroke lettering above. A few AC units, plaster repair
patches and downpipes keep the facades from reading as one sheet.

No reference photo exists for this building; colours follow docs/SOFIA.md
(muted, sun-faded). Geometry comes from the cadastre ring; the terrain around
the site is flat at about -41.4, the entrance floor at zg = -41.25.

Params: wall_color, wall_color2, accent, roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import walls, _tint, _deck
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe

# ------------------------------------------------------------------ palette (muted, sun-faded)
PLASTER = "#c9c2b1"       # pale warm grey-beige plaster, 1960s institutional
STONE = "#8f8a7d"         # grey stone plinth
TRIM = "#d9d3c3"          # cream: string courses, cornice
FRAME = "#e2ded2"         # white-painted window surrounds
GLASS_D = ("#4c5865", "#586775", "#455261")     # grey-blue glass, three tones
DOOR = "#3f4a44"          # dark green entrance doors
CONC = "#b7b3a7"          # canopy, steps
DARK = "#3a3f42"          # metal furniture, shadow gaps
SIGN_TX = "#2f3a46"       # dark slate-blue stroke lettering
ROOF_C = "#7e7c76"        # flat roof deck

PL_H = 0.90               # stone plinth height above zg
FL = 2.85                 # storey height ((z1 - zg) / 4)
GW0, GH0, SV0 = 1.50, 1.70, 1.00     # ground-floor window w, h, sill above zg
UW, UH, UV = 1.45, 1.45, 0.90        # upper-floor window w, h, sill above the floor line
ENTR_I = 2                # the long south face on Козлодуй
PC, PW, PH = 26.0, 4.2, 3.05         # portal: centre along edge 2, width, height
RECESS = 0.22             # the storefront stands this far behind the wall face
NAME1, NAME2 = "ДЪРЖАВНА КОМИСИЯ", "ПО СИГУРНОСТ НА ИНФОРМАЦИЯТА"

# ------------------------------------------------------------------ stroke lettering (Cyrillic caps)
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .62), (.5, .62)), ((.5, .62), (.5, 0)), ((0, 0), (.5, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((.42, .93), (.42, .53)), ((0, .465), (.42, .465)), ((.42, .40), (.42, 0)), ((0, 0), (.42, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.5, .93))],
    "Д": [((.1, .93), (.5, .93)), ((.1, .93), (0, 0)), ((.5, .93), (.6, 0)), ((0, 0), (.6, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .465), (.5, .465)), ((0, 0), (.55, 0))],
    "Ж": [((0, 0), (0, .93)), ((.3, 0), (.3, .93)), ((.6, 0), (.6, .93)),
          ((0, .93), (.3, .465)), ((.6, .93), (.3, .465)), ((0, 0), (.3, .465)), ((.6, 0), (.3, .465))],
    "З": [((0, .93), (.5, .93)), ((.5, .93), (.5, .55)), ((0, .465), (.5, .465)), ((.5, .38), (.5, 0)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (0, .93)), ((.6, 0), (.6, .93)), ((0, .93), (.6, 0))],
    "Й": [((0, 0), (0, .93)), ((.6, 0), (.6, .93)), ((0, .93), (.6, 0)), ((.17, 1.0), (.3, .93)), ((.3, .93), (.43, 1.0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "М": [((0, 0), (0, .93)), ((.6, 0), (.6, .93)), ((0, .93), (.3, .3)), ((.3, .3), (.6, .93))],
    "Н": [((0, 0), (0, .93)), ((.6, 0), (.6, .93)), ((0, .465), (.6, .465))],
    "О": [((0, 0), (.6, 0)), ((0, .93), (.6, .93)), ((0, 0), (0, .93)), ((.6, 0), (.6, .93))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.6, .93)), ((.6, .93), (.6, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, .5)), ((0, .5), (.55, .5))],
    "С": [((0, .93), (.55, .93)), ((0, .93), (0, 0)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.6, .93)), ((.3, .93), (.3, 0))],
    "У": [((0, .93), (.27, .27)), ((.59, .93), (.22, -.12))],
    "Ф": [((.3, -.06), (.3, .99)), ((0, .24), (.6, .24)), ((0, .72), (.6, .72)), ((0, .24), (0, .72)), ((.6, .24), (.6, .72))],
    "Х": [((0, 0), (.6, .93)), ((0, .93), (.6, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .08)), ((.5, .08), (.63, -.08))],
    "Ч": [((0, .93), (0, .465)), ((0, .465), (.6, .465)), ((.6, 0), (.6, .93))],
    "Ш": [((0, 0), (0, .93)), ((.3, 0), (.3, .93)), ((.6, 0), (.6, .93))],
    "Щ": [((0, 0), (0, .93)), ((.3, 0), (.3, .93)), ((.6, 0), (.6, .93)), ((.6, 0), (.72, -.12))],
    "Ъ": [((0, .93), (.26, .93)), ((.13, 0), (.13, .93)), ((.13, .62), (.5, .62)), ((.5, .62), (.5, 0)), ((.13, 0), (.5, 0))],
    "Ы": [((0, 0), (0, .93)), ((0, .93), (.34, .93)), ((.34, .93), (.34, .62)), ((0, .62), (.34, .62)),
          ((0, .31), (.34, .31)), ((.34, .31), (.34, 0)), ((0, 0), (.34, 0))],
    "Ь": [((0, 0), (0, .93)), ((0, .62), (.5, .62)), ((.5, .62), (.5, 0)), ((0, 0), (.5, 0))],
    "Ю": [((0, 0), (0, .93)), ((0, .465), (.3, .465)), ((.3, 0), (.6, 0)), ((.3, .93), (.6, .93)), ((.3, 0), (.3, .93)), ((.6, 0), (.6, .93))],
    "Я": [((.45, 0), (.45, .93)), ((0, .93), (.45, .93)), ((0, .93), (0, .55)), ((0, .55), (.45, .55)), ((.12, .55), (0, 0))],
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
          "brown": (.050, "#5a5d5c", "metal", .035),
          "dark": (.050, "#363a3e", "metal_dark", .035)}


def win(m, w, u, v, wd, h, lod, r):
    """One window: painted frame whose style VARIES per opening, dark recessed
    glass in one of three tones, mullion + transom, concrete sill."""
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
    plaster = P.get("wall_color") or PLASTER
    base_c = P.get("wall_color2") or STONE
    roof_c = P.get("roof_color") or ROOF_C
    accent = P.get("accent") or SIGN_TX

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg + PL_H, [], color=base_c)
        m.prism("flat", ring, zg + PL_H, z1, [], color=plaster)
        flat_roof(m, b, z1, lod, r, parapet=0, color=roof_c)
        return

    # ---------------------------------------------------------------- walls: plaster with all openings
    ops_all = {}
    for i, w in ws.items():
        if w.L < 1.2:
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
            if i == ENTR_I and abs(uc - PC) < PW / 2 + 0.9:
                lo = False                                     # the portal
            if lo and uc - GW0 / 2 > 0.25 and uc + GW0 / 2 < w.L - 0.25:
                ops_lo.append(Opening(uc - GW0 / 2, zg + SV0 - z0, GW0, GH0, depth=.30))
            for f in range(1, 4):                               # upper-floor rows
                if uc - UW / 2 > 0.25 and uc + UW / 2 < w.L - 0.25:
                    ops_hi.append(Opening(uc - UW / 2, zg + f * FL + UV - z0, UW, UH, depth=.30))
        if i == ENTR_I and not party:
            ops_lo.append(Opening(PC - PW / 2, zg - z0, PW, PH, depth=.35))
        ops_all[i] = (ops_lo, ops_hi)
        m.wall("plaster", w, ops_lo + ops_hi, color=_tint(plaster, 1.0))

    # ---------------------------------------------------------------- stone plinth band
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        v1 = (zg + PL_H) - z0
        ops = ops_all.get(i, ([], []))[0]
        xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in ops} | {max(0., min(o.u + o.w, w.L)) for o in ops})
        for a, bb in zip(xs, xs[1:]):
            if bb - a < .08:
                continue
            mid = (a + bb) / 2
            if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 and o.v - 1e-6 < v1 for o in ops):
                continue
            m.panel("concrete", w, a, 0.0, bb - a, v1, .045, _tint(base_c, .985 + .015 * r.random()))

    # ---------------------------------------------------------------- string courses + cornice
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        for f in range(1, 4):
            m.panel("plaster", w, 0, (zg + f * FL - 0.09) - z0, w.L, 0.18, .05, TRIM)
        m.panel("plaster", w, 0, (z1 - 0.35) - z0, w.L, 0.30, .08, TRIM)       # cornice under the eaves

    # ---------------------------------------------------------------- vertical pilaster strips
    # the real slabs read as a panel grid: thin plaster strips mark the bay joints
    for i, w in ws.items():
        if w.L < 2.4 or (E.get(i) or {}).get("party", 0.0) > 0.5:
            continue
        n = max(1, round(w.L / 3.2))
        s = w.L / n
        if s < 2.6:
            continue
        for k in range(1, n):
            u = k * s
            if i == ENTR_I and abs(u - PC) < PW / 2 + 0.7:
                continue                                        # keep the portal wall clean
            m.block("plaster", w, u - .17, (zg + PL_H) - z0, .34, (z1 - 0.35) - (zg + PL_H),
                    0, .07, _tint(plaster, 1.05))
        if lod == 0:                                            # small vents in the top band
            for k in range(n):
                uc = (k + .5) * s
                m.panel("metal_dark", w, uc - .10, (zg + 3 * FL + UV + UH + 0.02) - z0,
                        .20, .10, .02, DARK)

    # ---------------------------------------------------------------- windows
    for i, w in ws.items():
        ops_lo, ops_hi = ops_all.get(i, ([], []))
        for o in ops_lo:
            if o.h > 2.5:
                continue                                        # the portal: built separately
            win(m, w, o.u, o.v, o.w, o.h, lod, r)
        for o in ops_hi:
            win(m, w, o.u, o.v, o.w, o.h, lod, r)

    if lod == 0:
        # ---------------------------------------------------------------- plaster repair patches
        for i in (0, 2, 4):
            w = ws[i]
            for _ in range(2):
                u = r.uniform(1.5, max(1.6, w.L - 2.9))
                fl_ = r.choice([1.12, 0.88, 1.06])
                m.panel("plaster", w, u, (zg + FL + 0.14) - z0, 1.4, 0.70, .015, _tint(plaster, fl_))
        # ---------------------------------------------------------------- AC units under some windows
        for i, us in ((0, (4.2, 12.8)), (4, (6.5, 18.0, 30.2)), (3, (3.4,))):
            w = ws[i]
            for u in us:
                if u + 0.9 < w.L:
                    ac_unit(m, w, u, (zg + FL + 0.22) - z0, r)
        # ---------------------------------------------------------------- downpipes at the corners
        for i in (0, 3, 4):
            w = ws[i]
            downpipe(m, w, 0.18, 0.2, (z1 - 0.55) - z0)

    # ---------------------------------------------------------------- entrance on edge 2 (Козлодуй)
    w2 = ws[ENTR_I]
    nrm = np.array(outward(w2))
    p2 = np.array(w2.p, float) - nrm * RECESS
    q2 = np.array(w2.q, float) - nrm * RECESS
    fw = Wall(tuple(p2), tuple(q2), z0, z1)                     # recessed storefront plane
    u0, u1 = PC - PW / 2 + 0.08, PC + PW / 2 - 0.08
    vg0, vg1 = (zg + 0.06) - z0, (zg + 2.82) - z0
    m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
    f = .07
    m.block("metal_dark", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .05, DARK)          # head
    m.block("metal_dark", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .05, DARK)      # sill
    m.block("metal_dark", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .05, DARK)                # jambs
    m.block("metal_dark", fw, u1, vg0, f, vg1 - vg0, -.02, .05, DARK)
    dm = (u0 + u1) / 2
    for k in range(1, 3):                                       # sidelight mullions
        for du in (-PW / 4 - 0.02, PW / 4 + 0.02):
            m.block("metal_dark", fw, dm + du - .03, vg0, .06, vg1 - vg0, .01, .06, DARK)
    vt = (zg + 2.28) - z0                                       # transom over the doors
    m.block("metal_dark", fw, dm - PW / 4 + .04, vt - .03, PW / 2 - .08, .06, .01, .06, DARK)
    m.panel("door", fw, dm - PW / 4 + .07, vg0 + .05, PW / 2 - .14, vt - vg0 - .10, .03, DOOR)   # double door
    m.block("metal_dark", fw, dm - .03, vg0 + .05, .06, vt - vg0 - .10, .03, .07, DARK)          # meeting stile
    for du in (-.10, .10):                                      # door handles
        m.block("metal_dark", fw, dm + du - .02, (zg + 1.00) - z0, .04, .55, .03, .09, DARK)

    m.block("concrete", w2, PC - 2.7, (zg + 2.86) - z0, 5.4, 0.13, -.02, 1.35, CONC)     # canopy
    # broad low steps: the pavement is ~0.9 m below the entrance floor
    g_at = ground(*w2.at(PC, 0)[:2])
    ns = max(1, int(math.ceil(max(0.0, zg - g_at) / .16)))
    for k in range(ns):
        top = zg - k * .16
        m.block("concrete", w2, PC - 2.8 + .2 * k, (g_at - .25) - z0, 5.6 - .4 * k,
                top - (g_at - .25), 0, .32 * (k + 1), CONC)
    # house name in two lines above the canopy (line 1 on top)
    h1, h2 = .22, .17
    sign_text(m, w2, PC - _text_width(NAME1, h1) / 2, (zg + 3.48) - z0, h1, NAME1, accent, .03)
    sign_text(m, w2, PC - _text_width(NAME2, h2) / 2, (zg + 3.26) - z0, h2, NAME2, accent, .03)

    # ---------------------------------------------------------------- flat roof: deck + parapet
    _deck(m, ring, holes, z1, lod, r, roof_c, wall=plaster, parapet=.45)
    if lod == 0:
        # one stair / lift bulkhead near the middle of the long face, door to the deck
        c2 = np.array(w2.at(PC, 0)[:2]) - nrm * 3.6
        m.box("plaster", (c2[0], c2[1], z1 + 1.35), (5.2, 3.4, 2.7), rot=w2.angle, color=_tint(plaster, .90))
        m.box("concrete", (c2[0], c2[1], z1 + 2.76), (5.5, 3.7, .12), rot=w2.angle, color=CONC)
        # two HVAC units so the deck is not a bare sheet from above
        for du, dn, bw in ((-12.0, 6.5, 2.0), (11.0, 7.0, 1.6)):
            hv = np.array(w2.at(PC + du, 0)[:2]) - nrm * dn
            m.box("concrete", (hv[0], hv[1], z1 + .55), (bw, bw * .72, 1.1), rot=w2.angle, color=_tint(CONC, .96))
            m.box("metal_dark", (hv[0], hv[1], z1 + 1.14), (bw * .8, bw * .55, .06), rot=w2.angle, color=DARK)
        # vent stacks and an aerial so the deck is not a bare sheet from above
        for du, dn in ((-8.0, 4.5), (9.5, 5.0), (16.0, 4.0)):
            cv = np.array(w2.at(PC + du, 0)[:2]) - nrm * dn
            m.box("concrete", (cv[0], cv[1], z1 + .30), (.9, .7, .6), rot=w2.angle, color=_tint(roof_c, 1.3))
        av = np.array(w2.at(PC - 14.0, 0)[:2]) - nrm * 6.0
        m.tube("metal_dark", [(av[0], av[1], z1 + .1), (av[0], av[1], z1 + 3.2)], .04, 5, "#5c5f63")