"""Национален институт по метеорология и хидрология (NIMH), бул. Цариградско шосе 66 —
a one-storey research building on the service road: 54.7 m long cream-plaster facade
(front, edge 7), 42.9 m and 25.2 m returns, a zig-zagged north-east end, 7.3 m to the
eaves on a site that falls ~2 m to the north-west, so a dark plinth band shows more the
further west the facade runs. Tall 1.6 x 2.6 m windows on a 3.4 m bay rhythm with white
PVC frames, a row of small clerestory squares under the eaves (the tall storey is a
measuring hall), string course and cornice, flat roof with parapet, stair hut, vents and
a thin weather mast. Entrance in the west third of the front: recessed glass portal,
concrete canopy on two posts, a stair of ~8 steps down to the road, the institute name
board on two posts beside it and the tricolour on a bracket.

Data: single part, ring of 8 points, 1381 m2, 1 level, ground 4.89…6.91 (z0 4.59,
zg 6.91, z1 14.21); front = edge 7 (54.73 m, normal NW, service road 10.2 m off).

Params: wall_color, accent (trim), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from shapely.geometry import Polygon
from parts.windows import window

WALL = "#d9d0ba"          # cream plaster, sun-faded
TRIM = "#eae4d2"          # string course, cornice, window surrounds
PLINTH = "#75726a"        # dark grey-brown plinth, shows further west (site falls NW)
DECK = "#67655f"
COURSE = "#c8bfa9"        # string course, a shade under the cornice trim
GLASSD = "#5d6f7e"
STEP = "#b0aa9d"
CONC = "#a8a296"
INK = "#2c4f7c"           # name board letters, institute blue
BOARD = "#d6d3c9"
BOARDF = "#8f8a7e"
BGF = ("#eceae4", "#3a7d44", "#b23a30")          # white / green / red
FRAME = "#4a4d50"

BAY = 3.4                 # window bay spacing, m
WW, WH = 1.6, 2.6         # main window
V_S = 1.0                 # main-window sill above floor level
VS, VH = 0.9, 0.9         # clerestory squares
ENT_U = 20.0              # entrance position along the front edge
ENT_W = 3.4               # portal width

# ------------------------------------------------------------- stroke font (5 x 7 cell)
SEG = {
    "А": [((0.5, 0), (0.5, 7)), ((4.5, 0), (4.5, 7)), ((0.5, 6.4), (4.5, 6.4)), ((0.5, 3.1), (4.5, 3.1))],
    "Д": [((1.6, 6.4), (3.4, 6.4)), ((1.6, 6.4), (1.0, 0.9)), ((3.4, 6.4), (4.0, 0.9)),
          ((0.5, 0.9), (4.5, 0.9)), ((1.0, 0.9), (1.0, 0.0)), ((4.0, 0.9), (4.0, 0.0))],
    "Е": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.5, 6.4)), ((0.6, 3.3), (4.0, 3.3)), ((0.6, 0.6), (4.5, 0.6))],
    "Г": [((0.6, 7), (4.5, 7)), ((0.6, 0), (0.6, 7))],
    "И": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.2), (4.4, 0.8))],
    "Л": [((1.5, 7), (0.4, 0)), ((4.2, 0), (4.2, 7)), ((1.5, 6.4), (4.2, 6.4))],
    "М": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.3), (2.5, 2.6)), ((2.5, 2.6), (4.4, 6.3))],
    "Н": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 3.2), (4.4, 3.2))],
    "О": [((0.6, 0.6), (4.4, 0.6)), ((0.6, 6.4), (4.4, 6.4)), ((0.6, 0.7), (0.6, 6.3)), ((4.4, 0.7), (4.4, 6.3))],
    "П": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.4), (4.4, 6.4))],
    "Р": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.4), (4.3, 3.4)), ((4.3, 3.5), (4.3, 6.3))],
    "С": [((0.7, 6.4), (4.5, 6.4)), ((0.7, 0.6), (4.5, 0.6)), ((0.7, 0.7), (0.7, 6.3))],
    "Т": [((0.4, 6.4), (4.6, 6.4)), ((2.5, 0), (2.5, 6.3))],
    "У": [((0.7, 7), (2.5, 3.1)), ((4.3, 7), (2.3, 0))],
    "Х": [((0.4, 0), (4.6, 7)), ((0.4, 7), (4.6, 0))],
    "Ц": [((0.6, 0.9), (0.6, 7)), ((0.6, 0.9), (4.1, 0.9)), ((4.1, 0.9), (4.1, 7)), ((4.1, 0.9), (5.1, 0.1))],
    "Я": [((4.3, 0), (4.3, 7)), ((1.3, 6.4), (4.2, 6.4)), ((1.3, 4.1), (1.3, 6.3)),
          ((1.3, 3.7), (4.2, 3.7)), ((1.7, 3.6), (0.5, 0))],
}


def sign_width(s, h):
    sc = h / 7.0
    return sum(sc * (6.0 if c != " " else 3.0) for c in s)


def text(m, w, u, v, h, s, color, n=.06, t=.95):
    """Stroke Cyrillic letters, flat on a wall at offset n. u, v = lower-left of the text."""
    sc = h / 7.0
    th = t * sc
    x = u
    for ch in s:
        for (x0, y0), (x1, y1) in SEG.get(ch, ()):
            ax, ay = x + x0 * sc, v + y0 * sc
            bx, by = x + x1 * sc, v + y1 * sc
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1
            px, py = -dy / L * th / 2, dx / L * th / 2
            ex, ey = dx / L * th / 2, dy / L * th / 2
            m.quad("plastic", w.at(ax - ex + px, ay - ey + py, n), w.at(ax - ex - px, ay - ey - py, n),
                   w.at(bx + ex - px, by + ey - py, n), w.at(bx + ex + px, by + ey + py, n), color)
        x += sc * (6.0 if ch != " " else 3.0)
    return x - u


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b["ring"]]
    edges = list(zip(ring, ring[1:] + ring[:1]))
    wall_c = P.get("wall_color") or WALL
    trim = P.get("accent") or TRIM
    deck = P.get("roof_color") or DECK
    vg = zg - z0                                   # floor level in wall coords
    vt = z1 - z0                                   # eaves
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=wall_c, top_color=deck)
        return
    fr = edges[7]                                  # the front: p7 -> p0, normal NW
    fdx, fdy = fr[1][0] - fr[0][0], fr[1][1] - fr[0][1]
    fl = math.hypot(fdx, fdy)
    fdx, fdy = fdx / fl, fdy / fl
    ox, oy = fdy, -fdx                             # outward (right of travel on a CCW ring)
    ex, ey = fr[0][0] + fdx * ENT_U, fr[0][1] + fdy * ENT_U
    g_road = ground(ex + ox * 1.6, ey + oy * 1.6)
    drop = max(0.0, zg - g_road)
    riser = 0.17
    n_st = max(2, round(drop / riser))
    run = n_st * 0.30
    for k, (p, q) in enumerate(edges):
        w = Wall(p, q, z0, z1)
        if w.L < 1.2:
            m.wall("plaster", w, color=wall_c)
            continue
        nb = max(1, round(w.L / BAY))
        s = w.L / nb
        ww = min(WW, s - 1.2)
        front = (k == 7)
        ops = []
        bays = []
        for k2 in range(nb):
            uc = (k2 + .5) * s
            if front and abs(uc - ENT_U) < 2.8:
                continue
            if ww > .6:
                ops.append(Opening(uc - ww / 2, vg + V_S, ww, WH, .16))
                bays.append((uc - ww / 2, vg + V_S, ww, WH, True))
            if w.L > 10 and ww > .6:
                ops.append(Opening(uc - VS / 2, vg + 4.6, VS, VH, .16))
                bays.append((uc - VS / 2, vg + 4.6, VS, VH, False))
        if front:
            ops.append(Opening(ENT_U - ENT_W / 2, vg, ENT_W, 3.2, .16))
        m.wall("plaster", w, ops, color=wall_c)
        if lod == 1:
            m.panel("plaster", w, 0, 0, w.L, 3.0, .04, PLINTH)
            if bays:
                main = [bs for bs in bays if bs[4]]
                us = [bs[0] for bs in main]
                m.panel("glass", w, min(us), vg + V_S, max(u + bs[2] for u, bs in zip(us, main)) - min(us), WH, .02, GLASSD)
                cl = [bs for bs in bays if not bs[4]]
                if cl:
                    us2 = [bs[0] for bs in cl]
                    m.panel("glass", w, min(us2), vg + 4.6, max(u + VS for u in us2) - min(us2), VH, .02, GLASSD)
            m.panel("plaster", w, 0, vt - .6, w.L, .6, .06, trim)
            if front:
                m.panel("glass", w, ENT_U - ENT_W / 2, vg, ENT_W, 3.2, -.9, "#46525b")
                m.block("concrete", w, ENT_U - 2.3, vg + 3.3, 4.6, .16, 0, 2.0, "#b5b1a8")
            continue
        # lod 0
        for (u, v, wd, h, main_row) in bays:
            window(m, w, u, v, wd, h, 0, "white", rng(b.id, "win", k, round(u, 2)), sill=main_row,
                   blind=None)
        m.panel("plaster", w, 0, 0, w.L, 3.0, .04, PLINTH)                          # plinth band
        m.panel("plaster", w, 0, vg + 4.25, w.L, .22, .05, COURSE)                  # string course
        m.panel("plaster", w, 0, vt - .55, w.L, .55, .09, trim)                   # cornice
        if front:
            _entrance(m, w, ENT_U, vg, g_road, z0, drop, n_st, run)
    # roof: deck, parapet, hut, vents, mast
    m.polygon("roof_bitumen", ring, z1, b["holes"], deck)
    m.sweep("plaster", [(-.12, -.2), (-.12, .55), (.06, .55), (.06, -.2)], ring, z1, closed=True, color=wall_c)
    m.sweep("metal_dark", [(-.17, .55), (.11, .55), (.11, .63), (-.17, .63)], ring, z1, closed=True, color="#5c5f63")
    poly = Polygon(ring, b["holes"])
    rr = rng(b.id, "roof", b.id)
    c = poly.centroid
    hx, hy = (c.x, c.y) if poly.contains(c) else (sum(x for x, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring))
    m.box("plaster", (hx, hy, z1 + 1.25), (3.6, 2.8, 2.5), rot=rr.uniform(-20, 20), color=wall_c)
    m.box("flat", (hx, hy, z1 + 2.56), (3.8, 3.0, .12), rot=rr.uniform(-20, 20), color="#5c5f63")
    for t in range(2):
        xs, ys = zip(*ring)
        px, py = rr.uniform(min(xs), max(xs)), rr.uniform(min(ys), max(ys))
        for _ in range(30):
            px, py = rr.uniform(min(xs), max(xs)), rr.uniform(min(ys), max(ys))
            if poly.contains(Polygon([(px - .5, py - .5), (px + .5, py - .5), (px + .5, py + .5), (px - .5, py + .5)])):
                break
        m.tube("metal", [(px, py, z1 + .0), (px, py, z1 + .9)], .16)
    m.tube("metal", [(hx + 1.2, hy, z1 + 2.5), (hx + 1.2, hy, z1 + 8.0)], .05)     # weather mast
    for hz in (3.4, 5.2, 6.8):
        m.box("metal", (hx + 1.2, hy, z1 + hz), (1.4, .06, .06), color=FRAME)
    m.box("metal", (hx + 1.2, hy, z1 + 8.1), (.3, .3, .2), color=FRAME)


def _entrance(m, w, eu, vg, g_road, z0, drop, n_st, run):
    """Recessed glass portal, canopy on two posts, stair down to the road, name board, flag."""
    m.panel("glass", w, eu - ENT_W / 2, vg, ENT_W, 3.2, -1.0, "#46525b")
    m.block("metal_dark", w, eu - ENT_W / 2 - .1, vg, .1, 3.2, -1.0, 0, FRAME)
    m.block("metal_dark", w, eu + ENT_W / 2, vg, .1, 3.2, -1.0, 0, FRAME)
    m.block("metal_dark", w, eu - ENT_W / 2, vg + 3.1, ENT_W, .1, -1.0, 0, FRAME)
    for u0 in (eu - .95, eu + .05):
        m.panel("glass", w, u0, vg + .05, .9, 2.2, -.97, "#39434b")
        m.block("metal_dark", w, u0 - .03, vg, .06, 2.32, -1.0, -.91, FRAME)
    m.block("metal_dark", w, eu - .98, vg + 2.3, 1.96, .08, -1.0, -.91, FRAME)
    m.block("concrete", w, eu - 2.3, vg + 3.3, 4.6, .16, 0, 2.0, "#b5b1a8")        # canopy
    for sd in (-1, 1):
        m.block("metal_dark", w, eu + sd * 1.9 - .06, vg, .12, 3.3, 1.8, 1.94, FRAME)
    v_g = vg - drop
    for i in range(1, n_st + 1):                                                    # stair to the road
        m.block("concrete", w, eu - 1.9, vg - i * .17 - .34, 3.8, .34,
                (i - 1) * .30, i * .30, STEP)
    for sd in (-1, 1):                                                             # cheek walls
        m.block("concrete", w, eu + sd * 1.95 - (.25 if sd < 0 else 0), v_g - .15, .25, vg - v_g + .15,
                0, run + .25, CONC)
    m.block("concrete", w, eu - 2.2, v_g - .15, 4.4, .15, run, run + .5, CONC)     # bottom landing
    _board(m, w, eu, vg)
    _flag(m, w, eu - 3.6, vg)


def _board(m, w, eu, vg):
    """Free-standing name board on two posts, clear of the entrance, 3 m out."""
    p, q = w.p, w.q
    L = w.L
    ox, oy = (q[1] - p[1]) / L, -(q[0] - p[0]) / L      # outward normal of the front wall
    a = (p[0] + ox * 3.0, p[1] + oy * 3.0)
    bq = (q[0] + ox * 3.0, q[1] + oy * 3.0)
    wo = Wall(a, bq, 3.0, 12.0)
    uc = ENT_U + 8.0
    vb = 4.35
    m.block("flat", wo, uc - 3.55, vb - .10, 7.1, 1.75, -.06, 0, BOARDF)
    m.block("flat", wo, uc - 3.45, vb, 6.9, 1.55, 0, .06, BOARD)
    l1 = "НАЦИОНАЛЕН ИНСТИТУТ ПО"
    l2 = "МЕТЕОРОЛОГИЯ И ХИДРОЛОГИЯ"
    text(m, wo, uc - sign_width(l1, .30) / 2, vb + .86, .30, l1, INK, n=.08)
    text(m, wo, uc - sign_width(l2, .30) / 2, vb + .30, .30, l2, INK, n=.08)
    for sd in (-1, 1):
        px, py = wo.at(uc + sd * 2.85, vb, 0)[:2]
        gz = ground(px, py) - 3.0 - .15
        m.block("metal_dark", wo, uc + sd * 2.85 - .07, gz, .14, vb + .2 - gz, -.05, .09, FRAME)


def _flag(m, w, u, vg):
    ph = 3.0
    nb = 1.1
    m.tube("metal", [w.at(u, vg + .2, nb), w.at(u, vg + .2 + ph, nb)], .045)
    for v in (vg + .35, vg + ph - .1):
        m.block("metal_dark", w, u - .04, v - .04, .08, .08, 0, nb + .05, FRAME)
    for i, col in enumerate(BGF):
        vt = vg + .2 + ph - .1 - i * .30
        m.quad("fabric", w.at(u - .6, vt, nb + .04), w.at(u - .6, vt - .30, nb + .04),
               w.at(u + .6, vt - .30, nb + .04), w.at(u + .6, vt, nb + .04), color=col)