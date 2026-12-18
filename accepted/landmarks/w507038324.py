"""Институт по криобиология и хранителни технологии - the "Hladilnika", бул. Черни връх 53.

A 1950s functionalist cold-store block (3 storeys, eaves 11.4 m, 32.6 x 24.2 m) that the
cryobiology institute moved into: sun-faded pale sage plaster over a grey stone plinth,
a very regular industrial window grid - small high-sill windows on the ground storey
(cold rooms, security), taller steel-framed windows with 2-3 sashes above - thin cream
string course between floors and a cornice under the flat roof with a low parapet.
The "Hladilnika" trade is still readable on the roof: two concrete compressor houses,
a row of condenser fans on a curb, vent stacks and a refrigerant pipe running down the
east wall. The public entrance is on the west face (Милчо Левиев): a recessed portal with
a glass double door, a thin concrete canopy, broad low steps down to the falling ground
and the institute name in two lines of dark stroke letters above it; the service side
(south, towards the service road) keeps a large loading door with a canopy.

No reference photo exists for this building; massing, heights and outline come from the
cadastre ring, the look from the district's faded-plaster palette (docs/SOFIA.md).

Params: wall_color, roof_color, accent (door/frames)."""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import walls, _tint, _deck, _weather

# ------------------------------------------------------------------ palette (faded, muted)
PLASTER = "#b4b8a7"       # sun-faded pale sage-grey plaster
TRIM = "#d9d5c6"          # cream: string course, cornice, parapet cap line
PLINTH = "#8d897d"        # grey stone plinth
FRAME = "#5d6360"         # grey-green painted steel window frames
GLASS_D = ("#3b464e", "#46525a", "#333d45")   # dark glass, three tones
DOOR = "#4a5a52"          # muted green entrance door
CONC = "#c2beb2"          # canopy, steps, sills
DARK = "#3a3f42"          # metal furniture
MACH = "#a9a59b"          # rooftop machinery concrete
SIGN_TX = "#3f4a45"       # dark green-grey stroke lettering
ROOF = "#6b6862"          # bitumen deck

PL_H = 0.75               # plinth height above zg
GW, GH, GV = 1.3, 1.5, 1.70     # ground-floor window w, h, sill above zg (high, cold rooms)
UW, UH, UV = 1.7, 2.1, 0.85     # upper-floor window w, h, sill above the floor line
PC_W, PC_H = 2.6, 2.9           # entrance portal width / height on the west face
RECESS = 0.24              # storefront stands this far behind the wall face
LD_W, LD_H = 3.4, 3.0           # loading door on the service (south) face

# ------------------------------------------------------------------ stroke lettering (Cyrillic)
GLYPHS = {
    "А": (.59, [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))]),
    "Б": (.50, [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .62), (.5, .62)), ((.5, .62), (.5, 0)), ((0, 0), (.5, 0))]),
    "В": (.50, [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .52)), ((0, .52), (.46, .52)), ((.46, .52), (.46, 0)), ((0, 0), (.46, 0))]),
    "Г": (.50, [((0, 0), (0, .93)), ((0, .93), (.5, .93))]),
    "Д": (.62, [((.13, .93), (.49, .93)), ((.13, .93), (0, .22)), ((.49, .93), (.62, .22)), ((0, .22), (.62, .22)), ((0, .22), (0, 0)), ((.62, .22), (.62, 0))]),
    "Е": (.55, [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.5, .45)), ((0, 0), (.55, 0))]),
    "И": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))]),
    "К": (.57, [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))]),
    "Л": (.62, [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))]),
    "М": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93))]),
    "Н": (.59, [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))]),
    "О": (.59, [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))]),
    "П": (.59, [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, 0))]),
    "Р": (.59, [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))]),
    "С": (.55, [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))]),
    "Т": (.59, [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))]),
    "У": (.59, [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14))]),
    "Х": (.59, [((0, 0), (.59, .93)), ((0, .93), (.59, 0))]),
    "Я": (.55, [((0, .93), (.45, .93)), ((0, .93), (0, .5)), ((0, .5), (.45, .5)), ((.45, .93), (.45, 0)), ((.45, .42), (0, 0))]),
    "5": (.50, [((.5, .93), (0, .93)), ((0, .93), (0, .52)), ((0, .52), (.4, .52)), ((.4, .52), (.4, 0)), ((.4, 0), (0, 0))]),
    "3": (.50, [((0, .93), (.45, .93)), ((.45, .93), (.45, 0)), ((0, .46), (.45, .46)), ((0, 0), (.45, 0))]),
}


def _text_width(s, h):
    return sum((.38 if c == " " else GLYPHS[c][0] + .13) * h for c in s)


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
            x += .38 * h
            continue
        gw, strokes = GLYPHS[ch]
        for a, b in strokes:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .14 * h, n, color)
        x += (gw + .13) * h


