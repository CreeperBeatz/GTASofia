"""Bulgarian Academy of Sciences (bas. 15-ти ноември 1): the former Sofia University
main building (1899-1904) on the corner of 15 November and Tsar Osvoboditel.
Neo-Renaissance palace: three floors of faded pale-yellow plaster with white trim,
a red tile hipped roof, a projected central risalit with a triangular pediment and
a dark name band over the main portal on the 15 November facade, and two round
corner pavilions (SE and NE) that rise above the eaves as arched-window drums
under dark domes with lanterns and flag poles. Small basement windows below the
plinth, string courses between the floors, pilasters between the bays.

Params: wall_color, wall_color2 (trim), roof_color, accent (dome colour)."""
import math
import numpy as np
from ks import Wall, Opening, rng, ground
from shapely.geometry import Polygon
from arch.utility import _ccw, walls, _tint
from parts.roofs import pitched_roof

WALL = "#e3d2a0"        # sun-faded pale yellow plaster
WALL2 = "#efe6c8"       # lighter plaster for the risalit
TRIM = "#f2ecd9"        # white carved trim
GLASS = "#5a6570"       # dark sky-reflecting glass
ROOF = "#9a4e37"        # red-orange clay tiles
DOME = "#3f4348"        # anthracite painted dome / drum
DOME_D = "#2e3237"
STONE = "#c6bfab"       # sills, steps
PLINTH = "#9d978a"      # grey plinth band
WOOD = "#4b3626"        # door leaves
DARK = "#39423c"        # name band
FLAG_W, FLAG_G, FLAG_R = "#e9e5da", "#2e7d4f", "#c22b23"

# floor sills and window heights above the ground floor level (metres)
F0, F1, F2 = .80, 4.35, 8.15          # sills
H0, H1, H2 = 2.80, 2.90, 2.30         # heights; top floor gets an arch of r=wd/2 on top
COURSES = (3.95, 7.85)                # string course levels
EAVES = None                          # b.height, filled per building

# pavilion levels above the eaves (metres)
P_DRUM_H = 3.9        # arched-window drum above the eaves
P_DARK_H = 2.7        # dark drum with the small square windows
P_DOME_H = 3.15       # dome height
P_TOP = P_DRUM_H + .55 + P_DARK_H + P_DOME_H


