"""National Museum of Earth and Man (Национален музей „Земята и хората", bul. Cherni vrah 4).
A two-storey 1930s exhibition hall: pale ice-green plaster with white trim, a symmetrical
front (edge 4) with a curved baroque gable, clock oculus and dentil cap over the central
entrance bay, arched ground-floor windows and tall upper windows on the two 93 m side
facades, white pilasters between the bays, a dark eaves band over a white cornice, and a
granite forecourt with a wide stepped terrace, thuja hedges, candelabra lamps and the
meteorite-in-steel-ring sculpture near the south-east corner of the front."""

import math
import numpy as np
from ks import Wall, Opening, rng
from arch.utility import _ccw, walls, _tint

PLAST = "#c3d1cb"          # pale ice-green plaster, sun faded
TRIM = "#eef0e9"           # white trim: pilasters, frames, cornices
DARK = "#49544f"           # dark eaves band, roof fascia
GRAN = "#a39a8c"           # granite: plinth, terrace, steps
GRAN_D = "#8f8779"
GLASS = "#5c7a72"          # greenish reflective glass
GREEN = "#44543c"          # thuja hedge, muted
STEEL = "#6d7276"
STONE_DK = "#3a3a3c"       # meteorite


def _qo(m, mat, a, b, c, d, color, out):
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *(((a, d, c, b)) if float(np.dot(n, out)) < 0 else (a, b, c, d)), color)


def _arc_band(m, mat, w, uc, vc, r0, r1, a0, a1, n, color, seg=8, out=None):
    out = out if out is not None else np.array([w.n[0], w.n[1], 0.0])
    for k in range(seg):
        t0, t1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg
        _qo(m, mat, w.at(uc + r0 * math.cos(t0), vc + r0 * math.sin(t0), n),
            w.at(uc + r1 * math.cos(t0), vc + r1 * math.sin(t0), n),
            w.at(uc + r1 * math.cos(t1), vc + r1 * math.sin(t1), n),
            w.at(uc + r0 * math.cos(t1), vc + r0 * math.sin(t1), n), color, out)


def _upwin(m, w, u, v, wd, h, r, frame=TRIM, big=False):
    """Upper-storey window: recessed green glass, white frame, mullion + transom, sill."""
    g = _tint(GLASS, r.uniform(.82, 1.3))
    m.panel("glass", w, u + .04, v + .04, wd - .08, h - .08, -.08, g)
    m.block("pvc", w, u - .07, v - .04, .07, h + .1, .01, .10, frame)
    m.block("pvc", w, u + wd, v - .04, .07, h + .1, .01, .10, frame)
    m.block("pvc", w, u - .07, v + h, wd + .14, .09, .01, .10, frame)
    m.block("concrete", w, u - .14, v - .10, wd + .28, .10, .01, .16, _tint(GRAN, 1.06))
    m.panel("pvc", w, u + wd / 2 - .03, v, .06, h, -.01, frame)
    m.panel("pvc", w, u, v + h * .62, wd, .05, -.01, frame)
    if big:
        m.panel("pvc", w, u + wd * .25 - .02, v, .04, h, -.01, frame)
        m.panel("pvc", w, u + wd * .75 - .02, v, .04, h, -.01, frame)


def _archfill(m, w, uc, vs, hw, top, n, color):
    """Spandrel patches: wall-coloured quads filling the rectangle corners outside the arc."""
    for k in range(6):
        t0, t1 = math.pi * k / 6, math.pi * (k + 1) / 6
        a = (uc + hw * math.cos(t0), vs + hw * math.sin(t0))
        b = (uc + hw * math.cos(t1), vs + hw * math.sin(t1))
        m.quad("plaster", w.at(a[0], top, n), w.at(a[0], a[1], n), w.at(b[0], b[1], n), w.at(b[0], top, n), color)


