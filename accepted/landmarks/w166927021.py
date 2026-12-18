"""Сточна гара (East Station), Krasno Selo — the old railway station building.

A sober two-storey public building on the real cadastre ring (a 30.6 x 23 m parallelogram
with a notch on the south-east side): pale ochre plaster, grey stone plinth, white trim,
two rows of tall windows, a gabled roof with the ridge along the long axis, a central
arched portal with canopy and the stroke-letter sign "СТОЧНА ГАРА", a clock tower on the
ridge, low single-storey wings on the south-east side and a paved forecourt with two lamp
standards. The entrance faces NORTH-WEST (ring edge 7).

Local frame: origin at ring[0], t along the long axis (EX, 30.6 m), s across it (EY, 23 m).
The footprint is modelled as the main volume (s 0..18.75) + two wings filling the ring
notches, together covering the whole ring bounding box.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _tint

# ------------------------------------------------------------------ palette (old Sofia station)
PLASTER = "#d3c3a0"      # pale ochre plaster, sun-faded
PLASTER2 = "#c9b795"     # slightly darker render for the wings
STONE = "#9b9285"        # grey stone: plinth, portal, sills
TRIM = "#e6dfcd"         # white-ish trim: window surrounds, bands, cornice
ROOF = "#96574a"         # muted red tile
ROOF_D = "#7d463c"       # ridge / barge tiles
GLASS = "#5f7183"
WOOD = "#5a3a29"         # hall doors
CONC = "#b6b1a3"         # forecourt paving
DARK = "#31363a"         # clock hands, lamp iron
SIGN_TX = "#4c4a45"      # dark grey stroke letters


def _frame(b):
    """(origin, EX=long axis, EY=short axis) from the ring; both unit, EX ⟂ EY."""
    R = b["ring"]
    o = np.array(R[0], float)
    ex = np.array(R[7], float) - o
    ex /= np.linalg.norm(ex)
    ey = np.array(R[1], float) - o
    ey = ey - ex * float(ey @ ex)
    ey /= np.linalg.norm(ey)
    return o, ex, ey


def build(b, m, lod, r, P):
    O, EX, EY = _frame(b)
    angE = math.degrees(math.atan2(EX[1], EX[0]))

    def W(t, s, z=0.0):
        return (O[0] + EX[0] * t + EY[0] * s, O[1] + EX[1] * t + EY[1] * s, z)

    def W2(t, s):
        return (O[0] + EX[0] * t + EY[0] * s, O[1] + EX[1] * t + EY[1] * s)

    Z0, ZG, EV = b.z0, b.zg, b.z1
    XE = 30.62             # length of the main volume along the long axis
    V1 = 18.75             # depth of the main volume; wings fill s 18.75..23 / ..22.25
    ZW = ZG + 3.6          # wing wall top / flat roof
    RZ = EV + 2.4          # roof ridge
    RID = V1 / 2           # ridge across the main volume
    PT = 15.31             # portal / clock centre along the facade
    det = lod == 0

    plaster = P.get("wall_color") or PLASTER

    # helpers copied inline (landmark modules must stand alone) ------------------------
    def arch_fill(w, u0, u1, vs, rad, crown, n, mat, color, steps=8):
        c = (u0 + u1) / 2
        for k in range(steps):
            xa = u0 + (u1 - u0) * k / steps
            xb = u0 + (u1 - u0) * (k + 1) / steps
            za = vs + math.sqrt(max(0.0, rad * rad - (xa - c) ** 2))
            zb = vs + math.sqrt(max(0.0, rad * rad - (xb - c) ** 2))
            m.quad(mat, w.at(xa, za, n), w.at(xb, zb, n), w.at(xb, crown, n), w.at(xa, crown, n), color)

    def arch_band(w, u0, u1, vs, rad, n, width, mat, color, steps=8):
        c = (u0 + u1) / 2
        for k in range(steps):
            t0, t1 = math.pi * k / steps, math.pi * (k + 1) / steps
            p0 = (c + rad * math.cos(t0), vs + rad * math.sin(t0))
            p1 = (c + rad * math.cos(t1), vs + rad * math.sin(t1))
            q0 = (c + (rad + width) * math.cos(t0), vs + (rad + width) * math.sin(t0))
            q1 = (c + (rad + width) * math.cos(t1), vs + (rad + width) * math.sin(t1))
            m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n), color)

    def win(w, uc, v0, ww, wh):
        """tall window: dark recessed glass, white jambs + head, stone sill."""
        u0, u1 = uc - ww / 2, uc + ww / 2
        # glass just OUTSIDE the wall (recessed panels catch patchy sky reflections in this renderer)
        m.panel("glass", w, u0 + .02, v0 + .02, ww - .04, wh - .04, .05, GLASS)
        m.block("plastic", w, u0 - .13, v0 - .06, .13, wh + .18, .0, .07, TRIM)
        m.block("plastic", w, u1, v0 - .06, .13, wh + .18, .0, .07, TRIM)
        m.block("plastic", w, u0 - .13, v0 + wh + .02, ww + .26, .14, .0, .07, TRIM)
        m.block("stone", w, u0 - .2, v0 - .14, ww + .4, .12, .0, .1, STONE)

    def clockface(c, d, rad):
        """white disc with a dark rim on a vertical plane, outward direction d (2D unit)."""
        h = (-d[1], d[0])

        def pt(t, rr, off):
            return (c[0] + d[0] * off + h[0] * rr * math.cos(t),
                    c[1] + d[1] * off + h[1] * rr * math.cos(t),
                    c[2] + rr * math.sin(t))
        for k in range(12):
            t0, t1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            m.tri("plastic", [c, pt(t0, rad, .01), pt(t1, rad, .01)], None, TRIM)
        for k in range(12):
            t0, t1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            m.quad("plastic", pt(t0, rad, .01), pt(t1, rad, .01), pt(t1, rad + .08, .09), pt(t0, rad + .08, .09), DARK)

    # ---------------------------------------------------- lod 2: flat massing ----------------------------------------------------
    if lod == 2:
        m.box("flat", W(XE / 2, V1 / 2, (Z0 + EV) / 2), (XE, V1, EV - Z0), rot=angE, color=plaster)
        m.box("flat", W(3.98, 20.87, (Z0 + ZW) / 2), (7.96, 4.25, ZW - Z0), rot=angE, color=PLASTER2)
        m.box("flat", W(25.78, 20.5, (Z0 + ZW) / 2), (9.67, 3.5, ZW - Z0), rot=angE, color=PLASTER2)
        m.quad("flat", W(-.4, RID, RZ), W(XE + .4, RID, RZ), W(XE + .4, -.4, EV - .1), W(-.4, -.4, EV - .1), ROOF)
        m.quad("flat", W(-.4, V1 + .4, EV - .1), W(XE + .4, V1 + .4, EV - .1), W(XE + .4, RID, RZ), W(-.4, RID, RZ), ROOF)
        m.tri("flat", [W(0, 0, EV), W(0, V1, EV), W(0, RID, RZ)], None, plaster)
        m.tri("flat", [W(XE, V1, EV), W(XE, 0, EV), W(XE, RID, RZ)], None, plaster)
        m.box("flat", W(XE / 2, RID, RZ + .1), (XE + .8, .3, .2), rot=angE, color=ROOF_D)
        m.box("flat", W(PT, RID, EV + 3.75), (2.3, 2.3, 2.7), rot=angE, color=plaster)
        m.box("flat", W(PT, -.72, ZG + 3.78), (3.8, 1.44, .16), rot=angE, color=TRIM)
        m.box("flat", W(15.31, -2.35, ZG - .02), (24.5, 4.5, .16), rot=angE, color=CONC)
        m.cover(b["id"])
        return

    # ---------------------------------------------------- walls ----------------------------------------------------
    # entrance facade (s=0, outward -EY): u runs from t=XE down to 0  →  u = XE - t
    wEn = Wall(W2(XE, 0), W2(0, 0), Z0, EV)
    # north-east end (t=XE, outward +EX): u = 22.25 - s
    wNe = Wall(W2(XE, 22.25), W2(XE, 0), Z0, EV)
    # south-west end (t=0, outward -EX): u = s
    wSw = Wall(W2(0, 0), W2(0, 23), Z0, EV)
    # main volume back wall across the notch (s=18.75, outward +EY): u = t
    wBk = Wall(W2(0, V1), W2(XE, V1), Z0, EV)
    # wing walls (single storey)
    wA1 = Wall(W2(0, 23), W2(7.96, 23), Z0, ZW)           # outward +EY
    wA2 = Wall(W2(7.96, 23), W2(7.96, V1), Z0, ZW)        # outward +EX: u = 23 - s
    wB1 = Wall(W2(20.95, 22.25), W2(XE, 22.25), Z0, ZW)   # outward +EY: u = t - 20.95
    wB2 = Wall(W2(20.95, V1), W2(20.95, 22.25), Z0, ZW)   # outward -EX: u = s - 18.75

    # ---- entrance: portal + two storeys of windows (upper middle bay carries the sign)
    uEn = lambda t: XE - t
    t1 = [2.6, 5.9, 9.2, 12.5, 18.1, 21.4, 24.7, 28.0]
    ops = [Opening(uEn(PT) - 1.2, 0, 2.4, 3.4, depth=.35)]
    ops += [Opening(uEn(t) - .7, 1.3, 1.4, 2.0, depth=.25) for t in t1]
    ops += [Opening(uEn(t) - .6, 4.35, 1.2, 1.55, depth=.25) for t in t1]
    m.wall("plaster", wEn, ops, color=plaster, reveal_color=_tint(plaster, .8))
    for t in t1:
        win(wEn, uEn(t), 1.3, 1.4, 2.0)
        win(wEn, uEn(t), 4.35, 1.2, 1.55)
    # portal: stone jambs, arch band, keystone, recessed doors, fanlight
    up0, up1 = uEn(PT) - 1.2, uEn(PT) + 1.2
    m.block("stone", wEn, up0 - .3, 0, .3, 2.4, .0, .16, STONE)
    m.block("stone", wEn, up1, 0, .3, 2.4, .0, .16, STONE)
    arch_fill(wEn, up0, up1, 2.2, 1.2, 3.4, 0, "plaster", _tint(plaster, .97), 8)
    arch_band(wEn, up0 - .12, up1 + .12, 2.2, 1.32, .06, .2, "stone", TRIM, 8)
    m.block("stone", wEn, uEn(PT) - .16, 3.1, .32, .55, .0, .2, TRIM)
    m.panel("door", wEn, up0 + .06, 0, 1.1, 2.25, -.3, WOOD)
    m.panel("door", wEn, uEn(PT) + .04, 0, 1.1, 2.25, -.3, _tint(WOOD, 1.15))
    for k in range(7):
        t0, t1_ = math.pi * k / 7, math.pi * (k + 1) / 7
        m.tri("glass", [wEn.at(uEn(PT), 2.2, -.3),
                        wEn.at(uEn(PT) + 1.14 * math.cos(t0), 2.2 + 1.14 * math.sin(t0), -.3),
                        wEn.at(uEn(PT) + 1.14 * math.cos(t1_), 2.2 + 1.14 * math.sin(t1_), -.3)], None, GLASS)
    # canopy over the portal
    m.box("plastic", W(PT, -.72, ZG + 3.78), (3.8, 1.44, .16), rot=angE, color=TRIM)
    m.box("plastic", W(PT, -.72, ZG + 3.62), (3.4, 1.2, .18), rot=angE, color=_tint(TRIM, .92))
    for s in (-1, 1):
        m.box("stone", W(PT + s * 1.5, -.5, ZG + 3.3), (.14, 1.0, .55), rot=angE, color=_tint(STONE, 1.05))

    # ---- north-east + south-west ends: two storeys, wing door at the back
    for w, flip in ((wNe, True), (wSw, False)):
        u = (lambda s: 22.25 - s) if flip else (lambda s: s)
        ts = [3.0, 6.5, 10.0, 13.5, 17.0]
        ops = [Opening(u(v) - .7, 1.3, 1.4, 2.0, depth=.25) for v in ts]
        ops += [Opening(u(v) - .6, 4.35, 1.2, 1.55, depth=.25) for v in ts]
        m.wall("plaster", w, ops, color=plaster, reveal_color=_tint(plaster, .8))
        for v in ts:
            win(w, u(v), 1.3, 1.4, 2.0)
            win(w, u(v), 4.35, 1.2, 1.55)
    m.wall("plaster", wSw, [Opening(20.6 - .55, 0, 1.1, 2.3, depth=.25)], color=plaster, reveal_color=_tint(plaster, .8))
    m.panel("door", wSw, 20.6 - .5, 0, 1.0, 2.2, -.12, _tint(WOOD, .9))

    # ---- back wall across the notch: three windows + service door (middle stretch)
    ops = [Opening(t - .65, 1.3, 1.3, 1.9, depth=.25) for t in (10.5, 14.5, 18.5)]
    ops += [Opening(12.4 - .5, 0, 1.0, 2.2, depth=.25)]
    m.wall("plaster", wBk, ops, color=plaster, reveal_color=_tint(plaster, .8))
    for t in (10.5, 14.5, 18.5):
        win(wBk, t, 1.3, 1.3, 1.9)
    m.panel("door", wBk, 12.4 - .45, 0, .9, 2.1, -.12, _tint(WOOD, .85))

    # ---- wings: a window on every exposed face
    m.wall("plaster", wA1, [Opening(2.2 - .5, 1.2, 1.0, 1.5, depth=.25), Opening(5.6 - .5, 1.2, 1.0, 1.5, depth=.25)],
           color=PLASTER2, reveal_color=_tint(PLASTER2, .8))
    win(wA1, 2.2, 1.2, 1.0, 1.5)
    win(wA1, 5.6, 1.2, 1.0, 1.5)
    m.wall("plaster", wA2, [Opening(23 - 20.8 - .5, 1.2, 1.0, 1.5, depth=.25)], color=PLASTER2, reveal_color=_tint(PLASTER2, .8))
    win(wA2, 23 - 20.8, 1.2, 1.0, 1.5)
    m.wall("plaster", wB1, [Opening(t - 20.95 - .5, 1.2, 1.0, 1.5, depth=.25) for t in (23.0, 26.0, 29.0)],
           color=PLASTER2, reveal_color=_tint(PLASTER2, .8))
    for t in (23.0, 26.0, 29.0):
        win(wB1, t - 20.95, 1.2, 1.0, 1.5)
    m.wall("plaster", wB2, [Opening(20.5 - V1 - .5, 1.2, 1.0, 1.5, depth=.25)], color=PLASTER2, reveal_color=_tint(PLASTER2, .8))
    win(wB2, 20.5 - V1, 1.2, 1.0, 1.5)

    # ---- plinth, floor band, cornice on every facade
    for w in (wEn, wNe, wSw, wBk, wA1, wA2, wB1, wB2):
        m.block("stone", w, 0, 0, w.L, .85, -.02, .08, STONE)
        if w.H > 5:
            m.block("plastic", w, 0, 3.55, w.L, .16, .0, .06, TRIM)
            m.block("plastic", w, 0, w.H - .34, w.L, .26, .0, .12, TRIM)
        else:
            m.block("plastic", w, 0, w.H - .3, w.L, .22, .0, .1, TRIM)

    # ---- wing flat roofs + parapet on the outer edge
    for t0, t1_, s0, s1 in ((0, 7.96, V1, 23.0), (20.95, XE, V1, 22.25)):
        m.box("concrete", W((t0 + t1_) / 2, (s0 + s1) / 2 - .005, ZW - .02), (t1_ - t0 + .1, s1 - s0 + .01, .2), rot=angE,
              color=_tint(CONC, .9))
        m.block("plastic", Wall(W2(t0, s1), W2(t1_, s1), ZW, ZW + .38), 0, 0, t1_ - t0, .38, -.02, .08, TRIM)

    # ---------------------------------------------------- gabled roof ----------------------------------------------------
    m.quad("roof_tile", W(-.4, RID, RZ), W(XE + .4, RID, RZ), W(XE + .4, -.4, EV - .1), W(-.4, -.4, EV - .1), ROOF)
    m.quad("roof_tile", W(-.4, V1 + .4, EV - .1), W(XE + .4, V1 + .4, EV - .1), W(XE + .4, RID, RZ), W(-.4, RID, RZ),
           _tint(ROOF, .94))
    m.tri("plaster", [W(0, 0, EV), W(0, V1, EV), W(0, RID, RZ)], None, _tint(plaster, .97))
    m.tri("plaster", [W(XE, V1, EV), W(XE, 0, EV), W(XE, RID, RZ)], None, _tint(plaster, .97))
    m.box("roof_tile", W(XE / 2, RID, RZ + .08), (XE + .9, .34, .18), rot=angE, color=ROOF_D)
    if det:
        for t in (9.0, 21.5):                     # two little chimneys on the back slope
            m.box("plaster", W(t, 12.6, EV + 2.1), (.7, .7, 1.8), rot=angE, color=_tint(plaster, .9))
            m.box("stone", W(t, 12.6, EV + 3.05), (.86, .86, .16), rot=angE, color=STONE)

    # ---------------------------------------------------- clock tower on the ridge ----------------------------------------------------
    tz = EV + 2.4
    TS = 2.3                                          # tower shaft width
    m.box("plaster", W(PT, RID, tz + 1.35), (TS, TS, 2.7), rot=angE, color=plaster)
    m.block("stone", Wall(W2(PT - TS / 2, RID - TS / 2), W2(PT + TS / 2, RID - TS / 2), tz, tz + .5),
            0, 0, TS, .5, -.04, .1, _tint(STONE, 1.02))     # stone base collar above the ridge
    m.block("plastic", Wall(W2(PT - TS / 2 - .08, RID - TS / 2 - .08), W2(PT + TS / 2 + .08, RID + TS / 2 + .08), tz + 2.7, tz + 2.9),
            0, 0, TS + .16, .2, -.04, .06, TRIM)            # cornice band under the cap
    apex = W(PT, RID, tz + 4.0)
    hc = TS / 2 * 1.08
    corners = ((-hc, -hc), (hc, -hc), (hc, hc), (-hc, hc))
    for k in range(4):
        a, bq = corners[k], corners[(k + 1) % 4]
        m.tri("roof_tile", [W(PT + a[0], RID + a[1], tz + 2.9), W(PT + bq[0], RID + bq[1], tz + 2.9), apex], None, ROOF_D)
    m.box("metal_dark", W(PT, RID, tz + 4.3), (.08, .08, .6), rot=angE, color=DARK)
    for d in ((EX[0], EX[1]), (-EX[0], -EX[1]), (EY[0], EY[1]), (-EY[0], -EY[1])):
        # dark backing board, then the white face: reads at any distance against pale plaster
        bd = W(PT + d[0] * (TS / 2 + .02), RID + d[1] * (TS / 2 + .02), tz + 1.55)
        m.box("metal_dark", bd, (.05, 1.62, 1.62), rot=math.degrees(math.atan2(d[1], d[0])), color=_tint(DARK, .9))
        clockface(W(PT + d[0] * (TS / 2 + .05), RID + d[1] * (TS / 2 + .05), tz + 1.55), d, .6)
        if det:                                    # 12/3/6/9 tick marks + hands on every face
            hh = (-d[1], d[0])
            for tt in range(4):
                a = tt * math.pi / 2
                px, pz = math.sin(a) * .46, math.cos(a) * .46
                tp = (bd[0] + d[0] * .1 + hh[0] * px, bd[1] + d[1] * .1 + hh[1] * px, bd[2] + pz)
                m.box("metal_dark", tp, (.05, .05, .14), rot=math.degrees(math.atan2(hh[1], hh[0])), color=DARK)
            hp = (bd[0] + d[0] * .07, bd[1] + d[1] * .07, bd[2])
            m.box("metal_dark", (hp[0], hp[1], hp[2] + .17), (.05, .05, .34), color=DARK)

    # ---------------------------------------------------- sign over the portal ----------------------------------------------------
    m.block("plastic", wEn, uEn(PT) - 2.0, 4.5, 4.0, .85, .0, .05, _tint(TRIM, 1.0))
    sign_text(m, wEn, uEn(PT) - 1.94, 4.66, .52, "СТОЧНА ГАРА", SIGN_TX, .07)

    # ---------------------------------------------------- forecourt ----------------------------------------------------
    m.box("paving", W(15.31, -2.35, ZG - .02), (24.5, 4.5, .16), rot=angE, color=_tint(CONC, .97))
    for t in (10.2, 20.4):                       # two lamp standards
        lx, ly = W(t, -3.6)[:2]
        m.revolve("metal_dark", [(.16, 0), (.07, .3), (.07, 3.3), (.1, 3.45)], (lx, ly, ZG), sides=6, color=DARK)
        m.box("metal_dark", (lx, ly, ZG + 3.62), (.3, .3, .34), rot=angE, color=DARK)
        m.box("metal_dark", (lx, ly, ZG + 3.84), (.4, .4, .1), rot=angE, color=_tint(DARK, 1.3))
    m.cover(b["id"])


# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.55, .93))],
    "Н": [((0, 0), (0, .93)), ((.55, 0), (.55, .93)), ((0, .46), (.55, .46))],
    "О": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((.55, 0), (0, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "Ч": [((0, .93), (0, .45)), ((0, .45), (.55, .45)), ((.55, .45), (.55, .93)), ((.55, .45), (.55, 0))],
}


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
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h