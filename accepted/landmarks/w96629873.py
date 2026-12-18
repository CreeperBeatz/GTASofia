"""Център за градска мобилност (Sofia Urban Mobility Center), бул. Княгиня Мария Луиза 84.

An early-20th-century neoclassical villa (two storeys, eaves 7.5 m) on the boulevard:
pale sun-faded white plaster on the street facade, dusty ochre on the court sides,
white pilaster strips and surrounds between the bays, a tall ground storey with
wrought-iron guarded windows, an upper storey with round-arched (segmental) heads,
string course and deep cornice, a low hipped red-tile roof with two brick chimneys,
a rusticated stone portal with segmental pediment at the centre of the street
front, and the white "ЦЕНТЪР ЗА ГРАДСКА МОБИЛНОСТ" letters with the blue logo plate
on a metal frame above the cornice.

Params: wall_color (street facade), wall_color2 (sides), roof_color, accent (sign blue)."""
import math
from ks import Wall, Opening, ground, rng
from parts.windows import window, GLASS
from parts.roofs import pitched_roof
from parts.clutter import ac_unit, downpipe

WALL = "#dadad1"            # street facade: cool sun-faded white plaster
WALL2 = "#d2b478"           # court sides: dusty ochre plaster
TRIM = "#e9e6da"            # white pilasters, surrounds, cornice
STONE = "#cfc7b3"           # portal surround (slightly warmer stone plaster)
PLINTH = "#a29b8d"
ROOF = "#91492f"            # muted red tile
DOOR = "#47524a"            # dark grey-green leaves
DGASS = "#5b6b78"
IRON = "#33363a"            # window guards
BLUE = "#1c55a0"            # mobility-center logo plate
WHITE = "#edeade"           # sign letters
METAL = "#5c5f63"
STEP = "#aca89e"

GWL = .85                   # ground-storey sill above floor level
GHG = 2.15                  # ground window height
COURSE = 3.25               # string-course level above floor level
VSU = 3.95                  # upper-storey sill
HUG = 2.35                  # upper window height
CORN = .42                  # cornice height
POR_W = 4.4                 # portal width (slab)
DOO_W = 2.3                 # portal opening width
DOO_H = 2.9
BG_LINES = ("ЦЕНТЪР ЗА ГРАДСКА", "МОБИЛНОСТ")
RU_LINES = ("URBAN", "MOBILITY", "CENTER")
H_BG, H_RU = .55, .26
LOGO = 1.5                  # logo plate side
NSIG = -1.15                # sign plane, m inwards from the street wall


