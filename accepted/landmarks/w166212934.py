"""Софийска опера и балет (Sofia Opera, 1906, neoclassical "marble palace") -
modelled from the real 12-point footprint and the cityphotos:
  - cream / sun-faded ivory stone facade, porch of 12 IONIC columns (shaft
    ~9 m, volute capitals) on a low podium, in front of a wall with tall
    doors and windows; the columns carry the entablature which forms the
    roofline of the facade block (top ~13 m);
  - entablature: architrave, one huge sculpted FRIEZE band (the famous
    relief), cornice with modillions;
  - inside the ring: rust-red weathered-metal clerestory wall of the
    auditorium (12.9-15.3 m) with its own windows, and a light-grey
    HIPPED metal roof, ridge ~19.2 m (= b.height 25.4 over b.z0);
  - the plaza in front falls ~3.5 m to the street: a broad stair;
  - flat roof of the NW wing carries rows of small skylights (aerial photo).
Local frame: u along the main facade (u 0..38.9 along edge 3), w inward.
Heights in metres above b.zg unless noted.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening

STONE = "#d8ceba"     # sun-faded ivory marble-ish
TRIM = "#e6dfcd"      # lighter carved trim
FRIEZE = "#cfc4ac"    # relief band, a touch darker
PLINTH = "#b5ac9b"    # grey stone podium
RUST = "#7d4a38"      # weathered metal clerestory
ROOF = "#a9afb2"      # light grey metal roof
ROOF_D = "#8f979b"
GLASS = "#252c33"
BRONZE = "#4c3b26"
DECK = "#7e807c"
METAL = "#3a4046"

# local frame: origin at ring point 3 (north end of the colonnade facade)
_O = np.array([3410.77, 2258.45])
_U = np.array([0.1357, -0.9907])     # along the facade, towards the south end
_W = np.array([0.9907, 0.1357])      # inward (east-north-east)

FAC_L = 38.91            # length of the colonnade facade (edge 3)
POD = 0.45               # podium / plinth top above zg
COL_V0 = POD             # column base
COL_H = 9.15             # base to abacus top (top = 9.6 above zg)
ARCH = (9.60, 10.50)     # architrave
FRZ = (10.50, 12.10)     # sculpted frieze band
COR = (12.10, 12.65)     # cornice with modillions
CROWN_V = 12.95          # top of the porch entablature = ring roofline
RING_COR = (12.25, 12.95)   # cornice band round the whole ring
HALL = (-8.0, 34.0, 2.0, 32.0)   # u0,u1,w0,w1 of the auditorium volume
HALL_V0, EAVE_V = 12.95, 15.30
RIDGE_V = 19.20

COL_U = [4.65, 7.25, 9.85, 12.45, 15.05, 17.65, 21.25, 23.85, 26.45, 29.05, 31.65, 34.25]
COL_N = 1.35             # column axis, in front of the facade wall
COL_R = 0.56             # shaft radius at the base

_Z0G = -38.57            # set in build()


def P(u, w):
    p = _O + _U * u + _W * w
    return (float(p[0]), float(p[1]))


def _w3(want):
    v = np.asarray(want, float)
    return (float(v[0]), float(v[1]), float(v[2])) if v.size == 3 else (float(v[0]), float(v[1]), 0.0)


def quad4(m, mat, pts, color, want=None):
    a, b, c, d = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, d - a)
    w3 = _w3(want)
    if w3 is not None and float(np.dot(n, np.asarray(w3))) < 0:
        pts = (pts[0], pts[3], pts[2], pts[1])
    m.quad(mat, *pts, color=color)


def tri3(m, mat, pts, color, want=None):
    a, b, c = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    w3 = _w3(want)
    if w3 is not None and float(np.dot(n, np.asarray(w3))) < 0:
        pts = (pts[0], pts[2], pts[1])
    m.tri(mat, pts, color=color)


# ---------------------------------------------------------------- one ionic column
def column(m, Fw, u, v0, lod, r):
    """Ionic column standing in front of the facade wall Fw at n=COL_N."""
    tint = 1.0 + (r.random() - .5) * .05
    col = _tint(STONE, tint)
    n = COL_N
    hs = COL_H - 1.0                       # shaft height (base 0.32 + neck/echinus .68)
    if lod >= 1:
        m.block("plaster", Fw, u - .72, v0, 1.44, .34, n - .72, n + .72, _tint(PLINTH, 1.0))
        m.block("plaster", Fw, u - COL_R - .02, v0 + .34, 2 * COL_R + .04, COL_H - 1.0, n - COL_R - .02, n + COL_R + .02, col)
        m.block("plaster", Fw, u - .70, v0 + COL_H - .62, 1.40, .28, n - .70, n + .70, col)
        m.block("plaster", Fw, u - .74, v0 + COL_H - .34, 1.48, .34, n - .74, n + .74, TRIM)
        return
    # podium plinth
    m.block("plaster", Fw, u - .72, v0, 1.44, .30, n - .72, n + .72, _tint(PLINTH, 1.0))
    # turned shaft with entasis + Attic base + echinus (revolve around the axis)
    cx, cy = Fw.at(u, v0 + .30, n)[:2]
    prof = [(.70, 0), (.70, .09), (.60, .20), (.575, .30),
            (.565, .55), (.545, hs * .35), (.525, hs * .68), (.512, hs * .92), (.505, hs),
            (.52, hs + .10), (.60, hs + .22), (.655, hs + .32), (.66, hs + .40)]
    prof = [(rr, z + .0) for rr, z in prof]
    base = Fw.at(u, v0 + .30, n)
    m.revolve("plaster", prof, (base[0], base[1], base[2]), sides=12, color=col)
    # abacus
    m.block("plaster", Fw, u - .74, v0 + .30 + hs + .40, 1.48, .30, n - .74, n + .74, TRIM)
    # volutes: horizontal scroll on the street- and wall-facing faces
    for sgn in (-1, 1):
        a = Fw.at(u - .62, v0 + .30 + hs + .26, n + sgn * .58)
        b = Fw.at(u + .62, v0 + .30 + hs + .26, n + sgn * .58)
        m.tube("plaster", [a, b], .155, sides=8, color=_tint(TRIM, .98))
        for uu in (u - .62, u + .62):
            c = Fw.at(uu, v0 + .30 + hs + .26, n + sgn * .58)
            m.tube("plaster", [(c[0], c[1], c[2] - .02), (c[0], c[1], c[2] + .02)], .20, sides=8, color=col)
    # necking line
    m.block("plaster", Fw, u - .52, v0 + .30 + hs - .06, 1.04, .08, n - .52, n + .52, _tint(PLINTH, 1.05))


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ---------------------------------------------------------------- hipped roof
def hip_roof(m, lod, col):
    u0, u1, w0, w1 = HALL
    ov = 0.30
    e0, e1, f0, f1 = u0 - ov, u1 + ov, w0 - ov, w1 + ov
    hw = (f1 - f0) / 2
    r_a, r_b = u0 + hw, u1 - hw            # ridge ends (along u)
    wc = (f0 + f1) / 2
    ze = EAVE_V - .06
    zr = RIDGE_V
    Pt = lambda uu, ww, zz: (*P(uu, ww), zg + zz)
    # long slopes (towards -w and +w)
    quad4(m, "roof_metal", [Pt(e0, f0, ze), Pt(e1, f0, ze), Pt(r_b, wc, zr), Pt(r_a, wc, zr)], col, want=(-_W[0], -_W[1], .55))
    quad4(m, "roof_metal", [Pt(e1, f1, ze), Pt(e0, f1, ze), Pt(r_a, wc, zr), Pt(r_b, wc, zr)], col, want=( _W[0],  _W[1], .55))
    # end hips (triangles)
    tri3(m, "roof_metal", [Pt(e0, f0, ze), Pt(e0, f1, ze), Pt(r_a, wc, zr)], _tint(col, .96), want=(-_U[0], -_U[1], .7))
    tri3(m, "roof_metal", [Pt(e1, f1, ze), Pt(e1, f0, ze), Pt(r_b, wc, zr)], _tint(col, .96), want=( _U[0],  _U[1], .7))
    # ridge cover
    quad4(m, "roof_metal", [Pt(r_a - .1, wc - .18, zr + .12), Pt(r_b + .1, wc - .18, zr + .12),
                            Pt(r_b + .1, wc + .18, zr + .12), Pt(r_a - .1, wc + .18, zr + .12)], ROOF_D, want=(0, 0, 1))
    if lod == 0:
        # two long skylight strips on the street-facing slope + ridge vents
        t1, t2 = .40, .40 + 1.7 / (wc - f0)
        for ua, ub in ((r_a + 1.2, (r_a + r_b) / 2 - .4), ((r_a + r_b) / 2 + .4, r_b - 1.2)):
            wa, za = f0 + (wc - f0) * t1, ze + (zr - ze) * t1
            wb, zb = f0 + (wc - f0) * t2, ze + (zr - ze) * t2
            quad4(m, "glass", [Pt(ua, wa, za + .03), Pt(ub, wa, za + .03), Pt(ub, wb, zb + .03), Pt(ua, wb, zb + .03)],
                  _tint(GLASS, 1.25), want=(-_W[0], -_W[1], .55))
        for uu in (r_a + (r_b - r_a) * .3, r_a + (r_b - r_a) * .7):
            m.box("metal", (*P(uu, wc), zg + zr + .3), (.7, .5, .6), math.degrees(math.atan2(_U[1], _U[0])), METAL)


zg = 0.0   # set in build(); used by hip_roof helpers


def build(b, m, lod, r, P_):
    global _Z0G, zg
    zg = b.zg
    ring = [tuple(p) for p in b["ring"]]
    z0, top = b.z0, zg + RING_COR[1]
    col_w = P_.get("wall_color") or STONE
    col_r = P_.get("roof_color") or ROOF
    VG = zg - z0                        # v of the ground-floor level on walls that start at z0

    # ================================================================ LOD 2: flat massing
    if lod == 2:
        m.prism("flat", ring, z0, zg + CROWN_V, color=col_w, top=False)
        m.prism("flat", [P(HALL[0], HALL[2]), P(HALL[1], HALL[2]), P(HALL[1], HALL[3]), P(HALL[0], HALL[3])],
                zg + HALL_V0, zg + EAVE_V, color=RUST, top=False)
        u0, u1, w0, w1 = HALL
        hw = (w1 - w0) / 2
        pts = [(*P(u0 - .3, w0 - .3), zg + EAVE_V), (*P(u1 + .3, w0 - .3), zg + EAVE_V),
               (*P(u1 + .3, w1 + .3), zg + EAVE_V), (*P(u0 - .3, w1 + .3), zg + EAVE_V)]
        m.tri("flat", [pts[0], pts[1], (*P(u1 - hw, (w0 + w1) / 2), zg + RIDGE_V), ], color=col_r)
        m.tri("flat", [pts[1], pts[2], (*P(u1 - hw, (w0 + w1) / 2), zg + RIDGE_V)], color=col_r)
        m.tri("flat", [pts[2], pts[3], (*P(u0 + hw, (w0 + w1) / 2), zg + RIDGE_V)], color=col_r)
        m.tri("flat", [pts[3], pts[0], (*P(u0 + hw, (w0 + w1) / 2), zg + RIDGE_V)], color=col_r)
        m.tri("flat", [(*P(u0 + hw, (w0 + w1) / 2), zg + RIDGE_V), (*P(u1 - hw, (w0 + w1) / 2), zg + RIDGE_V),
                       (*P(u1 + .3, w1 + .3), zg + EAVE_V)], color=col_r)
        m.tri("flat", [(*P(u0 + hw, (w0 + w1) / 2), zg + RIDGE_V), (*P(u1 + .3, w1 + .3), zg + EAVE_V),
                       (*P(u0 - .3, w1 + .3), zg + EAVE_V)], color=col_r)
        return

    # ================================================================ main mass
    # walls of the whole ring; the colonnade facade (edge 3) gets its own wall with openings
    Fw = Wall(P(0, 0), P(FAC_L, 0), z0, top)             # colonnade facade, outward n = towards the street
    for i in range(len(ring)):
        if i == 3:
            continue
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, top)
        L = w.L
        if L < 1.2:
            m.wall("plaster_rough", w, color=col_w)
            continue
        offs = []
        if i == 0:                                       # party wall to the neighbour: blank
            m.wall("plaster_rough", w, color=col_w)
            continue
        if i == 1:                                       # Rakovsky, north wing
            n, wdw, wht, rows = 3, 1.4, 2.2, (2.3, 5.6, 8.8)
        elif i == 6:                                     # Vrachcha (south)
            n, wdw, wht, rows = 9, 1.5, 2.2, (2.3, 5.6, 8.8)
        elif i in (9, 11):                               # east / west wings
            n, wdw, wht, rows = 6, 1.3, 2.1, (2.3, 5.6, 8.8)
        elif i in (4, 10):                               # short returns
            n, wdw, wht, rows = 2, 1.2, 1.9, (2.5, 6.0, 9.4)
        else:                                            # i in (2, 5, 7, 8): narrow walls
            n, wdw, wht, rows = 1, 1.1, 1.8, (2.5, 6.0, 9.4)
        for f in rows:
            for k in range(n):
                uu = (k + .5) * L / n
                offs.append(Opening(uu - wdw / 2, VG + f, wdw, wht))
        m.wall("plaster_rough", w, offs, color=col_w)
        if offs and lod == 0:
            for o in offs:
                _frame(m, w, o, "white")
        elif offs:
            for o in offs:
                m.panel("glass", w, o.u, o.v, o.w, o.h, .02, GLASS)

    # roof deck + cornice band round the ring (band = buffered ring minus a hole,
    # NOT a filled buffer: a filled one would cap the whole deck with plaster)
    m.polygon("roof_metal", ring, zg + RING_COR[0] + .02, color=_tint(DECK, 1.0))
    cor = list(Polygon(ring).buffer(.16).exterior.coords)[:-1]
    hole = list(Polygon(ring).buffer(-.16).exterior.coords)[:-1]
    m.prism("plaster", cor, zg + RING_COR[0], zg + RING_COR[1], holes=[hole], color=TRIM, top=True)
    # grey plinth band round the whole building
    pl = list(Polygon(ring).buffer(.07).exterior.coords)[:-1]
    m.prism("plaster", pl, z0, zg + POD, color=_tint(PLINTH, .92), top=True)

    # ================================================================ facade: wall with openings
    offs = []
    # central double door
    offs.append(Opening(FAC_L / 2 - 1.15, VG + POD, 2.3, 3.55))
    # tall windows in the bays between the columns (skip the door bay and the two beside it)
    for k in range(len(COL_U) - 1):
        cu = (COL_U[k] + COL_U[k + 1]) / 2
        if k == 5:
            continue
        offs.append(Opening(cu - .8, VG + 2.2, 1.6, 4.3))
    cut = m.wall("plaster_rough", Fw, offs, color=col_w)
    if lod == 0:
        for o in cut:
            _frame(m, Fw, o, "bronze" if o.h < 4 else "white")
        # stone surrounds + sills on the tall windows
        for o in cut:
            if o.h > 4:
                m.block("plaster", Fw, o.u - .18, o.v - .16, o.w + .36, .16, 0, .10, TRIM)
                m.block("plaster", Fw, o.u - .14, o.v + o.h, o.w + .28, .14, 0, .07, TRIM)
    else:
        for o in cut:
            m.panel("glass", Fw, o.u, o.v, o.w, o.h, .02, GLASS)

    # ================================================================ porch entablature
    e_n0, e_n1 = .02, 2.06                             # architrave depth over the columns
    a0, a1 = VG + ARCH[0], VG + ARCH[1]
    f0, f1 = VG + FRZ[0], VG + FRZ[1]
    c0, c1 = VG + COR[0], VG + COR[1]
    m.block("plaster", Fw, -.15, a0, FAC_L + .3, a1 - a0, e_n0, e_n1, _tint(STONE, 1.02))
    m.block("plaster", Fw, -.15, a1 - .05, FAC_L + .3, .10, e_n0, e_n1 + .06, TRIM)   # fillet
    m.block("plaster", Fw, -.15, f0, FAC_L + .3, f1 - f0, e_n0, e_n1 - .06, FRIEZE)
    if lod == 0:
        # shallow carving: thin horizontal shadow lines + faint vertical joints (reads as relief)
        m.block("plaster", Fw, -.15, f1 - .14, FAC_L + .3, .14, e_n1 - .06, e_n1 + .01, _tint(FRIEZE, .86))
        m.block("plaster", Fw, -.15, f0, FAC_L + .3, .12, e_n1 - .06, e_n1 + .01, _tint(FRIEZE, .88))
        uu = .4
        while uu < FAC_L:
            m.block("plaster", Fw, uu, f0 + .16, .05, f1 - f0 - .34, e_n1 - .06, e_n1 - .005, _tint(FRIEZE, .95))
            uu += 1.7 + r.random() * .8
    m.block("plaster", Fw, -.25, c0, FAC_L + .5, c1 - c0, e_n0, e_n1 + .22, TRIM)
    if lod == 0:
        # modillions under the cornice (photo 4: a row of blocks)
        uu = .3
        while uu < FAC_L:
            m.block("plaster", Fw, uu, c0 + .02, .38, c1 - c0 - .10, e_n1 + .02, e_n1 + .20, _tint(TRIM, .97))
            uu += .95
    m.block("plaster", Fw, -.35, c1, FAC_L + .7, VG + CROWN_V - c1, e_n0, e_n1 + .34, _tint(TRIM, 1.03))

    # ================================================================ columns
    for cu in COL_U:
        column(m, Fw, cu, VG + COL_V0, lod, r)

    # ================================================================ stair (street is ~3.5 m below)
    if True:
        u_c = FAC_L / 2
        sw = 13.0
        n_st, rise = 19, .215
        rot = math.degrees(math.atan2(_U[1], _U[0]))
        for k in range(n_st):
            v_t = POD - k * rise
            cz = (zg + v_t + z0) / 2
            wc = -(k + .5) * .34
            p = P(u_c, wc)
            m.box("concrete", (p[0], p[1], cz), (sw, .345, zg + v_t - z0), rot, _tint(PLINTH, 1.06 if k % 2 else 1.0))
        # cheek walls along the stair
        for sgn in (-1, 1):
            p0, p1 = P(u_c + sgn * (sw / 2 + .18), .0), P(u_c + sgn * (sw / 2 + .18), -n_st * .34)
            wcw = Wall(p0, p1, z0, zg + POD + .55)
            m.wall("concrete", wcw, color=_tint(PLINTH, 1.02))
            m.block("concrete", wcw, 0, wcw.H - .12, wcw.L, .12, 0, .5, TRIM)

    # ================================================================ hall + roof
    hu0, hu1, hw0, hw1 = HALL
    m.prism("roof_metal", [P(hu0, hw0), P(hu1, hw0), P(hu1, hw1), P(hu0, hw1)],
            zg + RING_COR[0] + .02, zg + EAVE_V, color=RUST, top=False)
    if lod == 0:
        # windows in the rust clerestory band (dark quads just proud of the face)
        dw0, dw1 = zg + 13.45, zg + 15.00
        sides = [((hu0 + 4, hw0), (hu1 - 4, hw0), 5), ((hu0 + 4, hw1), (hu1 - 4, hw1), 4),
                 ((hu0, hw1 - 6), (hu0, hw0 + 6), 2), ((hu1, hw0 + 6), (hu1, hw1 - 6), 2)]
        for (ua, wa), (ub, wb), nwin in sides:
            ww = Wall(P(ua, wa), P(ub, wb), zg + HALL_V0, zg + EAVE_V)
            for k in range(nwin):
                uc = (k + .5) * ww.L / nwin
                m.quad("glass", ww.at(uc - .8, dw0 - zg - HALL_V0 + .02, .05),
                       ww.at(uc + .8, dw0 - zg - HALL_V0 + .02, .05),
                       ww.at(uc + .8, dw1 - zg - HALL_V0 - .02, .05),
                       ww.at(uc - .8, dw1 - zg - HALL_V0 - .02, .05), GLASS)
                m.block("metal_dark", ww, uc - .9, dw0 - zg - HALL_V0 - .10, 1.8, .10, .02, .09, _tint(RUST, .8))
    # fascia under the eaves
    m.prism("metal", [P(hu0 - .34, hw0 - .34), P(hu1 + .34, hw0 - .34), P(hu1 + .34, hw1 + .34), P(hu0 - .34, hw1 + .34)],
            zg + EAVE_V - .30, zg + EAVE_V + .02, color=ROOF_D, top=False)
    hip_roof(m, lod, col_r)

    # ================================================================ flat-roof skylights on the NW wing
    if lod == 0:
        deck_z = zg + RING_COR[0] + .02
        rot = math.degrees(math.atan2(_U[1], _U[0]))
        for uu in (-13.5, -10.0, -6.5):
            for ww_ in (10.0, 24.0, 38.0):
                p = P(uu, ww_)
                m.box("metal", (p[0], p[1], deck_z + .13), (1.5, 2.0, .26), rot, METAL)
                a, b, c, d = P(uu - .6, ww_ - .85), P(uu + .6, ww_ - .85), P(uu + .6, ww_ + .85), P(uu - .6, ww_ + .85)
                m.quad("glass", (*a, deck_z + .28), (*b, deck_z + .28), (*c, deck_z + .28), (*d, deck_z + .28), _tint(GLASS, 1.3))


def _frame(m, w, o, style):
    """Simple window/door frame in a cut opening: jamb lines, glass, sill."""
    u, v, wd, h = o.u, o.v, o.w, o.h
    if style == "bronze":
        m.block("door", w, u - .05, v, wd + .1, .12, -.02, .10, BRONZE)          # head
        for uu in (u - .10, u + wd - .02):
            m.block("door", w, uu, v, .12, h, -.02, .10, BRONZE)
        m.panel("glass", w, u, v, wd, h, -.28, GLASS)
        # leaves + fanlight bar
        m.quad("door", w.at(u + .06, v + .06, -.26), w.at(u + wd / 2 - .03, v + .06, -.26),
               w.at(u + wd / 2 - .03, v + h * .72, -.26), w.at(u + .06, v + h * .72, -.26), _tint(BRONZE, 1.25))
        m.quad("door", w.at(u + wd / 2 + .03, v + .06, -.26), w.at(u + wd - .06, v + .06, -.26),
               w.at(u + wd - .06, v + h * .72, -.26), w.at(u + wd / 2 + .03, v + h * .72, -.26), _tint(BRONZE, 1.25))
        m.quad("glass", w.at(u + .06, v + h * .76, -.26), w.at(u + wd - .06, v + h * .76, -.26),
               w.at(u + wd - .06, v + h - .06, -.26), w.at(u + .06, v + h - .06, -.26), _tint(GLASS, 1.4))
    else:
        m.panel("glass", w, u, v, wd, h, -.24, GLASS)
        f = .07
        for u0, v0, u1, v1 in ((u, v, u + f, v + h), (u + wd - f, v, u + wd, v + h),
                               (u, v + h - f, u + wd, v + h), (u, v, u + wd, v + f),
                               (u + wd / 2 - .035, v, u + wd / 2 + .035, v + h)):
            m.quad("plastic", w.at(u0, v0, .015), w.at(u1, v0, .015), w.at(u1, v1, .015), w.at(u0, v1, .015), "#cfd2d4")