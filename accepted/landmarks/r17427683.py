"""Койчева къща, Шипка 50 (r17427683).

A 1920s-30s bourgeois corner villa (reference photo r17427683_1.jpg): hexagon
plan with a notched south side, ochre pebble-dash over a dark stone plinth on
the entrance side and weathered grey render with light trim on the veranda
side (two-tone corner, as in the photo), a
full-width wooden veranda (deck, railing, posts, canopy with a scalloped
valance) along the long ESE facade, tall dark-framed windows with fan-light
arches on the upper floors, and the entrance (data: edge 5, Шипка) with a stoop,
a small awning, a "50" plaque and a Bulgarian flag. Hipped red-tile roof.

Params: wall_color, roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening

PLINTH = 0.75           # dark stone plinth
F1 = 3.00               # top of ground storey / veranda deck
F2 = 6.30               # top of veranda canopy zone / floor 2 head
COR0, EAVES = 9.20, 9.50
DECK = 1.50             # veranda deck depth
CAN = 1.75              # canopy depth

OCHRE = "#cfb586"       # sun-faded ochre pebble-dash
PLINE = "#6f6a63"       # dark stone plinth
WHITE = "#e8e2d2"       # cornice, sills
WOOD = "#5a4632"        # veranda posts, canopy
WOOD2 = "#6b5a48"       # deck, rails
FRAME = "#39423c"       # dark green-black window frames
GRAYW = "#a29a8d"       # weathered grey render, veranda side (photo: two-tone corner)
LITE = "#d8d1c0"        # light trim on the grey wall
IRON = "#2b2d30"
GLASS = "#5d6f7c"
ROOF = "#a3523a"
DOOR = "#333d36"

# stroke glyphs (unit cap box) for the "50" plaque
GLYPH = {
    "5": (.62, [(0, 1, .62, 1), (.62, 1, .62, .55), (.62, .55, 0, .55), (0, .55, 0, .3), (0, .3, .62, .3), (.62, .3, .62, 0), (.62, 0, 0, 0)]),
    "0": (.62, [(0, 0, 0, 1), (0, 1, .62, 1), (.62, 1, .62, 0), (.62, 0, 0, 0)]),
}


def _tint(c, k):
    """Multiply a hex colour by k: deterministic per-edge weathering."""
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % max(0, min(255, round(x * k))) for x in v)


def _convexify(ring):
    """Andrew monotone chain hull (CCW). Drops the reflex south-nick vertex so
    the shared pitched_roof cannot compute an eave plane that sags through the
    concave notch (roofs.py is shared and must not be edited)."""
    pts = sorted(set(map(tuple, ring)))
    if len(pts) < 4:
        return [tuple(p) for p in ring]

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


class _RoofProxy:
    """Convex stand-in building handed to pitched_roof: the gutter / soffit /
    fascia planes then stay at eave height instead of leaking down the notch."""

    def __init__(self, b, ring):
        self.ring = [list(p) for p in ring]
        self.holes = []
        self.zg = b.zg
        self.id = b.id
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        self.box = [max(xs) - min(xs), max(ys) - min(ys)]
        s = 0.0
        for k in range(len(ring)):
            x0, y0 = ring[k]; x1, y1 = ring[(k + 1) % len(ring)]
            s += x0 * y1 - x1 * y0
        self.area = abs(s) / 2


def _text(m, w, u, v, h, s, color, n=.03, t=.14):
    """Flat stroke lettering on a wall plane; returns the width drawn."""
    x = u
    for ch in s:
        g = GLYPH.get(ch)
        if g:
            gw, segs = g
            for x0, y0, x1, y1 in segs:
                a, b = (x + x0 * h, v + y0 * h), (x + x1 * h, v + y1 * h)
                dx, dy = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dy) or 1.0
                px, py = -dy / L * t * h / 2, dx / L * t * h / 2
                m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
                       w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)
            x += (gw + .14) * h
        else:
            x += .4 * h
    return x - u


def _frame(m, w, u, v, wd, h, f=.05, n=.03, col=FRAME):
    """Flat rectangular frame around an opening."""
    Q = []
    def quad(a, b, c, d): Q.extend((a, b, c, a, c, d))
    a0, a1, b0, b1 = u, u + wd, v, v + h
    at = lambda uu, vv: w.at(uu, vv, n)
    quad(at(a0, b0), at(a1, b0), at(a1, b0 + f), at(a0, b0 + f))
    quad(at(a0, b1 - f), at(a1, b1 - f), at(a1, b1), at(a0, b1))
    quad(at(a0, b0 + f), at(a0 + f, b0 + f), at(a0 + f, b1 - f), at(a0, b1 - f))
    quad(at(a1 - f, b0 + f), at(a1, b0 + f), at(a1, b1 - f), at(a1 - f, b1 - f))
    m.tri("wood" if col == FRAME else "pvc", Q, color=col)


def _bars(m, w, u, v, wd, h, step=.22, t=.03, n=.05, col=IRON):
    """Vertical security bars."""
    k = u + step
    while k < u + wd - .05:
        m.block("metal_dark", w, k - t / 2, v, t, h, n - .01, n + .01, col)
        k += step


def _awin(m, w, u, v, wd, h, lod, bars=False, fc=FRAME):
    """Tall window: rect opening + surface-drawn semicircular fan-light above."""
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)
        return
    m.panel("glass", w, u, v, wd, h, -.07, GLASS)
    _frame(m, w, u, v, wd, h, col=fc)
    mw = .04
    m.block("wood", w, u + wd / 2 - mw / 2, v + .05, mw, h - .1, .02, .045, fc)
    if bars: _bars(m, w, u + .05, v + .05, wd - .1, h - .1)
    m.block("concrete", w, u - .06, v - .05, wd + .12, .05, 0, .08, WHITE)      # sill
    r, cx, cy = wd / 2, u + wd / 2, v + h                                       # fan-light
    NA = 6
    for k in range(NA):
        a0 = math.pi * k / NA; a1 = math.pi * (k + 1) / NA
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        m.tri("glass", [w.at(cx, cy, .015), w.at(p0[0], p0[1], .015), w.at(p1[0], p1[1], .015)], None, "#66757c")
    for k in range(NA + 1):                                                     # spokes
        a = math.pi * k / NA
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        dx, dy = px - cx, py - cy
        L = math.hypot(dx, dy) or 1
        m.quad("wood", w.at(cx - dy / L * .025, cy + dx / L * .025, .03), w.at(px - dy / L * .025, py + dx / L * .025, .03),
               w.at(px + dy / L * .025, py - dx / L * .025, .03), w.at(cx + dy / L * .025, cy - dx / L * .025, .03), fc)
    NR = 10
    for k in range(NR):                                                         # rim arc
        a0 = math.pi * k / NR; a1 = math.pi * (k + 1) / NR
        p0 = (cx + (r + .05) * math.cos(a0), cy + (r + .05) * math.sin(a0))
        p1 = (cx + (r + .05) * math.cos(a1), cy + (r + .05) * math.sin(a1))
        q0 = (cx + (r - .01) * math.cos(a0), cy + (r - .01) * math.sin(a0))
        q1 = (cx + (r - .01) * math.cos(a1), cy + (r - .01) * math.sin(a1))
        m.quad("wood", w.at(q0[0], q0[1], .03), w.at(p0[0], p0[1], .03), w.at(p1[0], p1[1], .03), w.at(q1[0], q1[1], .03), fc)


def _flag_bg(m, w, u, v, r):
    """Bulgarian tricolour hanging from a wall bracket beside the entrance window:
    three stacked bands in a wall-parallel plane, sagging slightly at the fly end."""
    wd, bh, n, sag = .95, .21, .40, .05
    m.block("metal", w, u - .06, v - .30, .14, .34, -.01, .04, "#5c5f63")       # bracket plate
    m.tube("metal", [w.at(u, v, .04), w.at(u + wd, v + .02, n)], .018, 6, "#8f8c84")
    for col, dz in (("#f0efe8", 0.), ("#1e7a44", bh), ("#b22234", 2 * bh)):     # white / green / red
        m.quad("fabric", w.at(u, v - dz - bh, n), w.at(u + wd, v - dz - bh - sag, n),
               w.at(u + wd, v - dz - sag, n), w.at(u, v - dz, n), col)


def build(b, m, lod, r, P):
    from parts.roofs import pitched_roof
    from parts.clutter import wall_lamp, downpipe
    wall_c = P.get("wall_color") or OCHRE
    roof_c = P.get("roof_color") or ROOF
    zg, z0 = b.zg, b.z0
    off = zg - z0
    R = b.ring
    E = {e["i"]: e for e in b.edges}
    n = len(R)

    def band(i, h0, h1):
        return Wall(R[i], R[(i + 1) % n], zg + h0, zg + h1)

    def plinth(i):
        return Wall(R[i], R[(i + 1) % n], z0, zg + PLINTH)

    # ------------------------------------------------------------ lod 2: flat masses
    if lod == 2:
        for i in range(n):
            wc = _tint(GRAYW if i == 4 else wall_c, 1 + .035 * math.sin(i * 2.7 + 1.3))
            m.wall("flat", plinth(i), color=PLINE)
            m.wall("flat", band(i, PLINTH, F1), color=wc)
            m.wall("flat", band(i, F1, F2), color=wc)
            m.wall("flat", band(i, F2, COR0), color=wc)
            m.wall("flat", band(i, COR0, EAVES), color=WHITE)
        pitched_roof(m, _RoofProxy(b, _convexify(b.ring)), zg + EAVES, lod, r, "hipped", 26, .85, roof_c, 0, 0)
        return

    # ------------------------------------------------------------ walls, band by band
    for i in range(n):
        wp = plinth(i)
        w1, w2, w3 = band(i, PLINTH, F1), band(i, F1, F2), band(i, F2, COR0)
        w4 = band(i, COR0, EAVES)
        wc = _tint(GRAYW if i == 4 else wall_c, 1 + .035 * math.sin(i * 2.7 + 1.3))
        L = wp.L
        g_ops, o1, o2 = [], [], []
        if L > 1.2:
            nb = max(1, round(L / 3.2))
            s = L / nb
            if i == 4:                                       # veranda facade: french doors
                for k in range(nb):
                    g_ops.append(Opening((k + .5) * s - .45, .5, .9, 1.5, .18))
                    o1.append(Opening((k + .5) * s - .75, .10, 1.5, 2.6, .18))
                for k in range(nb):
                    o2.append(Opening((k + .5) * s - .65, .35, 1.3, 1.9, .18))
            elif i == 5:                                     # entrance facade
                cu = 4.87
                g_ops.append(Opening(cu - .55, 0, 1.1, 2.2, .18))
                for k in (0, 2):
                    g_ops.append(Opening((k + .5) * s - .5, .5, 1.0, 1.5, .18))
                for k in range(nb):
                    if k == 1: continue
                    o1.append(Opening((k + .5) * s - .55, .3, 1.1, 2.2, .18))
                for k in range(nb):
                    o2.append(Opening((k + .5) * s - .6, .35, 1.2, 1.9, .18))
            else:
                for k in range(nb):
                    g_ops.append(Opening((k + .5) * s - .45, .5, .9, 1.5, .18))
                    o1.append(Opening((k + .5) * s - .55, .3, 1.1, 2.2, .18))
                    o2.append(Opening((k + .5) * s - .6, .35, 1.2, 1.9, .18))
        m.wall("stone", wp, color=PLINE)
        m.wall("plaster_rough", w1, g_ops, color=wc)
        m.wall("plaster_rough", w2, o1, color=wc)
        m.wall("plaster_rough", w3, o2, color=wc)
        m.wall("plaster", w4, color=WHITE)
        if L > 1.2:
            m.block("plaster", w4, 0, 0, L, EAVES - COR0, -.02, .10, WHITE)        # cornice proud
            m.block("concrete", w1, 0, 0, L, .06, -.01, .05, WHITE) if i == 5 else None

    # ------------------------------------------------------------ windows
    for i in range(n):
        L = E[i]["len"]
        if L <= 1.2: continue
        nb = max(1, round(L / 3.2))
        s = L / nb
        w1, w2, w3 = band(i, PLINTH, F1), band(i, F1, F2), band(i, F2, COR0)
        if i == 4:
            for k in range(nb):
                _awin(m, w1, (k + .5) * s - .45, .5, .9, 1.5, lod, bars=not lod, fc=LITE)
                u, v = (k + .5) * s - .75, .10
                if lod:
                    m.panel("glass", w2, u, v, 1.5, 2.6, .02, GLASS)
                else:
                    m.panel("glass", w2, u, v, 1.5, 2.6, -.07, GLASS)
                    _frame(m, w2, u, v, 1.5, 2.6, col=LITE)
                    m.block("wood", w2, u + .73, v + .05, .04, 2.5, .02, .045, LITE)
                    m.block("wood", w2, u, v + 1.28, 1.5, .05, .02, .045, LITE)
        elif i == 5:
            cu = 4.87
            for k in (0, 2):
                _awin(m, w1, (k + .5) * s - .5, .5, 1.0, 1.5, lod, bars=not lod)
            for k in range(nb):
                if k == 1: continue
                _awin(m, w2, (k + .5) * s - .55, .3, 1.1, 2.2, lod)
            for k in range(nb):
                _awin(m, w3, (k + .5) * s - .6, .35, 1.2, 1.9, lod)
        else:
            for k in range(nb):
                _awin(m, w1, (k + .5) * s - .45, .5, .9, 1.5, lod, bars=not lod)
                _awin(m, w2, (k + .5) * s - .55, .3, 1.1, 2.2, lod)
                _awin(m, w3, (k + .5) * s - .6, .35, 1.2, 1.9, lod)
    if lod == 0:
        for i in (4, 5):
            downpipe(m, band(i, PLINTH, F1), E[i]["len"] - .15, 0, F1 - PLINTH)

    # ------------------------------------------------------------ veranda on edge 4
    w4 = Wall(R[4], R[5], zg + F1, zg + F2)
    L4 = E[4]["len"]
    if lod == 2:
        m.block("flat", band(4, F1 - .12, F1), 0, 0, L4, .12, 0, DECK, WOOD2)
    else:
        m.block("wood", band(4, F1 - .12, F1), -.05, 0, L4 + .1, .12, 0, DECK, WOOD2)       # deck slab
        wdv = Wall(R[4], R[5], zg + F1, zg + F1 + 1.2)
        m.block("wood", wdv, 0, .02, L4, .10, DECK - .16, DECK - .04, WOOD2)                # bottom rail
        m.block("wood", wdv, -.03, 1.02, L4 + .06, .10, DECK - .20, DECK - .02, WOOD2)      # top rail
        nb = int((L4 - .3) / .26)
        if not lod:
            for k in range(nb):
                u = .15 + (k + .5) * (L4 - .3) / nb
                m.block("wood", wdv, u - .025, .12, .05, .90, DECK - .12, DECK - .06, WOOD2)    # balusters
        for k in range(5):                                                                  # posts to canopy
            u = min(max(k * L4 / 4, .07), L4 - .14)
            m.block("wood", w4, u, 0, .14, F2 - F1, DECK - .22, DECK - .08, WOOD)
        m.block("wood", band(4, F2, F2 + .16), -.12, 0, L4 + .24, .16, 0, CAN, WOOD)        # canopy slab
        m.block("wood", Wall(R[4], R[5], zg + F2 - .30, zg + F2), -.12, 0, L4 + .24, .30, CAN - .06, CAN - .02, WOOD)  # valance
        nr = int((L4 + .24) / .24)                                                          # scalloped valance edge
        wsv = Wall(R[4], R[5], zg + F2 - .42, zg + F2 - .28)
        if not lod:
            for k in range(nr):
                u = -.12 + (k + .5) * (L4 + .24) / nr
                m.tri("wood", [wsv.at(u - .11, 0, CAN - .04), wsv.at(u + .11, 0, CAN - .04),
                               wsv.at(u, .10, CAN - .04)], None, WOOD)

    # ------------------------------------------------------------ entrance (edge 5)
    w5 = Wall(R[5], R[0], z0, zg + F1)
    w2e = band(5, F1, F2)
    cu = 4.87
    if lod:
        m.panel("door", w5, cu - .5, off + PLINTH, 1.0, 2.2, .02, DOOR)
    else:
        m.block("concrete", w5, cu - .8, off, 1.6, .375, 0, .50, "#8d887e")                # stoop
        m.block("concrete", w5, cu - .68, off + .375, 1.36, .375, 0, .30, "#8d887e")
        m.block("wood", w5, cu - .69, off + PLINTH, .14, 2.36, .005, .08, "#4a3a2c")       # dark wood surround
        m.block("wood", w5, cu + .55, off + PLINTH, .14, 2.36, .005, .08, "#4a3a2c")
        m.block("wood", w5, cu - .69, off + PLINTH + 2.20, 1.38, .18, .005, .08, "#4a3a2c")
        m.block("wood", w5, cu - .62, off + PLINTH, .06, 2.2, -.28, -.04, "#4a3a2c")        # jambs
        m.block("wood", w5, cu + .56, off + PLINTH, .06, 2.2, -.28, -.04, "#4a3a2c")
        m.block("wood", w5, cu - .62, off + PLINTH + 2.14, 1.24, .08, -.28, -.04, "#4a3a2c")
        m.block("door", w5, cu - .5, off + PLINTH + .02, 1.0, 2.10, -.24, -.15, DOOR)
        m.panel("glass", w5, cu - .38, off + PLINTH + 1.35, .76, .62, -.25, "#5a6a72")
        m.block("wood", w5, cu - .80, off + 3.05, 1.60, .10, 0, 1.05, WOOD)                 # awning
        m.block("wood", w5, cu - .80, off + 2.93, 1.60, .12, .95, 1.07, WOOD)
        wall_lamp(m, w5, cu - 1.1, off + 2.3, r)
        m.block("plaster", w5, 2.60, off + 1.55, .42, .55, .005, .05, "#e9e6dc")            # plaque "50", under the flag
        _text(m, w5, 2.67, off + 1.66, .32, "50", "#2e3238", n=.06, t=.16)
        _flag_bg(m, w2e, 2.45, 2.30, r)

    # ------------------------------------------------------------ roof
    pitched_roof(m, _RoofProxy(b, _convexify(b.ring)), zg + EAVES, lod, r, "hipped", 26, .85, roof_c, 0, 1)

    # ------------------------------------------------------------ street furniture (lod 0 only)
    if lod:
        return
    p4, p5, p0 = (np.array(R[k], float) for k in (4, 5, 0))
    d4 = (p5 - p4) / np.linalg.norm(p5 - p4)
    n4 = np.array([d4[1], -d4[0]])
    d5 = (p0 - p5) / np.linalg.norm(p0 - p5)
    n5 = np.array([d5[1], -d5[0]])

    def fence(wa, u0, u1, gap=None):
        runs = [(u0, u1)] if not gap else [(u0, gap[0]), (gap[1], u1)]
        for a, bb in runs:
            if bb - a < .3: continue
            for u in (a, bb):
                m.tube("metal_dark", [wa.at(u, 0, 0), wa.at(u, 1.0, 0)], .025, 6, "#43464a")
            for vv in (1.0, .08):
                m.tube("metal_dark", [wa.at(a, vv, 0), wa.at(bb, vv, 0)], .02, 6, "#43464a")
            k = int((bb - a) / .24)
            for j in range(1, k):
                u = a + j * (bb - a) / k
                m.quad("metal_dark", wa.at(u, .05, 0), wa.at(u + .016, .05, 0),
                       wa.at(u + .016, .94, 0), wa.at(u, .94, 0), "#43464a")

    f4 = Wall(p4 + n4 * 1.3, p5 + n4 * 1.3, zg - .05, zg + 1.0)
    fence(f4, .3, f4.L - .3)
    f5 = Wall(p5 + n5 * 1.3, p0 + n5 * 1.3, zg - .05, zg + 1.0)
    fence(f5, .3, f5.L - .3, gap=(cu - 1.0, cu + 1.0))