def _archwin(m, w, u, v, wd, h, r):
    """Ground-floor window with round arch top: the cut is the full rectangle, the arch is
    drawn over the recessed glass with an archivolt band and spandrel fill."""
    hw = wd / 2
    uc = u + hw
    vs = v + h - hw                         # springing line
    g = _tint(GLASS, r.uniform(.85, 1.2))
    m.panel("glass", w, u + .05, v + .05, wd - .1, h - .1, -.10, g)
    m.block("pvc", w, u - .07, v - .04, .07, h + .06, .01, .09, TRIM)
    m.block("pvc", w, u + wd, v - .04, .07, h + .06, .01, .09, TRIM)
    m.block("concrete", w, u - .14, v - .09, wd + .28, .09, .01, .15, _tint(GRAN, 1.06))
    _archfill(m, w, uc, vs, hw, v + h, .01, PLAST)
    _arc_band(m, "pvc", w, uc, vs, hw - .02, hw + .16, 0, math.pi, .02, TRIM, 8)
    m.panel("pvc", w, uc - .03, v, .06, h - hw * .5, -.02, TRIM)
    for k in range(1, 4):
        a = math.pi * k / 4
        m.panel("pvc", w, uc - .025 + hw * .55 * math.cos(a), vs + hw * .55 * math.sin(a) - .25,
                .05, .55, -.02, TRIM)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    gv = zg - z0                                    # wall ground line above z0
    ve = z1 - z0                                    # eaves above z0
    ws = walls(ring, b.get("holes") or [], z0, z1)
    R = len(ring)
    FRONT = (1, 2, 4, 6)                            # north-east facing edges
    LONG = (0, 7)
    w4 = ws[4][1]
    uc = 6.49                                       # entrance axis on edge 4

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=PLAST, top_mat="flat", top_color=DARK)
        m.box("flat", w4.at(uc, ve + 1.68, .1), (9.6, .6, 3.36), w4.angle, PLAST)
        return

    # ------------------------------------------------------------ walls
    for i in range(R):
        e, w = ws[i]
        if w.L < .9:
            m.wall("plaster", w, color=PLAST)
            continue
        front = i in FRONT
        long = i in LONG
        ops = []                                    # (u, v, wd, h) per lod
        if long:
            n = 15
            s = w.L / n
            for k in range(n):
                u = (k + .5) * s
                if i == 7 and abs(u - 84.43) < 2.2:
                    ops.append((u - 1.1, gv + .05, 2.2, 2.95))
                else:
                    ops.append((u - 1.0, gv + .35, 2.0, 2.6))
                    ops.append((u - .85, gv + 3.34, 1.7, 1.85))
        elif front:
            if i == 4:
                ops.append((uc - 1.35, gv + .02, 2.7, 3.3))
                for du, wd in ((-3.55, 1.9), (3.55, 1.9), (-6.55, 1.3), (6.55, 1.3)):
                    ops.append((uc + du - wd / 2, gv + .35, wd, 2.5))
                    ops.append((uc + du - wd / 2, gv + 3.34, wd, 1.85))
            else:
                nb = max(1, round(w.L / 4.2))
                for k in range(nb):
                    u = (k + .5) * w.L / nb
                    ops.append((u - .8, gv + .35, 1.6, 2.4))
                    ops.append((u - .7, gv + 3.34, 1.4, 1.85))
        elif w.L > 3:
            n = max(1, round(w.L / 5.5))
            for k in range(n):
                u = (k + .5) * w.L / n
                ops.append((u - .6, gv + 3.5, 1.2, 1.5))
        if lod == 0:
            cut = m.wall("plaster", w, [Opening(*o, .16) for o in ops], PLAST)
        else:
            cut = m.wall("plaster", w, [Opening(*o, .1) for o in ops], PLAST)
        m.panel("concrete", w, 0, 0, w.L, gv + .3, .04, GRAN)                    # plinth
        if lod == 0:
            if long:
                s = w.L / 15
                for k in range(15):
                    u = (k + .5) * s
                    if i == 7 and abs(u - 84.43) < 2.2:
                        m.panel("glass", w, u - 1.0, gv + .15, 2.0, 2.7, -.06, GLASS)
                        m.block("pvc", w, u - 1.15, gv + .05, 2.3, 3.0, .01, .08, TRIM)
                        continue
                    _archwin(m, w, u - 1.0, gv + .35, 2.0, 2.6, r)
                    _upwin(m, w, u - .85, gv + 3.34, 1.7, 1.85, r)
                for k in range(16):                                               # pilasters
                    u = k * s
                    if u < .8 or u > w.L - .8:
                        continue
                    m.block("plaster", w, u - .21, gv + .3, .42, ve - gv - .8, 0, .11, _tint(TRIM, .99))
            elif front:
                if i == 4:
                    _portal(m, w, uc, gv, ve, r)
                    for du, wd in ((-3.55, 1.9), (3.55, 1.9), (-6.55, 1.3), (6.55, 1.3)):
                        _upwin(m, w, uc + du - wd / 2, gv + 3.34, wd, 1.85, r, big=wd > 1.5)
                        _archwin(m, w, uc + du - wd / 2, gv + .35, wd, 2.5, r)
                else:
                    nb = max(1, round(w.L / 4.2))
                    for k in range(nb):
                        u = (k + .5) * w.L / nb
                        _upwin(m, w, u - .7, gv + 3.34, 1.4, 1.85, r)
                        _archwin(m, w, u - .8, gv + .35, 1.6, 2.4, r)
            else:
                for o in cut:
                    m.panel("glass", w, o.u + .04, o.v + .04, o.w - .08, o.h - .08, -.06, _tint(GLASS, .9))
                    m.block("pvc", w, o.u - .05, o.v - .04, o.w + .1, .07, .01, .08, TRIM)
                    m.block("pvc", w, o.u - .05, o.v + o.h - .03, o.w + .1, .07, .01, .08, TRIM)
        else:
            for o in ops:
                m.panel("glass", w, o[0] + .05, o[1] + .05, o[2] - .1, o[3] - .1, .02, GLASS)

    # ------------------------------------------------------------ cornice + roof
    m.sweep("plaster", [(-.17, 0), (-.17, .30), (0, .42)], ring, z0 + ve - .78, closed=True, color=_tint(TRIM, .98))
    m.sweep("plaster", [(-.06, 0), (-.06, .16), (0, .16)], ring, z0 + ve - .30, closed=True, color=DARK)
    m.polygon("roof_bitumen", ring, z1 - .10, [], _tint(DARK, .92))

    if lod == 0:
        _gable(m, w4, uc, gv, ve, r)
        _forecourt(m, w4, uc, gv, ve, z0, r)
    else:
        _gable_simple(m, w4, uc, ve)
        _terrace_simple(m, w4, gv)


