"""Камбера и син (Житница 32): a 5-storey functionalist furniture showroom block from the
late socialist era, sitting in the shallow depression by the Житница service road. No
survey photos exist, so the look follows the map data + the general Sofia commercial-block
type: faded cream-ochre plaster on a concrete plinth, a full-width ground-floor showroom
glazing with dark aluminium mullions and a glass entrance, four floors of punched windows,
a flat roof with parapet, and the shop name "КАМБЕРА И СИН" in stroke letters on a dark
red fascia band over the long 53 m street facade.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening
from arch.utility import _ccw, walls, same, _tint
from parts.windows import window

PLASTER = "#cbc2aa"        # faded cream-ochre
PLASTER2 = "#c2b89e"
PLINTH = "#8f8a7e"         # concrete base
FASCIA = "#71302a"         # muted dark-red fascia band
LETTER = "#ece5d3"         # cream stroke letters
FRAME = "#3c4045"          # dark aluminium mullions
GLASS = "#5f7280"          # sky-reflecting shop glass
DOORGL = "#4a5a64"
ROOF = "#57544e"           # dark bitumen deck
TRIM = "#d8d0bc"           # cream trim lines on the fascia band
INTER = "#37342f"          # shop interior seen through the glazing
STAIN = "#9d947f"

NAME = "КАМБЕРА И СИН"
N_FLOORS_UP = 4            # showroom + 4 floors = 5 levels, 13.3 m


# ------------------------------------------------------------------ stroke lettering
# glyph strokes (x0, y0, x1, y1) in a 0.62 x 1.0 box, cap height 1, baseline y=0
GLYPHS = {
    "К": [(0, .02, 0, .98), (0, .52, .58, 1), (0, .52, .58, 0)],
    "А": [(0, 0, .31, 1), (.31, 1, .62, 0), (.12, .36, .50, .36)],
    "М": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .98, .31, .06), (.31, .06, .62, .98)],
    "Б": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .56, .5), (.56, .02, .56, .5), (0, .02, .56, .02)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5), (0, .02, .56, .02)],
    "Р": [(0, .02, 0, .98), (0, .98, .5, .98), (.5, .98, .5, .52), (0, .52, .5, .52)],
    "И": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .02, .62, .98)],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
}


def _solid(m, mat, P, color):
    """Box through 8 points (4 bottom, 4 top, same order); faces wound outwards."""
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0: q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke as a thin box on wall w, from (x0, y0) to (x1, y1), thickness t."""
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    if L < 1e-6: return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(A[0], A[1], n0), w.at(B[0], B[1], n0), w.at(C[0], C[1], n0), w.at(D[0], D[1], n0)]
    hi = [w.at(A[0], A[1], n1), w.at(B[0], B[1], n1), w.at(C[0], C[1], n1), w.at(D[0], D[1], n1)]
    _solid(m, mat, lo + hi, color)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    """Stroke-letter text on a wall; returns the width used."""
    t = .15 * h; x = 0.0
    for ch in s:
        if ch == " ": x += .42 * h; continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += .78 * h
    return x - u


def _text_width(h, s):
    return sum(.42 * h if ch == " " else .78 * h for ch in s) - .16 * h


