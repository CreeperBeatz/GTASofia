"""Свети Йоан XXIII (St John XXIII), Roman Catholic church of the Eucharist
monastery, Gorna banya / Krasno Selo, Sofia (amenity=place_of_worship).

A late-20th-century cruciform church, recognisable by:
  - white sun-faded plaster with steep red-tile gable roofs: long E-W band,
    N entrance arm, S altar arm, low side annexes (the mapped outline is a
    cross with small annexes);
  - crossing carries a white drum with arched windows under a dark grey-green
    ribbed dome with a small cross;
  - entrance facade: brown double door, round oculus above it, one tall arched
    bay with paired narrow windows below, slim white pilasters, brown frames;
  - slender white bell tower west of the church: plain shaft, arched belfry,
    cornice, dark dome cap (not mapped; kept inside the landmark overhang);
  - photos: cityphotos/w167323586_1.jpg, _2.jpg (taken from the N, Vitosha behind).

Params: wall_color, roof_color, accent."""
import math
import numpy as np
from ks import Wall, Opening
from parts.windows import window

# ------------------------------------------------------------------ colours (muted, from photos)
WHT = "#e9e4d7"          # sun-faded white plaster
TRIM = "#f2efe6"         # white trim: pilasters, surrounds, cornices
ROOF = "#a2563c"         # red clay tiles
RIDGE = "#8f4a34"        # ridge tiles, a shade darker
DOME = "#4b554f"         # dark grey-green metal dome
RIB = "#3e4843"          # dome ribs
WOOD = "#5d4630"         # entrance doors
WOOD2 = "#4a3626"
GLASS = "#2e3a42"        # dark window glass
FRAME = "#4c3b2b"        # brown window frames
STONE = "#a9a49a"        # platform / steps
METAL = "#5c5f63"        # gutters, downpipes

# ------------------------------------------------------------------ frame: outline rotated ~4.2 deg
ORG = np.array([-2938.4, -193.5])          # local (u, v) = (east, north) around ORG

# ------------------------------------------------------------------ roof volumes (local rect, eave above zg)
# name, u0, u1, v0, v1, eave, pitch, overhang, ridge axis ('u' = ridge east-west)
VOLS = [
    ("band",  -16.51, 16.47, -5.10, 5.17, 10.4, 30, .45, "u"),
    ("narm",   -3.37,  6.02,  5.17, 11.79, 9.6, 30, .40, "u"),
    ("sarm",   -3.36,  6.03, -11.98, -5.10, 8.8, 30, .40, "u"),
    ("eannx",   6.02, 12.14,  5.16, 8.54, 3.5, 30, .35, "u"),
    ("nwvol", -14.75, -7.93,  5.16, 7.44, 5.6, 35, .35, "u"),
    ("snotc",   6.01, 12.15, -8.63, -5.10, 6.0, 30, .35, "v"),
    ("snotw", -14.74,  -7.93, -7.28, -5.10, 6.0, 30, .35, "u"),
]
# crossing drum + dome
DC = (1.32, 0.0)
DRUM_R = 2.75
DRUM_Z0, DRUM_Z1 = 12.3, 15.4
DOME_Z0, DOME_H = 15.7, 3.5
# bell tower west of the church (not mapped)
TC = (-19.3, -0.5)
TWR_H = 1.7             # half width of the square shaft
SH_T, BEL_T = 13.0, 16.6          # shaft top / belfry top above zg

# entrance facade (ring edge 1, local u measured from the EAST end westwards)
DOOR_U = 1.7
ARCH_U = 5.8
PAIRED = (5.35, 6.25)


# the outline is rotated ~4.2 deg: east/north unit vectors of the building frame,
# verified against the ring projections (band walls run along e, end walls along n)
_E = np.array([0.99735, 0.0727])
_N = np.array([-0.0727, 0.99735])


def _mk(b):
    e, n = _E, _N

    def L2(u, v):
        p = ORG + e * u + n * v
        return (float(p[0]), float(p[1]))

    def L(u, v, z):
        p = L2(u, v)
        return (p[0], p[1], z)
    return L2, L


