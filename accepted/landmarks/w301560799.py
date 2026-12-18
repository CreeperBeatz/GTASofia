"""Жилищна сграда на Иван Парушев, бул. Евлоги и Христо Георгиеви 159 (Н. Лазаров).

An early-20th-c. Oborishte corner villa: three storeys of sun-faded salmon
plaster with white trim on a grey stone plinth, steep dark hipped roof with
deep eaves. The boulevard (east) facade carries TWO corner towers - square
shafts that rise past the eaves into an octagonal lantern stage and a tall
faceted spire with corner spikes and a finial - and between them the 1 m wide
central entrance risalit: classical portal with dark wood doors, a balustrade
balcony above and its own curved (ogee) gable dormer on the roof. The north
facade ends in a big curved-gable dormer with wooden brackets at its west end.
Photo cityphotos/w301560799_1.jpg (camera from the NE, bearing 225).

Frame: local a = west->east along the south facade (0..14.2), c = south->north
along the west facade (0..17.4); the entrance risalit face sits at a = 15.25.
Params: wall_color, wall_color2, trim_color, roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng

WALL_C = "#e6c8b4"        # sun-faded salmon plaster
WALL_D = "#d6b49e"        # shaded plaster (tower returns, gable cheeks)
TRIM_C = "#f2ead9"        # warm white trim
PLINTH = "#a29a8c"        # grey stone base
ROOF_C = "#4a3d34"        # dark chocolate-brown roof
ROOF_D = "#372e26"        # fascia, bargeboards, brackets
SPIRE_C = "#3f372e"       # spire shingles
GLASS_C = "#394049"       # dark blue-grey glass
FRAME_C = "#ece4d4"       # white window frames
MULL_C = "#d9d1c0"        # glaze bars
DOOR_C = "#4b3626"        # dark wood doors
DOOR_P = "#63482f"        # door panels, lit
STEP_C = "#b2ab9c"        # stone steps
PIPE_C = "#5c6156"        # downpipes
SOFFIT = "#4a443b"        # shadowed soffit under the eaves


# ---------------------------------------------------------------- frame
def _frame(b):
    """Local frame: origin at the SW corner, u east-ish along the south facade,
    w north-ish along the west facade (right-handed)."""
    ring = [np.asarray(p[:2], float) for p in b["ring"]]
    cen = np.mean(ring, axis=0)
    ang = [math.degrees(math.atan2((r - cen)[1], (r - cen)[0])) % 360 for r in ring]
    i = min(range(len(ring)), key=lambda k: min(abs(ang[k] - 225), 360 - abs(ang[k] - 225)))
    o = ring[i]
    nxt = [ring[(i + 1) % len(ring)], ring[(i - 1) % len(ring)]]
    e = max(nxt, key=lambda p: p[0])
    u = (e - o) / np.linalg.norm(e - o)
    w = np.array([-u[1], u[0]])
    return o, u, w


# ---------------------------------------------------------------- small helpers
def _nrm(p0, p1, p2):
    return np.cross(np.subtract(p1, p0), np.subtract(p2, p0))


def _quad_up(m, mat, p0, p1, p2, p3, color):
    if _nrm(p0, p1, p2)[2] < 0:
        p0, p1, p2, p3 = p3, p2, p1, p0
    m.quad(mat, p0, p1, p2, p3, color)


def _quad_dn(m, mat, p0, p1, p2, p3, color):
    if _nrm(p0, p1, p2)[2] > 0:
        p0, p1, p2, p3 = p3, p2, p1, p0
    m.quad(mat, p0, p1, p2, p3, color)


def _tri_up(m, mat, p0, p1, p2, color):
    """Up-facing triangle regardless of the winding we happen to have."""
    if _nrm(p0, p1, p2)[2] < 0:
        p1, p2 = p2, p1
    m.tri(mat, [p0, p1, p2], None, color)


def _quad_face(m, mat, p0, p1, p2, p3, color, out):
    out = np.asarray(out, float)
    if out.shape == (2,):
        out = np.array([out[0], out[1], 0.0])
    if np.dot(_nrm(p0, p1, p2), out) < 0:
        p0, p1, p2, p3 = p3, p2, p1, p0
    m.quad(mat, p0, p1, p2, p3, color)


def _octa(ca, cc, r, rot=22.5):
    return [(ca + r * math.cos(math.radians(rot + k * 45)), cc + r * math.sin(math.radians(rot + k * 45)))
            for k in range(8)]


def _frust(m, mat, ring, z0, z1, s1, color, cap=True):
    """Prism frustum: ring (CCW local a,c) at z0 scaled by s1 at z1."""
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    top = [(cx + (p[0] - cx) * s1, cy + (p[1] - cy) * s1) for p in ring]
    n = len(ring)
    for k in range(n):
        k2 = (k + 1) % n
        _quad_up(m, mat, (*ring[k], z0), (*ring[k2], z0), (*top[k2], z1), (*top[k], z1), color)
    if cap and s1 > 0.04:
        m.polygon(mat, top, z1, color=color)


def _ridge_line(m, mat, p0, p1, wd, ht, color):
    d = np.subtract(np.asarray(p1, float), np.asarray(p0, float))
    d[2] = 0
    L = math.hypot(d[0], d[1]) or 1
    t = np.array([-d[1], d[0], 0]) / L
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a0, a1 = p0 + t * wd, p1 + t * wd
    b0, b1 = p0 - t * wd, p1 - t * wd
    ap0, ap1 = p0 + [0, 0, ht], p1 + [0, 0, ht]
    _quad_up(m, mat, a0, a1, ap1, ap0, color)
    _quad_up(m, mat, b1, b0, ap0, ap1, color)


# ---------------------------------------------------------------- facade kit
def _win(m, w, u, v, ww, wh, rr, ped=False, rear=False):
    """Classical white-framed window in a cut opening: surround, recessed
    glass, glaze bars, sill, optional entablature pediment."""
    g = -.12
    m.panel("glass", w, u + .02, v + .02, ww - .04, wh - .04, g,
            GLASS_C if rr.random() > .3 else "#424b54")
    f = .09
    m.block("plaster", w, u - f, v - f, ww + 2 * f, f, 0, .04, FRAME_C)
    m.block("plaster", w, u - f, v + wh, ww + 2 * f, f, 0, .04, FRAME_C)
    m.block("plaster", w, u - f, v, f, wh, 0, .04, FRAME_C)
    m.block("plaster", w, u + ww, v, f, wh, 0, .04, FRAME_C)
    mb = .055
    m.panel("plaster", w, u + ww / 2 - mb / 2, v + .02, mb, wh - .04, g + .05, MULL_C)
    for t in (.36, .68):
        m.panel("plaster", w, u + .02, v + wh * t, ww - .04, mb, g + .05, MULL_C)
    m.block("concrete", w, u - .16, v - .14, ww + .32, .14, 0, .10, "#c9c2b2" if not rear else "#b7b0a1")
    if ped:
        m.block("plaster", w, u - .20, v + wh + .10, ww + .40, .20, 0, .09, FRAME_C)
        m.block("plaster", w, u - .28, v + wh + .30, ww + .56, .10, 0, .13, FRAME_C)
        m.block("plaster", w, u - .10, v + wh + .12, .20, .16, .09, .13, FRAME_C)


def _portal(m, w, uc, G, tc):
    """Classical entrance: pilasters, entablature, cornice, wood doors, steps."""
    m.block("plaster", w, uc - 1.32, G, .30, 3.05, 0, .12, tc)
    m.block("plaster", w, uc + 1.02, G, .30, 3.05, 0, .12, tc)
    m.block("plaster", w, uc - 1.32, G + 2.80, 2.64, .28, 0, .12, tc)
    m.block("plaster", w, uc - 1.44, G + 3.08, 2.88, .14, 0, .17, tc)
    m.panel("door", w, uc - .96, G + .04, 1.92, 2.10, -.14, DOOR_C)
    for s in (-1, 1):
        m.panel("wood", w, uc + (s * .10 if s > 0 else -.86), G + .30, .76, .80, -.12, DOOR_P)
        m.panel("wood", w, uc + (s * .10 if s > 0 else -.86), G + 1.30, .76, .70, -.12, DOOR_P)
    m.panel("glass", w, uc - .90, G + 2.24, 1.80, .50, -.12, "#3d444c")
    m.panel("plaster", w, uc - .02, G + .04, .04, 2.10, -.12, DOOR_C)
    for k in range(4):
        m.block("concrete", w, uc - 1.25 - .16 * k, G - .155 * (k + 1), 2.5 + .32 * k, .16, 0,
                .35 + .20 * k, STEP_C)


def _balcony(m, w, uc, v, wd, depth, tc):
    """Balustrade balcony: slab, balusters on three sides, rails."""
    m.block("plaster", w, uc - wd / 2, v - .16, wd, .18, 0, depth, tc)
    m.block("plaster", w, uc - wd / 2, v + .82, wd, .10, depth - .12, depth, tc)
    for s in (-1, 1):
        m.block("plaster", w, uc + s * (wd / 2 - .05) - .05, v + .82, .10, .10, 0, depth, tc)
    n = max(2, round(wd / .27))
    for k in range(n + 1):
        uu = uc - wd / 2 + .07 + k * (wd - .14) / n
        m.block("plaster", w, uu - .045, v + .02, .09, .80, depth - .16, depth - .05, tc)
    for s in (-1, 1):
        for k in range(1, 4):
            d = k * depth / 4
            m.block("plaster", w, uc + s * (wd / 2 - .05) - .045, v + .02, .09, .80, d - .045, d + .045, tc)


def _curved_gable(m, P3, sdir, ddir, org, s0, s1, z_base, z_spring, z_apex, depth, wc, wd, rc, tc, rr):
    """Ogee (bell) gable dormer on a facade. org = world 3D point at s=0 on the
    wall; sdir along the facade, ddir outwards. Front face at d=depth."""
    sd, dd = np.asarray(sdir, float), np.asarray(ddir, float)
    org = np.asarray(org, float)

    def pt(s, d, z):
        p = org + sd * s + dd * d
        return (float(p[0]), float(p[1]), float(z))

    def bell(t):
        return math.sin(math.pi * min(max(t, 0.0), 1.0)) ** .72

    n = 10
    curve = [(s0 + (s1 - s0) * k / n,
              z_spring + (z_apex - z_spring) * bell(k / n)) for k in range(n + 1)]
    for k in range(n):
        (sA, zA), (sB, zB) = curve[k], curve[k + 1]
        _quad_face(m, "plaster", pt(sA, depth, z_base), pt(sB, depth, z_base), pt(sB, depth, zB),
                   pt(sA, depth, zA), wc, dd)
        _quad_face(m, "plaster", pt(sA, .03, z_base), pt(sB, .03, z_base), pt(sB, .03, zB),
                   pt(sA, .03, zA), wd, -dd)
    for s, sgn in ((s0, -1), (s1, 1)):
        out = sd * sgn
        _quad_face(m, "plaster", pt(s, 0, z_base), pt(s, depth, z_base), pt(s, depth, z_spring),
                   pt(s, 0, z_spring), wd, out)
    sc = (s0 + s1) / 2
    Rf, Rb = pt(sc, depth, z_apex), pt(sc, depth - .70, z_apex - .40)
    for k in range(n):
        (sA, zA), (sB, zB) = curve[k], curve[k + 1]
        _quad_up(m, "roof_metal", pt(sA, depth, zA), pt(sB, depth, zB), Rb, Rf, rc)
        _quad_dn(m, "roof_metal", pt(sA, depth, zA), pt(sB, depth, zB), Rb, Rf, rc)
    for k in range(n):
        (sA, zA), (sB, zB) = curve[k], curve[k + 1]
        _quad_up(m, "wood", pt(sA, depth + .10, zA - .06), pt(sB, depth + .10, zB - .06),
                 pt(sB, depth + .10, zB + .22), pt(sA, depth + .10, zA + .22), ROOF_D)
        _quad_dn(m, "wood", pt(sA, depth + .10, zA - .06), pt(sB, depth + .10, zB - .06),
                 pt(sB, depth + .10, zB + .22), pt(sA, depth + .10, zA + .22), ROOF_D)
    for s in (sc - .95, sc, sc + .95):
        t = (s - s0) / (s1 - s0)
        zb = z_spring + (z_apex - z_spring) * bell(t)
        p = pt(s, depth + .10, zb - .17)
        m.box("wood", p, (.09, .26, .36), math.degrees(math.atan2(sd[1], sd[0])), ROOF_D)
    m.tube("metal_dark", [pt(sc, depth + .04, z_apex), pt(sc, depth + .04, z_apex + .5)], .03, 5, ROOF_D)
    wG = Wall(pt(sc - .5, depth, 0)[:2], pt(sc + .5, depth, 0)[:2], z_apex - 1.80, z_apex - .30)
    m.block("plaster", wG, -.10, -.06, 1.2, 1.60, 0, .05, tc)
    m.panel("glass", wG, 0, 0, 1.0, 1.48, .06, GLASS_C)


def _hip_roof(m, P3, a0, a1, c0, c1, z1, rc, rd):
    """Steep hipped roof: soffit, fascia, slopes, ridge and hip caps."""
    ze, zr = z1 + .12, z1 + 3.75
    ar, cr = (a0 + a1) / 2, (c0 + c1) / 2
    hl = max(0.0, (c1 - c0 - (a1 - a0)) / 2)
    R1 = P3(ar, cr - hl, zr)
    R2 = P3(ar, cr + hl, zr) if hl > 1e-6 else R1
    A, B, C, D = P3(a0, c0, ze), P3(a1, c0, ze), P3(a1, c1, ze), P3(a0, c1, ze)
    _quad_up(m, "roof_metal", A, D, R2, R1, rc)
    _quad_up(m, "roof_metal", B, C, R2, R1, rc)
    _tri_up(m, "roof_metal", A, B, R1, rc)
    _tri_up(m, "roof_metal", D, C, R2, rc)
    _ridge_line(m, "roof_metal", R1, R2, .12, .11, rd)
    for p, q in ((A, R1), (B, R1), (D, R2), (C, R2)):
        _ridge_line(m, "roof_metal", p, q, .10, .09, rd)
    # fascia boards around the eave rectangle
    for p, q in ((A, B), (B, C), (C, D), (D, A)):
        _quad_face(m, "wood", (*p[:2], ze - .26), (*q[:2], ze - .26), (*q[:2], ze + .10), (*p[:2], ze + .10),
                   rd, _out3(P3, p, q))
    # soffit under the overhang
    _quad_dn(m, "plaster", P3(a0, c0, ze - .07), P3(a0, c1, ze - .07), P3(0, c1, ze - .07), P3(0, c0, ze - .07), SOFFIT)
    _quad_dn(m, "plaster", P3(a1, c0, ze - .07), P3(a1, c1, ze - .07), P3(14.21, c1, ze - .07), P3(14.21, c0, ze - .07), SOFFIT)
    _quad_dn(m, "plaster", P3(a0, c0, ze - .07), P3(a1, c0, ze - .07), P3(a1, 0, ze - .07), P3(a0, 0, ze - .07), SOFFIT)
    _quad_dn(m, "plaster", P3(a0, c1, ze - .07), P3(a1, c1, ze - .07), P3(a1, 17.38, ze - .07), P3(a0, 17.38, ze - .07), SOFFIT)


def _out3(P3, p, q):
    d = np.subtract(np.asarray(q[:2], float), np.asarray(p[:2], float))
    L = math.hypot(*d) or 1
    return np.array([d[1] / L, -d[0] / L, 0])


# ---------------------------------------------------------------- towers
def _tower(m, P3, W2, cen, z0, zg, TH, z_shaft, z_stage, spire, wc, wd, tc, sp, rr,
           faces, spikes=True, tiers=None):
    """Corner tower: shaft walls with windows, cornice, octagonal lantern,
    faceted spire with corner spikes and finial. cen = (a, c) local;
    z_shaft / z_stage are heights ABOVE GROUND FLOOR."""
    ta, tc_ = cen
    G = zg - z0
    z_shaft += zg
    z_stage += zg
    corners = [(ta - TH, tc_ - TH), (ta + TH, tc_ - TH), (ta + TH, tc_ + TH), (ta - TH, tc_ + TH)]
    faces4 = [("S", 0, 1), ("E", 1, 2), ("N", 2, 3), ("W", 3, 0)]
    TW = [(0.95, 1.35, G + 1.15), (1.25, 2.30, G + 3.90), (1.25, 2.30, G + 6.95)]
    for nm, i0, i1 in faces4:
        p, q = corners[i0], corners[i1]
        w = Wall(W2(*p), W2(*q), z0, z_shaft)
        ops = []
        if nm in faces and w.L > 1.2:
            for (ww, hh, vv) in TW:
                ops.append(Opening(w.L / 2 - ww / 2, vv, ww, hh, .16))
        m.wall("plaster", w, ops, wc if nm in ("E", "S", "N") else wd)
        if nm in faces:
            for (ww, hh, vv) in TW:
                _win(m, w, w.L / 2 - ww / 2, vv, ww, hh, rr, ped=False)
                m.block("plaster", w, w.L / 2 + ww / 2 + .30, vv + .35, .42, hh - .70, 0, .04, tc)
    for vB, hB in ((G + 3.20, .18), (G + 9.05, .26)):
        ringB = [(ta - TH - .05, tc_ - TH - .05), (ta + TH + .05, tc_ - TH - .05),
                 (ta + TH + .05, tc_ + TH + .05), (ta - TH - .05, tc_ + TH + .05)]
        m.prism("plaster", [W2(*p) for p in ringB], z0 + vB, z0 + vB + hB, color=tc, top=True)
    m.prism("plaster", [W2(*p) for p in [(ta - TH - .13, tc_ - TH - .13), (ta + TH + .13, tc_ - TH - .13),
                                          (ta + TH + .13, tc_ + TH + .13), (ta - TH - .13, tc_ + TH + .13)]],
            z_shaft - .20, z_shaft + .08, color=tc, top=True)
    ring = _octa(ta, tc_, 1.80)
    m.prism("plaster", [W2(*p) for p in ring], z_shaft + .08, z_stage, color=wc, top=False)
    # lantern windows on the exposed faces (applied, dark glass in white frame)
    ap = 1.80 * math.cos(math.radians(22.5))
    for nm in faces:
        da, dc = {"E": (1, 0), "N": (0, 1), "S": (0, -1), "W": (-1, 0)}[nm]
        cx, cy = ta + da * ap, tc_ + dc * ap
        tg = (-dc, da)
        w = Wall(W2(cx - tg[0] * .6, cy - tg[1] * .6), W2(cx + tg[0] * .6, cy + tg[1] * .6), z_stage - 2.6, z_stage)
        u0, v0, bw, bh = .6 - .46, .30, .92, 2.10
        m.block("plaster", w, u0, v0, bw, .10, 0, .06, tc)
        m.block("plaster", w, u0, v0 + bh - .10, bw, .10, 0, .06, tc)
        m.block("plaster", w, u0, v0 + .10, .10, bh - .20, 0, .06, tc)
        m.block("plaster", w, u0 + bw - .10, v0 + .10, .10, bh - .20, 0, .06, tc)
        m.panel("glass", w, u0 + .10, v0 + .10, bw - .20, bh - .20, .02, GLASS_C)
        m.panel("plaster", w, .6 - .03, v0 + .10, .06, bh - .20, .035, MULL_C)
        m.panel("plaster", w, u0 + .10, v0 + 1.05, bw - .20, .06, .035, MULL_C)
    m.prism("plaster", [W2(*p) for p in _octa(ta, tc_, 2.08)], z_stage, z_stage + .26, color=tc, top=True)
    # spire
    z_sp = z_stage + .26
    tiers = tiers or [(1.52, 0), (1.12, 1.30), (0.76, 2.50), (0.44, 3.60), (0.15, 4.55), (0.02, 5.05)]
    ring = _octa(ta, tc_, tiers[0][0])
    for (r0, dz0), (r1, dz1) in zip(tiers, tiers[1:]):
        rr0 = r0 / tiers[0][0]
        _frust(m, "roof_metal", [W2(ta + (p[0] - ta) * rr0, tc_ + (p[1] - tc_) * rr0) for p in ring],
               z_sp + dz0 * spire / 5.05, z_sp + dz1 * spire / 5.05,
               (r1 / r0) if r0 else 0.02, sp)
    z_tip = z_sp + spire
    if spikes:
        for k in (1, 3, 5, 7):
            ak = math.radians(22.5 + 45 * k)
            px, py = ta + 1.74 * math.cos(ak), tc_ + 1.74 * math.sin(ak)
            m.box("roof_metal", P3(px, py, z_sp + .30), (.14, .14, .60), 0, sp)
            _frust(m, "roof_metal", [W2(px + dx * .26, py + dy * .26) for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1))],
                   z_sp + .55, z_sp + 2.35, 0.03, sp, cap=False)
            m.tube("metal_dark", [P3(px, py, z_sp + 2.35), P3(px, py, z_sp + 2.85)], .022, 4, ROOF_D)
    m.tube("metal_dark", [P3(ta, tc_, z_tip - .05), P3(ta, tc_, z_tip + .72)], .032, 5, ROOF_D)
    m.revolve("metal_dark", [(0.001, 0), (0.06, .05), (0.001, .11)], P3(ta, tc_, z_tip + .72), 6, ROOF_D)
    return z_tip + .85


# ---------------------------------------------------------------- digits
_DIG = {"1": [[(.25, .8), (.5, 1), (.5, 0)], [(.2, 0), (.8, 0)]],
        "5": [[(.85, 1), (.15, 1), (.15, .55), (.8, .55), (.8, .12), (.55, 0), (.15, 0)]],
        "9": [[(.15, .55), (.15, 1), (.85, 1), (.85, 0), (.2, 0)], [(.15, .55), (.85, .55)]],
        "6": [[(.8, 1), (.25, .6), (.2, .15), (.45, 0), (.8, 0), (.85, .4), (.2, .4)]],
        "3": [[(.15, 1), (.8, 1), (.5, .55), (.85, .3), (.8, 0), (.15, 0)]],
        "7": [[(.15, 1), (.85, 1), (.4, 0)]],
        "0": [[(.2, .15), (.45, 0), (.8, 0), (.85, .85), (.6, 1), (.25, 1), (.15, .85), (.2, .15)]],
        "2": [[(.15, .8), (.4, 1), (.75, 1), (.85, .6), (.15, 0), (.85, 0)]],
        "8": [[(.2, .5), (.15, .85), (.4, 1), (.75, 1), (.85, .7), (.6, .5), (.2, .5), (.15, .2), (.4, 0), (.75, 0), (.85, .3), (.6, .5)]],
        "4": [[(.65, 0), (.65, 1), (.12, .35), (.9, .35)]]}


def _digits(m, w, u, v, h, s, col):
    for i, ch in enumerate(s):
        g = _DIG.get(ch)
        if not g:
            continue
        u0 = u + i * h * .72
        for line in g:
            for (a0, b0), (a1, b1) in zip(line, line[1:]):
                p0 = (u0 + a0 * h * .62, v + b0 * h)
                p1 = (u0 + a1 * h * .62, v + b1 * h)
                d = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1
                du, dv = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
                pu, pv = -dv * h * .05, du * h * .05
                m.quad("plastic", w.at(p0[0] - pu, p0[1] - pv, .095), w.at(p1[0] - pu, p1[1] - pv, .095),
                       w.at(p1[0] + pu, p1[1] + pv, .095), w.at(p0[0] + pu, p0[1] + pv, .095), col)


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    O, u, w = _frame(b)
    zg, z0, z1 = b.zg, b.z0, b.z1
    G = zg - z0
    wc = P.get("wall_color") or WALL_C
    wd = P.get("wall_color2") or WALL_D
    tc = P.get("trim_color") or TRIM_C
    rc = P.get("roof_color") or ROOF_C
    rr = rng(b["id"])

    def W2(a, c):
        p = O + u * a + w * c
        return (float(p[0]), float(p[1]))

    def P3(a, c, z):
        p = O + u * a + w * c
        return (float(p[0]), float(p[1]), float(z))

    ac = [(float((np.asarray(q[:2], float) - O) @ u), float((np.asarray(q[:2], float) - O) @ w))
          for q in b["ring"]]
    A_E = max(t[0] for t in ac if t[1] < 0.3 or t[1] > max(x[1] for x in ac) - 0.3)
    C_N = max(t[1] for t in ac)
    proj = [t for t in ac if t[0] > A_E + 0.4]
    A_PR = max(t[0] for t in ac)
    C_P0, C_P1 = min(t[1] for t in proj), max(t[1] for t in proj)
    C_EM = (C_P0 + C_P1) / 2
    TOW = [(A_E, 0.0), (A_E, C_N)]
    TH = 1.8

    # ---- LOD 2: massing only
    if lod == 2:
        m.prism("flat", [W2(*t) for t in ac], z0, z1, color=wc, top_mat="flat", top_color=rc)
        for (ta, tc_) in TOW:
            m.prism("flat", [W2(ta - TH, tc_ - TH), W2(ta + TH, tc_ - TH), W2(ta + TH, tc_ + TH),
                             W2(ta - TH, tc_ + TH)], z0, zg + 10.6, color=wc, top=True)
            m.prism("flat", [W2(*p) for p in _octa(ta, tc_, 1.8)], zg + 10.6, zg + 13.45, color=wc, top=True)
            _frust(m, "flat", [W2(*p) for p in _octa(ta, tc_, 1.86)], zg + 13.45, zg + 18.7, 0.02, SPIRE_C, cap=False)
        return

    # ---- walls
    specs = [(0, 0, A_E, 0), (A_E, 0, A_E, C_P0), (A_E, C_P0, A_PR, C_P0),
             (A_PR, C_P0, A_PR, C_P1), (A_PR, C_P1, A_E, C_P1), (A_E, C_P1, A_E, C_N),
             (A_E, C_N, 0, C_N), (0, C_N, 0, 0)]
    names = ["S", "E1", "R1", "PR", "R2", "E2", "N", "W"]
    ws = [Wall(W2(a0, c0), W2(a1, c1), z0, z1) for (a0, c0, a1, c1) in specs]
    GF = dict(w=1.40, h=2.05, v=G + 1.05, ped=False)
    F2 = dict(w=1.50, h=2.45, v=G + 3.85, ped=True)
    F3 = dict(w=1.35, h=2.10, v=G + 6.90, ped=False)
    plans = {"S": [1.78, 5.33, 8.88], "E1": [3.6], "E2": [2.2], "PR": [],
             "W": [1.74, 5.21, 8.69, 12.16, 15.64], "N": [3.3, 6.6, 12.6]}
    wins = []
    for i, nm in enumerate(names):
        for ub in plans.get(nm, []):
            for fl, fs in ((0, GF), (1, F2), (2, F3)):
                wins.append((i, ub, fs, fl))
    ops = {i: [] for i in range(len(ws))}
    for i, ub, fs, fl in wins:
        if names[i] == "N" and abs(ub - (A_E - 4.3)) < 1.9:
            continue                                    # the dormer covers this bay
        ops[i].append(Opening(ub - fs["w"] / 2, fs["v"], fs["w"], fs["h"], .16))
    ops[3] += [Opening(C_EM - C_P0 - 1.0, G, 2.0, 2.80, .18),
               Opening(C_EM - C_P0 - .75, G + 3.85, 1.5, 2.45, .16),
               Opening(C_EM - C_P0 - .68, G + 6.90, 1.36, 2.10, .16)]
    for i, wll in enumerate(ws):
        col = wc if names[i] not in ("R1", "R2") else wd
        m.wall("plaster", wll, ops[i], col)
        if lod == 0:
            if names[i] == "PR":
                du0 = C_EM - C_P0 - 1.0
                m.block("stone", wll, -.02, 0, du0 + .02, G + 1.15, 0, .05, PLINTH)
                m.block("stone", wll, du0 + 2.0, 0, wll.L - du0 - 2.0 + .02, G + 1.15, 0, .05, PLINTH)
            else:
                m.block("stone", wll, -.02, 0, wll.L + .04, G + 1.15, 0, .05, PLINTH)
            for ub in plans.get(names[i], []):
                m.panel("glass", wll, ub - .42, G + .38, .84, .52, .055, "#2c2a27")
                m.block("plaster", wll, ub - .50, G + .32, 1.0, .64, .05, .085, tc)
                m.panel("glass", wll, ub - .42, G + .38, .84, .52, .09, "#2c2a27")
                for k in range(3):
                    m.panel("metal_dark", wll, ub - .40 + k * .30, G + .38, .05, .52, .10, "#23211e")
            m.block("plaster", wll, 0, G + 3.20, wll.L, .18, 0, .07, tc)
            m.block("plaster", wll, 0, G + 9.05, wll.L, .26, 0, .10, tc)
            for (ii, ub, fs, fl) in [t for t in wins if t[0] == i]:
                if names[i] == "N" and abs(ub - (A_E - 4.3)) < 1.9:
                    continue
                _win(m, wll, ub - fs["w"] / 2, fs["v"], fs["w"], fs["h"], rr,
                     ped=fs["ped"], rear=(names[i] == "W"))
        else:
            for (ii, ub, fs, fl) in [t for t in wins if t[0] == i]:
                m.panel("glass", wll, ub - fs["w"] / 2, fs["v"], fs["w"], fs["h"], .02, GLASS_C)

    # ---- entrance risalit
    wPR = ws[3]
    if lod == 0:
        _portal(m, wPR, C_EM - C_P0, G, tc)
        _balcony(m, wPR, C_EM - C_P0, G + 3.30, 2.5, .95, tc)
        _curved_gable(m, P3, w, u, W2(A_PR, C_EM), -1.7, 1.7, z1 - .12, z1 + 1.35, z1 + 2.85,
                      .34, wc, wd, rc, tc, rr)
        m.block("plaster", wPR, C_EM - C_P0 + 1.35, G + 1.55, .46, .34, .05, .09, tc)
        _digits(m, wPR, C_EM - C_P0 + 1.42, G + 1.62, .17, "159", "#3a352c")
    else:
        m.panel("door", wPR, C_EM - C_P0 - 1.0, G + .02, 2.0, 2.78, .03, DOOR_C)
        m.panel("glass", wPR, C_EM - C_P0 - .75, G + 3.85, 1.5, 2.45, .02, GLASS_C)
        m.block("plaster", wPR, C_EM - C_P0 - 1.3, G + 3.14, 2.6, .98, 0, .95, tc)

    # ---- roof
    _hip_roof(m, P3, -1.30, A_PR + .65, -1.30, C_N + 1.30, z1, rc, ROOF_D)

    # ---- towers
    _tower(m, P3, W2, TOW[0], z0, zg, TH, 10.2, 12.90, 4.60, wc, wd, tc, SPIRE_C, rr,
           faces=("E", "S"), spikes=True, tiers=[(1.52, 0), (1.14, 1.15), (0.78, 2.2), (0.46, 3.15), (0.16, 3.95), (0.02, 4.4)])
    _tower(m, P3, W2, TOW[1], z0, zg, TH, 10.6, 13.45, 5.05, wc, wd, tc, SPIRE_C, rr,
           faces=("E", "N"), spikes=True)

    # ---- north dormer, chimneys, pipes
    if lod == 0:
        _curved_gable(m, P3, u, w, W2(4.3, C_N), -1.6, 1.6, z1 - .12, z1 + 1.30, z1 + 2.70,
                      .34, wc, wd, rc, tc, rr)
        for cy in (7.9, 9.6):
            m.box("plaster", P3(7.3, cy, z1 + 4.0), (.62, .5, 1.8), 0, "#7d6350")
            m.box("plaster", P3(7.3, cy, z1 + 4.95), (.82, .7, .14), 0, "#5d4a3a")
        for (pa, pc) in ((.18, .18), (.18, C_N - .18)):
            m.tube("metal_dark", [P3(pa, pc, zg + .3), P3(pa, pc, z1 - .1)], .055, 6, PIPE_C)
    else:
        m.box("plaster", P3(4.3, C_N + .18, z1 + 1.3), (3.2, .45, 2.9), 0, wc)