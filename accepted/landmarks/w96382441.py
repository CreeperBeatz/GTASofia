"""Св. Иван Рилски (крайнучелище, соф. район Красно село).

A small neo-Byzantine parish church (1930s): cream plaster with red-brown
striped pilasters and archivolts, a west bell tower with two tiers of paired
arched windows over an open belfry, an octagonal drum with a grey lead dome
and a cross, a crossing dome over the nave, a half-domed apse to the east,
grey gabled roofs on the nave and red-tile hipped roofs on the low side
annexes. The OSM ring already contains the two annex strips; the nave,
tower and apse are modelled as separate masses inside it, the terrace paves
the whole ring.

Visible parts (metres, from the OSM ring and the photo):
  - nave x 3981..4000, y -160.7..-148.2, eaves zg+8.9, ridge zg+12.6;
  - tower 5.6 m square set back 2.6 m behind the west gable, belfry to zg+18.4,
    dome to ~zg+25.4, cross to zg+26.6; crossing dome apex zg+15.6; apse r 6.3;
  - cream plaster #eadfc4, stripes #a2573d, lead domes #8b9498, tile #9c4f38.

Params: wall_color, accent (stripes), roof_color (domes / nave roof).
"""
import math
import numpy as np
from ks import Wall, Opening, ground

CREAM = "#eadfc4"     # sun-faded cream plaster
CREAM2 = "#dbcdaa"    # shaded ivory: pilaster bands that must read as a column
STRIPE = "#a2573d"    # red-brown stripes
LEAD = "#8b9498"      # grey lead domes and nave roof
TILE = "#9c4f38"      # red annex roofs
TRIM = "#f0e9d6"      # white surrounds
GLASS = "#3c4148"
DARK = "#2e2a26"      # doors, open belfry
METALX = "#4a4438"    # crosses
PAVE = "#c6bfae"

ZX0, ZX1 = 3981.0, 4000.0          # nave
ZY0, ZY1 = -160.7, -148.2
TY0, TY1 = -157.25, -151.65        # tower footprint (5.6 sq, centred y -154.45)
TX0, TX1 = 3983.5, 3989.1   # tower set back 2.6 m behind the west gable (photo)
AX, AY, AR = 3999.8, -154.45, 6.3  # apse
DX, DY = 3991.5, -154.45           # crossing dome


def _ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _pilaster(m, w, u, v0, v1, wd, nb, cream, stripe):
    """Striped pilaster: stacked alternating blocks standing .12 off the wall.
    The pale bands are a shade darker than the wall plaster, otherwise they
    disappear against it and the red bands read as floating patches."""
    h = (v1 - v0) / nb
    for k in range(nb):
        m.block("plaster", w, u, v0 + k * h, wd, h + .005, 0, .12,
                stripe if k % 2 == 0 else CREAM2)


def _arc_stripe(m, w, uc, vs, r0, r1, nb, cream, stripe, n=.03, a0=0.0, flip=False):
    """Flat alternating-stripe voussoir band on the wall over a semicircle."""
    for k in range(nb):
        t0, t1 = a0 + math.pi * k / nb, a0 + math.pi * (k + 1) / nb
        col = stripe if (k + flip) % 2 == 0 else cream
        q = _ccw([(uc + r0 * math.cos(t0), vs + r0 * math.sin(t0)),
                  (uc + r0 * math.cos(t1), vs + r0 * math.sin(t1)),
                  (uc + r1 * math.cos(t1), vs + r1 * math.sin(t1)),
                  (uc + r1 * math.cos(t0), vs + r1 * math.sin(t0))])
        m.quad("plaster", w.at(q[0][0], q[0][1], n), w.at(q[1][0], q[1][1], n),
               w.at(q[2][0], q[2][1], n), w.at(q[3][0], q[3][1], n), col)


def _fan(m, mat, w, uc, vs, r, n, color, nb=8):
    c = w.at(uc, vs, n)
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        m.tri(mat, np.array([c, w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), n),
                             w.at(uc + r * math.cos(a1), vs + r * math.sin(a1), n)]), None, color)


def _arch_ops(uc, v0, vs, rw, depth=.16):
    op = [Opening(uc - rw, v0, 2 * rw, vs - v0, depth=depth)]
    for k in range(4):
        a0, a1 = math.pi * k / 4, math.pi * (k + 1) / 4
        hw = rw * math.cos(a0)
        op.append(Opening(uc - hw, vs + rw * math.sin(a0), 2 * hw,
                          rw * (math.sin(a1) - math.sin(a0)) + .02, depth=depth))
    return op