# ---------------------------------------------------------------- entrance portal
def _portal(m, w, uc, gv, ve, r):
    """Central entrance: segmental-arch portal with glazed doors and a flag."""
    hw = 1.35
    vt = gv + 2.5                                  # door head / springing of the fan
    rise = .8
    R = (hw * hw + rise * rise) / (2 * rise)       # segmental arc through the corners
    vc = vt + rise - R
    a_end = math.atan2(rise, hw)
    m.panel("glass", w, uc - hw + .08, gv + .05, 2 * hw - .16, 2.45, -.14, _tint(GLASS, .75))
    for k in range(4):
        m.panel("pvc", w, uc - hw + .18 + k * .62, gv + .1, .06, 2.4, -.10, "#5a6560")
    m.panel("pvc", w, uc - .04, gv + .1, .08, 2.45, -.10, "#5a6560")
    m.panel("glass", w, uc - hw + .1, vt + .06, 2 * hw - .2, rise - .1, -.12, _tint(GLASS, 1.2))
    # spandrels between the shallow arc and the rectangular head
    for k in range(8):
        t0, t1 = a_end + (math.pi - 2 * a_end) * k / 8, a_end + (math.pi - 2 * a_end) * (k + 1) / 8
        p0 = (uc + R * math.cos(t0), vc + R * math.sin(t0))
        p1 = (uc + R * math.cos(t1), vc + R * math.sin(t1))
        m.quad("plaster", w.at(p0[0], p0[1], .03), w.at(p1[0], p1[1], .03),
               w.at(p1[0], gv + 3.32, .03), w.at(p0[0], gv + 3.32, .03), PLAST)
    _arc_band(m, "plaster", w, uc, vc, R - .10, R + .22, a_end, math.pi - a_end, .05, TRIM, 10)
    m.block("plaster", w, uc - hw - .34, gv, .34, vt - gv, 0, .30, TRIM)          # jambs
    m.block("plaster", w, uc + hw, gv, .34, vt - gv, 0, .30, TRIM)
    m.block("plaster", w, uc - .26, vc + R - .16, .52, .40, .02, .34, TRIM)       # keystone
    for du in (-2.75, 2.75):                                                      # bay pilasters
        m.block("plaster", w, uc + du - .26, gv, .52, ve + 1.5 - gv, 0, .28, TRIM)
    for du in (-4.72, 4.72):                                                      # gable-springing piers
        m.block("plaster", w, uc + du - .28, gv, .56, ve - gv, 0, .30, _tint(TRIM, .99))
    # Bulgarian flag hanging inside the portal
    for cc, h0, h1 in (("#e8e6df", 2.05, 2.45), ("#3f7d5a", 1.65, 2.05), ("#a63b2c", 1.25, 1.65)):
        m.quad("fabric", w.at(uc - .34, h0, -.06), w.at(uc + .34, h0, -.06),
               w.at(uc + .34, h1, -.06), w.at(uc - .34, h1, -.06), cc)