# ------------------------------------------------------------------ helpers
def _free(r, L, v0, v1, op, n, pw=(.7, 1.9), ph=(.4, 1.0)):
    """n random wall rectangles that clear all openings (for plaster patches / stains)."""
    out = []
    for _ in range(n * 5):
        if len(out) >= n: break
        a = r.uniform(*pw); b = r.uniform(*ph)
        pu = r.uniform(.1, max(.2, L - .1 - a)); pv = r.uniform(v0, max(v0 + .01, v1 - b))
        if any(not (pu + a < o.u or pu > o.u + o.w or pv + b < o.v or pv > o.v + o.h) for o in op): continue
        out.append((pu, pv, a, b))
    return out


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    gv = zg - z0                      # ground-floor level above the wall base
    H = z1 - z0
    plinth = gv + .30                 # top of the concrete plinth
    g0, g1 = plinth, plinth + 2.90    # showroom glazing
    f0, f1 = g1, g1 + .90             # fascia band with the shop name
    st = (H - f1) / N_FLOORS_UP       # height of one upper floor
    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    # main facade: the longest wall that faces a road
    cands = [w for i, (e, w) in enumerate(ws) if (E.get(i) or {}).get("road_dist", 99) < 60]
    main = max(cands, key=lambda w: w.L) if cands else max((w for _e, w in ws), key=lambda w: w.L)

    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("plaster" if lod == 0 else "flat", w, color=wc); continue
        is_main = same(w, main)
        op, wins = [], []
        # --- ground floor: showroom glazing, entrance on the main wall
        n = max(1, round(w.L / 3.4)); s = w.L / n; gw = s - .30
        ent = ((w.L / 2 - 1.4, w.L / 2 + 1.4) if is_main else None)
        for k in range(n):
            u0 = k * s + .15
            if ent and u0 < ent[1] + .1 and u0 + gw > ent[0] - .1: continue
            op.append(Opening(u0, g0, gw, g1 - g0, .16))
        if ent: op.append(Opening(ent[0], gv, ent[1] - ent[0], g1 - gv, .16))
        # --- upper floors: punched windows
        nu = max(1, round(w.L / 3.2)); su = w.L / nu
        ww = min(1.9, su - 1.25)
        if ww > .6:
            for f in range(N_FLOORS_UP):
                vv = f1 + f * st + .78
                for k in range(nu):
                    uu = k * su + (su - ww) / 2
                    op.append(Opening(uu, vv, ww, 1.42, .16))
                    wins.append((uu, vv))
        m.wall("plaster" if lod == 0 else "flat", w, op if lod == 0 else (), wc)

        if lod == 1:
            # opaque dark panels (transparent "glass" quads in front of a flat wall
            # sort badly in the viewer); same hex as the lod-0 window glass
            m.panel("flat", w, .2, g0, w.L - .4, g1 - g0, .03, GLASS)
            for f in range(N_FLOORS_UP):
                m.panel("flat", w, .8, f1 + f * st + .78, w.L - 1.6, 1.42, .03, GLASS)
            m.block("plastic", w, 0, f0, w.L, f1 - f0, -.02, .10, FASCIA)
            if is_main:
                _text(m, w, (w.L - _text_width(.72, NAME)) / 2, f0 + .09, .72, NAME, LETTER, .12, .22)
            continue

        # ---------------- lod 0
        # plinth (skipped at the entrance)
        if ent:
            m.block("concrete", w, 0, 0, ent[0] - .02, plinth, -.02, .06, PLINTH)
            m.block("concrete", w, ent[1] + .02, 0, w.L - ent[1] - .02, plinth, -.02, .06, PLINTH)
        else:
            m.block("concrete", w, 0, 0, w.L, plinth, -.02, .06, PLINTH)
        # fascia band with cream trim lines top and bottom (photo 025: slim trimmed fascia)
        m.block("plastic", w, 0, f0, w.L, f1 - f0, -.02, .10, FASCIA)
        m.block("plastic", w, 0, f1 - .07, w.L, .07, .02, .13, TRIM)
        m.block("plastic", w, 0, f0, w.L, .06, .02, .13, TRIM)
        # showroom glazing: glass, mullions, rails
        for k in range(n + 1):
            m.block("metal_dark", w, k * s - .06, g0 - .06, .12, (g1 - g0) + .12, -.05, .05, FRAME)
        m.block("metal_dark", w, 0, g1 - .10, w.L, .10, -.05, .06, FRAME)
        m.block("metal_dark", w, 0, g0, w.L, .10, -.05, .06, FRAME)
        for k in range(n):
            u0 = k * s + .15
            if ent and u0 < ent[1] + .1 and u0 + gw > ent[0] - .1: continue
            # glass_shop is a metal .45 mirror: vary its tint per bay and add a light
            # sky-reflection band at the head, or the ribbon stays one flat sticker
            m.panel("glass_shop", w, u0, g0, gw, g1 - g0, -.07, _tint(GLASS, r.uniform(.72, 1.12)))
            m.panel("flat", w, u0 + .02, g1 - .55, gw - .04, .5, -.05, "#93a0a6")
            # shop interior behind the glass: dark backing + occasional poster, so the
            # glazing reads as depth instead of a flat sticker
            m.panel("plaster", w, u0, g0, gw, g1 - g0, -.90, _tint(INTER, r.uniform(.8, 1.25)))
            if r.random() < .30:
                pc = r.choice(("#8d4a3c", "#3f5a66", "#c9c0a8", "#5d6b4e"))
                pw_, ph_ = .8, 1.1
                pu = u0 + (gw - pw_) * r.uniform(.15, .85)
                pv_ = g0 + (g1 - g0 - ph_) * r.uniform(.25, .75)
                m.panel("plaster", w, pu, pv_, pw_, ph_, -.86, pc)
        # glass entrance: two leaves, mullion, handles, small canopy
        if ent:
            e0, e1 = ent
            for lu in (e0 + .07, e1 / 2 + .03):
                lw = (e1 - e0) / 2 - .10
                m.panel("glass", w, lu, gv + .05, lw, 2.35, -.06, DOORGL)
            m.block("metal_dark", w, e1 / 2 - .05, gv, .10, 2.5, -.05, .06, FRAME)
            m.block("metal_dark", w, e0, gv + 2.4, e1 - e0, .10, -.05, .06, FRAME)
            m.block("metal_dark", w, e0, gv, .08, 2.5, -.05, .06, FRAME)
            m.block("metal_dark", w, e1 - .08, gv, .08, 2.5, -.05, .06, FRAME)
            m.panel("glass_shop", w, e0 + .08, gv + 2.52, e1 - e0 - .16, g1 - gv - 2.60, -.07, GLASS)
            for hs in (-.16, .16):
                a = w.at(e1 / 2 + hs, gv + 1.0, .05); b2 = w.at(e1 / 2 + hs, gv + 1.7, .05)
                m.tube("metal", [a, b2], .022, 6, "#8f9296")
            m.block("metal_dark", w, e0 - .1, gv + 2.52, e1 - e0 + .2, .10, -.02, .55, FRAME)
        # upper windows
        for (uu, vv) in wins:
            p = r.random()
            stl = "white" if p < .38 else ("dark" if p < .60 else "brown")
            window(m, w, uu, vv, ww, 1.42, 0, stl, r, sill=r.random() < .75,
                   blind=r.random() < .22 and r.uniform(.15, .5))
        # weathering: patches in the spandrels, streaks under the band
        for (pu, pv, a, bq) in _free(r, w.L, f1 + .15, H - .2, op, r.randint(1, 3)):
            m.panel("plaster", w, pu, pv, a, bq, .025, _tint(wc, r.uniform(.88, .96)))
        for (pu, pv, a, bq) in _free(r, w.L, f1 - 1.3, f1 - .1, op, r.randint(1, 2), (.25, .6), (.5, 1.2)):
            m.panel("plaster", w, pu, pv, a, bq, .025, _tint(wc, .80))
        # service walls are never bare: corner downpipes + a high louver vent
        if not is_main and w.L > 2.5:
            for uu in (.2, w.L - .2):
                a = w.at(uu, .0, .075); b2 = w.at(uu, H - .25, .075)
                m.tube("metal_dark", [a, b2], .045, 6, "#6f6b62")
            m.panel("metal_dark", w, w.L / 2 - .25, H - 1.6, .5, .35, .03, "#55524b")
        if is_main:
            _text(m, w, (w.L - _text_width(.72, NAME)) / 2, f0 + .10, .72, NAME, LETTER, .12, .22)

    # ---------------- flat roof, own builder. parts.roofs.flat_roof would put three
    # stair houses abreast on the longest (street) edge - turrets on the roofline -
    # so the deck, parapet and one set-back bulkhead are built here instead.
    P = Polygon(ring)
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    m.sweep("plaster", [(-.15, 0.), (-.15, .5), (.15, .5), (.15, 0.)], ring, z1, closed=True, color=_tint(wc, .96))
    m.sweep("metal_dark", [(-.22, .48), (-.22, .545), (.22, .545), (.22, .48)], ring, z1, closed=True, color="#5c5f63")
    if lod == 0:
        band = P.difference(P.buffer(-.7, join_style=2))
        if not band.is_empty and band.area > .5:
            m.shape("gravel", band, z1 + .02, "#6b675f")
        p = P.representative_point()
        nrm = np.array(main.n, float)                      # facade outward normal
        dp = np.array([math.cos(math.radians(main.angle)), math.sin(math.radians(main.angle))])
        c = np.array([p.x, p.y]) - nrm * 5.5               # set back from the facade
        m.box("plaster", (c[0], c[1], z1 + 1.25), (3.0, 2.4, 2.5), main.angle, _tint(wc, .97))
        m.box("concrete", (c[0], c[1], z1 + 2.545), (3.12, 2.52, .09), main.angle, "#a8a49b")
        q0, q1 = c - nrm * 1.21 - dp * .45, c - nrm * 1.21 + dp * .45
        for e in ((q0, q1), (q1, q0)):                     # door both windings: single-sided safe
            m.quad("door", (*e[0], z1 + .02), (*e[1], z1 + .02), (*e[1], z1 + 2.02), (*e[0], z1 + 2.02), "#5d4630")
        for f in (-2.2, 1.6):                              # vent stubs beside the bulkhead
            x, y = c[0] + dp[0] * f + nrm[0] * .9, c[1] + dp[1] * f + nrm[1] * .9
            m.tube("metal_dark", [(x, y, z1 - .05), (x, y, z1 + .65)], .09, 6, "#5d6165")
        ax, ay = c[0] + dp[0] * 2.2 - nrm[0] * .8, c[1] + dp[1] * 2.2 - nrm[1] * .8
        m.box("concrete", (ax, ay, z1 + .06), (.9, .7, .12), main.angle, "#a5a19a")
        m.box("plastic", (ax, ay, z1 + .40), (.8, .6, .56), main.angle, "#c6c4bd")