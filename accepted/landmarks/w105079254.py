# Universiada Hall (Зала "Универсиада"), бул. Шипченски проход 2, Sofia North.
# A one-storey multipurpose sports hall of the late socialist era (1980s): a
# huge 90 x 60 m plain concrete box, 9 m high, under a flat roof with a low
# parapet; pale grey concrete-panel facade with pilaster bays, a high band of
# clerestory windows and small ground slit windows; on the boulevard side a
# projecting glass entrance vestibule with a wide canopy and the name
# "УНИВЕРСИАДА" in letters above it, a small electronics shop further along the
# facade and roller doors on the service side.
# No photo was available for this task - modelled from the mapped outline,
# heights and the era's sports-hall type.
#
#   build(b, m, lod, r, P) -> None
# Self-contained: no imports from other gen/cells or gen/landmarks files.

import math

from ks import Wall, Opening, ground, rng
from parts.shops import shopfront
from arch.utility import _ccw, _tint

WALL = "#b4b0a6"             # pale grey concrete panel, sun-faded
WALL2 = "#aaa69c"
PIL = "#c0bcb2"              # pilaster strips, slightly lighter
REVEAL = "#8e8a80"
GLASS = "#2c363e"            # dark window glass
FRAME = "#3f464c"            # dark aluminium frames
ROOF = "#8f8c84"             # weathered bitumen deck
BAND = "#43464b"             # dark sign band above the entrance
LETTER = "#e9e7e0"
DOOR = "#39424a"
SKYLIGHT = "#3d4a52"

H = 9.0                      # wall height above b.zg (data height)
V_CL0, H_CL = 7.6, 1.5       # clerestory band: v from z0, height
V_SL0, H_SL = 2.0, 1.2       # ground slit windows
BAY = 6.5                    # pilaster bay spacing
ENT_U = 29.21                # entrance position along edge 9 (from data)
ENT_W = 10.0                 # vestibule width
VEST_D = 1.9                 # vestibule projection
SHOP_U = 59.32               # "REstore.bg" along edge 9 (from data)

# --------------------------------------------- stroke letters (0.62 x 1.0 box)
GLYPHS = {
    " ": [],
    "А": [(0, .02, .31, .98), (.31, .98, .62, .02), (.12, .36, .50, .36)],
    "В": [(0, .02, 0, .98), (0, .98, .50, .98), (.50, .98, .50, .50),
          (0, .50, .50, .50), (.50, .50, .50, .02), (0, .02, .50, .02)],
    "Д": [(.10, .20, .52, .20), (.52, .20, .52, .80), (.52, .80, .10, .80),
          (.10, .80, .10, .20), (.06, .02, .06, .20), (.56, .02, .56, .20),
          (.00, .02, .62, .02)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5),
          (0, .02, .56, .02)],
    "И": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .02, .62, .98)],
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "Р": [(0, .02, 0, .98), (0, .98, .52, .98), (.52, .98, .52, .50),
          (0, .50, .52, .50)],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "У": [(0, .98, .31, .42), (.62, .98, .31, .42), (.31, .42, .19, .02)],
}
ADV = .78