def _q(m, mat, pts, color, nout):
    """Quad with the winding corrected so the normal agrees with nout (outwards).
    Reverse the whole ring (never swap two vertices: that makes a bowtie)."""
    p = [np.asarray(t, float) for t in pts]
    if float(np.dot(np.cross(p[1] - p[0], p[2] - p[0]), np.asarray(nout, float))) < 0:
        p = [p[0], p[3], p[2], p[1]]
    m.quad(mat, *p, color)


def _t3(m, mat, pts, color, nout):
    p = [np.asarray(t, float) for t in pts]
    if float(np.dot(np.cross(p[1] - p[0], p[2] - p[0]), np.asarray(nout, float))) < 0:
        p[1], p[2] = p[2], p[1]
    m.tri(mat, p, None, color)


def _gable(m, L, u0, u1, v0, v1, ze, pitch, ov, roofc, axis):
    """Gable roof over a local rectangle. ze = eave at the wall line, ridge along axis."""
    t = math.tan(math.radians(pitch))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    a0, a1 = (u0 - ov, u1 + ov) if axis == "u" else (v0 - ov, v1 + ov)
    b0, b1 = (v0, v1) if axis == "u" else (u0, u1)
    BC = (b0 + b1) / 2
    zr = ze + t * (b1 - b0) / 2
    zeo = ze - t * ov
    M = (lambda a, bb: L(a, bb, 0)) if axis == "u" else (lambda a, bb: L(bb, a, 0))

    def P3(a, bb, z):
        x, y, _ = M(a, bb)
        return (x, y, z)
    nup = (0, 0, 1)
    nb = (0, cp, sp) if axis == "u" else (cp, 0, sp)
    na = (sp, 0, cp) if axis == "u" else (0, sp, cp)   # slope normal tilted along +-a
    # two slopes
    _q(m, "roof_tile", [P3(a0, b1 + ov, zeo), P3(a1, b1 + ov, zeo), P3(a1, BC, zr), P3(a0, BC, zr)], roofc, nb)
    _q(m, "roof_tile", [P3(a1, b0 - ov, zeo), P3(a0, b0 - ov, zeo), P3(a0, BC, zr), P3(a1, BC, zr)], roofc, (-nb[0], -nb[1], nb[2]))
    # gable-end triangles (plaster), flush with the wall line; barge boards below cap the roof rake
    wa0, wa1 = (u0, u1) if axis == "u" else (v0, v1)
    _t3(m, "plaster", [P3(wa0, b0, ze), P3(wa0, b1, ze), P3(wa0, BC, zr)], WHT, (-na[0], -na[1], na[2]))
    _t3(m, "plaster", [P3(wa1, b1, ze), P3(wa1, b0, ze), P3(wa1, BC, zr)], WHT, na)
    for ae, sgn in ((a0, -1), (a1, 1)):
        nn = (sgn * na[0], sgn * na[1], sgn * na[2]) if sgn < 0 else na
        # rake boards along both roof edges of the gable end, slightly out of plane
        for bb0, bb1 in ((b0, BC), (b1, BC)):
            _q(m, "plaster", [P3(ae + sgn * .06, bb0, ze - .02), P3(ae + sgn * .06, bb1, zr + .02),
                              P3(ae + sgn * .06, bb1, zr + .20), P3(ae + sgn * .06, bb0, ze + .16)], TRIM, nn)
    # eave fascias (gutter strip)
    for bb, sgn in ((b1 + ov, 1), (b0 - ov, -1)):
        nrm = nb if sgn > 0 else (-nb[0], -nb[1], nb[2])
        _q(m, "metal_dark", [P3(a0, bb, zeo), P3(a1, bb, zeo), P3(a1, bb, zeo + .26), P3(a0, bb, zeo + .26)], METAL, nrm)
    # ridge cover
    _q(m, "roof_tile", [P3(a0, BC - .16, zr + .02), P3(a1, BC - .16, zr + .02),
                        P3(a1, BC + .16, zr + .14), P3(a0, BC + .16, zr + .14)], RIDGE, nup)
    return zr


def _arch_ops(uc, v0, wd, hrect, rh, depth=.25):
    """Rectangular opening + stepped semicircular head (approximates an arch)."""
    ops = [Opening(uc - wd / 2, v0, wd, hrect, depth)]
    n = 5
    for k in range(n):
        yb = rh * k / n
        hw = math.sqrt(max(rh * rh - yb * yb, .02))
        ops.append(Opening(uc - hw, v0 + hrect + yb, 2 * hw, rh / n + .01, depth))
    return ops