def _frieze(m, w, v0, step, cream, stripe, r=.34):
    """Row of small blind arches (arkadica) under the eaves."""
    nb = max(1, int(w.L / step))
    for j in range(nb):
        uc = (j + .5) * w.L / nb
        _fan(m, "plaster", w, uc, v0 + .5, r, .03, TRIM, 5)
        m.quad("plaster", w.at(uc - r - .12, v0, .03), w.at(uc - r, v0, .03),
               w.at(uc - r, v0 + .5, .03), w.at(uc - r - .12, v0 + .5, .03), stripe)
        m.quad("plaster", w.at(uc + r, v0, .03), w.at(uc + r + .12, v0, .03),
               w.at(uc + r + .12, v0 + .5, .03), w.at(uc + r, v0 + .5, .03), stripe)


def _halfdome(m, cx, cy, zb, r, dh, cream_a, lead, sides=8, a_start=-math.pi / 2):
    """Half dome facing +x (apse): revolve-like quads over angles -90..90."""
    prof = [(r, 0.0), (r * .93, dh * .3), (r * .72, dh * .62), (r * .38, dh * .88), (0.0, dh)]
    # loop over neighbouring angles
    for k in range(sides):
        a0 = a_start + math.pi * k / sides
        a1 = a_start + math.pi * (k + 1) / sides
        for j in range(len(prof) - 1):
            r0, z0 = prof[j]
            r1, z1 = prof[j + 1]
            if r0 < 1e-6 and r1 < 1e-6:
                continue
            p = [(cx + r * math.cos(a), cy + r * math.sin(a), zb + z)
                 for r, z, a in ((r0, z0, a0), (r0, z0, a1), (r1, z1, a1), (r1, z1, a0))]
            m.quad("roof_metal", p[0], p[1], p[2], p[3], lead)


