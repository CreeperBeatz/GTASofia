"""НЗОК (Националната осигурителна каса) - the late-socialist office block on
Кричим / the service lane behind, Красно село.

An 8-storey plate (478 m2, 28.9 m to the eaves): a weathered concrete plinth, a
3.9 m ground floor in the same sun-faded warm-grey plaster, and seven office
floors of 3.57 m with a regular 1.55 x 1.7 m window grid in white PVC, a string
course over the ground floor, corner pilasters and a darker eaves band under the
parapet. The site slopes ~2.3 m from north to south, so the plinth reads as a
tall exposed base on the street side and is buried at the back.

The main entrance (data: edge 0, at 8.13 m) is a concrete portal with recessed
glass double doors, a slab canopy, wall lamps and the name "НЗОК" in white block
letters on a blue board. Two ground-floor tenants get their own fitted
shopfronts - the cafe "Орлово гнездо" (edge 0) with its own wide stair down to
the pavement, the restaurant "Приказките" (edge 1) with a short one - and a
plain modern service door sits on the service lane (edge 3). A handful of AC
units, rain streaks and repaint patches keep the long facades from reading
factory-clean.

Params: wall_color, roof_color."""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import _tint
from parts.windows import facade, window
from parts.shops import shopfront
from parts.entrances import entrance
from parts.roofs import flat_roof
from parts.clutter import ac_unit, wall_lamp

PLASTER = "#c9c1ae"          # sun-faded warm grey, the whole box
CONC = "#8b8779"             # weathered concrete plinth
CONC_P = "#9a948a"           # portal / canopy concrete, a touch lighter
TRIM = "#d9d2c0"             # string course
BAND = "#b0a794"             # eaves band, slightly darker than the plaster
ROOF = "#57534d"             # bitumen deck
STEPS = "#b4afa5"            # stair treads
STEPS_D = "#a5a096"          # landing, a touch darker
RAIL = "#70747a"             # handrail tubes
FRAME = "#43474c"            # dark metal door frames
GLASS_D = "#3f5260"          # door glass
INTER = "#20262c"            # dark interior behind the door glass
SIGN_BG = "#1d5fa8"          # the name board
SIGN_TX = "#f2f0e6"

GFH = 3.9                    # ground-floor height
LAND = 1.25                  # stair landing depth
TREAD = .30                  # stair going
BAYS = (5, 9, 5, 9)          # upper-floor window bays per edge
EDGET = (1.0, .98, 1.02, .975)   # faint per-edge plaster tint (sun exposure)
GF_W = {0: (2.1, 4.5),
        1: (2.6, 5.8, 9.0, 12.2, 15.4, 18.6, 21.8, 28.2),
        2: (3.2, 8.1, 13.0),
        3: (9.5, 13.0, 16.5, 20.0, 23.5, 27.0)}

# ------------------------------------------------------------------ block letters
# 7-unit grid, 6-unit advance (same language as the Златен век crown letters)
GL = {
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
    "К": [(0, 0, 1, 7), [(1, 3.5), (1, 5.0), (5, 7), (5, 6)], [(1, 3.5), (1, 2.0), (5, 0), (5, 1)]],
}


def _octagon():
    """О as a ring of 8 quads: outer ring CCW, quads (o_i, o_i+1, in_i+1, in_i)."""
    o = [(1.5, 0), (3.5, 0), (5, 1.5), (5, 5.5), (3.5, 7), (1.5, 7), (0, 5.5), (0, 1.5)]
    k = 2.5 / 3.5                                  # inset: axis stroke ~1 unit
    inn = [(2.5 + (a - 2.5) * k, 3.5 + (b - 3.5) * k) for a, b in o]
    return [[o[i], o[(i + 1) % 8], inn[(i + 1) % 8], inn[i]] for i in range(8)]


GL["О"] = _octagon()
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _text(m, w, u, v, text, h, color, n):
    """Flat block letters painted on the wall at offset n (sign letters)."""
    s = h / 7.0
    for ch in text:
        for st in GL.get(ch, []):
            if isinstance(st, tuple):
                u0, v0, u1, v1 = st
                q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:
                q = st
            q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
            P = [w.at(a, b, n) for a, b in q]
            m.quad("flat", P[0], P[1], P[2], P[3], color)
        u += s * (3.0 if ch == " " else ADV)