# ------------------------------------------------------------------ facade openings (per ring edge)
# kind: win = rectangular window, arch = arched bay, door, oculus.  u = along the
# wall p->q, v = height above z0.  Walls shorter than 1.2 m get nothing.
def _openings(zg, z0):
    gv = zg - z0
    O = {}
    O[1] = [("door", DOOR_U - .65, gv + .02, 1.3, 2.42),
            ("oculus", DOOR_U + .05, gv + 4.35, .9, .9),
            ("arch", ARCH_U, gv + 5.9, .95, 1.6, .48),
            ("win", PAIRED[0] - .42, gv + 2.7, .42, 1.7),
            ("win", PAIRED[1] - .21, gv + 2.7, .42, 1.7)]
    O[3] = [("win", 1.7, gv + 6.6, .5, 1.9), ("win", 3.0, gv + 6.6, .5, 1.9)]
    O[5] = [("win", 1.6, gv + 2.6, .5, 1.6), ("win", 4.4, gv + 2.6, .5, 1.6)]
    O[21] = [("arch", 2.2, gv + 6.2, .8, 1.5, .4), ("win", 1.6, gv + 2.6, .5, 1.7), ("win", 2.7, gv + 2.6, .5, 1.7)]
    O[23] = [("win", 1.7, gv + 1.1, .5, 1.5), ("win", 3.9, gv + 1.1, .5, 1.5)]
    O[20] = [("win", 3.4, gv + 6.4, .5, 1.8), ("win", 6.4, gv + 6.4, .5, 1.8)]
    O[15] = [("win", 3.2, gv + 4.6, .6, 2.0), ("win", 5.6, gv + 4.6, .6, 2.0)]
    O[11] = [("win", 2.6, gv + 2.6, .5, 1.5)]
    O[17] = [("win", 2.2, gv + 2.6, .5, 1.5), ("win", 4.0, gv + 2.6, .5, 1.5)]
    O[2] = [("win", 2.2, gv + 5.6, .5, 1.8), ("win", 4.4, gv + 5.6, .5, 1.8)]
    O[8] = [("win", 3.8, gv + 6.4, .5, 1.8), ("win", 6.4, gv + 6.4, .5, 1.8), ("win", 5.1, gv + 2.6, .5, 1.7)]
    O[13] = [("win", 1.6, gv + 2.6, .5, 1.7), ("win", 3.0, gv + 2.6, .5, 1.7)]
    O[16] = [("win", 1.7, gv + 4.6, .5, 1.8)]
    O[18] = [("win", 1.7, gv + 2.6, .5, 1.5)]
    O[19] = [("win", 1.6, gv + 2.6, .5, 1.7), ("win", 2.8, gv + 2.6, .5, 1.7)]
    O[22] = [("win", 1.6, gv + 1.1, .5, 1.4)]
    return O


# infill walls: the ring leaves the band wall open where annexes attach (attic gaps)
# and once as an envelope hole on the S side between the two S annexes
INFILL = [
    # N line v=5.17, ring order (westwards): band wall behind the annexes
    ((-7.94, 5.17), (-14.74, 5.17), 10.4),    # behind nwvol
    ((6.01, 5.17), (-3.37, 5.17), 10.4),      # behind narm
    ((12.15, 5.16), (6.02, 5.17), 10.4),      # behind eannx
    # S line v=-5.10, ring order (eastwards)
    ((-14.74, -5.10), (-7.93, -5.10), 10.4),  # behind the SW annex
    ((-3.37, -5.10), (12.15, -5.10), 10.4),   # behind sarm + snotc
]


