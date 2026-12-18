"""Посолство на Япония (Embassy of Japan), Люлякова градина 14, Krasno Selo, Sofia.

A two-storey interwar villa on a saw-toothed street outline: warm-white sun-faded
plaster over a rusticated stone plinth, two rows of tall white-framed windows, a
charcoal hipped roof on a deep eave, and on the street facade the entrance: dark
wood portal under a flat canopy, landing steps, the block-Cyrillic inscription
"ПОСОЛСТВО НА ЯПОНИЯ" on a light frieze and the Japanese flag on a pole.

Params: wall_color, roof_color, accent."""
import math
import numpy as np
import shapely
from ks import Wall, Opening, rng
from arch.utility import _ccw, _tint, walls
from parts.roofs import pitched_roof
from parts.windows import window

PLASTER = "#ddd3bd"          # sun-faded warm-white villa plaster
PLASTER2 = "#d3c9b2"         # shaded side walls
TRIM = "#e6dfcd"             # stone surrounds, cornice, frieze
STONE = "#847c6e"            # rusticated plinth stone
STONE_D = "#7b7568"          # plinth joints
ROOFC = "#45474b"            # charcoal hipped roof
WOOD = "#54402e"             # entrance door, dark wood
WOOD_D = "#3e2f22"
GLASS = "#39424a"            # dark reflecting glass
METAL = "#4a4d50"
STEP = "#b5ae9e"
INK = "#3c4a63"              # inscription letters, dark blue-grey
WHITE = "#e8e6df"
RED = "#bc3338"              # muted flag red

VG_OFF = 0.95                # plinth top above ground
F1V, F1H = 0.95, 1.95        # floor 1 window sill / height (above ground)
F2V, F2H = 4.30, 1.75        # floor 2
PITCH, OVER = 27.0, 0.9      # roof pitch / eave overhang
SIGN = "ПОСОЛСТВО НА ЯПОНИЯ"

# ---- block Cyrillic letters (self-contained, 5x7 box)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 2.6, 4, 3.6)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Л": [[(0, 0), (.9, 0), (1.7, 7), (.8, 7)], [(4.1, 0), (5, 0), (4.1, 7), (3.2, 7)], (.4, 5.9, 4.6, 7)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "В": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.5, 4), (0, 0, 5, 1), (4, 3.6, 5, 7), (4, 0, 5, 3.4)],
    "Я": [(4, 0, 5, 7), (0, 6, 5, 7), (0, 3.5, 1, 7), (0, 3, 5, 4), (.8, 0, 1.8, 3.5)],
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


class _RoofBody:
    """pitched_roof reads .ring / .holes / .area / .box.

    On this saw-toothed outline the lower-envelope trick fails: on the notch returns
    some eave planes end up facing outwards and one of them lies below every other
    over the whole interior, collapsing the hip into a flat sheet. Feeding the convex
    hull keeps every eave normal pointing inwards, so hips and ridges appear; the
    notches simply sit under the roof sheet, closed by the soffit band."""
    def __init__(self, b, ring, holes):
        self.ring, self.holes = ring, holes
        self.area = getattr(b, "area", 850)
        self.box = getattr(b, "box", (50, 22))


