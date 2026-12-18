"""Sofia Court House (СЪДЕБНА ПАЛАТА, bul. Vitosa 2 /_positano, 1927-1933): the neoclassical
ring block. Cream limestone ashlar, a giant Corinthian order on the boulevard facade (edge 4)
and the east facade (edge 19): round-arched ground floor with iron grilles, two rows of
rectangular windows, engaged half-columns, an inscription frieze drawn letter by letter as
geometry, a dentil cornice, an attic storey with round-arch windows and a green copper coping
band. Bronze lions on granite pedestals and an iron fence along the two monumental facades;
plain ashlar with a granite plinth on the Lavel and Alabin sides; plain courtyard walls."""

import math
import numpy as np
from ks import Wall, Opening, rng
from arch.utility import _ccw, walls, _tint

CREAM = "#e4ddca"          # sun-faded limestone ashlar
CREAM_D = "#cfc7b2"        # shaded ashlar, recesses
TRIM = "#efe9d9"           # carved trim: sills, frames, cornices
GRAN = "#8f8d84"           # grey granite plinth and pedestals
GRAN_D = "#7b7970"
COPPER = "#5f8577"         # verdigris copper coping
DARK = "#33363a"           # inscription letters, grilles
IRON = "#26282b"           # fence
WOOD = "#5d4630"
GLASS = "#46525b"          # dark window glass
ROOF = "#77746c"
STONE = "#b5b0a4"

GV_OFF = None              # set per building: zg - z0