def _text(m, w, u, v, h, s, color, n0, n1):
    t = .17 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .40 * h
            continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h,
                 t, n0, n1, color)
        x += ADV * h
    return x


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(A[0], A[1], n0), w.at(B[0], B[1], n0), w.at(C[0], C[1], n0), w.at(D[0], D[1], n0)]
    hi = [w.at(A[0], A[1], n1), w.at(B[0], B[1], n1), w.at(C[0], C[1], n1), w.at(D[0], D[1], n1)]
    ctr = _mid(lo + hi)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [lo[i] if i < 4 else hi[i - 4] for i in f]
        n = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
        if _dot(n, _sub(_mid(q), ctr)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mid(q):
    n = len(q)
    return (sum(p[0] for p in q) / n, sum(p[1] for p in q) / n, sum(p[2] for p in q) / n)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _clerestory(m, w, u, v, ww, wh, lod):
    """High window: recessed dark glass, thin frame, one mullion."""
    m.panel("flat", w, u, v, ww, wh, -.14, _tint(GLASS, .92 + .16 * ((u * 3.1 + v) % 1)))
    if lod:
        return
    m.block("metal_dark", w, u - .07, v - .07, .07, wh + .14, -.02, .04, FRAME)
    m.block("metal_dark", w, u + ww, v - .07, .07, wh + .14, -.02, .04, FRAME)
    m.block("metal_dark", w, u - .07, v + wh, ww + .14, .07, -.02, .04, FRAME)
    m.block("metal_dark", w, u - .07, v - .07, ww + .14, .07, -.02, .04, FRAME)
    m.block("metal_dark", w, u + ww / 2 - .03, v, .06, wh, -.02, .03, FRAME)
    m.block("concrete", w, u - .10, v - .16, ww + .20, .09, -.02, .07, REVEAL)  # drip


# ------------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    z0, zg = b.z0, b.zg
    z1 = zg + H                                    # top of the walls / roof deck
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    walls = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]

    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    ent_i = 9                                      # the boulevard edge (from data)
    w9 = walls[ent_i]
    rv = rng(b.id, "facade")                       # per-bay irregularity

    if lod == 1:
        for i, w in enumerate(walls):
            if w.L < 1.2:
                continue
            m.wall("concrete_panel", w, (), _tint(wc, 1.0 if i % 2 else .97))
            # one dark clerestory strip per wall
            u0 = ENT_U - ENT_W / 2 - 1.0 if i == ent_i else 0.0
            u1 = ENT_U + ENT_W / 2 + 1.0 if i == ent_i else w.L
            if u1 - u0 > 2:
                m.panel("glass", w, u0, V_CL0 + zg - z0, u1 - u0, H_CL, .02,
                        _tint(GLASS, 1.05))
            elif i == ent_i:
                m.panel("glass", w, ENT_U - 3.4, zg - z0, 6.8, 4.6, .02,
                        _tint(GLASS, 1.1))
        # vestibule box + canopy
        _vestibule(m, w9, zg - z0, 1, r)
        m.polygon("flat", ring, z1 + .02, holes, _tint(rc, 1.15))
        m.prism("flat", ring, z1, z1 + .55, holes, color=_tint(wc, .96),
                top_mat="flat", top_color=rc)
        return

    # ------------------------------------------------------------- the walls
    for i, w in enumerate(walls):
        if w.L < 1.2:
            continue
        ops, cl, sl = [], [], []
        near_ent = (i == ent_i)
        near_shop = (i == ent_i)
        n = max(1, round(w.L / BAY))
        s = w.L / n
        for k in range(n):                                  # pilaster bays
            uu = k * s
            if near_ent and abs(uu - ENT_U) < ENT_W / 2 + 1.2:
                continue
            if near_shop and abs(uu - SHOP_U) < 4.2:
                continue
            m.block("concrete_panel", w, uu - .25, 0, .5, w.H - .62,
                    -.02, .13, _tint(PIL, .93 + .09 * rv.random()))
            uc = uu + s / 2 + (rv.random() - .5) * .5        # bays not on a grid
            ww = min(2.6, s - 1.6) * (.82 + .3 * rv.random())
            blank = rv.random() < .22                        # some bays stay plain
            if ww > .8 and not blank:
                wh = H_CL * (.85 + .3 * rv.random())
                vc = V_CL0 + (H_CL - wh) * rv.random() * .6
                ops.append(Opening(uc - ww / 2, vc, ww, wh, .16))
                cl.append((uc - ww / 2, vc, ww, wh))
            if not near_ent and s > 3 and rv.random() > .3:
                su = uc - .45 + (rv.random() - .5) * .8
                sv = V_SL0 + (rv.random() - .5) * .3
                ops.append(Opening(su, sv, .9, H_SL, .14))
                sl.append((su, sv, .9, H_SL))
        if near_ent:
            ops.append(Opening(ENT_U - 3.4, zg - z0, 6.8, 4.6, .3))
        if near_shop:
            shopfront(m, w, SHOP_U - 3.4, SHOP_U + 3.4, zg - z0 + .12, 3.3,
                      lod, r, name="REstore.bg", kind="shop=electronics")
        col = _tint(wc, 1.0 if i % 2 else .97)
        m.wall("concrete_panel", w, ops, col)
        for (u, v, ww, wh) in cl:
            _clerestory(m, w, u, v, ww, wh, lod)
        for (u, v, ww, wh) in sl:
            m.panel("flat", w, u, v, ww, wh, -.12, _tint(GLASS, 1.1))
            if lod < 1:
                m.block("metal_dark", w, u - .05, v - .05, ww + .1, .05, -.02, .03, FRAME)
                m.block("metal_dark", w, u - .05, v + wh, ww + .1, .05, -.02, .03, FRAME)
        # parapet line on the wall head + base reveal
        m.block("concrete_panel", w, 0, w.H - .62, w.L, .14, -.02, .06,
                _tint(wc, .93))
        m.block("concrete", w, 0, 0, w.L, .45, -.02, .05, _tint(REVEAL, .95))

    _vestibule(m, w9, zg - z0, 0, r)

    # name band + letters above the entrance
    vb = zg - z0 + 5.95
    m.block("plastic", w9, ENT_U - 6.2, vb, 12.4, .95, -.02, .07, BAND)
    if lod < 1:
        tw = 11 * ADV * .68 - .16 * .68
        _text(m, w9, ENT_U - tw / 2, vb + .16, .68, "УНИВЕРСИАДА", LETTER, .09, .14)

    # ---------------------------------------------------------------- the roof
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    m.prism("concrete_panel", ring, z1, z1 + .55, holes,
            color=_tint(wc, .96), top=False, bottom=False)
    # parapet cap
    _cap(m, ring, z1 + .55, "#7c7973")
    if lod < 1:
        _roofkit(m, ring, z1, r, w9)

    # entrance platform down to the terrain
    p = w9.at(ENT_U, 0, VEST_D + 1.6)
    g = float(ground(p[0], p[1]))
    if zg - g > .05:
        c = w9.at(ENT_U, 0, (VEST_D + .3) / 2 + .4)
        m.box("concrete", (c[0], c[1], (zg + g - .05) / 2), (12.5, VEST_D + 2.6, zg - g + .1),
              w9.angle, "#b2ada2")


