"""Министерство на отбраната (Ministry of Defence), Дякон Игнатий 3, Sofia Centre.

The heavy Stalinist-classicist ministry block (1948-51): four storeys of pale
ivory stone on a granite plinth, a giant Corinthian colonnade (14 columns over
three storeys) along the street facade with the gold "МИНИСТЕРСТВО НА ОТБРАНАТА"
letters and the gilded coat of arms over the central entrance, stone balustrades
between the columns at first-floor level, rusticated ground storey, tall windows
with pediments above, deep cornice and low parapet over a flat roof.
The plan is a ring block around a courtyard (the OSM hole).

Params: wall_color, wall_color2 (courtyard), accent (sign gold), roof_color."""
import math
import shapely
from ks import Wall, Opening, ground, rng
from parts.windows import window, GLASS
from parts.clutter import ac_unit, satellite, vent, wall_lamp

WALL = "#e6dfcf"            # ivory stone facing, sun-faded
WALL2 = "#d8d0bf"           # courtyard, a shade darker
TRIM = "#efe9db"            # surrounds, cornices, pediments
PLINTH = "#8f8b81"          # grey granite plinth
GLASSC = "#5a6c7c"
DOOR = "#3e463f"            # dark green-grey leaves with brass grille
GOLD = "#c9a12e"
ROOFC = "#8f897d"
STEP = "#a5a196"

GW = 4.0                    # ground storey height
CORN = 0.55                 # cornice band height
PAR = 0.75                  # parapet above cornice
COL_N = 14                  # giant columns on the front facade
COL_R = 0.44
COL_OUT = 0.9               # column axis, m in front of the wall
ENT_W = 2.6                 # entrance opening width
SIGN = "МИНИСТЕРСТВО НА ОТБРАНАТА"

