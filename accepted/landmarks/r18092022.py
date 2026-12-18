"""Сплендид Палас (Splendid Palace), малъор "Триадица", София.

A six-storey (21.9 m) office block from the socialist era, renovated into a
small neighbourhood mall on the corner of бул. Триадица / Веслец / Сердика.
The OSM outline is stepped (54 x 23 m) and every edge carries party=1.0 because
the way was unioned with its neighbours, but the road distances prove the south,
east and west sides face real streets (2.7 / 4.5 / 36.7 m) - those get the
shopfronts, the north steps get plain windows.

Modelled parts (metres above the first floor zg unless noted):
  - ground floor 0..4.0 from local pavement: glass shopfronts with fascia
    light-boxes along edges 0 (Триадица, 54 m), 1 (Веслец) and 8 (Сердика);
    the big glass mall entrance with canopy on edge 0;
  - floors 2..6: dusty plaster, punched windows 1.7 x 1.8 on a 3.2 m bay,
    string course over the shops, a few AC units;
  - the name "СПЛЕНДИД ПАЛАС" in white block letters on a dark board on the
    top band of the south facade - the sign people recognise;
  - flat roof, parapet, vents.

Params: wall_color, roof_color, sign.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import facade
from parts.clutter import ac_unit
from parts.roofs import flat_roof
from parts.shops import shopfront

# ---- colours (muted)
PLASTER = "#c9c0aa"        # dusty sun-faded plaster
PLASTER2 = "#d3cab4"       # top band / pilaster hints
BAND = "#b0a78f"           # string course
DARK = "#3a3f45"           # sign board, recesses
LETTER = "#f2efe6"
ROOF = "#8f8b84"
PLAIN = "#b9b09a"          # back faces, duller

GF_H = 4.0                 # ground floor height above local pavement
UH = 3.5                   # upper floor height
FLOORS = 5                 # window rows (floors 2..6)
WW, WH = 1.7, 1.8
SILL = 0.95
BAY = 3.2
SIGN_TEXT = "СПЛЕНДИД ПАЛАС"
SIGN_EDGE = 0              # name on the long south facade (бул. Триадица)
ENT_U = 20.0               # mall entrance position along edge 0
SHOP_EDGES = {0, 1, 8}     # street-facing shopfronts
WIN_EDGES = {0, 1, 2, 4, 5, 7, 8}   # edges that get upper windows

# POI names to hang on the fascia (metres along the edge)
POIS = {"r18092022": [(1, 10.87, "При шопите"), (0, 11.35, "Macondo"), (0, 13.26, "Бобина"),
                      (8, 16.7, "Елемент")]}

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (2.2, 0), (4, 7), (2.8, 7)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), [(0, 0), (1.2, 0), (1.2, 6), (.2, 6)], [(3.8, 0), (5, 0), (4.8, 6), (3.8, 6)]],
    "Е": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.2, 4), (0, 0, 5, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b.ring]
    color = P.get("wall_color") or PLASTER
    sign = P.get("sign") or SIGN_TEXT

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=color)
        return

    pois = [(e, a, n) for (e, a, n) in POIS.get(b.id, [])]
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = Wall(p, q, z0, z1)
        L = w.L
        if L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        gm = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        gv = max(gm - z0, 0.0)                 # local pavement on the wall frame
        top_v = zg + (z1 - zg) - z0            # eaves in wall frame

        if lod == 1:
            m.wall("plaster", w, color=color)
            if i in WIN_EDGES:
                for f in range(FLOORS):
                    v = zg - z0 + GF_H - .15 + f * UH
                    m.panel("glass", w, .5, v + SILL, L - 1.0, WH, .02, "#5d6c78")
            if i in SHOP_EDGES:
                m.panel("glass_shop", w, .4, gv + .2, L - .8, GF_H - 1.1, .03, "#6f7f88")
                m.block("plastic", w, .4, gv + GF_H - .8, L - .8, .6, .02, .16, DARK)
            m.panel("concrete", w, 0, zg - z0 + GF_H - .3, L, .3, .06, BAND)
            continue

        # ---- ground floor
        if i in SHOP_EDGES:
            segs, names = _segments(L, i, pois)
            bay = None
            for (u0, u1), nm in zip(segs, names):
                if i == SIGN_EDGE and abs((u0 + u1) / 2 - ENT_U) < 4.2:
                    bay = (min(bay[0], u0), max(bay[1], u1)) if bay else (u0, u1)
                    continue                    # leave the entrance bay to _mall_entrance
                shopfront(m, w, u0, u1, gv, GF_H - .25, 0, r, name=nm)
            m.panel("concrete", w, 0, zg - z0 + GF_H - .3, L, .3, .06, BAND)
            if i == SIGN_EDGE and bay:
                _mall_entrance(m, w, ENT_U, gv, zg, z0, bay, color, r)
        else:
            # back / side faces: dull plaster, dark base band, no shops
            m.wall("plaster", w, color=PLAIN)
            m.panel("concrete", w, 0, zg - z0 + GF_H - .3, L, .3, .06, BAND)

        # ---- upper floors: punched windows
        if i in WIN_EDGES and i not in SHOP_EDGES or (i in SHOP_EDGES and lod == 0):
            wu = w.sub(0, L, z0 + zg - z0 + GF_H - .3, z1)
            facade(m, wu, 0, r, "plaster", color, FLOORS, max(1, round(L / BAY)),
                   UH, 0.0, ww=WW, wh=WH, sillh=SILL + .35 - (GF_H - .3) + (GF_H - .3),
                   style="white")
            if lod == 0 and r.random() < .99:
                n = max(1, round(L / BAY))
                for k in range(n):
                    if r.random() < .18:
                        ac_unit(m, wu, (k + .5) * L / n - .35, 1.1, r)
            # top band under the eaves
            m.block("plaster", wu, 0, wu.H - .8, L, .8, 0, .07, PLASTER2)
            # thin string course at every slab line, for horizontal rhythm
            for f in range(1, FLOORS):
                m.block("plaster", wu, 0, .3 + f * UH - .11, L, .22, 0, .05, BAND)

    # ---- the name sign on the south facade
    w = Wall(ring[SIGN_EDGE], ring[(SIGN_EDGE + 1) % len(ring)], z0, z1)
    h = 1.05
    tw = text_width(sign, h)
    u0 = w.L / 2 - tw / 2
    v0 = (z1 - z0) - 2.15
    if lod == 0:
        m.block("flat", w, u0 - .8, v0 - .35, tw + 1.6, h + .7, 0, .1, DARK)
        block_text(m, w, u0, v0, sign, h, LETTER, .12, depth=.12)
    else:
        m.block("flat", w, u0 - .8, v0 - .35, tw + 1.6, h + .7, 0, .08, DARK)

    # ---- roof
    flat_roof(m, b, z1, lod, r, parapet=.6, color=P.get("roof_color") or ROOF,
              details=(lod == 0))
    if lod == 0:
        _roof_clutter(m, ring, z1, r)


def _roof_clutter(m, ring, z1, r):
    """Roof plant: AC boxes with vent stacks, deterministic positions inside ring."""
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def inside(x, y):
        ins = False
        for i in range(len(ring)):
            ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                ins = not ins
        return ins

    for _ in range(7):
        x = y = None
        for _ in range(24):
            px = x0 + 2.5 + r.random() * (x1 - x0 - 5.0)
            py = y0 + 2.5 + r.random() * (y1 - y0 - 5.0)
            if inside(px, py):
                x, y = px, py
                break
        if x is None:
            continue
        s = .7 + r.random() * .8
        q = [(x - s, y - s * .7), (x + s, y - s * .7), (x + s, y + s * .7), (x - s, y + s * .7)]
        m.prism("metal", q, z1 + .02, z1 + .5 + s * .5, [], top=True, color="#9aa0a2")
        if r.random() < .6:
            m.tube("metal_dark", [(x + s * .6, y, z1 + .4 + s * .5), (x + s * .6, y, z1 + 1.2)], .06, 5, "#6d7276")


def _segments(L, i, pois):
    """Shop units along the edge; a POI name goes to the unit that contains it."""
    u0, u1 = 1.2, L - 1.2
    n = max(1, round((u1 - u0) / 7.6))
    segs = [(u0 + k * (u1 - u0) / n, u0 + (k + 1) * (u1 - u0) / n - .18) for k in range(n)]
    names = [None] * n
    for e, at, nm in pois:
        if e != i:
            continue
        for k, (a, bb) in enumerate(segs):
            if a <= at <= bb:
                names[k] = nm
    return segs, names


def _mall_entrance(m, w, u, gv, zg, z0, bay, color, r):
    """Wide recessed glass entrance: portal wall fills exactly the shop bay that
    was skipped, dark reveal, glass wall, two door leaves, steel canopy, steps."""
    ww, dh = 4.4, 2.9
    top = zg - z0 + GF_H - .3                 # flush with the string course
    a0, a1 = bay
    pad = max(0.0, (ww + 1.4) - (a1 - a0)) / 2.0
    a0, a1 = a0 - pad, a1 + pad
    # portal wall with the door opening, so the bay is not a hole in the facade;
    # 30 cm of wall above the opening hides behind the string-course band
    wp = w.sub(a0, a1, z0, z0 + top + .3)
    m.wall("plaster", wp, [Opening(u - a0 - ww / 2, gv, ww, top - gv, .16)], color=color)
    # glazing flush with the facade, exactly like the shopfronts beside it
    # (recessed panes behind this opening do not survive the render pipeline)
    m.panel("glass_shop", w, u - ww / 2 + .05, gv + .05, ww - .1, top - gv - .1, .04, "#5d6c76")
    for s in (-1, 1):                                    # door leaves
        u0 = u + s * .78 - .7
        m.panel("glass", w, u0, gv + .05, 1.4, dh - .1, .07, "#46535d")
        m.block("metal", w, u0 - .03, gv, .06, dh, .06, .12, "#70767b")
        m.block("metal", w, u0 + 1.37, gv, .06, dh, .06, .12, "#70767b")
        m.block("metal_dark", w, u0 + s * .48 - .02, gv + .85, .04, .6, .12, .16, "#c8cbcd")
    m.block("metal", w, u - .03, gv, .06, dh, .06, .12, "#70767b")
    # fascia band over the opening, like the shop light-boxes
    m.block("plastic", w, u - 2.6, top - .68, 5.2, .52, .02, .16, DARK)
    # slim steel canopy on two rods from the wall
    m.block("metal_dark", w, u - 2.5, top + .12, 5.0, .10, 0, 1.15, "#4b5056")
    for s in (-1, 1):
        m.tube("metal_dark", [w.at(u + s * 2.2, top + .10, 1.08),
                              w.at(u + s * 2.2, top - 1.0, .05)], .035, 5, "#4b5056")
    # steps down to the pavement (ground varies along the facade; use the local one)
    xf, yf = w.at(u, gv, 1.0)[:2]
    d = (z0 + gv) - ground(xf, yf)
    if d > .12:
        nst = max(1, min(3, round(d / .17)))
        riser = d / nst
        for k in range(nst):
            m.block("concrete", w, u - ww / 2 - .3, gv - (k + 1) * riser, ww + .6, riser, 0, (k + 1) * .36, "#aaa69d")