def _cross(m, x, y, zb, h=1.3, col=METALX):
    m.tube("metal_dark", [(x, y, zb), (x, y, zb + h)], [.05, .045], sides=6, color=col)
    m.tube("metal_dark", [(x - .32, y, zb + h * .62), (x + .32, y, zb + h * .62)], [.04, .04], sides=6, color=col)


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ZE = zg + 8.9                       # nave eaves
    RIDGE = zg + 12.6
    cream = P.get("wall_color", CREAM)
    stripe = P.get("accent", STRIPE)
    lead = P.get("roof_color", LEAD)

    if lod == 2:
        m.prism("flat", [(ZX0, ZY0), (ZX1, ZY0), (ZX1, ZY1), (ZX0, ZY1)], z0, ZE,
                top=False, color=cream)
        m.quad("flat", (ZX0 - .2, ZY0 - .25, ZE), (ZX1 + .3, ZY0 - .25, ZE),
               (ZX1 + .3, AY, RIDGE), (ZX0 - .2, AY, RIDGE), lead)
        m.quad("flat", (ZX1 + .3, ZY1 + .25, ZE), (ZX0 - .2, ZY1 + .25, ZE),
               (ZX0 - .2, AY, RIDGE), (ZX1 + .3, AY, RIDGE), lead)
        m.tri("flat", np.array([[ZX0, ZY1, ZE], [ZX0, ZY0, ZE], [ZX0, AY, RIDGE]]), None, cream)
        m.tri("flat", np.array([[ZX1, ZY0, ZE], [ZX1, ZY1, ZE], [ZX1, AY, RIDGE]]), None, cream)
        m.prism("flat", [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], z0, zg + 18.4,
                top=False, color=cream)
        m.prism("flat", [((TX0 + TX1) / 2 + 2.3 * math.cos(a), (TY0 + TY1) / 2 + 2.3 * math.sin(a))
                         for a in np.linspace(0, 2 * math.pi, 9)[:-1]],
                zg + 18.6, zg + 21.4, top=False, color=cream)
        ap = [(AX + AR * math.cos(a), AY + AR * math.sin(a))
              for a in np.linspace(-math.pi / 2, math.pi / 2, 7)]
        m.prism("flat", [(AX, ZY0 - .05)] + ap[1:-1] + [(AX, ZY1 + .05)], z0, ZE, top=False, color=cream)
        m.prism("flat", [(DX + 2.7 * math.cos(a), DY + 2.7 * math.sin(a))
                         for a in np.linspace(0, 2 * math.pi, 9)[:-1]],
                zg + 8.4, zg + 11.9, top=False, color=cream)
        m.revolve("flat", [(2.55, 0), (2.2, 1.5), (1.5, 2.9), (.6, 3.7), (0, 4.0)],
                  ((TX0 + TX1) / 2, (TY0 + TY1) / 2, zg + 21.4), 6, lead)
        m.revolve("flat", [(3.0, 0), (2.5, 1.6), (1.6, 3.0), (.6, 3.8), (0, 4.1)],
                  (DX, DY, zg + 11.6), 6, lead)
        m.prism("flat", [(3988.9, -163.3), (3999.6, -163.3), (3999.6, -160.7), (3988.9, -160.7)],
                z0, zg + 3.4, top=True, top_color=TILE, color=cream)
        m.prism("flat", [(3991.8, -148.2), (3997.8, -148.2), (3997.8, -145.6), (3991.8, -145.6)],
                z0, zg + 3.4, top=True, top_color=TILE, color=cream)
        return

    ring = [tuple(p[:2]) for p in b.ring]

    # ---- terrace over the ring
    m.prism("paving", ring, z0, zg + .12, top=True, color=PAVE)

    # ---- nave walls
    nave = [(ZX0, ZY0), (ZX1, ZY0), (ZX1, ZY1), (ZX0, ZY1)]
    wfS = Wall(nave[0], nave[1], z0, ZE)     # south, faces -y
    wfN = Wall(nave[2], nave[3], z0, ZE)     # north, faces +y
    # side windows: tall arched, 4 per side
    for w, sgn in ((wfS, -1), (wfN, 1)):
        ops = []
        for j in range(4):
            uc = (j + .5) * w.L / 4
            ops += _arch_ops(uc, zg + 2.0 - z0, zg + 5.6 - z0, .65)
        m.wall("plaster", w, ops, color=cream)
        for j in range(4):
            uc = (j + .5) * w.L / 4
            v0, vs, rw = zg + 2.0 - z0, zg + 5.6 - z0, .65
            m.panel("glass", w, uc - rw, v0, 2 * rw, vs - v0, -.14, GLASS)
            _fan(m, "glass", w, uc, vs, rw, -.14, GLASS, 6)
            m.block("plaster", w, uc - rw - .18, v0 - .18, 2 * rw + .36, .18, 0, .09, TRIM)
            for s in (-1, 1):
                m.block("plaster", w, uc + s * rw - (.18 if s < 0 else 0), v0, .18, vs - v0, 0, .07, TRIM)
            _arc_stripe(m, w, uc, vs, rw + .02, rw + .3, 6, TRIM, stripe, n=.03, flip=1)
        _frieze(m, w, ZE - 1.15, 1.35, cream, stripe)
    # pilasters at the nave corners
    for w, u0 in ((wfS, .15), (wfN, .15)):
        _pilaster(m, w, u0, 0, ZE - z0 - .3, .55, 12, cream, stripe)
        _pilaster(m, w, w.L - .7, 0, ZE - z0 - .3, .55, 12, cream, stripe)

    # ---- west facade: portal + big triple-lancet window
    wW = Wall(nave[3], nave[0], z0, ZE)   # (3981,-148.2) -> (3981,-160.7), faces -x
    up = -148.2 - AY                      # u of the wall centre (y = AY)
    up_p = 4.1                            # portal stands north of the window axis, y = -152.3
    ops = _arch_ops(up, zg + 3.4 - z0, zg + 5.9 - z0, 2.4)
    ops.append(Opening(up_p - .9, zg - z0 + .05, 1.8, 2.6, depth=.2))
    m.wall("plaster", wW, ops, color=cream)
    v0, vs, rw = zg + 3.4 - z0, zg + 5.9 - z0, 2.4
    m.panel("glass", wW, up - rw + .3, v0 + .3, 2 * rw - .6, vs - v0 - .3, -.15, GLASS)
    _fan(m, "glass", wW, up, vs, rw - .3, -.15, GLASS, 8)
    # mullions of the triple lancet
    for s in (-.8, .8):
        m.block("plaster", wW, up + s - .05, v0 + .3, .1, vs - v0 - .3 + rw * .5, 0, .02, TRIM)
    _arc_stripe(m, wW, up, vs, rw + .02, rw + .42, 10, TRIM, stripe, n=.03)
    _arc_stripe(m, wW, up, vs, rw + .42, rw + .62, 10, stripe, TRIM, n=.03, flip=1)
    # portal: striped arch + dark door + small gable hood (photo)
    m.panel("door", wW, up_p - .9, zg - z0 + .05, 1.8, 2.6, -.18, DARK)
    _arc_stripe(m, wW, up_p, zg + 2.6 - z0, .92, 1.22, 8, TRIM, stripe, n=.03)
    for s in (-1, 1):
        m.block("plaster", wW, up_p + s * 1.07 - .15, zg - z0, .3, 2.6, 0, .08,
                stripe)
        m.block("plaster", wW, up_p + s * 1.07 - .15, zg - z0 + 1.3, .3, .65, 0, .09, TRIM)
    yd = -148.2 - up_p                       # portal centre in world y
    xf, xb, zb, ytop = ZX0 - .42, ZX0 + .05, zg + 3.95, zg + 5.05
    A = np.array([xf, yd + 1.35, zb]); B = np.array([xf, yd - 1.35, zb]); C = np.array([xf, yd, ytop])
    Ak = np.array([xb, yd + 1.35, zb]); Bk = np.array([xb, yd - 1.35, zb]); Ck = np.array([xb, yd, ytop])
    m.tri("plaster", np.array([A, B, C]), None, TRIM)          # front face, points -x
    m.quad("roof_metal", A, C, Ck, Ak, lead)                   # north slope
    m.quad("roof_metal", B, Bk, Ck, C, lead)                   # south slope
    # west gable triangle (must face -x, outwards)
    m.tri("plaster", np.array([[ZX0, ZY1, ZE], [ZX0, ZY0, ZE], [ZX0, AY, RIDGE]]), None, cream)
    # striped blocks edging the gable rakes (the photo shows this clearly)
    gy, gz = (ZY0 + ZY1 + AY) / 3, (2 * ZE + RIDGE) / 3
    for ya, za0, yb, zb1 in ((ZY0, ZE, AY, RIDGE), (ZY1, ZE, AY, RIDGE)):
        ey, ez = yb - ya, zb1 - za0
        Lr = math.hypot(ey, ez)
        ny, nz = ez / Lr, -ey / Lr
        my, mz = (ya + yb) / 2, (za0 + zb1) / 2
        if ny * (gy - my) + nz * (gz - mz) < 0:
            ny, nz = -ny, -nz                       # point into the triangle
        for k in range(9):
            t0, t1 = k / 9, (k + 1) / 9
            p0 = (ZX0 - .06, ya + t0 * ey, za0 + t0 * ez)
            p1 = (ZX0 - .06, ya + t1 * ey, za0 + t1 * ez)
            m.quad("plaster", p0, p1,
                   (p1[0], p1[1] + ny * .34, p1[2] + nz * .34),
                   (p0[0], p0[1] + ny * .34, p0[2] + nz * .34),
                   stripe if k % 2 == 0 else CREAM2)
    # nave roof: south slope faces -y, north slope faces +y (separate windings!)
    m.quad("roof_metal", (ZX0 - .2, ZY0 - .25, ZE), (ZX1 + .3, ZY0 - .25, ZE),
           (ZX1 + .3, AY, RIDGE), (ZX0 - .2, AY, RIDGE), lead)
    m.quad("roof_metal", (ZX1 + .3, ZY1 + .25, ZE), (ZX0 - .2, ZY1 + .25, ZE),
           (ZX0 - .2, AY, RIDGE), (ZX1 + .3, AY, RIDGE), lead)

    # ---- apse: half polygon wall + half dome
    angs = np.linspace(-math.pi / 2, math.pi / 2, 9)
    ap = [(AX + AR * math.cos(a), AY + AR * math.sin(a)) for a in angs]
    m.prism("plaster", [(AX, ZY0 - .05)] + ap[1:-1] + [(AX, ZY1 + .05)], z0, ZE - .4,
            top=False, color=cream)
    for k in (1, 3, 5, 7):
        p, q = ap[k - 1], ap[k]
        w = Wall(p, q, z0, ZE - .4)
        if w.L > 1.2:
            _pilaster(m, w, w.L / 2 - .3, 0, ZE - .4 - z0 - .3, .6, 11, cream, stripe)
    # round window on the SSE facet of the apse
    wo = Wall(ap[0], ap[1], z0, ZE - .4)
    if wo.L > 1.2:
        uo, vo, ro = wo.L / 2, zg + 6.2 - z0, .42
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            m.tri("glass", np.array([wo.at(uo, vo, .02),
                                     wo.at(uo + ro * math.cos(a0), vo + ro * math.sin(a0), .02),
                                     wo.at(uo + ro * math.cos(a1), vo + ro * math.sin(a1), .02)]), None, GLASS)
        for k in range(10):
            a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            m.quad("plaster", wo.at(uo + ro * math.cos(a0), vo + ro * math.sin(a0), .04),
                   wo.at(uo + ro * math.cos(a1), vo + ro * math.sin(a1), .04),
                   wo.at(uo + (ro + .16) * math.cos(a1), vo + (ro + .16) * math.sin(a1), .04),
                   wo.at(uo + (ro + .16) * math.cos(a0), vo + (ro + .16) * math.sin(a0), .04), TRIM)
    # half dome seated on the wall head, 12 sides so the facets read as a dome
    _halfdome(m, AX, AY, ZE - .4, AR + .02, 4.3, cream, lead, sides=12)
    # close the open (west) side of the half dome, both windings, so it is not
    # see-through from above / behind
    prof = [(AR + .02, 0.0), ((AR + .02) * .93, 4.3 * .3), ((AR + .02) * .72, 4.3 * .62),
            ((AR + .02) * .38, 4.3 * .88), (0.0, 4.3)]
    for j in range(len(prof) - 1):
        r0, z0j = prof[j]
        r1, z1j = prof[j + 1]
        a = [(AX, AY - r0, ZE - .4 + z0j), (AX, AY + r0, ZE - .4 + z0j),
             (AX, AY + r1, ZE - .4 + z1j), (AX, AY - r1, ZE - .4 + z1j)]
        m.quad("plaster", a[0], a[1], a[2], a[3], "#cfc4ac")
        m.quad("plaster", a[3], a[2], a[1], a[0], "#cfc4ac")

    # ---- crossing dome
    m.prism("plaster", [(DX + 2.7 * math.cos(a), DY + 2.7 * math.sin(a))
                        for a in np.linspace(0, 2 * math.pi, 9)[:-1]],
            zg + 8.4, zg + 11.9, top=False, color=cream)
    m.revolve("roof_metal", [(3.0, 0), (2.6, 1.2), (1.7, 2.6), (.7, 3.4), (0, 3.7)],
              (DX, DY, zg + 11.8), 12, lead)
    _cross(m, DX, DY, zg + 15.3, 1.1)

    # ---- bell tower
    tow = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)]
    C1, C2 = zg + 13.0, zg + 18.4
    twalls = [Wall(tow[i], tow[(i + 1) % 4], z0, C1) for i in range(4)]
    bwalls = [Wall(tow[i], tow[(i + 1) % 4], C1, C2) for i in range(4)]
    for w in twalls:
        ops = []
        for s in (-1, 1):
            ops += _arch_ops(w.L / 2 + s * .62, zg + 8.6 - z0, zg + 11.2 - z0, .5)
        m.wall("plaster", w, ops, color=cream)
        for s in (-1, 1):
            uc = w.L / 2 + s * .62
            v0, vs, rw = zg + 8.6 - z0, zg + 11.2 - z0, .5
            m.panel("glass", w, uc - rw, v0, 2 * rw, vs - v0, -.14, GLASS)
            _fan(m, "glass", w, uc, vs, rw, -.14, GLASS, 5)
        _arc_stripe(m, w, w.L / 2, zg + 11.2 - z0, 1.14, 1.42, 9, TRIM, stripe, n=.03)
        for s in (-1, 1):
            m.block("plaster", w, w.L / 2 + s * 1.14 - .14, v0 if False else zg + 8.6 - z0,
                    .28, zg + 11.2 - (zg + 8.6), 0, .08, TRIM)
    for w in bwalls:
        ops = []
        for s in (-1, 1):
            ops += _arch_ops(w.L / 2 + s * .95, C1 - z0 + .5, C2 - z0 - 1.6, .62, depth=.3)
        m.wall("plaster", w, ops, color=cream)
        for s in (-1, 1):
            uc = w.L / 2 + s * .95
            m.panel("flat", w, uc - .62, C1 - z0 + .5, 1.24, C2 - C1 - 1.0, -.28, DARK)
            _fan(m, "flat", w, uc, C2 - z0 - 1.6, .62, -.28, DARK, 6)
        # slender column between the pair
        x, y, _ = w.at(w.L / 2, 0, .05)
        m.tube("plaster", [(x, y, C1 + .4), (x, y, C2 - 1.5)], [.1, .09], sides=8, color=TRIM)
    # cornices
    for zc, h in ((C1 - .25, .5), (C2 - .3, .55)):
        o = [(TX0 - .22, TY0 - .22), (TX1 + .22, TY0 - .22), (TX1 + .22, TY1 + .22), (TX0 - .22, TY1 + .22)]
        m.prism("plaster", o, zc, zc + h, top=True, color=TRIM)
    # corner pilasters, striped, on the tower
    for i in range(4):
        w = twalls[i]
        _pilaster(m, w, .12, 0, C1 - z0 - .3, .5, 12, cream, stripe)
        _pilaster(m, w, w.L - .62, 0, C1 - z0 - .3, .5, 12, cream, stripe)
    # drum + dome + cross
    DR = 2.3
    m.prism("plaster", [( (TX0+TX1)/2 + DR * math.cos(a), (TY0+TY1)/2 + DR * math.sin(a))
                        for a in np.linspace(0, 2 * math.pi, 9)[:-1]],
            C2 + .25, zg + 21.5, top=False, color=cream)
    dw = [Wall(*[( (TX0+TX1)/2 + DR * math.cos(a), (TY0+TY1)/2 + DR * math.sin(a))
                 for a in np.linspace(0, 2 * math.pi, 9)[i:i + 2]], C2 + .25, zg + 21.5)
          for i in range(8)]
    for i, w in enumerate(dw):
        if i % 2 == 0 and w.L > 1.0:
            m.panel("flat", w, w.L / 2 - .3, zg + 19.3, .6, 1.3, .02, DARK)
    m.revolve("roof_metal", [(2.62, 0), (2.55, .6), (2.2, 1.5), (1.55, 2.5), (.8, 3.3), (.22, 3.85), (0, 4.0)],
              ((TX0 + TX1) / 2, (TY0 + TY1) / 2, zg + 21.4), 12, lead)
    _cross(m, (TX0 + TX1) / 2, (TY0 + TY1) / 2, zg + 25.3, 1.3)

    # ---- side annexes with hipped tile roofs
    for (x0, x1, y0, y1) in ((3988.9, 3999.6, -163.3, -160.7), (3991.8, 3997.8, -148.2, -145.6)):
        za = zg + 3.4
        m.prism("plaster", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, za, top=False, color=cream)
        # hipped roof: ridge along x, inset .25 beyond the ends
        ry = (y0 + y1) / 2
        rz = za + 1.7
        xr0, xr1 = x0 + (y1 - y0) / 2, x1 - (y1 - y0) / 2
        ov = .22
        m.quad("roof_tile", (x0 - ov, y0 - ov, za), (x1 + ov, y0 - ov, za),
               (xr1, ry, rz), (xr0, ry, rz), TILE)
        m.quad("roof_tile", (x1 + ov, y1 + ov, za), (x0 - ov, y1 + ov, za),
               (xr0, ry, rz), (xr1, ry, rz), TILE)
        m.tri("roof_tile", np.array([[x0 - ov, y0 - ov, za], [x0 - ov, y1 + ov, za], [xr0, ry, rz]]), None, TILE)
        m.tri("roof_tile", np.array([[x1 + ov, y0 - ov, za], [x1 + ov, y1 + ov, za], [xr1, ry, rz]]), None, TILE)
        # small arched windows + striped pilasters on the outer face
        yo = y0 if y0 < y1 else y1
        w = Wall((x0, yo), (x1, yo), z0, za)
        mid_out = np.array([(x0 + x1) / 2, yo]) - np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        if w.n @ mid_out < 0:
            w = Wall((x1, yo), (x0, yo), z0, za)
        for j in range(3):
            uc = (j + .5) * w.L / 3
            m.panel("glass", w, uc - .45, zg + .9 - z0, .9, 1.5, .02, GLASS)
            _fan(m, "glass", w, uc, zg + 2.4 - z0, .45, .02, GLASS, 5)
            m.block("plaster", w, uc - .57, zg + .78 - z0, 1.14, .12, 0, .07, TRIM)
        _pilaster(m, w, .12, 0, za - z0 - .2, .45, 7, cream, stripe)
        _pilaster(m, w, w.L - .57, 0, za - z0 - .2, .45, 7, cream, stripe)

    # ---- porch steps at the west door
    wW2 = Wall(nave[3], nave[0], z0, zg + 3.0)
    up = 4.1
    gv = float(ground(ZX0 - 2.0, AY))
    k = 0
    top = zg
    while top - .16 > gv + .02 and k < 5:
        m.block("concrete", wW2, up - 1.5, gv - z0, 3.0, top - .16 - gv, 1.7 - .4 * (k + 1), 1.7 - .4 * k, "#c2bfb4")
        top -= .16
        k += 1