def _cap(m, ring, z, col):
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        d = (q[0] - p[0], q[1] - p[1])
        L = math.hypot(*d)
        if L < 1e-6:
            continue
        u = (d[0] / L, d[1] / L)
        nn = (u[1], -u[0])                                  # outward normal
        m.quad("concrete", (p[0] + nn[0] * .30, p[1] + nn[1] * .30, z),
               (q[0] + nn[0] * .30, q[1] + nn[1] * .30, z),
               (q[0] - nn[0] * .10, q[1] - nn[1] * .10, z),
               (p[0] - nn[0] * .10, p[1] - nn[1] * .10, z), col)


def _vestibule(m, w9, gv, lod, r):
    """Projecting glass entrance vestibule with canopy, on wall w9 at ENT_U."""
    Ht, Wd = 5.5, ENT_W
    u0, u1 = ENT_U - Wd / 2, ENT_U + Wd / 2
    # side walls
    for uu, flip in ((u0, False), (u1, True)):
        p = w9.at(uu, 0, 0)
        q = w9.at(uu, 0, VEST_D)
        a, bb = (q, p) if flip else (p, q)
        ww = Wall((a[0], a[1]), (bb[0], bb[1]), z0_of(w9), z0_of(w9) + Ht + gv)
        m.wall("concrete_panel", ww, (), _tint(PIL, .97))
    # front: glass with mullions and two door leaves
    pf, qf = w9.at(u0, 0, VEST_D), w9.at(u1, 0, VEST_D)
    wf = Wall((pf[0], pf[1]), (qf[0], qf[1]), z0_of(w9) + gv, z0_of(w9) + gv + Ht)
    m.panel("glass", wf, 0, 0, wf.L, Ht, .02, _tint(GLASS, 1.15))
    if lod:
        return
    nmul = max(2, round(wf.L / 1.6))
    for k in range(nmul + 1):
        uu = wf.L * k / nmul
        m.block("metal_dark", wf, uu - .045, 0, .09, Ht, .02, .10, FRAME)
    for zz in (2.7, 4.55):
        m.block("metal_dark", wf, 0, zz - .05, wf.L, .10, .02, .10, FRAME)
    for sgn in (-1, 1):                       # door leaves in the middle bay
        uu = wf.L / 2 + sgn * .55 - .5
        m.panel("door", wf, uu, .02, 1.0, 2.55, .06, DOOR)
        m.panel("flat", wf, uu + .12, .8, .76, 1.5, .07, _tint(GLASS, 1.35))
    m.block("metal_dark", wf, wf.L / 2 - .04, 0, .08, 2.7, .02, .09, FRAME)
    # spandrel above the glass, then the canopy
    m.panel("concrete_panel", wf, 0, Ht - .95, wf.L, .95, .03, _tint(PIL, .98))
    c = w9.at(ENT_U, 0, (VEST_D + .8) / 2)
    m.box("concrete", (c[0], c[1], z0_of(w9) + gv + Ht + .16), (Wd + 3.0, VEST_D + 1.6, .32),
          w9.angle, "#b8b4a9")
    # two slim steel columns under the canopy front edge
    for sgn in (-1, 1):
        cc = w9.at(ENT_U + sgn * (Wd / 2 + 1.1), 0, VEST_D + 1.3)
        m.tube("metal", [(cc[0], cc[1], z0_of(w9) + gv), (cc[0], cc[1], z0_of(w9) + gv + Ht)],
               .09, 8, "#6d7276")