# ---------------------------------------------------------------- gable
_GABLE_R = [(4.80, 0), (4.80, .38), (4.66, .56), (4.44, .50), (4.28, .62),
            (4.10, .92), (3.62, 1.24), (3.05, 1.46), (2.66, 1.58), (2.58, 1.96),
            (2.34, 2.00), (1.24, 2.76), (.42, 3.28), (0, 3.36)]
_GABLE = _GABLE_R + [(-du, v) for du, v in reversed(_GABLE_R[:-1])]
# _GABLE runs bottom-right -> apex -> bottom-left: counter-clockwise seen from outside


def _gable(m, w, uc, gv, ve, r):
    n_f, n_b = .30, .02
    T = np.array([(w.q[0] - w.p[0]), (w.q[1] - w.p[1]), 0.0]); T /= np.linalg.norm(T)
    Z = np.array([0.0, 0.0, 1.0])
    N = np.array([w.n[0], w.n[1], 0.0])
    pts = [(uc + du, ve + v) for du, v in _GABLE]
    c = w.at(uc, ve + .5, n_f)
    fp = [w.at(du, v, n_f) for du, v in pts]
    for k in range(len(pts) - 1):
        m.tri("plaster", [c, fp[k], fp[k + 1]], None, PLAST)
    cb = w.at(uc, ve + .5, n_b)
    bp = [w.at(du, v, n_b) for du, v in pts]
    for k in range(len(pts) - 1):
        m.tri("plaster", [cb, bp[k + 1], bp[k]], None, _tint(PLAST, .93))
    for k in range(len(pts) - 1):                                        # edge returns
        (du0, v0), (du1, v1) = pts[k], pts[k + 1]
        dx, dy = du1 - du0, v1 - v0
        d = math.hypot(dx, dy) or 1
        out = (T * dy + Z * -dx) / d
        _qo(m, "plaster", w.at(du0, v0, n_f), w.at(du1, v1, n_f), w.at(du1, v1, n_b), w.at(du0, v0, n_b), _tint(PLAST, .97), out)
        ix, iy = -dy / d * .20, dx / d * .20                              # trim band, inwards
        _qo(m, "plaster", w.at(du0, v0, n_f + .015), w.at(du1, v1, n_f + .015),
            w.at(du1 + ix, v1 + iy, n_f + .015), w.at(du0 + ix, v0 + iy, n_f + .015), TRIM, N)
    m.block("plaster", w, uc - 4.80, ve - .12, 9.60, .14, n_b, n_f + .01, TRIM)   # gable base band
    _clock(m, w, uc, ve + 1.12, .55, n_f + .02)
    m.block("plaster", w, uc - 2.50, ve + 1.96, 5.00, .13, n_f, n_f + .16, TRIM)  # pediment cornice
    for k in range(12):                                                           # dentil course
        m.block("plaster", w, uc - 2.24 + k * .39, ve + 1.82, .20, .14, n_f, n_f + .09, TRIM)
    _clock(m, w, uc, ve + 2.42, .20, n_f + .02)                                   # pediment medallion


def _gable_simple(m, w, uc, ve):
    c = w.at(uc, ve + .5, .16)
    pts = [w.at(uc + du, ve + v, .16) for du, v in _GABLE]
    for k in range(len(pts) - 1):
        m.tri("flat", [c, pts[k], pts[k + 1]], None, PLAST)


def _clock(m, w, uc, v, rad, n):
    _arc_band(m, "pvc", w, uc, v, rad - .09, rad + .05, 0, 2 * math.pi, n, TRIM, 14)
    m.panel("pvc", w, uc - rad + .12, v - rad + .12, 2 * rad - .24, 2 * rad - .24, n - .02, "#e9e7dc")
    for a, ln in ((math.radians(105), rad * .55), (math.radians(15), rad * .8)):
        m.quad("metal_dark", w.at(uc - .025, v, n + .01), w.at(uc + .025, v, n + .01),
               w.at(uc + ln * math.cos(a) + .025, v + ln * math.sin(a), n + .01),
               w.at(uc + ln * math.cos(a) - .025, v + ln * math.sin(a), n + .01), "#2e3230")


