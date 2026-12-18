"""Министерство на енергетиката (Ministry of Energy), бул. Триадица 8 - a plain
1970s socialist-era office block on its real stepped 12-point footprint.

Look: nine storeys (32.4 m), light beige plaster, regular punched windows with
dark frames and sills, a darker clinker ground storey, horizontal band courses
between floors, flat roof with parapet. The entrance (data: edge 1, Веслец,
NEK is inside) is a glazed portal with a steel canopy, granite steps down to
the pavement and a dark-blue name board with white block letters
"МИНИСТЕРСТВО НА ЕНЕРГЕТИКА". Party walls (edges 0, 5) stay blank.

Levels above b.zg: ground 0..3.6, eight office floors of 3.6 (top 32.4 = z1).
Params: wall_color, accent (clinker base), roof_color (deck)."""
import math
import numpy as np
from ks import Wall, ground, rng
from parts.roofs import flat_roof

WALL = "#d3c9ac"        # light beige plaster
WALL_D = "#bfb494"      # band courses, slightly darker
BASE = "#6f685c"        # ground storey: grey-brown clinker
TRIM = "#e6dfc9"        # sills, portal frame
DECK = "#8f8a80"        # flat roof deck
GLASS = "#3f4a56"       # dark grey-blue glass, uniform at any angle
FRAME = "#2c3236"       # dark window frames
DOORGL = "#5a6874"
STEEL = "#3e4448"
PLATE = "#2b3a5c"       # name-board blue
LETTER = "#f0efe8"
STONE = "#b3a78f"       # entrance steps

GF_H = 3.6              # ground storey
FL_H = 3.6              # office floor height
NOFF = 8                # office floors above ground
WIN_W, WIN_H, WIN_V = 1.9, 1.9, 1.05    # window within its floor
GFW, GFH, GFV = 1.5, 2.0, 0.9           # ground storey window
PITCH = 3.3             # bay pitch
ENT_I, ENT_AT, ENT_HW = 1, 14.1, 3.4    # entrance edge, u, half-width
PARTY = (0, 5)          # edges without windows


# ------------------------------------------------------------------ helpers
def offset_ring(ring, t):
    """Offset a CCW ring outward by t metres (mitred)."""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
        d = q - p
        d /= np.hypot(*d)
        nrm = np.array([d[1], -d[0]])                # outward for a CCW ring
        lines.append((p + t * nrm, d))
    pts = []
    for i in range(n):
        (a1, d1), (a2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        s = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / den
        pts.append(tuple(a1 + s * d1))
    return pts


# ------------------------------------------------------- block Cyrillic letters
# glyphs on a 5 x 7 grid; every stroke a rectangle that only touches (never
# overlaps) its neighbours, so no coplanar flicker.
GLYPHS = {
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 2, 4, 3)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 4, 5, 7), (1, 3, 4, 4), (4, 0, 5, 4), (1, 0, 4, 1)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 2, 2), (2, 2, 3, 5), (3, 5, 4, 7)],
    "К": [(0, 0, 1, 7), (1, 3, 2, 5), (2, 4, 3, 6), (3, 5, 4, 7), (2, 2, 3, 4), (3, 1, 4, 3)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 4, 2, 6), (2, 3, 3, 5), (3, 4, 4, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 5, 1), (0, 6, 5, 7), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Р": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 4, 5, 7), (1, 3, 4, 4)],
    "С": [(1, 6, 5, 7), (0, 1, 1, 6), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}