def text_width(text, h):
    return ((len(text) - 1) * ADV + 5.0) * h / 7.0


# ------------------------------------------------------------------ pieces
def _stair(m, w, uc, width, v_top, lod, r, rails=True):
    """Concrete stair from the terrain in front of wall w up to level v_top
    (wall-local). Boxes share a buried bottom so nothing floats."""
    P = w.at(uc, v_top, LAND + .3)
    g = ground(P[0], P[1])
    d = (w.z0 + v_top) - g
    if d < .12:
        return
    n = max(1, round(d / .165))
    rr = d / n
    vb = v_top - d - .34
    m.block("concrete", w, uc - width / 2, vb, width, v_top - vb, .02, LAND, STEPS_D)
    for i in range(n):
        top = v_top - (i + 1) * rr
        m.block("concrete", w, uc - width / 2, vb, width, top - vb,
                LAND + i * TREAD, LAND + (i + 1) * TREAD, STEPS)
    if rails and not lod:
        for s in (-1, 1):
            ue = uc + s * (width / 2 - .07)
            pts = [w.at(ue, v_top + .92, LAND - .18)]
            for i, nn in ((1, LAND + .15),
                          (max(2, n // 2), LAND + (n // 2 - .5) * TREAD),
                          (n, LAND + (n - 1) * TREAD + .12)):
                base = v_top - i * rr
                m.tube("rail", [w.at(ue, base, nn), w.at(ue, base + .92, nn)], .02, 6, RAIL)
                pts.append(w.at(ue, base + .92, nn))
            m.tube("rail", pts, .024, 6, RAIL)


def _portal(m, w, uc, lod, r):
    """Main entrance: concrete portal, recessed glass doors, slab canopy,
    wall lamps and the НЗОК board with its letters."""
    ow, oh = 2.7, 2.5
    # concrete surround: two jambs and a lintel, 10 cm proud
    for s in (-1, 1):
        m.block("concrete", w, uc + s * (ow / 2 + .125) - (.25 if s < 0 else 0),
                0, .25, oh + .22, 0, .10, CONC_P)
    m.block("concrete", w, uc - ow / 2 - .25, oh, ow + .5, .22, 0, .10, CONC_P)
    # slab canopy, cantilevered
    m.block("concrete", w, uc - 1.80, oh + .22, 3.60, .16, 0, 1.60, _tint(CONC, 1.12))
    if not lod:
        # dark interior, recessed glass leaves and their frames
        m.panel("flat", w, uc - ow / 2 + .05, .04, ow - .1, oh - .08, -.14, INTER)
        gw = 1.20
        m.panel("glass", w, uc - .03 - gw, .03, gw, 2.40, -.05, GLASS_D)
        m.panel("glass", w, uc + .03, .03, gw, 2.40, -.05, GLASS_D)
        for uu, ww_ in ((uc - .09, .06), (uc - .03 - gw - .07, .07), (uc + .03 + gw, .07)):
            m.block("metal_dark", w, uu, .02, ww_, 2.47, -.08, -.02, FRAME)
        m.block("metal_dark", w, uc - .03 - gw - .07, 2.43, gw * 2 + .14, .06, -.08, -.02, FRAME)
        for s in (-1, 1):
            m.block("metal", w, uc + s * .10 - .015, .95, .03, .60, -.02, .03, "#8f9296")
    else:
        m.panel("glass", w, uc - 1.25, .03, 2.5, 2.42, .02, GLASS_D)
    # lamps beside the portal
    for s in (-1, 1):
        wall_lamp(m, w, uc + s * 2.0 - (.15 if s < 0 else 0), 2.35, r, lod)
    # the name: blue board, white block letters
    m.block("flat", w, uc - 1.70, 2.98, 3.40, .88, 0, .07, SIGN_BG)
    if not lod:
        h = .66
        _text(m, w, uc - text_width("НЗОК", h) / 2, 2.98 + (.88 - h) / 2, "НЗОК", h, SIGN_TX, .09)


def _weathered(m, w, r, col, stu):
    """Rain streaks under the eaves band; repaint patches only in the clear
    spandrel bands between window rows, never over the glass."""
    for _ in range(r.randint(2, 3)):
        pw = r.uniform(.06, .15)
        hgt = r.uniform(.6, 1.6)
        pu = r.uniform(.2, max(.3, w.L - .2 - pw))
        m.panel("plaster", w, pu, w.H - .42 - hgt, pw, hgt, .025, _tint(col, r.uniform(.78, .9)))
    for _ in range(2):
        pw = r.uniform(1.2, 2.6)
        hgt = r.uniform(.9, 1.7)
        pu = r.uniform(.3, max(.4, w.L - .3 - pw))
        f = r.randrange(0, 6)
        pv = 3.05 + f * stu + .05
        m.panel("plaster", w, pu, pv, pw, hgt, .025, _tint(col, r.uniform(.94, 1.06)))


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    stu = (z1 - zg - GFH) / 7.0                    # one upper storey, 3.571 m

    if lod == 2:
        m.prism("flat", ring, z0, z1 + .55, [], top_mat="flat",
                color=_tint(PLASTER, 1.0), top_color=_tint(ROOF, 1.2))
        return

    walls = [Wall(p, q, z0, z1) for p, q in zip(ring, ring[1:] + ring[:1])]
    for i, w in enumerate(walls):
        col = _tint(PLASTER, EDGET[i % 4])
        wA = Wall(w.p, w.q, z0, zg)
        wB = Wall(w.p, w.q, zg, zg + GFH)
        wC = Wall(w.p, w.q, zg + GFH, z1)
        # ---- plinth and ground floor
        m.wall("concrete", wA, color=CONC)
        ops = [Opening(uc - .7, .85, 1.4, 2.05, .16) for uc in GF_W[i]]
        if i == 0:
            ops.append(Opening(8.13 - 1.35, 0, 2.7, 2.5, .20))
        m.wall("plaster", wB, ops, color=col)
        for uc in GF_W[i]:
            window(m, wB, uc - .7, .85, 1.4, 2.05, lod, "dark", r)
        # ---- seven office floors
        facade(m, wC, lod, r, "plaster", col, 7, BAYS[i], stu, .45,
               ww=1.55, wh=1.7, sillh=.9, style="white")
        # ---- corner pilasters on both zones
        for w2, v0, v1 in ((wB, 0, GFH), (wC, 0, wC.H)):
            for u0 in (0, w2.L - .32):
                m.block("plaster", w2, u0, v0, .32, v1 - v0, 0, .035, _tint(col, .96))
        # ---- string course over the ground floor (interrupted over the portal)
        for a, bb in ([(0, 6.4), (9.9, w.L)] if i == 0 else [(0, w.L)]):
            m.block("plaster", wB, a, GFH - .18, bb - a, .18, 0, .07, TRIM)
        # ---- eaves band
        m.block("plaster", wC, 0, wC.H - .42, w.L, .42, 0, .05, BAND)
        # ---- AC units between the window bays, back sides only
        if i in (1, 2, 3):
            s = wC.L / BAYS[i]
            for f in range(1, 6):
                if r.random() < .5:
                    k = r.randrange(1, BAYS[i])
                    ac_unit(m, wC, k * s - .42, .45 + f * stu + 1.05, r, lod)
        if lod == 0:
            _weathered(m, wC, r, col, stu)

    # ---- entrances and tenants
    wB = [Wall(w.p, w.q, zg, zg + GFH) for w in walls]
    _portal(m, wB[0], 8.13, lod, r)
    _stair(m, wB[0], 8.13, 3.8, 0.0, lod, r, rails=True)
    shopfront(m, wB[0], 11.35, 14.95, 0.0, 3.3, lod, r, name="Орлово гнездо", kind="amenity=cafe")
    _stair(m, wB[0], 13.15, 2.3, 0.0, lod, r, rails=True)
    shopfront(m, wB[1], 22.99, 26.79, 0.0, 3.3, lod, r, name="Приказките", kind="amenity=restaurant")
    _stair(m, wB[1], 24.89, 2.3, 0.0, lod, r, rails=False)
    entrance(m, wB[3], 4.5, 0.0, lod, "modern", r)

    # ---- roof
    flat_roof(m, b, z1, lod, r, parapet=.55, color=ROOF)
    return m