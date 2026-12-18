"""Факултет по математика и информатика, Софийски университет (бул. "Джеймс Баучер" 5).

A 1960s four-storey faculty block: a long mustard-yellow bar (88 x 21 m, the OSM
ring already contains the projecting central risalit on the garden side), a grey
stone ground storey, rows of tall windows with white-grey surrounds, and a dark
slate mansard roof with dormers. The central risalit carries the two lines of
navy block letters ("СОФИЙСКИ УНИВЕРСИТЕТ „СВ. КЛИМЕНТ ОХРИДСКИ" /
"ФАКУЛТЕТ ПО МАТЕМАТИКА И ИНФОРМАТИКА") on a parapet above the eaves, three
strips of tall grid glazing between floors 1-3, a recessed portal with a dark
canopy and steps, three lunette dormers on the mansard above the parapet and
two flag poles with the Bulgarian tricolour.

The five-storey sub-masses listed as parts (w1103632927, r14693012/13, ...) are
not modelled separately: they lie inside the main ring and their 15 m heights
match the ring eaves (14.9 m), so the ring + mansard already encloses them.

Visible parts (metres, from the OSM ring and the photos):
  - eaves zg+14.9, mansard to about zg+19.3, parapet zg+16.65 on the risalit;
  - yellow plaster #d6c98e, grey plinth #b7b4a9 to zg+2.3, surrounds #e3e2da;
  - dark slate mansard #42474d, navy letters #2a3346.

Params: wall_color, accent (plinth), roof_color, sign_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground

WALL = "#d6c98e"      # sun-faded mustard plaster
PLINTH = "#b7b4a9"    # grey stone ground storey
TRIM = "#e3e2da"      # white-grey surrounds
SLATE = "#42474d"     # mansard
SLATE2 = "#4a5056"
GLASS = "#3a434c"
SIGN = "#2a3346"      # navy letters
CANOPY = "#3a3f45"
METAL = "#90969b"
FLAG = ("#f4f4f2", "#2e7d4f", "#d43b3b")   # bg tricolour, top to bottom

BASE_H = 2.3          # top of the plinth storey above zg
MANS1, IN1 = 3.3, 2.0     # mansard steep band: rise, inset
MANS2, IN2 = 1.1, 4.4     # mansard top slope
PAR_H = 1.75          # risalit parapet above the eaves
LEV = 4

# ---- block Cyrillic (flat quads on the parapet)
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3.2, 4.5, 4.2), (1, 0, 5, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "У": [(0, 6.2, 1.1, 7), [(0, 6.2), (1.1, 7), (4.6, 1.6), (3.5, 1.6)], (3.9, 0, 4.9, 7)],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)],
          (1.4, 6.5, 2.2, 7), (2.8, 6.5, 3.6, 7)],
    "Ф": [(2.1, 0, 2.9, 7), (0.5, 4.8, 4.5, 5.8), (0.5, 1.2, 4.5, 2.2), (0.5, 2.2, 1.3, 4.8), (3.7, 2.2, 4.5, 4.8)],
    "Х": [(0, 0, 1.1, 7), [(0, 0), (1.1, 0), (5, 7), (3.9, 7)], [(3.9, 0), (5, 0), (1.1, 7), (0, 7)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "„": [(0.6, 5.0, 1.9, 7.0), (2.9, 5.0, 4.2, 7.0)],
    ".": [(1.9, 0, 3.5, 1.5)],
}
ADV = 6.0


def _ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def text_width(text, h):
    return len(text) * ADV * h / 7.0


def flat_text(m, w, u, v, text, h, color, n):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                q = st if isinstance(st, list) else [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(u + a * s, v + b * s) for a, b in q])
                m.quad("flat", w.at(q[0][0], q[0][1], n), w.at(q[1][0], q[1][1], n),
                       w.at(q[2][0], q[2][1], n), w.at(q[3][0], q[3][1], n), color)
        u += ADV * s


def _inset(ring, d):
    """Mitred offset of a CCW ring, d metres to the inside (negative = out)."""
    n = len(ring)
    out = []
    for i in range(n):
        p0, p1, p2 = np.array(ring[(i - 1) % n]), np.array(ring[i]), np.array(ring[(i + 1) % n])
        e1 = p1 - p0; e1 /= np.linalg.norm(e1)
        e2 = p2 - p1; e2 /= np.linalg.norm(e2)
        a1 = p0 + d * np.array([-e1[1], e1[0]])
        a2 = p1 + d * np.array([-e2[1], e2[0]])
        det = e1[0] * (-e2[1]) + e2[0] * e1[1]
        if abs(det) < 1e-6:
            out.append(tuple(a2))
            continue
        t = (a2[0] - a1[0]) * (-e2[1]) + (a2[1] - a1[1]) * e2[0]
        t /= det
        out.append((float(a1[0] + t * e1[0]), float(a1[1] + t * e1[1])))
    return out


def _band(m, mat, ringA, zA, ringB, zB, color):
    n = len(ringA)
    for i in range(n):
        j = (i + 1) % n
        m.quad(mat, (*ringA[i], zA), (*ringA[j], zA), (*ringB[j], zB), (*ringB[i], zB), color)


def _fan(m, w, uc, vs, r, n, color, nb=8):
    c = w.at(uc, vs, n)
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        p0 = w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), n)
        p1 = w.at(uc + r * math.cos(a1), vs + r * math.sin(a1), n)
        m.tri("glass", np.array([c, p0, p1]), None, color)


def _arch_ops(uc, v0, vs, rw, depth=.12):
    """Rect + stepped semicircular top as Opening list."""
    op = [Opening(uc - rw, v0, 2 * rw, vs - v0, depth=depth)]
    for k in range(4):
        a0, a1 = math.pi * k / 4, math.pi * (k + 1) / 4
        hw = rw * math.cos(a0)
        op.append(Opening(uc - hw, vs + rw * math.sin(a0), 2 * hw, rw * (math.sin(a1) - math.sin(a0)) + .02, depth=depth))
    return op


def _win(m, w, u, v, wd, h, r, trim=True):
    """Glass + white surround for an opening already cut at (u, v)."""
    m.panel("glass", w, u, v, wd, h, -.13, GLASS)
    if not trim:
        return
    # wider surrounds: thin ones read as pencil lines at this scale
    m.block("plaster", w, u - .18, v - .18, wd + .36, .18, 0, .10, TRIM)
    m.block("plaster", w, u - .18, v + h, wd + .36, .18, 0, .10, TRIM)
    m.block("plaster", w, u - .18, v, .18, h, 0, .07, TRIM)
    m.block("plaster", w, u + wd, v, .18, h, 0, .07, TRIM)


def _flat_win(m, w, u, v, wd, h, color):
    m.panel("glass", w, u, v, wd, h, .02, color)


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    Z1 = zg + 14.9
    wall_c = P.get("wall_color", WALL)
    plinth_c = P.get("accent", PLINTH)
    slate_c = P.get("roof_color", SLATE)
    sign_c = P.get("sign_color", SIGN)
    ring = [tuple(p[:2]) for p in b.ring]
    n = len(ring)
    storey = 14.9 / LEV
    cheap = lod > 0

    if lod == 2:
        m.prism("flat", ring, z0, zg + BASE_H, top=False, color=plinth_c)
        m.prism("flat", _inset(ring, -.05), zg + BASE_H, Z1, top=False, color=wall_c)
        _band(m, "flat", ring, Z1, _inset(ring, IN1), Z1 + MANS1, slate_c)
        _band(m, "flat", _inset(ring, IN1), Z1 + MANS1, _inset(ring, IN2), Z1 + MANS1 + MANS2, slate_c)
        m.polygon("flat", _inset(ring, IN2), Z1 + MANS1 + MANS2, color=slate_c)
        return

    # ---- walls: plinth storey + main storey, per edge
    walls = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        if math.dist(p, q) < .4:
            walls.append(None)
            continue
        wb = Wall(p, q, z0, zg + BASE_H)
        wm = Wall(p, q, zg + BASE_H, Z1)
        walls.append((wb, wm))
        ops = []
        if i == 11:      # risalit: portal + three glazing strips instead of a grid
            L = wm.L
            ops.append(Opening(L / 2 - 4.4, zg - wm.z0 + .15, 8.8, 3.35, depth=.15))
            for uc in (L / 2 - 6.0, L / 2, L / 2 + 6.0):
                ops.append(Opening(uc - 1.7, zg + 4.15 - wm.z0, 3.4, Z1 - .75 - (zg + 4.15), depth=.12))
        elif i in (9, 0):    # wing edges: regular grid plus tall arched windows near the risalit
            L = wm.L
            arch_us = (L - 3.2, L - 6.4) if i == 0 else (3.2, 6.4)
            nb = max(1, round(L / 3.6))
            for f in range(1, LEV):
                v = zg + f * storey + .7 - wm.z0
                h = 2.5 if f < LEV - 1 or v + 2.5 < Z1 - wm.z0 - .4 else 2.2
                for j in range(nb):
                    u = (j + .5) * L / nb
                    if u - .8 < .3 or u + .8 > L - .3:
                        continue
                    if any(abs(u - au) < 1.7 for au in arch_us):
                        continue
                    ops.append(Opening(u - .775, v, 1.55, h, depth=.15))
            for uc in arch_us:
                ops += _arch_ops(uc, zg + 1.2 - wm.z0, zg + 5.4 - wm.z0, .75)
        else:
            L = wm.L
            nb = max(1, round(L / 3.6))
            for f in range(1, LEV):
                v = zg + f * storey + .7 - wm.z0
                h = 2.5 if f < LEV - 1 or v + 2.5 < Z1 - wm.z0 - .4 else 2.2
                for j in range(nb):
                    u = (j + .5) * L / nb
                    if u - .8 < .3 or u + .8 > L - .3:
                        continue
                    ops.append(Opening(u - .775, v, 1.55, h, depth=.15))
        if cheap:
            m.wall("plaster", wb, color=plinth_c)
            m.wall("plaster", wm, color=wall_c)
            if i not in (10, 12):
                Lb = wb.L
                nb = max(1, round(Lb / 3.6))
                for j in range(nb):
                    u = (j + .5) * Lb / nb
                    if .3 < u < Lb - .3 and not (i == 11 and abs(u - Lb / 2) < 5.2):
                        _flat_win(m, wb, u - .575, zg + .9 - z0, 1.15, 1.3, GLASS)
            if i != 11:
                L = wm.L
                nb = max(1, round(L / 3.6))
                arch_us = ((L - 3.2, L - 6.4) if i == 0 else (3.2, 6.4)) if i in (9, 0) else ()
                for f in range(1, LEV):
                    v = zg + f * storey + .7 - wm.z0
                    for j in range(nb):
                        u = (j + .5) * L / nb
                        if u - .8 < .3 or u + .8 > L - .3:
                            continue
                        if any(abs(u - au) < 1.7 for au in arch_us):
                            continue
                        _flat_win(m, wm, u - .775, v, 1.55, 2.5, GLASS)
                for uc in arch_us:
                    v0, vs, rw = zg + 1.2 - wm.z0, zg + 5.4 - wm.z0, .75
                    m.panel("glass", wm, uc - rw, v0, 2 * rw, vs - v0, .02, GLASS)
                    _fan(m, wm, uc, vs, rw, .02, GLASS, 6)
            else:
                L = wm.L
                m.panel("glass", wm, L / 2 - 4.4, zg - wm.z0 + .15, 8.8, 3.35, .02, "#2f363d")
                for uc in (L / 2 - 6.0, L / 2, L / 2 + 6.0):
                    m.panel("glass", wm, uc - 1.7, zg + 4.15 - wm.z0, 3.4, Z1 - .75 - (zg + 4.15), .02, GLASS)
            continue
        m.wall("plaster", wb, [Opening((j + .5) * wb.L / max(1, round(wb.L / 3.6)) - .575,
                                       zg + .9 - z0, 1.15, 1.3, depth=.15)
                               for j in range(max(1, round(wb.L / 3.6)))
                               if i not in (10, 12) and .3 < (j + .5) * wb.L / max(1, round(wb.L / 3.6)) < wb.L - .3
                               and not (i == 11 and abs((j + .5) * wb.L / max(1, round(wb.L / 3.6)) - wb.L / 2) < 5.2)],
               color=plinth_c)
        m.wall("plaster", wm, ops, color=wall_c)
        # ground-storey windows
        if i not in (10, 12):
            Lb = wb.L
            nb = max(1, round(Lb / 3.6))
            for j in range(nb):
                u = (j + .5) * Lb / nb
                if not (.3 < u < Lb - .3):
                    continue
                if i == 11 and abs(u - Lb / 2) < 5.2:
                    continue
                _win(m, wb, u - .575, zg + .9 - z0, 1.15, 1.3, r)
        # main-storey windows
        if i not in (11,):
            L = wm.L
            nb = max(1, round(L / 3.6))
            arch_us = ((L - 3.2, L - 6.4) if i == 0 else (3.2, 6.4)) if i in (9, 0) else ()
            for f in range(1, LEV):
                v = zg + f * storey + .7 - wm.z0
                h = 2.5 if f < LEV - 1 or v + 2.5 < Z1 - wm.z0 - .4 else 2.2
                for j in range(nb):
                    u = (j + .5) * L / nb
                    if u - .8 < .3 or u + .8 > L - .3:
                        continue
                    if any(abs(u - au) < 1.7 for au in arch_us):
                        continue
                    _win(m, wm, u - .775, v, 1.55, h, r)
        elif i in (9, 0):
            L = wm.L
            for uc in ((L - 3.2, L - 6.4) if i == 0 else (3.2, 6.4)):
                v0, vs, rw = zg + 1.2 - wm.z0, zg + 5.4 - wm.z0, .75
                m.panel("glass", wm, uc - rw, v0, 2 * rw, vs - v0, -.13, GLASS)
                _fan(m, wm, uc, vs, rw, -.13, GLASS)
                m.block("plaster", wm, uc - rw - .16, v0 - .16, 2 * rw + .32, .16, 0, .10, TRIM)
                for s in (-1, 1):
                    m.block("plaster", wm, uc + s * rw - (.16 if s < 0 else 0), v0, .16, vs - v0, 0, .07, TRIM)

    # ---- string course and eaves cornice
    out = _inset(ring, -.06)
    _band(m, "plaster", ring, zg + BASE_H - .18, out, zg + BASE_H + .18, TRIM)
    # eaves cornice: sloped band projecting .24, vertical face up to the
    # eaves, then a cap that tucks under the mansard (no open slit at the
    # eaves line, which read as a see-through crack from above)
    _band(m, "plaster", ring, Z1 - .55, _inset(ring, -.24), Z1 - .22, TRIM)
    _band(m, "plaster", _inset(ring, -.24), Z1 - .22, _inset(ring, -.24), Z1, TRIM)
    _band(m, "plaster", _inset(ring, -.24), Z1, _inset(ring, .10), Z1 + .10, TRIM)

    # ---- mansard roof
    _band(m, "roof_bitumen", ring, Z1, _inset(ring, IN1), Z1 + MANS1, slate_c)
    _band(m, "roof_bitumen", _inset(ring, IN1), Z1 + MANS1, _inset(ring, IN2), Z1 + MANS1 + MANS2, slate_c)
    m.polygon("roof_bitumen", _inset(ring, IN2), Z1 + MANS1 + MANS2, color=slate_c)

    # ---- dormers on the wing mansards: one per bay, white front standing
    # just inside the eaves so the glass faces the street, dark gablet cap
    if lod == 0:
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            L = math.dist(p, q)
            if L < 7 or i in (10, 11, 12):
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            nrm = (-d[1], d[0])                      # inward normal (ring is CCW)
            ang = math.degrees(math.atan2(d[1], d[0]))

            def P(u, s, z, p=p, d=d, nrm=nrm):
                return (p[0] + u * d[0] + s * nrm[0], p[1] + u * d[1] + s * nrm[1], z)

            nb = max(1, round(L / 3.9))
            for j in range(nb):
                uc = (j + .5) * L / nb
                if uc < 1.2 or uc > L - 1.2:
                    continue
                # body buried in the slope, front face 10 cm inside the eaves
                m.box("roof_bitumen", P(uc, .85, Z1 + .85), (1.6, 1.5, 2.1), ang, SLATE2)
                wD = Wall(P(uc - .8, .06, 0)[:2], P(uc + .8, .06, 0)[:2], Z1 - .25, Z1 + 1.9)
                m.wall("plaster", wD, [Opening(.25, .8, 1.1, 1.15, depth=.12)], color=TRIM)
                m.panel("glass", wD, .25, .8, 1.1, 1.15, -.10, GLASS)
                zt, zr = Z1 + 1.9, Z1 + 2.32
                m.quad("roof_bitumen", P(uc - .8, .10, zt), P(uc + .8, .10, zt),
                       P(uc + .8, .80, zr), P(uc - .8, .80, zr), SLATE2)
                m.tri("roof_bitumen", np.array([P(uc - .8, .10, zt), P(uc - .8, .80, zr),
                                                P(uc - .8, 1.60, zt)]), None, SLATE2)
                m.tri("roof_bitumen", np.array([P(uc + .8, .10, zt), P(uc + .8, 1.60, zt),
                                                P(uc + .8, .80, zr)]), None, SLATE2)

        # ---- three lunette dormers on the risalit mansard above the parapet
        if walls[11]:
            p, q = ring[11], ring[12]
            L11 = math.dist(p, q)
            d = ((q[0] - p[0]) / L11, (q[1] - p[1]) / L11)
            nrm = (-d[1], d[0])
            ang = math.degrees(math.atan2(d[1], d[0]))

            def P11(u, s, z):
                return (p[0] + u * d[0] + s * nrm[0], p[1] + u * d[1] + s * nrm[1], z)

            for lu in (L11 / 2 - 6.0, L11 / 2, L11 / 2 + 6.0):
                m.box("roof_bitumen", P11(lu, 1.05, Z1 + 1.6), (2.6, 1.9, 3.3), ang, SLATE2)
                wLu = Wall(P11(lu - 1.3, .04, 0)[:2], P11(lu + 1.3, .04, 0)[:2], Z1, Z1 + 3.25)
                m.panel("glass", wLu, .58, 1.75, 1.44, .6, -.03, GLASS)
                _fan(m, wLu, 1.3, 2.35, .72, -.03, GLASS, 8)
                for k in range(8):                          # white lunette frame
                    a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
                    m.quad("plaster", wLu.at(1.3 + .72 * math.cos(a0), 2.35 + .72 * math.sin(a0), .02),
                           wLu.at(1.3 + .86 * math.cos(a0), 2.35 + .86 * math.sin(a0), .02),
                           wLu.at(1.3 + .86 * math.cos(a1), 2.35 + .86 * math.sin(a1), .02),
                           wLu.at(1.3 + .72 * math.cos(a1), 2.35 + .72 * math.sin(a1), .02), TRIM)
                for s in (-1, 1):
                    m.block("plaster", wLu, 1.3 + s * .72 - (.14 if s < 0 else 0), 1.75, .14, .6, 0, .05, TRIM)

    # ---- risalit: parapet, letters, glazing strips, portal
    w11 = walls[11]
    if w11:
        wm = w11[1]
        L = wm.L
        uc = L / 2
        pw = Wall(ring[11], ring[12], Z1, Z1 + PAR_H)
        m.block("plaster", pw, 0, 0, L, PAR_H, 0, .22, wall_c)
        m.block("plaster", pw, 0, PAR_H - .12, L, .12, 0, .30, TRIM)
        if lod == 0:
            t2 = "ФАКУЛТЕТ ПО МАТЕМАТИКА И ИНФОРМАТИКА"
            t1 = "СОФИЙСКИ УНИВЕРСИТЕТ „СВ. КЛИМЕНТ ОХРИДСКИ“"
            h2 = min(.62, (L - 1.2) / text_width(t2, 1.0))
            h1 = min(.42, (L - 1.2) / text_width(t1, 1.0))
            flat_text(m, pw, uc - text_width(t2, h2) / 2, .30, t2, h2, sign_c, .24)
            flat_text(m, pw, uc - text_width(t1, h1) / 2, 1.02, t1, h1, sign_c, .24)
        # grid glazing strips
        for su in (uc - 6.0, uc, uc + 6.0):
            v0, v1 = zg + 4.15 - wm.z0, Z1 - .75 - wm.z0
            m.panel("glass", wm, su - 1.7, v0, 3.4, v1 - v0, -.10, GLASS)
            m.block("plaster", wm, su - 1.82, v0 - .12, 3.64, .12, 0, .08, TRIM)
            m.block("plaster", wm, su - 1.82, v1, 3.64, .12, 0, .08, TRIM)
            for s in (-1.7, -.57, .57, 1.7 - .12):
                m.block("plaster", wm, su + s, v0, .12, v1 - v0, 0, .06, TRIM)
            k = 1
            while v0 + k * 1.27 < v1 - .2:
                m.block("plaster", wm, su - 1.7, v0 + k * 1.27, 3.4, .09, 0, .05, TRIM)
                k += 1
        # portal: recessed glass wall, canopy, steps
        vg = zg - wm.z0
        m.panel("glass", wm, uc - 4.4, vg + .15, 8.8, 3.35, -.12, "#2f363d")
        m.block("plaster", wm, uc - 4.6, vg + 3.5, 9.2, .35, 0, .14, TRIM)
        m.block("metal_dark", wm, uc - 4.9, zg + 3.85 - wm.z0, 9.8, .42, .05, 2.15, CANOPY)
        mx, my = (ring[11][0] + ring[12][0]) / 2, (ring[11][1] + ring[12][1]) / 2
        nv = np.array([-wm.d[1], wm.d[0]])      # outward normal
        gv = float(ground(mx + nv[0] * 2.5, my + nv[1] * 2.5))
        k = 0
        top = zg
        while top - .17 > gv + .02 and k < 6:
            m.block("concrete", wm, uc - 3.4, gv - wm.z0, 6.8, top - .17 - gv, 2.3 - .42 * (k + 1), 2.3 - .42 * k, "#c2bfb4")
            top -= .17
            k += 1
        # flag poles with the tricolour
        for su in (2.2, L - 2.2):
            x, y, zz = pw.at(su, PAR_H, .1)
            m.tube("metal", [(x, y, zz), (x, y, zz + 3.4)], [.05, .04], sides=6, color=METAL)
            for k2, fc in enumerate(FLAG):
                m.quad("fabric", pw.at(su + .05, PAR_H + 3.25 - .33 * (k2 + 1), .3),
                       pw.at(su + 1.55, PAR_H + 3.25 - .33 * (k2 + 1), .3),
                       pw.at(su + 1.55, PAR_H + 3.25 - .33 * k2, .3),
                       pw.at(su + .05, PAR_H + 3.25 - .33 * k2, .3), fc)

    # ---- secondary entrance on edge 2: door in the plinth storey, canopy
    # on the plinth/head joint, steps running down to the pavement
    if walls[2]:
        wb2 = walls[2][0]
        u = 46.8
        m.panel("glass", wb2, u - .8, zg + .1 - wb2.z0, 1.6, 2.0, .02, "#2f363d")
        m.block("plaster", wb2, u - .98, zg + 2.1 - wb2.z0, 1.96, .15, 0, .08, TRIM)
        m.block("metal_dark", wb2, u - 1.5, zg + 2.55 - wb2.z0, 3.0, .28, .05, 1.15, CANOPY)
        p2, q2 = ring[2], ring[3]
        mx, my = (p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2
        nv = np.array([-wb2.d[1], wb2.d[0]])      # outward normal
        gv = float(ground(mx + nv[0] * 2.0, my + nv[1] * 2.0))
        k = 0
        top = zg
        while top - .16 > gv + .02 and k < 5:
            m.block("concrete", wb2, u - 1.4, gv - wb2.z0, 2.8, top - .16 - gv,
                    1.5 - .38 * (k + 1), 1.5 - .38 * k, "#c2bfb4")
            top -= .16
            k += 1