def win(m, w, u, v, wd, h, lod, r):
    """One steel-framed window in an already cut opening: recessed dark glass in one of
    three tones, painted frame, one mullion + transom, concrete sill."""
    gc = r.choice(GLASS_D)
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, gc)
        return
    f = .06
    m.block("metal", w, u, v + h - f, wd, f, 0, .05, FRAME)
    m.block("metal", w, u, v, wd, f, 0, .05, FRAME)
    m.block("metal", w, u, v + f, f, h - 2 * f, 0, .05, FRAME)
    m.block("metal", w, u + wd - f, v + f, f, h - 2 * f, 0, .05, FRAME)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.07, gc)
    m.block("metal", w, u + wd / 2 - .025, v + f, .05, h - 2 * f, 0, .04, FRAME)
    m.block("metal", w, u + f, v + h * .64, wd - 2 * f, .05, 0, .04, FRAME)
    m.block("concrete", w, u - .06, v - .05, wd + .12, .06, 0, .09, "#b6b1a6")


def build(b, m, lod, r, P):
    ring = list(b.ring)
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    E = {e["i"]: e for e in (b.get("edges") or [])}
    plaster = P.get("wall_color") or PLASTER
    roof_c = P.get("roof_color") or ROOF
    door_c = P.get("accent") or DOOR
    ws = {i: t[1] for i, t in enumerate(walls(ring, holes, z0, z1))}

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg + PL_H, [], color=_tint(PLINTH, 1.0))
        m.prism("flat", ring, zg + PL_H, z1, [], color=plaster)
        return

    # ---------------------------------------------------------------- walls, openings, windows
    ops_all = {}
    for i, w in ws.items():
        if w.L < 0.3:
            continue
        ops_lo, ops_hi = [], []
        n = max(1, round(w.L / 3.5))
        s = w.L / n
        for k in range(n):
            uc = (k + .5) * s
            if s < 2.3 or uc - 0.9 < 0.3 or uc + 0.9 > w.L - 0.3:
                continue
            if i == 2 and abs(uc - w.L / 2) < PC_W / 2 + 0.9:
                continue                                    # the entrance portal
            if i == 3 and abs(uc - w.L / 2) < LD_W / 2 + 0.6:
                continue                                    # the loading door
            ops_lo.append(Opening(uc - GW / 2, (zg + GV) - z0, GW, GH, depth=.30))
            for f in (1, 2):
                ops_hi.append(Opening(uc - UW / 2, zg + f * 3.8 + UV - z0, UW, UH, depth=.30))
        if i == 2:
            ops_lo.append(Opening(w.L / 2 - PC_W / 2, zg - z0, PC_W, PC_H, depth=.35))
        if i == 3 and w.L > 6:
            ops_lo.append(Opening(w.L / 2 - LD_W / 2, zg - z0, LD_W, LD_H, depth=.30))
        ops_all[i] = (ops_lo, ops_hi)
        m.wall("plaster" if lod == 0 else "flat", w, ops_lo + ops_hi, color=_tint(plaster, 1.0))

    # ---------------------------------------------------------------- plinth, string course, cornice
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
            # two courses of smooth ashlar blocks, open joints, per-block tint
            nb = max(1, round((bb - a) / 1.15))
            bw = (bb - a) / nb
            for k in range(nb):
                for cv0, cv1 in ((0.0, v1 / 2 - .02), (v1 / 2 + .02, v1)):
                    m.block("concrete", w, a + k * bw + .015, cv0, bw - .03, cv1 - cv0, .02, .065,
                            _tint(PLINTH, r.choice([.94, .98, 1.02, 1.06])))
        m.panel("plaster", w, 0, (zg + 3.8 - 0.20) - z0, w.L, 0.22, .06, TRIM)
        m.panel("plaster", w, 0, (zg + 7.6 - 0.20) - z0, w.L, 0.22, .06, TRIM)
        m.panel("plaster", w, 0, (z1 - 0.50) - z0, w.L, 0.30, .09, TRIM)

    # ---------------------------------------------------------------- windows
    for i, (ops_lo, ops_hi) in ops_all.items():
        w = ws[i]
        for o in ops_lo:
            if o.v < (zg - z0) + 0.3 and i in (2, 3):
                continue                                    # portal / loading door: built below
            win(m, w, o.u, o.v, o.w, o.h, lod, r)
        for o in ops_hi:
            win(m, w, o.u, o.v, o.w, o.h, lod, r)

    # ---------------------------------------------------------------- entrance, west face (edge 2)
    w2 = ws[2]
    nrm = np.array([w2.n[0], w2.n[1]])
    uc = w2.L / 2
    if lod == 0:
        p2 = np.array(w2.p, float) - nrm * RECESS
        q2 = np.array(w2.q, float) - nrm * RECESS
        fw = Wall(tuple(p2), tuple(q2), z0, z1)
        u0, u1 = uc - PC_W / 2 + 0.09, uc + PC_W / 2 - 0.09
        vg0, vg1 = (zg + 0.10) - z0, (zg + 2.80) - z0
        m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
        f = .07
        m.block("metal", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .05, FRAME)
        m.block("metal", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .05, FRAME)
        m.block("metal", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .05, FRAME)
        m.block("metal", fw, u1, vg0, f, vg1 - vg0, -.02, .05, FRAME)
        dm = (u0 + u1) / 2
        for du in (-PC_W / 4 + 0.02, PC_W / 4 - 0.02):
            m.block("metal", fw, dm + du - .035, vg0, .07, vg1 - vg0, .01, .06, FRAME)
        vt = (zg + 2.25) - z0
        m.block("metal", fw, dm - PC_W / 4 + .05, vt - .03, PC_W / 2 - .10, .06, .01, .06, FRAME)
        m.panel("door", fw, dm - PC_W / 4 + .09, vg0 + .06, PC_W / 2 - .18, vt - vg0 - .12, .03, door_c)
        m.block("metal_dark", fw, dm - .03, vg0 + .06, .06, vt - vg0 - .12, .03, .07, DARK)
        for du in (-.10, .10):
            m.block("metal_dark", fw, dm + du - .02, (zg + 1.00) - z0, .04, .55, .03, .09, DARK)
    else:
        m.panel("glass", w2, uc - PC_W / 2 + 0.09, zg - z0 + 0.10, PC_W - 0.18, 2.70, -0.02, GLASS_D[0])
    if lod == 0:
        # thin concrete canopy with a fascia + broad low steps down to the falling ground
        m.block("concrete", w2, uc - 1.9, (zg + 2.95) - z0, 3.8, 0.12, -.04, 1.30, CONC)
        m.block("concrete", w2, uc - 1.9, (zg + 2.79) - z0, 3.8, 0.16, 1.14, 1.30, _tint(CONC, .94))
        # cream surround: jambs + header around the portal so the entrance reads from far off
        for du in (-PC_W / 2 - .16, PC_W / 2):
            m.block("plaster", w2, uc + du, vg0, .16, (vg1 + .20) - vg0, 0, .07, TRIM)
        m.block("plaster", w2, uc - PC_W / 2 - .16, vg1, PC_W + .32, .20, 0, .07, TRIM)
        drop = zg - ground(float(w2.at(uc, 0, 1.2)[0]), float(w2.at(uc, 0, 1.2)[1]))
        k = max(1, min(4, int(round(drop / 0.165))))
        for j in range(k):
            top = zg - (j + 1) * (drop / k) - 0.02
            if top < z0 + 0.2:
                break
            a = np.array(w2.at(uc - 1.9 + j * .12, 0, 0))[:2]
            c = np.array(w2.at(uc + 1.9 - j * .12, 0, 0))[:2]
            ringp = [tuple(a), tuple(c), tuple(c + nrm * (1.0 + j * .3)), tuple(a + nrm * (1.0 + j * .3))]
            m.prism("concrete", ringp, z0, max(top, z0 + 0.05), [], color=_tint(CONC, .97 + .01 * j))
        # house-number plate beside the door
        m.block("plastic", w2, uc + PC_W / 2 + 0.35, (zg + 1.55) - z0, .42, .34, 0, .05, "#e8e5da")
        sign_text(m, w2, uc + PC_W / 2 + 0.40, (zg + 1.62) - z0, .20, "53", DARK, .06)
    # name sign above the canopy (every lod: the name is what makes it recognisable)
    l1 = "ИНСТИТУТ ПО КРИОБИОЛОГИЯ И ХРАНИТЕЛНИ ТЕХНОЛОГИИ"
    h = 0.38
    v0 = (zg + 3.22) - z0
    sign_text(m, w2, uc - _text_width(l1, h) / 2, v0, h, l1, SIGN_TX, .03)

    # ---------------------------------------------------------------- loading door, south face (edge 3)
    w3 = ws[3]
    if w3.L > 6:
        uc = w3.L / 2
        if lod == 0:
            m.panel("metal", w3, uc - LD_W / 2, zg - z0 + 0.05, LD_W, LD_H - 0.1, -0.10, "#77857b")
            k = max(4, int(LD_H / 0.4))
            for j in range(k):
                m.panel("metal", w3, uc - LD_W / 2, zg - z0 + 0.08 + j * (LD_H - 0.15) / k, LD_W, (LD_H - 0.15) / k * 0.8, -0.08,
                        "#8a948c" if j % 2 else "#6e7a72")
            m.block("concrete", w3, uc - LD_W / 2 - 0.4, (zg + LD_H) - z0 + 0.15, LD_W + 0.8, 0.12, 0, 0.9, CONC)
        else:
            m.panel("metal", w3, uc - LD_W / 2, zg - z0 + 0.05, LD_W, LD_H - 0.1, -0.02, "#77857b")

    # ---------------------------------------------------------------- weathering + patches
    if lod == 0:
        for i, w in ws.items():
            _weather(m, w, r, plaster, zg, ops_all.get(i, ([], []))[0] + ops_all.get(i, ([], []))[1], "plaster")
        for i, w in ws.items():
            if w.L < 2.5:
                continue
            for _ in range(2 if w.L > 10 else 1):
                u = r.uniform(1.5, max(1.6, w.L - 3.1))
                m.panel("plaster", w, u, (zg + 3.2) - z0, 1.5, 1.4, .03, _tint(plaster, r.choice([.9, 1.08])))
            for o in ops_all[i][1]:                    # drip stain under every upper sill
                m.panel("plaster", w, o.u + .05, o.v - .42, o.w - .1, .36, .025, _tint(plaster, .84))
            for u in (.35, w.L - .44):                 # rainwater downpipes at the ends of the bays
                m.block("metal", w, u, 0, .09, (z1 - .55) - z0, .04, .13, "#8e8b83")
                for v in (zg + 1.2, zg + 5.0, zg + 8.6):
                    if v < z1 - .6:
                        m.block("metal_dark", w, u - .015, v - z0, .12, .06, .03, .145, "#565a58")

    # ---------------------------------------------------------------- flat roof + Hladilnika machinery
    _deck(m, ring, holes, z1, lod, r, roof_c, wall=plaster, parapet=.45)
    if lod == 0:
        # two compressor houses on the service half
        m.box("concrete", (2391.5, -2231.0, z1 + 1.15), (4.6, 2.6, 2.3), 0, _tint(MACH, 1.0))
        m.box("concrete", (2399.0, -2231.6, z1 + 1.0), (3.2, 2.4, 2.0), 0, _tint(MACH, .94))
        # louver bands on the compressor houses
        for xx, yy, ww in ((2391.5, -2229.7, 4.2), (2399.0, -2230.4, 2.8)):
            for j in range(3):
                m.box("metal_dark", (xx, yy, z1 + 0.5 + j * 0.5), (ww, 0.06, 0.22), 0, "#565a58")
        # condenser fan curb + three fans
        m.box("concrete", (2395.5, -2225.5, z1 + 0.25), (6.0, 1.9, 0.5), 0, _tint(MACH, 1.05))
        for j, xx in enumerate((2393.5, 2395.5, 2397.5)):
            m.revolve("metal", [(0.78, 0), (0.78, 0.42), (0.0, 0.42)], (xx, -2225.5, z1 + 0.5), 10, "#8f9089")
            m.polygon("metal_dark", [(xx - 0.6, -2226.1), (xx + 0.6, -2226.1), (xx + 0.6, -2224.9), (xx - 0.6, -2224.9)], z1 + 0.93, [], "#3f4245")
        # vent stacks on the north half
        for xx, yy in ((2390.0, -2212.0), (2401.5, -2211.0), (2394.0, -2208.5), (2398.5, -2213.5)):
            m.tube("metal", [(xx, yy, z1), (xx, yy, z1 + 1.3)], 0.16, 8, "#9b978d")
            m.tube("metal_dark", [(xx, yy, z1 + 1.3), (xx, yy, z1 + 1.42)], 0.24, 8, "#565a58")
        # roof hatch bulkhead + ballast strip: the quiet half still reads as a working roof
        m.box("concrete", (2388.5, -2209.5, z1 + .55), (1.7, 1.3, 1.1), 0, _tint(MACH, .97))
        wB = Wall((2387.65, -2210.15), (2389.35, -2210.15), z1, z1 + 1.1)
        m.panel("metal_dark", wB, .40, .05, .85, 1.0, .02, "#565a58")
        for g in ([(2385.2, -2211.0), (2407.3, -2211.0), (2407.3, -2205.2), (2385.2, -2205.2)],
                  [(2385.2, -2216.2), (2388.0, -2216.2), (2388.0, -2205.2), (2385.2, -2205.2)]):
            m.polygon("gravel", g, z1 + .03, [], "#9a978f")
        # refrigerant pipe down the east wall
        m.tube("metal", [(2408.25, -2224.0, z1 - 0.2), (2408.25, -2224.0, zg + 0.4), (2407.6, -2224.0, zg + 0.2)], 0.09, 6, "#8e8b83")
        m.tube("metal", [(2408.25, -2224.0, z1 - 0.2), (2408.25, -2216.0, z1 - 0.2)], 0.09, 6, "#8e8b83")