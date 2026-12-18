"""Къща на Смедовски, Шипка 44 (w451756758, 1903).

From the cityphotos (w451756758_1..5.jpg): a 1903 villa, three storeys under a
dark hipped roof with deep bracketed eaves. Cream plaster over a rusticated
brown-stone plinth. The corner between Шипка and the side street is cut by a
three-storey chamfered oriel bay that runs up into an octagonal attic drum with
a steep dark pyramid cap and a finial. On the side street: a column porch with
a dark wooden loggia balcony above (iron-railed, arched head), flanked by
rough stone ashlar bands; garland (swag) relief panels above the upper windows.
On the Шипка facade: an iron-railed balcony on brackets above the ground floor.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.roofs import pitched_roof

WALL = "#e6ddc8"          # cream plaster
TRIM = "#f2ecdc"          # window surrounds, cornices
STONE = "#7b5c46"         # rusticated plinth, brown stone
STONE_D = "#6a4e3b"
ASHLAR = "#b9a98c"        # rough stone bands
SILL = "#b98d74"          # pinkish stone sills
DARK = "#33302c"          # eaves fascia, brackets
WOOD = "#4a3f36"          # loggia woodwork
IRON = "#2e2c2a"
ROOF = "#4a4038"          # dark hipped roof
CAP = "#3a3632"           # drum cap

GF = 3.10                 # ground storey height
F1 = GF + 0.69            # first floor level (wall-local: + gv handled by caller)
ORIEL_W = 2.35            # how far the corner bay reaches along each wall
ORIEL_D = 1.75            # how far it projects at the chamfer
ENT_U = 10.45             # entrance, from the data (edge 1)
BAYS_E = (1.2, 3.4, 5.6, 7.8)                # edge 1 bays; 11.85-13.15 is the ashlar band, oriel from 13.31
BAYS_N = (3.2, 5.6, 8.0)                     # edge 2 bays (oriel at u < 2.35)
BAYS_S = (1.6, 3.8, 6.0, 8.2)                # edge 0 bays
BALC_N = (2.7, 6.7)                         # iron balcony on the front facade


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def walls(b):
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


# ---------------------------------------------------------------- garland (swag) relief panel
def swag(m, w, uc, v, lod):
    """Subtle cream-on-cream garland relief with curled ends (photo 1)."""
    if lod < 0:
        return
    m.panel("plaster", w, uc - .50, v + .02, 1.00, .30, .03, _tint(TRIM, .96))   # field, barely proud
    if lod == 0:
        g = _tint(TRIM, .90)
        m.panel("plaster", w, uc - .40, v + .22, .80, .06, .05, g)               # garland band
        for k in range(3):                                                       # sagging drops
            m.panel("plaster", w, uc - .26 + k * .18, v + .10, .12, .14, .05, g)
        m.panel("plaster", w, uc - .48, v + .16, .07, .14, .05, g)               # curled ends
        m.panel("plaster", w, uc + .41, v + .16, .07, .14, .05, g)
        m.panel("plaster", w, uc - .05, v + .26, .10, .10, .05, g)               # central boss


# ---------------------------------------------------------------- stone ashlar band
def ashlar(m, w, u0, u1, v0, v1, lod):
    if lod == 0:
        v = v0; k = 0
        while v < v1 - .05:                                                    # stepped rough-stone courses
            h = min(.40, v1 - v)
            i0 = .0 if k % 2 else .16
            i1 = .16 if k % 2 else .0
            m.panel("stone", w, u0 + i0, v, u1 - u0 - i0 - i1, h - .04, .05,
                    ASHLAR if k % 3 else _tint(ASHLAR, .9))
            v += h; k += 1
    else:
        m.panel("stone", w, u0, v0, u1 - u0, v1 - v0, .05, ASHLAR)


# ---------------------------------------------------------------- corner oriel with drum
def oriel(m, R, z0, z1, zg, gv, lod, r, col):
    """Chamfered three-storey bay at corner p2, octagonal drum + steep cap on top."""
    p1, p2, p3 = R[1], R[2], R[3]
    d1 = (p2 - p1) / np.linalg.norm(p2 - p1)          # along edge 1 into the corner
    u2 = (p3 - p2) / np.linalg.norm(p3 - p2)          # along edge 2 out of the corner
    n1 = np.array([d1[1], -d1[0]])                    # outward normal of edge 1
    if np.dot(n1, p2 - (p1 + p2) / 2) < 0:
        n1 = -n1
    n2 = np.array([u2[1], -u2[0]])
    if np.dot(n2, (p2 + p3) / 2 - p2) < 0:
        n2 = -n2
    od = n1 + n2; od = od / np.linalg.norm(od)
    q0 = p2 - d1 * ORIEL_W
    q1 = p2 + u2 * ORIEL_W
    c0 = q0 + od * ORIEL_D
    c1 = q1 + od * ORIEL_D
    poly = _ccw([q0, c0, c1, q1])
    cen = np.mean(poly, axis=0)
    zt = z1 + .15
    mat = "flat" if lod >= 2 else "plaster"
    m.prism(mat, poly, z0, zt, color=col)
    faces = [(q0, c0), (c0, c1), (c1, q1)]
    v1 = zt - z0
    for a, b in faces:                                # openings + trim on the three faces
        ww = Wall(a, b, z0, zt)
        ops = []
        if lod < 2:
            s = ww.L
            n = 2 if s > 2.6 else 1
            ww_ = min(.85, s / n - .5)
            for f, (sv, hh) in enumerate(((gv + .35, 2.30), (gv + GF + .40, 1.95), (gv + 2 * GF + .50, 1.55))):
                for k in range(n):
                    ops.append(Opening(s / n * (k + .5) - ww_ / 2, sv, ww_, hh, depth=.16))
        cut = m.wall(mat, ww, ops, color=col)
        if lod == 0:
            for op in cut:
                window(m, ww, op.u, op.v, op.w, op.h, 0, style="white", r=r, sill=True)
                m.panel("plaster", ww, op.u - .06, op.v - .02, .06, op.h + .02, .03, TRIM)
                m.panel("plaster", ww, op.u + op.w, op.v - .02, .06, op.h + .02, .03, TRIM)
                m.panel("stone", ww, op.u - .10, op.v - .07, op.w + .20, .07, .06, SILL)
            swag(m, ww, ww.L / 2, gv + GF + .40 + 1.95 + .22, lod)
            swag(m, ww, ww.L / 2, gv + 2 * GF + .50 + 1.55 + .22, lod)
        if lod < 2:
            m.block(mat, ww, 0, 0, .14, v1, 0, .10, TRIM)                    # corner pilasters
            m.block(mat, ww, ww.L - .14, 0, .14, v1, 0, .10, TRIM)
            for fz in (gv + GF, gv + 2 * GF):                                # band mouldings
                m.block(mat, ww, 0, fz - .09, ww.L, .20, .0, .07, TRIM)
    # octagonal drum + tall steep dark cap + finial (photo 3: cap ~3 m above drum)
    octa = [(cen[0] + 1.15 * math.cos(math.pi / 4 * k + math.pi / 8),
             cen[1] + 1.15 * math.sin(math.pi / 4 * k + math.pi / 8)) for k in range(8)]
    m.prism(mat, octa, zt, zt + 1.55, color=TRIM)
    if lod < 2:
        for k in range(8):                                                    # tall drum windows
            a, b2 = octa[k], octa[(k + 1) % 8]
            ww = Wall(a, b2, zt, zt + 1.55)
            if ww.L > .5:
                m.panel("glass", ww, ww.L / 2 - .24, .38, .48, .95, .04, _tint(GLASS, .8))
                m.panel("plaster", ww, ww.L / 2 - .30, .32, .60, .06, .05, TRIM)
                m.panel("plaster", ww, ww.L / 2 - .30, 1.33, .60, .06, .05, TRIM)
                m.panel("plaster", ww, ww.L / 2 - .30, .38, .06, .95, .05, TRIM)
                m.panel("plaster", ww, ww.L / 2 + .24, .38, .06, .95, .05, TRIM)
    octa17 = [(cen[0] + 1.70 * math.cos(math.pi / 4 * k + math.pi / 8),
               cen[1] + 1.70 * math.sin(math.pi / 4 * k + math.pi / 8)) for k in range(8)]
    top = [(a, b2, zt + 1.55) for a, b2 in octa17]
    ap = (float(cen[0]), float(cen[1]), zt + 1.55 + 2.85)
    for k in range(8):
        m.tri("roof_metal" if lod < 2 else "flat", [top[k], top[(k + 1) % 8], ap], color=CAP)
    if lod == 0:
        for k in range(8):                                                    # eaves fascia + rafter tails
            a, b2 = octa17[k], octa17[(k + 1) % 8]
            ww = Wall(a, b2, zt + 1.43, zt + 1.55)
            m.block("wood", ww, 0, 0, ww.L, .12, .0, .0, DARK)
            m.block("wood", ww, ww.L / 2 - .06, .0, .12, .12, .0, .10, DARK)
        m.tube("metal_dark", [(cen[0], cen[1], zt + 4.3), (cen[0], cen[1], zt + 5.0)], .03, 5, DARK)
        m.revolve("metal_dark", [(.001, 0), (.07, .04), (.09, .13), (.04, .22), (.001, .26)],
                  (cen[0], cen[1], zt + 4.95), 8, DARK)
    return cen


# ---------------------------------------------------------------- entrance: porch + loggia
def entrance(m, w, uc, gv, lod, r, col):
    gz = ground(w.at(uc, 0, 1.4)[0], w.at(uc, 0, 1.4)[1])
    drop = (w.z0 + gv) - gz
    if lod == 0 and drop > .2:                                                # steps
        nst = max(2, round(drop / .17)); rise = drop / nst
        for k in range(nst):
            zt = w.z0 + gv - rise * (k + 1)
            m.box("concrete", (w.at(uc, 0, 0)[0] + w.n[0] * (.3 + k * .32), w.at(uc, 0, 0)[1] + w.n[1] * (.3 + k * .32), zt - .08),
                  (2.6, .34, .16), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color="#b0aba0", bottom=False)
    m.block("plaster", w, uc - 1.25, gv, .32, 3.30, .0, .20, TRIM)             # portal jambs
    m.block("plaster", w, uc + .93, gv, .32, 3.30, .0, .20, TRIM)
    m.block("plaster", w, uc - 1.45, gv + 3.30, 2.90, .38, .0, .26, TRIM)      # entablature
    m.block("plaster", w, uc - 1.55, gv + 3.68, 3.10, .10, .0, .30, _tint(TRIM, .95))
    if lod == 0:                                                               # porch columns
        for sgn in (-1, 1):
            cu = uc + sgn * 1.35
            p = w.at(cu, 0, 1.05)
            m.box("plaster", (p[0], p[1], w.z0 + gv + .12), (.30, .30, .24), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color=TRIM)
            m.tube("plaster", [(p[0], p[1], w.z0 + gv + .24), (p[0], p[1], w.z0 + gv + 2.95)], .13, 8, TRIM)
            m.box("plaster", (p[0], p[1], w.z0 + gv + 3.03), (.34, .34, .16), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color=TRIM)
        # loggia balcony above the entrance
        m.block("plaster", w, uc - 1.60, gv + F1 - .18, 3.20, .18, .0, 1.30, TRIM)     # slab
        for k in range(3):                                                         # console brackets
            m.block("plaster", w, uc - 1.1 + k * 1.1 - .07, gv + F1 - .42, .14, .24, .95, 1.20, _tint(TRIM, .92))
        m.block("wood", w, uc - 1.50, gv + F1, .12, 2.30, 1.10, 1.26, WOOD)           # loggia posts
        m.block("wood", w, uc + 1.38, gv + F1, .12, 2.30, 1.10, 1.26, WOOD)
        arch = [(-1.38, 1.86), (-.70, 2.14), (0, 2.28), (.70, 2.14), (1.38, 1.86)]   # segmental head
        for k in range(4):
            a0, b0 = arch[k]; a1, b1 = arch[k + 1]
            m.quad("wood", w.at(uc + a0, gv + F1 + b0, 1.08), w.at(uc + a1, gv + F1 + b1, 1.08),
                   w.at(uc + a1, gv + F1 + b1 + .16, 1.08), w.at(uc + a0, gv + F1 + b0 + .16, 1.08), WOOD)
        for sgn in (-1, 1):                                                         # pierced spandrels
            m.panel("wood", w, uc + (sgn * 1.38 if sgn < 0 else .70), gv + F1 + 2.02, .68, .44, 1.08, WOOD)
            for k in range(3):
                m.panel("metal_dark", w, uc + (sgn * 1.26 if sgn < 0 else .80) + (k - 1) * .0 + k * .20 * sgn * sgn, gv + F1 + 2.14, .10, .20, 1.10, DARK)
        m.block("wood", w, uc - 1.50, gv + F1 + 2.46, 3.00, .14, 1.06, 1.26, WOOD)  # head beam
        for k in range(13):                                                         # iron railing, dense
            m.panel("metal_dark", w, uc - 1.42 + k * .235, gv + F1 + .06, .032, .80, 1.16, IRON)
        m.block("wood", w, uc - 1.50, gv + F1 + .86, 3.00, .07, 1.12, 1.28, WOOD)
        m.block("wood", w, uc - 1.50, gv + F1 + .02, 3.00, .06, 1.12, 1.28, WOOD)
        # the loggia itself stays open (photo 2): the wall recess reads as its depth
    else:
        m.panel("glass", w, uc - .95, gv, 1.90, 3.05, .02, GLASS)
    if lod == 0:                                                               # entrance door below
        m.panel("door", w, uc - .95, gv, 1.90, 2.60, -.16, _tint(WOOD, 1.3))
        m.panel("glass", w, uc - .80, gv + 1.70, 1.60, .75, -.14, _tint(GLASS, .85))
        m.panel("wood", w, uc - .03, gv, .06, 2.60, -.14, _tint(WOOD, .8))


# ---------------------------------------------------------------- iron balcony on the front facade
def balcony(m, w, u0, u1, vf, lod):
    m.block("plaster", w, u0, vf - .16, u1 - u0, .16, .0, 1.00, TRIM)            # slab
    if lod < 0:
        return
    for k in range(3):                                                          # console brackets
        m.block("plaster", w, u0 + .5 + k * (u1 - u0 - 1.0) / 2 - .10, vf - .46, .20, .30, .70, 1.00, _tint(TRIM, .92))
    nb = max(3, int((u1 - u0) / .30))
    for k in range(1, nb):                                                      # iron bars
        m.panel("metal_dark", w, u0 + (u1 - u0) * k / nb - .016, vf, .032, .88, .80, IRON)
    m.block("metal_dark", w, u0, vf + .88, u1 - u0, .06, .76, .86, IRON)        # top rail
    m.block("metal_dark", w, u0, vf + .45, u1 - u0, .04, .78, .84, IRON)        # mid rail
    m.block("metal_dark", w, u0, vf + .04, u1 - u0, .05, .76, .84, IRON)
    for k in range(0, nb, 2):                                                   # scroll accents
        m.panel("metal_dark", w, u0 + (u1 - u0) * (k + .5) / nb - .09, vf + .62, .18, .04, .81, IRON)


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    roofc = P.get("roof_color") or ROOF
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0
    R = np.array(b.ring, float)
    F1 = gv + GF
    F2 = F1 + GF
    m.cover(b["id"])

    if lod == 2:                                      # far: flat blocks only
        for e, w in walls(b):
            if w.L < .05:
                continue
            m.wall("flat", w, color=STONE if w.z1 - z0 < gv + 1.2 else col)
        oriel(m, R, z0, z1, zg, gv, 2, r, col)
        pitched_roof(m, b, z1, lod, r, "hipped", 30, .3, _tint(roofc, 1.1))
        return

    cen = None
    for e, w in walls(b):
        L, i = w.L, (e or {}).get("i", -1)
        if L < .4:
            continue
        if e is not None and e["party"] > .5:                    # party wall: solid, no openings
            m.wall("plaster", w, [], color=col)
            m.panel("stone", w, 0, gv - .70, L, .95, .03, STONE)
            m.panel("stone", w, 0, gv + .25, L, .13, .09, "#9a958a")
            m.block("wood", w, 0, z1 - z0 - 1.02, L, .26, .0, .12, DARK)
            m.block("plaster", w, 0, z1 - z0 - .50, L, .30, .0, .32, TRIM)
            continue
        ops, kinds = [], []
        bays = {0: BAYS_S, 1: BAYS_E, 2: BAYS_N}.get(i, ())
        if i == 1:
            for cu in bays:
                if cu > L - ORIEL_W - .4:
                    continue
                if abs(cu - ENT_U) < .6:
                    ops.append(Opening(cu - .95, gv, 1.90, 3.05, depth=.22)); kinds.append("portal")
                    for f, (sv, wh) in enumerate(((F1 + .45, 1.95), (F2 + .55, 1.55))):
                        ops.append(Opening(cu - .67, gv + sv, 1.34, wh, depth=.18)); kinds.append("rect")
                else:
                    ops.append(Opening(cu - .70, gv + .70, 1.40, 2.00, depth=.18)); kinds.append("rect")
                    for f, (sv, wh) in enumerate(((F1 + .45, 1.95), (F2 + .55, 1.55))):
                        ops.append(Opening(cu - .67, gv + sv, 1.34, wh, depth=.18)); kinds.append("rect")
            ops.append(Opening(ENT_U - .95, gv, 1.90, 3.05, depth=.22)); kinds.append("portal")
            ops.append(Opening(ENT_U - 1.20, gv + F1, 2.40, 2.35, depth=.35)); kinds.append("loggia")
        elif i == 2:
            for cu in bays:
                ops.append(Opening(cu - .70, gv + .70, 1.40, 2.00, depth=.18)); kinds.append("rect")
                door = BALC_N[0] - .3 < cu < BALC_N[1] + .3
                if door:
                    ops.append(Opening(cu - .75, gv + F1, 1.50, 2.30, depth=.18)); kinds.append("fdoor")
                else:
                    ops.append(Opening(cu - .67, gv + F1 + .45, 1.34, 1.95, depth=.18)); kinds.append("rect")
                ops.append(Opening(cu - .67, gv + F2 + .55, 1.34, 1.55, depth=.18)); kinds.append("rect")
        else:  # edge 0
            for cu in bays:
                ops.append(Opening(cu - .70, gv + .70, 1.40, 2.00, depth=.18)); kinds.append("rect")
                ops.append(Opening(cu - .67, gv + F1 + .45, 1.34, 1.95, depth=.18)); kinds.append("rect")
                ops.append(Opening(cu - .67, gv + F2 + .55, 1.34, 1.55, depth=.18)); kinds.append("rect")
        cut = m.wall("plaster", w, ops, color=col)
        m.panel("stone", w, 0, gv - .70, L, .95, .03, STONE)                    # rusticated plinth
        if lod == 0:                                                            # block courses on the plinth
            v = gv - .66; k = 0
            while v < gv + .18:
                m.panel("stone", w, .06 + (k % 2) * .30, v, L - .12 - (k % 2) * .30, .30, .06,
                        STONE if k % 2 else _tint(STONE, .88))
                v += .34; k += 1
        m.panel("stone", w, 0, gv + .25, L, .13, .09, "#9a958a")                # plinth cap
        if lod == 0:
            for op, kd in zip(cut, kinds):
                u, v, wd, h = op.u, op.v, op.w, op.h
                if kd == "portal":
                    entrance(m, w, u + wd / 2, gv, lod, r, col)
                elif kd == "loggia":
                    pass                                                        # open recess, reads dark under the loggia
                elif kd == "fdoor":
                    window(m, w, u, v, wd, h, 0, style="white", r=r, sill=False, depth=.1)
                else:
                    window(m, w, u, v, wd, h, 0, style="white", r=r, sill=True)
                    t = .08
                    m.panel("plaster", w, u - t, v + h, wd + 2 * t, t, .03, TRIM)
                    m.panel("plaster", w, u - t, v - .02, t, h + .02, .03, TRIM)
                    m.panel("plaster", w, u + wd, v - .02, t, h + .02, .03, TRIM)
                    m.panel("stone", w, u - .12, v - .08, wd + .24, .08, .06, SILL)
                    m.block("stone", w, u + wd / 2 - .15, v - .24, .30, .16, .0, .07, SILL)   # sill corbel
                    if v > gv + F1 - .01 and h < 2.0:                           # swag above upper windows
                        swag(m, w, u + wd / 2, v + h + .22, lod)
            if i == 1:                                                          # ashlar bands flanking the porch
                ashlar(m, w, 8.55, 9.85, gv + .38, z1 - z0 - .8, lod)
                ashlar(m, w, 11.85, 13.15, gv + .38, z1 - z0 - .8, lod)
        elif lod == 1:
            for op in cut:
                m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        # deep eaves: brackets, dark fascia, cream cornice
        m.block("wood", w, 0, z1 - z0 - 1.02, L, .26, .0, .12, DARK)
        m.block("wood", w, 0, z1 - z0 - .76, L, .26, .0, .18, DARK)
        m.block("plaster", w, 0, z1 - z0 - .50, L, .30, .0, .32, TRIM)
        if lod == 0:
            u = .4
            while u < L - .3:                                                   # eaves brackets
                m.block("wood", w, u - .10, z1 - z0 - 1.30, .20, .28, .0, .14, DARK)
                u += .95
        if i == 2 and lod == 0:
            balcony(m, w, BALC_N[0], BALC_N[1], gv + F1, lod)

    cen = oriel(m, R, z0, z1, zg, gv, lod, r, col)
    pitched_roof(m, b, z1, lod, r, "hipped", 30, .35, roofc, chimneys=1)