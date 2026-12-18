"""СБАЛДБ „Проф. Иван Митев“ (Lagera, бул. Акад. Иван Евстратиев Гешов 11).

A 5-storey socialist-era specialised hospital (1970s): a 49.6 m bar at ~16 deg to
the boulevard with stair-block notches at the east end, eaves 15.2 m above the
ground, flat roof with parapet. Cream sun-faded plaster above a tall dusty stone
plinth, white trim: string courses at every floor line, a taller ground storey
with 2.1 m windows, upper floors with a regular ~3.3 m bay grid and mixed frame
types, a stone-surround main portal with recessed teal double doors, a
cantilevered canopy, a flush landing at the near-level ground, an off-white
name board with dark-red block Cyrillic "СБАЛДБ / ПРОФ. ИВАН МИТЕВ" over the
door, the hospital name again in big dark-red letters on the white parapet
fascia above the roofline (Pirogov-hospital style), a red cross by the door and
the house number "11"; a plain side door on the north front.

Params: wall_color, accent (sign letters), roof_color."""
import math
from ks import Wall, Opening, ground, rng
from parts.windows import window, GLASS
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe, wall_lamp
from arch.utility import _Shim

WALL = "#d9d0b6"          # cream sun-faded plaster
PLINTH = "#8f897b"        # dusty stone plinth
TRIM = "#eae6d8"          # white cornice / portal surround / string course
BOARD = "#e9e6d8"         # off-white name board
SIGN = "#7e3038"          # muted dark-red sign letters
RED = "#a4343c"           # muted red cross
WHITE = "#eceadb"
DOOR = "#3d5a63"          # dark teal door leaves
DGASS = "#5a6a76"         # door glazing, a shade darker than window glass
INK = "#2a2d33"
ROOF = "#5a5955"          # grey weathered bitumen
STEP = "#aca89e"
CANOPY = "#b5b1a8"
METAL = "#6f7478"
GH = 3.4                  # ground-storey height, m
TOPH = 1.60               # top-floor window height (clears the cornice)
LINES = ("СБАЛДБ", "ПРОФ. ИВАН МИТЕВ")
H1, H2 = .40, .28         # letter heights of the two sign lines
V1, V2 = 4.22, 3.82       # sign line heights above the floor (long name on top)
FASCIA = "СБАЛДБ ПРОФ. ИВАН МИТЕВ"   # one line, big letters on the parapet fascia
FH = .36                  # height of the fascia letters
BW, BH = 3.9, 1.12        # name board width / height
HOUSE = "11"
MAIN_EDGE, SIDE_EDGE = 5, 11