# ---------------------------------------------------------------- forecourt
def _forecourt(m, w, uc, gv, ve, z0, r):
    """Granite terrace with step tiers, hedges, candelabra lamps, meteorite sculpture."""
    u0, u1 = -4.5, w.L + 4.5
    wt = w.sub(u0, u1)
    top = gv + .02
    L = u1 - u0
    m.block("concrete", wt, 0, top - .35, L, .35, 0, 2.0, _tint(GRAN, 1.04))     # terrace
    for k in range(7):                                                           # broad shallow steps
        tk = top - .15 * (k + 1)
        m.block("concrete", wt, 0, .3, L, tk - .3,
                2.0 + k * .5, 2.0 + (k + 1) * .5, _tint(GRAN, 1.0 if k % 2 else .95))
    for a, bb in ((u0 + .6, uc - 2.3), (uc + 2.3, u1 - .6)):                     # hedges
        Lh = bb - a
        nb = max(1, round(Lh / 5.0))
        for k in range(nb):
            uu = a + (k + .5) * Lh / nb
            hw = Lh / nb * .92
            m.block("plaster", wt, uu - hw / 2, top, hw, 1.5, 1.15, 1.95, _tint(GREEN, r.uniform(.85, 1.15)))
            m.block("plaster", wt, uu - hw / 2 + .12, top + 1.5, hw - .24, .32, 1.27, 1.83, _tint(GREEN, .8))
    for du in (-3.6, 3.6):
        _lamp(m, wt, uc + du, top, 2.1, z0)
    _meteorite(m, wt, u0 + 2.4, top, 3.2, z0, r)


def _terrace_simple(m, w, gv):
    u0, u1 = -4.5, w.L + 4.5
    wt = w.sub(u0, u1)
    top = gv + .02
    m.block("concrete", wt, 0, top - .35, u1 - u0, .35, 0, 2.0, _tint(GRAN, 1.02))
    for k in range(7):
        tk = top - .15 * (k + 1)
        m.block("concrete", wt, 0, .3, u1 - u0, tk - .3,
                2.0 + k * .5, 2.0 + (k + 1) * .5, _tint(GRAN, .97))


def _lamp(m, w, u, v, n, z0):
    wl = w.sub(u - .4, u + .4, n=n)
    p = wl.at(0, 0)
    m.tube("metal_dark", [(p[0], p[1], z0 + v), (p[0], p[1], z0 + v + 3.0)], .06, 6, "#3f4340")
    m.block("metal_dark", wl, -.34, v + 2.45, .68, .10, -.05, .05, "#3f4340")
    m.block("metal_dark", wl, -.05, v + 2.45, .10, .10, -.34, .34, "#3f4340")
    for du, dn in ((-.30, -.30), (.30, -.30), (-.30, .30), (.30, .30), (0, 0)):
        q = wl.at(du, 0, dn)
        m.box("lamp", (q[0], q[1], z0 + v + 2.62), (.15, .15, .20), 0, "#e8e2c8")
    m.revolve("metal_dark", [(0, 0), (.09, .04), (.12, .16), (.05, .28), (0, .32)], (p[0], p[1], z0 + v + 3.0), 8, "#3f4340")


def _meteorite(m, w, u, v, n, z0, r):
    wl = w.sub(u - 1.7, u + 1.7, n=n)
    m.block("concrete", wl, -.55, v, 1.1, .5, -.55, .55, GRAN)
    m.block("concrete", wl, -.68, v + .5, 1.36, .12, -.68, .68, GRAN_D)
    c = wl.at(0, 0)
    cx, cy, zc = c[0], c[1], z0 + v + .62 + 1.18
    # steel ring: vertical loop tilted 25 deg off the facade normal
    nr = math.atan2(w.n[1], w.n[0]) + .45
    ex, ey = math.cos(nr), math.sin(nr)                       # ring plane normal (horizontal)
    tx, ty = -ey, ex                                          # in-plane horizontal
    pts = []
    for k in range(17):
        t = 2 * math.pi * k / 16
        pts.append((cx + tx * 1.14 * math.cos(t), cy + ty * 1.14 * math.cos(t), zc + 1.14 * math.sin(t)))
    m.tube("metal", pts, .11, 6, STEEL)
    m.box("metal_dark", (cx, cy, zc), (.95, .75, .85), 30, STONE_DK)
    m.box("metal_dark", (cx + .16, cy - .08, zc + .32), (.55, .5, .55), -20, _tint(STONE_DK, 1.3))
    m.box("metal_dark", (cx - .2, cy + .1, zc - .28), (.5, .45, .5), 60, _tint(STONE_DK, .85))