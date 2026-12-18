"""Ministry of Finance (bul. Georgi S. Rakovski 102): a 1920s-30s eclectic government
block on a U-shaped footprint around a courtyard. Six floors of cream plaster with
white trim: a tall shopfront ground storey (red awnings on the street side), four
floors of regular windows between white pilasters, a smaller top floor under a deep
main cornice and a dark parapet band. On the Rakovski facade a monumental section
with a tall arched portal, arched windows and little balconies; air conditioners
dot the upper floors like in the photo.

Params: wall_color, accent, roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng, ground
from arch.utility import _ccw, walls, _tint
from parts.roofs import flat_roof
from parts.shops import shopfront
from parts.clutter import ac_unit

WALL = "#e6ddc6"        # sun-faded cream plaster
WALL2 = "#efe7d2"       # lighter plaster for the monumental section
TRIM = "#f5f0e1"        # white carved trim
GLASS = "#5d6a75"       # dark sky glass
PLINTH = "#a29b8c"      # grey granite plinth
DOOR = "#3b3e36"        # dark portal door
AWN = "#8c2f28"         # red awning canvas
AWN_D = "#6f241f"
DECK = "#57544e"        # dark parapet band / roof edge
STONE = "#c3bcab"

SHOPS_H = 4.0           # ground storey height
FL = [4.75, 8.25, 11.75, 15.25]   # window sills of floors 1-4 above zg
FL5 = 18.75             # top floor sill
CORN = 21.35            # main cornice level above zg


# ------------------------------------------------------------------ small helpers
def _qo(m, mat, a, b, c, d, color, out):
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *((a, d, c, b) if float(np.dot(n, out)) < 0 else (a, b, c, d)), color)


def _win(m, w, u, v, wd, h, r, arch=False, bal=False):
    """Regular window: recessed glass, white frame, sill, mullions, lintel."""
    m.panel("glass", w, u + .05, v + .05, wd - .1, h - .1, -.07, _tint(GLASS, r.uniform(.9, 1.15)))
    m.block("pvc", w, u - .06, v - .03, .06, h + .09, .02, .07, TRIM)
    m.block("pvc", w, u + wd, v - .03, .06, h + .09, .02, .07, TRIM)
    m.block("pvc", w, u - .06, v + h, wd + .12, .08, .02, .07, TRIM)
    m.block("concrete", w, u - .11, v - .1, wd + .22, .09, .02, .13, STONE)
    m.panel("pvc", w, u + wd / 2 - .025, v, .05, h, .0, TRIM)
    m.panel("pvc", w, u, v + h * .68, wd, .05, .0, TRIM)
    if arch:                                             # segmental head on a plaster band
        m.block("plaster", w, u - .14, v + h + .08, wd + .28, .5, .02, .1, TRIM)
        m.panel("glass", w, u + wd * .2, v + h + .16, wd * .6, .34, .11, _tint(GLASS, .9))
    if bal:                                              # little balcony rail under the window
        m.block("plaster", w, u - .45, v - .62, wd + .9, .12, 0, .62, TRIM)
        m.block("metal_dark", w, u - .45, v + .38, wd + .9, .05, .56, .6, "#43474a")
        for k in range(7):
            uu = u - .4 + k * (wd + .8) / 6
            m.block("metal_dark", w, uu - .02, v - .5, .04, .88, .56, .6, "#43474a")


def _awning(m, w, u0, u1, v, out=1.55, h=.75):
    """Sloped red canvas awning with a valance."""
    n = np.array([w.n[0], w.n[1], 0.0])
    a0, a1 = w.at(u0, v, .1), w.at(u1, v, .1)
    b0, b1 = w.at(u0, v - h, out), w.at(u1, v - h, out)
    m.quad("fabric", a0, a1, b1, b0, AWN)
    m.quad("fabric", b0, b1, (b1[0], b1[1], b1[2] - .22), (b0[0], b0[1], b0[2] - .22), AWN_D)
    for uu in (u0 + .1, u1 - .1):                        # slender supports
        m.tube("metal_dark", [w.at(uu, v - h - .2, out - .05), w.at(uu, v - .05, .05)], .02, 5)


def _pilaster(m, w, u, v0, v1, wd=.34, proj=.09):
    m.block("plaster", w, u - wd / 2, v0, wd, v1 - v0, 0, proj, _tint(WALL, 1.05))
    m.block("plaster", w, u - wd / 2 - .06, v1 - .2, wd + .12, .2, 0, proj + .04, TRIM)


def _portal(m, w, uc, gv, lod, r):
    """Monumental arched portal on the Rakovski facade."""
    n = np.array([w.n[0], w.n[1], 0.0])
    hw, dh, rad = 1.5, 2.9, 1.5
    v = gv
    if lod < 2:                                          # rusticated surround
        for s0, s1 in ((-hw - .55, -hw), (hw, hw + .55)):
            m.block("plaster", w, uc + s0, v, s1 - s0, dh + rad, .02, .16, TRIM)
        K = 12
        for k in range(K):
            a0, a1 = math.pi * k / K, math.pi * (k + 1) / K
            p0 = (uc + hw * math.cos(a0), v + dh + rad * math.sin(a0))
            p1 = (uc + hw * math.cos(a1), v + dh + rad * math.sin(a1))
            q0 = (uc + (hw + .55) * math.cos(a0), v + dh + (rad + .55) * math.sin(a0))
            q1 = (uc + (hw + .55) * math.cos(a1), v + dh + (rad + .55) * math.sin(a1))
            _qo(m, "plaster", w.at(*p0, .02), w.at(*p1, .02), w.at(*q1, .02), w.at(*q0, .02), TRIM, n)
        m.block("plastic", w, uc - .16, v + dh + rad - .15, .32, .55, .02, .22, _tint(TRIM, .9))   # keystone
        m.block("plaster", w, uc - hw - .8, v + dh + rad + .55, 2 * hw + 1.6, .3, .02, .24, TRIM)  # shelf
        if lod == 0:
            for du in (-hw - 1.15, hw + 1.15):           # paired pilasters either side
                m.block("plaster", w, uc + du - .2, v, .4, dh + rad + .4, .02, .13, TRIM)
                m.block("plaster", w, uc + du - .28, v + dh + rad + .4, .56, .24, .02, .17, TRIM)
            m.block("plastic", w, uc + hw + 1.9, v + 2.4, .5, .7, .02, .07, DOOR)   # name plaque
    # door leaf with the lattice pattern
    m.panel("door", w, uc - hw + .1, v + .05, 2 * hw - .2, dh - .1, -.08, DOOR)
    for k in range(1, 4):
        m.panel("metal_dark", w, uc - hw + .1, v + .05 + k * (dh - .1) / 4, 2 * hw - .2, .04, -.06, "#565a50")
    m.panel("glass", w, uc - hw + .25, v + dh - .55, 2 * hw - .5, .5, -.07, _tint(GLASS, .8))


# ------------------------------------------------------------------ one facade wall
def _wall(m, w, e, lod, r, gv, shops, portal=None, grand=False):
    L = w.L
    wc = WALL2 if grand else WALL
    if lod == 2 or L < 1.2:
        m.wall("flat" if lod == 2 else "plaster", w, color=wc)
        return
    ops, meta = [], []
    nb = max(1, round(L / 3.3))
    s = L / nb
    floors = [(f, FL[f], 2.55, 1.55) for f in range(4)] + [(4, FL5, 1.65, 1.25)]
    for f, v0, hh, ww in floors:
        v = gv + v0
        ww = min(ww, s - 1.2)
        if ww < .7:
            continue
        for k in range(nb):
            u = k * s + (s - ww) / 2
            if u < .9 or u + ww > L - .9:
                continue
            if portal and abs(u + ww / 2 - portal) < 2.6 and f == 0:
                continue
            if grand and f < 2 and u + ww / 2 < 13.5:
                ops.append(Opening(u, v + .55, ww, hh, .16))     # arched heads: taller opening
                meta.append((f, u, v + .55, ww, hh, True))
                continue
            ops.append(Opening(u, v, ww, hh, .16))
            meta.append((f, u, v, ww, hh, False))
    if portal:
        ops.append(Opening(portal - 1.5, gv + .02, 3.0, 4.4, .16))
    cut = m.wall("plaster", w, ops, color=wc)
    m.block("plaster", w, 0, 0, L, gv + .5, .02, .08, PLINTH)
    if lod >= 1:
        for f, u, v, ww, hh, arch in meta:
            m.panel("glass", w, u, v, ww, hh, .02, GLASS)
        if portal:
            m.panel("door", w, portal - 1.4, gv + .1, 2.8, 4.3, -.02, DOOR)
        return
    for f, u, v, ww, hh, arch in meta:
        _win(m, w, u, v, ww, hh, r, arch=arch,
             bal=(grand and f == 0 and u + ww / 2 < 13.5 and r.random() < .8))
    for k in range(nb + 1):                                 # pilasters on floors 1-2
        u = k * s
        if u < .9 or u > L - .9:
            continue
        _pilaster(m, w, u, gv + 4.05, gv + 11.7)
    if portal:
        _portal(m, w, portal, gv, lod, r)
    if shops:
        for k in range(nb):
            u0, u1 = k * s + .18, (k + 1) * s - .18
            if portal and u0 < portal + 2.2 and u1 > portal - 2.2:
                continue
            if r.random() < .12:
                m.panel("plaster", w, u0, gv + .1, u1 - u0, SHOPS_H - .35, .02, _tint(wc, .88))
                continue
            shopfront(m, w, u0, u1, gv + .1, SHOPS_H - .35, lod, r,
                      name="Клуб на финансиста" if (e and k == 1) else None, kind="cafe")
        _awning(m, w, .5, L - .5, gv + 3.3)
        for k in range(1, nb):                              # AC units on the shop fascia line
            if r.random() < .3:
                ac_unit(m, w, k * s + .3, gv + 3.4, r)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or DECK
    gv = zg - z0
    R = ring
    ws = walls(ring, b.get("holes") or [], z0, z1)
    pois = b.get("pois") or []

    if lod == 2:
        m.prism("flat", ring, z0, z1, b.get("holes") or [], color=wc, top_mat="flat", top_color=rc)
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
        street = e and "road_dist" in e and e["road_dist"] < 15
        grand = i == 2                                     # the Rakovski facade
        portal = 16.0 if grand else None
        _wall(m, w, e, lod, r, gv, bool(street), portal, grand)

    for w in ws[len(R):]:                                  # courtyard
        m.wall("plaster", w[1], color=_tint(wc, .9))

    # ------------------------------------------------------------------ cornice and roof
    m.sweep("plaster", [(-.02, 0), (-.34, .13), (-.34, .34), (-.02, .45)], ring, zg + CORN, closed=True, color=TRIM)
    m.sweep("plaster", [(-.02, 0), (-.1, .06), (-.1, .55), (-.02, .62)], ring, z1 - .62, closed=True, color=_tint(DECK, 1.15))
    flat_roof(m, b, z1, lod, r, parapet=.55, color=rc)
    if lod == 0:
        # a row of small attic windows in the parapet band, like the photo
        for i in range(len(R)):
            e, w = ws[i]
            if w.L < 6 or (e and e.get("party", 0) > .5):
                continue
            n = max(1, round(w.L / 6.6))
            for k in range(n):
                u = (k + .5) * w.L / n
                m.panel("glass", w, u - .45, gv + z1 - zg - .55, .9, .45, .03, _tint(GLASS, .8))