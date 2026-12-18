"""Къща музей "Панчо Владигеров", Якубица 10 (w302157496).

A modest interwar (1930s) Lozenets villa, now a house-museum: L-shaped plan,
two storeys, cream sun-faded roughcast over a grey-green plinth, white string
course and cornice, hipped muted-terracotta tile roof with one chimney.
The entrance (data: edge 1, Якубица street) is a columned porch with a dark-
green double door and transom, a museum plaque with Cyrillic lettering, a
house-number plate and the Bulgarian flag. Garden: two maples, a fruit tree,
shrubs and a paved forecourt. No photos of this house exist in the dataset,
so the design follows the other faded Sofia villas (w301560799, w301688771,
w303665228): pale plaster, grey trim, deep eaves, lived-in garden.

Params: wall_color, roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng, kit

PLINTH = 0.85          # grey-green roughcast plinth above zg
G1 = 3.05              # top of ground-storey wall (string course starts)
SC1 = 3.30             # top of the white string course
COR0 = 5.90            # cornice band starts (z1 - zg = 6.2)
DOOR_W, DOOR_H = 1.70, 2.60
GW, GH = 1.35, 2.00    # ground-floor window
UW, UH = 1.25, 1.60    # upper-floor window

CREAM = "#e3ddca"      # sun-faded cream roughcast, pale as the old villas
CREAM2 = "#d7d0ba"     # a shade deeper, for the wing
PLINE = "#948e82"      # grey-green roughcast plinth
WHITE = "#ece7d8"      # white trim: string course, cornice, porch
ROOF = "#8f5340"       # muted terracotta tiles, dust-faded
DOOR = "#42523f"       # dark green door leaves
PLATE = "#46423c"      # dark stone plaque
TEXT = "#e9e5d8"       # raised lettering, aged white
STEP = "#b6b1a6"       # concrete steps

# stroke glyphs (unit cap box) for the plaque and the number plate
GLYPH = {
    "К": (.66, [(0, 0, 0, 1), (0, .52, .62, 1), (0, .52, .62, 0)]),
    "Ъ": (.80, [(.06, 0, .06, 1), (.06, .56, .46, .56), (.46, .56, .46, .04), (.06, .04, .46, .04), (.74, 0, .74, 1)]),
    "Щ": (1.00, [(.05, 0, .05, 1), (.50, 0, .50, 1), (.95, 0, .95, 1), (.05, 0, .95, 0), (.86, 0, .98, -.16)]),
    "А": (.70, [(0, 0, .35, 1), (.35, 1, .7, 0), (.14, .35, .56, .35)]),
    "М": (.86, [(0, 0, 0, 1), (.86, 0, .86, 1), (0, 1, .43, .10), (.43, .10, .86, 1)]),
    "У": (.84, [(.04, 1, .46, .30), (.80, 1, .46, .30), (.46, .30, .30, -.18), (.22, .06, .56, .06)]),
    "З": (.66, [(.06, 1, .60, 1), (.60, 1, .60, .52), (.10, .52, .60, .52), (.60, .52, .60, .02), (.06, .02, .60, .02)]),
    "Е": (.60, [(0, 0, 0, 1), (0, 1, .56, 1), (0, .5, .48, .5), (0, 0, .56, 0)]),
    "Й": (.74, [(0, 1, 0, 0), (0, 0, .7, 1), (.7, 1, .7, 0), (.16, 1.14, .37, 1.02), (.37, 1.02, .58, 1.14)]),
    "П": (.70, [(0, 0, 0, 1), (0, 1, .70, 1), (.70, 1, .70, 0)]),
    "Н": (.66, [(0, 0, 0, 1), (.66, 0, .66, 1), (0, .5, .66, .5)]),
    "Ч": (.66, [(0, 1, 0, .42), (0, .42, .62, .42), (.62, 0, .62, 1)]),
    "О": (.72, [(0, 0, 0, 1), (0, 1, .72, 1), (.72, 1, .72, 0), (0, 0, .72, 0)]),
    "В": (.60, [(0, 0, 0, 1), (0, 1, .48, 1), (.48, 1, .48, .57), (0, .57, .56, .57), (.56, .57, .56, 0), (0, 0, .56, 0)]),
    "Л": (.68, [(.12, 1, .64, 1), (.64, 1, .64, 0), (.12, 1, .02, 0)]),
    "Д": (.88, [(.16, .88, .70, .88), (.16, .88, .02, .06), (.70, .88, .84, .06), (.02, .06, .84, .06), (.10, .06, .10, -.16), (.76, .06, .76, -.16)]),
    "И": (.70, [(0, 1, 0, 0), (0, 0, .7, 1), (.7, 1, .7, 0)]),
    "Г": (.56, [(0, 0, 0, 1), (0, 1, .52, 1)]),
    "Р": (.62, [(0, 0, 0, 1), (0, 1, .55, 1), (.55, 1, .62, .85), (.62, .85, .62, .65), (.62, .65, .5, .55), (.5, .55, 0, .55)]),
    "1": (.40, [(.04, .76, .22, 1), (.22, 1, .22, 0)]),
    "0": (.52, [(0, 0, 0, 1), (0, 1, .52, 1), (.52, 1, .52, 0), (0, 0, .52, 0)]),
}


def _twidth(s, h):
    x = 0.0
    for ch in s:
        g = GLYPH.get(ch)
        x += (g[0] + .14) * h if g else .4 * h
    return x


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


def _pyr(m, mat, base, apex, color):
    """Pyramid: 4 base points (world) + apex; winding fixed so faces point out."""
    c = np.mean([np.asarray(p, float) for p in base], axis=0)
    a = np.asarray(apex, float)
    for i in range(4):
        p, q = np.asarray(base[i], float), np.asarray(base[(i + 1) % 4], float)
        n = np.cross(q - p, a - p)
        if n @ ((p + q + a) / 3 - c) < 0:
            q, a = a, q
        m.tri(mat, [p, q, a], color=color)


def _shade(c, k):
    """parts.roofs._shade: colour * k as float rgb (for matching swept-part colours)."""
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 * k for i in (0, 2, 4))


def _near(c0, c1, tol=2e-3):
    return bool(np.all(np.abs(np.asarray(c0, float)[:3] - np.asarray(c1, float)) < tol))


def build(b, m, lod, r, P):
    from parts.roofs import pitched_roof, Bld
    from parts.clutter import wall_lamp, downpipe, flag
    from parts.windows import window
    wall_c = P.get("wall_color") or CREAM
    roof_c = P.get("roof_color") or ROOF
    z0, zg, z1 = b.z0, b.zg, b.z1
    off = zg - z0
    R = b.ring
    n = len(R)
    E = {e["i"]: e for e in b.edges}
    UC = 8.5438         # entrance centre on edge 1 (bay 2 of 4)

    def ew(i):
        return Wall(R[i], R[(i + 1) % n], z0, z1)

    def bays(i, step=3.3):
        L = E[i]["len"]
        k = max(1, round(L / step))
        return L, k, L / k

    # ------------------------------------------------------------ lod 2: flat masses
    if lod == 2:
        for i in range(n):
            w = ew(i)
            m.wall("flat", Wall(w.p, w.q, z0, zg + PLINTH), color=PLINE)
            m.wall("flat", Wall(w.p, w.q, zg + PLINTH, zg + G1), color=wall_c)
            m.wall("flat", Wall(w.p, w.q, zg + G1, zg + SC1), color=WHITE)
            m.wall("flat", Wall(w.p, w.q, zg + SC1, zg + COR0), color=wall_c)
            m.wall("flat", Wall(w.p, w.q, zg + COR0, z1), color=WHITE)
        pitched_roof(m, b, z1, lod, r, "hipped", 28, .55, roof_c, 0, 0)
        return

    # ------------------------------------------------------------ walls, plinth, trim
    for i in range(n):
        w = ew(i)
        L, nb, s = bays(i)
        col = wall_c if i < 3 else CREAM2
        ops = []
        if i == 1:                                     # entrance facade
            ops.append(Opening(UC - DOOR_W / 2, off, DOOR_W, DOOR_H, .22))
            for k in range(nb):
                if k != 2:
                    ops.append(Opening((k + .5) * s - GW / 2, off + .95, GW, GH, .18))
        else:
            for k in range(nb):
                ops.append(Opening((k + .5) * s - GW / 2, off + .95, GW, GH, .18))
        for k in range(nb):
            ops.append(Opening((k + .5) * s - UW / 2, off + 3.95, UW, UH, .18))
        m.wall("plaster", w, ops, color=col)
        # plinth band, split around the door
        g0, g1 = (UC - 1.55, UC + 1.55) if i == 1 else (0, 0)
        runs = [(0, g0), (g1, L)] if i == 1 else [(0, L)]
        for a, bb in runs:
            if bb - a > .1:
                m.block("plaster_rough", w, a, 0, bb - a, off + PLINTH, -.02, .07, PLINE)
        m.block("plaster", w, 0, off + G1, L, SC1 - G1, -.02, .09, WHITE)        # string course
        m.block("plaster", w, 0, off + COR0, L, z1 - zg - COR0, -.02, .13, WHITE)  # cornice

    # ------------------------------------------------------------ windows
    for i in range(n):
        w = ew(i)
        L, nb, s = bays(i)
        for k in range(nb):
            cu = (k + .5) * s
            st = "old" if r.random() < (.25 if i < 3 else .3) else "white"
            if i == 1 and k == 2:
                continue
            window(m, w, cu - GW / 2, off + .95, GW, GH, lod, st, r, sill=r.random() < .5)
            window(m, w, cu - UW / 2, off + 3.95, UW, UH, lod, "white", r, sill=r.random() < .7)

    # ------------------------------------------------------------ entrance porch (edge 1)
    w1 = ew(1)
    if lod == 0:
        m.block("concrete", w1, UC - 1.40, off - .25, 2.80, .25, -.02, .85, STEP)     # upper step
        m.block("concrete", w1, UC - 1.50, 0, 3.00, off - .25, -.02, 1.05, STEP)      # lower step
        for sd in (-1, 1):                                                            # frame
            m.block("pvc", w1, UC + sd * .85 - (.12 if sd < 0 else 0), off, .12, 2.72, 0, .09, "#e6e1d4")
        m.block("pvc", w1, UC - .85, off + 2.60, 1.70, .12, 0, .09, "#e6e1d4")        # head
        for sd in (-1, 1):                                                            # leaves
            u0 = UC + sd * .02 - (.82 if sd < 0 else 0)
            m.panel("door", w1, u0, off + .02, .82, 2.08, -.18, DOOR)
            m.block("door", w1, u0 + .12, off + .14, .58, .78, -.18, -.145, DOOR)     # lower panel
            m.panel("glass", w1, u0 + .12, off + 1.30, .58, .68, -.165, "#5a6a72")    # upper glass
        m.block("door", w1, UC - .84, off + 2.10, 1.68, .10, -.20, -.16, DOOR)        # transom bar
        m.panel("glass", w1, UC - .82, off + 2.20, 1.64, .36, -.18, "#66757c")        # transom
        for sd in (-1, 1):
            m.tube("metal", [w1.at(UC + sd * .10, off + .95, -.22), w1.at(UC + sd * .10, off + 1.23, -.22)], .014, 6, "#8f8c84")
        for sd in (-1, 1):                                                            # columns
            cu = UC + sd * 1.25
            m.block("plaster", w1, cu - .14, off - .03, .28, .15, .36, .64, WHITE)
            m.tube("plaster", [w1.at(cu, off - .04, .50), w1.at(cu, off + 2.86, .50)], .105, 8, WHITE)
            m.block("plaster", w1, cu - .14, off + 2.66, .28, .20, .36, .64, WHITE)   # capital
        m.block("plaster", w1, UC - 1.55, off + 2.80, 3.10, .32, -.02, .90, WHITE)    # entablature
        _pyr(m, "roof_tile", [w1.at(UC - 1.62, off + 3.12, -.06), w1.at(UC + 1.62, off + 3.12, -.06),
                              w1.at(UC + 1.62, off + 3.12, .96), w1.at(UC - 1.62, off + 3.12, .96)],
             w1.at(UC, off + 3.62, .45), roof_c)                                      # tile cap
        wall_lamp(m, w1, UC - 1.80, off + 2.45, r)
        wall_lamp(m, w1, UC + 1.66, off + 2.45, r)
        # museum plaque
        pu = UC - 2.99
        m.block("concrete", w1, pu, off + 1.22, 1.40, 1.06, 0, .05, PLATE)
        for txt, h, v in (("КЪЩА МУЗЕЙ", .15, off + 1.96), ("ПАНЧО", .22, off + 1.60), ("ВЛАДИГЕРОВ", .14, off + 1.34)):
            _text(m, w1, pu + (1.40 - _twidth(txt, h)) / 2, v, h, txt, TEXT, n=.07, t=.13)
        # house number
        m.block("plastic", w1, UC + 1.60, off + 1.55, .28, .28, 0, .035, "#dfe2e4")
        _text(m, w1, UC + 1.644, off + 1.61, .16, "10", "#2e3238", n=.05, t=.13)
        flag(m, w1, 5.90, off + 2.75)
    else:
        m.block("concrete", w1, UC - 1.40, off - .25, 2.80, .25, -.02, .85, STEP)
        m.block("concrete", w1, UC - 1.50, 0, 3.00, off - .25, -.02, 1.05, STEP)
        m.panel("door", w1, UC - .84, off + .02, 1.68, 2.08, .02, DOOR)
        for sd in (-1, 1):
            cu = UC + sd * 1.25
            m.tube("plaster", [w1.at(cu, off - .04, .50), w1.at(cu, off + 2.86, .50)], .105, 6, WHITE)
        m.block("plaster", w1, UC - 1.55, off + 2.80, 3.10, .32, -.02, .90, WHITE)
        _pyr(m, "flat", [w1.at(UC - 1.62, off + 3.12, -.06), w1.at(UC + 1.62, off + 3.12, -.06),
                         w1.at(UC + 1.62, off + 3.12, .96), w1.at(UC - 1.62, off + 3.12, .96)],
             w1.at(UC, off + 3.62, .45), roof_c)
        m.block("concrete", w1, UC - 2.99, off + 1.22, 1.40, 1.06, 0, .05, PLATE)
        m.block("plastic", w1, UC + 1.60, off + 1.55, .28, .28, 0, .035, "#dfe2e4")

    # ------------------------------------------------------------ downpipes, vine
    if lod < 2:
        downpipe(m, ew(0), .30, .05, off + 5.85, lod)
        downpipe(m, ew(1), 13.35, .05, off + 5.85, lod)
    if lod == 0:
        kit.vine(m, ew(5), 2.9, off + .15, 1.2, 2.5, .06, r)

    # ------------------------------------------------------------ roof
    # pitched_roof lets every eave plane compete over the whole buffered outline: on this L-plan
    # the north wing's west eave plane dives ~3.3 m under the west end of the south wing (and its
    # north eave plane under the wing itself) - sunken flaps across the facade, a pale shelf over
    # the back. On a convex outline no plane can dive inside its own eave line, so the roof is
    # built on two convex rectangle fakes (parts.roofs.Bld) that share the junction line: there
    # the two eaves meet at eave height and close into a valley. Their swept gutters and soffits
    # dive with the planes and are stripped; our own gutter ring + soffit are swept instead.
    import shapely
    from ks.mesh import Mesh
    P = shapely.Polygon(R)
    Q = P.buffer(.55, join_style=2, mitre_limit=3.)
    sub = Mesh()
    if lod == 0:
        ring_a = [(3273.8, -591.68), (3290.08, -592.43), (3290.52, -583.15), (3274.21, -583.15)]
        ring_b = [(3280.44, -583.15), (3290.52, -583.15), (3290.72, -578.77), (3280.57, -578.29)]
        fa = Bld(ring_a, z0=z0, z1=z1, zg=zg); fa.area = 50.        # area < 60: no roof windows
        fb = Bld(ring_b, z0=z0, z1=z1, zg=zg); fb.area = 50.
        pitched_roof(sub, fa, z1, 0, r, "hipped", 28, .55, roof_c, 0, 0)
        pitched_roof(sub, fb, z1, 0, r, "hipped", 28, .55, roof_c, 0, 1)
    else:
        pitched_roof(sub, b, z1, lod, r, "hipped", 28, .55, roof_c, 0, 1)
    if lod == 0:
        GUT, SOFF = (0x66 / 255, 0x69 / 255, 0x6d / 255), _shade(roof_c, .55)
        keep = {}
        for mat, groups in sub.b.items():
            g = [t for t in groups
                 if not (mat == "metal_dark" and _near(t[3].reshape(-1, 3)[0], GUT))
                 and not (mat == "wood" and _near(t[3].reshape(-1, 3)[0], SOFF))]
            if g:
                keep[mat] = g
        sub.b = keep
    m.add(sub)
    if lod == 0:
        ring = list(np.asarray(Q.exterior.coords)[:-1])
        m.sweep("metal_dark", [(-.12, .01), (-.12, -.29), (.12, -.29), (.12, .01)], ring,
                z=z1, closed=True, color="#66696d")                       # gutter at eave height
        m.shape("wood", Q.difference(P), z1 - .16, _shade(roof_c, .55), up=False)   # flat soffit

    # ------------------------------------------------------------ garden (lod 0/1)
    if lod:
        return
    trees = [("tree/maple", 3277.0, -580.6, .50), ("tree/maple", 3270.6, -589.0, .45),
             ("tree/fruit", 3284.0, -576.8, .80), ("tree/shrub", 3279.5, -593.6, .70),
             ("tree/shrub", 3292.2, -590.4, .80), ("tree/shrub", 3293.6, -581.2, .60),
             ("tree/shrub", 3287.0, -594.6, .70), ("tree/shrub", 3275.2, -586.4, .55)]
    for name, x, y, sc in trees:
        kit.add(m, name, lod, pos=(x, y, ground(x, y) - .05), rot=r.uniform(0, 360), scale=sc)
    m.polygon("paving_slab", [(3290.55, -585.7), (3295.0, -585.7), (3295.0, -582.1), (3290.55, -582.1)],
              lambda xs, ys: ground(xs, ys) + .13, color=None)