# ---------------------------------------------------------------- small helpers (local copy)
def _qo(m, mat, a, b, c, d, color, out):
    """Quad, winding flipped so the normal points along `out`."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *(((a, d, c, b)) if float(np.dot(n, out)) < 0 else (a, b, c, d)), color)


def _arc_band(m, mat, w, uc, vc, r0, r1, a0, a1, n, color, seg=8, out=None):
    """Annular band (archivolt) in the wall plane: angles a0..a1 measured from +u axis."""
    out = out if out is not None else np.array([w.n[0], w.n[1], 0.0])
    for k in range(seg):
        t0, t1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg
        _qo(m, mat, w.at(uc + r0 * math.cos(t0), vc + r0 * math.sin(t0), n),
            w.at(uc + r1 * math.cos(t0), vc + r1 * math.sin(t0), n),
            w.at(uc + r1 * math.cos(t1), vc + r1 * math.sin(t1), n),
            w.at(uc + r0 * math.cos(t1), vc + r0 * math.sin(t1), n), color, out)


def _half_col(m, mat, w, uc, v0, v1, r, color, sides=8):
    """Engaged half-column shaft: arc quads only, chord open against the wall."""
    for k in range(sides):
        a0, a1 = math.pi + math.pi * k / sides, math.pi + math.pi * (k + 1) / sides
        # arc in (u, n): n = r*sin(a) with a in pi..2pi -> n <= 0; flip: use -sin
        p0 = (uc + r * math.cos(a0), -r * math.sin(a0))
        p1 = (uc + r * math.cos(a1), -r * math.sin(a1))
        m.quad(mat, w.at(p0[0], v0, p0[1]), w.at(p1[0], v0, p1[1]),
               w.at(p1[0], v1, p1[1]), w.at(p0[0], v1, p0[1]), color)


# ---------------------------------------------------------------- glyph strokes (unit box, h=1)
def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _arcq(cx, cy, r0, r1, a0, a1, seg):
    out = []
    for k in range(seg):
        t0, t1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg
        out.append([(cx + r0 * math.cos(t0), cy + r0 * math.sin(t0)), (cx + r1 * math.cos(t0), cy + r1 * math.sin(t0)),
                    (cx + r1 * math.cos(t1), cy + r1 * math.sin(t1)), (cx + r0 * math.cos(t1), cy + r0 * math.sin(t1))])
    return out


GLYPHS = {
    "А": [_rect(0.02, 0, 0.18, 1), _rect(0.54, 0, 0.70, 1), _rect(0.18, 0.30, 0.54, 0.44)],
    "Б": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.62, 1), _rect(0.15, 0.45, 0.72, 0.60), _rect(0.57, 0, 0.72, 0.60), _rect(0.15, 0, 0.72, 0.15)],
    "Д": [_rect(0.14, 0.85, 0.58, 1), [(0.02, 0.16), (0.16, 0.16), (0.28, 0.85), (0.14, 0.85)], [(0.44, 0.85), (0.58, 0.85), (0.70, 0.16), (0.56, 0.16)], _rect(0, 0, 0.72, 0.16), _rect(0.02, -0.20, 0.16, 0.02), _rect(0.56, -0.20, 0.70, 0.02)],
    "Е": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.66, 1), _rect(0.15, 0.42, 0.56, 0.57), _rect(0.15, 0, 0.66, 0.15)],
    "И": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), [(0.15, 0), (0.31, 0), (0.57, 1), (0.41, 1)]],
    "К": [_rect(0, 0, 0.15, 1), [(0.15, 0.50), (0.30, 0.50), (0.72, 1), (0.57, 1)], [(0.15, 0.50), (0.30, 0.50), (0.57, 0), (0.42, 0)]],
    "Л": [_rect(0, 0.85, 0.72, 1), _rect(0.57, 0, 0.72, 1), _rect(0.00, 0, 0.15, 0.85)],
    "М": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), [(0.15, 1), (0.30, 1), (0.43, 0.2), (0.31, 0.2)], [(0.42, 1), (0.57, 1), (0.41, 0.2), (0.29, 0.2)]],
    "Н": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), _rect(0.15, 0.42, 0.57, 0.57)],
    "П": [_rect(0, 0.85, 0.72, 1), _rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1)],
    "Р": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.55, 1), _rect(0.55, 0.50, 0.70, 1), _rect(0.15, 0.50, 0.55, 0.65)],
    "С": _arcq(0.40, 0.50, 0.24, 0.40, math.radians(35), math.radians(325), 8),
    "Т": [_rect(0, 0.85, 0.72, 1), _rect(0.285, 0, 0.435, 1)],
    "Х": [[(0, 1), (0.16, 1), (0.72, 0), (0.56, 0)], [(0.56, 1), (0.72, 1), (0.16, 0), (0, 0)]],
    "Ъ": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.62, 0.52, 0.77), _rect(0.52, 0.30, 0.67, 0.77), _rect(0.15, 0.30, 0.52, 0.45)],
}
GW = 0.72


def draw_text(m, w, mat, color, s, u0, v0, cap, n=0.05, pitch=None, arc=None):
    """Letters as flat quads on the wall plane. arc=(cu, cv, R, a_start, a_end) places them
    on a circle (rainbow): glyph up = radial out, right = tangent of decreasing angle."""
    if pitch is None:
        pitch = GW * cap * 1.0 + 0.30 * cap
    if arc:
        cu, cv, R, a0, a1 = arc
        ws = [GW * cap if c != " " else 0.45 * cap for c in s]
        tot = sum(ws) + 0.18 * cap * (len(s) - 1)
        ang = tot / R
        th = a0 - (a0 - a1) * 0.5 - ang / 2 + ang / 2   # centre the string on the mid angle
        th = (a0 + a1) / 2
        run = []
        cur = 0.0
        for c, wd in zip(s, ws):
            run.append((c, cur + wd / 2))
            cur += wd + 0.18 * cap
        for c, cc in run:
            if c == " ":
                continue
            t = th + (cc - tot / 2) / R * -1.0          # advance to the left = angle up
            ux, uy = math.cos(t), math.sin(t)           # glyph up (radial)
            rx, ry = math.sin(t), -math.cos(t)          # glyph right (tangent)
            base = (cu + ux * R, cv + uy * R)
            for poly in GLYPHS[c]:
                pts = []
                for x, y in poly:
                    gu = base[0] + rx * ((x - GW / 2) * cap) + ux * (y * cap)
                    gv = base[1] + ry * ((x - GW / 2) * cap) + uy * (y * cap)
                    pts.append(w.at(gu, gv, n))
                _qo(m, mat, pts[0], pts[1], pts[2], pts[3] if len(pts) > 3 else pts[2], color,
                    np.array([w.n[0], w.n[1], 0.0]))
        return
    for i, c in enumerate(s):
        if c == " ":
            continue
        for poly in GLYPHS[c]:
            pts = [w.at(u0 + i * pitch + (x - GW / 2) * cap, v0 + y * cap, n) for x, y in poly]
            if len(pts) == 4:
                m.quad(mat, pts[0], pts[1], pts[2], pts[3], color)
            else:
                a, b, cc = pts[0], pts[1], pts[2]
                m.tri(mat, [a, b, cc], None, color)
                m.tri(mat, [a, cc, pts[3]], None, color)


# ---------------------------------------------------------------- facade pieces
def _win(m, w, u, v, wd, h, r, frame=TRIM, lit=None):
    """Rectangular window: recessed glass, white frame, sill, one mullion."""
    m.panel("glass", w, u + .04, v + .04, wd - .08, h - .08, -.07, lit or _tint(GLASS, r.uniform(.85, 1.25)))
    m.block("pvc", w, u - .07, v - .03, .07, h + .09, .02, .09, frame)
    m.block("pvc", w, u + wd, v - .03, .07, h + .09, .02, .09, frame)
    m.block("pvc", w, u - .07, v + h, wd + .14, .08, .02, .09, frame)
    m.block("concrete", w, u - .13, v - .10, wd + .26, .10, .02, .15, STONE)
    m.panel("pvc", w, u + wd / 2 - .03, v, .06, h, .0, frame)
    m.panel("pvc", w, u, v + h * .68, wd, .06, .0, frame)


def _arch_open(m, w, uc, vg, aw, spring, crown, grille=True, door=False, r=None):
    """Round-arched ground opening: rect cut up to the crown, recessed dark fill, archivolt
    band covering the spandrel corners, grille bars or a wood door."""
    hw = aw / 2
    top = vg + crown
    op = Opening(uc - hw, vg, aw, crown, .16)
    m.panel("plaster_rough", w, uc - hw, vg, aw, crown, -.14, _tint(DARK, .55 if not door else .8))
    if door:
        m.panel("wood", w, uc - hw + .12, vg + .05, aw - .24, spring - .15, -.10, WOOD)
        m.panel("glass", w, uc - hw + .2, vg + spring - .1, aw - .4, crown - spring + .05, -.09, _tint(GLASS, .8))
    elif grille:
        for k in range(5):
            u = uc - hw + .25 + k * (aw - .5) / 4
            m.panel("metal_dark", w, u - .03, vg + .1, .06, spring + .3, -.08, IRON)
        m.panel("metal_dark", w, uc - hw + .1, vg + spring * .55, aw - .2, .07, -.08, IRON)
        m.panel("metal_dark", w, uc - hw + .1, vg + spring - .1, aw - .2, .07, -.08, IRON)
        _arc_band(m, "metal_dark", w, uc, vg + spring, hw - .25, hw - .12, 0, math.pi, -.08, IRON, 6)
    _arc_band(m, "plaster", w, uc, vg + spring, hw - .02, hw + .38, 0, math.pi, .03, _tint(CREAM, 1.04), 8)
    _arc_band(m, "plaster", w, uc, vg + spring, hw + .38, hw + .52, 0, math.pi, .02, CREAM_D, 8)
    m.block("plaster", w, uc - .17, vg + spring + hw - .05, .34, .5, .02, .10, TRIM)   # keystone


def _attic_win(m, w, uc, v0, aw, ah, r):
    """Small round-arch attic window: recessed glass, radial bars, archivolt, keystone."""
    hw = aw / 2
    sp = v0 + ah - hw
    m.panel("glass", w, uc - hw + .03, v0 + .03, aw - .06, ah - .06, -.08, _tint(GLASS, r.uniform(.9, 1.2)))
    for k in range(1, 6):
        a = math.pi * k / 6
        m.panel("pvc", w, uc - .025, v0 + .05, .05, ah - .1, -.05, TRIM)
        _qo(m, "pvc", w.at(uc, sp, -.05), w.at(uc + (hw - .06) * math.cos(a), sp + (hw - .06) * math.sin(a), -.05),
            w.at(uc + (hw - .06) * math.cos(a) + .04, sp + (hw - .06) * math.sin(a), -.05), w.at(uc + .04, sp, -.05), TRIM,
            np.array([w.n[0], w.n[1], 0.0]))
        break
    m.block("pvc", w, uc - hw - .05, v0 - .02, .05, ah + .06, .01, .07, TRIM)
    m.block("pvc", w, uc + hw, v0 - .02, .05, ah + .06, .01, .07, TRIM)
    _arc_band(m, "plaster", w, uc, sp, hw, hw + .22, 0, math.pi, .03, TRIM, 6)
    m.block("plaster", w, uc - .11, sp + hw - .03, .22, .3, .02, .08, TRIM)


def _lion(m, w, uc, off, r):
    """Bronze lion crouching on a granite pedestal, on the wall at offset `off` outwards."""
    wl = w.sub(0, w.L, n=off)
    pz = 2.05                                     # pedestal height above zg
    m.block("concrete", wl, uc - 1.15, -0.2, 2.3, pz + .2, -.95, 1.30, GRAN)
    m.block("concrete", wl, uc - 1.3, pz - .12, 2.6, .22, -1.05, 1.40, GRAN_D)
    z = pz + .10
    b = 1.0                                       # bronze body scale
    m.block("metal_dark", wl, uc - .95 * b, z + .38 * b, 1.9 * b, .62 * b, -.42 * b, .42 * b, DARK)          # body
    m.block("metal_dark", wl, uc - .95 * b, z, .30 * b, .42 * b, -.34 * b, .34 * b, DARK)                    # hind leg
    m.block("metal_dark", wl, uc - .62 * b, z, .28 * b, .40 * b, -.30 * b, .30 * b, DARK)
    m.block("metal_dark", wl, uc + .52 * b, z, .26 * b, .44 * b, -.32 * b, .32 * b, DARK)                    # fore leg
    m.block("metal_dark", wl, uc + .78 * b, z, .26 * b, .44 * b, -.28 * b, .28 * b, DARK)
    m.block("metal_dark", wl, uc + .62 * b, z + .78 * b, .62 * b, .62 * b, -.40 * b, .40 * b, DARK)          # chest
    m.block("metal_dark", wl, uc + .78 * b, z + 1.28 * b, .52 * b, .42 * b, -.30 * b, .30 * b, _tint(DARK, .9))   # head
    m.block("metal_dark", wl, uc + .62 * b, z + 1.05 * b, .30 * b, .55 * b, -.36 * b, .36 * b, _tint(DARK, .8))   # mane
    m.block("metal_dark", wl, uc - 1.12 * b, z + .62 * b, .22 * b, .5 * b, -.12 * b, .12 * b, DARK)          # tail
    return


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    gv = zg - z0
    holes = b.get("holes") or []
    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    ents = [(e["edge"], e["at"]) for e in b.get("entrances") or []]
    wc = P.get("wall_color") or CREAM
    cc = P.get("roof_color") or COPPER

    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=ROOF)
        for zlv, prof, col in ((zg + 16.35, [(-.3, 0), (-.3, .9), (0, .9)], TRIM),
                               (zg + 21.2, [(-.34, 0), (-.34, .8), (0, .8)], TRIM),
                               (zg + 23.2, [(-.1, 0), (-.1, .8), (0, .8)], cc)):
            m.sweep("flat", prof, ring, zlv, closed=True, color=col)
        return

    # ------------------------------------------------------------ horizontal bands (closed ring)
    if lod >= 1:
        for zlv, prof, col in ((zg + 5.5, [(-.14, 0), (-.14, .35), (0, .38)], _tint(TRIM, 1.02)),
                               (zg + 13.9, [(-.22, 0), (-.22, 2.45), (0, 2.50)], wc),
                               (zg + 16.85, [(-.28, 0), (-.28, .40), (0, .43)], TRIM),
                               (zg + 21.2, [(-.34, 0), (-.34, .80), (0, .83)], TRIM),
                               (zg + 23.2, [(-.10, 0), (-.10, .80), (0, .83)], cc)):
            m.sweep("plaster", prof, ring, zlv, closed=True, color=col)
        if lod == 1:
            for i in range(len(ring)):
                m.wall("flat", ws[i][1], color=wc)
            for i, w in enumerate(ws):
                m.panel("concrete", w[1], 0, 0, w[1].L, gv + .95, .03, GRAN)
            _lod1_details(m, ws, ring, gv, r, cc)
            return

    # ------------------------------------------------------------ outer walls
    for i in range(len(ring)):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("plaster", w, color=wc)
            m.panel("concrete", w, 0, 0, w.L, gv + .95, .03, GRAN)
            continue
        rec = E.get(i)
        road = rec and rec.get("road")
        mon = i in (4, 19)
        op = []
        vg = gv
        if lod == 0:
            if mon:
                nb = 13 if i == 4 else 7
                s = w.L / nb
                for k in range(nb):
                    uc = (k + .5) * s
                    if any(ei == i and abs(at - uc) < 1.2 for ei, at in ents):
                        op.append(Opening(uc - 1.35, vg, 2.7, 3.95, .16))
                    else:
                        op.append(Opening(uc - 1.05, vg, 2.1, 3.75, .16))
                for f, (v0, hgt, wd) in enumerate(((gv + 5.95, 2.75, 1.7), (gv + 9.55, 2.2, 1.7))):
                    for k in range(nb):
                        uc = (k + .5) * s
                        op.append(Opening(uc - wd / 2, v0, wd, hgt, .16))
                if mon:
                    for k in range(nb):
                        op.append(Opening((k + .5) * s - .68, gv + 18.2, 1.35, 1.95, .16))
            else:
                s = w.L / max(1, round(w.L / 3.4))
                for f, (v0, hgt) in enumerate(((gv + 1.5, 2.1), (gv + 6.0, 2.4), (gv + 9.6, 2.1))):
                    for k in range(round(w.L / s)):
                        uc = (k + .5) * s
                        if uc < 1.4 or uc > w.L - 1.4:
                            continue
                        if any(ei == i and abs(at - uc) < 1.5 for ei, at in ents) and f == 0:
                            op.append(Opening(uc - .95, vg, 1.9, 2.7, .16))
                            continue
                        op.append(Opening(uc - .8, v0, 1.6, hgt, .16))
            cut = m.wall("plaster", w, op, wc)
        else:
            cut = m.wall("plaster", w, [], wc)
        m.panel("concrete", w, 0, 0, w.L, gv + (.95 if not mon else (1.25 if i == 19 else .95)), .03, GRAN)
        if lod == 0:
            if mon:
                nb = 13 if i == 4 else 7
                s = w.L / nb
                for k in range(nb):
                    uc = (k + .5) * s
                    isent = any(ei == i and abs(at - uc) < 1.2 for ei, at in ents)
                    _arch_open(m, w, uc, vg, 2.7 if isent else 2.1, vg + 2.7, 3.75, grille=not isent, door=isent, r=r)
                for f, (v0, hgt) in enumerate(((gv + 5.95, 2.75), (gv + 9.55, 2.2))):
                    for k in range(nb):
                        _win(m, w, (k + .5) * s - .85, v0, 1.7, hgt, r)
                if mon:
                    for k in range(nb):
                        uc = (k + .5) * s
                        _attic_win(m, w, uc, gv + 18.2, 1.35, 1.95, r)
                        m.block("metal_dark", w, uc - .05, gv + 20.25, .10, .38, .02, .12, IRON)   # lamp finial
                for k in range(nb + 1):                              # giant half-columns
                    u = k * s
                    if u < .6 or u > w.L - .6:
                        continue
                    m.block("plaster", w, u - .62, gv + 5.5, 1.24, .68, 0, .26, TRIM)
                    _half_col(m, "plaster", w, u, gv + 6.18, gv + 13.05, .58, _tint(wc, 1.07))
                    m.block("plaster", w, u - .52, gv + 13.05, 1.04, .50, 0, .34, _tint(wc, 1.05))
                    m.block("plaster", w, u - .64, gv + 13.55, 1.28, .35, 0, .40, TRIM)
                    for du in (-.46, .46):
                        m.block("plaster", w, u + du - .12, gv + 12.98, .24, .34, .12, .38, _tint(wc, .96))
            else:
                for o in cut:
                    f = 0 if o.v < gv + 5 else (1 if o.v < gv + 9 else 2)
                    if o.v < gv + 1 and o.h > 2.5:
                        m.panel("wood", w, o.u + .05, gv + .02, o.w - .1, o.h - .06, -.05, WOOD)
                        m.block("concrete", w, o.u - .12, o.v + o.h, o.w + .24, .12, 0, .10, STONE)
                    else:
                        _win(m, w, o.u, o.v, o.w, o.h, r)
                        if f == 0:                                   # barred ground windows
                            for k in range(3):
                                m.panel("metal_dark", w, o.u + .25 + k * (o.w - .5) / 2, o.v + .1, .05, o.h - .2, -.06, IRON)
        elif lod == 1:
            for o in op:
                m.panel("glass", w, o.u + .05, o.v + .05, o.w - .1, o.h - .1, .02, GLASS)

    # ------------------------------------------------------------ courtyard walls
    for w in ws[len(ring):]:
        m.wall("plaster", w[1], color=_tint(wc, .92))
        m.panel("concrete", w[1], 0, 0, w[1].L, gv + .95, .03, GRAN)

    if lod == 0:
        _monument_extras(m, ws, ring, gv, zg, r, ents)
        _dentils(m, ws, ring, gv, r)
    # ------------------------------------------------------------ roof
    m.polygon("roof_bitumen", ring, z1 - .55, holes, ROOF)
    if lod == 0:
        for x, y, h in ((2560., 1990., 1.1), (2600., 2010., .9), (2545., 2030., 1.3)):
            m.tube("metal", [(x, y, z1 - .55), (x, y, z1 - .55 + h)], .16, 7, "#8d9094")
            m.box("metal", (x, y, z1 - .55 + h + .05), (.4, .4, .1), 0., "#7c7f83")


def _dentils(m, ws, ring, gv, r):
    for i in range(len(ring)):
        w = ws[i][1]
        if w.L < 2:
            continue
        n = int(w.L / 1.0)
        for k in range(n):
            u = (k + .5) * w.L / n
            m.block("plaster", w, u - .17, gv + 16.35, .34, .58, 0, .32, _tint(TRIM, 1.0))


def _monument_extras(m, ws, ring, gv, zg, r, ents):
    w4 = ws[4][1]
    # inscription frieze on edge 4: wide-spaced letters, centred, with a dot at each end
    s = "СЪДЕБНА ПАЛАТА"
    pitch = 6.0
    span = (len(s) - 1) * pitch
    u0 = (w4.L - span) / 2
    draw_text(m, w4, "plastic", DARK, s, u0, gv + 14.35, 1.7, n=.26, pitch=pitch)
    for du in (-4.2, span + 4.2):
        m.block("plastic", w4, u0 + du - .22, gv + 14.95, .44, .44, .20, .28, DARK)
    # lions + pedestals on edge 4, near the ends of the facade
    _lion(m, w4, .085 * w4.L, 1.05, r)
    _lion(m, w4, .915 * w4.L, 1.05, r)
    # iron fence along edges 4 and 19
    for i in (4, 19):
        w = ws[i][1]
        wl = w.sub(0, w.L, n=1.75)
        gaps = [(at - 1.9, at + 1.9) for ei, at in ents if ei == i]
        n = int(w.L / 1.45)
        for k in range(n + 1):
            u = k * w.L / n
            if any(a - .3 < u < b + .3 for a, b in gaps):
                continue
            if any(abs(u - lu) < 1.8 for lu in (.085 * w.L, .915 * w.L)) and i == 4:
                continue
            m.block("metal_dark", wl, u - .035, gv - .2, .07, 1.30, -.035, .035, IRON)
        for za, hh in ((.12, .07), (.95, .06)):
            m.sweep("metal_dark", [(-.03, 0), (-.03, hh), (.03, hh), (.03, 0)], [wl.p[:2], wl.q[:2]], zg + za, color=IRON)
        piers = [0.0] + [g[0] for g in gaps] + [g[1] for g in gaps] + [w.L]
        for u in sorted(set(piers)):
            if .2 < u < w.L - .2 or u in (0.0, w.L):
                m.block("concrete", wl, u - .19, gv - .2, .38, 1.45, -.19, .19, GRAN)
    # landing + steps in front of the central bays of edge 4
    uc = w4.L / 2
    m.block("concrete", w4, uc - 15, gv - .12, 30, .17, 0, 2.3, _tint(STONE, 1.02))
    m.block("concrete", w4, uc - 15.4, gv - .24, 30.8, .14, 2.3, 2.75, _tint(STONE, .96))


def _lod1_details(m, ws, ring, gv, r, cc):
    w4 = ws[4][1]
    draw_text(m, w4, "plastic", DARK, "СЪДЕБНА ПАЛАТА", 0, gv + 14.75, 1.45, n=.06,
              pitch=(w4.L - 12.0) / 13.0)
    for i in (4, 19):
        w = ws[i][1]
        nb = 13 if i == 4 else 7
        s = w.L / nb
        for k in range(nb):
            m.panel("glass", w, (k + .5) * s - .85, gv + 5.95, 1.7, 2.75, .02, GLASS)
            m.panel("glass", w, (k + .5) * s - .85, gv + 9.55, 1.7, 2.2, .02, GLASS)
            m.panel("metal_dark", w, (k + .5) * s - 1.05, gv + .1, 2.1, 3.6, .02, _tint(DARK, .5))
        for k in range(nb + 1):
            u = k * s
            if u < .6 or u > w.L - .6:
                continue
            _half_col(m, "plaster", w, u, gv + 6.12, gv + 13.1, .52, _tint(CREAM, 1.03))
            m.block("plaster", w, u - .60, gv + 13.55, 1.2, .35, 0, .36, TRIM)
    _lion_box(m, ws[4][1], 20.0)
    _lion_box(m, ws[4][1], ws[4][1].L - 20.0)


def _lion_box(m, w, uc):
    m.block("concrete", w, uc - 1.3, 0, 2.6, 2.05, 1.05, 0, GRAN)
    m.block("metal_dark", w, uc - .95, 2.15, 1.9, 1.05, 1.05, 0, DARK)