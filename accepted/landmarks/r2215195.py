"""Ministry of Agriculture, Food and Forests (bul. Hristo Botev 55, 1927): the eclectic
palace on the ring footprint. Four floors of cream plaster with white trim, a curved
corner pavilion on the fitted circle through ring[10]..ring[0] with three arched wood
portals, a piano-nobile storey with pilasters, relief panels and a flag balcony, a
curved scroll pediment with a clock, a ribbed zinc dome behind it, two square zinc
towers with loggias and octagonal spires, string courses, a rusticated plinth and a
grand stair down to the boulevard.

Params: wall_color, wall_color2, accent, roof_color, height."""
import math
import numpy as np
from ks import Wall, Opening, rng, ground
from arch.utility import _ccw, walls, _tint

CREAM = "#ddd3bd"          # sun-faded cream plaster
CREAM_D = "#c9bfa9"        # shaded plaster / rustication joints
TRIM = "#f0ebdd"           # white carved trim
ZINC = "#77807a"           # grey-green zinc: towers, dome, spires
ZINC_D = "#5a665f"
WOOD = "#6b4a2c"           # portal doors
WOOD_D = "#4f3419"
GLASS = "#3f4c55"          # dark window glass
STONE = "#a5a199"          # steps, sills, plinth
PLINTH = "#8f8b82"         # grey granite plinth
ROOF = "#757a70"           # flat roof deck
DARK = "#3a3d40"           # plaque, clock hands
FLAG_BG = "#27408b"        # EU-blue flag
FLAG_G, FLAG_R, FLAG_W = "#3f7d46", "#bf2823", "#efece2"

CEN = np.array([2173.14, 2036.73])     # fitted circle of the corner pavilion
RAD = 6.24
TOW = (np.array([2173.0, 2045.3]), np.array([2178.4, 2029.8]))   # N tower, S turret engaged at the pavilion's south end
TW = 4.8                               # tower shaft side
DOME = np.array([2172.2, 2037.4])      # dome centre
F = (0.0, 3.725, 7.45, 11.175)         # floor levels above zg
CORN = 11.175                          # main cornice
PORT = [math.radians(a) for a in (-40, 1, 42)]        # arched portals
W2 = [math.radians(a) for a in (-48, -24, 0, 24, 48)]  # piano nobile windows
W3 = [math.radians(a) for a in (-36, -12, 12, 36)]     # third floor windows
ATT = [math.radians(a) for a in (-18, 0, 18)]         # attic windows
PIL = [math.radians(a) for a in (-60, -36, -12, 12, 36, 60)]    # pilasters


# ------------------------------------------------------------------ small helpers
def _P(th, r=RAD):
    return CEN + r * np.array([math.cos(th), math.sin(th)])


def _rad(th):
    return np.array([math.cos(th), math.sin(th), 0.0])


def _vert_th(R):
    """Unwrapped circle angle of ring vertices 10..0 (the pavilion arc)."""
    out, prev = [], None
    for i in range(10, len(R) + 1):
        p = np.array(R[i % len(R)])
        t = math.atan2(p[1] - CEN[1], p[0] - CEN[0])
        if prev is not None:
            while t < prev - math.pi:
                t += 2 * math.pi
        out.append(t)
        prev = t
    return out


def _arc_at(chords, TH, th):
    """(wall index, wall, u along it) for circle angle th; u linear in angle per chord."""
    for (i, w), a, b in zip(chords, TH[:-1], TH[1:]):
        if a - 1e-9 <= th <= b + 1e-9:
            f = (th - a) / (b - a) if b > a else 0.0
            return i, w, min(max(f, 0.0), 1.0) * w.L
    i, w = chords[0] if th < TH[0] else chords[-1]
    return i, w, 0.0 if th < TH[0] else w.L