ADV = 6.3


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def block_text(m, w, u, v, text, h, color, n):
    """Block letters on wall w; u,v = left end of the baseline."""
    s = h / 7.0
    for ch in text:
        for st in GLYPHS.get(ch, []):
            u0, v0, u1, v1 = st
            q = _quad_ccw([(u + a * s, v + b * s) for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
            tri = [q[0], q[1], q[2], q[0], q[2], q[3]]
            m.tri("flat", np.array([w.at(a, b, n) for a, b in tri]), None, color)
        u += ADV * s


def _text_width(text, h):
    return (len(text) - 1) * ADV * h / 7.0 + 5 * h / 7.0


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    zg, z0, z1 = b.zg, b.z0, b.z1
    col_w = P.get("wall_color") or WALL
    col_b = P.get("accent") or BASE
    col_d = P.get("roof_color") or DECK
    ztop = zg + GF_H + NOFF * FL_H                    # wall top, parapet above
    zent = zg + GF_H                                 # top of ground storey

    # entrance geometry on edge 1 (Веслец street)
    A, B = np.asarray(ring[ENT_I], float), np.asarray(ring[(ENT_I + 1) % len(ring)], float)
    L1 = float(np.hypot(*(B - A)))
    ue = min(max(ENT_AT, ENT_HW + 1.5), L1 - ENT_HW - 1.5)

    # ============================================================== LOD 2
    if lod == 2:
        m.prism("flat", ring, z0, z1, top=False, color=col_w)
        m.polygon("flat", ring, z1 + .02, (), col_d)
        return

    # ============================================================== body
    m.prism("concrete", ring, z0, zent, top=False, color=col_b)   # clinker ground storey
    m.prism("plaster", ring, zent, ztop, top=False, color=col_w)

    for i, ed in enumerate(b.edges):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        w = Wall(p, q, zent, ztop)
        if w.L < 2.0 or i in PARTY:
            continue
        ent = i == ENT_I
        n = max(1, round(w.L / PITCH))
        s = w.L / n
        m.wall("plaster", w, (), col_w)
        # ---- office windows: dark frame behind, glass in front, sill below
        for k in range(n):
            uc = (k + .5) * s
            if ent and abs(uc - ue) < ENT_HW + .4:
                continue
            u = uc - WIN_W / 2
            for f in range(NOFF):
                v = f * FL_H + WIN_V
                m.panel("glass", w, u, v, WIN_W, WIN_H, .05, GLASS)
                if lod == 0:
                    m.panel("glass", w, u - .09, v - .09, WIN_W + .18, WIN_H + .18, .025, FRAME)
                    m.block("plaster", w, u - .13, v - .21, WIN_W + .26, .12, 0, .08, TRIM)
        # ---- band course under each floor (continuous, behind the frames)
        if lod == 0:
            for f in range(1, NOFF + 1):
                v = f * FL_H - .18
                m.panel("flat", w, .05, v, w.L - .1, .14, .015, WALL_D)

    # ---- ground storey windows on the clinker base
    for i, ed in enumerate(b.edges):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        w = Wall(p, q, zg, zent)
        if w.L < 2.4 or i in PARTY:
            continue
        n = max(1, round(w.L / PITCH))
        for k in range(n):
            uc = (k + .5) * w.L / n
            if i == ENT_I and abs(uc - ue) < ENT_HW + 1.2:
                continue
            u = uc - GFW / 2
            m.panel("glass", w, u, GFV, GFW, GFH, .05, GLASS)
            if lod == 0:
                m.panel("glass", w, u - .08, GFV - .08, GFW + .16, GFH + .16, .025, FRAME)
                m.block("plaster", w, u - .12, GFV - .18, GFW + .24, .1, 0, .07, "#9a8f7d")
        m.block("plaster", w, 0, zent - zg - .22, w.L, .22, 0, .1, TRIM)  # course over the base

    # ---- a couple of AC units on the back facades (lod 0 texture of reality)
    for i in (10, 11, 6) if lod == 0 else ():
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        w = Wall(p, q, zg, ztop)
        if w.L < 5:
            continue
        rr = rng(b.id, "ac", i)
        for k in range(2):
            uc = w.L * (rr.uniform(.2, .8))
            v = zent - zg + (k + rr.uniform(.3, 6.7)) * FL_H
            if i == ENT_I and abs(uc - ue) < 5:
                continue
            m.box("metal", (w.at(uc, v, .3)[0], w.at(uc, v, .3)[1], zg + v), (.8, .5, .55),
                  math.degrees(math.atan2(w.d[1], w.d[0])), "#c6c4bd")

    # ============================================================== roof
    flat_roof(m, b, ztop, lod, rng(b.id, "roof"), parapet=z1 - ztop, color=col_d)

    # ============================================================== entrance
    p, q = np.asarray(ring[ENT_I], float), np.asarray(ring[(ENT_I + 1) % len(ring)], float)
    w = Wall(p, q, zg, ztop)
    # glazed portal: steel frame + glass on the facade, granite jambs around it
    m.block("stone", w, ue - ENT_HW - .5, 0, .5, zent, 0, .22, STONE)
    m.block("stone", w, ue + ENT_HW, 0, .5, zent, 0, .22, STONE)
    m.block("stone", w, ue - ENT_HW - .5, zent - .5, 2 * ENT_HW + 1, .5, 0, .22, STONE)
    m.panel("glass", w, ue - ENT_HW, .05, 2 * ENT_HW, zent - .6, .04, GLASS)
    for du in (-ENT_HW / 2, 0, ENT_HW / 2):                 # mullions
        m.block("metal_dark", w, ue + du - .05, 0, .1, zent - .6, .04, .1, STEEL)
    m.block("metal_dark", w, ue - ENT_HW, 2.5, 2 * ENT_HW, .12, .04, .1, STEEL)
    m.panel("glass", w, ue - 1.1, .02, 2.2, 2.5, .07, DOORGL)   # door leaves
    # steel canopy over the doors: deep slab + fascia at the outer edge
    m.block("metal_dark", w, ue - ENT_HW - .3, 3.05, 2 * ENT_HW + .6, .16, 0, 2.2, STEEL)
    m.block("metal_dark", w, ue - ENT_HW - .3, 2.9, 2 * ENT_HW + .6, .15, 2.06, 2.2, STEEL)
    for su in (ue - ENT_HW, ue + ENT_HW):
        top = w.at(su, 3.05, 2.1)
        m.tube("metal", [[top[0], top[1], zg + 3.05], [top[0], top[1], zg + .05]], .05, 6, STEEL)
    # name board with white block letters
    PLW, PLH, PLV = 7.4, 1.6, 4.0
    m.block("plaster", w, ue - PLW / 2, PLV, PLW, PLH, .06, .16, PLATE)
    h = .62
    if lod == 0:
        for txt, vb in (("МИНИСТЕРСТВО", PLV + .92), ("НА ЕНЕРГЕТИКА", PLV + .18)):
            block_text(m, w, ue - _text_width(txt, h) / 2, vb, txt, h, LETTER, .18)
    # ---- granite steps down from zg to the pavement (only if the plaza really drops)
    mid = w.at(ue, 0, 1.0)
    g = ground(mid[0] + w.n[0] * 3.0, mid[1] + w.n[1] * 3.0)
    if zg - g > .6:
        ns = int((zg - g) / .17)
        rot = math.degrees(math.atan2(w.d[1], w.d[0]))
        for k in range(ns):
            c = w.at(ue, 0, 1.5 + .3 * k + .15)
            hgt = max(.2, zg - .17 * k - z0)
            m.box("concrete", (c[0], c[1], z0 + hgt / 2), (5.4, .3, hgt), rot, STONE)
        for s in (-1, 1):                                   # sloping cheek parapets
            nu = s * 2.95
            for k in range(0, ns, 4):
                kk = min(k + 4, ns)
                c = w.at(ue + nu, 0, 1.5 + .3 * (k + kk) / 2)
                hgt = .17 * kk + .75
                m.box("concrete", (c[0], c[1], zg + .75 - hgt / 2), (.26, .3 * (kk - k) + .04, hgt), rot, STONE)