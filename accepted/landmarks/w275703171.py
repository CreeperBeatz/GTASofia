"""Хотел Анел (w275703171), бул. Тодор Александров 14.

A 1970s six-storey hotel block on the boulevard: the whole map ring is one prism
with a flat roof and a parapet. Dark shopfront podium on the street edges with
full-height glazing, the hotel entrance as a projecting glass vestibule under a
cantilevered canopy (POI entrance @ edge 2 / 30.65 m), a casino board and two
artwork frames on the boulevard facade, five floors of cream plaster with a
regular punched-window grid (varied frames, sills, blinds, a few AC units),
concrete floor separator bands, and stroke-letter signs: "ХОТЕЛ АНЕЛ" on the
parapet, "АНЕЛ" on the casino board (edge 2 @ 9.34) and "ГАЛЕРИЯ" by the gallery
entrance (edge 4 @ 3.67). No survey photos exist, so the look follows the map
data (6 levels, hotel, flat roof) + the renovated-block hotel type.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import facade, window
from parts.clutter import ac_unit, wall_lamp

WC = "#e0d9cb"         # cream plaster, upper floors
POD = "#4b4842"        # dark warm-grey podium
PIER = "#403d38"
BAND = "#b3ab99"       # floor separator band (darker so it reads as a shadow line)
PARAP = "#5a564d"      # darker parapet crown band
COPING = "#a49d8f"
LETTER = "#ece5d1"     # sign letters (cream on dark)
FRAME_D = "#33363a"    # shopfront frames
GLASS = "#5d7080"
INTER = "#38332c"      # shop interior in shadow
ROOF = "#55534e"
ART = ("#6e5b52", "#4d5a63", "#5f5b49", "#544c5c")   # greyed artwork canvases

GF_H = 4.30            # podium height above ground
N_UP = 5               # hotel floors above the podium
STOREY = 3.52
PARA_H = 1.0
ENT_AT, CAS_AT = 30.65, 9.34
ART_ATS = (0.33, 28.09, 32.91, 60.83)
GAL_AT = 3.67


# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.52, .93))],
    "Е": [((0, .93), (.52, .93)), ((0, .46), (.48, .46)), ((0, 0), (.52, 0)), ((0, .93), (0, 0))],
    "И": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, .93), (.59, 0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((.06, 0), (.06, .93)), ((.06, .93), (.53, .93)), ((.53, .93), (.53, .12)), ((.53, .12), (.59, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((.55, 0), (0, 0)), ((0, 0), (0, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "Х": [((0, 0), (.58, .93)), ((0, .93), (.58, 0))],
    "Я": [((.59, 0), (.59, .93)), ((.05, .93), (.59, .93)), ((.05, .93), (.05, .6)), ((.05, .6), (.3, .46)),
          ((.3, .46), (.59, .46)), ((.295, .46), (0, 0))],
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
    Aa, Bb = (a0 + px, b0 + py), (a1 + px, b1 + py)
    Cc, Dd = (a1 - px, b1 - py), (a0 - px, b0 - py)
    lo = [w.at(Aa[0], Aa[1], n0), w.at(Bb[0], Bb[1], n0), w.at(Cc[0], Cc[1], n0), w.at(Dd[0], Dd[1], n0)]
    hi = [w.at(Aa[0], Aa[1], n1), w.at(Bb[0], Bb[1], n1), w.at(Cc[0], Cc[1], n1), w.at(Dd[0], Dd[1], n1)]
    _solid(m, mat, lo + hi, color)


def _text(m, w, u, v, h, s, color, n0=.04, n1=.16, mat="plastic"):
    """Stroke-letter Cyrillic sign; returns the text width."""
    t = .15 * h
    x = 0.0
    for ch in s:
        for (ga, gb) in GLYPHS.get(ch, []):
            _seg(m, mat, w, u + x + ga[0] * h, v + ga[1] * h,
                 u + x + gb[0] * h, v + gb[1] * h, t, n0, n1, color)
        x += (.45 if ch == " " else .74) * h
    return x - .15 * h


def _text_width(h, s):
    return sum(.45 * h if ch == " " else .74 * h for ch in s) - .15 * h


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _tint(hexcol, f):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(min(1.0, x * f) for x in c)


# ------------------------------------------------------------------ entrance
def _vest(m, w, uc, gv, lod):
    """Glass vestibule box projecting 1.5 m, cantilevered canopy, floor + steps."""
    u0, u1 = uc - 1.7, uc + 1.7
    top, dp = gv + 3.0, 1.5
    if lod:
        m.panel("glass", w, u0 + .1, gv + .05, u1 - u0 - .2, top - gv - .12, dp, GLASS)
        m.block("metal_dark", w, uc - 2.3, top + .08, 4.6, .16, 0, 2.3, FRAME_D)   # canopy slab
        return
    for uu in (u0, u1):                                    # side glass, both windings
        a, b2 = w.at(uu, gv, 0), w.at(uu, top, 0)
        c, d = w.at(uu, top, dp), w.at(uu, gv, dp)
        for q in ((a, b2, c, d), (d, c, b2, a)):
            m.quad("glass", *q, GLASS)
    m.panel("glass", w, u0 + .1, gv + .05, u1 - u0 - .2, top - gv - .12, dp, GLASS)
    m.quad("metal_dark", w.at(u0, top, dp), w.at(u1, top, dp), w.at(u1, top, 0), w.at(u0, top, 0), FRAME_D)
    # canopy: cantilever slab over the vestibule, reads from the street
    m.block("metal_dark", w, uc - 2.6, top + .10, 5.2, .22, 0, 2.55, FRAME_D)
    m.block("metal", w, uc - 2.6, top + .10, 5.2, .05, 2.50, 2.55, "#8f9296")     # fascia edge
    for uu in (u0, u1):                                 # corner posts
        for nn in (0, dp):
            c = w.at(uu, 0, nn)
            m.box("metal_dark", (c[0], c[1], w.z0 + gv + 1.5), (.12, .12, 3.0), w.angle, FRAME_D)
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
    g = ground(*w.at(uc, 0, dp + 1.2)[:2])
    d = zfg - g
    if d > .10:
        nst = max(1, math.ceil(d / .17))
        hh = d / nst
        for k in range(nst):
            vt = zfg - (k + 1) * hh
            c2 = w.at(uc, 0, dp + .35 + k * .34)
            m.box("concrete", (c2[0], c2[1], (vt + g) / 2), (4.2, .36, max(.06, vt - g)), w.angle, "#9d9990")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WC
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1 + PARA_H, holes, color=wc, top_mat="flat", top_color="#3f4247")
        return

    gv = zg - z0                     # podium wall below ground level
    pv = gv + GF_H                   # podium top (lower-wall local v)
    R = _ccw(ring)
    E = {e["i"]: e for e in b.get("edges") or []}
    STREETS = {i for i, e in E.items() if e.get("road")}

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
            ops = [Opening(k * su + (su - ww) / 2, f * STOREY + .75, ww, 1.9, .16)
                   for f in range(N_UP) for k in range(nu)]
            m.wall("plaster", wu, ops, color=wc)
            for f in range(N_UP):
                fstyle = ("white", "brown", "dark")[f % 3] if f else "white"
                for k in range(nu):
                    uu = k * su + (su - ww) / 2
                    vv = f * STOREY + .75
                    window(m, wu, uu, vv, ww, 1.9, 0, fstyle, r,
                           sill=r.random() < .8, blind=r.random() < .22 and r.uniform(.15, .5))
                    if r.random() < .18:              # a few darkened rooms behind the glass
                        m.panel("flat", wu, uu + .07, vv + .07, ww - .14, 1.76, -.03,
                                r.choice(("#39424d", "#4a4440", "#67604f")))
                    if i not in STREETS and r.random() < .20:
                        ac_unit(m, wu, uu + ww / 2 - .35, vv - .68, r)
        else:
            facade(m, wu, lod, r, "plaster", wc, N_UP, nu, STOREY, 0,
                   ww=max(.6, ww), wh=1.9, sillh=.75)
        for k in range(1, N_UP):                      # floor separator bands (proud + shadow reveal)
            m.block("concrete", wu, 0, k * STOREY - .16, wl.L, .05, .0, .055, "#8a8272")
            m.block("concrete", wu, 0, k * STOREY - .11, wl.L, .20, -.02, .09, BAND)
        m.wall("plaster", wp, color=PARAP)
        m.block("concrete", wp, -.02, PARA_H - .08, wl.L + .04, .10, -.30, .07, COPING)

        # ---------------- podium
        m.block("concrete", wl, 0, pv - .14, wl.L, .14, -.02, .10, PIER)   # shadow line under podium top
        is_boul = (i == 2)
        gll = 2.70 if is_boul else 3.20              # shop glass height (board fits on edge 2)
        if i in STREETS:
            ent_gap = (ENT_AT - 1.9, ENT_AT + 1.9) if is_boul else None
            nb = max(1, round(wl.L / 2.7))
            sb = wl.L / nb
            ops, bays = [], []
            for k in range(nb):
                u0, gw = k * sb + .15, sb - .30
                if ent_gap and u0 < ent_gap[1] and u0 + gw > ent_gap[0]:
                    continue
                bays.append((u0, gw))
                if lod == 0:
                    ops.append(Opening(u0, gv + .10, gw, gll, .16))
            if is_boul and lod == 0:
                ops.append(Opening(ENT_AT - 1.7, gv + .02, 3.4, 3.0, .16))
            m.wall("concrete_panel" if lod == 0 else "flat", wl, ops if lod == 0 else (), color=POD)
            for (u0, gw) in bays:
                if lod == 0:
                    m.panel("plaster", wl, u0 + .02, gv + .12, gw - .04, gll - .04, -.80,
                            _tint(INTER, r.uniform(.85, 1.25)))
                    m.panel("glass_shop", wl, u0, gv + .10, gw, gll, -.06, _tint(GLASS, r.uniform(.75, 1.15)))
                    m.panel("flat", wl, u0 + .02, gv + .10 + gll - .45, gw - .04, .42, -.04, "#93a0a6")
                    m.block("metal_dark", wl, u0 + gw - .04, gv + .06, .08, gll + .06, -.04, .06, FRAME_D)
                    if r.random() < .3:
                        m.panel("plaster", wl, u0 + .25, gv + .55, .85, 1.15, -.76,
                                r.choice(("#b9ad92", "#7a5a44", "#5d6c68")))
                else:
                    m.panel("glass_shop", wl, u0, gv + .10, gw, gll, .02, GLASS)
                m.block("metal_dark", wl, u0 - .03, gv + .05, .07, gll + .08, -.04, .06, FRAME_D)
            m.block("metal_dark", wl, 0, gv + .05 + gll, wl.L, .08, -.04, .06, FRAME_D)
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
        # ---------------- entrance, casino, gallery, artworks
        if is_boul:
            _vest(m, wl, ENT_AT, gv, lod)
            if lod == 0:
                for hs in (-2.3, 2.3):
                    wall_lamp(m, wl, ENT_AT + hs, gv + 2.75, r)
            # casino board above the glazing at the gambling POI
            bw = 3.4
            m.block("metal_dark", wl, CAS_AT - bw / 2, gv + 2.98, bw, .92, .02, .14, "#3c332c")
            _text(m, wl, CAS_AT - _text_width(.60, "АНЕЛ") / 2, gv + 3.14, .60, "АНЕЛ",
                  "#d8b45a", .16, .24)
            if lod == 0:      # framed posters centred inside shop bays, clear of door and board
                taken = set()
                for at in ART_ATS:
                    k = min((j for j in range(len(bays)) if j not in taken),
                            key=lambda j: abs(bays[j][0] + bays[j][1] / 2 - at))
                    taken.add(k)
                    c = bays[k][0] + bays[k][1] / 2
                    if abs(c - ENT_AT) < 2.4 or abs(c - CAS_AT) < 2.2:
                        continue
                    au = c - .525
                    m.block("plaster", wl, au - .09, gv + .95, 1.23, 1.53, .02, .08, "#9a917d")
                    m.panel("plaster", wl, au, gv + 1.04, 1.05, 1.35, .11, r.choice(ART))
        elif i == 4:
            _text(m, wl, min(max(GAL_AT - _text_width(.42, "ГАЛЕРИЯ") / 2, .3), wl.L - 6.0),
                  gv + 3.55, .42, "ГАЛЕРИЯ", LETTER, .04, .14)
        # faint plaster patches so the render is not factory-clean
        if not party and lod == 0:
            for _ in range(r.randint(1, 2)):
                pu = r.uniform(.3, max(.4, wu.L - 2.0))
                pv_ = r.uniform(.3, N_UP * STOREY - 1.6)
                m.panel("plaster", wu, pu, pv_, r.uniform(.8, 1.8), r.uniform(.4, .9), .025,
                        _tint(wc, r.uniform(.9, .97)))

    # ---------------- hotel name on the parapet, boulevard side
    wp = Wall(R[2], R[3], z1, z1 + PARA_H)
    _text(m, wp, (wp.L - _text_width(.78, "ХОТЕЛ АНЕЛ")) / 2, .12, .78, "ХОТЕЛ АНЕЛ", LETTER, .04, .16)

    # ---------------- flat roof + small clutter
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    if lod == 0:
        from shapely.geometry import Polygon, Point
        poly = Polygon(ring)
        c = poly.representative_point()
        m.box("plaster", (c.x, c.y, z1 + 1.45), (3.4, 2.6, 2.9), math.degrees(
            math.atan2(*(np.array(R[3]) - np.array(R[2]))[::-1])), "#b0aca2")
        for f in ((-6.0, 4.0), (8.0, -5.0)):
            x, y = c.x + f[0], c.y + f[1]
            if poly.contains(Point(x, y)):
                m.box("metal", (x, y, z1 + .55), (1.6, 1.1, 1.1), 20, "#8b8f93")
                m.tube("metal_dark", [(x, y, z1 + 1.05), (x, y, z1 + 1.5)], .16, 8, "#5d6165")