# ---------------------------------------------------------------- block letters
# glyphs on a 5 x 7 unit grid (baseline y=0), stroke 1; a stroke is a rect
# (x0,y0,x1,y1) or a list of 3-4 CCW points. All letters share the ADV advance.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7),
          [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "0": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "1": [(2, 0, 3, 7), [(2, 5.6), (2, 7), (0.8, 5.8)]],
    "5": [(0, 6, 5, 7), (0, 3, 1, 6), (1, 3, 4, 4), (4, 0, 5, 3), (1, 0, 4, 1)],
    ".": [(0, 0, 1.2, 1.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else 2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left of the text."""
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
        x += sc * (3.0 if ch == " " else 2.6 if ch == "." else ADV)
    return x - u


def red_cross(m, w, u, v, s=.8, n0=.03, n1=.08):
    """White panel with a muted red cross; u, v = centre."""
    m.panel("flat", w, u - s / 2, v - s / 2, s, s, n0, WHITE)
    m.block("flat", w, u - .11 * s, v - .32 * s, .22 * s, .64 * s, n0 + .015, n1, RED)
    m.block("flat", w, u - .32 * s, v - .11 * s, .64 * s, .22 * s, n0 + .015, n1, RED)


def _runs(L, cuts):
    """Wall length split by cut zones [(c0, c1)], as [(u0, u1), ...]."""
    segs = [(0.0, L)]
    for (c0, c1) in cuts:
        out = []
        for (a0, a1) in segs:
            if c1 <= a0 or c0 >= a1:
                out.append((a0, a1))
            else:
                if c0 - a0 > .3:
                    out.append((a0, c0))
                if a1 - c1 > .3:
                    out.append((c1, a1))
        segs = out
    return segs


# ---------------------------------------------------------------- entrance kit
def _steps(m, w, u, ww, gw, lod):
    """Steps (or a landing when the ground is flush) from ground up to floor level."""
    p = w.at(u, 0, 1.2)
    d = gw - (ground(p[0], p[1]) - w.z0)              # floor-to-ground drop, m
    if d < .06:
        m.block("concrete", w, u - ww / 2 - .2, gw - .10, ww + .4, .14, 0, 1.45, STEP)
        return
    if lod:
        m.block("concrete", w, u - ww / 2 - .2, gw - d - .1, ww + .4, d + .12, 0, 1.4, STEP)
        return
    nst = max(2, math.ceil(d / .17))
    h = d / nst
    t = .34
    for k in range(nst):                              # k=0: top tread nearest the door
        vt = gw - (k + 1) * h
        wd = ww + .5 - .22 * k
        m.block("concrete", w, u - wd / 2, gw - d - .12, wd, vt - (gw - d - .12),
                k * t, (k + 1) * t, STEP)


def _portal(m, w, u, gw, lod, P):
    """Main entrance: stone surround, recessed doors, canopy, name board, cross, plate."""
    ac = P.get("accent") or SIGN
    if lod == 2:
        return
    if lod == 1:
        m.panel("door", w, u - 1.45, gw + .02, 2.9, 2.70, .03, DOOR)
        m.block("concrete", w, u - 2.30, gw + 3.36, 4.60, .14, 0, 2.05, CANOPY)
        m.block("flat", w, u - BW / 2, gw + 3.66, BW, BH, .02, .09, BOARD)
        sign_text(m, w, u - sign_width(LINES[0], H1) / 2, gw + V1, H1, LINES[0], ac)
        sign_text(m, w, u - sign_width(LINES[1], H2) / 2, gw + V2, H2, LINES[1], ac)
        red_cross(m, w, u - 2.75, gw + 1.90)
        m.block("plastic", w, u + 1.95, gw + 1.50, .58, .42, .02, .06, WHITE)
        sign_text(m, w, u + 2.035, gw + 1.59, .24, HOUSE, INK, n=.07)
        _steps(m, w, u, 3.0, gw, lod)
        return
    # ---- lod 0
    m.block("stone", w, u - 1.86, gw, .36, 3.30, 0, .15, TRIM)               # jambs
    m.block("stone", w, u + 1.50, gw, .36, 3.30, 0, .15, TRIM)
    m.block("stone", w, u - 1.86, gw + 3.00, 3.72, .30, 0, .15, TRIM)        # lintel
    for s in (-1, 1):                                                         # door leaves
        m.panel("door", w, u + (s * 1.10 if s > 0 else -1.10), gw + .04, 1.05, 2.46, -.14, DOOR)
        m.panel("glass", w, u + (s * 1.00 if s > 0 else -1.00), gw + 1.30, .85, 1.08, -.13, DGASS)
        m.panel("glass", w, u + (s * 1.42 if s > 0 else -1.42), gw + .04, .28, 2.46, -.13, DGASS)
    m.panel("glass", w, u - 1.42, gw + 2.56, 2.84, .16, -.14, DGASS)          # transom
    m.block("concrete", w, u - 2.30, gw + 3.36, 4.60, .14, 0, 2.05, CANOPY)   # canopy
    m.block("metal_dark", w, u - 2.30, gw + 3.34, 4.60, .18, 1.95, 2.07, METAL)
    m.block("flat", w, u - BW / 2, gw + 3.66, BW, BH, .02, .09, BOARD)        # name board
    sign_text(m, w, u - sign_width(LINES[0], H1) / 2, gw + V1, H1, LINES[0], ac)
    sign_text(m, w, u - sign_width(LINES[1], H2) / 2, gw + V2, H2, LINES[1], ac)
    red_cross(m, w, u - 2.75, gw + 1.90)
    m.block("plastic", w, u + 1.95, gw + 1.50, .58, .42, .02, .06, WHITE)     # house plate
    sign_text(m, w, u + 2.035, gw + 1.59, .24, HOUSE, INK, n=.07)
    for s in (-1, 1):                                                         # wall lamps
        wall_lamp(m, w, u + s * 2.62, gw + 2.72, rng("w138lamp", s), lod=0)
    _steps(m, w, u, 3.0, gw, lod)


def _side_door(m, w, u, gw, lod):
    if lod == 2:
        return
    if lod == 1:
        m.panel("door", w, u - .82, gw + .02, 1.64, 2.46, .03, DOOR)
        m.block("concrete", w, u - 1.15, gw + 2.80, 2.30, .12, 0, 1.25, CANOPY)
        _steps(m, w, u, 1.7, gw, lod)
        return
    m.block("stone", w, u - 1.07, gw, .22, 2.72, 0, .11, TRIM)
    m.block("stone", w, u + .85, gw, .22, 2.72, 0, .11, TRIM)
    m.block("stone", w, u - 1.07, gw + 2.50, 2.14, .22, 0, .11, TRIM)
    m.panel("door", w, u - .80, gw + .03, 1.60, 2.44, -.12, DOOR)
    m.panel("glass", w, u - .68, gw + 1.45, 1.36, .90, -.11, DGASS)
    m.block("concrete", w, u - 1.15, gw + 2.80, 2.30, .12, 0, 1.25, CANOPY)
    _steps(m, w, u, 1.7, gw, lod)


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    gw, H = zg - z0, z1 - z0
    levels = int(P.get("levels") or b.levels or 5)
    stu = (z1 - zg - GH) / max(1, levels - 1)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    party = {e["i"]: e["party"] > .5 for e in (b.edges or [])}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        main = (i == MAIN_EDGE)
        side = (i == SIDE_EDGE)
        if w.L < 4.0 or party.get(i):                  # notch returns and party walls: blank
            m.wall("flat" if lod else "plaster", w, color=wc)
            if w.L >= 1.2:
                m.block("concrete", w, 0, 0, w.L, gw + .55, 0, .05, PLINTH)
                m.block("plaster", w, 0, H - .40, w.L, .18, 0, .08, TRIM)
                m.block("plaster", w, 0, H, w.L, .44, -.16, .24, TRIM)   # parapet fascia
            continue

        n = max(1, round(w.L / 3.3))
        pitch = w.L / n
        u_c = w.L / 2
        ww = min(1.7, pitch - 1.3)
        ops, fills = [], []
        if main:
            ops.append(Opening(u_c - 1.5, gw, 3.0, 2.75, .18))
        if side:
            ops.append(Opening(u_c - .85, gw, 1.7, 2.5, .16))
        for k in range(n):                                            # ground storey
            cu = (k + .5) * pitch
            if main and abs(cu - u_c) < 4.4:
                continue
            if side and abs(cu - u_c) < 2.3:
                continue
            ops.append(Opening(cu - ww / 2, gw + .72, ww, 2.10, .18))
            fills.append((cu - ww / 2, gw + .72, ww, 2.10, 0, k))
        for f in range(1, levels):                                    # upper floors
            base = gw + GH + (f - 1) * stu
            hh = TOPH if f == levels - 1 else 1.95
            for k in range(n):
                cu = (k + .5) * pitch
                if main and f == 1 and abs(cu - u_c) < 2.3:
                    continue
                ops.append(Opening(cu - ww / 2, base + .92, ww, hh, .18))
                fills.append((cu - ww / 2, base + .92, ww, hh, f, k))

        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else [], wc)

        if lod == 0:
            for (u, v, wd_, hh, f, k) in fills:
                p = rng(b["id"], "wst", i, k, f).random()   # mixed frame types, like real blocks
                st = "dark" if p < .08 else "old" if p < .15 else "brown" if p < .21 else "white"
                window(m, w, u, v, wd_, hh, 0, st, rng(b["id"], "win", i, k, f),
                       sill=True, depth=.16)
                if f and rng(b["id"], "ac", i, k, f).random() < .28:
                    ac_unit(m, w, u + wd_ / 2 - .35, v - .72, rng(b["id"], "acx", i, k, f), lod=0)
        else:
            if n > 8:                                                 # glass strips per floor
                for f in range(levels):
                    fl = sorted((u, v, wd_, hh) for (u, v, wd_, hh, ff, kk) in fills if ff == f)
                    run = []
                    for it in fl + [None]:
                        if run and (it is None or it[0] - (run[-1][0] + run[-1][2]) > 2.5):
                            u0 = min(a for a, _, _, _ in run)
                            m.panel("glass", w, u0, run[0][1],
                                    max(a + c for a, _, c, _ in run) - u0, run[0][3], .02, GLASS)
                            run = []
                        if it:
                            run.append(it)
            else:
                for (u, v, wd_, hh, f, k) in fills:
                    m.panel("glass", w, u, v, wd_, hh, .02, GLASS)

        # ---- trim: taller plinth, string courses, cornice, parapet fascia band
        cuts = ([(u_c - 2.7, u_c + 2.7)] if main else []) + ([(u_c - 1.3, u_c + 1.3)] if side else [])
        for (a0, a1) in _runs(w.L, cuts):
            m.block("concrete", w, a0, 0, a1 - a0, gw + .55, 0, .05, PLINTH)
            for f in range(1, levels):                     # string course at each floor line
                m.block("plaster", w, a0, gw + GH + (f - 1) * stu - .16, a1 - a0, .12, 0, .06, TRIM)
        m.block("plaster", w, 0, H - .40, w.L, .18, 0, .08, TRIM)     # cornice
        m.block("plaster", w, 0, H, w.L, .44, -.16, .24, TRIM)        # parapet fascia band
        if w.L > 10:
            for u in (.25, w.L - .25):
                downpipe(m, w, u, .1, H - .3, lod=lod)

        if main:
            _portal(m, w, u_c, gw, lod, P)
            if lod <= 1:                                   # name in big letters on the fascia
                sign_text(m, w, u_c - sign_width(FASCIA, FH) / 2, H + .04, FH, FASCIA,
                          P.get("accent") or SIGN, n=.26)
        if side:
            _side_door(m, w, u_c, gw, lod)

    # ---- flat roof with parapet, stair house and rooftop kit
    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.5, color=rc, details=True)