def build(b, m, lod, r, P):
    m.cover(b["id"])
    ring = _ccw(b.ring)
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    VG = zg - z0                       # ground level in wall-local v
    H = z1 - z0                        # eaves height
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOFC
    ws = walls(ring, holes, z0, z1)

    # ---- entrance wall: the long street facade (normal ~ SSE toward Люлякова градина)
    tgt = np.array([.476, -.879])
    cand = [i for i in range(len(ring)) if ws[i][1].n @ tgt > .95 and ws[i][1].L > 12]
    ei = max(cand, key=lambda i: ws[i][1].L) if cand else max(range(len(ring)), key=lambda i: ws[i][1].L)
    ew = ws[ei][1]
    ec = ew.L / 2.0                    # entrance centre along the facade

    # ------------------------------------------------------------ lod 2: silhouette
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        m.box("flat", (*tuple(ew.at(ec, 0, .7)[:2]), z0 + (VG + 1.4) / 2), (4.6, 1.5, VG + 1.4), ew.angle, STONE)
        return

    # ------------------------------------------------------------ walls, plinth, cornice
    for i, (e, w) in enumerate(ws):
        inner = i >= len(ring)
        # window openings are cut into the wall, so the glass sits in a reveal
        ops = []
        if not inner and w.L >= 2.2:
            nb = max(1, round(w.L / 3.4))
            for k in range(nb):
                uc = (k + .5) * w.L / nb
                if i == ei and abs(uc - ec) < 3.4:
                    continue
                ops.append(Opening(uc - .78, VG + F1V, 1.56, F1H, .16))
                ops.append(Opening(uc - .70, VG + F2V, 1.40, F2H, .16))
        m.wall("plaster", w, ops, color=_tint(wc, .97 if inner else (.93 if i in (1, 3, 5, 7) else 1.0)))
        if inner or w.L < 1.2:
            continue
        # rusticated plinth: stone band + shallow horizontal joints (no noisy speckle)
        m.panel("stone", w, 0, max(0.0, VG - .8), w.L, VG_OFF - max(0.0, VG - .8), .03, _tint(STONE, r.uniform(.96, 1.04)))
        v = max(0.0, VG - .8) + .32
        while v < VG + VG_OFF - .06:
            m.panel("stone", w, 0, v, w.L, .035, .045, _tint(STONE, .80))
            v += .32
        m.panel("stone", w, 0, VG + VG_OFF, w.L, .07, .05, _tint(TRIM, .92))       # plinth cap
        m.block("plaster", w, 0, H - .42, w.L, .42, .02, .12, _tint(TRIM, .88))    # cornice, quiet tone
        # windows: two rows, bays from the wall length, frames varied per bay
        n = max(1, round(w.L / 3.4))
        for k in range(n):
            uc = (k + .5) * w.L / n
            if i == ei and abs(uc - ec) < 3.4:
                continue
            rr = rng(b.id, "w", i, k)
            style = rr.choices(["white", "white", "white", "old", "strip"], weights=[.42, .22, .14, .12, .10])[0]
            window(m, w, uc - .78, VG + F1V, 1.56, F1H, lod, style, rr, sill=True)
            window(m, w, uc - .70, VG + F2V, 1.40, F2H, lod, style if rr.random() < .6 else "white",
                   rng(b.id, "W", i, k), sill=True)

    # ------------------------------------------------------------ entrance on the street facade
    w = ew
    c = ec
    m.panel("door", w, c - 1.7, VG + .38, 3.4, 2.35, .02, WOOD_D)                  # portal recess
    m.panel("door", w, c - 1.5, VG + .38, 1.42, 2.30, .05, WOOD)                   # two leaves
    m.panel("door", w, c + .08, VG + .38, 1.42, 2.30, .05, WOOD)
    m.panel("glass", w, c - 1.42, VG + 1.85, 1.26, .78, .07, GLASS)                # fanlights
    m.panel("glass", w, c + .16, VG + 1.85, 1.26, .78, .07, GLASS)
    m.block("metal_dark", w, c - .05, VG + .38, .10, 2.30, .05, .10, METAL)        # meeting stile
    for s in (-1, 1):                                                               # stone jambs
        m.block("stone", w, c + s * 1.7 - (.35 if s < 0 else 0), VG, .35, 2.90, .0, .10, _tint(TRIM, .93))
    m.block("stone", w, c - 2.05, VG + 2.72, 4.10, .18, .0, .10, _tint(TRIM, .90))  # lintel
    # inscription frieze + block-Cyrillic name (proud panel so the letters get a shadow edge)
    m.block("plaster", w, c - 2.7, VG + 3.10, 5.4, .68, .02, .14, _tint(TRIM, 1.0))
    if lod < 2:
        hgt = .46
        sign_text(m, w, c - sign_width(SIGN, hgt) / 2, VG + 3.20, hgt, SIGN, INK, n=.16)
    # canopy: slab with a dark fascia band, on two square posts that read at street distance
    m.block("plaster", w, c - 2.3, VG + 2.76, 4.6, .14, .0, 1.62, _tint(TRIM, .98))
    m.block("metal_dark", w, c - 2.3, VG + 2.76, 4.6, .30, 1.62, 1.72, METAL)
    for s in (-1, 1):
        x, y, _ = w.at(c + s * 2.10, 0, 1.50)
        m.box("metal_dark", (x, y, z0 + VG + 1.38), (.12, .12, 2.76), w.angle, METAL)
    # landing: two steps
    m.block("stone", w, c - 2.4, VG - .32, 4.8, .34, .0, 1.50, _tint(STEP, .96))
    m.block("stone", w, c - 2.2, VG + .02, 4.4, .36, .0, 1.05, _tint(STEP, 1.0))
    # flag pole + Japanese flag (white quad, red disc) beside the entrance
    fx, fy, _ = w.at(c + 4.6, 0, 1.15)
    m.box("metal", (fx, fy, z0 + VG + 3.55), (.07, .07, 7.1), w.angle, METAL)
    m.box("metal", (fx, fy, z0 + VG + 7.14), (.10, .10, .10), w.angle, METAL)
    fa = w.at(c + 4.66, 0, 1.18); fb = w.at(c + 6.26, 0, 1.18)
    fw = Wall(fa[:2], fb[:2], z0 + VG + 5.9, z0 + VG + 6.9)
    m.panel("fabric", fw, 0, 0, fw.L, 1.0, .0, WHITE)
    fc = fw.at(fw.L / 2, .5, .02)
    for k in range(12):
        a0, a1 = math.tau * k / 12, math.tau * (k + 1) / 12
        m.tri("fabric", [fc, fw.at(fw.L / 2 + .30 * math.cos(a0), .5 + .30 * math.sin(a0), .02),
                         fw.at(fw.L / 2 + .30 * math.cos(a1), .5 + .30 * math.sin(a1), .02)], None, RED)

    # ------------------------------------------------------------ charcoal hipped roof
    hp = shapely.geometry.Polygon(ring)
    hull = list(hp.convex_hull.exterior.coords)[:-1]
    pitched_roof(m, _RoofBody(b, hull, []), z1, lod, r, kind="hipped", pitch=PITCH,
                 overhang=OVER, color=rc, dormers=0, chimneys=0)
    # two quiet plaster-grey chimneys on the ridge (the parts-kit brick ones are too saturated)
    tanp = math.tan(math.radians(PITCH))
    mrr = list(hp.convex_hull.minimum_rotated_rectangle.exterior.coords)[:-1]
    e0 = np.hypot(*(np.asarray(mrr[1]) - np.asarray(mrr[0])))
    e1 = np.hypot(*(np.asarray(mrr[2]) - np.asarray(mrr[1])))
    ll, ls = max(e0, e1), min(e0, e1)
    udir = (np.asarray(mrr[1]) - np.asarray(mrr[0])) / e0 if e0 >= e1 else (np.asarray(mrr[2]) - np.asarray(mrr[1])) / e1
    c0 = np.mean(mrr, axis=0)
    ridge_len = ll - ls / tanp
    rz = z1 + (ls / 2.0) * tanp
    ang = math.degrees(math.atan2(udir[1], udir[0]))
    for k in (-1, 1):
        px, py = c0 + udir * (k * .26 * ridge_len)
        top = rz + .8
        m.box("plaster", (px, py, (rz - .6 + top) / 2), (.9, .7, top - (rz - .6)), ang, "#8a8177")
        m.box("concrete", (px, py, top + .05), (1.1, .9, .12), ang, "#9a958c")
    void = shapely.geometry.Polygon(hull).difference(hp)     # saw-tooth notches under the sheet
    if not void.is_empty:
        m.shape("wood", void, lambda xs, ys: xs * 0.0 + (z1 + .02), "#57504a", up=False)