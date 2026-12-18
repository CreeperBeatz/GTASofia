"""Факултет по журналистика и масова комуникация, Моск. 49 / краище Врабча - бул. Васил Левски.

A five-storey inter-war/ socialist-era institutional slab of the Sofia University:
sun-faded pale plaster, a regular grid of recessed rectangular windows with
concrete surrounds and sills, thin string courses at the floor lines, a stone
plinth, and a flat roof read as a deep parapet with a coping. The long north
front (76.5 m, "Врабча") carries the main rhythm and the library portal; the
east front on бул. Васил Левски carries the monumental entrance with its canopy
and the gold-free dark-blue name sign above.

Params: wall_color, roof_color, accent (sign letters)."""
import math
import numpy as np
from shapely.geometry import Polygon as SPoly
from ks import Wall, rng
from arch.utility import _ccw, _tint, walls

PLASTER = "#d8d1c0"        # sun-faded pale plaster
PLINTH = "#b6ad9b"         # stone plinth
TRIM = "#e9e3d3"           # window surrounds, string courses
GLASS = "#39423f"          # grey-green glass
CONC = "#c9c2b0"           # concrete copings, sills
ROOFG = "#8f8878"          # gravel ballast on the flat roof
DOOR = "#2c3136"           # entrance recess
METAL = "#4a4d50"
SIGNC = "#2b3a4e"          # dark-blue institutional letters

BAY = 3.3                  # window bay spacing
WLVL = 5                   # storeys (osm_levels)
WD = 1.7                   # window width
WH = 1.95                  # window height
SILL = 0.85                # sill above floor line
PAR = 0.9                  # parapet above the eaves
SIGN = "ФАКУЛЕТ ПО ЖУРНАЛИСТИКА И МАСОВА КОМУНИКАЦИЯ"

