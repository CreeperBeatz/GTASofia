"""c24_14 — streets and courtyards behind bul. Патриарх Евтимий.

Pre-war blocks with small street-side cafes: terrace pads with tables, chairs,
planters and the occasional awning or parasol; a flower kiosk in the courtyard
between w1356676443 and w297274418 (moved off the mapped vending point, which
stands in the narrow wedge); worn dirt paths and muddy patches in the yard;
laundry lines between the back blocks; a few iron benches on the Evtimiy side.
Terrace spots and kiosk come from the mapped POI records; every furniture piece
is re-validated at build time against the traffic lanes and the building
footprints, and pieces that would clash are simply skipped.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point

from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c24_14"

# ------------------------------------------------------------------ palette
SOIL = "#d3cab6"           # light tint over the soil texture: worn dirt
SOIL2 = "#c9bfa9"
TILE = "#a2957e"           # terrace pad
WOOD = "#8d7c60"
WOOD_DARK = "#5c5044"
METAL = "#454138"
PLASTIC = "#5c6455"
PLASTIC_DARK = "#3f3b34"
AWNING = "#7c6f57"
ROPE = "#39352c"
ROOF = "#66665f"
KIOSK_WOOD = "#6d5a44"
BUCKET = "#565f52"
WINDOW = "#2f2e2a"
FLOWERS = ("#8f5560", "#a86a58", "#b0925e", "#6f6a8a", "#9a8a5a", "#a8756b")
CLOTHES = ("#b9b3a4", "#8f97a0", "#a05a4e", "#6f7d6a", "#c4bda9", "#9a8f7a")
UMBRELLAS = ("#8a5f52", "#5f6d78", "#6d7a52", "#8f8468", "#7a6a72")

# ------------------------------------------------------------------ facts
# terrace: (building, ring edge, metres along the edge, pad width, pad depth,
#           awning?) — spots from the POI records, verified against lanes.
TERRACES = [
    ("w296769876", 2, 8.3, 4.2, 2.0),
    ("w296770167", 3, 5.8, 4.6, 2.2),
    ("w297274418", 3, 3.5, 4.2, 2.0),
    ("w459082253", 0, 4.6, 4.2, 1.5, False),   # faces the lane: shallow, no awning
    ("w297276691", 3, 10.1, 4.4, 1.9),
    ("w1356676443", 1, 12.6, 4.2, 2.0),
    ("w1356676443", 1, 22.5, 4.2, 2.0),
    ("w296770168", 5, 16.6, 4.2, 2.0),
    ("w297276688", 1, 8.9, 4.6, 1.9),
]

KIOSK = (3159.2, 1317.0)     # open courtyard spot (the mapped point is walled in)
KIOSK_ROT = 33.5             # degrees; front faces (0.55, -0.83), south courtyard

# worn dirt paths: (width, points)
PATHS = [
    (1.5, [(3031, 1250), (3038, 1262), (3044, 1274), (3048, 1286)]),
    (1.4, [(3112, 1278), (3124, 1286), (3136, 1296), (3146, 1308),
           (3156, 1318), (3163, 1323)]),
]

# muddy / worn patches at the path corners: (x, y, radius)
PATCHES = [(3031, 1250, 1.9), (3044, 1262, 1.7), (3112, 1278, 1.8), (3157, 1317, 2.0)]

# laundry lines between the back blocks: ((x, y), (x, y), height above ground)
LINES = [
    ((3044, 1262), (3052, 1268), 2.5),
    ((3112, 1282), (3124, 1292), 2.6),
    ((3148, 1300), (3160, 1308), 2.5),
]

# iron benches the mapped set does not cover: (x, y, rot_deg, surface dz)
BENCHES = [
    (3046, 1276, -116, .06),
    (3128, 1284, 56, .06),
    (3160, 1288, 173, .13),
    (3106, 1212, -90, .06),
    (3130, 1210, -90, .06),
    (3161, 1321, -114, .06),
]

# ------------------------------------------------------------------ context
_CTX = {}


def _ctx(cell):
    """(cell box, union of nearby building footprints shrunk 0.3 m like the checker)."""
    c = _CTX.get(cell)
    if c is None:
        g = cell_box(cell)
        near = g.buffer(2)
        hs = shapely.union_all([b.poly().buffer(-.3)
                                for b in D.buildings if b.poly().intersects(near)])
        shapely.prepare(hs)
        c = _CTX[cell] = (g, hs)
    return c


def _free(c, x, y, margin=.35):
    """True where a person-height object may stand: out of the lanes, out of buildings."""
    if c[1].contains(Point(x, y)):
        return False
    return not R.in_lane(x, y, margin)


def _frame(c, bid, edge, at):
    """Wall point `at` metres along ring edge `edge` of building bid, with the
    outward normal (nx, ny) and the along-wall tangent (tx, ty)."""
    b = D.by_id.get(bid)
    if b is None:
        return None
    ring = b.ring
    n = len(ring)
    p = np.asarray(ring[edge % n], float)
    q = np.asarray(ring[(edge + 1) % n], float)
    L = float(np.hypot(*(q - p)))
    if L < 2.0 or not (.4 <= at <= L - .4):
        return None
    t = (q - p) / L
    nrm = np.array([t[1], -t[0]])          # CCW ring: (dy, -dx) points out
    return (float(p[0] + t[0] * at), float(p[1] + t[1] * at),
            float(nrm[0]), float(nrm[1]), float(t[0]), float(t[1]))


def _flat(m, mat, pts, z, color):
    """An upward-facing quad from 2D points, each corner on its own ground + z."""
    if (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[1][1]) - \
       (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[1][0]) < 0:
        pts = pts[::-1]
    a, b, cc, d = [(x, y, ground(x, y) + z) for x, y in pts]
    m.quad(mat, a, b, cc, d, color=color)


def _flower(m, x, y, z, h, col, a):
    dx, dy = .07 * math.cos(a), .07 * math.sin(a)
    m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z),
           (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), col)


# ------------------------------------------------------------------ ground wear
def _paths(m):
    for w, pts in PATHS:
        m.ribbon("soil", pts, w, z=lambda xs, ys: ground(xs, ys) + .16, color=SOIL)


def _patches(m):
    for x, y, rr in PATCHES:
        ring = [(x + rr * math.cos(a), y + rr * math.sin(a))
                for a in np.linspace(0, 2 * math.pi, 15)[:-1]]
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .18, color=SOIL2)


# ------------------------------------------------------------------ terraces
def _pad(m, w, depth, f):
    x, y, nx, ny, tx, ty = f
    h = w / 2
    _flat(m, "tiles", [
        (x - tx * h + nx * .03, y - ty * h + ny * .03),
        (x + tx * h + nx * .03, y + ty * h + ny * .03),
        (x + tx * h + nx * depth, y + ty * h + ny * depth),
        (x - tx * h + nx * depth, y - ty * h + ny * depth)], .15, TILE)


def _table(m, x, y, z0, r):
    m.tube("metal_dark", [(x, y, z0), (x, y, z0 + .72)], .035, 6, METAL)
    m.revolve("wood", [(0, 0), (.36, 0), (.36, .045), (0, .045)],
              (x, y, z0 + .72), 10, WOOD, smooth=False)


def _chair(m, x, y, z0, ux, uy, col):
    a = math.degrees(math.atan2(uy, ux))
    m.box("plastic", (x, y, z0 + .21), (.3, .3, .42), a, PLASTIC_DARK)
    m.box("plastic", (x, y, z0 + .445), (.38, .38, .05), a, col)
    m.box("plastic", (x - ux * .165, y - uy * .165, z0 + .65),
          (.05, .38, .38), a, col)


def _planter(m, c, x, y, z0, r):
    if not _free(c, x, y, .3):
        return
    m.box("wood", (x, y, z0 + .19), (.5, .5, .38), 0.0, WOOD_DARK)
    _flat(m, "soil", [(x - .19, y - .19), (x + .19, y - .19),
                      (x + .19, y + .19), (x - .19, y + .19)], .365, SOIL2)
    for _ in range(5):
        _flower(m, x + r.uniform(-.15, .15), y + r.uniform(-.15, .15),
                z0 + .36, r.uniform(.1, .2), r.choice(FLOWERS),
                r.uniform(0, 2 * math.pi))


def _parasol(m, c, x, y, z0, r):
    for k in range(8):
        a = k * math.pi / 4
        if not _free(c, x + 1.22 * math.cos(a), y + 1.22 * math.sin(a), .35):
            return
    m.tube("wood", [(x, y, z0), (x, y, z0 + 2.35)], .03, 5, WOOD_DARK)
    m.revolve("fabric", [(1.22, 1.86), (1.18, 1.95), (0, 2.45)],
              (x, y, z0), 10, r.choice(UMBRELLAS), smooth=False)


def _terrace(m, c, tr, f, k):
    _, _, _, w, depth = tr[:5]
    awn = tr[5] if len(tr) > 5 else None
    x, y, nx, ny, tx, ty = f
    r = rng(CELL, "terrace", k)
    z0 = ground(x + nx * depth * .55, y + ny * depth * .55) + .15
    n = 2
    for i in range(n):
        u = (i - .5) * w * .46
        cx, cy = x + tx * u + nx * depth * .55, y + ty * u + ny * depth * .55
        if _free(c, cx, cy, .4):
            _table(m, cx, cy, ground(cx, cy) + .15, r)
            for s in (-1, 1):
                ax, ay = cx + tx * s * .62, cy + ty * s * .62
                if _free(c, ax, ay, .4):
                    _chair(m, ax, ay, ground(ax, ay) + .15,
                           -tx * s, -ty * s, r.choice((PLASTIC, "#6b5f4e")))
    for s in (-1, 1):
        px, py = x + tx * s * (w / 2 - .3) + nx * .42, y + ty * s * (w / 2 - .3) + ny * .42
        _planter(m, c, px, py, ground(px, py) + .15, r)
    # awning along the wall
    if awn is not False and r.random() < .75:
        ro = min(depth - .25, 1.65)
        za = ground(x, y) + .15
        o1 = (x - tx * w * .46 + nx * ro, y - ty * w * .46 + ny * ro)
        o2 = (x + tx * w * .46 + nx * ro, y + ty * w * .46 + ny * ro)
        if _free(c, *o1, .35) and _free(c, *o2, .35):
            m.quad("fabric", (x - tx * w * .45 + nx * .03, y - ty * w * .45 + ny * .03, za + 2.5),
                   (x + tx * w * .45 + nx * .03, y + ty * w * .45 + ny * .03, za + 2.5),
                   (o2[0], o2[1], za + 1.98), (o1[0], o1[1], za + 1.98), AWNING)
            for ox, oy in (o1, o2):
                m.tube("metal_dark", [(ox, oy, za - .05), (ox, oy, za + 1.98)], .025, 5, METAL)
    # parasol on the deep terraces
    if depth >= 1.9 and r.random() < .45:
        u = r.uniform(-.4, .4)
        px, py = x + tx * u + nx * depth * .75, y + ty * u + ny * depth * .75
        if _free(c, px, py, .4):
            _parasol(m, c, px, py, ground(px, py) + .15, r)


# ------------------------------------------------------------------ kiosk
def _kw(x, y, u, v, z, rot):
    """kiosk-local (u along, v across) at height z -> world point."""
    a = math.radians(rot)
    C, S = math.cos(a), math.sin(a)
    return (x + u * C - v * S, y + u * S + v * C, z)


def _kiosk(m, c):
    x, y = KIOSK
    if not _free(c, x, y, .5):
        return
    r = rng(CELL, "kiosk")
    za = ground(x, y)
    w, d, h = 2.2, 1.2, 2.26
    m.box("wood", (x, y, za + h / 2), (w, d, h), KIOSK_ROT, KIOSK_WOOD)
    m.box("roof_metal", (x, y, za + h + .07), (w + .34, d + .34, .14), KIOSK_ROT, ROOF)
    # serving window and counter on the front (front = local -y)
    v = -d / 2 - .02
    m.quad("flat", _kw(x, y, -.75, v, za + 1.05, KIOSK_ROT),
           _kw(x, y, .75, v, za + 1.05, KIOSK_ROT),
           _kw(x, y, .75, v, za + 1.95, KIOSK_ROT),
           _kw(x, y, -.75, v, za + 1.95, KIOSK_ROT), WINDOW)
    m.box("wood", _kw(x, y, 0, -(d / 2 + .13), za + 1.0, KIOSK_ROT),
          (1.7, .26, .07), KIOSK_ROT, WOOD)
    # buckets of flowers on the front step
    for i in range(5):
        bx, by, _ = _kw(x, y, (i - 2) * .44, -(d / 2 + .55), 0, KIOSK_ROT)
        if not _free(c, bx, by, .3):
            continue
        gz = ground(bx, by)
        m.revolve("metal_dark", [(0, 0), (.11, 0), (.14, .27)],
                  (bx, by, gz + .01), 7, BUCKET, smooth=False)
        for _ in range(5):
            _flower(m, bx + r.uniform(-.09, .09), by + r.uniform(-.09, .09),
                    gz + .24, r.uniform(.18, .4), r.choice(FLOWERS),
                    r.uniform(0, 2 * math.pi))


# ------------------------------------------------------------------ laundry
def _lines(m, c):
    for k, (a, b, h) in enumerate(LINES):
        r = rng(CELL, "laundry", k)
        ax, ay = a
        bx, by = b
        if not (_free(c, ax, ay, .35) and _free(c, bx, by, .35)):
            continue
        gza, gzb = ground(ax, ay), ground(bx, by)
        m.tube("wood", [(ax, ay, gza - .05), (ax, ay, gza + h)], .045, 5, WOOD_DARK)
        m.tube("wood", [(bx, by, gzb - .05), (bx, by, gzb + h)], .045, 5, WOOD_DARK)
        m.tube("pvc", [(ax, ay, gza + h), (bx, by, gzb + h)], .012, 4, ROPE)
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        n = max(1, int(L / 1.6))
        for i in range(n):
            if r.random() > .72:
                continue
            t = (i + .5) / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if not _free(c, x, y, .45):
                continue
            zt = gza + (gzb - gza) * t + h - .03
            cw, cl = r.uniform(.5, .85), r.uniform(.55, 1.0)
            m.quad("fabric", (x - ux * cw / 2, y - uy * cw / 2, zt),
                   (x + ux * cw / 2, y + uy * cw / 2, zt),
                   (x + ux * cw / 2, y + uy * cw / 2, zt - cl),
                   (x - ux * cw / 2, y - uy * cw / 2, zt - cl), r.choice(CLOTHES))


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod >= 2:
        return
    c = _ctx(cell)
    _paths(m)
    _patches(m)
    keep = []
    for k, tr in enumerate(TERRACES):
        bid, edge, at, w, depth = tr[:5]
        f = _frame(c, bid, edge, at)
        if f is None:
            continue
        x, y, nx, ny = f[0], f[1], f[2], f[3]
        if not _free(c, x + nx * depth / 2, y + ny * depth / 2, .3):
            continue
        keep.append((k, tr, f))
    for k, tr, f in keep:
        _pad(m, tr[3], tr[4], f)
    if lod == 0:
        for k, tr, f in keep:
            _terrace(m, c, tr, f, k)
        _kiosk(m, c)
        _lines(m, c)


def place(cell):
    """Street furniture the generic pass does not place here."""
    for x, y, rot, dz in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + dz, rot, 1.0