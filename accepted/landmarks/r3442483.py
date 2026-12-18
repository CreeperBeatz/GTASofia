"""Национално събрание (1 бул. "Цар Освободител") - the Stalinist former Party
House "Largo" (1946-1957). A 122 x 94 m ring block with a courtyard, 25.4 m to
the cornice: a dark granite podium (~8.4 m) with rustication joints and three
arched portals on the west facade, then cream stone with four storeys of tall
rectangular windows, pilaster strips and deep cornices. On the west facade a
portico of 8 tall columns carries an entablature with the dark bronze letters
"НАРОДНО СЪБРАНИЕ". Behind it the stepped tower rises: two square prisms with
corner obelisks, a colonnetted drum, a low cupola and the thin dark spire with
the Bulgarian flag, ~50 m above the street.

Wall-local v is measured from the wall's own z0; absolute z = w.z0 + v.
Params: wall_color, accent (letters), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng
from arch.utility import _ccw, _tint, walls

MIX = "#cfc8b6"           # lod1/2 blended cream stone
CREAM = "#d6cfbd"         # sun-faded cream limestone
CREAM_D = "#bfb7a2"       # shaded stone / reveals
GRAN = "#767268"          # grey granite podium
GRAN_D = "#5f5b53"        # granite joints / recesses
TRIM = "#e0d9c6"          # cornices, sills, frames
GLASS = "#3a4148"         # dark grey glass
DOOR = "#3d3126"          # dark bronze-brown doors
ZINC = "#7e8386"          # flat roof
DARK = "#41483f"          # spire and cupola, dark green-grey bronze
LETTER = "#4a4234"        # dark bronze letters
SIGN = "НАРОДНО СЪБРАНИЕ"

TC = (2959.55, 2209.55)                       # tower axis (plan)
RA = [(2952.7, 2221.7), (2948.5, 2201.0), (2966.3, 2197.4), (2970.5, 2218.2)]
RB = [(2954.9, 2218.5), (2951.8, 2202.9), (2964.0, 2200.5), (2967.1, 2216.1)]
RD = 4.05                                     # drum radius
PORT = 12                                     # west facade with the portico
DOOR_U = (8.08, 12.71, 17.32)


# ---------------------------------------------------------------- block letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 2.5, 4, 3.5)],
    "Б": [(0, 0, 1, 7), (1, 6, 4.2, 7), (3.2, .8, 4.2, 4.6), (1, 0, 4.2, 1), (1, 0, 2, 4.6)],
    "Д": [(.3, 1.2, 1.3, 7), (3.7, 1.2, 4.7, 7), (.3, 6, 4.7, 7), (0, 0, 5, 1.2)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Ъ": [(0, 0, 1, 7), (0, 0, 1.7, .9),
          (1, 5.6, 4.4, 6.5), (3.4, 1.4, 4.4, 6.5), (1, .5, 4.4, 1.4), (1, .5, 2, 5.6)],
}
ADV = 6.2


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h, adv=ADV):
    return sum(3.2 if c == " " else adv for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12, adv=ADV):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                           w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.2 if ch == " " else adv)
    return x - u


# ---------------------------------------------------------------- detail kits
def _win(m, w, u, v, wd, hh, lod, rr=None):
    """Rectangular window: cream surround frame + dark recessed glass."""
    if lod >= 2:
        return
    if lod == 0:
        m.quad("plaster", w.at(u - .16, v - .12, .02), w.at(u + wd + .16, v - .12, .02),
               w.at(u + wd + .16, v + hh + .16, .02), w.at(u - .16, v + hh + .16, .02), TRIM)
        m.panel("glass", w, u, v, wd, hh, .06, _tint(GLASS, .92 + .16 * (rr.random() if rr else .5)))
        m.panel("plastic", w, u + wd / 2 - .03, v, .06, hh, .05, CREAM_D)      # central mullion
        m.block("concrete", w, u - .22, v - .24, wd + .44, .13, 0, .10, TRIM)  # sill
    else:
        m.panel("glass", w, u, v, wd, hh, .02, GLASS)


def _runs(L, cuts):
    """[0, L] split by cut intervals [(c0, c1)] -> [(u0, u1), ...]."""
    segs = [(0.0, L)]
    for (c0, c1) in cuts:
        out = []
        for (a0, a1) in segs:
            if c1 <= a0 or c0 >= a1:
                out.append((a0, a1))
                continue
            if c0 - a0 > .25:
                out.append((a0, c0))
            if a1 - c1 > .25:
                out.append((c1, a1))
        segs = out
    return segs


def _rust(m, w, vp, rr, cuts=()):
    """Large smooth granite ashlar from v=0 to vp; thin shadow joints, faint tone drift."""
    if w.L < 1.2:
        return
    z = 0.0
    while z < vp - .05:
        hgt = min(1.42, vp - z)
        zb = min(z + hgt, vp)
        c = [(u0 - .04, u1 + .04) for (u0, u1, v0, v1) in cuts if v0 < zb and v1 > z]
        for (a0, a1) in _runs(w.L, c):
            m.block("plaster", w, a0, z + .035, a1 - a0, zb - z - .07, 0, .14,
                    _tint(GRAN, rr.uniform(.96, 1.05)))
        z += hgt


def _column(m, x, y, zb, zt, lod):
    """One slender Ionic-ish column: plinth, base, tapered shaft, widened capital."""
    sides = 12 if lod == 0 else 6
    r = .55
    m.box("plaster", (x, y, zb + .14), (1.4, 1.4, .28), 0, _tint(TRIM, .96))
    m.revolve("plaster", [(r * 1.28, zb + .28), (r * 1.28, zb + .42), (r * 1.1, zb + .56),
                        (r * 1.03, zb + .72), (r, zb + .9)], (x, y, 0), sides, TRIM, smooth=False)
    sh = []
    for k in range(4):
        t = k / 3
        sh.append((r * (1 - .14 * t) + (.012 if 0 < k < 3 else 0), zb + .9 + (zt - zb - 1.5) * t))
    m.revolve("plaster", sh, (x, y, 0), sides, _tint(CREAM, .99), smooth=False)
    m.revolve("plaster", [(r * .86, zt - .62), (r * .97, zt - .50), (r * 1.14, zt - .36),
                        (r * 1.3, zt - .26), (r * 1.3, zt)], (x, y, 0), sides, TRIM, smooth=False)
    m.box("plaster", (x, y, zt + .13), (1.72, 1.72, .26), 0, TRIM)


def _obelisk(m, x, y, zb, h, color):
    m.box("plaster", (x, y, zb + .16), (.62, .62, .32), 0, color)
    m.revolve("plaster", [(.24, zb + .32), (.20, zb + h * .72), (.05, zb + h), (.001, zb + h + .06)],
              (x, y, 0), 4, color, smooth=False)


def _face_win(m, cx, cy, nx, ny, u, zb, wd, hh):
    """Window centred on a vertical tower face: frame + recessed glass (abs coords).
    (nx, ny) is the outward normal of the face; u = offset along the face."""
    ax, ay = -ny, nx
    px, py = cx + nx * .02, cy + ny * .02
    q1 = (px + ax * (u - wd / 2), py + ay * (u - wd / 2))
    q2 = (px + ax * (u + wd / 2), py + ay * (u + wd / 2))
    e = .17
    m.quad("plaster", (q1[0] - nx * e, q1[1] - ny * e, zb - .15), (q2[0] - nx * e, q2[1] - ny * e, zb - .15),
           (q2[0] - nx * e, q2[1] - ny * e, zb + hh + .2), (q1[0] - nx * e, q1[1] - ny * e, zb + hh + .2), TRIM)
    m.quad("glass", (q1[0], q1[1], zb), (q2[0], q2[1], zb), (q2[0], q2[1], zb + hh), (q1[0], q1[1], zb + hh),
           _tint(GLASS, .95))


def _face_band(m, ring, z, h, n0, n1, color, skip=()):
    """Horizontal band (cornice etc.) around a polygon ring at absolute z."""
    for j, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if j in skip:
            continue
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        ln = float(np.hypot(*d))
        t = d / ln
        nrm = np.array([t[1], -t[0]])
        w = Wall(tuple(p), tuple(q), z - h - .01, z + .01)
        m.block("plaster", w, 0, h, ln, h, n0, n1, color)


def _flag(m, x, y, z):
    m.tube("metal", [(x, y, z), (x, y, z + 3.4)], .05, 5, "#9a958c")
    d = np.array([.93, .37]) * 1.7
    zt = z + 3.32
    for k, col in enumerate(("#f2efe6", "#3f7d46", "#bf2823")):
        za, zb2 = zt - .46 * (k + 1), zt - .46 * k
        m.quad("fabric", (x, y, za), (x + d[0], y + d[1], za - .08),
               (x + d[0], y + d[1], zb2 - .08), (x, y, zb2), col)


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    G = zg - z0
    H = z1 - z0
    wc = P.get("wall_color") or MIX
    rc = P.get("roof_color") or ZINC
    VP = G + 8.4                       # podium top, wall-local v
    VP_A = zg + 8.4                    # podium top, absolute z
    CT_A = zg + 22.6                   # column top / entablature bottom, absolute
    ws = walls(ring, holes, z0, z1)
    edges = {e["i"]: e for e in (b.get("edges") or [])}

    # ------------------------------------------------------------ lod2: massing
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        m.prism("flat", _ccw(RA), z1 - .5, zg + 31.5, color=wc)
        m.prism("flat", _ccw(RB), zg + 31.5, zg + 34.5, color=wc)
        m.revolve("flat", [(RD, zg + 34.5), (RD, zg + 39.8), (2.4, zg + 40.4)], (*TC, 0), 8, wc, smooth=False)
        m.revolve("flat", [(2.4, zg + 40.4), (1.3, zg + 41.6), (.85, zg + 42.1),
                           (.28, zg + 47.4), (.02, zg + 48.6)], (*TC, 0), 8, wc, smooth=False)
        return

    # ------------------------------------------------------------ main walls
    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("plaster", w, color=_tint(CREAM, .9))
            continue
        main = (i == PORT)
        e = edges.get(i) if i < len(ring) else None
        party = bool(e) and e["party"] > .5
        road = bool(e) and bool(e.get("road"))
        ops = []
        if not party and w.L >= 6:
            if road or main:
                n = max(1, round(w.L / 3.7))
                pitch = w.L / n
                for k in range(n):
                    cu = (k + .5) * pitch
                    ww, whh = 1.6, 2.1
                    for row in range(4):
                        vv = VP + .9 + row * 3.35
                        if vv + whh > H - 2.6:
                            continue
                        ops.append(Opening(cu - ww / 2, vv, ww, whh, .18))
            else:
                n = max(1, round(w.L / 6.0))          # courtyard side: few small windows
                pitch = w.L / n
                for k in range(n):
                    cu = (k + .5) * pitch
                    ops.append(Opening(cu - .6, VP + 1.6, 1.2, 1.7, .18))
        if main:
            for u0 in DOOR_U:
                ops.append(Opening(u0 - 1.3, G, 2.6, 4.0, .18))
        m.wall("plaster", w, ops, _tint(CREAM, .98))
        if lod == 0:
            for j, o in enumerate(ops):
                if o.v < VP - .1:
                    continue                          # portals handled below
                _win(m, w, o.u, o.v, o.w, o.h, 0, rng(b["id"], "win", i, j))
            m.block("plaster", w, 0, VP - .32, w.L, .34, 0, .22, _tint(CREAM_D, .95))   # string course
            m.block("plaster", w, 0, H - 2.35, w.L, .5, 0, .30, TRIM)                   # main cornice
            m.block("plaster", w, 0, H - 1.85, w.L, .45, 0, .42, TRIM)
            m.block("plaster", w, 0, H - 1.0, w.L, 1.0, 0, .10, _tint(CREAM, .97))      # parapet
            if not party:
                cuts = [(u0 - 1.35, u0 + 1.35, G - .05, G + 5.4) for u0 in DOOR_U] if main else ()
                _rust(m, w, VP - .32, rng(b["id"], "pod", i), cuts)
            else:
                m.block("plaster", w, 0, 0, w.L, VP - .32, 0, .16, GRAN)
        else:
            for o in ops:
                m.panel("glass", w, o.u, o.v, o.w, o.h, .02, GLASS)

    # ------------------------------------------------------------ portico (west)
    w12 = ws[PORT][1]
    L12 = w12.L
    CT_loc = CT_A - z0                       # entablature bottom, wall-local v
    pitch = (L12 - 3.4) / 7
    if lod == 0:
        for k in range(8):
            x, y, _ = w12.at(1.7 + k * pitch, 0, 1.75)
            _column(m, x, y, VP_A, CT_A, 0)
        # entablature across the whole facade, standing on the columns
        m.block("plaster", w12, 0, CT_loc, L12, .85, 0, 2.45, _tint(CREAM, 1.0))
        m.block("plaster", w12, 0, CT_loc + .85, L12, 1.15, 0, 2.30, CREAM)
        lw = sign_width(SIGN, .95, ADV * 1.18)
        sign_text(m, w12, (L12 - lw) / 2, CT_loc + .98, .95, SIGN, LETTER, n=2.32, adv=ADV * 1.18)
        m.block("plaster", w12, 0, CT_loc + 2.0, L12, .6, 0, 2.75, TRIM)
        m.block("plaster", w12, 0, CT_loc + 2.6, L12, .38, 0, 2.5, _tint(TRIM, .94))
        # arched portals in the podium
        for j, u0 in enumerate(DOOR_U):
            ar = 1.3
            vs = G + 4.0 - ar                        # springing of the arch head
            for kk in range(9):                      # dark fan over the door
                a0, a1 = math.pi * kk / 9, math.pi * (kk + 1) / 9
                m.tri("glass", [w12.at(u0, vs, .02),
                                w12.at(u0 + ar * math.cos(a0), vs + ar * math.sin(a0), .02),
                                w12.at(u0 + ar * math.cos(a1), vs + ar * math.sin(a1), .02)],
                      None, _tint(GLASS, .8))
            m.panel("door", w12, u0 - 1.2, G + .02, 2.4, 3.1, -.1, DOOR)
            P9 = []
            for kk in range(10):
                a = math.pi * kk / 9
                ca, sa = math.cos(a), math.sin(a)
                P9.append(((u0 + (ar + .02) * ca, vs + (ar + .02) * sa),
                           (u0 + (ar + .48) * ca, vs + (ar + .48) * sa)))
            for kk in range(9):                      # stone arch band
                (i0, o0), (i1, o1) = P9[kk], P9[kk + 1]
                m.quad("plaster", w12.at(*i0, .02), w12.at(*o0, .02), w12.at(*o1, .02), w12.at(*i1, .02),
                       _tint(TRIM, .97))
                m.quad("plaster", w12.at(*o0, .02), w12.at(*o0, .14), w12.at(*o1, .14), w12.at(*o1, .02),
                       _tint(TRIM, .9))
            m.block("plaster", w12, u0 - .13, vs + ar + .36, .26, .36, 0, .16, TRIM)   # keystone
            for s in (-1, 1):                        # lantern lamps flanking the portal
                x, y, _ = w12.at(u0 + s * 1.8, 0, .4)
                m.tube("metal", [(x, y, zg), (x, y, zg + 2.7)], .07, 5, "#3c3a35")
                m.box("glass", (x, y, zg + 2.95), (.34, .34, .5), 0, "#e8dfc0")
                m.box("metal", (x, y, zg + 3.26), (.42, .42, .12), 0, "#3c3a35")
    else:
        for k in range(8):
            x, y, _ = w12.at(1.7 + k * pitch, 0, 1.75)
            m.revolve("flat", [(.62, VP_A), (.55, CT_A)], (x, y, 0), 6, TRIM, smooth=False)
        m.block("flat", w12, 0, CT_loc, L12, 2.98, 0, 2.5, CREAM)

    # ------------------------------------------------------------ the tower
    tz1, tz2 = zg + 31.5, zg + 34.5
    if lod == 0:
        # tier A: prism from just below the roofline up, one storey of windows
        za0 = z1 - .6
        for (e, w) in walls(_ccw(RA), [], za0, tz1):
            m.wall("plaster", w, color=_tint(CREAM, .99))
            m.block("plaster", w, 0, w.L * 0 + (tz1 - za0) - 1.6, w.L, .55, 0, .3, TRIM)
            m.block("plaster", w, 0, (tz1 - za0) - 1.05, w.L, 1.05, 0, .12, _tint(CREAM, .96))
        ca = np.mean(RA, 0)
        for j, (p, q) in enumerate(zip(RA, RA[1:] + RA[:1])):
            p, q = np.array(p, float), np.array(q, float)
            mid = (p + q) / 2
            d = q - p
            ln = float(np.hypot(*d))
            t = d / ln
            nrm = np.array([t[1], -t[0]])
            if nrm[0] * (mid[0] - ca[0]) + nrm[1] * (mid[1] - ca[1]) < 0:
                nrm = -nrm
            cnt = max(2, round(ln / 4.6))
            for k in range(cnt):
                u = (k + .5) * ln / cnt - ln / 2
                if j == 0 and abs(u) < 1.7:
                    continue                      # middle bay carries the relief
                _face_win(m, ca[0], ca[1], nrm[0], nrm[1], u, zg + 26.3, 1.4, 2.6)
            for s in (-1, 1):                        # corner pilasters
                px, py = mid + t * s * (ln / 2 - 1.15)
                m.box("plaster", (px, py, (z1 + tz1) / 2 + .1), (.95, .55, tz1 - z1 + .4),
                      math.degrees(math.atan2(t[1], t[0])), _tint(TRIM, .98))
        # coat-of-arms relief, centre of the front (west) face of tier A
        p0, p1 = np.array(RA[0], float), np.array(RA[1], float)
        fm = (p0 + p1) / 2
        fd = p1 - p0
        ft = fd / float(np.hypot(*fd))
        fn = np.array([ft[1], -ft[0]])
        if fn[0] > 0:
            fn = -fn
        rp = fm + fn * .18
        ang = math.degrees(math.atan2(ft[1], ft[0]))
        m.box("plaster", (rp[0], rp[1], zg + 26.7), (2.1, .62, 2.7), ang, TRIM)
        m.box("plaster", (rp[0], rp[1], zg + 26.2), (3.2, .5, 1.5), ang, _tint(TRIM, .97))
        m.revolve("plaster", [(.001, zg + 26.2), (.55, zg + 26.45), (.55, zg + 26.95), (.001, zg + 27.2)],
                  (rp[0] + fn[0] * .3, rp[1] + fn[1] * .3, 0), 10, _tint(TRIM, .93), smooth=False)
        for p in RA:
            _obelisk(m, p[0], p[1], tz1, 1.5, TRIM)
        # tier B
        for (e, w) in walls(_ccw(RB), [], tz1, tz2):
            m.wall("plaster", w, color=_tint(CREAM, 1.0))
            m.block("plaster", w, 0, (tz2 - tz1) - 1.3, w.L, .5, 0, .28, TRIM)
        cb = np.mean(RB, 0)
        for (p, q) in zip(RB, RB[1:] + RB[:1]):
            p, q = np.array(p, float), np.array(q, float)
            mid = (p + q) / 2
            d = q - p
            ln = float(np.hypot(*d))
            t = d / ln
            nrm = np.array([t[1], -t[0]])
            if nrm[0] * (mid[0] - cb[0]) + nrm[1] * (mid[1] - cb[1]) < 0:
                nrm = -nrm
            cnt = max(2, round(ln / 4.6))
            for k in range(cnt):
                u = (k + .5) * ln / cnt - ln / 2
                _face_win(m, cb[0], cb[1], nrm[0], nrm[1], u, zg + 32.0, 1.2, 1.8)
        for p in RB:
            _obelisk(m, p[0], p[1], tz2 - 1.3, 1.35, TRIM)
        # drum with eight arched recesses
        m.revolve("plaster", [(RD, tz2), (RD, zg + 39.6)], (*TC, 0), 18, _tint(CREAM, .99), smooth=False)
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            nx, ny = math.cos(a), math.sin(a)
            px, py = TC[0] + (RD - .05) * nx, TC[1] + (RD - .05) * ny
            ax, ay = -ny, nx
            zb, hh, rw = zg + 35.2, 3.2, .66
            p1 = (px - ax * rw, py - ay * rw, zb)
            p2 = (px + ax * rw, py + ay * rw, zb)
            m.quad("glass", p1, p2, (p2[0], p2[1], zb + hh), (p1[0], p1[1], zb + hh), _tint(GRAN_D, .85))
            for kk in range(6):
                a0, a1 = math.pi * kk / 6, math.pi * (kk + 1) / 6
                m.tri("glass", [(px - ax * rw * math.cos(a0), py - ay * rw * math.cos(a0), zb + hh + rw * math.sin(a0)),
                                (px - ax * rw * math.cos(a1), py - ay * rw * math.cos(a1), zb + hh + rw * math.sin(a1)),
                                (px, py, zb + hh)], None, _tint(GRAN_D, .85))
        m.revolve("plaster", [(RD, zg + 39.6), (RD + .24, zg + 39.8), (RD + .24, zg + 40.05),
                            (RD - .1, zg + 40.3)], (*TC, 0), 18, TRIM, smooth=False)
        # cupola and spire
        m.revolve("roof_metal", [(RD - .35, zg + 40.3), (RD - .8, zg + 40.8), (RD - 1.8, zg + 41.4),
                                 (1.1, zg + 41.8), (.55, zg + 42.05), (.02, zg + 42.2)],
                  (*TC, 0), 18, DARK, smooth=False)
        m.revolve("metal", [(.85, zg + 42.0), (.58, zg + 43.2), (.34, zg + 45.2),
                            (.16, zg + 47.2), (.06, zg + 48.2), (.02, zg + 48.5)],
                  (*TC, 0), 10, DARK)
        m.revolve("metal", [(.001, zg + 48.2), (.16, zg + 48.4), (.1, zg + 48.8), (.001, zg + 49.0)],
                  (*TC, 0), 8, DARK)
        _flag(m, TC[0], TC[1], zg + 48.7)
    else:
        m.prism("flat", _ccw(RA), z1 - .6, tz1, color=CREAM)
        m.prism("flat", _ccw(RB), tz1, tz2, color=CREAM)
        m.revolve("flat", [(RD, tz2), (RD, zg + 39.9)], (*TC, 0), 8, CREAM, smooth=False)
        m.revolve("flat", [(RD, zg + 39.9), (1.2, zg + 41.5), (.5, zg + 42.0), (.05, zg + 48.4)],
                  (*TC, 0), 8, CREAM, smooth=False)

    # ------------------------------------------------------------ roof
    m.polygon("roof_metal", ring, z1 + .02, holes, rc)