def z0_of(w):
    return w.z0


def _roofkit(m, ring, z1, r, w9):
    """Roof: raised skylight monitors (curb + glazed band + cap) and vents;
    plus a few weathering patches so the deck is not one flat grey."""
    p, q = ring[9], ring[0]
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    nn = (u[1], -u[0])                                     # outward, toward the street
    ang = math.degrees(math.atan2(d[1], d[0]))
    cx = (p[0] + q[0]) / 2 - nn[0] * 25                    # mid-depth, INWARD from the street edge
    cy = (p[1] + q[1]) / 2 - nn[1] * 25
    rv = rng("hall-roof")
    for k in range(-2, 3):
        s = k * 11.0
        x, y = cx + u[0] * s, cy + u[1] * s
        m.box("concrete_panel", (x, y, z1 + .35), (8.0, 2.6, .7), ang, "#aca89e")   # curb
        m.box("glass", (x, y, z1 + .92), (7.7, 2.3, .44), ang, _tint(SKYLIGHT, 1.25))  # glazed band
        m.box("metal", (x, y, z1 + 1.18), (8.0, 2.6, .10), ang, "#7c7f83")          # cap
        for e in (-1, 1):                                                # end cheeks
            ex, ey = x + u[0] * e * 3.9, y + u[1] * e * 3.9
            m.box("concrete_panel", (ex, ey, z1 + .92), (.3, 2.6, .44), ang, "#b0aca2")
    for sgn in (-1, 1):
        for off in (-5, 5):
            x, y = cx + u[0] * sgn * 30 + off * -u[1], cy + u[1] * sgn * 30 + off * u[0]
            m.tube("metal", [(x, y, z1), (x, y, z1 + 1.1)], .28, 8, "#8d9094")
            m.box("metal", (x, y, z1 + 1.16), (.7, .7, .1), ang, "#7c7f83")
    # weathering patches: big faint quads 3 cm above the deck (no flicker)
    n = len(ring)
    for _ in range(7):
        i = rv.randrange(n)
        p, q = ring[i], ring[(i + 1) % n]
        t0, t1 = rv.random() * .4, .6 + rv.random() * .4
        a = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
        bpt = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
        dep = 6 + rv.random() * 30
        d2 = math.hypot(q[0] - p[0], q[1] - p[1])
        uu = ((q[0] - p[0]) / d2, (q[1] - p[1]) / d2)
        nno = (-uu[1], uu[0])                                # ring is CCW: inward
        col = _tint("#8f8c84", .88 + .24 * rv.random())
        m.quad("roof_bitumen",
               (a[0] + nno[0] * 2, a[1] + nno[1] * 2, z1 + .03),
               (bpt[0] + nno[0] * 2, bpt[1] + nno[1] * 2, z1 + .03),
               (bpt[0] + nno[0] * dep, bpt[1] + nno[1] * dep, z1 + .03),
               (a[0] + nno[0] * dep, a[1] + nno[1] * dep, z1 + .03), col)