def _gband(m, w, rects, top, off, color):
    """Rusticated band from the wall foot to `top`, split around rectangular openings."""
    segs = [(0.0, w.L, 0.0, top)]
    for u0, u1, v0, v1 in rects:
        u0, u1 = max(u0, .02), min(u1, w.L - .02)
        if u1 - u0 < .04 or v0 >= top - .02 or v1 <= 0:      # only rects that cross the band split it
            continue
        out = []
        for a0, a1, b0, b1 in segs:
            if u1 <= a0 + 1e-6 or u0 >= a1 - 1e-6:
                out.append((a0, a1, b0, b1))
                continue
            out.append((a0, u0, b0, b1))
            out.append((u1, a1, b0, b1))
            if v0 > b0 + .02:
                out.append((u0, u1, b0, v0))
            if b1 > v1 + .02:
                out.append((u0, u1, v1, b1))
        segs = [s for s in out if s[1] - s[0] > .02 and s[3] - s[2] > .02]
    for a0, a1, b0, b1 in segs:
        m.panel("plaster_rough", w, a0, b0, a1 - a0, b1 - b0, off, color)


def _qo(m, mat, a, b, c, d, color, out):
    """Quad, winding flipped so the normal points along `out`."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *( (a, d, c, b) if float(np.dot(n, out)) < 0 else (a, b, c, d) ), color)


def _trio(m, mat, a, b, c, color, out):
    a, b, c = map(np.asarray, (a, b, c))
    n = np.cross(b - a, c - a)
    m.tri(mat, [a, c, b] if float(np.dot(n, out)) < 0 else [a, b, c], None, color)


def _win(m, w, u, v, wd, h, r, ped=None):
    """One classical window: recessed glass, white frame, sill, mullion, head relief."""
    m.panel("glass", w, u + .05, v + .05, wd - .1, h - .1, -.07, _tint(GLASS, r.uniform(.9, 1.15)))
    m.block("pvc", w, u - .07, v - .03, .07, h + .1, .02, .08, TRIM)
    m.block("pvc", w, u + wd, v - .03, .07, h + .1, .02, .08, TRIM)
    m.block("pvc", w, u - .07, v + h, wd + .14, .09, .02, .08, TRIM)
    m.block("concrete", w, u - .12, v - .11, wd + .24, .1, .02, .14, STONE)
    m.panel("pvc", w, u + wd / 2 - .03, v, .06, h, .0, TRIM)
    m.panel("pvc", w, u, v + h * .72, wd, .06, .0, TRIM)
    if ped == "tri":                                   # shallow triangular pediment
        a, b, c = w.at(u - .12, v + h + .12, .06), w.at(u + wd + .12, v + h + .12, .06), w.at(u + wd / 2, v + h + .5, .06)
        m.tri("plaster", [a, b, c], None, TRIM)
        m.block("plaster", w, u - .12, v + h + .06, wd + .24, .07, 0, .06, TRIM)
    elif ped == "rect":                                # carved relief panel above
        m.block("plaster", w, u - .1, v + h + .12, wd + .2, .3, .02, .09, TRIM)
        m.block("plastic", w, u + wd * .2, v + h + .18, wd * .6, .18, .09, .11, _tint(TRIM, .93))


def _portal(m, w, u, r):
    """Arched wood entrance portal on the pavilion: surround, fan light, doors."""
    hw = .85
    nout = np.array([w.n[0], w.n[1], 0.0])
    m.block("plaster", w, u - hw - .28, 0, .28, 2.05, .02, .10, TRIM)          # jambs
    m.block("plaster", w, u + hw, 0, .28, 2.05, .02, .10, TRIM)
    m.block("plaster", w, u - hw - .28, 2.05, .28, .28, .02, .10, TRIM)
    m.block("plaster", w, u + hw, 2.05, .28, .28, .02, .10, TRIM)
    m.block("plaster", w, u - .16, 2.05 + hw - .12, .32, .4, .02, .12, TRIM)   # keystone
    n = 9
    for k in range(n):                                                            # arch surround
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        p0 = (u + hw * math.cos(a0), 2.05 + hw * math.sin(a0))
        p1 = (u + hw * math.cos(a1), 2.05 + hw * math.sin(a1))
        q0 = (u + (hw + .28) * math.cos(a0), 2.05 + (hw + .28) * math.sin(a0))
        q1 = (u + (hw + .28) * math.cos(a1), 2.05 + (hw + .28) * math.sin(a1))
        _qo(m, "plaster", w.at(*p0, .02), w.at(*p1, .02), w.at(*q1, .02), w.at(*q0, .02), TRIM, nout)
    m.panel("wood", w, u - hw + .06, .04, 2 * hw - .12, 2.0, -.06, WOOD)          # leaves
    m.block("wood", w, u - .035, .04, .07, 2.0, -.05, .0, WOOD_D)
    for du in (-.42, .42):
        m.panel("wood", w, u + du - .26, .3, .52, .7, -.05, _tint(WOOD, 1.25))
        m.panel("wood", w, u + du - .26, 1.2, .52, .6, -.05, _tint(WOOD, .85))
    m.panel("glass", w, u - hw + .06, 2.05, 2 * hw - .12, hw - .1, -.04, WOOD_D)  # fan ground
    for k in range(1, 6):                                                          # fan spokes
        a = math.pi * k / 6
        px, py = -math.sin(a) * .03, math.cos(a) * .03
        e = (u + (hw - .12) * math.cos(a), 2.05 + (hw - .12) * math.sin(a))
        _trio(m, "wood", w.at(u, 2.05, -.02), w.at(e[0] + px, e[1] + py, -.02), w.at(e[0] - px, e[1] - py, -.02), WOOD_D, nout)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or CREAM
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    zc = P.get("wall_color2") or ZINC
    gv = zg - z0
    R, n = ring, len(ring)
    TH = _vert_th(R)
    ws = walls(ring, b.get("holes") or [], z0, z1)
    ents = [(e["edge"], e["at"]) for e in (b.get("entrances") or [])]
    pav = set(range(10, 18))

    if lod == 2:
        m.prism("flat", ring, z0, z1, b.get("holes") or [], color=wc, top_mat="flat", top_color=rc)
        for c in TOW:
            m.box("flat", (c[0], c[1], (z0 + zg + 17.6) / 2), (TW, TW, zg + 17.6 - z0), 0, zc)
            m.revolve("flat", [(1.9, zg + 19.7), (.9, zg + 23.0), (0.0, zg + 26.15)], (c[0], c[1], 0), 6, zc, smooth=False)
        m.revolve("flat", [(3.4, zg + 15.0), (3.3, zg + 16.7), (2.0, zg + 18.6), (0.0, zg + 19.45)], (DOME[0], DOME[1], 0), 8, zc, smooth=False)
        thc, a0, a1 = math.radians(1), math.radians(-25), math.radians(27)
        for k in range(6):
            t0 = a0 + (a1 - a0) * k / 6; t1 = a0 + (a1 - a0) * (k + 1) / 6
            f0 = min(max((t0 - thc) / math.radians(26), -1), 1); f1 = min(max((t1 - thc) / math.radians(26), -1), 1)
            v0, v1 = 14.9, 14.9 + 3.2 * math.cos(f1 * math.pi / 2) ** 1.3
            v2 = 14.9 + 3.2 * math.cos(f0 * math.pi / 2) ** 1.3
            _qo(m, "flat", (*_P(t0, RAD + .3), zg + v0), (*_P(t1, RAD + .3), zg + v0),
                (*_P(t1, RAD + .3), zg + v1), (*_P(t0, RAD + .3), zg + v2), wc, _rad((t0 + t1) / 2))
        return

    # ------------------------------------------------------------------ straight walls
    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("plaster", w, color=wc)
            continue
        if i in pav:
            continue
        op = []
        if lod == 0:
            for f in (0, 1, 2):
                v0 = F[f] + gv + (0.9, 0.55, 0.8)[f]
                hgt = (2.2, 2.6, 2.0)[f]
                nb = max(1, round(w.L / 3.4))
                s = w.L / nb
                wd = min(1.5, s - 1.6)
                if wd < .7:
                    continue
                for k in range(nb):
                    c = (k + .5) * s
                    if c < 1.6 or c > w.L - 1.2:
                        continue
                    if any(ei == i and abs(at - c) < 1.6 for ei, at in ents):
                        continue
                    op.append(Opening(k * s + (s - wd) / 2, v0, wd, hgt, .16))
            cut = m.wall("plaster", w, op, wc)
            rects = [(o.u, o.u + o.w, o.v, o.v + o.h) for o in cut]
            for ei, at in ents:
                if ei == i:
                    uc = min(max(at, .9), w.L - .9)
                    rects.append((uc - .95, uc + .95, gv - .05, gv + 2.7))
            _gband(m, w, rects, gv + 3.72, .05, _tint(STONE, .92))    # rusticated ground storey
            for o in cut:
                f = 0 if o.v < gv + 3.7 else (1 if o.v < gv + 7.4 else 2)
                _win(m, w, o.u, o.v, o.w, o.h, r, ped=("tri" if f == 1 else ("rect" if f == 2 else None)))
            for k in range(nb + 1):                                 # pilasters between bays, floors 1-2
                u = k * s
                if u < 1.0 or u > w.L - 1.0:
                    continue
                m.block("plaster", w, u - .16, gv + 3.6, .32, 7.3, 0, .09, _tint(wc, 1.05))
                m.block("plaster", w, u - .26, gv + 10.62, .52, .24, 0, .12, _tint(wc, 1.08))
            for ei, at in ents:
                if ei == i and at < w.L:
                    uc = min(max(at, .9), w.L - .9)
                    m.panel("wood", w, uc - .8, gv + .02, 1.6, 2.5, -.05, WOOD)
                    m.block("concrete", w, uc - 1.0, gv - .16, 2.0, .16, 0, .4, STONE)
        else:
            m.wall("plaster" if lod == 1 else "flat", w, color=wc)
            if lod >= 1:
                for f in (0, 1, 2):
                    v0 = F[f] + gv + (0.9, 0.55, 0.8)[f]
                    nb = max(1, round(w.L / 3.4)); s = w.L / nb
                    if s - 1.6 < .7:
                        continue
                    for k in range(nb):
                        c = (k + .5) * s
                        if c < 1.6 or c > w.L - 1.2:
                            continue
                        m.panel("glass", w, k * s + (s - 1.0) / 2, v0, 1.0, (2.2, 2.6, 2.0)[f], .02, GLASS)
                for ei, at in ents:
                    if ei == i and at < w.L:
                        m.panel("wood", w, min(max(at, .9), w.L - .9) - .8, gv + .02, 1.6, 2.5, -.02, WOOD)
        m.panel("concrete", w, 0, 0, w.L, gv + .6, .03, PLINTH)      # granite plinth band

    for w in ws[n:]:                                                 # courtyard walls
        m.wall("plaster", w[1], color=_tint(wc, .9))

    # ------------------------------------------------------------------ pavilion arc
    chords = [(i, ws[i][1]) for i in sorted(pav)]
    bays = []                                                        # (wall idx, wall, u0, v0, w, h, kind)
    for th in PORT:
        i, w, uc = _arc_at(chords, TH, th)
        bays.append((i, w, uc - .85, gv, 1.7, 2.9, "wood"))
    for th in W2:
        i, w, uc = _arc_at(chords, TH, th)
        c0 = abs(th - math.radians(1)) < .05
        bays.append((i, w, uc - .52, gv + (4.02 if c0 else 4.25), 1.05, 2.72 if c0 else 2.5, "glass"))
    for th in W3:
        i, w, uc = _arc_at(chords, TH, th)
        bays.append((i, w, uc - .5, gv + 8.2, 1.0, 2.0, "glass"))
    for th in ATT:
        i, w, uc = _arc_at(chords, TH, th)
        bays.append((i, w, uc - .35, gv + 11.95, .7, .95, "glass"))
    op = {i: [Opening(b_[2], b_[3], b_[4], b_[5], .16) for b_ in bays if b_[0] == i] for i, _ in chords}
    for i, w in chords:
        cut = m.wall("plaster", w, op[i], wc)
        m.panel("concrete", w, 0, 0, w.L, gv + .6, .03, PLINTH)
        if lod >= 1:
            for b_ in bays:
                if b_[0] == i:
                    m.panel("glass" if b_[6] == "glass" else "wood", w, b_[2] + .05, b_[3] + .05, b_[4] - .1, b_[5] - .1, .02, GLASS if b_[6] == "glass" else WOOD)
        if lod == 0:
            _gband(m, w, [(o.u, o.u + o.w, o.v, o.v + o.h) for o in cut], gv + 3.72, .05, _tint(STONE, .92))
    if lod == 0:
        for b_ in bays:
            i, w, u0, v0, wd, h0, kind = b_
            if kind == "wood":
                _portal(m, w, u0 + wd / 2, r)
            else:
                _win(m, w, u0, v0, wd, h0, r, ped="rect" if h0 > 2.4 else None)
        for th in PIL:                                               # pilasters, floors 1-2
            i, w, uc = _arc_at(chords, TH, th)
            m.block("plaster", w, uc - .2, gv + 3.9, .4, 3.55, .02, .13, TRIM)
            m.block("plaster", w, uc - .3, gv + 7.2, .6, .26, .02, .17, TRIM)
            m.block("plaster", w, uc - .26, gv + 3.72, .52, .18, .02, .1, TRIM)
        i, w, uc = _arc_at(chords, TH, math.radians(1))
        _balcony(m, w, uc, gv)
        i, w, uc = _arc_at(chords, TH, math.radians(-22))
        m.block("plastic", w, uc - .45, gv + 1.5, .9, .6, .02, .07, DARK)     # name plaque
        _pediment(m, zg, tc, wc)
        _stair(m, zg, r)
        _dome(m, zg, zc, r)
        for j, c in enumerate(TOW):
            _tower(m, c, zg, z0, zc, r, wc, grounded=(j == 1))

    # ------------------------------------------------------------------ courses, roof
    prof_s = [(-.02, 0), (-.24, .08), (-.24, .24), (-.02, .32)]
    for zlv in (3.725, 7.45):
        m.sweep("plaster", prof_s, ring, zg + zlv, closed=True, color=tc)
    m.sweep("plaster", [(-.02, 0), (-.38, .14), (-.38, .38), (-.02, .52)], ring, zg + CORN, closed=True, color=tc)
    m.sweep("plaster", [(-.02, 0), (-.26, .06), (-.26, .22), (-.02, .28)], ring, z1, closed=True, color=tc)
    m.polygon("roof_bitumen", ring, z1, b.get("holes") or [], rc)
    m.sweep("plaster", [(.02, 0), (.42, 0), (.42, .95), (.02, .95)], ring, z1, closed=True, color=_tint(wc, .98))
    m.sweep("plaster", [(-.06, .95), (.48, .95), (.48, 1.07), (-.06, 1.07)], ring, z1, closed=True, color=tc)
    if lod == 1:
        _dome(m, zg, zc, r, light=True)
        for j, c in enumerate(TOW):
            zb1 = zg + 1.0 if j == 1 else zg + 11.2
            if j == 1:
                m.box("concrete", (c[0], c[1], z0 + .5), (TW + .3, TW + .3, 1.0), 0, PLINTH)
            m.box("roof_metal", (c[0], c[1], (zb1 + zg + 17.6) / 2), (TW, TW, zg + 17.6 - zb1), 0, zc)
            m.revolve("roof_metal", [(2.4, zg + 19.7), (0.0, zg + 26.15)], (c[0], c[1], 0), 6, zc, smooth=False)
    if lod == 0:
        m.box("roof_metal", (2160.0, 2050.0, z1 + .7), (2.6, 2.0, 1.4), 25.0, _tint(zc, 1.0))
        m.box("plaster", (2160.0, 2050.0, z1 + 1.44), (2.74, 2.14, .08), 25.0, STONE)
        m.box("roof_metal", (2154.5, 2043.0, z1 + .45), (1.7, 1.2, .9), -12.0, ZINC_D)
        m.box("concrete", (2166.5, 2052.5, z1 + .3), (2.4, 1.5, .6), 12.0, _tint(STONE, .9))


# ------------------------------------------------------------------ pavilion details
def _balcony(m, w, uc, gv):
    """Flag balcony with balustrade at the centre of the piano nobile."""
    m.block("plaster", w, uc - 1.6, gv + 3.85, 3.2, .2, -.04, .9, TRIM)
    m.block("plaster", w, uc - 1.6, gv + 4.85, 3.2, .12, .78, .9, TRIM)
    for k in range(11):
        u = uc - 1.55 + k * 3.1 / 10
        m.block("plaster", w, u - .04, gv + 4.05, .08, .8, .8, .88, TRIM)
    for du in (-1.3, 0, 1.3):
        m.block("plaster", w, uc + du - .12, gv + 3.35, .24, .5, -.02, .5, TRIM)
    for du, cols in ((-1.45, (FLAG_W, FLAG_G, FLAG_R)), (1.45, (FLAG_BG, FLAG_BG, FLAG_BG))):
        m.block("metal_dark", w, uc + du - .03, gv + 4.0, .06, 1.75, .8, .86, DARK)
        s = 1 if du < 0 else -1
        for k, c in enumerate(cols):
            u0 = uc + du + (.03 if s > 0 else -.83)
            m.panel("plastic", w, u0, gv + 5.52 - k * .22, .8, .2, .83, c)


def _pediment(m, zg, tc, wc):
    """Curved scroll pediment with clock on top of the pavilion."""
    R = RAD + .12
    thc = math.radians(1)
    a0, a1 = thc - math.radians(26), thc + math.radians(26)
    ns = 16

    def vt(t):
        f = min(max((t - thc) / math.radians(26), -1), 1)
        return 15.3 + 3.2 * math.cos(f * math.pi / 2) ** 1.3

    def pt(t, r, v):
        p = _P(t, r)
        return (p[0], p[1], zg + v)

    for k in range(ns):
        t0 = a0 + (a1 - a0) * k / ns; t1 = a0 + (a1 - a0) * (k + 1) / ns
        tm = (t0 + t1) / 2
        out = _rad(tm)
        _qo(m, "plaster", pt(t0, R, 14.9), pt(t1, R, 14.9), pt(t1, R, 15.3), pt(t0, R, 15.3), tc, out)   # entablature
        _qo(m, "plaster", pt(t0, R, 15.3), pt(t1, R, 15.3), pt(t1, R, vt(t1)), pt(t0, R, vt(t0)), wc, out)  # curved face
        _qo(m, "plaster", pt(t0, R + .04, vt(t0)), pt(t1, R + .04, vt(t1)), pt(t1, R + .04, vt(t1) + .22), pt(t0, R + .04, vt(t0) + .22), tc, out)  # top band
        _qo(m, "plaster", pt(t0, R + .04, vt(t0) + .22), pt(t1, R + .04, vt(t1) + .22), pt(t1, R, vt(t1) + .22), pt(t0, R, vt(t0) + .22), tc, (0, 0, 1))  # top cap
    for t, s in ((a0, -1), (a1, 1)):                                                       # scroll volutes
        p = _P(t, R + .12)
        rot = math.degrees(t) + 90
        m.box("plaster", (p[0], p[1], zg + 15.52), (.75, .42, .44), rot, tc)
        m.box("plaster", (p[0], p[1], zg + 15.88), (.48, .36, .3), rot, tc)
        q = _P(t + s * math.radians(3.2), R + .12)
        m.box("plaster", (q[0], q[1], zg + 15.4), (.4, .36, .5), rot, tc)
        _qo(m, "plaster", pt(t, R, 14.9), pt(t, R + .3, 14.9), pt(t, R + .3, vt(t) + .22), pt(t, R, vt(t) + .22), wc,
            np.array([math.sin(t), -math.cos(t), 0]) * -s)                                  # end cap
    p = _P(thc, R + .05)                                                                   # central urn
    m.revolve("plaster", [(0.0, zg + 18.7), (.3, zg + 18.95), (.2, zg + 19.15), (.32, zg + 19.27), (0.0, zg + 19.45)], (p[0], p[1], 0), 8, tc)
    _clock(m, zg, thc, R + .06)


def _clock(m, zg, th, r):
    """Round clock on the pediment face."""
    p = _P(th, r)
    R0 = 1.15
    O = np.array([p[0], p[1], zg + 16.9])
    T = np.array([-math.sin(th), math.cos(th), 0.0])
    N = _rad(th)
    rc = 12
    face = [O + T * (R0 * math.cos(2 * math.pi * k / rc)) + np.array([0, 0, R0 * math.sin(2 * math.pi * k / rc)]) for k in range(rc + 1)]
    for k in range(rc):
        _trio(m, "plastic", O, face[k], face[k + 1], "#efe9da", N)
    for k in range(rc):
        a, bb = 2 * math.pi * k / rc, 2 * math.pi * (k + 1) / rc
        _qo(m, "plastic", O + T * (R0 * math.cos(a)) + np.array([0, 0, R0 * math.sin(a)]),
            O + T * (R0 * math.cos(bb)) + np.array([0, 0, R0 * math.sin(bb)]),
            O + T * ((R0 + .17) * math.cos(bb)) + np.array([0, 0, (R0 + .17) * math.sin(bb)]),
            O + T * ((R0 + .17) * math.cos(a)) + np.array([0, 0, (R0 + .17) * math.sin(a)]), DARK, N)
    O2 = O + N * .04
    _qo(m, "plastic", O2 + T * -.04, O2 + T * .04, O2 + np.array([0, 0, .92]) + T * .03, O2 + np.array([0, 0, .92]) - T * .03, DARK, N)
    hd = (T * -.57 + np.array([0, 0, .68])) / .893
    pp = (T * .68 + np.array([0, 0, .57])) / .888
    _qo(m, "plastic", O2 - pp * .04, O2 + pp * .04, O2 + hd * .68 + pp * .03, O2 + hd * .68 - pp * .03, DARK, N)
    _qo(m, "plastic", O2 - T * .08, O2 + T * .08, O2 + T * .08 + np.array([0, 0, .08]), O2 - T * .08 + np.array([0, 0, .08]), DARK, N)


def _stair(m, zg, r):
    """Grand stair from the central portal down to the boulevard."""
    yc, x0, hw = 2036.6, 2179.5, 2.6
    y0, y1 = yc - hw, yc + hw
    gend = min(ground(x0 + 7.0, yc), ground(x0 + 11.0, yc)) - .05
    drop = zg - gend
    nst = max(4, round(drop / .17))
    ris, tread = drop / nst, .32
    L = nst * tread
    for k in range(nst):
        xa = x0 + k * tread
        zt = zg - ris * k
        m.box("concrete", (xa + tread / 2, yc, (zt + gend - .4) / 2), (tread, hw * 2, zt - gend + .4), 0, _tint(STONE, r.uniform(.95, 1.05)))
    m.box("concrete", (x0 + L + .9, yc, gend - .15), (1.8, hw * 2 + .6, .3), 0, STONE)
    for ya, yb in ((y0 - .45, y0), (y1, y1 + .45)):                      # sloped cheek walls
        za, zb = zg + 1.0, gend + .9
        _qo(m, "plaster", (x0, ya, zg - 3), (x0 + L, ya, gend - 3), (x0 + L, ya, zb), (x0, ya, za), CREAM, (0, -1, 0))
        _qo(m, "plaster", (x0, yb, zg - 3), (x0 + L, yb, gend - 3), (x0 + L, yb, zb), (x0, yb, za), CREAM, (0, 1, 0))
        _qo(m, "plaster", (x0, ya, za), (x0 + L, ya, zb), (x0 + L, yb, zb), (x0, yb, za), TRIM, (0, 0, 1))
        _qo(m, "plaster", (x0, ya, zg - 3), (x0, yb, zg - 3), (x0, yb, za), (x0, ya, za), CREAM, (-1, 0, 0))
        _qo(m, "plaster", (x0 + L, ya, gend - 3), (x0 + L, yb, gend - 3), (x0 + L, yb, zb), (x0 + L, ya, zb), CREAM, (1, 0, 0))
    for yy in (y0 - 1.1, y1 + 1.1):                                       # planters
        m.box("concrete", (x0 + L + .9, yy, gend + .35), (.8, .8, .7), 0, STONE)
        m.box("leaf", (x0 + L + .9, yy, gend + .78), (.7, .7, .25), 0, "#4a5d3a")


def _dome(m, zg, zc, r, light=False):
    """Ribbed zinc dome behind the pediment."""
    c = DOME
    ns = 8 if light else 16
    m.revolve("roof_metal", [(3.55, zg + 14.8), (3.55, zg + 15.05), (3.35, zg + 15.2)], (c[0], c[1], 0), ns, "#c9c4b4")
    m.revolve("roof_metal", [(3.4, zg + 15.0), (3.4, zg + 16.4)], (c[0], c[1], 0), ns, zc)
    m.revolve("roof_metal", [(3.45, zg + 16.4), (3.52, zg + 16.55), (3.3, zg + 16.72)], (c[0], c[1], 0), ns, "#c9c4b4")
    m.revolve("roof_metal", [(3.3, zg + 16.7), (2.9, zg + 17.7), (2.0, zg + 18.6), (.9, zg + 19.2), (0.0, zg + 19.45)],
              (c[0], c[1], 0), ns, zc, smooth=False)
    if not light:
        for k in range(12):
            a = 2 * math.pi * k / 12
            pts = [(c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), zg + zz) for rr, zz in ((3.34, 16.72), (2.94, 17.7), (2.04, 18.6), (.94, 19.2))]
            m.tube("roof_metal", pts, .06, 4, ZINC_D)
    m.revolve("roof_metal", [(0.0, zg + 19.45), (.3, zg + 19.62), (.32, zg + 19.78), (0.0, zg + 19.92)], (c[0], c[1], 0), 8, zc)


def _tower(m, c, zg, z0, zc, r, wc, grounded=False):
    """Square zinc corner tower: ribbed shaft, loggia, octagonal spire, ball.
    `grounded` turrets stand outside the ring and rise from the street on a
    rusticated plaster base; those engaged in the roof mass stop at the shaft."""
    x, y = c
    zb, zt = (zg + 1.0 if grounded else zg + 11.2), zg + 17.6
    if grounded:
        m.box("concrete", (x, y, z0 + .5), (TW + .3, TW + .3, 1.0), 0, PLINTH)
    m.box("roof_metal", (x, y, (zb + zt) / 2), (TW, TW, zt - zb), 0, zc)
    for f in range(4):                                                    # vertical ribs
        nx, ny = [(1, 0), (0, 1), (-1, 0), (0, -1)][f]
        tx, ty = ny, -nx
        for k in (-2, -1, 0, 1, 2):
            off = k * .92
            cx = x + nx * (TW / 2 + .03) + tx * off
            cy = y + ny * (TW / 2 + .03) + ty * off
            sx, sy = (.14, .12) if nx else (.12, .14)
            vr = zg + 1.2 if grounded else zg + 12.3
            m.box("roof_metal", (cx, cy, (vr + zt - .15) / 2), (sx, sy, zt - .15 - vr), 0, _tint(zc, 1.12))
    m.box("plaster", (x, y, zg + 17.75), (TW + .5, TW + .5, .3), 0, "#c9c4b4")          # corona
    for ux in (-1.95, 1.95):                                                    # loggia piers
        for uy in (-1.95, 1.95):
            m.box("roof_metal", (x + ux, y + uy, zg + 18.65), (.55, .55, 1.5), 0, zc)
    m.box("plaster", (x, y, zg + 18.1), (3.5, 3.5, .5), 0, _tint(zc, .55))              # shaded loggia back
    m.box("plaster", (x, y, zg + 19.52), (TW + .5, TW + .5, .34), 0, "#c9c4b4")         # loggia cornice
    for ux in (-2.2, 2.2):
        for uy in (-2.2, 2.2):
            m.revolve("plaster", [(.0, zg + 19.69), (.16, zg + 19.82), (.1, zg + 19.98), (.18, zg + 20.06), (.0, zg + 20.14)], (x + ux, y + uy, 0), 6, "#c9c4b4")
    m.revolve("roof_metal", [(2.4, zg + 19.69), (2.2, zg + 20.6), (1.5, zg + 22.8), (.6, zg + 25.2), (.12, zg + 26.0), (0.0, zg + 26.15)],
              (x, y, 0), 8, zc, smooth=False)
    m.revolve("roof_metal", [(0.0, zg + 26.15), (.26, zg + 26.34), (.28, zg + 26.5), (0.0, zg + 26.68)], (x, y, 0), 8, zc)