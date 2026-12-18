"""Свети Седмочисленици (Sveti Sedmochislenitsi), граф Игнатиев 25 -
photos cityphotos/w69178442_1/2/3.jpg.

A small Byzantine-revival brick church (1904) on its own plot: banded
brick-and-stone masonry, a big lead dome on an arched drum over the 19-gon
nave (part w508122708), the lower SE wing (part w508122711), the bell tower
(part w508164989) rising right behind the entrance bay, four corner turrets
with little lead domes, and the NNW entrance (edge 16): a tall arched recess
with three arched windows, a mosaic, the columned portal and the name board.
The parcel outline (b.ring) is the facade; parts are the inner masses.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import Wall, ground

# ---- colours (sun-faded brick, pale stone trim, lead roofs)
# (multipliers over the brick texture - keep them light or the field goes orange)
BRICK = "#e2c8b2"          # brick field: faded pinkish tan
BRICK2 = "#cfae94"         # brick in shadow / recesses
STONE = "#d8cfbc"          # stone string courses
TRIM = "#eee6d4"           # white arch surrounds
PLINTH = "#7a756c"         # base plinth
DOME = "#9aa0a2"           # lead dome
ROOF = "#8f9598"           # lead roofs / annex barrels
GLASS = "#394047"          # dark window glass
DOOR = "#4b3826"           # bronze door
MOSAIC = "#7d6248"         # mosaic field
MOSAIC2 = "#a8906e"        # mosaic figures
CROSS = "#5d5a52"          # dark bronze crosses
BRD = "#e8e6de"            # name board
INK = "#4a3626"            # letters on the board
# facade height per parcel edge (None = the wing prism already has this face)
EDGE_H = {0: 4.6, 1: 4.6, 2: 4.6, 3: 4.6, 4: 8.6, 5: 8.6, 6: 8.6, 7: 8.6,
          8: 8.6, 9: 8.6, 10: 8.6, 11: 8.6, 12: 4.6, 13: 8.6, 15: 9.0,
          16: 12.6, 17: 9.0, 18: 9.0}

# ------------------------------------------------------- block letters (copy)
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.8, 7), (2.4, 3.4), (3.0, 3.4), (1.4, 7)],
          [(4.2, 7), (2.6, 3.4), (2.0, 3.4), (3.6, 7)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Ч": [(3.4, 0, 4.4, 7), (0.4, 3.6, 1.4, 7), (0.4, 3.6, 4.4, 4.6)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Ц": [(0, 0, 1, 7), (3.2, 0, 4.2, 7), (0, 0, 4.2, 1), (3.7, -1.5, 4.7, 0.3)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ------------------------------------------------------- helpers
def arch(m, mat, w, u, v, wd, hh, n, color, seg=9):
    """Rect + semicircular top at offset n out of a wall (u left edge, v bottom)."""
    r = wd / 2.0
    m.quad(mat, w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, v + hh - r, n), w.at(u, v + hh - r, n), color)
    cu, cv = u + r, v + hh - r
    for k in range(seg):
        t0, t1 = math.pi * k / seg, math.pi * (k + 1) / seg
        m.tri(mat, np.array([w.at(cu, cv, n), w.at(cu + r * math.cos(t0), cv + r * math.sin(t0), n),
                             w.at(cu + r * math.cos(t1), cv + r * math.sin(t1), n)]), None, color)


def arch_win(m, w, u, v, wd, hh, trim=True):
    """Arched window: white surround behind, dark glass in front of it."""
    if trim:
        arch(m, "flat", w, u - .35, v - .3, wd + .7, hh + .6, .05, TRIM)
    arch(m, "glass", w, u, v, wd, hh, .11, GLASS)


def cross(m, x, y, z, h, color=CROSS):
    m.box("metal_dark", (x, y, z + h / 2), (.10, .10, h), 0, color)
    m.box("metal_dark", (x, y, z + h * .68), (h * .52, .09, .09), 0, color)
    m.box("metal_dark", (x, y, z + h * .88), (h * .30, .08, .08), 0, color)
    m.tube("metal_dark", [(x - h * .16, y, z + h * .30), (x + h * .16, y, z + h * .44)], .045,
           sides=4, color=color)


def dome(m, x, y, z, r, rise, sides, color=DOME, mat="metal"):
    prof = [(r * math.cos(t), rise * math.sin(t) + (.10 if k == 0 else 0))
            for k, t in enumerate([math.pi / 2 * k / 7 for k in range(8)])]
    m.revolve(mat, prof, (x, y, z), sides=sides, color=color)




# ------------------------------------------------------- build
def build(b, m, lod, r, P):
    zg = b.zg
    ring = [tuple(p[:2]) for p in b.ring]
    parts = {p["id"]: p for p in b["parts"]}
    body = [tuple(p[:2]) for p in parts["w508122708"]["ring"]]
    wing = [tuple(p[:2]) for p in parts["w508122711"]["ring"]]
    tow = [tuple(p[:2]) for p in parts["w508164989"]["ring"]]
    BRICKC = P.get("wall_color") or BRICK

    if lod == 2:
        m.prism("flat", ring, b.z0, zg + 12.6, [], top=True, color=BRICKC)
        m.prism("flat", tow, b.z0, zg + 16.0, [], top=True, color=TRIM)
        bcx, bcy = np.mean(body, axis=0)
        dome(m, bcx, bcy, zg + 12.6, 6.8, 4.6, 8, mat="flat")
        return

    bcx, bcy = np.mean(body, axis=0)
    tcx, tcy = np.mean(tow, axis=0)
    tow_in = [(tcx + (x - tcx) * .92, tcy + (y - tcy) * .92) for x, y in tow]

    # ---- facade: the parcel outline, edge heights as in the photos
    if lod == 0:
        for i, h in EDGE_H.items():
            p, q = ring[i], ring[(i + 1) % len(ring)]
            w = Wall(p, q, zg - 1.2, zg + h)
            L = w.L
            m.wall("brick", w, [], color=BRICKC)
            m.block("flat", w, 0, 0, L, .9, 0, .10, PLINTH)
            v = 1.5                       # dense stone banding as in the photos
            while v < h - 1.2:
                m.panel("flat", w, 0, v, L, .15, .05, STONE)
                v += .85
            m.block("flat", w, 0, h - .45, L, .45, 0, .14, TRIM)
            if h > 7:
                n_w = max(1, round(L / 4.6))
                for k in range(n_w):
                    u = (k + .5) * L / n_w
                    if L / n_w < 2.4 or i in (16,):
                        continue
                    arch_win(m, w, u - .65, 3.6, 1.3, 3.0)
            else:
                arch_win(m, w, L / 2 - .5, 1.1, 1.0, 1.9)
    else:
        for i, h in EDGE_H.items():
            p, q = ring[i], ring[(i + 1) % len(ring)]
            m.quad("brick", (*p, zg - 1.2), (*q, zg - 1.2), (*q, zg + h), (*p, zg + h), BRICKC)

    # ---- inner masses: nave drum-like body, SE wing, bell tower shaft
    if lod == 0:
        m.prism("brick", body, zg - 1.2, zg + 12.65, [], top=True, top_color=ROOF, color=BRICKC)
        m.prism("brick", wing, zg - 1.2, zg + 8.6, [], top=True, top_color=ROOF, color=BRICKC)
    else:
        m.prism("brick", body, zg - 1.2, zg + 12.65, [], top=True, top_color=ROOF, color=BRICKC)
        m.prism("brick", wing, zg - 1.2, zg + 8.6, [], top=True, top_color=ROOF, color=BRICKC)
    if lod == 0:  # stone banding on the bare nave drum above the side walls
        for i, (p, q) in enumerate(zip(body, body[1:] + body[:1])):
            w = Wall(p, q, zg - 1.2, zg + 12.65)
            v = 1.5
            while v < 13.0:
                m.panel("flat", w, 0, v, w.L, .15, .05, STONE)
                v += .85
    m.prism("brick", tow_in, zg - 1.2, zg + 11.4, [], top=True, color=BRICKC)
    if lod == 0:
        for i, (p, q) in enumerate(zip(tow_in, tow_in[1:] + tow_in[:1])):
            w = Wall(p, q, zg - 1.2, zg + 11.4)
            v = 1.6
            while v < 10.4:
                m.panel("flat", w, 0, v, w.L, .15, .05, STONE)
                v += .85

    # ---- belfry stage + dome on the tower
    m.prism("flat", tow_in, zg + 11.4, zg + 16.0, [], top=True, color=TRIM)
    if lod == 0:
        for i, (p, q) in enumerate(zip(tow_in, tow_in[1:] + tow_in[:1])):
            w = Wall(p, q, zg + 11.4, zg + 16.0)
            L = w.L
            for uc0 in ((L / 2 - 1.35, L / 2 + 1.35) if L > 5.4 else (L / 2,)):
                arch(m, "flat", w, uc0 - 1.15, .5, 2.3, 3.9, .06, BRICK2)     # tall recessed opening
                arch(m, "glass", w, uc0 - .88, .65, 1.76, 3.5, .11, GLASS)
            m.tube("flat", [(p[0], p[1], zg + 11.4), (p[0], p[1], zg + 16.0)], .16, sides=6, color=TRIM)
    dome(m, tcx, tcy, zg + 16.0, 3.0, 2.4, 14 if lod == 0 else 8)
    cross(m, tcx, tcy, zg + 18.2, 1.9)

    # ---- main dome on its arched drum over the nave
    m.prism("flat", [(bcx + (x - bcx) * .60, bcy + (y - bcy) * .60) for x, y in body],
            zg + 12.65, zg + 15.6, [], top=False, walls=True, color=TRIM)
    Rb = max(math.hypot(x - bcx, y - bcy) for x, y in body)
    m.revolve("metal", [(Rb + .12, .06), (6.65, 1.25)], (bcx, bcy, zg + 12.65), sides=19, color=ROOF)
    if lod == 0:
        Rd = 6.55
        for k in range(10):
            a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            p = (bcx + Rd * math.cos(a0), bcy + Rd * math.sin(a0))
            q = (bcx + Rd * math.cos(a1), bcy + Rd * math.sin(a1))
            w = Wall(p, q, zg + 12.65, zg + 15.6)
            arch_win(m, w, w.L / 2 - .55, .7, 1.1, 2.3)
    dome(m, bcx, bcy, zg + 15.6, 6.8, 4.6, 20 if lod == 0 else 8)
    cross(m, bcx, bcy, zg + 20.0, 2.3)

    # ---- four corner turrets with little lead domes
    for (tx, ty) in (ring[16], ring[17], ring[4], ring[9]):
        sq = 1.15
        m.prism("brick", [(tx - sq, ty - sq), (tx + sq, ty - sq), (tx + sq, ty + sq), (tx - sq, ty + sq)],
                zg - 1.2, zg + 10.4, [], top=True, color=BRICKC)
        if lod == 0:
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                m.box("flat", (tx + dx * sq, ty + dy * sq, zg + 5.2), (.30, .30, 10.4), 0, TRIM)
            v = 2.2
            while v < 9.6:
                m.prism("flat", [(tx - sq - .05, ty - sq - .05), (tx + sq + .05, ty - sq - .05),
                                 (tx + sq + .05, ty + sq + .05), (tx - sq - .05, ty + sq + .05)],
                        zg + v, zg + v + .16, [], top=False, walls=True, color=STONE)
                v += .85
        m.prism("flat", [(tx - sq - .22, ty - sq - .22), (tx + sq + .22, ty - sq - .22),
                         (tx + sq + .22, ty + sq + .22), (tx - sq - .22, ty + sq + .22)],
                zg + 10.4, zg + 10.8, [], top=True, color=TRIM)
        dome(m, tx, ty, zg + 10.8, 1.65, 1.5, 12 if lod == 0 else 6)
        cross(m, tx, ty, zg + 12.2, 1.3)

    if lod == 0:
        # ---- entrance on edge 16 (NNW): arched recess, windows, mosaic, portal
        w = Wall(ring[16], ring[17], zg - 1.2, zg + 12.6)
        uc = 7.52
        arch(m, "flat", w, uc - 3.3, .0, 6.6, 9.8, .06, TRIM)          # big arch surround
        arch(m, "flat", w, uc - 2.9, .0, 5.8, 9.3, .10, BRICK2)         # recessed field
        for du, hh in ((-1.9, 3.4), (0, 3.9), (1.9, 3.4)):
            arch_win(m, w, uc + du - .55, 5.2, 1.1, hh)
        m.block("flat", w, uc - 1.7, 3.5, 3.4, 1.5, .12, .18, TRIM)    # mosaic frame
        m.panel("flat", w, uc - 1.5, 3.7, 3.0, 1.1, .20, MOSAIC)
        m.block("metal_dark", w, uc - .10, 3.8, .20, .9, .22, .26, MOSAIC2)
        m.block("metal_dark", w, uc - .45, 4.1, .90, .22, .22, .26, MOSAIC2)
        # portal: door under its own arch, columns, hood with the name board
        arch(m, "flat", w, uc - 1.7, .0, 3.4, 4.6, .16, TRIM)
        arch(m, "door", w, uc - 1.35, .05, 2.7, 4.1, .20, DOOR)
        for du in (-1.85, 1.85):
            a, bq = w.at(uc + du, .0, .30), w.at(uc + du, 3.4, .30)
            m.tube("flat", [(a[0], a[1], zg + .05), (bq[0], bq[1], zg + 3.4)], .16, sides=8, color=TRIM)
        m.block("flat", w, uc - 2.2, 4.6, 4.4, .5, .10, .55, TRIM)     # hood
        txt = "СВЕТИ СЕДМОЧИСЛЕНИЦИ"
        h = .30
        tw = text_width(txt, h)
        m.block("flat", w, uc - tw / 2 - .35, 5.15, tw + .7, h + .35, .10, .20, BRD)
        block_text(m, w, uc - tw / 2, 5.3, txt, h, INK, .22, depth=.05)
        # steps down to the pavement
        m.block("concrete", w, uc - 3.0, -.35, 6.0, .35, 0, 1.5, PLINTH)
        m.block("concrete", w, uc - 3.4, -.70, 6.8, .35, 0, 2.1, PLINTH)

        # ---- low annexes flanking the entrance, curved lead roofs
        # (edge 16 is only 14.5 m long: keep both annexes inside the turrets)
        for u0, ln in ((1.45, 2.6), (11.0, 2.3)):
            m.block("brick", w, u0, 0, ln, 3.6, 0, 2.0, BRICKC)
            v = 1.4
            while v < 3.2:
                m.panel("flat", w, u0, v, ln, .24, 2.02, STONE)
                v += 1.5
            arch_win(m, w, u0 + ln / 2 - .5, 1.1, 1.0, 2.0)
            a = np.linspace(-.85, .85, 9)
            R = 2.4
            prof = [(R * math.sin(t), 3.6 + R * math.cos(t) - R * math.cos(.85)) for t in a]
            pa = w.at(u0 - .3, 0, 2.0)
            pb = w.at(u0 + ln + .3, 0, 2.0)
            m.sweep("metal", prof, [pa, pb], z=zg, closed=False, color=ROOF)