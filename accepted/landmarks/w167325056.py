"""НЧ „Никола Йонков Вапцаров - 1922“ (the Vapcarov chitalishte), бул. Цар Борис III 132.

A single-storey 1930s reading-house on the boulevard: cream plaster (#e0d6b8)
over a grey plinth, six tall boulevard windows with plaster lintel heads and a
recessed dark-green double
door under a small canopy, the club name painted in dark-red stroke letters
straight onto the plaster between the cornice and the door, one flagpole in
front. Hipped tile roof (24°, 65 cm overhang) with a chimney; the side and
rear walls carry a regular grid of windows at L/3.2. A little ticket kiosk
stands free by the north-east corner where the data puts its kiosk POI.
Flat-roofed neighbours make the low eaves read; the roof is the picture.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, same, _weather, _tint, metal_door
from parts.windows import window, GLASS
from parts.clutter import downpipe, wall_lamp
from parts.roofs import pitched_roof

WALL = "#e0d6b8"        # cream plaster, sun-faded
PLINTH = "#948e82"      # grey base
TRIM = "#ece7d8"        # white cornice band, door surround
ROOF = "#9a4f3a"        # terracotta tile
APRON = "#9b968b"
DOORG = "#3f5347"       # dark green door leaves
LETTER = "#7c352b"      # dark red painted letters
KIOSK = "#d6ccb2"       # the kiosk, a shade lighter than the house
STEP = "#aca89e"
FLAG = ("#e8e6e0", "#2f7d52", "#b03a30")

# front windows, local u of the left jamb on edges 0 / 2 / 4 (the boulevard face)
FRONT_WINS = {0: (0.79,), 2: (0.62, 7.54), 4: (0.69, 3.57, 6.44)}
WW, WH = 1.5, 1.9       # tall front windows
SILL = .62              # above the ground floor line

# ------------------------------------------------------------------ stroke lettering
# Same stencil hand as the other Sofia landmarks: segments in units of the cap
# height, drawn as flat quads straight onto the plaster.
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "Й": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93)),
          ((.15, 1.02), (.29, .95)), ((.43, 1.02), (.29, .95))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, 0)), ((.5, 0), (.7, 0))],
    "Ч": [((.05, .93), (.05, .46)), ((.05, .46), (.55, .46)), ((.55, 0), (.55, .93))],
    "1": [((.29, .93), (.29, 0)), ((.13, .74), (.29, .93))],
    "2": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .46)), ((.06, .46), (.52, .46)),
          ((.06, .46), (.06, 0)), ((.06, 0), (.52, 0))],
    "9": [((.08, .93), (.52, .93)), ((.08, .93), (.08, .46)), ((.52, .93), (.52, 0)),
          ((.08, .46), (.52, .46))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    "–": [((.05, .4), (.45, .4))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, ".": .34, "1": .5, "–": .5}
NAME = 'НЧ „НИКОЛА ЙОНКОВ ВАПЦАРОВ" – 1922'


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the plane of wall w, from a to b (u, v metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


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


def _flagpole(m, w, u, n, hgt):
    """Ground flagpole on the apron, tricolour hanging from the top."""
    p = w.at(u, 0, n)
    gz = ground(p[0], p[1])
    top = gz + hgt
    m.tube("metal", [(p[0], p[1], gz - .3), (p[0], p[1], top)], .045, 6, "#8f8c84")
    E = np.array([w.d[0], w.d[1], 0.])
    for k in range(3):
        za = top - .05 - .26 * k
        zb = za - .25
        m.quad("fabric", (p[0], p[1], za), (p[0] + E[0] * .85, p[1] + E[1] * .85, za - .05),
               (p[0] + E[0] * .85, p[1] + E[1] * .85, zb - .05), (p[0], p[1], zb), color=FLAG[k])


class _RShim:
    """What parts.roofs wants from a building: ring + the bbox spans the lod1 steps need."""
    def __init__(s, ring, rc):
        s.ring, s.holes, s.roof_colour = ring, [], rc
        P = np.asarray(ring, float)
        s.area = float(Polygon(ring).area)
        s.box = [float(P[:, 0].max() - P[:, 0].min()), float(P[:, 1].max() - P[:, 1].min())]


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                        # ground line in wall coords
    H = z1 - z0
    n_ring = len(R)

    if lod == 2:
        m.prism("flat", R, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        _kiosk(m, Wall(R[5], R[6], z0, z1), lod)
        return

    ws = walls(R, [], z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    def find_wall(i):
        p, q = R[i], R[(i + 1) % n_ring]
        for _e, w in ws:
            if np.allclose(w.p, p, atol=1e-6) and np.allclose(w.q, q, atol=1e-6):
                return w
        return None

    fw = find_wall(2)                   # the entrance wall, boulevard side
    uc = fw.L / 2 if fw is not None else 4.83
    rw = find_wall(8)                   # rear wall with the service door
    svc_u = 1.2 if rw is not None else None

    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        is_front = i in (0, 2, 4)
        is_ent = fw is not None and same(w, fw)
        ops, wins = [], []
        if (not party) and w.L >= 1.2:
            if is_front:
                for u in FRONT_WINS.get(i, ()):
                    if u + WW > w.L - .2:
                        continue
                    wins.append((u, v0 + SILL, WW, WH))
                    if lod == 0:
                        ops.append(Opening(u, v0 + SILL, WW, WH, .16))
            else:
                n = max(1, round(w.L / 3.2))
                s = w.L / n
                ww = min(1.5, s - 1.1)
                if ww >= .8:
                    for k in range(n):
                        u = k * s + (s - ww) / 2
                        cu = u + ww / 2
                        if i == 5 and cu > w.L - 2.2:
                            continue                 # the kiosk stands here
                        if i == 8 and svc_u is not None and abs(cu - svc_u) < 1.5:
                            continue                 # service door
                        wins.append((u, v0 + SILL, ww, WH))
                        if lod == 0:
                            ops.append(Opening(u, v0 + SILL, ww, WH, .16))
        if is_ent:
            ops.append(Opening(uc - 1.1, v0, 2.2, 2.5, .18))
        if i == 8 and svc_u is not None and w.L > 3:
            p = w.at(svc_u, 0, 0)
            gv = ground(p[0], p[1]) - z0
            ops.append(Opening(svc_u - .55, gv, 1.1, 2.2, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, sv, ww, wh) in wins:
            if lod == 0:
                st = r.random()
                style = "white" if st < .68 else ("brown" if st < .84 else "old")
                window(m, w, u, sv, ww, wh, 0, style, r, sill=True, blind=r.random() < .18)
                if is_front:
                    # plaster lintel head over every boulevard window: the rhythm the
                    # street sees first
                    m.block("concrete", w, u - .08, sv + wh, ww + .16, .10, -.02, .05, TRIM)
            else:
                m.panel("glass", w, u, sv, ww, wh, .02, GLASS)
        if lod == 0 and not party:
            # grey plinth, split around the openings that reach it
            gaps = []
            if is_ent: gaps.append((uc - 1.75, uc + 1.75))
            if i == 8 and svc_u is not None: gaps.append((svc_u - .8, svc_u + .8))
            segs, u = [], 0.0
            for (g0, g1) in sorted(gaps):
                if g0 > u: segs.append((u, g0))
                u = max(u, g1)
            if u < w.L: segs.append((u, w.L))
            for (u0, u1) in segs:
                m.block("stone", w, u0, 0, u1 - u0, v0 + .45, 0, .045, PLINTH)
            # white cornice band under the eaves
            m.block("concrete", w, 0, H - .25, w.L, .25, -.02, .07, TRIM)
            if w.L > 6 and r.random() < .5:
                downpipe(m, w, r.choice([.18, w.L - .27]), .1, H - .35, 0)
            _weather(m, w, r, wc, zg, tuple(ops))

    # ---- entrance: surround, recessed doors, canopy, painted name, landing
    if fw is not None:
        if lod <= 1:
            m.block("concrete", fw, uc - 1.7, v0, .6, 2.5, 0, .12, TRIM)             # jambs
            m.block("concrete", fw, uc + 1.1, v0, .6, 2.5, 0, .12, TRIM)
            m.block("concrete", fw, uc - 1.72, v0 + 2.48, 3.44, .12, -.02, .10, TRIM)  # lintel band
            m.block("concrete", fw, uc - 1.6, v0 + 2.62, 3.2, .12, 0, .8, "#b3aea2")  # canopy
            # the club name painted straight onto the plaster, big enough to read
            # from across the boulevard
            sign_text(m, fw, uc - _text_width(NAME, .30) / 2, v0 + 2.80, .30, NAME, LETTER, .05)
            _steps(m, fw, uc, 2.6, v0, lod)
            _flagpole(m, fw, 2.39, 1.9, 5.2)
        if lod == 0:
            m.panel("door", fw, uc - 1.05, v0, 1.05, 2.1, -.12, _tint(DOORG, 1.05))
            m.panel("door", fw, uc, v0, 1.05, 2.1, -.12, DOORG)
            m.block("metal_dark", fw, uc - .03, v0, .06, 2.1, -.13, -.05, "#2c3d33")
            m.block("metal_dark", fw, uc - 1.1, v0 + 2.1, 2.2, .08, -.13, -.05, "#37493e")
            m.panel("glass", fw, uc - 1.05, v0 + 2.18, 2.1, .27, -.12, GLASS)
            for sx in (-.13, .08):
                m.block("metal_dark", fw, uc + sx, v0 + .95, .05, .32, -.11, -.05, "#8e8b83")
            wall_lamp(m, fw, fw.L / 2 - 2.15, v0 + 2.3, r, 0)
            wall_lamp(m, fw, fw.L / 2 + 2.0, v0 + 2.3, r, 0)
    if rw is not None and svc_u is not None:
        p = rw.at(svc_u, 0, 0)
        metal_door(m, rw, svc_u - .55, ground(p[0], p[1]) - z0, 1.1, 2.2, lod, "#6b7a70", r)

    # ---- ground: concrete apron all round
    if lod == 0:
        m.drape("concrete", Polygon(R).buffer(.9), .13, 2.0, APRON)

    _kiosk(m, find_wall(5), lod)
    pitched_roof(m, _RShim(R, rc), z1, lod, r, "hipped", pitch=24, overhang=.65,
                 color=rc, chimneys=1)


def _kiosk(m, w5, lod):
    """The little ticket kiosk by the north-east corner (the data's kiosk POI):
    plastered booth, flat slab roof, serving hatch and counter facing the street."""
    if m is None:
        return
    if w5 is None:
        # no wall record: fall back to the ring corner the POI sits at
        return
    uc, n = 11.9, 1.9
    p = w5.at(uc, 0, n)
    gz = ground(p[0], p[1])
    mat = "plaster" if lod < 2 else "flat"
    m.box(mat, (p[0], p[1], gz + 1.075), (2.2, 1.6, 2.45), w5.angle, color=KIOSK, bottom=False)
    m.box(mat, (p[0], p[1], gz + 2.36), (2.5, 1.9, .08), w5.angle, color="#8f8a80", bottom=False)   # slab
    m.box(mat, (p[0], p[1], gz + 2.30), (2.56, 1.96, .04), w5.angle, color="#4c4b46", bottom=False)  # dark fascia edge
    if lod == 0:
        gv = gz - w5.z0
        m.panel("flat", w5, uc - .7, gv + 1.05, 1.4, .85, n + .82, "#2f3a33")          # hatch
        m.block("concrete", w5, uc - .8, gv + .95, 1.6, .08, n + .78, n + 1.08, "#a8a49b")  # counter
        m.block("metal_dark", w5, uc - .78, gv + 1.94, 1.56, .06, n + .8, n + .86, "#5f5d57")  # hatch hood