def _fill(m, w, o, lod, r, trim):
    kind = o[0]
    if kind == "oculus":
        _, uc, v, wd, h = o
        g = .02
        c = (uc, v + h / 2)
        pts = [w.at(c[0] + h / 2 * math.cos(a), c[1] + h / 2 * math.sin(a), g) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
        ctr = w.at(c[0], c[1], g)
        for p, q in zip(pts, pts[1:]):
            m.tri("glass", [ctr, p, q], color="#232b31")
        ring = [w.at(c[0] + (h / 2 + .07) * math.cos(a), c[1] + (h / 2 + .07) * math.sin(a), g + .02) for a in np.linspace(0, 2 * math.pi, 11)]
        m.tube("plaster", ring, .06, 6, trim)
        return
    if kind == "door":
        _, u, v, wd, h = o
        m.panel("door", w, u, v, wd, h, -.06, WOOD)
        m.block("door", w, u - .10, v, .10, h + .10, -.04, .05, color=WOOD2)
        m.block("door", w, u + wd, v, .10, h + .10, -.04, .05, color=WOOD2)
        m.block("door", w, u - .10, v + h, wd + .20, .10, -.04, .05, color=WOOD2)
        m.block("door", w, u + wd / 2 - .02, v, .04, h, -.03, .0, color=WOOD2)
        if lod == 0:
            m.panel("glass", w, u + .12, v + h - .8, wd - .24, .6, -.05, GLASS)
        return
    if kind == "arch":
        _, uc, v, wd, hr, rh = o
        u = uc - wd / 2
        if lod == 0:
            m.panel("glass", w, u + .04, v + .04, wd - .08, hr + rh - .08, -.08, GLASS)
            m.block("wood", w, u + wd / 2 - .035, v + .04, .07, hr + rh - .1, -.05, .0, color=FRAME)
            m.block("wood", w, u + .02, v + .02, .07, hr + .3, -.03, .04, color=FRAME)
            m.block("wood", w, u + wd - .09, v + .02, .07, hr + .3, -.03, .04, color=FRAME)
            m.block("wood", w, u + .02, v + hr + .22, wd - .04, .07, -.03, .04, color=FRAME)
        else:
            m.panel("glass", w, u, v, wd, hr + rh, .02, GLASS)
        return
    # rectangular window
    _, u, v, wd, h = o
    if lod == 0:
        window(m, w, u, v, wd, h, 0, "brown", r=r, sill=False)
    else:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)