# ---- block Cyrillic letters (self-contained, 5 x 7 grid)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 2.6, 4, 3.6)],
    "В": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 0, 4.6, 1), (0, 3.2, 4.2, 4.2), (4, 3.6, 5, 6.8), (4, 0.2, 5, 3.4)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(.3, 1.2, 1.3, 7), (3.7, 1.2, 4.7, 7), (.3, 6, 4.7, 7), (0, 0, 5, 1.2)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (1, 3, 4, 4)],
    "Ж": [(0, 0, 1, 7), (2.25, 0, 2.75, 7), (4, 0, 5, 7), (0, 3.2, 5, 3.9)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 3.6), (2.1, 3.6), (5, 7), (3.9, 7)], [(1, 3.4), (2.1, 3.4), (5, 0), (3.9, 0)]],
    "Л": [[(0, 0), (.9, 0), (1.7, 7), (.8, 7)], [(4.1, 0), (5, 0), (4.1, 7), (3.2, 7)], (.4, 5.9, 4.6, 7)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.8, 7), (1.6, 7), (2.75, 2), (2.25, 2)],
          [(3.4, 7), (4.2, 7), (2.75, 2), (3.25, 2)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 3.6, 5, 7), (1, 3.6, 4, 4.6)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 3.4), (1.0, 3.4), (2.3, 7), (1.3, 7)], (4, 0, 5, 7), (1.6, 3.0, 4, 4.0)],
    "Ф": [(0, 1, 1, 6), (4, 1, 5, 6), (0, 5, 5, 6), (0, 1, 5, 2), (2.25, 0, 2.75, 7)],
    "Ц": [(0, 0, 1, 7), (0, 6, 5, 7), (4, -0.9, 5, 7)],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (0, 3.6, 1, 7), (1, 3.6, 4, 4.6),
          [(0, 0), (1, 0), (1.7, 3.6), (.7, 3.6)]],
}
ADV = 6.2


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters flat on wall w at offset n; u, v = lower-left."""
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
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.2 if ch == " " else ADV)
    return x - u


def sign_width(s, h):
    return sum(3.2 if c == " " else ADV for c in s) * h / 7.0


def band(m, w, v0, v1, n0, n1, color, u0=None, u1=None, mat="plaster"):
    u0 = 0.0 if u0 is None else u0
    u1 = w.L if u1 is None else u1
    if u1 - u0 < .05 or v1 - v0 < .02:
        return
    m.block(mat, w, u0, v0, u1 - u0, v1 - v0, n0, n1, color)


def win(m, w, uc, v0, wd, hh, lod, rr):
    """Recessed rectangular window with concrete surround and sill."""
    u0 = uc - wd / 2
    m.panel("glass", w, u0, v0, wd, hh, .06, _tint(GLASS, .9 + .18 * rr.random()))
    if lod:
        return
    f = .14
    m.block("plaster", w, u0 - f, v0 - .08, wd + 2 * f, .10, .04, .12, TRIM)        # head
    for uu in (u0 - f, u0 + wd):
        m.block("plaster", w, uu, v0, f, hh, .04, .12, TRIM)                        # jambs
    m.block("concrete", w, u0 - f - .04, v0 - .16, wd + 2 * f + .08, .10, .04, .16, CONC)   # sill
    m.block("plaster", w, uc - .035, v0, .07, hh, .06, .09, _tint(TRIM, .92))       # mullion
    m.block("plaster", w, u0, v0 + hh * .62, wd, .05, .06, .09, _tint(TRIM, .92))   # transom


def portal(m, w, uc, wd, hh, lod, deep=.30, canopy=1.2, sign=False, lodp=0):
    """Protruding entrance frame with a dark recess, steps and a canopy."""
    u0 = uc - wd / 2
    m.panel("door", w, u0 + .3, .12, wd - .6, hh - .3, .04, DOOR)
    if lodp == 0:
        m.block("concrete", w, u0, .10, .3, hh, .04, deep, CONC)                    # jambs
        m.block("concrete", w, u0 + wd - .3, .10, .3, hh, .04, deep, CONC)
        band(m, w, hh, hh + .3, .04, deep, CONC, u0=u0, u1=u0 + wd)                 # head
        m.block("concrete", w, u0 + .3, .12, wd - .6, hh - .3, .02, .05, _tint(DOOR, 1.25))   # inner leaf hint
        m.block("metal_dark", w, uc - .05, .12, .10, hh - .5, .05, .08, METAL)      # door split
        m.block("stone", w, u0 - .2, 0, wd + .4, .14, .0, .70, _tint(PLINTH, 1.0))  # steps
        m.block("stone", w, u0 - .05, .14, wd + .1, .14, .0, .45, _tint(PLINTH, .97))
    if canopy > 0 and lod == 0:
        band(m, w, hh + .55, hh + .75, .0, canopy, CONC, u0=u0 - .3, u1=u0 + wd + .3)
    if sign and lod == 0:
        hgt = .55
        sign_text(m, w, (w.L - sign_width(SIGN, hgt)) / 2, hh + 1.15, hgt, SIGN, SIGNC, n=.10)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    VG = zg - z0
    H = z1 - z0
    FH = H / WLVL
    ws = walls(ring, [], z0, z1)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOFG

    # ------------------------------------------------------------ lod 2: silhouette
    if lod == 2:
        m.prism("flat", ring, z0, z1 + PAR, [], color=wc, top_mat="flat", top_color=rc)
        return

    # ------------------------------------------------------------ walls, plinth, courses, parapet
    for i, (e, w) in enumerate(ws):
        m.wall("plaster", w, color=_tint(wc, .95 + .05 * rng(b.id, "wt", i).random()))
        band(m, w, VG, VG + 1.2, .0, .04, _tint(PLINTH, .95 + .1 * rng(b.id, "pl", i).random()))
        for f in range(1, WLVL):                       # string course at each floor line
            band(m, w, VG + f * FH - .10, VG + f * FH + .08, .0, .06, TRIM)
        band(m, w, H, H + PAR, .0, .12, _tint(wc, .98))            # parapet above the eaves
        band(m, w, H + PAR, H + PAR + .10, .0, .18, CONC)          # coping

    # ------------------------------------------------------------ window grid
    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            continue
        n = max(1, int(round(w.L / BAY)))
        east = w.n[0] > .9                              # бул. Васил Левски front
        north = w.n[1] > .9                             # Врабча front
        ucs = [(k + .5) * w.L / n for k in range(n)]
        for f in range(WLVL):
            v0 = VG + f * FH + SILL
            if v0 + WH > H - .3:
                continue
            for k, uc in enumerate(ucs):
                if east and f == 0 and abs(uc - w.L / 2) < 2.2:
                    continue                           # monumental entrance bay
                win(m, w, uc, v0, WD, WH, lod, rng(b.id, "w", i, f, k))
                if lod == 0 and f in (1, 2, 3) and rng(b.id, "ac", i, f, k).random() < .10:
                    m.block("metal_dark", w, uc + WD / 2 - .62, v0 - .55, .55, .40, .04, .30, METAL)

    # ------------------------------------------------------------ entrances
    for i, (e, w) in enumerate(ws):
        if w.n[0] > .9:                                  # east: main entrance + name sign
            portal(m, w, w.L / 2, 4.2, 3.4, lod, deep=.35, canopy=1.4, sign=True)
        elif w.n[1] > .9 and w.L > 40:                   # north: library portal
            portal(m, w, 22.73, 2.6, 3.0, lod, deep=.22, canopy=1.0)

    # ------------------------------------------------------------ flat gravel roof
    if lod < 2:
        inner = SPoly(ring).buffer(-.25)
        ring_g = list(np.asarray(inner.exterior.coords)[:-1])
        m.polygon("gravel", ring_g, z=z1 - .05, color=_tint(rc, .9 + .2 * r.random()))