# ---------------------------------------------------------------- block letters (from the SBAЛ landmark)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "З": [(1, 5.9, 4, 7), (0, 4.4, 1, 5.9), (4, 3.9, 5, 5.9), (1, 3, 4, 4.1),
          (4, 1.1, 5, 3), (1, 0, 4, 1.1), (0, 1.1, 1, 2.6)],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7),
          [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ъ": [(0, 5.6, 2.4, 6.8), (2.4, 0, 3.4, 7), (3.4, 0, 5.2, 1.1),
          (4.2, 1.1, 5.2, 2.4), (3.4, 2.4, 5.2, 3.5)],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 5, 1), (3.8, -1.4, 4.8, .8)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "U": [(0, 1, 1, 7), (4, 1, 5, 7), (1, 0, 4, 1)],
    "Y": [[(0, 7), (1.2, 7), (3, 3.4), (1.8, 3.4)], [(3.8, 7), (5, 7), (3.2, 3.4), (2, 3.4)], (2, 0, 3, 3.6)],
    "I": [(2, 0, 3, 7)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Block Cyrillic/Latin letters, flat, on a wall at offset n. u, v = lower-left."""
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
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def logo_plate(m, w, u, v, s, n0, n1):
    """Blue rounded-square plate with the white open-C mark; u, v = lower-left."""
    m.block("plastic", w, u, v, s, s, n0, n1, BLUE)
    cx, cy = u + s / 2, v + s / 2
    r0, r1 = .30 * s, .46 * s
    k = 8
    a0, a1 = math.radians(38), math.radians(322)
    for i in range(k):
        t0 = a0 + (a1 - a0) * i / k
        t1 = a0 + (a1 - a0) * (i + 1) / k
        p = lambda t, rr: (cx + rr * math.cos(t), cy + rr * math.sin(t))
        m.quad("plastic", w.at(*p(t0, r0), n1 + .02), w.at(*p(t1, r0), n1 + .02),
               w.at(*p(t1, r1), n1 + .02), w.at(*p(t0, r1), n1 + .02), WHITE)


# ---------------------------------------------------------------- arched window heads
def _arc_pts(u, v, r, k=6):
    return [(u + r - r * math.cos(math.pi * i / k), v + r * math.sin(math.pi * i / k)) for i in range(k + 1)]


def _fan(m, w, cu, v, r, n, color, k=7):
    """Filled semicircle fan (triangles) on wall w; centre (cu, v), radius r."""
    pts = _arc_pts(cu - r, v, r, k)
    for i in range(k):
        m.tri("glass", [w.at(cu, v, n), w.at(*pts[i + 1], n), w.at(*pts[i], n)], None, color)


def arch_head(m, w, u, v, ww, color):
    """Round-arch head above a window: wall-coloured spandrels, recessed glass fan,
    white band and keystone. u, v = lower-left of the ARCH zone, ww = opening width."""
    r = ww / 2
    cu, top = u + r, v + r
    _fan(m, w, cu, v, r - .04, -.06, DGASS)
    # spandrels: wall colour above the arc, up to the corners of the cut rectangle
    pts2 = _arc_pts(u, v, r + .01)
    for side in (0, 1):
        Q = []
        for i in range(6):
            x0, y0 = pts2[i] if side == 0 else pts2[5 - i]
            x1, y1 = pts2[i + 1] if side == 0 else pts2[4 - i]
            ya = max(y0, y1)
            Q.append(((x0, ya), (x1, ya), (x1, y1), (x0, y0)))
        for q in Q:
            m.quad("plaster", w.at(*q[0], .012), w.at(*q[1], .012), w.at(*q[2], .012), w.at(*q[3], .012), color)
    # white band around the arch + keystone (slim: the glass reads to the arch)
    for i in range(6):
        t0, t1 = math.pi * i / 6, math.pi * (i + 1) / 6
        p = lambda t, rr: (cu - rr * math.cos(t), v + rr * math.sin(t))
        for n0, n1 in ((.012, .06),):
            m.quad("plaster", w.at(*p(t0, r - .02), n1), w.at(*p(t1, r - .02), n1),
                   w.at(*p(t1, r + .09), n1), w.at(*p(t0, r + .09), n1), TRIM)
    m.block("plaster", w, cu - .09, v + r - .04, .18, .24, .012, .07, TRIM)     # keystone


def guard(m, w, u, v, ww, hh, n=.10):
    """Wrought-iron window guard: frame, vertical bars, two rails."""
    m.panel("metal_dark", w, u - .02, v - .02, ww + .04, .05, n, IRON)
    m.panel("metal_dark", w, u - .02, v + hh - .03, ww + .04, .05, n, IRON)
    k = max(3, int(ww / .16))
    for i in range(1, k):
        x = u + ww * i / k
        m.panel("metal_dark", w, x - .018, v, .036, hh, n, IRON)
    for y in (v + hh * .33, v + hh * .66):
        m.panel("metal_dark", w, u, y - .022, ww, .044, n, IRON)


# ---------------------------------------------------------------- steps
def _steps(m, w, u, ww, gw, lod):
    p = w.at(u, 0, 1.2)
    d = gw - (ground(p[0], p[1]) - w.z0)
    if d < .06:
        m.block("concrete", w, u - ww / 2 - .2, gw - .10, ww + .4, .14, 0, 1.45, STEP)
        return
    if lod:
        m.block("concrete", w, u - ww / 2 - .2, gw - d - .1, ww + .4, d + .12, 0, 1.4, STEP)
        return
    nst = max(2, math.ceil(d / .17))
    h = d / nst
    t = .34
    for k in range(nst):
        vt = gw - (k + 1) * h
        wd = ww + .5 - .22 * k
        m.block("concrete", w, u - wd / 2, gw - d - .12, wd, vt - (gw - d - .12),
                k * t, (k + 1) * t, STEP)


# ---------------------------------------------------------------- portal
def _portal(m, w, u, gw, lod, P):
    """Rusticated stone portal, segmental pediment, recessed double door."""
    ac = P.get("accent") or BLUE
    if lod == 2:
        return
    if lod == 1:
        m.block("stone", w, u - POR_W / 2, gw, POR_W, 3.55, 0, .10, STONE)
        m.block("stone", w, u - POR_W / 2 - .2, gw + 3.15, POR_W + .4, .40, 0, .20, STONE)
        m.block("stone", w, u - .55, gw + 3.55, 1.1, .55, 0, .14, STONE)
        m.panel("door", w, u - DOO_W / 2 + .1, gw + .02, DOO_W - .2, 2.5, .03, DOOR)
        m.panel("glass", w, u - DOO_W / 2 + .25, gw + 2.55, DOO_W - .5, .32, .04, DGASS)
        _steps(m, w, u, 3.2, gw, lod)
        return
    # ---- lod 0
    m.block("plaster", w, u - POR_W / 2, gw, POR_W / 2 - DOO_W / 2, 3.18, 0, .09, STONE)  # surround slabs
    m.block("plaster", w, u + DOO_W / 2, gw, POR_W / 2 - DOO_W / 2, 3.18, 0, .09, STONE)
    m.block("plaster", w, u - DOO_W / 2, gw + DOO_H, DOO_W, 3.18 - DOO_H, 0, .09, STONE)       # over the door
    for s in (-1, 1):                                                            # pilasters
        x = u + (s * (POR_W / 2 - .30) - .225 if s > 0 else -POR_W / 2 + .075)
        m.block("plaster", w, x, gw, .45, 2.95, 0, .16, STONE)
        m.block("plaster", w, x - .06, gw + 2.95, .57, .20, 0, .20, STONE)         # capital
    m.block("plaster", w, u - POR_W / 2 - .18, gw + 3.18, POR_W + .36, .40, 0, .22, STONE)  # entablature
    # segmental pediment: shallow arc whose ends sit on the entablature top
    rise, s = .60, POR_W / 2 + .18
    R = (s * s + rise * rise) / (2 * rise)
    vc = gw + 3.58 + rise - R
    t0a = math.acos(min(1.0, s / R))
    for i in range(8):
        t0 = t0a + (math.pi - 2 * t0a) * i / 8
        t1 = t0a + (math.pi - 2 * t0a) * (i + 1) / 8
        p = lambda t, rr: (u - rr * math.cos(t), vc + rr * math.sin(t))
        m.quad("plaster", w.at(*p(t0, R), .20), w.at(*p(t1, R), .20),
               w.at(*p(t1, R + .26), .20), w.at(*p(t0, R + .26), .20), STONE)
    m.block("plaster", w, u - .38, gw + 3.62, .76, .52, .02, .14, "#c4bba6")       # relief plaque
    # opening: door leaves, mullion, transom
    m.panel("door", w, u - DOO_W / 2 + .06, gw + .03, DOO_W / 2 - .09, 2.42, -.16, DOOR)
    m.panel("door", w, u + .03, gw + .03, DOO_W / 2 - .09, 2.42, -.16, DOOR)
    m.panel("glass", w, u - DOO_W / 2 + .18, gw + 1.35, DOO_W / 2 - .33, .95, -.15, DGASS)
    m.panel("glass", w, u + .15, gw + 1.35, DOO_W / 2 - .33, .95, -.15, DGASS)
    m.block("plaster", w, u - DOO_W / 2, gw + 2.50, DOO_W, .40, -.20, .0, STONE)   # transom bar
    m.panel("glass", w, u - DOO_W / 2 + .06, gw + 2.56, DOO_W - .12, .30, -.15, DGASS)
    _steps(m, w, u, 3.2, gw, lod)


# ---------------------------------------------------------------- rooftop sign
def _roof_sign(m, w, L, H, lod, P):
    """Name letters + blue logo plate on a dark metal frame above the cornice,
    set left of the portal like in the photo."""
    ac = P.get("accent") or BLUE
    v0 = H + 1.02                                                  # letter baseline (above the eave rail)
    wb = sign_width(BG_LINES[0], H_BG)
    wr = sign_width("MOBILITY", H_RU)
    gap = .55
    x_bg = .55 * L - wb                                            # Cyrillic block, right edge near the portal
    x_logo = x_bg - gap - LOGO
    x_ru = x_logo - gap - wr
    v_top = v0 + (len(BG_LINES) - 1) * (H_BG + .22) + H_BG
    posts = (x_ru - .3, x_logo + LOGO / 2, x_bg + wb + .3)
    if lod == 0:
        for x in posts:                                            # frame
            m.block("metal_dark", w, x - .035, H - .30, .07, v_top - H + .55, NSIG - .04, NSIG + .04, METAL)
        m.block("metal_dark", w, x_ru - .35, v0 - .28, (x_bg + wb + .4) - (x_ru - .35), .06,
                NSIG - .03, NSIG + .03, METAL)
        m.block("metal_dark", w, x_ru - .35, v_top + .12, (x_bg + wb + .4) - (x_ru - .35), .06,
                NSIG - .03, NSIG + .03, METAL)
    for i, s in enumerate(BG_LINES):                               # big Cyrillic lines, line 0 on top
        vv = v0 + (len(BG_LINES) - 1 - i) * (H_BG + .22)
        sign_text(m, w, x_bg if i == 0 else x_bg + (wb - sign_width(s, H_BG)) / 2,
                  vv, H_BG, s, WHITE, n=NSIG + .07)
    for i, s in enumerate(RU_LINES):                               # small English lines, line 0 on top
        sign_text(m, w, x_ru, v0 + (len(RU_LINES) - 1 - i) * (H_RU + .10) - H_RU, H_RU, s, WHITE, n=NSIG + .07)
    logo_plate(m, w, x_logo, v0 - .12, LOGO, NSIG + .02, NSIG + .10)


# ---------------------------------------------------------------- eave walkway rail
def _eave_rail(m, w, L, H):
    """Slim metal railing along the front cornice, in front of the roof (photo 1)."""
    n = max(1, round(L / 1.7))
    for k in range(n + 1):
        x = L * k / n
        m.block("metal_dark", w, x - .025, H, .05, .95, .02, .07, METAL)
    for z in (H + .47, H + .89):
        m.block("metal_dark", w, 0, z, L, .045, .02, .07, METAL)


# ---------------------------------------------------------------- roof carrier
class _RoofShim:
    """Convex-hull carrier for the roof solver: pitched_roof mis-builds hip ridges
    across the concave notch of this outline (stray diagonal bands)."""
    def __init__(s, ring):
        from shapely.geometry import Polygon
        s.ring = [tuple(c[:2]) for c in Polygon(ring).convex_hull.exterior.coords][:-1]
        s.holes = []
        s.area = 580.
        xs = [p[0] for p in s.ring]; ys = [p[1] for p in s.ring]
        s.box = (max(xs) - min(xs), max(ys) - min(ys))


# ---------------------------------------------------------------- chimneys
def _brick_chimneys(m, w, L, H, z1):
    """Two chunky brick chimneys with twin flue pots on the ridge (photo 1)."""
    BRICKC = "#9c5a44"
    for u in (.60 * L, .715 * L):                                   # just right of the sign block (photo 1)
        m.block("brick", w, u - .55, H + 1.0, 1.1, 5.4, -9.2, -7.8, BRICKC)   # shaft, sunk into the roof
        m.block("brick", w, u - .63, H + 6.4, 1.26, .14, -9.3, -7.7, "#8d7f70")  # cap
        for s in (-1, 1):
            m.block("brick", w, u + s * .30 - .14, H + 6.54, .28, .46, -8.9, -8.2, BRICKC)  # pots


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    gw, H = zg - z0, z1 - z0
    wc = P.get("wall_color") or WALL
    wc2 = P.get("wall_color2") or WALL2
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    n_front = 0
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        L = w.L
        if L < 1.2:
            m.wall("flat", w, color=wc2)
            continue
        front = (i == 0)
        col = wc if front else wc2
        n = max(1, round(L / 3.3)) if L >= 3 else 1
        pitch = L / n
        ww = min(1.5, pitch - 1.8)
        u_c = L / 2
        ops, holes_list = [], []

        if front:                                                   # portal zone
            kc = [k for k in range(n) if abs((k + .5) * pitch - u_c) < pitch * 1.05]
            ops.append(Opening(u_c - DOO_W / 2, gw, DOO_W, DOO_H, .18))
        else:
            kc = []
        for k in range(n):                                          # ground storey
            if k in kc:
                continue
            cu = (k + .5) * pitch
            ops.append(Opening(cu - ww / 2, gw + GWL, ww, GHG, .18))
            holes_list.append((cu - ww / 2, gw + GWL, ww, GHG, 0, k))
        for k in range(n):                                          # upper storey, round-arched
            if k in kc:
                continue
            cu = (k + .5) * pitch
            v0 = gw + VSU
            ops.append(Opening(cu - ww / 2, v0, ww, HUG + ww / 2, .18))
            holes_list.append((cu - ww / 2, v0, ww, HUG, 1, k))

        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else [], col)

        if lod == 0:
            for (u, v, wdw, hh, f, k) in holes_list:
                window(m, w, u, v, wdw, hh, 0, "white", rng(b["id"], "win", i, k, f), sill=True, depth=.14,
                       blind=False)
                if f:
                    arch_head(m, w, u, v + hh, wdw, col)
                else:
                    guard(m, w, u, v, wdw, hh)
                if f and rng(b["id"], "ac", i, k).random() < .30:
                    ac_unit(m, w, u + wdw / 2 - .38, v - .78, rng(b["id"], "acx", i, k), lod=0)
        else:
            for (u, v, wdw, hh, f, k) in holes_list:
                m.panel("glass", w, u, v, wdw, hh, .02, GLASS)
                if f:
                    _fan(m, w, u + wdw / 2, v + hh, wdw / 2, .02, GLASS, 4)

        # ---- trim: plinth, string course, pilaster strips, cornice
        m.block("concrete", w, 0, 0, L, gw + .42, 0, .05, PLINTH)
        m.block("plaster", w, 0, gw + COURSE, L, .22, 0, .08, TRIM)
        if not front and pitch >= 2.4:                              # white pilasters on ochre walls
            for k in range(1, n):
                x = k * pitch
                m.block("plaster", w, x - .27, gw + .42, .54, H - .42 - CORN - (gw + .42), 0, .05, TRIM)
        m.block("plaster", w, 0, H - CORN, L, CORN, 0, .17, TRIM)   # cornice
        if L > 12:
            for u in (.3, L - .3):
                downpipe(m, w, u, .1, H - .4, lod=lod)

        if front:
            _portal(m, w, u_c, gw, lod, P)
            if lod <= 1:
                _roof_sign(m, w, L, H, lod, P)
            if lod == 0:
                _eave_rail(m, w, L, H)

    pitched_roof(m, _RoofShim(ring), z1, lod, r, "hipped", 24, .45, rc, chimneys=0)
    if lod == 0:
        w0 = Wall(ring[0], ring[1], z0, z1)
        _brick_chimneys(m, w0, w0.L, H, z1)