def build(b, m, lod, r, P):
    L2, L = _mk(b)
    zg, z0 = b.zg, b.z0
    wallc = P.get("wall_color", WHT)
    roofc = P.get("roof_color", ROOF)
    trim = P.get("accent", TRIM)
    R = np.asarray(b.ring, float)
    OPS = _openings(zg, z0)

    # ================================================= far: flat massing only
    if lod >= 2:
        for nm, u0, u1, v0, v1, eh, pitch, ov, axis in VOLS:
            m.prism("flat", [L2(u0, v0), L2(u1, v0), L2(u1, v1), L2(u0, v1)], z0, zg + eh, color=wallc)
            t = math.tan(math.radians(pitch))
            zr = zg + eh + t * ((v1 - v0) if axis == "u" else (u1 - u0)) / 2
            up = (0, 0, 1)
            if axis == "u":
                _q(m, "flat", [L(u0, v1, zg + eh), L(u1, v1, zg + eh),
                               L(u1, (v0 + v1) / 2, zr), L(u0, (v0 + v1) / 2, zr)], roofc, up)
                _q(m, "flat", [L(u1, v0, zg + eh), L(u0, v0, zg + eh),
                               L(u0, (v0 + v1) / 2, zr), L(u1, (v0 + v1) / 2, zr)], roofc, up)
            else:
                _q(m, "flat", [L(u1, v0, zg + eh), L(u1, v1, zg + eh),
                               L((u0 + u1) / 2, v1, zr), L((u0 + u1) / 2, v0, zr)], roofc, up)
                _q(m, "flat", [L(u0, v1, zg + eh), L(u0, v0, zg + eh),
                               L((u0 + u1) / 2, v0, zr), L((u0 + u1) / 2, v1, zr)], roofc, up)
        m.prism("flat", [L2(TC[0] - TWR_H, TC[1] - TWR_H), L2(TC[0] + TWR_H, TC[1] - TWR_H),
                         L2(TC[0] + TWR_H, TC[1] + TWR_H), L2(TC[0] - TWR_H, TC[1] + TWR_H)],
                z0, zg + BEL_T, color=wallc)
        cd = L2(*DC)
        m.revolve("flat", [(DRUM_R, 0), (DRUM_R, DRUM_Z1 - DRUM_Z0)], (cd[0], cd[1], zg + DRUM_Z0), sides=8, color=wallc)
        m.revolve("flat", [(DRUM_R * .99, 0), (DRUM_R * .955, .95), (DRUM_R * .88, 1.5), (DRUM_R * .76, 2.0),
                           (DRUM_R * .58, 2.5), (DRUM_R * .36, 2.95), (DRUM_R * .16, 3.25), (0.0, DOME_H)],
                  (cd[0], cd[1], zg + DOME_Z0), sides=8, color=DOME)
        m.revolve("flat", [(1.9, 0), (1.5, .8), (.8, 1.4), (0.0, 1.7)], (L2(*TC)[0], L2(*TC)[1], zg + BEL_T + .35), sides=8, color=DOME)
        return

    # ================================================= walls: the mapped ring, eave per edge
    EAVE = {0: 9.6, 1: 9.6, 2: 9.6, 3: 10.4, 4: 5.6, 5: 5.6, 6: 5.6, 7: 10.4, 8: 10.4, 9: 10.4,
            10: 6.0, 11: 6.0, 12: 6.0, 13: 10.4, 14: 8.8, 15: 8.8, 16: 8.8, 17: 6.0, 18: 6.0,
            19: 10.4, 20: 10.4, 21: 10.4, 22: 3.5, 23: 3.5}
    walls = []
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, zg + EAVE[i])
        ops = []
        if lod == 0:
            for o in OPS.get(i, []):
                if o[0] == "win":
                    ops.append(Opening(o[1], o[2], o[3], o[4], .16))
                elif o[0] == "arch":
                    ops += _arch_ops(o[1], o[2], o[3], o[4], o[5])
                elif o[0] == "door":
                    ops.append(Opening(o[1], o[2], o[3], o[4], .2))
        cut = m.wall("plaster", w, ops, color=wallc)
        walls.append(w)
        if lod == 0:
            for o in OPS.get(i, []):
                _fill(m, w, o, lod, r, trim)
        elif lod == 1:
            for o in OPS.get(i, []):
                _fill(m, w, o, lod, r, trim)

    # infill: band wall segments the ring leaves open where annexes attach
    for p0, q0, top in INFILL:
        m.wall("plaster", Wall(L2(*p0), L2(*q0), z0, zg + top), color=wallc)

    # ================================================= roofs
    for nm, u0, u1, v0, v1, eh, pitch, ov, axis in VOLS:
        _gable(m, L, u0, u1, v0, v1, zg + eh, pitch, ov, roofc, axis)

    # ================================================= entrance extras: pilasters, platform, pipes
    w1 = walls[1]
    vd = zg - z0
    for uc in (-.15, 3.6, 7.0, 9.2):
        if uc < w1.L:
            m.block("plaster", w1, uc - .09, vd, .18, 9.6, .0, .06, color=trim)
    # platform + step in front of the door (world-aligned boxes, rot = facade angle)
    du = DOOR_U
    d = np.array([w1.d[0], w1.d[1]])
    p = w1.p
    rot = math.degrees(w1.angle)
    cx, cy = p[0] + d[0] * du, p[1] + d[1] * du
    m.box("stone", (cx, cy, zg - .35), (3.2, 1.5, .8), rot, STONE)
    m.box("stone", (cx, cy + .9, zg - .55), (3.6, 1.0, .6), rot, STONE)
    # downpipes at the facade corners
    for uc in (.12, w1.L - .12):
        m.tube("metal_dark", [w1.at(uc, 0, .1), w1.at(uc, vd + 9.3, .1)], .05, 6, METAL)

    # ================================================= drum + dome
    cd = L2(*DC)
    sides = 16
    rr = [(cd[0] + DRUM_R * math.cos(2 * math.pi * k / sides), cd[1] + DRUM_R * math.sin(2 * math.pi * k / sides))
          for k in range(sides)]
    det = lod == 0
    for k in range(sides):
        w = Wall(rr[k], rr[(k + 1) % sides], zg + DRUM_Z0, zg + DRUM_Z1)
        ops = []
        if det and k % 2 == 0:
            ops = _arch_ops(w.L / 2, .55, .95, .95, .48, .16)
        m.wall("plaster", w, ops, color=wallc)
        if ops:
            for o in ops:
                m.panel("glass", w, o.u + .03, o.v + .03, o.w - .06, o.h - .06, -.06, GLASS)
        elif k % 2 == 0:
            m.panel("glass", w, w.L / 2 - .45, .7, .9, 1.6, .02, GLASS)
    m.revolve("plaster", [(DRUM_R, 0), (DRUM_R + .26, .08), (DRUM_R + .26, .3), (DRUM_R, .38)],
              (cd[0], cd[1], zg + DRUM_Z1), sides=sides, color=trim)
    # round hemisphere profile (photo: smooth dark dome, barely a point)
    R, H = DRUM_R, DOME_H
    prof = [(R * .99, 0), (R * .985, .45), (R * .955, .95), (R * .88, 1.5), (R * .76, 2.0),
            (R * .58, 2.5), (R * .36, 2.95), (R * .16, 3.25), (R * .07, H - .05), (R * .06, H + .1)]
    m.revolve("roof_metal", prof, (cd[0], cd[1], zg + DOME_Z0), sides=24, color=DOME)
    if det:
        for k in range(12):
            a = 2 * math.pi * k / 12
            pts = [(cd[0] + (pr * 1.015) * math.cos(a), cd[1] + (pr * 1.015) * math.sin(a), zg + DOME_Z0 + h)
                   for pr, h in prof[:8]]
            m.tube("roof_metal", pts, .03, 4, RIB)
    # small cross, low and slim (photo)
    m.revolve("metal_dark", [(0, 0), (.09, .04), (.05, .16), (.09, .3), (.05, .42), (.07, .5)],
              (cd[0], cd[1], zg + DOME_Z0 + H - .02), sides=8, color="#3a423c")
    m.box("metal_dark", (cd[0], cd[1], zg + DOME_Z0 + H + .62), (.04, .04, .42), 0, "#3a423c")
    m.box("metal_dark", (cd[0], cd[1], zg + DOME_Z0 + H + .72), (.3, .04, .04), 0, "#3a423c")

    # ================================================= bell tower (west, not mapped)
    tw = [L2(TC[0] - TWR_H, TC[1] - TWR_H), L2(TC[0] + TWR_H, TC[1] - TWR_H),
          L2(TC[0] + TWR_H, TC[1] + TWR_H), L2(TC[0] - TWR_H, TC[1] + TWR_H)]
    m.prism("plaster", tw, z0, zg + SH_T, color=wallc)
    m.prism("plaster", [L2(TC[0] - TWR_H - .12, TC[1] - TWR_H - .12), L2(TC[0] + TWR_H + .12, TC[1] - TWR_H - .12),
                        L2(TC[0] + TWR_H + .12, TC[1] + TWR_H + .12), L2(TC[0] - TWR_H + .12, TC[1] + TWR_H + .12)],
            zg + SH_T, zg + SH_T + .4, color=trim)
    for i in range(4):
        a, bb = tw[i], tw[(i + 1) % 4]
        w = Wall(a, bb, zg + SH_T + .4, zg + BEL_T)
        Lw = w.L
        if det:
            ops = _arch_ops(Lw * .3, .55, Lw * .32, 1.9, .6, .22) + _arch_ops(Lw * .7, .55, Lw * .32, 1.9, .6, .22)
            m.wall("plaster", w, ops, color=wallc)
            for o in ops[:1] + ops[6:7]:
                m.panel("glass", w, o.u + .02, o.v + .02, o.w - .04, o.h - .04, -.05, GLASS)
        else:
            m.wall("plaster", w, color=wallc)
            for uc in (Lw * .3, Lw * .7):
                m.panel("glass", w, uc - .5, .6, 1.0, 2.6, .02, GLASS)
    m.prism("plaster", [L2(TC[0] - TWR_H - .18, TC[1] - TWR_H - .18), L2(TC[0] + TWR_H + .18, TC[1] - TWR_H - .18),
                        L2(TC[0] + TWR_H + .18, TC[1] + TWR_H + .18), L2(TC[0] - TWR_H + .18, TC[1] + TWR_H + .18)],
            zg + BEL_T, zg + BEL_T + .35, color=trim)
    c = L2(*TC)
    m.revolve("roof_metal", [(1.95, 0), (1.85, .3), (1.5, .75), (1.0, 1.15), (.5, 1.45), (.14, 1.6)],
              (c[0], c[1], zg + BEL_T + .35), sides=14, color=DOME)
    m.tube("metal_dark", [(c[0], c[1], zg + BEL_T + 1.9), (c[0], c[1], zg + BEL_T + 2.5)], .03, 5, METAL)