# ---- block Cyrillic letters (self-contained helper)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Д": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 5, 4, 6), [(0, 1.6), (1, 0), (1, 1.6)], [(5, 0), (4, 1.6), (4, 0)]],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (1, 3, 4, 4), [(1, 5), (2, 6), (2, 7), (1, 6)],
          [(1.8, 3), (3.0, 3), (4.4, 0), (3.2, 0)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters flat on wall w at offset n; u, v = lower-left. Returns width."""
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
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def coat_of_arms(m, w, u, v, s, n):
    """Gilded heraldic shield over the entrance: pointed shield + crown band."""
    hw = s * .42
    m.quad("metal", w.at(u - hw, v + s * .55, n), w.at(u + hw, v + s * .55, n),
           w.at(u + hw, v + s * 1.15, n), w.at(u - hw, v + s * 1.15, n), GOLD)
    m.tri("metal", [w.at(u - hw, v + s * .55, n), w.at(u, v - s * .12, n), w.at(u, v + s * .55, n)], None, GOLD)
    m.tri("metal", [w.at(u, v + s * .55, n), w.at(u, v - s * .12, n), w.at(u + hw, v + s * .55, n)], None, GOLD)
    m.quad("metal", w.at(u - hw * 1.15, v + s * 1.15, n), w.at(u + hw * 1.15, v + s * 1.15, n),
           w.at(u + hw * 1.15, v + s * 1.32, n), w.at(u - hw * 1.15, v + s * 1.32, n), GOLD)
    m.quad("metal", w.at(u - hw * .5, v + s * .62, n + .02), w.at(u + hw * .5, v + s * .62, n + .02),
           w.at(u + hw * .5, v + s * 1.08, n + .02), w.at(u - hw * .5, v + s * 1.08, n + .02), "#a8871f")


def pediment(m, w, u, v, ww, hh, n1=.10):
    """Triangular pediment over a window: two sloping faces + shelf."""
    m.tri("plaster", [w.at(u - .12, v, n1), w.at(u + ww / 2, v + hh, n1), w.at(u + ww / 2, v, n1)], None, TRIM)
    m.tri("plaster", [w.at(u + ww / 2, v, n1), w.at(u + ww / 2, v + hh, n1), w.at(u + ww + .12, v, n1)], None, TRIM)
    m.quad("plaster", w.at(u - .16, v, 0), w.at(u + ww + .16, v, 0), w.at(u + ww + .16, v, n1), w.at(u - .16, v, n1), TRIM)


def balustrade(m, w, u0, u1, v, n, lod):
    """Stone balustrade: base rail, top rail, turned balusters."""
    L = u1 - u0
    if L < .5:
        return
    m.block("plaster", w, u0, v, L, .14, n - .09, n + .09, TRIM)
    m.block("plaster", w, u0, v + .82, L, .12, n - .07, n + .07, TRIM)
    if lod:
        m.block("plaster", w, u0, v + .14, L, .68, n - .02, n + .02, TRIM)
        return
    k = max(2, int(L / .30))
    for i in range(1, k):
        u = u0 + L * i / k
        px, py, _ = w.at(u, 0, n)
        m.revolve("plaster", [(.055, 0), (.075, .12), (.05, .34), (.075, .62), (.055, .68)],
                  (px, py, w.z0 + v), sides=6, color=TRIM)


def column(m, w, u, v0, v1, lod):
    """Giant Corinthian column: plinth, shaft, capital, abacus (wall-local coords)."""
    px, py, _ = w.at(u, 0, COL_OUT)
    zb = w.z0
    h = v1 - v0
    if lod:
        m.revolve("plaster", [(.50, 0), (COL_R, .5), (COL_R, h - .9), (.52, h - .6), (.55, h)],
                  (px, py, zb + v0), sides=8, color=TRIM)
        return
    m.block("plaster", w, u - .52, v0, 1.04, .5, COL_OUT - .52, COL_OUT + .52, TRIM)
    prof = [(.50, .5), (.42, .85), (.40, 3.0), (.375, 6.5), (.36, h - 1.25),
            (.42, h - 1.0), (.36, h - .9), (.47, h - .55), (.55, h - .28), (.55, h)]
    m.revolve("plaster", prof, (px, py, zb + v0), sides=12, color=TRIM)
    m.block("plaster", w, u - .6, v0 + h, 1.2, .24, COL_OUT - .6, COL_OUT + .6, TRIM)
    for k in range(4):                                          # capital leaves
        a = math.pi / 4 + k * math.pi / 2
        cu = u + .38 * math.cos(a)
        cn = COL_OUT + .38 * math.sin(a)
        m.block("plaster", w, cu - .13, v0 + h - .9, .26, .6, cn - .13, cn + .13, TRIM)


def _front(m, w, L, VG, ve, gold, r, b, lod):
    """Colonnade, entrance, sign and coat of arms on the street facade."""
    u0, u1 = 1.1, L - 1.1
    step = (u1 - u0) / (COL_N - 1)
    for k in range(COL_N):
        column(m, w, u0 + k * step, VG, ve - .55, lod)
    mid = (COL_N - 1) // 2                                     # the gap that holds the coat of arms
    for k in range(COL_N - 1):
        a, bb = u0 + k * step + .58, u0 + (k + 1) * step - .58
        if k == mid:
            m.block("plaster", w, a - .05, VG + GW, bb - a + .1, .95, 0, .28, "#807c72")   # solid parapet
            continue
        if lod == 0:
            balustrade(m, w, a, bb, VG + GW, COL_OUT, 0)
        else:
            m.block("plaster", w, a, VG + GW, bb - a, .9, COL_OUT - .05, COL_OUT + .05, TRIM)
    uc = L / 2
    # entrance: deep doorway with piers, lintel band carrying the gold letters
    m.block("plaster", w, uc - ENT_W / 2 - .9, VG, .9, GW, 0, .55, TRIM)                    # left pier
    m.block("plaster", w, uc + ENT_W / 2, VG, .9, GW, 0, .55, TRIM)                         # right pier
    m.block("plaster", w, uc - ENT_W / 2 - .9, VG + GW - .25, ENT_W + 1.8, .25, 0, .62, TRIM)
    m.block("plaster", w, uc - ENT_W / 2 - .35, VG + .75, .35, 2.85, 0, .12, TRIM)          # door surround
    m.block("plaster", w, uc + ENT_W / 2, VG + .75, .35, 2.85, 0, .12, TRIM)
    tw = sign_text(m, w, 0, 0, .40, SIGN, "#000000", n=0)        # measure only
    m.block("plaster", w, uc - (tw + 1.0) / 2, VG + 3.42, tw + 1.0, .56, 0, .20, TRIM)      # letter band
    m.panel("door", w, uc - ENT_W / 2 + .08, VG + .78, ENT_W / 2 - .1, 2.6, -.30, DOOR)
    m.panel("door", w, uc + .02, VG + .78, ENT_W / 2 - .1, 2.6, -.30, DOOR)
    m.panel("glass", w, uc - ENT_W / 2 + .15, VG + 2.5, ENT_W - .3, .8, -.29, GLASSC)
    if lod == 0:
        for k in range(6):                                      # brass grille on the leaves
            m.panel("metal", w, uc - ENT_W / 2 + .2 + k * (ENT_W - .4) / 5, VG + .9, .05, 1.4, -.27, gold)
        for k in range(3):                                      # steps down to the pavement
            m.block("concrete", w, uc - ENT_W / 2 - 1.1 + k * .3, VG + .5 - k * .25,
                    ENT_W + 2.2 - k * .6, .25, 0, 1.05 + k * .3, STEP)
        for s in (-1, 1):                                       # lanterns on the pier faces
            lu = uc + s * (ENT_W / 2 + .45) - .08
            m.block("metal_dark", w, lu, VG + 2.2, .16, .34, .56, .72, "#4c4b47")
            m.block("lamp", w, lu + .02, VG + 2.24, .12, .26, .72, .75, "#ffe9b8")
    sign_text(m, w, uc - tw / 2, VG + 3.52, .40, SIGN, gold, n=.23)
    if lod == 0:
        coat_of_arms(m, w, uc, VG + GW + .5, .9, .31)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    VG = zg - z0                       # ground level in wall coords
    ve = z1 - z0                       # eaves line
    wc = P.get("wall_color") or WALL
    wc2 = P.get("wall_color2") or WALL2
    rc = P.get("roof_color") or ROOFC
    gold = P.get("accent") or GOLD

    if lod == 2:
        m.prism("flat", ring, z0, ve + PAR, holes, color=wc, top_mat="flat", top_color=rc)
        return

    # ---- courtyard: plain walls and the flat roof
    for h in holes:
        for i in range(len(h)):
            w = Wall(h[i], h[(i + 1) % len(h)], z0, z1)
            m.wall("plaster" if lod == 0 else "flat", w, color=wc2)
    m.polygon("roof_bitumen", ring, z1 - .35, holes, rc)

    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1 + PAR)
        L = w.L
        if L < 1.2:
            m.wall("flat", w, color=wc)
            continue
        front = (i == 0)
        party = (i == 4)
        # ---- window bays
        n = max(1, round(L / 3.3))
        pitch = L / n
        rows = [(VG + .9, 1.9, 1.4),
                (VG + GW + .5, 1.9, 1.6),
                (VG + GW + (ve - VG - GW) / 3 + .55, 1.75, 1.5),
                (VG + GW + 2 * (ve - VG - GW) / 3 + .7, 1.55, 1.4)]
        ops = []
        for k in range(n):
            cu = (k + .5) * pitch
            for f, (v0, wh, ww_) in enumerate(rows):
                if front and f == 0 and abs(cu - L / 2) < 5.2:
                    continue                                   # entrance bay
                ops.append(Opening(cu - ww_ / 2, v0, ww_, wh, .16))
        if front:
            ops.append(Opening(L / 2 - ENT_W / 2, VG + .75, ENT_W, 2.75, .3))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else [], wc)

        # ---- plinth, string courses, cornice, parapet cap
        m.block("concrete", w, 0, 0, L, VG + .8, 0, .07, PLINTH)
        if lod == 0:                                            # channelling on the ground storey
            segs = [(0, L / 2 - ENT_W / 2 - 1.0), (L / 2 + ENT_W / 2 + 1.0, L)] if front else [(0, L)]
            for (ga, gb) in segs:
                for gi in range(1, 5):
                    if gb - ga > .4:
                        m.block("plaster", w, ga, gi * (VG + .8) / 5 - .025, gb - ga, .05, .07, .11, "#d8d0be")
        m.block("plaster", w, 0, VG + GW - .18, L, .18, 0, .09, TRIM)
        for k in (1, 2):
            m.block("plaster", w, 0, VG + GW + k * (ve - VG - GW) / 3 - .12, L, .12, 0, .07, TRIM)
        n_corn = COL_OUT + .15 if front else .20
        m.block("plaster", w, 0, ve - CORN, L, CORN, 0, n_corn, TRIM)
        m.block("plaster", w, 0, ve + PAR - .12, L, .12, -.06, .04, TRIM)

        if party:
            continue

        if lod == 0:
            for k, o in enumerate(ops):
                if o.w > 2.0:
                    continue                                   # entrance handled in _front
                window(m, w, o.u, o.v, o.w, o.h, 0, "brown", rng(b["id"], "win", i, k), sill=True, depth=.14)
                if abs(o.v - (VG + GW + .5)) < .05:            # first upper floor: pediments
                    pediment(m, w, o.u, o.v + o.h + .08, o.w, .5)
                elif k % 7 == 3:
                    m.block("plaster", w, o.u - .12, o.v - .1, o.w + .24, .1, 0, .06, TRIM)   # plain lintel
                if o.v < VG + GW - .5 and rng(b["id"], "ac", i, k).random() < .3:
                    ac_unit(m, w, o.u + o.w / 2 - .35, o.v - .85, rng(b["id"], "acx", i, k))
        else:
            for o in ops:
                if o.w <= 2.0:
                    m.panel("glass", w, o.u, o.v, o.w, o.h, .02, GLASS)

        if front:
            _front(m, w, L, VG, ve, gold, r, b, lod)

    _roof_items(m, ring, z1, lod, r)


def _roof_items(m, ring, ve, lod, r):
    if lod:
        return
    g = shapely.Polygon(ring)
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    rr = rng("roofitems", "r2215225")
    for k in range(6):                                          # roof vents
        x, y = rr.uniform(min(xs) + 8, max(xs) - 8), rr.uniform(min(ys) + 8, max(ys) - 8)
        if g.contains(shapely.Point(x, y)):
            vent(m, x, y, ve - .35, rng("vent", k))
    for k in range(3):                                          # TV dishes over the parapet
        x, y = rr.uniform(min(xs) + 10, max(xs) - 10), rr.uniform(min(ys) + 10, max(ys) - 10)
        if g.contains(shapely.Point(x, y)):
            satellite(m, Wall((x, y), (x + 1.2, y), ve - .4, ve + .7), .25, .35, rng("dish", k), lod=0)