"""НЧ „Светлина - 1940“ (Тулча 20, кр. Белите брези / Стрелбище): the neighbourhood
chitalishte of the Стрелбище estate - a two-storey civic hall of the socialist years
(3.75 m storeys, 7.5 m to the eaves) on its own mapped boomerang outline: a long
north-east wing along the service road and a shorter south-west wing, joined in a V
whose notch holds the main entrance (data: edge 1, at 5.07 m).

No survey photo exists, so the look follows the chitalishte type of Sofia: pale
sun-faded cream plaster ("светлина" = light) over a stone-coloured plinth (the ground
slopes ~1.7 m down to the north, so there the plinth reads as a tall stone base), tall
ground-floor reading-room windows with security grilles, a smaller upper row in white
PVC, string course and cornice under a flat roof with parapet. The main entrance is a
concrete portal with a wide slab canopy, glazed double doors, wall lamps, a notice
board and the name "НЧ „СВЕТЛИНА - 1940“" in stroke letters on a dark-blue plate; two
simpler side doors (dusty metal-framed leaves under slab canopies) sit in the notch
(edge 2) and at the end of the short wing (edge 7). A stair bulkhead and vents stand
on the long wing roof.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening, ground
from arch.utility import _ccw, walls, _tint, _weather
from parts.windows import window

PLASTER = "#d2c9b3"          # pale sun-faded cream, the "light" chitalishte
BASE = "#98928a"             # stone-coloured plinth / tall base on the slope
TRIM = "#e2dbc8"             # string course / cornice
ROOF = "#57534d"             # dark bitumen deck
CONC = "#b6b0a3"             # portal / canopy concrete
CONC_D = "#a5a096"
FRAME_D = "#3c4045"          # dark aluminium door / grille frame
GLASS_D = "#3f5260"          # door and transom glass
INTER = "#232a30"            # dark interior seen through the door glass
SIGN_BG = "#2e4257"          # dark-blue name plate
SIGN_TX = "#ece9df"
GRILLE = "#4b4e52"
PIPE = "#6f6b62"

NAME = "НЧ „СВЕТЛИНА - 1940“"
ST = 3.75                    # one storey, from the data (7.5 m / 2 levels)

# ------------------------------------------------------------------ stroke lettering
# glyph strokes (x0, y0, x1, y1) in a 0.62 x 1.0 box, cap height 1, baseline y=.02
GLYPHS = {
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "Ч": [(0, .98, 0, .5), (0, .5, .62, .5), (.62, .98, .62, .02)],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "В": [(0, .02, 0, .98), (0, .98, .5, .98), (.5, .98, .5, .5), (0, .5, .5, .5),
          (.5, .5, .5, .02), (0, .02, .5, .02)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5), (0, .02, .56, .02)],
    "Т": [(0, .98, .62, .98), (.31, .98, .31, .02)],
    "Л": [(0, .02, 0, .98), (0, .98, .5, .98), (.5, .98, .62, .02)],
    "И": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .02, .62, .98)],
    "А": [(0, .02, .31, .98), (.31, .98, .62, .02), (.12, .36, .5, .36)],
    "-": [(.06, .5, .56, .5)],
    "–": [(.02, .5, .6, .5)],
    "1": [(.1, .74, .34, .98), (.34, .98, .34, .02)],
    "9": [(0, .98, .56, .98), (.56, .98, .56, .02), (0, .5, .56, .5), (0, .98, 0, .5)],
    "4": [(0, .98, 0, .5), (0, .5, .56, .5), (.56, .98, .56, .02)],
    "0": [(0, .02, 0, .98), (0, .98, .56, .98), (.56, .98, .56, .02), (.56, .02, 0, .02)],
    "2": [(0, .98, .5, .98), (.5, .98, .5, .5), (0, .5, .5, .5), (0, .5, 0, .02), (0, .02, .56, .02)],
    "„": [(.05, .22, .15, .02), (.29, .22, .39, .02)],
    "“": [(.05, .98, .15, .78), (.29, .98, .39, .78)],
}
ADV, SPACE = .74, .38


def _text_width(s, h):
    return sum((SPACE if ch == " " else ADV) * h for ch in s)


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
        if ch == " ": x += SPACE * h; continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += ADV * h
    return x - u


# ------------------------------------------------------------------ helpers
def _split(L, cuts):
    """[0, L] minus the cut intervals, as the remaining segments."""
    segs = [(0.0, L)]
    for a, bq in cuts:
        out = []
        for u, v in segs:
            if bq <= u or a >= v:
                out.append((u, v)); continue
            if u < a: out.append((u, a))
            if bq < v: out.append((bq, v))
        segs = out
    return [(u, v) for u, v in segs if v - u > .05]


def _blocked(uu, uw, zones):
    return any(uu - .12 < z1 and uu + uw + .12 > z0 for z0, z1 in zones)


def _patches(m, w, r, col, n, gv, zones):
    """n rectangles of patched plaster in the spandrel under the ground-floor windows
    (a band no other detail uses, so nothing can end up coplanar with them)."""
    for _ in range(n):
        for _try in range(6):
            a = r.uniform(.8, 2.2); pu = r.uniform(.2, max(.3, w.L - .2 - a))
            if not _blocked(pu, a, zones):
                m.panel("plaster", w, pu, gv + 3.15, a, .42, .02, _tint(col, r.uniform(.90, 1.04)))
                break


def _ground_drop(w, u, zg, gv, n=1.1):
    """Floor level minus the ground in front of the wall at u: >0 means a drop."""
    xf, yf = w.at(u, gv, n)[:2]
    return zg - ground(xf, yf)


def _ashlar(m, w, u0, u1, top, r):
    """Stone plinth as staggered ashlar courses over a dark backing slab: the 2-3 cm
    joints read as shadow lines, tints stay in a quiet range (no checkered noise)."""
    m.block("concrete", w, u0, 0, u1 - u0, top, -.02, .03, _tint(BASE, .72))
    ch = top / 3.0
    for ci in range(3):
        v0, u = ci * ch, u0
        fl = r.uniform(.45, .95) if ci % 2 == 0 else r.uniform(1.0, 1.6)
        while u < u1 - .02:
            a = min(fl, u1 - u)
            n1 = .055 if (ci + int(u * 2)) % 2 else .068
            m.block("stone", w, u + .012, v0 + .015, a - .024, ch - .03, -.02, n1,
                    _tint(BASE, r.uniform(.93, 1.05)))
            u += fl; fl = r.uniform(1.15, 1.85)


def _surround(m, w, u, v, wd, h, col, r):
    """Painted architrave around one window: side strips + a lintel that projects
    1.5 cm further, so the facade reads with relief like the real chitalishte photos."""
    sc = "#e5e0d2" if r.random() < .7 else _tint(col, .97)
    m.block("plastic", w, u - .10, v - .06, .10, h + .16, -.02, .05, sc)
    m.block("plastic", w, u + wd, v - .06, .10, h + .16, -.02, .05, sc)
    m.block("plastic", w, u - .115, v + h, wd + .23, .10, -.02, .055, sc)


def _side_entry(m, w, eu, gv, zg, lod, r):
    """Side door in the municipal palette: metal-framed double leaves with glass tops,
    a concrete slab canopy on struts, steps or a ramp down to the terrain. (The generic
    parts.entrances leaves can come out saturated red; here the palette stays dusty.)"""
    if lod == 2 or w.L < 1.8:
        return
    if lod:
        m.panel("door", w, eu - .6, gv, 1.2, 2.2, .03, "#5a4a3c")
        return
    DH = min(2.15, w.H - gv - .3)
    if DH < 1.7:
        return
    DW = 1.55                                        # double leaf
    tr = r.random() < .45                            # glazed transom over the leaves
    leaf_h = DH - (.30 if tr else 0.0)
    c = r.choice(["#4d565e", "#55513f", "#47544a", "#5c564c"])   # dusty slate/olive leaves
    W, FR = DW + .16, "#8a8f94"                      # worn aluminium frame
    for s in (-1, 1):
        m.block("metal", w, eu + s * DW / 2 - (.08 if s < 0 else 0), gv - .02, .08, DH + .10, .02, .10, FR)
    m.block("metal", w, eu - W / 2, gv + DH, W, .08, .02, .10, FR)
    for s in (-1, 1):                                # leaves with a glass top band
        m.panel("door", w, eu + s * DW / 4 - DW / 4 + .03, gv + .03, DW / 2 - .06, leaf_h - .03, .02, c)
        m.panel("glass", w, eu + s * DW / 4 - DW / 4 + .10, gv + leaf_h - .55, DW / 2 - .20, .45, .045, "#3c4854")
    m.block("metal_dark", w, eu - .025, gv, .05, leaf_h, .025, .07, "#3c4043")
    if tr:
        m.panel("glass", w, eu - DW / 2 + .05, gv + leaf_h + .02, DW - .10, .26, .045, "#5a6a76")
    if r.random() < .6:                              # one narrow side light
        s = r.choice((-1, 1))
        m.panel("glass", w, eu + s * (DW / 2 + .07) - (.32 if s < 0 else 0), gv + .03, .32, DH - .06, .035, "#5a6a76")
        m.block("metal", w, eu + s * DW / 2 - (.07 if s < 0 else .03), gv, .10, DH, .02, .08, FR)
    dep, vc = 1.0 + .2 * r.random(), gv + DH + .24   # slab canopy on two struts
    m.block("concrete", w, eu - W / 2 - .1, vc, W + .2, .12, .02, dep, "#b8b3a8")
    for s in (-1, 1):
        xe = eu + s * (W / 2 - .12)
        m.tube("metal", [w.at(xe, vc - .62, .04), w.at(xe, vc - .03, dep - .10)], .034, 4, "#6a6e73")
    d = _ground_drop(w, eu, zg, gv)                  # down to the terrain
    if d <= .12:
        m.block("concrete", w, eu - 1.25, gv - .12, 2.5, .12, 0, .95, CONC_D)
    elif d <= .55 and r.random() < .45:
        run, rw = min(1.9, max(.9, d * 5.5)), min(DW + 1.0, 1.6)
        a, bq = eu - rw / 2, eu + rw / 2
        m.quad("concrete", w.at(a, gv, .02), w.at(a, gv - d, run), w.at(bq, gv - d, run), w.at(bq, gv, .02), CONC)
        m.tri("concrete", [w.at(a, gv, .02), w.at(a, gv - d - .25, run), w.at(a, gv - d, run)], None, CONC_D)
        m.tri("concrete", [w.at(bq, gv, .02), w.at(bq, gv - d, run), w.at(bq, gv - d - .25, run)], None, CONC_D)
    else:
        n = max(1, min(6, round(d / .165))); rr = d / n
        vb = gv - d - .35
        for i in range(n):
            m.block("concrete", w, eu - (DW + 1.0) / 2, vb, DW + 1.0, gv - i * rr - vb, i * .30, (i + 1) * .30, CONC)
        if n >= 3:
            s = r.choice((-1, 1)); ue = eu + s * ((DW + 1.0) / 2 - .06)
            m.tube("rail", [w.at(ue, gv + .92, .10), w.at(ue, gv - d + .92, n * .30 - .04)], .022, 4, "#70747a")
            for nn, vt in ((.14, gv), (n * .30 - .12, gv - (n - 1) * rr)):
                zn = gv + .92 - d * (nn - .10) / (n * .30 - .14)
                m.block("metal_dark", w, ue - .018, vt - .28, .036, zn - vt + .28, nn - .018, nn + .018, "#63676c")
    s = r.choice((-1, 1))                            # wall lamp and number plate beside it
    m.block("lamp", w, eu - s * (W / 2 + .34) - .05, gv + DH - .30, .10, .17, .02, .14, "#fff1cf")
    if r.random() < .8 and w.L > 4.5:
        m.panel("pvc", w, eu + s * (W / 2 + .5) - .10, gv + 1.55, .20, .14, .02, "#e3e0d6")


def _bulkhead(m, w_long, Ppoly, wc, z1):
    """Stair bulkhead on the long wing roof, its door facing the long facade."""
    nrm = np.array(w_long.n, float)
    ang = math.radians(w_long.angle); ca, sa = math.cos(ang), math.sin(ang)
    dp = np.array([ca, sa])
    def corners(c, hw, hd):
        return Polygon([(c[0] + u * ca - v * sa, c[1] + u * sa + v * ca)
                        for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))])
    for uf in (.5, .42, .58, .36, .64):
        p0 = np.array(w_long.at(uf * w_long.L, 0)[:2])
        for dist in (4.5, 5.5, 3.5, 6.5):
            c = p0 - nrm * dist
            if not Ppoly.contains(corners(c, 1.8, 1.5)): continue
            m.box("plaster", (c[0], c[1], z1 + 1.25), (3.0, 2.4, 2.5), w_long.angle, _tint(wc, .97))
            m.box("concrete", (c[0], c[1], z1 + 2.545), (3.12, 2.52, .09), w_long.angle, "#a8a49b")
            q0, q1 = c + nrm * 1.21 - dp * .45, c + nrm * 1.21 + dp * .45
            for a, bq in ((q0, q1), (q1, q0)):                     # door both windings
                m.quad("door", (*a, z1 + .02), (*bq, z1 + .02), (*bq, z1 + 2.02), (*a, z1 + 2.02), "#5d4630")
            for f in (-2.3, 2.0):                                  # vent stubs beside it
                x, y = c[0] + dp[0] * f + nrm[0] * 1.0, c[1] + dp[1] * f + nrm[1] * 1.0
                m.tube("metal_dark", [(x, y, z1 - .05), (x, y, z1 + .65)], .09, 6, "#5d6165")
            return


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        m.prism("flat", ring, z1, z1 + .55, holes, color=_tint(wc, .96), top_mat="flat", top_color=rc)
        return

    gv = zg - z0                       # ground-floor level above the wall base
    H = z1 - z0
    plinth = gv + .30                  # top of the stone plinth
    v_gf, h_gf = gv + .75, 2.30        # tall ground-floor reading-room windows
    v_uf, h_uf = gv + ST + .95, 1.55   # upper row
    ws = walls(ring, holes, z0, z1)
    ents = {e["edge"]: (float(e["at"]), e["kind"]) for e in b.get("entrances") or []}
    main_i = next((i for i, (a, k) in ents.items() if k == "main"), None)
    eu_main = ents[main_i][0] if main_i is not None else None

    # name plate geometry (suppresses the upper windows around the entrance)
    h_b = .42
    tw = _text_width(NAME, h_b)
    sw = tw + .8                       # plate width
    su0, su1 = (eu_main - sw / 2, eu_main + sw / 2) if main_i is not None else (0.0, 0.0)
    sv0 = gv + ST + .22                # plate bottom, just above the string course

    blank = {i: [] for i in range(len(ws))}
    for i, (eu, kind) in ents.items():
        hw = 2.65 if kind == "main" else 1.5
        blank[i].append((eu - hw, eu + hw))
    if main_i is not None:
        blank[main_i].append((su0 - .15, su1 + .15))

    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("plaster" if lod == 0 else "flat", w, color=wc); continue
        col = wc if i % 3 else _tint(wc, .96)
        ops, wins = [], []
        n = max(1, round(w.L / 3.3)); s = w.L / n
        ww_g = min(1.95, s - .95); ww_u = min(1.5, s - 1.3)
        for k in range(n):
            uu_g, uu_u = k * s + (s - ww_g) / 2, k * s + (s - ww_u) / 2
            if ww_g > .7 and not _blocked(uu_g, ww_g, blank[i]):
                ops.append(Opening(uu_g, v_gf, ww_g, h_gf, .16)); wins.append((uu_g, v_gf, ww_g, h_gf, 0))
            if ww_u > .6 and not _blocked(uu_u, ww_u, blank[i]):
                ops.append(Opening(uu_u, v_uf, ww_u, h_uf, .16)); wins.append((uu_u, v_uf, ww_u, h_uf, 1))
        if main_i == i:                            # door + transom opening in the portal
            ops.append(Opening(eu_main - 1.1, gv, 2.2, 2.8, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else (), col)

        # ---- stone plinth (split at the entrance landings) + courses + cornice
        for u, v in _split(w.L, [(a - .05, bq + .05) for a, bq in blank[i]]):
            if lod == 0:
                _ashlar(m, w, u, v, plinth, r)
            else:
                m.block("stone", w, u, 0, v - u, plinth, -.02, .06, BASE)
        for u, v in _split(w.L, [(su0 - .1, su1 + .1)] if main_i == i else []):
            m.block("concrete", w, u, gv + ST - .10, v - u, .20, 0, .10, TRIM)
        m.block("concrete", w, 0, H - .68, w.L, .12, 0, .05, _tint(TRIM, .80))   # shadow band
        m.block("concrete", w, 0, H - .56, w.L, .26, 0, .20, TRIM)               # cornice
        m.block("concrete", w, 0, H - .30, w.L, .08, 0, .24, _tint(TRIM, .97))   # crown cap

        if lod == 1:
            for (u, v, wd_, h_, _f) in wins:
                window(m, w, u, v, wd_, h_, 1)     # one dark glass quad each
            if main_i == i:
                _portal(m, w, eu_main, gv, lod)
                m.block("plastic", w, su0, sv0, sw, .66, .02, .12, SIGN_BG)
                _text(m, w, eu_main - tw / 2, sv0 + .13, h_b, NAME, SIGN_TX, .14, .20)
            continue

        # ---------------- lod 0
        for (u, v, wd_, h_, f) in wins:
            st = "white" if r.random() < .72 else r.choice(["brown", "dark", "old"])
            window(m, w, u, v, wd_, h_, 0, st, r, sill=r.random() < .7,
                   blind=r.random() < .2 and r.uniform(.15, .5))
            if r.random() < .85:                                        # painted surround
                _surround(m, w, u, v, wd_, h_, col, r)
            if f == 0 and st != "old" and r.random() < .75:        # security grille
                for k in range(3):
                    gu = u + (k + 1) * wd_ / 4
                    m.block("metal_dark", w, gu - .012, v + .05, .024, h_ - .10, .07, .095, GRILLE)
                m.block("metal_dark", w, u + .05, v + h_ * .52, wd_ - .10, .024, .07, .095, GRILLE)
            if f == 1 and wd_ > 1.0 and r.random() < .28:          # AC unit under the window
                ax = u + wd_ / 2 - .33
                for bx in (ax + .07, ax + .53):                          # bracket arms
                    m.block("metal_dark", w, bx, v - .74, .06, .10, .03, .30, "#5d6165")
                m.block("pvc", w, ax, v - .68, .66, .52, .03, .34, "#cbc8bf")
                m.panel("metal_dark", w, ax + .05, v - .63, .56, .42, .36, "#77756e")
                for k in range(3):                                       # fan-grille slats
                    m.panel("metal", w, ax + .09, v - .585 + k * .12, .48, .022, .38, "#8f8d86")
        _weather(m, w, r, col, zg, tuple(ops))
        _patches(m, w, r, col, r.randint(1, 2), gv, blank[i])
        if w.L > 8:                                       # downpipes: both ends, + one mid-bay gap
            pus = [.18, w.L - .18] if w.L > 18 else ([.18] if r.random() < .5 else [w.L - .18])
            if w.L > 40:
                pus.append(min(max(round(w.L * .5 / s) * s, .6), w.L - .6))
            for pu in pus:
                m.tube("metal_dark", [w.at(pu, .35, .09), w.at(pu, H - .25, .09)], .05, 6, PIPE)
                m.block("metal_dark", w, pu - .03, gv + 1.35, .06, .05, .02, .09, PIPE)   # clamp

    # ---- main entrance: concrete portal, canopy, glazed doors, lamps, notice board
    if main_i is not None:
        w = ws[main_i][1]
        _portal(m, w, eu_main, gv, 0)
        m.block("plastic", w, su0, sv0, sw, .66, .02, .12, SIGN_BG)
        _text(m, w, eu_main - tw / 2, sv0 + .13, h_b, NAME, SIGN_TX, .14, .20)

    # ---- side entrances: dusty metal-framed doors with slab canopies
    for i, (eu, kind) in ents.items():
        if kind == "main" or i >= len(ws): continue
        _side_entry(m, ws[i][1], eu, gv, zg, lod, r)

    # ---------------- flat roof: deck, gravel margin, parapet, cap, stair bulkhead
    Pp = Polygon(ring)
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    m.sweep("plaster", [(-.15, 0.), (-.15, .5), (.15, .5), (.15, 0.)], ring, z1, closed=True, color=_tint(wc, .96))
    m.sweep("metal_dark", [(-.22, .48), (-.22, .545), (.22, .545), (.22, .48)], ring, z1, closed=True, color="#5c5f63")
    if lod == 0:
        band = Pp.difference(Pp.buffer(-.7, join_style=2))
        if not band.is_empty and band.area > .5:
            m.shape("gravel", band, z1 + .02, "#625e56")
        _bulkhead(m, max((w for _e, w in ws), key=lambda w: w.L), Pp, wc, z1)


def _portal(m, w, eu, gv, lod):
    """Concrete portal surround, canopy slab and glazed double doors at the main entrance."""
    if lod:
        m.panel("flat", w, eu - 1.1, gv, 2.2, 2.8, .03, INTER)
        m.block("concrete", w, eu - 2.3, gv + 3.35, 4.6, .16, 0, 1.1, CONC)
        return
    m.block("concrete", w, eu - 2.3, gv, 1.2, 3.35, 0, .16, CONC)          # surround
    m.block("concrete", w, eu + 1.1, gv, 1.2, 3.35, 0, .16, CONC)
    m.block("concrete", w, eu - 2.3, gv + 2.8, 4.6, .55, 0, .16, CONC)     # lintel
    m.block("concrete", w, eu - 2.5, gv + 3.35, 5.0, .16, 0, 1.30, CONC)   # canopy slab
    m.block("concrete", w, eu - 2.5, gv + 3.29, 5.0, .06, 1.24, 1.30, CONC_D)   # drip edge
    m.panel("flat", w, eu - 1.08, gv + .02, 2.16, 2.46, -.10, INTER)       # interior behind the glass
    for s in (-1, 1):                                                       # glazed leaves
        m.panel("glass", w, eu + s * .55 - .48, gv + .62, .96, 1.78, -.06, GLASS_D)
        m.block("metal_dark", w, eu + s * .55 - .48, gv + .06, .96, .56, -.07, -.03, FRAME_D)   # kick panel
    m.block("metal_dark", w, eu - .035, gv, .07, 2.5, -.08, -.02, FRAME_D)  # centre mullion
    m.block("metal_dark", w, eu - 1.13, gv, .06, 2.86, -.08, .02, FRAME_D)  # jambs
    m.block("metal_dark", w, eu + 1.07, gv, .06, 2.86, -.08, .02, FRAME_D)
    m.block("metal_dark", w, eu - 1.13, gv + 2.5, 2.26, .06, -.08, .02, FRAME_D)
    m.panel("glass", w, eu - 1.07, gv + 2.56, 2.14, .22, -.05, GLASS_D)    # transom
    for hs in (-.10, .10):                                                  # pull handles
        m.tube("metal", [w.at(eu + hs, gv + .95, .03), w.at(eu + hs, gv + 1.55, .03)], .018, 6, "#9a9da1")
    for s in (-1, 1):                                                       # wall lamps
        m.block("lamp", w, eu + s * 2.62 - .07, gv + 2.45, .14, .26, .02, .13, "#fff1cf")
    ub = eu + 2.9                                                           # notice board
    m.block("wood", w, ub, gv + 1.05, 1.05, .78, .02, .06, "#6b4a33")
    for k in range(4):
        m.panel("flat", w, ub + .07 + (k % 2) * .48, gv + 1.13 + (k // 2) * .36, .42, .30, .08,
                ("#d9d6cd", "#ccd2d4", "#d6cfc4", "#c9b8a8")[k])
    m.block("pvc", w, eu - 3.05, gv + 1.5, .32, .28, .02, .06, "#e8e5da")   # house number
    _text(m, w, eu - 2.99, gv + 1.55, .17, "20", "#23211e", .07, .10)
    # landing or steps down to the terrain in front
    xf, yf = w.at(eu, gv, 1.2)[:2]
    d = (w.z0 + gv) - ground(xf, yf)
    if d > .12:
        ns = max(1, min(4, round(d / .165))); rr = d / ns
        for k in range(ns):
            m.block("concrete", w, eu - 1.7, gv - (k + 1) * rr, 3.4, rr, k * .32, (k + 1) * .32, CONC_D)
    else:
        m.block("concrete", w, eu - 1.9, gv - .14, 3.8, .14, 0, 1.5, CONC_D)