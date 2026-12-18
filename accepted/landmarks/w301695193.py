"""Embassy of South Africa, Шипка 7 (w301695193).

A grand 1920s-30s neoclassical villa (reference photo w301695193_1.jpg):
rectangular plan 17.9 x 14.7 m, rotated ~15 deg. Cream pebble-dash over a grey
plinth, tall white-framed diamond-grilled windows, a white balustrade balcony
over the left half of the front facade, a strong white cornice, an attic storey
with shuttered windows and a low hipped red-tile roof. The entrance (data:
edge 2) is a dark-green door in a white portal under a flat canopy, flanked by
two ground-based flag poles (South Africa, EU) with hanging flags, spruces in
planters, an iron rail fence and a white guard kiosk.

Params: wall_color (rough-cast), roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening

PLINTH = 0.70           # grey stone plinth
G1 = 3.60               # top of ground storey (string course starts)
SC1 = 3.85              # top of the white string course
L2T = 7.00              # top of the piano nobile wall
COR1 = 7.35             # top of the white cornice band
ATT1 = 8.95             # eaves
BAL0, BALH = 3.90, 1.00   # balustrade: bottom, height
FENCE_H = 1.00

CREAM = "#e0d7c2"       # pebble-dash, faded ivory (desaturated, as in the photo)
CREAM2 = "#dbd1b6"      # slightly deeper tone, piano nobile
PLINE = "#918b83"       # grey stone plinth
WHITE = "#ece7da"       # white trim, balustrade
ROOF = "#a8523c"        # muted terracotta tiles
IRON = "#2b2d30"        # window grilles
GLASS = "#5d6f7c"       # sky glass
DOOR = "#3d4a40"        # dark green door
TRIMC = "#e4ddcb"       # sills, string courses

# stroke glyphs (unit cap box) for the plaque: the letters of "ЮЖНА АФРИКА"
GLYPH = {
    "Ю": (.80, [(0, 0, 0, 1), (.8, 0, .8, 1), (0, .5, .8, .5)]),
    "Ж": (1.0, [(.5, 0, .5, 1), (0, .12, 0, .88), (1, .12, 1, .88), (0, .88, 1, .88), (0, .12, 1, .12)]),
    "Н": (.66, [(0, 0, 0, 1), (.66, 0, .66, 1), (0, .5, .66, .5)]),
    "А": (.70, [(0, 0, .35, 1), (.35, 1, .7, 0), (.14, .35, .56, .35)]),
    "Ф": (1.0, [(.5, -.06, .5, 1.06), (0, .22, 0, .78), (1, .22, 1, .78), (0, .78, 1, .78), (0, .22, 1, .22)]),
    "Р": (.62, [(0, 0, 0, 1), (0, 1, .55, 1), (.55, 1, .62, .85), (.62, .85, .62, .65), (.62, .65, .5, .55), (.5, .55, 0, .55)]),
    "И": (.70, [(0, 1, 0, 0), (0, 0, .7, 1), (.7, 1, .7, 0)]),
    "К": (.66, [(0, 0, 0, 1), (0, .52, .62, 1), (0, .52, .62, 0)]),
}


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


def _grille(m, w, u, v, wd, h, step=.26, t=.028, color=IRON, n=.05):
    """Diamond-security grille: 45 deg bars both ways, clipped to the opening."""
    for k0, k1, fx, fy in ((u - (v + h), u + wd - v, lambda x, k: x - k, lambda y, k: y + k),
                           (u + v, u + wd + v, lambda x, k: k - x, lambda y, k: k - y)):
        k = math.ceil(k0 / step) * step
        while k <= k1:
            pts = []
            for x in (u, u + wd):
                y = fx(x, k)
                if v - 1e-6 <= y <= v + h + 1e-6: pts.append((x, y))
            for y in (v, v + h):
                x = fy(y, k)
                if u - 1e-6 <= x <= u + wd + 1e-6: pts.append((x, y))
            if len(pts) >= 2:
                (ax, ay), (bx, by) = pts[0], pts[-1]
                dx, dy = bx - ax, by - ay
                L = math.hypot(dx, dy) or 1.0
                px, py = -dy / L * t / 2, dx / L * t / 2
                m.quad("metal_dark", w.at(ax - px, ay - py, n), w.at(bx - px, by - py, n),
                       w.at(bx + px, by + py, n), w.at(ax + px, ay + py, n), color)
            k += step


def _surround(m, w, u, v, wd, h, t=.10, p=.05, col=WHITE):
    """Flat white band around an opening."""
    m.block("plaster", w, u - t, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u + wd, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u - t, v + h, wd + 2 * t, t, .005, p, col)


def _win(m, w, u, v, wd, h, lod, r, grille=True, surround=True, t=.10):
    """One tall window: white frame, glass, sill, optional grille + white surround."""
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)
        return
    m.panel("glass", w, u, v, wd, h, -.07, GLASS)
    f = .055
    Q = []
    def quad(a, b, c, d): Q.extend((a, b, c, a, c, d))
    a0, a1, b0, b1 = u, u + wd, v, v + h
    at = lambda uu, vv: w.at(uu, vv, .03)
    quad(at(a0, b0), at(a1, b0), at(a1, b0 + f), at(a0, b0 + f))
    quad(at(a0, b1 - f), at(a1, b1 - f), at(a1, b1), at(a0, b1))
    quad(at(a0, b0 + f), at(a0 + f, b0 + f), at(a0 + f, b1 - f), at(a0, b1 - f))
    quad(at(a1 - f, b0 + f), at(a1, b0 + f), at(a1, b1 - f), at(a1 - f, b1 - f))
    m.tri("pvc", Q, color="#ddd9cf")
    mw = .045                                       # centre mullion
    m.block("pvc", w, u + wd / 2 - mw / 2, v + f, mw, h - 2 * f, .02, .05, "#ddd9cf")
    if grille: _grille(m, w, u + f, v + f, wd - 2 * f, h - 2 * f)
    if surround: _surround(m, w, u, v, wd, h, t=t)
    m.block("concrete", w, u - .07, v - .06, wd + .14, .06, 0, .09, TRIMC)   # sill


def _pole_flag(m, base, fdir, kind, r):
    """Pole standing on the ground; the flag hangs from a truck near the top and
    drapes along fdir (horizontal), the bands stacked vertically downwards."""
    base = np.asarray(base, float)
    top = base + [0, 0, 9.2]
    m.tube("metal", [base - [0, 0, .05], top], .034, 8, "#b8bbbf")
    m.revolve("metal", [(.001, 0), (.05, .02), (.055, .06), (.05, .10), (.001, .12)],
              top, 8, "#c9b45a")                                                   # finial
    fdir = np.asarray(fdir, float); fdir = fdir / np.linalg.norm(fdir)
    nf = np.array([fdir[1], -fdir[0], 0.])                                         # street-facing side
    truck = top - [0, 0, .18]
    m.tube("metal", [truck, truck + fdir * .14], .012, 6, "#8f8c84")               # flag truck
    if kind == "za":     # South Africa: red / white / green / white / blue
        bands = [("#b22234", .38), ("#e8e6e0", .05), ("#1e7a44", .12), ("#e8e6e0", .05), ("#1d3a7a", .30)]
    else:                # EU: blue field, ring of gold stars
        bands = [("#2b3f87", .90)]
    wd, sag = .62, .03
    ho = truck + fdir * .05                                                        # hoist edge, off the pole
    zz = 0.
    for col, bh in bands:                                                          # flag hangs down from the truck
        zt, zb = truck[2] - zz, truck[2] - zz - bh
        H0 = np.array([ho[0], ho[1], zb]); H1 = np.array([ho[0], ho[1], zt])
        F0 = H0 + fdir * wd - [0, 0, sag]; F1 = H1 + fdir * wd - [0, 0, sag]
        m.quad("fabric", H0, F0, F1, H1, col)          # fly edge first, then up: normal (fy,-fx) faces the street
        zz += bh
    if kind == "eu":
        c = np.array([ho[0], ho[1], truck[2] - .45]) + fdir * (wd / 2) + nf * .012
        for k in range(8):
            a = k * math.pi / 4
            ca, sa = math.cos(a) * .15, math.sin(a) * .15
            p = lambda dx, dz: c + fdir * (ca + dx) + [0, 0, sa + dz]
            m.quad("fabric", p(-.016, -.016), p(.016, -.016), p(.016, .016), p(-.016, .016), "#e9c34a")


def build(b, m, lod, r, P):
    from parts.roofs import pitched_roof
    from parts.clutter import wall_lamp, downpipe
    wall_c = P.get("wall_color") or CREAM2
    roof_c = P.get("roof_color") or ROOF
    zg, z0 = b.zg, b.z0
    off = zg - z0                              # wall-local v of "height above zg" on z0-walls
    R = b.ring
    E = {e["i"]: e for e in b.edges}
    n = len(R)

    def gwall(i):    # plinth band, local v = off + h
        return Wall(R[i], R[(i + 1) % n], z0, zg + PLINTH)

    def band(i, h0, h1):   # band above zg, local v = h - h0
        return Wall(R[i], R[(i + 1) % n], zg + h0, zg + h1)

    # ------------------------------------------------------------ lod 2: flat masses
    if lod == 2:
        for i in range(n):
            m.wall("flat", gwall(i), color=PLINE)
            m.wall("flat", band(i, PLINTH, G1), color=CREAM)
            m.wall("flat", band(i, G1, SC1), color=WHITE)
            m.wall("flat", band(i, SC1, L2T), color=wall_c)
            m.wall("flat", band(i, L2T, COR1), color=WHITE)
            m.wall("flat", band(i, COR1, ATT1), color=CREAM)
        pitched_roof(m, b, zg + ATT1, lod, r, "hipped", 26, .95, roof_c, 0, 0)
        return

    # ------------------------------------------------------------ walls, band by band
    for i in range(n):
        party = E[i]["party"] > .5
        wp = gwall(i)
        w1, w2 = band(i, PLINTH, G1), band(i, G1, SC1)
        w3, w4 = band(i, SC1, L2T), band(i, L2T, COR1)
        w5 = band(i, COR1, ATT1)
        L = wp.L
        g_ops, u_ops, a_ops = [], [], []
        if not party and L > 2.0:
            nb = max(1, round(L / 3.6))
            s = L / nb
            if i == 2:                                       # entrance facade
                cu = 2.34
                g_ops.append(Opening(cu - .8, 0, 1.6, 2.75, .18))                 # door + fanlight
                for k in range(1, nb):
                    g_ops.append(Opening((k + .5) * s - .7, .2, 1.4, 2.0, .18))
                for k in range(nb):
                    u_ops.append(Opening((k + .5) * s - .75, .10, 1.5, 2.5, .18))
            elif i == 1:                                     # main facade (Shipka)
                for k in range(nb):
                    g_ops.append(Opening((k + .5) * s - .75, .2, 1.5, 2.0, .18))
                    u_ops.append(Opening((k + .5) * s - .8, .10, 1.6, 2.5, .18))
            elif i == 3:                                     # back
                for k in range(nb):
                    if k % 4 != 3: g_ops.append(Opening((k + .5) * s - .6, .2, 1.2, 1.7, .18))
                    u_ops.append(Opening((k + .5) * s - .7, .15, 1.4, 2.2, .18))
            if i in (1, 2, 3):                               # attic windows
                for k in range(nb):
                    a_ops.append(Opening((k + .5) * s - .55, .20, 1.1, 1.35, .15))
        m.wall("stone", wp, color=PLINE)
        m.wall("plaster_rough", w1, g_ops, color=CREAM)
        m.wall("plaster", w2, color=WHITE)                   # string course
        m.wall("plaster_rough", w3, u_ops, color=wall_c)
        m.wall("plaster", w4, color=WHITE)                   # cornice zone
        m.wall("plaster_rough", w5, a_ops, color=CREAM)
        if not party and L > 2.0:
            m.block("concrete", w2, 0, 0, L, SC1 - G1, -.02, .08, WHITE)      # band proud of wall
            m.block("plaster", w4, 0, 0, L, COR1 - L2T, -.02, .14, WHITE)     # cornice proud
            for e0 in (0.06, L - .30):                                      # corner pilasters
                m.block("plaster", w1, e0, 0, .24, G1 - PLINTH, .005, .07, WHITE)
                m.block("plaster", w3, e0, 0, .24, L2T - SC1, .005, .07, WHITE)
            for k in range(1, nb):                                          # pilasters between the bays
                m.block("plaster", w1, k * s - .11, 0, .22, G1 - PLINTH, .005, .06, WHITE)
                m.block("plaster", w3, k * s - .11, 0, .22, L2T - SC1, .005, .06, WHITE)

    # ------------------------------------------------------------ windows
    for i in (1, 2, 3):
        if E[i]["party"] > .5: continue
        L = E[i]["len"]
        nb = max(1, round(L / 3.6))
        s = L / nb
        wg = band(i, PLINTH, G1)
        if i == 2:
            for k in range(1, nb):
                _win(m, wg, (k + .5) * s - .7, .2, 1.4, 2.0, lod, r, grille=not lod, surround=not lod, t=.13)
        else:
            for k in range(nb):
                if i == 3 and k % 4 == 3: continue
                u, wd = (k + .5) * s - (.75 if i == 1 else .6), 1.5 if i == 1 else 1.2
                h = 2.0 if i == 1 else 1.7
                _win(m, wg, u, .2, wd, h, lod, r, grille=not lod, surround=not lod, t=.13)
        w3 = band(i, SC1, L2T)
        ww = 1.6 if i == 1 else 1.5
        for k in range(nb):
            _win(m, w3, (k + .5) * s - ww / 2, .10, ww, 2.5, lod, r, grille=not lod, surround=not lod)
        if i in (1, 2, 3):
            w5 = band(i, COR1, ATT1)
            for k in range(nb):
                u, v = (k + .5) * s - .55, .20
                _win(m, w5, u, v, 1.1, 1.35, lod, r, grille=False, surround=False)
                if lod == 0:                                 # open white shutters, every bay (photo)
                    for sd in (-1, 1):
                        uu = u - .57 if sd < 0 else u + .57
                        m.block("plaster", w5, uu, v - .02, .55, 1.39, .01, .05, WHITE)
    if lod == 0:
        for i in (1, 2):
            w1 = band(i, PLINTH, G1)
            downpipe(m, w1, E[i]["len"] - .18, 0, G1 - PLINTH)

    # ------------------------------------------------------------ entrance (edge 2)
    w2 = Wall(R[2], R[3], z0, zg + G1)
    cu = 2.34
    if lod:
        m.panel("door", w2, cu - .75, off + PLINTH, 1.5, 2.6, .02, DOOR)
    else:
        m.block("concrete", w2, cu - 1.05, off, 2.1, .35, 0, .60, TRIMC)      # two steps
        m.block("concrete", w2, cu - .95, off + .35, 1.9, .35, 0, .34, TRIMC)
        m.block("plaster", w2, cu - 1.12, off + PLINTH, .30, 2.75, .005, .10, WHITE)   # portal
        m.block("plaster", w2, cu + .82, off + PLINTH, .30, 2.75, .005, .10, WHITE)
        m.block("plaster", w2, cu - 1.12, off + 3.45, 2.24, .30, .005, .10, WHITE)     # lintel
        m.block("wood", w2, cu - .81, off + PLINTH, .07, 2.30, -.30, -.04, "#4a3a2c")  # jambs
        m.block("wood", w2, cu + .74, off + PLINTH, .07, 2.30, -.30, -.04, "#4a3a2c")
        m.block("wood", w2, cu - .81, off + PLINTH + 2.30, 1.62, .09, -.30, -.04, "#4a3a2c")
        for sd in (-1, 1):                                    # two door leaves
            m.block("door", w2, cu + (-.72 if sd < 0 else .02), off + PLINTH + .02, .70, 2.26, -.26, -.16, DOOR)
            m.panel("glass", w2, cu + sd * .36 - .26, off + PLINTH + 1.4, .52, .80, -.27, "#5a6a72")
        m.panel("glass", w2, cu - .70, off + PLINTH + 2.42, 1.40, .30, -.20, "#66757c")   # fanlight
        m.block("plaster", w2, cu - 1.30, off + 3.78, 2.60, .13, 0, 1.20, WHITE)          # canopy
        m.block("metal_dark", w2, cu - 1.30, off + 3.68, 2.60, .10, 1.10, 1.22, "#54575b")
        for sd in (-1, 1):                                    # canopy brackets
            m.block("metal_dark", w2, cu + sd * .95 - .03, off + 3.30, .06, .48, 0, .55, "#43464a")
        wall_lamp(m, w2, cu - 1.7, off + 2.6, r)
        # plaque "ЮЖНА АФРИКА" left of the portal
        m.block("plaster", w2, cu - 2.85, off + 1.6, 1.55, .42, .005, .06, "#e9e6dc")
        _text(m, w2, cu - 2.72, off + 1.71, .20, "ЮЖНА АФРИКА", "#2e3238", n=.075, t=.15)

    # ------------------------------------------------------------ balustrade (edge 1, left half)
    wbf = Wall(R[1], R[2], zg + BAL0, zg + BAL0 + BALH)
    Lb = wbf.L
    u0, u1 = .30, .52 * Lb
    if not lod:
        m.block("plaster", wbf, u0, 0, u1 - u0, .12, 0, .20, WHITE)                    # bottom rail
        m.block("plaster", wbf, u0 - .04, BALH - .10, u1 - u0 + .08, .10, 0, .24, WHITE)  # top rail
        nb = int((u1 - u0 - .2) / .28)
        s = (u1 - u0 - .2) / nb
        for k in range(nb):                                                            # balusters
            m.block("plaster", wbf, u0 + .1 + (k + .5) * s - .04, .12, .08, BALH - .22, .05, .17, WHITE)
        for ue in (u0, u1 - .13):                                                       # end posts
            m.block("plaster", wbf, ue, 0, .13, BALH + .06, 0, .22, WHITE)
            m.block("plaster", wbf, ue - .02, BALH + .06, .17, .06, 0, .26, WHITE)
    else:
        m.block("flat", wbf, u0, 0, u1 - u0, BALH, 0, .18, WHITE)

    # ------------------------------------------------------------ roof
    pitched_roof(m, b, zg + ATT1, lod, r, "hipped", 26, .95, roof_c, 0, 1)

    # ------------------------------------------------------------ street furniture (lod 0 only)
    if lod:
        return
    ang = math.degrees(math.atan2(R[2][1] - R[1][1], R[2][0] - R[1][0]))
    p1, p2, p3 = (np.array(R[k], float) for k in (1, 2, 3))
    d1 = (p2 - p1) / np.linalg.norm(p2 - p1)
    nrm = np.array([d1[1], -d1[0]])                       # outwards = street side
    d2 = (p3 - p2) / np.linalg.norm(p3 - p2)
    n2 = np.array([d2[1], -d2[0]])

    def fence(wa, u0, u1, gap=None):
        runs = [(u0, u1)] if not gap else [(u0, gap[0]), (gap[1], u1)]
        for a, bb in runs:
            if bb - a < .3: continue
            for u in (a, bb):
                m.tube("metal_dark", [wa.at(u, 0, 0), wa.at(u, FENCE_H, 0)], .025, 6, "#43464a")
            for vv, rr in ((FENCE_H, .02), (.08, .02)):
                m.tube("metal_dark", [wa.at(a, vv, 0), wa.at(bb, vv, 0)], rr, 6, "#43464a")
            k = int((bb - a) / .24)
            for j in range(1, k):
                u = a + j * (bb - a) / k
                m.quad("metal_dark", wa.at(u, .05, 0), wa.at(u + .016, .05, 0),
                       wa.at(u + .016, FENCE_H - .06, 0), wa.at(u, FENCE_H - .06, 0), "#43464a")

    f1 = Wall(p1 + nrm * 1.5, p2 + nrm * 1.5, zg - .05, zg + FENCE_H)
    fence(f1, .3, f1.L - .3)
    f2 = Wall(p2 + n2 * 1.5, p3 + n2 * 1.5, zg - .05, zg + FENCE_H)
    fence(f2, .3, f2.L - .3, gap=(cu - 1.1, cu + 1.1))      # gate aligned with the door

    # striped bollards along the front fence
    for k in range(4):
        pb = p1 + d1 * (2.0 + k * 4.2) + nrm * 1.35
        m.tube("plastic", [(pb[0], pb[1], zg - .05), (pb[0], pb[1], zg + .42)], .055, 8, "#e8e6e0")
        m.tube("plastic", [(pb[0], pb[1], zg + .42), (pb[0], pb[1], zg + .80)], .055, 8, "#3a3d40")

    # guard kiosk near the west end of the front
    kc = p1 + d1 * 2.4 + nrm * 2.9
    m.box("plaster", (kc[0], kc[1], zg + 1.3), (1.8, 1.6, 2.6), ang, "#e8e6df")
    m.box("glass", (kc[0], kc[1], zg + 1.95), (1.86, 1.66, .75), ang, "#5d6f7c")
    m.box("metal_dark", (kc[0], kc[1], zg + 2.68), (2.0, 1.8, .12), ang, "#54575b")

    # two flag poles standing on the ground, flanking the entrance gate
    pb2 = p2 + d2 * cu
    fdir = n2 * .8 + d2 * .6
    for sd, kind in ((-1, "za"), (1, "eu")):
        base = pb2 + d2 * (sd * 1.05) + n2 * 1.75      # outside the fence (canopy reaches 1.22)
        _pole_flag(m, (base[0], base[1], zg), (fdir[0], fdir[1], 0.), kind, r)

    # planters with spruces flanking the entrance
    for sd in (-1, 1):
        pp = p2 + d2 * (cu + sd * 1.9) + n2 * .8
        m.box("concrete", (pp[0], pp[1], zg + .28), (.55, .55, .56), 0, "#b3ada1")
        m.revolve("hedge", [(.02, 0), (.30, .25), (.26, .8), (.18, 1.3), (.02, 1.7)],
                  (pp[0], pp[1], zg + .5), 8, "#3f5a3c")