# ------------------------------------------------------------------ small helpers
def _qo(m, mat, a, b, c, d, color, out):
    """Quad with the winding flipped so the normal points along `out`."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *((a, d, c, b) if float(np.dot(n, out)) < 0 else (a, b, c, d)), color)


def _trio(m, mat, a, b, c, color, out):
    a, b, c = map(np.asarray, (a, b, c))
    n = np.cross(b - a, c - a)
    m.tri(mat, [a, c, b] if float(np.dot(n, out)) < 0 else [a, b, c], None, color)


def _win(m, w, u, v, wd, h, r, ped=None):
    """One classical window: recessed glass, white frame, sill, mullion, head relief."""
    m.panel("glass", w, u + .05, v + .05, wd - .1, h - .1, -.07, _tint(GLASS, r.uniform(.9, 1.15)))
    m.block("pvc", w, u - .07, v - .03, .07, h + .1, .02, .08, TRIM)
    m.block("pvc", w, u + wd, v - .03, .07, h + .07, .02, .08, TRIM)
    m.block("pvc", w, u - .07, v + h, wd + .14, .09, .02, .08, TRIM)
    m.block("concrete", w, u - .12, v - .11, wd + .24, .1, .02, .14, STONE)
    m.panel("pvc", w, u + wd / 2 - .03, v, .06, h, .0, TRIM)
    m.panel("pvc", w, u, v + h * .7, wd, .06, .0, TRIM)
    if ped == "tri":
        a, b, c = w.at(u - .12, v + h + .12, .06), w.at(u + wd + .12, v + h + .12, .06), w.at(u + wd / 2, v + h + .46, .06)
        m.tri("plaster", [a, b, c], None, TRIM)
        m.block("plaster", w, u - .12, v + h + .06, wd + .24, .07, 0, .06, TRIM)
    elif ped == "rect":
        m.block("plaster", w, u - .1, v + h + .12, wd + .2, .28, .02, .09, TRIM)
        m.block("plastic", w, u + wd * .22, v + h + .17, wd * .56, .17, .09, .11, _tint(TRIM, .93))


def _archtop(m, w, u, v, wd, rad, out=.035):
    """Semi-circular glazed head above a rectangular window: fan glass, band, keystone."""
    n = np.array([w.n[0], w.n[1], 0.0])
    c = w.at(u + wd / 2, v, out - .005)
    K = 10
    for k in range(K):
        a0, a1 = math.pi * k / K, math.pi * (k + 1) / K
        p0 = (u + wd / 2 + rad * math.cos(a0), v + rad * math.sin(a0))
        p1 = (u + wd / 2 + rad * math.cos(a1), v + rad * math.sin(a1))
        _trio(m, "glass", c, w.at(*p0, out - .005), w.at(*p1, out - .005), _tint(GLASS, 1.05), n)
    ro = out + .05
    for k in range(K):                                        # voussoir band
        a0, a1 = math.pi * k / K, math.pi * (k + 1) / K
        p0 = (u + wd / 2 + rad * math.cos(a0), v + rad * math.sin(a0))
        p1 = (u + wd / 2 + rad * math.cos(a1), v + rad * math.sin(a1))
        q0 = (u + wd / 2 + (rad + .22) * math.cos(a0), v + (rad + .22) * math.sin(a0))
        q1 = (u + wd / 2 + (rad + .22) * math.cos(a1), v + (rad + .22) * math.sin(a1))
        _qo(m, "plaster", w.at(*p0, ro), w.at(*p1, ro), w.at(*q1, ro), w.at(*q0, ro), TRIM, n)
    m.block("plaster", w, u + wd / 2 - .11, v + rad + .02, .22, .3, out - .01, ro + .04, _tint(TRIM, 1.02))  # keystone


def _pilaster(m, w, u, v0, v1, wd=.36, proj=.1):
    m.block("plaster", w, u - wd / 2, v0, wd, v1 - v0, 0, proj, _tint(WALL, 1.06))
    m.block("plaster", w, u - wd / 2 - .07, v1 - .22, wd + .14, .22, 0, proj + .05, TRIM)
    m.block("plaster", w, u - wd / 2 - .05, v0, wd + .1, .18, 0, proj + .03, TRIM)


def _basement(m, w, r):
    """Small dark basement windows just above the lowest ground."""
    n = max(1, int(w.L // 4.2))
    for k in range(n):
        u = (k + .5) * w.L / n
        if r.random() < .3:
            continue
        m.panel("glass", w, u - .28, 1.9, .56, .62, .03, "#3c444c")


# ------------------------------------------------------------------ classical wall
def _facade(m, w, lod, r, gv, skip=None):
    """Three storeys of the palace facade on one wall: openings, windows, pilasters."""
    L = w.L
    if lod == 2 or L < 1.2:
        m.wall("flat" if lod == 2 else "plaster", w, color=WALL)
        return
    nb = max(1, round(L / 3.4))
    s = L / nb
    ops, meta = [], []
    for f, (v0, hh, ww, arch) in enumerate(((F0, H0, 1.75, False), (F1, H1, 1.6, False), (F2, H2, 1.5, True))):
        v = gv + v0
        ww = min(ww, s - 1.3)
        if ww < .7:
            continue
        for k in range(nb):
            u = k * s + (s - ww) / 2
            if u < .8 or u + ww > L - .8:
                continue
            if skip and skip(f, k):
                continue
            meta.append((f, u, v, ww, hh, arch))
            if lod == 0:
                ops.append(Opening(u, v, ww, hh, .16))
    if lod >= 1:
        m.wall("plaster", w, color=WALL)
        for f, u, v, ww, hh, arch in meta:
            m.panel("glass", w, u, v, ww, hh, .02, GLASS)
        return
    cut = m.wall("plaster", w, ops, color=WALL)
    for (f, u, v, ww, hh, arch) in meta:
        _win(m, w, u, v, ww, hh, r, ped=("tri" if f == 1 else ("rect" if f == 2 and not arch else None)))
        if arch:
            _archtop(m, w, u, v + hh, ww, ww / 2)
    for k in range(nb + 1):                                   # pilasters between bays, floors 1-2
        u = k * s
        if u < .9 or u > L - .9:
            continue
        _pilaster(m, w, u, gv + 4.0, gv + 7.85)
        _pilaster(m, w, u, gv + .35, gv + 3.95, wd=.42)


# ------------------------------------------------------------------ round pavilions
def _pavilion(m, pr, zg, z1, lod, dc):
    """One corner pavilion: arched-window drum above the eaves, dark drum, dome, pole."""
    xs = [q[0] for q in pr["ring"]]
    ys = [q[1] for q in pr["ring"]]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    R = sum(math.hypot(x - cx, y - cy) for x, y in zip(xs, ys)) / len(xs)
    Rd = R + .1
    b0, t1 = z1 - 3.0, z1 + P_DRUM_H
    t2 = t1 + .55 + P_DARK_H
    sides = 20 if lod == 0 else (10 if lod == 1 else 8)
    ns = 20 if lod == 0 else 8
    m.revolve("plaster", [(Rd, b0), (Rd, t1)], (cx, cy, 0), sides, WALL)
    if lod == 0:                                              # arched windows around the drum
        for k in range(8):
            th = 2 * math.pi * k / 8 + math.pi / 8
            px, py = cx + Rd * math.cos(th), cy + Rd * math.sin(th)
            tx, ty = -math.sin(th), math.cos(th)
            w = Wall((px - tx * 1.2, py - ty * 1.2), (px + tx * 1.2, py + ty * 1.2), zg, zg + 14)
            v = z1 + .85
            wd, hh = 1.05, 1.9
            m.panel("glass", w, -wd / 2, v - zg, wd, hh, .03, _tint(GLASS, 1.05))
            m.block("pvc", w, -wd / 2 - .07, v - zg - .04, .07, hh + .12, .03, .09, TRIM)
            m.block("pvc", w, wd / 2, v - zg - .04, .07, hh + .12, .03, .09, TRIM)
            m.block("concrete", w, -wd / 2 - .12, v - zg - .12, wd + .24, .1, .03, .15, STONE)
            _archtop(m, w, -wd / 2, v - zg + hh, wd, wd / 2, out=.04)
    m.revolve("plaster", [(Rd, t1), (Rd + .28, t1 + .14), (Rd + .28, t1 + .4), (Rd - .12, t1 + .55)], (cx, cy, 0), sides, TRIM)
    R2 = Rd - .75
    m.revolve("roof_metal", [(R2, t1 + .55), (R2, t2)], (cx, cy, 0), sides, dc)
    if lod == 0:                                              # small lit-looking windows on the dark drum
        for k in range(6):
            th = 2 * math.pi * k / 6 + math.pi / 6
            px, py = cx + R2 * math.cos(th), cy + R2 * math.sin(th)
            tx, ty = -math.sin(th), math.cos(th)
            w = Wall((px - tx * .8, py - ty * .8), (px + tx * .8, py + ty * .8), zg, zg + 18)
            m.panel("pvc", w, -.28, t2 - 1.5 - zg, .56, .7, .03, TRIM)
            m.panel("glass", w, -.21, t2 - 1.43 - zg, .42, .56, .045, "#495560")
    m.revolve("roof_metal", [(R2 + .3, t2), (R2 + .3, t2 + .16), (R2 + .05, t2 + .3)], (cx, cy, 0), sides, _tint(dc, 1.3))
    top = t2 + .3
    m.revolve("roof_metal", [(R2 + .05, top), (R2 - .15, top + .65), (2.85, top + 1.45), (2.1, top + 2.2), (1.0, top + 2.8), (0.0, top + P_DOME_H)],
              (cx, cy, 0), ns, dc, smooth=(lod == 0))
    if lod >= 1:                                              # lantern, ball, flag pole
        m.revolve("roof_metal", [(0.0, top + P_DOME_H - .1), (.3, top + P_DOME_H + .12), (.18, top + P_DOME_H + .3), (.24, top + P_DOME_H + .42), (0.0, top + P_DOME_H + .6)], (cx, cy, 0), 6, dc)
        zt = top + P_DOME_H + .6
        m.tube("metal_dark", [(cx, cy, zt), (cx, cy, zt + 3.1)], .035, 5)
        for k, c in enumerate((FLAG_W, FLAG_G, FLAG_R)):
            m.quad("plastic", (cx + .03, cy, zt + 3.0 - k * .2), (cx + .03, cy + .95, zt + 3.0 - k * .2),
                   (cx + .03, cy + .95, zt + 2.82 - k * .2), (cx + .03, cy, zt + 2.82 - k * .2), c)
    return cx, cy, top


# ------------------------------------------------------------------ pediment risalit
def _risalit(m, w, zg, z1, gv, lod, r, tc):
    """Projected central bay on the 15 November facade: door, balcony, name band, pediment."""
    L = w.L
    uc = min(max(9.14, 5.8), L - 5.8)                         # entrance position along the edge
    u0, u1, wd = uc - 5.25, uc + 5.25, 10.5
    wr = Wall(w.p + w.d * u0 + w.n * .5, w.p + w.d * u1 + w.n * .5, w.z0, w.z1 + 2.9)
    n = np.array([w.n[0], w.n[1], 0.0])
    m.block("plaster", w, u0, 0, wd, (z1 + 2.9) - w.z0, 0, .5, WALL2)
    if lod == 2:
        return
    # ---- openings on the projected wall
    ops, meta = [], []
    for f, (v0, hh, ww) in enumerate(((F0, 3.0, 1.5), (F1, 2.9, 1.6), (F2, 2.2, 1.5))):
        v = gv + v0
        for k, du in enumerate((-3.3, 0, 3.3)):
            if f == 0 and du == 0:
                continue                                      # the door
            ops.append(Opening(wd / 2 + du - ww / 2, v, ww, hh, .16))
            meta.append((f, wd / 2 + du, v, ww, hh))
    ops.append(Opening(wd / 2 - 1.1, gv + .02, 2.2, 3.35, .16))   # the door
    cut = m.wall("plaster", wr, ops, color=WALL2)
    ze = (z1 - zg) + .1                                       # eaves above ground floor
    m.block("plaster", wr, -.15, ze - .55, wd + .3, .55, 0, .34, TRIM)
    ph = 2.55
    a = wr.at(-.1, ze, .34)
    b = wr.at(wd + .1, ze, .34)
    c = wr.at(wd / 2, ze + ph, .34)
    m.tri("plaster", [a, b, c], None, WALL2)                  # tympanum face
    m.tri("plaster", [wr.at(wd / 2, ze + ph, 0), wr.at(wd + .1, ze, 0), b], None, WALL2)
    m.tri("plaster", [wr.at(-.1, ze, 0), a, wr.at(wd / 2, ze + ph, 0)], None, WALL2)
    if lod >= 1:
        for f, u, v, ww, hh in meta:
            m.panel("glass", wr, u, v, ww, hh, .02, GLASS)
        m.panel("wood", wr, wd / 2 - 1.05, gv + .05, 2.1, 3.3, -.04, WOOD)
        for p0, p1 in (((-.1, ze), (wd / 2, ze + ph)), ((wd / 2, ze + ph), (wd + .1, ze))):
            _qo(m, "plaster", wr.at(p0[0], p0[1], .34), wr.at(p1[0], p1[1], .34),
                wr.at(p1[0], p1[1] + .3, .34), wr.at(p0[0], p0[1] + .3, .34), TRIM, (0, 0, 1))
        return
    for f, u, v, ww, hh in meta:
        _win(m, wr, u, v, ww, hh, r, ped=("tri" if f == 1 else None))
        if f == 1 and abs(u - wd / 2) < .1:
            _balcony(m, wr, u + ww / 2, v)
    # ---- the door: leaves, fanlight, surround
    u, v = wd / 2 - 1.1, gv + .02
    m.panel("wood", wr, u + .06, v, 2.08, 3.28, -.06, WOOD)
    m.block("wood", wr, u + 1.06, v, .08, 2.6, -.05, .0, _tint(WOOD, .7))
    for du in (-.5, .5):
        m.panel("wood", wr, u + 1.1 + du - .38, v + .25, .76, 1.0, -.05, _tint(WOOD, 1.3))
        m.panel("glass", wr, u + 1.1 + du - .38, v + 1.45, .76, 1.3, -.05, _tint(GLASS, .9))
    m.panel("glass", wr, u + .06, v + 2.72, 2.08, .62, -.05, _tint(GLASS, .95))     # fanlight
    m.block("plaster", wr, u - .3, v - .02, .3, 3.7, 0, .14, TRIM)                  # jambs
    m.block("plaster", wr, u + 2.2, v - .02, .3, 3.7, 0, .14, TRIM)
    m.block("plaster", wr, u - .42, v + 3.68, 2.94, .26, 0, .2, TRIM)               # lintel shelf
    # ---- name band under the pediment
    m.block("plastic", wr, wd / 2 - 3.6, gv + 7.5, 7.2, .5, .02, .1, DARK)
    # ---- pilasters framing the risalit
    for du in (-4.75, -1.65, 1.65, 4.75):
        _pilaster(m, wr, wd / 2 + du, gv + .3, gv + 7.55, wd=.5, proj=.13)
    # ---- entablature + triangular pediment (fine parts)
    for p0, p1 in (((-.1, ze), (wd / 2, ze + ph)), ((wd / 2, ze + ph), (wd + .1, ze))):   # raking cornices
        _qo(m, "plaster", wr.at(p0[0], p0[1], .34), wr.at(p1[0], p1[1], .34),
            wr.at(p1[0], p1[1] + .3, .34), wr.at(p0[0], p0[1] + .3, .34), TRIM, (0, 0, 1))
        _qo(m, "plaster", wr.at(p0[0], p0[1] + .3, .34), wr.at(p1[0], p1[1] + .3, .34),
            wr.at(p1[0], p1[1] + .3, 0), wr.at(p0[0], p0[1] + .3, 0), TRIM, np.cross(
                np.asarray(wr.at(p1[0], p1[1] + .3, .34)) - np.asarray(wr.at(p0[0], p0[1] + .3, .34)),
                np.asarray(wr.at(p1[0], p1[1], .34)) - np.asarray(wr.at(p0[0], p0[1], .34))))
    m.block("plaster", wr, wd / 2 - .16, ze + ph - .1, .32, .5, .1, .42, TRIM)       # apex acroterion
    rel = wr.at(wd / 2, ze + .72, .06)                       # relief cartouche in the tympanum
    tng = np.array([-w.d[1], w.d[0], 0.0])
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        p0 = np.asarray(rel) + tng * (.55 * math.cos(a0)) + np.array([0, 0, .42 * math.sin(a0)])
        p1 = np.asarray(rel) + tng * (.55 * math.cos(a1)) + np.array([0, 0, .42 * math.sin(a1)])
        _trio(m, "plastic", rel, p0, p1, _tint(TRIM, .96), n)
    # ---- steps down to the street
    dx, dy = w.at(wd / 2, 0, 2.6)[0], w.at(wd / 2, 0, 2.6)[1]
    g0 = min(ground(dx, dy), ground(dx + w.n[0] * 2, dy + w.n[1] * 2)) - .05
    drop = zg - g0
    if drop > .12:
        nst = max(2, round(drop / .17))
        for k in range(nst):
            zt = zg - drop * k / nst
            m.box("concrete", (dx + w.n[0] * (.16 * k), dy + w.n[1] * (.16 * k), (zt + g0 - .3) / 2),
                  (3.4 + .3 * k, .34, zt - g0 + .3), math.degrees(math.atan2(w.d[1], w.d[0])), _tint(STONE, r.uniform(.95, 1.05)))


def _balcony(m, w, uc, v):
    m.block("plaster", w, uc - 1.35, v - .06, 2.7, .18, 0, .85, TRIM)
    m.block("plaster", w, uc - 1.35, v + .82, 2.7, .09, .76, .85, TRIM)
    for k in range(11):
        u = uc - 1.3 + k * 2.6 / 10
        m.block("plaster", w, u - .035, v + .12, .07, .7, .78, .84, TRIM)


# ------------------------------------------------------------------ roof parts
# The footprint is a chain of three point-joined masses around an open light court,
# with a courtyard hole in the north block. One pitched roof over the raw ring dips
# garbage at the reflex joins, so the ring is cut into convex parts that are each
# roofed on their own: four strips around the hole (the hole drains inwards through
# their hole-side eaves), the east wing, the zigzag band and the south band.

class _RoofShim:
    """Minimal building stand-in for pitched_roof (.ring .holes .area .box)."""

    def __init__(self, poly, skylights):
        self.ring = [tuple(p) for p in poly.exterior.coords][:-1]
        self.holes = []
        x0, y0, x1, y1 = poly.bounds
        self.box = [x1 - x0, y1 - y0]
        self.area = poly.area if skylights else 10.   # area>60 adds roof windows


def _halfcut(poly, p0, p1, side):
    """poly clipped to one side of the line p0->p1 (side +1 = left, -1 = right)."""
    if side < 0:
        p0, p1 = p1, p0                       # reversed line: left becomes right
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    BIG = 400.0
    ax, ay = p0[0] - ux * BIG, p0[1] - uy * BIG      # extend along the line ...
    bx, by = p1[0] + ux * BIG, p1[1] + uy * BIG
    nx, ny = -uy * BIG, ux * BIG                     # ... and offset to one side
    q = Polygon([(ax, ay), (bx, by), (bx + nx, by + ny), (ax + nx, ay + ny)])
    return poly.intersection(q)


def _roof_parts(ring, holes):
    """[(polygon, wants_skylights), ...] covering the roofed masses, all convex."""
    def v(x, y):                                    # nearest ring vertex to (x, y)
        return min(ring, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    N1 = Polygon([v(3566.52, 1889.9), v(3583.57, 1904.82), v(3582.65, 1932.88),
                  v(3581.88, 1934.76), v(3580.55, 1935.87), v(3578.93, 1936.56),
                  v(3559.5, 1941.0), v(3547.42, 1918.73), v(3544.3, 1893.99)])
    E1 = Polygon([v(3566.52, 1889.9), v(3560.07, 1876.76), v(3568.3, 1862.4),
                  v(3580.08, 1887.23), v(3583.57, 1904.82)])
    BAND = Polygon([v(3528.83, 1874.95), v(3555.38, 1876.43), v(3560.07, 1876.76),
                    v(3545.62, 1887.89), v(3540.98, 1890.32), v(3536.7, 1889.89)])
    S = Polygon([v(3560.07, 1876.76), v(3528.83, 1874.95), v(3558.86, 1859.24),
                 v(3561.87, 1858.1), v(3562.67, 1857.91), v(3564.69, 1858.15),
                 v(3566.11, 1859.13), v(3568.3, 1862.4)])
    out = [(E1, True, 1), (BAND, False, 0), (S, True, 0)]
    if holes and len(holes[0]) == 4:
        h0, h1, h2, h3 = (tuple(map(float, p)) for p in holes[0])
        strips = [_halfcut(N1, h0, h1, +1), _halfcut(N1, h2, h3, +1),
                  _halfcut(_halfcut(_halfcut(N1, h1, h2, +1), h0, h1, -1), h2, h3, -1),
                  _halfcut(_halfcut(_halfcut(_halfcut(N1, h3, h0, +1), h1, h2, -1),
                                     h0, h1, -1), h2, h3, -1)]
        out = [(g, False, 0) for g in strips if g.area > 8] + out
    return out


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    tc = P.get("accent") or DOME
    rc = P.get("roof_color") or ROOF
    gv = zg - z0
    R = ring
    ws = walls(ring, b.get("holes") or [], z0, z1)
    ents = [(e["edge"], e["at"]) for e in (b.get("entrances") or [])]
    parts = {p["id"]: p for p in (b.get("parts") or [])}
    domes = [p for p in parts.values() if p.get("roof") == "dome"]

    if lod == 2:
        m.prism("flat", ring, z0, z1, b.get("holes") or [], color=wc, top_mat="flat", top_color=rc)
        for p in domes:
            xs = [q[0] for q in p["ring"]]
            ys = [q[1] for q in p["ring"]]
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            Rd = (max(xs) - min(xs)) / 2 + .1
            m.box("flat", (cx, cy, (z1 - 3 + z1 + P_DRUM_H) / 2), (Rd * 1.9, Rd * 1.9, P_DRUM_H + 3), 0, wc)
            m.revolve("flat", [(Rd - .6, z1 + P_DRUM_H + .55), (Rd - .7, z1 + P_DOME_H + P_DRUM_H + 2.4), (0.0, z1 + P_TOP + .3)], (cx, cy, 0), 6, tc, smooth=False)
        m.block("flat", ws[23][1], 3.9, 0, 10.5, z1 - z0 + 2.6, 0, .5, wc)
        return

    # ------------------------------------------------------------------ walls
    for i in range(len(R)):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("plaster", w, color=wc)
            continue
        if e and e.get("party", 0) > .5:
            m.wall("plaster", w, color=_tint(wc, .96))
            continue
        _facade(m, w, lod, r, gv)
        m.block("plaster", w, 0, 0, w.L, gv + .12, .02, .07, PLINTH)     # thin plinth band
        if lod == 0:
            _basement(m, w, r)

    for w in ws[len(R):]:                                                # courtyard
        m.wall("plaster", w[1], color=_tint(wc, .9))

    # ------------------------------------------------------------------ risalit + portal
    if ents:
        ei = ents[0][0]
        _risalit(m, ws[ei][1], zg, z1, gv, lod, r, tc)

    # ------------------------------------------------------------------ courses and roof
    m.sweep("plaster", [(-.02, 0), (-.16, .07), (-.16, .2), (-.02, .27)], ring, zg + COURSES[0], closed=True, color=TRIM)
    m.sweep("plaster", [(-.02, 0), (-.16, .07), (-.16, .2), (-.02, .27)], ring, zg + COURSES[1], closed=True, color=TRIM)
    m.sweep("plaster", [(-.02, 0), (-.4, .16), (-.4, .42), (-.02, .56)], ring, z1 - .56, closed=True, color=TRIM)
    for poly, sky, chim in _roof_parts(R, b.get("holes") or []):
        pitched_roof(m, _RoofShim(poly, sky), z1, lod, r, "hipped",
                     pitch=20, overhang=.35, color=rc, dormers=0, chimneys=chim)

    # ------------------------------------------------------------------ domed pavilions
    for p in domes:
        _pavilion(m, p, zg, z1, lod, tc)