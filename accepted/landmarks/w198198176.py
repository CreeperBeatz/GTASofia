"""Хотел „Александър“ (w198198176), Люлин – североизток, ъгъл на бул. Сливница
и ул. Майстор Манол (Люлин 8).

A small six-storey hotel block on the corner: the whole map ring is one prism
with a flat roof and a parapet. Dark shopfront podium all round: on the
Майстор Манол side the hotel lobby — tall glass bays under a cantilevered
canopy with a projecting glass vestibule at the door and two wall lamps; on
the бул. Сливница side the ground-floor shop "Автобои и консумативи" with a
faded dark-red fascia board and stroke-letter sign; on the two back sides a
service door and small windows. Five hotel floors above the podium carry a
regular punched-window grid (varied frames, sills, blinds, a few AC units and
darkened rooms), concrete floor separator bands, and the hotel name
"ХОТЕЛ АЛЕКСАНДЪР" in cream stroke letters on the dark parapet crown toward
the street. No survey photos exist, so the look follows the map data
(6 levels, hotel, flat roof, shop POI @ edge 3) + the 1990s small-hotel type.

Params: wall_color, roof_color, accent (letter colour), shops (bool), height."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import facade, window
from parts.clutter import ac_unit, wall_lamp, downpipe

WC = "#dcd2be"          # sun-faded cream plaster, hotel floors
POD = "#6b6459"         # warm-grey podium (lighter than a black band, like the real streets)
PIER = "#55504a"
BAND = "#b1a897"        # floor separator band (darker: reads as a shadow line)
SHAD = "#8a8272"
PARAP = "#57534a"       # darker parapet crown band
BASE = "#57514a"        # stone base course under the podium
COPING = "#8f897c"
LETTER = "#ece5d1"      # sign letters (cream on dark)
FRAME_D = "#33363a"     # shopfront / lobby frames
GLASS = "#5d7080"
INTER = "#38332c"       # interiors in shadow
ROOF = "#55534e"
BOARD = "#8f3d2e"       # faded dark-red fascia of the auto-paints shop
BOLET = "#efe7d2"
PAINTS = ("#7a4a2c", "#5d6c68", "#8f9294", "#b9ad92", "#6e5b52", "#4d5a63")

GF_H = 4.30             # podium height above ground floor level
PARA_H = 1.0            # parapet crown
ENT_W = 3.4             # entrance opening width
SHOP_AT = 3.49          # mapped shop POI along edge 3 (door position)
NAME = "ХОТЕЛ АЛЕКСАНДЪР"
SHOP_NAME = "АВТОБОИ И КОНСУМАТИВИ"


# ------------------------------------------------------------------ stroke lettering
# unit-box Cyrillic strokes (x 0..1 across the cap, y 0..1 up); x scaled by .62
GLYPHS = {
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.24, .36, .76, .36)],
    "Б": [(0, 0, 0, 1), (0, 1, .82, 1), (0, .55, .78, .55), (.78, .55, .78, 0), (.78, 0, 0, 0)],
    "В": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .8, .5), (0, 0, .8, 0), (.8, 1, .8, .5), (.8, .5, .8, 0)],
    "Г": [(0, 0, 0, 1), (0, 1, .82, 1)],
    "Д": [(0, .12, 0, .85), (0, .85, 1, .85), (1, .85, 1, .12), (0, .12, 1, .12), (0, .12, -.12, 0), (1, .12, 1.12, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .62, .5), (0, 0, .8, 0)],
    "И": [(0, 0, 0, 1), (0, 0, 1, 1), (1, 1, 1, 0)],
    "К": [(0, 0, 0, 1), (0, .5, .82, 1), (0, .5, .82, 0)],
    "Л": [(0, 0, .32, 1), (.32, 1, 1, 1), (1, 1, 1, 0)],
    "М": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .88, 1), (.88, 1, .88, .52), (0, .52, .88, .52)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "У": [(0, 1, .52, .32), (1, 1, .2, -.1)],
    "Х": [(0, 0, 1, 1), (0, 1, 1, 0)],
    "Ъ": [(0, 1, .4, 1), (.2, 1, .2, 0), (.2, .5, .78, .5), (.78, .5, .78, 0), (.78, 0, .2, 0)],
    " ": [],
}


def _solid(m, mat, P, color):
    """Box through 8 points (4 bottom, 4 top, same order); faces wound outwards."""
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _seg(m, mat, w, a0, b0, a1, b1, t, n0, n1, color):
    """One letter stroke as a thin box from wall point (a0,b0) to (a1,b1)."""
    dx, dy = a1 - a0, b1 - b0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    lo = [w.at(a0 + px, b0 + py, n0), w.at(a1 + px, b1 + py, n0),
          w.at(a1 - px, b1 - py, n0), w.at(a0 - px, b0 - py, n0)]
    hi = [w.at(a0 + px, b0 + py, n1), w.at(a1 + px, b1 + py, n1),
          w.at(a1 - px, b1 - py, n1), w.at(a0 - px, b0 - py, n1)]
    _solid(m, mat, lo + hi, color)


def _text(m, w, u, v, h, s, color, n0=.04, n1=.16, mat="plastic", flat=False):
    """Stroke-letter Cyrillic sign; returns the text width."""
    t = .13 * h
    x = 0.0
    for ch in s:
        for ga, gb, gc, gd in GLYPHS.get(ch, []):
            a0, b0 = u + x + ga * h * .62, v + gb * h
            a1, b1 = u + x + gc * h * .62, v + gd * h
            if flat:
                dx, dy = a1 - a0, b1 - b0
                L = math.hypot(dx, dy)
                if L < 1e-6:
                    continue
                px, py = -dy / L * t / 2, dx / L * t / 2
                nn = (n0 + n1) / 2
                m.quad(mat, w.at(a0 + px, b0 + py, nn), w.at(a1 + px, b1 + py, nn),
                       w.at(a1 - px, b1 - py, nn), w.at(a0 - px, b0 - py, nn), color)
            else:
                _seg(m, mat, w, a0, b0, a1, b1, t, n0, n1, color)
        x += (.42 if ch == " " else .78) * h
    return x - .16 * h


def _text_width(h, s):
    return sum(.42 * h if ch == " " else .78 * h for ch in s) - .16 * h


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _tint(hexcol, f):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(min(1.0, x * f) for x in c)


def _steps(m, w, uc, n_out, zfg, width):
    """Concrete steps from the floor level zfg down to the ground outside."""
    c = w.at(uc, 0, n_out)
    g = ground(*c[:2])
    d = zfg - g
    if d <= .10:
        return
    nst = max(1, math.ceil(d / .17))
    hh = d / nst
    for k in range(nst):
        vt = zfg - (k + 1) * hh
        c2 = w.at(uc, 0, n_out + .35 + k * .34)
        m.box("concrete", (c2[0], c2[1], (vt + g) / 2), (width, .36, max(.06, vt - g)), w.angle, "#9d9990")


# ------------------------------------------------------------------ hotel entrance
def _vest(m, w, uc, gv, lod):
    """Glass vestibule box projecting 1.5 m, cantilevered canopy, floor + steps."""
    u0, u1 = uc - 1.7, uc + 1.7
    top, dp = gv + 3.0, 1.5
    if lod:
        m.panel("glass", w, u0 + .1, gv + .05, u1 - u0 - .2, top - gv - .12, dp, GLASS)
        m.block("metal_dark", w, uc - 2.3, top + .08, 4.6, .16, 0, 2.3, FRAME_D)
        return
    for uu in (u0, u1):                                    # side glass, both windings
        a, b2 = w.at(uu, gv, 0), w.at(uu, top, 0)
        c, d = w.at(uu, top, dp), w.at(uu, gv, dp)
        for q in ((a, b2, c, d), (d, c, b2, a)):
            m.quad("glass", *q, GLASS)
    m.panel("glass", w, u0 + .1, gv + .05, u1 - u0 - .2, top - gv - .12, dp, GLASS)
    m.quad("metal_dark", w.at(u0, top, dp), w.at(u1, top, dp), w.at(u1, top, 0), w.at(u0, top, 0), FRAME_D)
    # canopy: cantilever slab over the vestibule, reads from the street
    m.block("metal_dark", w, uc - 2.6, top + .20, 5.2, .22, 0, 2.55, FRAME_D)
    m.block("metal", w, uc - 2.6, top + .20, 5.2, .05, 2.50, 2.55, "#8f9296")     # fascia edge
    for uu in (u0, u1):                                 # corner posts
        for nn in (0, dp):
            c = w.at(uu, 0, nn)
            m.box("metal_dark", (c[0], c[1], w.z0 + gv + 1.49), (.12, .12, 2.98), w.angle, FRAME_D)
    m.block("metal_dark", w, uc - .04, gv + .05, .08, 2.45, dp - .02, dp + .06, FRAME_D)   # door split
    m.block("metal_dark", w, u0 + .1, gv + 2.5, u1 - u0 - .2, .08, dp - .02, dp + .06, FRAME_D)
    for hs in (-.16, .16):                              # pull handles
        a = w.at(uc + hs, gv + 1.0, dp + .07)
        b2 = w.at(uc + hs, gv + 1.7, dp + .07)
        m.tube("metal", [a, b2], .022, 6, "#8f9296")
    # floor slab and steps down to the pavement if it sits below the floor
    zfg = w.z0 + gv
    c = w.at(uc, 0, dp / 2)
    m.box("concrete", (c[0], c[1], zfg - .06), (3.6, dp, .12), w.angle, "#a8a49a")
    _steps(m, w, uc, dp, zfg, 4.2)


# ------------------------------------------------------------------ ground-floor shop
def _shop(m, w, gv, lod, r):
    """'Автобои и консумативи': glazed front, glass door, fascia board + letters."""
    u0, u1 = .35, w.L - .35
    W = u1 - u0
    gb, gt = gv + .12, 3.91                  # glass bottom / top (wall-local v)
    ft, fh = gt + .04, .85                  # fascia board bottom and height
    du = min(max(SHOP_AT - .5, u0 + .3), u1 - 1.3)          # glass door
    dw, dht = 1.0, 2.2
    if lod:
        m.panel("glass_shop", w, u0, gb, W, gt - gb, .03, "#6f7f88")
        m.block("plastic", w, u0 - .1, ft, W + .2, fh, .02, .16, BOARD)
        _text(m, w, (w.L - _text_width(.5, SHOP_NAME)) / 2, ft + .17, .5, SHOP_NAME,
              BOLET, .18, .20, flat=True)
        return
    ops = [Opening(u0, gb, W, gt - gb, .16)]
    m.wall("concrete_panel", w, ops, color=POD)
    m.panel("plaster", w, u0 + .02, gb + .02, W - .04, gt - gb - .04, -.80,
            _tint(INTER, r.uniform(.9, 1.2)))
    nb = max(2, round(W / 1.5))
    sb = W / nb
    for k in range(nb):                                     # glass bays, clipped around the door
        bu0, bu1 = u0 + k * sb, u0 + (k + 1) * sb
        segs = [(bu0, bu1)]
        if bu0 < du + dw and bu1 > du:
            segs = [(bu0, min(du, bu1)), (max(du + dw, bu0), bu1)]
        for a, b2 in segs:
            if b2 - a >= .22:
                m.panel("glass_shop", w, a, gb, b2 - a, gt - gb, -.06, _tint(GLASS, r.uniform(.8, 1.1)))
    m.panel("glass_shop", w, du, gb + dht, dw, gt - gb - dht, -.06, GLASS)  # door transom
    m.panel("glass_shop", w, du + .04, gb + .04, dw - .08, dht - .08, -.04, "#46565f")
    m.block("metal_dark", w, du, gb, .06, dht, -.02, .06, FRAME_D)          # door frame
    m.block("metal_dark", w, du + dw - .06, gb, .06, dht, -.02, .06, FRAME_D)
    m.block("metal_dark", w, du, gb + dht - .06, dw, .06, -.02, .06, FRAME_D)
    m.tube("metal", [w.at(du + .12, gb + .9, .05), w.at(du + .12, gb + 1.5, .05)], .02, 6, "#c9ccce")
    for k in range(1, nb):                                  # mullions at the bay seams
        seam = u0 + k * sb
        if du - .05 < seam < du + dw + .05:
            continue
        m.block("metal_dark", w, seam - .035, gb, .07, gt - gb, -.02, .06, FRAME_D)
    m.block("metal_dark", w, u0, gb - .05, W, .07, -.02, .06, FRAME_D)     # bottom rail
    m.block("metal_dark", w, u0, gt - .02, W, .06, -.02, .06, FRAME_D)     # head rail
    m.block("plastic", w, u0 - .05, gv, W + .1, .12, 0, .05, PIER)         # plinth
    for _ in range(3):                                      # paint-colour swatches on the glass
        k = r.randrange(nb)
        bu0 = u0 + k * sb
        if bu0 < du + dw and bu0 + sb > du:
            continue
        m.panel("plastic", w, bu0 + .25, gb + 1.1, .5, .7, -.03, r.choice(PAINTS))
    for _ in range(2):                                      # paper posters taped in the window
        k = r.randrange(nb)
        bu0 = u0 + k * sb
        if bu0 < du + dw + .3 and bu0 + sb > du - .3:
            continue
        m.panel("plastic", w, bu0 + .3, gb + .5, .62, .88, -.03,
                r.choice(("#c9c3b1", "#b7c2c4", "#cfc0a6", "#c4b8c2")))
    m.block("plastic", w, u0 - .1, ft, W + .2, fh, .02, .16, BOARD)        # fascia light-box
    m.block("plastic", w, u0 - .1, ft + fh - .06, W + .2, .06, .16, .18, _tint(BOARD, .75))
    _text(m, w, (w.L - _text_width(.5, SHOP_NAME)) / 2, ft + .17, .5, SHOP_NAME, BOLET, .17, .23)
    _steps(m, w, du + dw / 2, .5, w.z0 + gv, 2.0)


# ------------------------------------------------------------------ lobby front
def _lobby(m, w, uc, gv, lod, r, pv):
    """Tall glass bays either side of the entrance on the main street facade."""
    u0, u1 = .7, w.L - .7
    gap = (uc - ENT_W / 2, uc + ENT_W / 2)
    gh = 3.05                                       # lobby glass height
    pv_h = pv - gv - .16                            # piers stop under the shadow line
    if lod:
        m.panel("glass_shop", w, u0, gv + .1, u1 - u0, gh, .03, "#6f7f88")
        return
    m.block("plaster", w, 0, gv, .7, pv_h, 0, .05, PIER)           # corner piers
    m.block("plaster", w, u1, gv, w.L - u1, pv_h, 0, .05, PIER)
    nb = max(1, round((u1 - u0) / 2.8))
    sb = (u1 - u0) / nb
    ops = [Opening(uc - ENT_W / 2, gv + .02, ENT_W, 3.0, .16)]
    bays = []
    for k in range(nb):
        a, gw = u0 + k * sb + .12, sb - .24
        if a < gap[1] and a + gw > gap[0]:
            continue
        bays.append((a, gw))
        ops.append(Opening(a, gv + .10, gw, gh, .16))
    m.wall("concrete_panel", w, ops, color=POD)
    m.panel("plaster", w, gap[0] - .25, gv, ENT_W + .5, 3.2, -1.5, _tint(INTER, .7))      # lobby backdrop, in shadow
    m.block("plastic", w, uc - .9, gv + .05, 1.8, 1.0, -.5, .1, "#7a7166")               # reception desk
    for (a, gw) in bays:
        m.panel("plaster", w, a + .02, gv + .12, gw - .04, gh - .04, -.80, _tint(INTER, r.uniform(.8, 1.45)))
        m.panel("glass_shop", w, a, gv + .10, gw, gh, -.06, _tint(GLASS, r.uniform(.72, 1.22)))
        m.panel("flat", w, a + .02, gv + .10 + gh - .45, gw - .04, .42, -.04, "#93a0a6")   # signage band inside
        m.block("metal_dark", w, a + gw - .04, gv + .06, .08, gh + .06, -.04, .06, FRAME_D)
        m.block("metal_dark", w, a + gw / 2 - .035, gv + .10, .07, gh, -.03, .01, FRAME_D)  # mid mullion
        m.block("metal_dark", w, a, gv + .10 + gh * .62, gw, .05, -.03, .01, FRAME_D)     # transom bar
    m.block("metal_dark", w, 0, gv + .05 + gh, w.L, .08, -.04, .06, FRAME_D)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WC
    rc = P.get("roof_color") or ROOF
    lc = P.get("accent") or LETTER
    shops = P.get("shops", True)
    n_up = max(1, (P.get("levels") or b.levels) - 1)
    if lod == 2:
        m.prism("flat", ring, z0, z1 + PARA_H, holes, color=wc, top_mat="flat", top_color=rc)
        return

    gv = zg - z0                     # podium wall below ground level
    pv = gv + GF_H                   # podium top (lower-wall local v)
    st = (z1 - z0 - pv) / n_up       # hotel floor height
    R = _ccw(ring)
    E = {e["i"]: e for e in b.get("edges") or []}
    STREETS = {i for i, e in E.items() if e.get("road")}
    MAIN = max(STREETS, key=lambda i: E[i]["len"]) if STREETS else 2

    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        wl = Wall(p, q, z0, z0 + pv)                 # podium wall
        wu = Wall(p, q, z0 + pv, z1)                 # hotel floors
        wp = Wall(p, q, z1, z1 + PARA_H)             # parapet band
        if wl.L < .05:
            continue
        party = (E.get(i, {}).get("party") or 0) > .5

        # ---------------- upper floors + parapet
        if party:
            m.wall("plaster", wl, color=POD)
            m.wall("plaster", wu, color=wc)
            m.wall("plaster", wp, color=PARAP)
            continue
        nu = max(1, round(wl.L / 3.4))
        su = wl.L / nu
        ww = min(1.8, su - 1.4)
        if lod == 0 and ww > .6:
            ops = [Opening(k * su + (su - ww) / 2, f * st + .75, ww, 1.9, .16)
                   for f in range(n_up) for k in range(nu)]
            m.wall("plaster", wu, ops, color=wc)
            for f in range(n_up):
                fstyle = ("white", "brown", "dark")[f % 3] if f else "white"
                for k in range(nu):
                    uu = k * su + (su - ww) / 2
                    vv = f * st + .75
                    window(m, wu, uu, vv, ww, 1.9, 0, fstyle, r,
                           sill=r.random() < .8, blind=r.random() < .22 and r.uniform(.15, .5))
                    if r.random() < .18:              # a few darkened rooms behind the glass
                        m.panel("flat", wu, uu + .07, vv + .07, ww - .14, 1.76, -.03,
                                r.choice(("#39424d", "#4a4440", "#67604f")))
                    if i not in STREETS and r.random() < .20:
                        ac_unit(m, wu, uu + ww / 2 - .35, vv - .68, r)
        else:
            facade(m, wu, lod, r, "plaster", wc, n_up, nu, st, 0,
                   ww=max(.6, ww), wh=1.9, sillh=.75)
        for k in range(1, n_up):                      # floor separator bands (proud + shadow reveal)
            m.block("concrete", wu, 0, k * st - .16, wl.L, .05, .0, .055, SHAD)
            if not lod:
                m.block("concrete", wu, 0, k * st - .11, wl.L, .20, -.02, .09, BAND)
        m.wall("plaster", wp, color=PARAP)
        m.block("concrete", wp, -.02, PARA_H - .08, wl.L + .04, .10, -.16, .06, COPING)
        if not lod and i in (0, 1):                   # rainwater pipes on the back corners
            downpipe(m, wu, wl.L - .5, 0, n_up * st, 0)

        # ---------------- podium
        m.block("concrete", wl, 0, pv - .14, wl.L, .14, -.02, .10, PIER)   # shadow line under podium top
        if lod:
            m.wall("flat", Wall(p, q, z0 + .55, z0 + pv), color=POD)       # far away: dark wall...
            m.wall("flat", Wall(p, q, z0, z0 + .55), color=BASE)           # ...over a stone base course
        else:
            m.block("concrete", wl, 0, 0, wl.L, .55, 0, .06, BASE)         # base course, proud of the wall
        if i == MAIN:
            _lobby(m, wl, wl.L * .5, gv, lod, r, pv)
            _vest(m, wl, wl.L * .5, gv, lod)
            if lod == 0:
                for hs in (-2.3, 2.3):
                    wall_lamp(m, wl, wl.L * .5 + hs, gv + 2.75, r)
        elif i in STREETS and shops:
            _shop(m, wl, gv, lod, r)
        elif not party:
            # service side: one metal door + two small windows
            ud = wl.L * .30
            if lod == 0:
                m.wall("concrete_panel", wl, [Opening(ud - .55, gv + .02, 1.1, 2.3, .16),
                                              Opening(wl.L * .62 - .5, gv + 1.5, 1.0, 1.3, .16)], color=POD)
                m.panel("metal", wl, ud - .52, gv + .04, 1.04, 2.26, -.08, "#565a5e")
                window(m, wl, wl.L * .62 - .5, gv + 1.5, 1.0, 1.3, 0, "dark", r, sill=False)
            else:
                m.panel("metal", wl, ud - .5, gv + .05, 1.0, 2.2, .02, "#565a5e")
        # faint plaster patches so the render is not factory-clean
        if not party and lod == 0:
            for _ in range(r.randint(1, 2)):
                pu = r.uniform(.3, max(.4, wu.L - 2.0))
                pv_ = r.uniform(.3, n_up * st - 1.6)
                m.panel("plaster", wu, pu, pv_, r.uniform(.8, 1.8), r.uniform(.4, .9), .025,
                        _tint(wc, r.uniform(.9, .97)))

    # ---------------- hotel name on the parapet, street side
    wp = Wall(R[MAIN], R[(MAIN + 1) % len(R)], z1, z1 + PARA_H)
    h = .72
    _text(m, wp, (wp.L - _text_width(h, NAME)) / 2, .16, h, NAME, lc,
          .04, .16, flat=bool(lod))

    # ---------------- flat roof + small clutter
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    if lod == 0:
        from shapely.geometry import Polygon
        poly = Polygon(ring)
        c = poly.representative_point()
        m.box("plaster", (c.x, c.y, z1 + 1.45), (3.4, 2.6, 2.9), math.degrees(
            math.atan2(*(np.array(R[(MAIN + 1) % len(R)]) - np.array(R[MAIN]))[::-1])), "#b0aca2")
        cc = np.mean(np.asarray(R), axis=0)
        for ci, fi in ((0, .30), (2, .26)):                 # roof vents, inset toward the centroid
            x, y = np.asarray(R[ci]) * (1 - fi) + cc * fi
            m.box("metal", (x, y, z1 + .55), (1.6, 1.1, 1.1), 20, "#8b8f93")
            m.tube("metal_dark", [(x, y, z1 + 1.05), (x, y, z1 + 1.5)], .16, 8, "#5d6165")
        # a TV antenna on a mast — every Lyulin roof has one
        x, y = np.asarray(R[1]) * .80 + cc * .20
        m.tube("metal_dark", [(x, y, z1), (x, y, z1 + 3.6)], .09, 6, "#6a6e72")
        for kz, hw in ((2.5, .85), (3.0, .7), (3.4, .55)):
            m.tube("metal", [(x - hw, y, z1 + kz), (x + hw, y, z1 + kz)], .04, 5, "#8b8f93")