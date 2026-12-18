"""Министерство на регионалното развитие и благоустройството (Ministry of Regional
Development and Public Works), Св. Св. Кирил и Методий 19, Oborishte - the big
six-storey government office block of the 1970s-80s (1678 m2 irregular plan with
stepped north-west corners, eaves 21.9 m, storeys 3.65 m).

Look: an Eastern-Bloc ministry slab - sun-faded pale plaster over a full storey of
grey-brown stone facing on the ground floor (with rustication joint lines and
larger, darker-framed office windows), five rows of 1.6 m windows in a regular
3.5 m bay rhythm with thin string courses on every floor line and a cornice band
under the parapet. The main entrance stands in the middle of the north-west face
on Св. Св. Кирил и Методий (data: edge 6): a wide recessed dark-aluminium glass
portal with a double door, a broad concrete canopy, low steps down to the
pavement, the ministry name in two lines of dark stroke lettering above it and
two flag poles with the Bulgarian trcolour flanking it. A plain service door with
a small canopy sits at the far end of the long Дунав face (data: edge 7). AC
units, plaster patches and downpipes keep the facades from reading as one sheet.

No reference photo exists for this building; colours follow docs/SOFIA.md
(muted, sun-faded). Geometry comes from the cadastre ring; the terrain around
the site is flat at about -47.2, the entrance floor at zg = -47.0.

Params: wall_color, wall_color2, accent, roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import walls, _tint, _deck
from parts.clutter import ac_unit, downpipe

# ------------------------------------------------------------------ palette (muted, sun-faded)
PLASTER = "#d3ccba"       # sun-faded pale plaster, 1970s institutional
STONE = "#a29a87"         # grey-brown stone facing of the ground storey
TRIM = "#ded7c5"          # cream: string courses, cornice
FRAME = "#e4e0d4"         # white-painted window surrounds
GLASS_D = ("#4c5865", "#586775", "#455261")     # grey-blue glass, three tones
DOOR = "#37423c"          # dark green entrance doors
ALU = "#3a3f42"           # dark aluminium portal frames
CONC = "#b6b2a6"          # canopy, steps
DARK = "#3a3f42"          # metal furniture, shadow gaps
SIGN_TX = "#2c3644"       # dark slate-blue stroke lettering
ROOF_C = "#787670"        # flat roof deck

BASE_H = 3.50             # stone facing up to the first-floor ceiling
FL = 3.65                 # storey height ((z1 - zg) / 6)
GW0, GH0, SV0 = 1.90, 2.50, 0.75     # ground-floor window w, h, sill above zg
UW, UH, UV = 1.60, 2.00, 0.95        # upper-floor window w, h, sill above the floor line
ENTR_I = 6                # the north-west face on Св. Св. Кирил и Методий
PC, PW, PH = 6.2, 7.0, 3.20          # portal: centre along edge 6 (from the data), width, height
RECESS = 0.30             # the storefront stands this far behind the wall face
SVC_I, SVC_U = 7, 51.69   # service door on the long Дунав face (from the data)
NAME1 = "МИНИСТЕРСТВО НА"
NAME2 = "РЕГИОНАЛНОТО РАЗВИТИЕ И БЛАГОУСТРОЙСТВОТО"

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


def flagpole(m, x, y, z, ex, ey, r, h=7.5):
    """Pole with the Bulgarian tricolour as a hanging banner; both faces drawn."""
    m.tube("metal", [(x, y, z), (x, y, z + h)], .06, 6, "#9aa0a4")
    m.revolve("metal", [(.10, 0), (.10, .18), (.02, .30)], (x, y, z + h), sides=6, color="#8f959a")
    E = np.array([ex, ey], float)
    E = E / (np.linalg.norm(E) or 1)
    N = np.array([-E[1], E[0]])                     # banner normal (horizontal)
    L, zt = 1.7, z + h - .12
    for k, c in enumerate(("#e8e6df", "#2a7f62", "#b53233")):      # white, green, red
        za, zb = zt - .36 * k, zt - .36 * (k + 1)
        for s in (1, -1):                           # front and back of the cloth
            ox, oy = N[0] * .02 * s, N[1] * .02 * s
            p0 = (x + ox, y + oy, za)
            p1 = (x + E[0] * L + ox, y + E[1] * L + oy, za - .06)
            p2 = (x + E[0] * L + ox, y + E[1] * L + oy, zb - .06)
            p3 = (x + ox, y + oy, zb)
            m.quad("fabric", p0, p1, p2, p3, color=c) if s > 0 else m.quad("fabric", p3, p2, p1, p0, color=c)


# frame style -> (frame width, colour, material, how far it sticks out)
STYLES = {"white": (.055, "#ddd9cf", "pvc", .035),
          "old": (.085, "#8f8a7e", "wood", .12),
          "brown": (.050, "#5a5d5c", "metal", .035),
          "dark": (.050, "#363a3e", "metal_dark", .035),
          "bronze": (.060, "#4a4f4d", "metal", .040)}


def win(m, w, u, v, wd, h, lod, r, style=None):
    """One window: painted frame whose style VARIES per opening, dark recessed
    glass in one of three tones, mullion + transom, concrete sill."""
    if style:
        f, fc, fmat, out = STYLES[style]
    else:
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
    dep = 0 if lod else .30                   # no reveals far away

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg + BASE_H, [], color=base_c)
        m.prism("flat", ring, zg + BASE_H, z1, [], color=plaster)
        m.polygon("flat", ring, z1 + .02, holes, _tint(roof_c, 1.2))
        return

    # ---------------------------------------------------------------- walls: plaster with all openings
    ops_all = {}
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        party = (E.get(i) or {}).get("party", 0.0) > 0.5
        ops_lo, ops_hi = [], []
        n = max(1, round(w.L / 3.5)) if w.L >= 2.4 else 0
        s = w.L / n if n else 0.0
        for k in range(n):
            uc = (k + .5) * s
            if party or s < 2.4:
                continue
            lo = True                                          # ground-floor bay usable?
            if i == ENTR_I and abs(uc - PC) < PW / 2 + 0.9:
                lo = False                                     # the portal
            if i == SVC_I and abs(uc - SVC_U) < 1.6:
                lo = False                                     # the service door
            if lo and uc - GW0 / 2 > 0.30 and uc + GW0 / 2 < w.L - 0.30:
                ops_lo.append(Opening(uc - GW0 / 2, zg + SV0 - z0, GW0, GH0, depth=dep))
            if uc - UW / 2 > 0.30 and uc + UW / 2 < w.L - 0.30:
                for f in range(1, 6):                           # five upper-floor rows
                    ops_hi.append(Opening(uc - UW / 2, zg + f * FL + UV - z0, UW, UH, depth=dep))
        if i == ENTR_I and not party:
            ops_lo.append(Opening(PC - PW / 2, zg - z0, PW, PH, depth=.35))
        if i == SVC_I and not party:
            ops_lo.append(Opening(SVC_U - 0.95, zg - z0, 1.9, 2.6, depth=.25))
        ops_all[i] = (ops_lo, ops_hi)
        m.wall("plaster", w, ops_lo + ops_hi, color=_tint(plaster, 1.0))

    # ---------------------------------------------------------------- stone facing of the ground storey
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        v1 = (zg + BASE_H) - z0
        ops = ops_all.get(i, ([], []))[0]
        xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in ops} | {max(0., min(o.u + o.w, w.L)) for o in ops})
        segs = []
        for a, bb in zip(xs, xs[1:]):
            if bb - a < .08:
                continue
            mid = (a + bb) / 2
            if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 and o.v - 1e-6 < v1 for o in ops):
                continue
            segs.append((a, bb))
            m.panel("concrete", w, a, 0.0, bb - a, v1, .045, _tint(base_c, .985 + .015 * r.random()))
        if lod == 0:                                             # rustication joint lines
            for jv in (1.15, 2.30):
                for a, bb in segs:
                    m.panel("concrete", w, a, (zg + jv) - z0, bb - a, .045, .055, _tint(base_c, .72))

    # ---------------------------------------------------------------- string courses + cornice
    for i, w in ws.items():
        if w.L < 1.2:
            continue
        for f in range(1, 6):
            m.panel("plaster", w, 0, (zg + f * FL - 0.08) - z0, w.L, 0.16, .045, TRIM)
        m.panel("plaster", w, 0, (z1 - 0.45) - z0, w.L, 0.35, .07, TRIM)        # cornice under the eaves

    if lod == 0:                                            # small vents in the top spandrel band
        for i, w in ws.items():
            if w.L < 2.4 or (E.get(i) or {}).get("party", 0.0) > 0.5:
                continue
            n = max(1, round(w.L / 3.5))
            s = w.L / n
            if s < 2.6:
                continue
            for k in range(n):
                uc = (k + .5) * s
                m.panel("metal_dark", w, uc - .11, (zg + 5 * FL + UV + UH + 0.05) - z0,
                        .22, .14, .02, DARK)

    # ---------------------------------------------------------------- windows
    for i, w in ws.items():
        ops_lo, ops_hi = ops_all.get(i, ([], []))
        for o in ops_lo:
            if o.h > 2.6:
                continue                                        # portal / service door: built separately
            if o.v < (zg - z0) + 0.3 and i == SVC_I:
                continue
            win(m, w, o.u, o.v, o.w, o.h, lod, r, style="bronze" if o.v < (zg - z0) + 1.0 else None)
        for o in ops_hi:
            win(m, w, o.u, o.v, o.w, o.h, lod, r)

    if lod == 0:
        # ---------------------------------------------------------------- plaster repair patches
        for i in (7, 1, 0, 4):
            w = ws[i]
            for _ in range(2):
                u = r.uniform(1.5, max(1.6, w.L - 2.9))
                fl_ = r.choice([1.10, 0.90, 1.05])
                m.panel("plaster", w, u, (zg + 2 * FL + 0.14) - z0, 1.4, 0.72, .015, _tint(plaster, fl_))
        # ---------------------------------------------------------------- AC units under some windows
        for i, us in ((7, (8.0, 22.5, 37.0, 48.5)), (1, (6.0, 19.5, 33.0)), (0, (9.5, 24.0)), (4, (7.0, 17.5))):
            w = ws[i]
            for u in us:
                if u + 0.9 < w.L:
                    ac_unit(m, w, u, (zg + FL + 0.25) - z0, r)
        # ---------------------------------------------------------------- downpipes at the corners
        for i in (7, 1, 4):
            w = ws[i]
            downpipe(m, w, 0.18, 0.2, (z1 - 0.50) - z0)

    # ---------------------------------------------------------------- main entrance on edge 6
    w6 = ws[ENTR_I]
    nrm = np.array(outward(w6))
    p6 = np.array(w6.p, float) - nrm * RECESS
    q6 = np.array(w6.q, float) - nrm * RECESS
    fw = Wall(tuple(p6), tuple(q6), z0, z1)                     # recessed storefront plane
    u0, u1 = PC - PW / 2 + 0.08, PC + PW / 2 - 0.08
    vg0, vg1 = (zg + 0.06) - z0, (zg + 2.90) - z0
    m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
    f = .07
    m.block("metal_dark", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .05, ALU)          # head
    m.block("metal_dark", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .05, ALU)      # sill
    m.block("metal_dark", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .05, ALU)                # jambs
    m.block("metal_dark", fw, u1, vg0, f, vg1 - vg0, -.02, .05, ALU)
    dm = (u0 + u1) / 2
    for du in (-2.1, -1.05, 1.05, 2.1):                         # sidelight mullions
        m.block("metal_dark", fw, dm + du - .035, vg0, .07, vg1 - vg0, .01, .06, ALU)
    vt = (zg + 2.36) - z0                                       # transom over the doors
    m.block("metal_dark", fw, dm - 1.05 + .04, vt - .03, 2.1 - .08, .06, .01, .06, ALU)
    m.panel("door", fw, dm - 1.0, vg0 + .05, 2.0, vt - vg0 - .10, .03, DOOR)            # double door
    m.block("metal_dark", fw, dm - .03, vg0 + .05, .06, vt - vg0 - .10, .03, .07, DARK)  # meeting stile
    for du in (-.12, .12):                                      # door handles
        m.block("metal_dark", fw, dm + du - .02, (zg + 1.00) - z0, .04, .55, .03, .09, DARK)

    m.block("concrete", w6, PC - 4.3, (zg + 3.20) - z0, 8.6, 0.16, -.02, 1.9, CONC)     # broad canopy
    # low steps: the pavement is a few decimetres below the entrance floor
    g_at = ground(*w6.at(PC, 0)[:2])
    ns = max(1, int(math.ceil(max(0.0, zg - g_at) / .15)))
    for k in range(ns):
        top = zg - k * .15
        m.block("concrete", w6, PC - 4.5 + .25 * k, (g_at - .25) - z0, 9.0 - .5 * k,
                top - (g_at - .25), 0, .34 * (k + 1), CONC)
    # ministry name in two lines above the canopy (line 1 on top)
    h1, h2 = .26, .19
    sign_text(m, w6, PC - _text_width(NAME1, h1) / 2, (zg + 3.96) - z0, h1, NAME1, accent, .03)
    sign_text(m, w6, PC - _text_width(NAME2, h2) / 2, (zg + 3.56) - z0, h2, NAME2, accent, .03)
    if lod == 0:
        # two flag poles with the Bulgarian trcolour flanking the entrance
        for sd in (-1, 1):
            pp = w6.at(PC + sd * 5.4, 0)
            flagpole(m, pp[0] + nrm[0] * 1.1, pp[1] + nrm[1] * 1.1, ground(pp[0], pp[1]),
                     nrm[0], nrm[1], r)

    # ---------------------------------------------------------------- service door on edge 7 (Дунав)
    w7 = ws[SVC_I]
    su0, su1 = SVC_U - 0.87, SVC_U + 0.87
    sv0, sv1 = (zg + 0.05) - z0, (zg + 2.50) - z0
    m.panel("door", w7, su0, sv0, su1 - su0, sv1 - sv0, -.16, "#46525a")
    f = .06
    m.block("metal", w7, su0 - f, sv1, su1 - su0 + 2 * f, f, -.16, .04, "#8f959a")
    m.block("metal", w7, su0 - f, sv0, f, sv1 - sv0, -.16, .04, "#8f959a")
    m.block("metal", w7, su1, sv0, f, sv1 - sv0, -.16, .04, "#8f959a")
    m.block("metal_dark", w7, SVC_U - .025, sv0, .05, sv1 - sv0, -.13, -.10, DARK)      # meeting stile
    m.block("concrete", w7, SVC_U - 1.3, (zg + 2.72) - z0, 2.6, 0.12, -.02, .95, CONC)  # small canopy
    if lod == 0:
        g_at = ground(*w7.at(SVC_U, 0)[:2])
        ns = max(1, int(math.ceil(max(0.0, zg - g_at) / .16)))
        for k in range(ns):
            top = zg - k * .16
            m.block("concrete", w7, SVC_U - 1.4 + .15 * k, (g_at - .25) - z0, 2.8 - .3 * k,
                    top - (g_at - .25), 0, .32 * (k + 1), CONC)

    # ---------------------------------------------------------------- flat roof: deck + parapet
    _deck(m, ring, holes, z1, lod, r, roof_c, wall=plaster, parapet=.55)
    if lod == 0:
        # one stair / lift bulkhead near the middle of the long Дунав face
        n7 = np.array(outward(w7))
        c7 = np.array(w7.at(28.0, 0)[:2]) - n7 * 4.0
        m.box("plaster", (c7[0], c7[1], z1 + 1.50), (6.0, 4.0, 3.0), rot=w7.angle, color=_tint(plaster, .90))
        m.box("concrete", (c7[0], c7[1], z1 + 3.06), (6.3, 4.3, .12), rot=w7.angle, color=CONC)
        # two HVAC units so the deck is not a bare sheet from above
        for du, dn, bw in ((-20.0, 6.5, 2.0), (16.0, 7.0, 1.6)):
            hv = np.array(w7.at(28.0 + du, 0)[:2]) - n7 * dn
            m.box("concrete", (hv[0], hv[1], z1 + .55), (bw, bw * .72, 1.1), rot=w7.angle, color=_tint(CONC, .96))
            m.box("metal_dark", (hv[0], hv[1], z1 + 1.14), (bw * .8, bw * .55, .06), rot=w7.angle, color=DARK)
        # vent stacks and an aerial so the deck is not a bare sheet from above
        for du, dn in ((-14.0, 5.0), (0.0, 5.5), (14.0, 4.5)):
            cv = np.array(w7.at(28.0 + du, 0)[:2]) - n7 * dn
            m.box("concrete", (cv[0], cv[1], z1 + .30), (.9, .7, .6), rot=w7.angle, color=_tint(roof_c, 1.3))
        av = np.array(w7.at(44.0, 0)[:2]) - n7 * 7.0
        m.tube("metal_dark", [(av[0], av[1], z1 + .1), (av[0], av[1], z1 + 3.4)], .04, 5, "#5c5f63")