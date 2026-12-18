"""CityHome Aparthotel (СитиХоум АпартХотел), Dianabad, Sofia.

OSM way 360070360: a 5-level slab (tall granite shop/lobby base + 4 residential
floors) rotated 45 deg over the SE corner of the block. Signature: rounded
wrap-around balcony stacks at the south and east corners with curved beige
fascia bands, blue-green glass railings and a grey-brown coping cap; salmon
speckled granite ground floor with maroon-framed shop glazing; cream roughcast
upper floors with maroon-framed recessed windows; a recessed taupe bay and a
maroon stripe mid-facade; lower east third with red-brown tiled hip roof, metal
vent boxes and a mast; the whole SE side stands on a terrace ~0.8 m above the
park with a concrete retaining wall, tube railing and a red ramp wall at the
entrance.

build(b, m, lod, r, P)  - lod 0 full, lod 1 panels, lod 2 flat colours only.
"""
import math

from ks import Opening, Wall, ground, rng

# ---- palette, read off the hotel photos (muted, sun-faded) -----------------
PLASTER = "#d6cbb2"          # cream/beige roughcast, upper floors
TAUPE = "#b3a691"            # recessed bay + accent panels
TAUPE_D = "#a2957f"
GRANITE = "#bf8d80"          # salmon speckled granite base
MAROON = "#71352c"           # window / shop frames, stripe, canopy
CAP = "#8f8579"              # grey-brown coping on stack and parapet
COPING = "#a19a90"           # light grey parapet coping
ROOF = "#7c4033"             # red-brown hip roof tiles
METAL = "#98a0a4"            # galvanised vent boxes, railings
METAL_D = "#5a5f63"
CONC = "#b3aea3"             # sun-faded concrete, retaining wall, sills
RED = "#a2493a"              # red-painted ramp wall
RAILGLASS = "#699aa4"        # blue-green balcony glass
GLASS = "#5c6d7b"            # window glass, sky reflection (dark, like the photos)
SHOPGLASS = "#48545c"        # lobby/shop glazing: near-black reflective
WHITE = "#e9e5da"            # downlight cans

GF_H = 3.2                   # granite base height (shop/lobby)
UP = 3.0                     # residential floor height
CUT_U = 21.0                 # cut along edge 1 for the lower east block


def _v(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    return (dx / L, dy / L), L


def _edges(b):
    """[(d, n, L)] unit dir + unit outward normal per ring edge (ring is ccw)."""
    R = list(b.ring)
    out = []
    for i, p in enumerate(R):
        d, L = _v(p, R[(i + 1) % len(R)])
        out.append((d, (d[1], -d[0]), L))
    return out


def _offset(ring, d):
    """Miter offset of a ccw ring outwards by d metres."""
    out = []
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        (_, _), L = _v(p, q)
        (dx, dy), _ = _v(p, q)
        n1 = (dy, -dx)
        (dx2, dy2), _ = _v(q, ring[(i + 2) % n])
        n2 = (dy2, -dx2)
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        lb = math.hypot(bx, by) or 1
        s = d / max(.35, (bx / lb) * n1[0] + (by / lb) * n1[1])
        out.append((p[0] + bx / lb * s, p[1] + by / lb * s))
    return out


def _cut(b, E, u1):
    """Vertical plane perpendicular to edge 1 at u1: hits on edges 1, 2, 3."""
    R = list(b.ring)
    d1, n1, L1 = E[1]
    p1, p2, p3 = R[1], R[2], R[3]
    j1 = (p1[0] + d1[0] * u1, p1[1] + d1[1] * u1)
    a = (j1[0] - n1[0] * 40, j1[1] - n1[1] * 40)
    c = (j1[0] + n1[0] * 40, j1[1] + n1[1] * 40)

    def hit(s, t):
        u0, u1_ = s
        v0, v1_ = t
        r = (u1_[0] - u0[0], u1_[1] - u0[1])
        q = (v1_[0] - v0[0], v1_[1] - v0[1])
        den = r[0] * q[1] - r[1] * q[0]
        if abs(den) < 1e-9:
            return None
        tt = ((v0[0] - u0[0]) * q[1] - (v0[1] - u0[1]) * q[0]) / den
        return (v0[0] + q[0] * tt, v0[1] + q[1] * tt)

    return j1, hit((a, c), (p3, R[0]))


def _tint(c, f):
    """Scale a #rrggbb colour by f (per-window glass variation)."""
    r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def _win(m, w, u, v, wd, h, r, sill=True, mull=True):
    """Maroon-framed recessed window with concrete sill, ~26 tris."""
    f, out, g = .065, .035, -.09
    at = lambda uu, vv, nn: w.at(uu, vv, nn)
    Q = []

    def quad(a, b, c, d):
        Q.extend((a, b, c, a, c, d))
    u0, u1, v0, v1 = u, u + wd, v, v + h
    i0, i1 = u0 + f, u1 - f
    quad(at(u0, v0, out), at(u1, v0, out), at(u1, v0 + f, out), at(u0, v0 + f, out))
    quad(at(u0, v1 - f, out), at(u1, v1 - f, out), at(u1, v1, out), at(u0, v1, out))
    quad(at(u0, v0 + f, out), at(i0, v0 + f, out), at(i0, v1 - f, out), at(u0, v1 - f, out))
    quad(at(i1, v0 + f, out), at(u1, v0 + f, out), at(u1, v1 - f, out), at(i1, v1 - f, out))
    quad(at(i0, v0 + f, out), at(i0, v0 + f, g), at(i0, v1 - f, g), at(i0, v1 - f, out))
    quad(at(i1, v0 + f, g), at(i1, v0 + f, out), at(i1, v1 - f, out), at(i1, v1 - f, g))
    quad(at(i0, v1 - f, g), at(i1, v1 - f, g), at(i1, v1 - f, out), at(i0, v1 - f, out))
    m.tri("metal", Q, color=MAROON)
    if mull and wd > 1.1:
        x = u0 + wd / 2
        m.block("metal", w, x - .025, v0 + f, .05, h - 2 * f, g, out, color=MAROON)
    m.panel("glass", w, i0, v0 + f, wd - 2 * f, h - 2 * f, g, _tint(GLASS, .88 + .3 * r.random()))
    if sill:
        a, b, n1 = u - .05, u + wd + .05, out + .02
        m.quad("concrete", at(a, v, n1), at(b, v, n1), at(b, v, -.02), at(a, v, -.02), "#b6b1a6")
        m.quad("concrete", at(a, v - .05, n1), at(b, v - .05, n1), at(b, v, n1), at(a, v, n1), "#b6b1a6")
        m.quad("concrete", at(a, v - .05, -.02), at(b, v - .05, -.02), at(b, v - .05, n1), at(a, v - .05, n1), "#b6b1a6")


def _shopglass(m, w, u, v, wd, h, r, door=False):
    """Maroon mullion grid + recessed shop glazing on the granite base."""
    out, g, f = .04, -.07, .08
    at = lambda uu, vv, nn: w.at(uu, vv, nn)
    Q = []

    def quad(a, b, c, d):
        Q.extend((a, b, c, a, c, d))
    u0, u1, v0, v1 = u, u + wd, v, v + h
    quad(at(u0, v0, out), at(u1, v0, out), at(u1, v0 + f, out), at(u0, v0 + f, out))
    quad(at(u0, v1 - f, out), at(u1, v1 - f, out), at(u1, v1, out), at(u0, v1, out))
    quad(at(u0, v0 + f, out), at(u0 + f, v0 + f, out), at(u0 + f, v1 - f, out), at(u0, v1 - f, out))
    quad(at(u1 - f, v0 + f, out), at(u1, v0 + f, out), at(u1, v1 - f, out), at(u1 - f, v1 - f, out))
    nbar = max(1, round(wd / 1.55))
    for k in range(1, nbar):
        x = u0 + wd * k / nbar
        quad(at(x - .03, v0 + f, out), at(x + .03, v0 + f, out), at(x + .03, v1 - f, out), at(x - .03, v1 - f, out))
    if door:
        x = u0 + wd / 2
        quad(at(x - .55, v0 + f, out), at(x + .55, v0 + f, out), at(x + .55, v0 + f + .06, out), at(x - .55, v0 + f + .06, out))
    m.tri("metal", Q, color=MAROON)
    m.panel("glass_shop", w, u0 + f, v0 + f, wd - 2 * f, h - 2 * f, g, SHOPGLASS)


def _corner_geom(P1, e0, e1, n0, n1, R, gt):
    """Centre + arc angles of a rounded corner of radius R tangent to both walls."""
    bo = (n0[0] + n1[0], n0[1] + n1[1])
    lb = math.hypot(*bo)
    bo = (bo[0] / lb, bo[1] / lb)
    C = (P1[0] - bo[0] * R * math.sqrt(2), P1[1] - bo[1] * R * math.sqrt(2))
    t0 = (P1[0] + e0[0] * R, P1[1] + e0[1] * R)
    t1 = (P1[0] + e1[0] * R, P1[1] + e1[1] * R)
    ab = math.atan2(P1[1] - C[1], P1[0] - C[0])
    a0 = math.atan2(t0[1] - C[1], t0[0] - C[0])
    a1 = math.atan2(t1[1] - C[1], t1[0] - C[0])
    while a0 > ab:
        a0 -= 2 * math.pi
    while a1 < ab:
        a1 += 2 * math.pi
    if a0 > a1:
        a0, a1 = a1, a0
    return (C, bo, a0, a1, R, e0, n0, e1, n1, gt)


def _cshape(m, mat, CG, rin, rout, z0, z1, P1, e0, e1, n0, n1, W,
            top=True, bottom=True, seg=9, color=None):
    """C-shaped band around a rounded corner (arc + two wall wings), as a prism.
    rin/rout: inner / outer radius offset from the tangent radius R. The ring
    runs: wing0 outer end -> outer arc -> wing1 outer end -> wing1 inner end ->
    inner arc (back) -> wing0 inner end, so wings are real bands, not chords."""
    C, bo, a0, a1 = CG[:4]
    cx, cy = C
    R = CG[4]
    ring = [(P1[0] + e0[0] * W + n0[0] * rout, P1[1] + e0[1] * W + n0[1] * rout)]
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        ring.append((cx + (R + rout) * math.cos(a), cy + (R + rout) * math.sin(a)))
    ring.append((P1[0] + e1[0] * W + n1[0] * rout, P1[1] + e1[1] * W + n1[1] * rout))
    ring.append((P1[0] + e1[0] * W + n1[0] * rin, P1[1] + e1[1] * W + n1[1] * rin))
    for k in range(seg, -1, -1):
        a = a0 + (a1 - a0) * k / seg
        ring.append((cx + (R + rin) * math.cos(a), cy + (R + rin) * math.sin(a)))
    ring.append((P1[0] + e0[0] * W + n0[0] * rin, P1[1] + e0[1] * W + n0[1] * rin))
    m.prism(mat, ring, z0, z1, top=top, bottom=bottom, color=color)


def _stack(m, lod, CG, zbase, ztop, floors, depth, W, seg):
    """Rounded wrap-around balcony stack: plaster core, band + glass rail per floor."""
    C, bo, a0, a1, R = CG[:5]
    P1 = (C[0] + bo[0] * R * math.sqrt(2), C[1] + bo[1] * R * math.sqrt(2))
    e0, n0, e1, n1 = CG[5], CG[6], CG[7], CG[8]
    fl = sorted(floors)
    args = (P1, e0, e1, n0, n1)
    _cshape(m, "concrete", CG, -.06, 0.0, zbase, CG[9], *args, W=R, color=GRANITE)
    _cshape(m, "plaster", CG, -.06, 0.0, CG[9], fl[0] + .05, *args, W=R, color=PLASTER)
    for f in fl:
        _cshape(m, "plaster", CG, -.06, depth, f + .05, f + .70, *args, W=W, color=PLASTER)
        if lod == 2:
            continue
        _cshape(m, "glass", CG, depth - .12, depth - .06, f + .70, f + 1.50, *args,
                W=W - .15, top=False, bottom=False, seg=seg, color=RAILGLASS)
        if lod:
            continue
        m.tube("metal", _rail_pts(CG, R + depth - .09, *args, W=W, z=f + 1.54),
               .032, sides=5, color=METAL)
        for t in (.38, .5, .62):
            a = a0 + (a1 - a0) * t
            x, y = C[0] + (R + depth * .55) * math.cos(a), C[1] + (R + depth * .55) * math.sin(a)
            m.tube("plastic", [(x, y, f + .04), (x, y, f - .04)], .085, sides=6, color=WHITE)
    _cshape(m, "plaster", CG, -.06, 0.0, fl[-1] + .80, ztop, *args, W=R, color=PLASTER)
    if lod < 2:
        _cshape(m, "concrete", CG, -.06, depth + .02, ztop, ztop + .28, *args,
                W=W + .02, top=True, bottom=False, seg=seg, color=CAP)


def _rail_pts(CG, Rrail, P1, e0, e1, n0, n1, W, z):
    C, bo, a0, a1, R = CG[:5]
    pts = [(P1[0] + e0[0] * W + n0[0] * (Rrail - CG[4]), P1[1] + e0[1] * W + n0[1] * (Rrail - CG[4]), z)]
    for k in range(10):
        a = a0 + (a1 - a0) * k / 9
        pts.append((C[0] + Rrail * math.cos(a), C[1] + Rrail * math.sin(a), z))
    pts.append((P1[0] + e1[0] * W + n1[0] * (Rrail - CG[4]), P1[1] + e1[1] * W + n1[1] * (Rrail - CG[4]), z))
    return pts


def _hiproof(m, lod, east, ZE, E):
    """Red-brown tiled hip roof inside the east parapet + vent boxes + mast."""
    j1, p2, p3, j3 = east
    d1, n1, _ = E[1]

    def L(pt):
        return ((pt[0] - j1[0]) * d1[0] + (pt[1] - j1[1]) * d1[1],
                (pt[0] - j1[0]) * n1[0] + (pt[1] - j1[1]) * n1[1])

    def G(u, v, z):
        return (j1[0] + d1[0] * u + n1[0] * v, j1[1] + d1[1] * u + n1[1] * v, z)
    c = [L(p) for p in east]
    u0, v0 = min(x for x, y in c), min(y for x, y in c)
    u1, v1 = max(x for x, y in c), max(y for x, y in c)
    if lod == 2:
        return
    z_e, z_r = ZE + .30, ZE + 2.0                    # eave tucked behind the coping, ridge 1.7 above
    vm = (v0 + v1) / 2
    ra = (u0 + (u1 - u0) * .30, vm)
    rb = (u1 - (u1 - u0) * .30, vm)
    A, B, Cc, D = (G(u0 + .05, v0 + .05, z_e), G(u1 - .05, v0 + .05, z_e),
                   G(u1 - .05, v1 - .05, z_e), G(u0 + .05, v1 - .05, z_e))
    Ra, Rb = G(ra[0], ra[1], z_r), G(rb[0], rb[1], z_r)
    # (d1, n1) is a left-handed frame: wind slopes ccw in (u,v) = up-facing here
    def up(pts):
        """Flip a convex planar ring if its normal points down (sign-safe)."""
        a, b, c = pts[0], pts[1], pts[2]
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        if u[0] * v[1] - u[1] * v[0] < 0:
            pts = pts[::-1]
        return pts

    def face(pts):
        pts = up(pts)
        if len(pts) == 4:
            m.quad("roof_tile", *pts, ROOF)
        else:
            m.tri("roof_tile", pts, None, ROOF)

    face([D, Ra, Rb, Cc])               # park slope (eave at D, Cc)
    face([A, B, Rb, Ra])                # back slope (eave at A, B)
    face([B, Rb, Cc])                   # east end
    face([Cc, Ra, D])                   # west end
    if lod:
        return
    ang = math.degrees(math.atan2(d1[1], d1[0]))
    for t in (.22, .5, .75):
        x = ra[0] + (rb[0] - ra[0]) * t
        m.box("metal", G(x, vm, z_r + .30), (.9, .7, .8), rot=ang, color=METAL)
    m.box("metal", G(ra[0] + (rb[0] - ra[0]) * .88, vm, z_r + .22), (.6, .5, .6), rot=ang, color=METAL_D)
    x = ra[0] + (rb[0] - ra[0]) * .85
    m.tube("metal", [G(x, vm, z_r), G(x, vm, z_r + 3.2)], .04, sides=5, color=METAL)


def _terrace(m, lod, R, E, ZG):
    """Terrace paving, concrete retaining wall, red ramp wall + rail at entrance."""
    OFF = _offset(list(R), 1.25)
    m.polygon("paving", OFF, ZG - .02, color="#b7b0a4")
    if lod == 2:
        return
    d0, n0, L0 = E[0]
    d1, n1, L1 = E[1]
    e0a = (OFF[0][0] + (OFF[1][0] - OFF[0][0]) * 10 / L0, OFF[0][1] + (OFF[1][1] - OFF[0][1]) * 10 / L0)
    w0 = Wall(OFF[0], e0a, 3.6, ZG)
    p_a = (OFF[1][0] + (OFF[2][0] - OFF[1][0]) * 1.5 / L1, OFF[1][1] + (OFF[2][1] - OFF[1][1]) * 1.5 / L1)
    p_b = (OFF[1][0] + (OFF[2][0] - OFF[1][0]) * 8.4 / L1, OFF[1][1] + (OFF[2][1] - OFF[1][1]) * 8.4 / L1)
    p_c = (OFF[1][0] + (OFF[2][0] - OFF[1][0]) * 13.8 / L1, OFF[1][1] + (OFF[2][1] - OFF[1][1]) * 13.8 / L1)
    w1a = Wall(p_a, p_b, 3.6, ZG)
    w1b = Wall(p_c, OFF[2], 3.6, ZG)
    for w in (w0, w1a, w1b):
        m.wall("concrete", w, color=CONC)
        m.block("concrete", w, 0, ZG - 3.6 - .06, w.L, .06, -.1, .1, color=CONC)
        if not lod:
            m.tube("metal", [w.at(.15, 1.02, 0), w.at(w.L - .15, 1.02, 0)], .03, sides=5, color=METAL)
            for t in (.06, .5, .94):
                m.tube("metal", [w.at(w.L * t, 0, 0), w.at(w.L * t, 1.02, 0)], .022, sides=5, color=METAL)
    if lod:
        return
    # ramp from the park up to the terrace, at the entrance gap (u 8.6..13.6)
    a0 = (R[1][0] + d1[0] * 8.6 + n1[0] * 1.25, R[1][1] + d1[1] * 8.6 + n1[1] * 1.25)
    a1 = (R[1][0] + d1[0] * 13.6 + n1[0] * 2.3, R[1][1] + d1[1] * 13.6 + n1[1] * 2.3)
    za, zb = ZG, ground(a1[0], a1[1]) + .15
    iw = 1.5
    ia = (a0[0] - n1[0] * iw, a0[1] - n1[1] * iw)
    ib = (a1[0] - n1[0] * iw, a1[1] - n1[1] * iw)
    m.quad("concrete", (*a0, za), (*a1, zb), (*ib, zb), (*ia, za), CONC)          # ramp deck
    m.quad("concrete", (*a0, za), (*a0, za - .6), (*a1, zb - .6), (*a1, zb), CONC)  # inner face
    m.quad("concrete", (*a1, zb), (*a1, zb - .6), (*ib, zb - .6), (*ib, zb), CONC)
    m.quad("concrete", (*a0, za), (*a1, zb), (*a1, zb + .95), (*a0, za + .95), RED)  # red wall
    m.quad("concrete", (*a0, za + .95), (*a1, zb + .95), (*a1, zb + 1.0), (*a0, za + 1.0), "#8d3f31")
    mid = ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2, (za + zb) / 2)
    m.tube("metal", [(*a1, zb + 1.05), mid and (mid[0], mid[1], (za + zb) / 2 + 1.05), (*a0, za + 1.05)],
           .03, sides=5, color=METAL)
    for t in (0, .5, 1):
        x = a1[0] + (a0[0] - a1[0]) * t
        y = a1[1] + (a0[1] - a1[1]) * t
        zz = zb + (za - zb) * t
        m.tube("metal", [(x, y, zz), (x, y, zz + 1.02)], .022, sides=5, color=METAL)


def _face(m, lod, b, r, p, q, Ei, idx, ztop, FL, GT, first):
    """One facade run: granite base + plaster upper floors with window grid."""
    d, L = _v(p, q)
    n = (d[1], -d[0])
    Z0 = b.z0
    gz = Wall(p, q, Z0, GT)
    up = Wall(p, q, GT, ztop)
    ops = []
    if idx in (0, 1):
        nb = max(1, round(L / 3.2))
        s = L / nb
        for k in range(nb):
            u0, u1 = k * s + .20, (k + 1) * s - .20
            door = first and idx == 1 and k == 2
            v = gz.H - .5 - 2.55
            ops.append(Opening(u0, v, u1 - u0, 2.55))
            _shopglass(m, gz, u0, v, u1 - u0, 2.55, r, door=door)
            if door:
                m.block("plaster", gz, u0 - .3, gz.H - .62, u1 - u0 + .6, .16, -.04, .9, color=MAROON)
    else:
        nb = max(1, round(L / 3.4))
        s = L / nb
        for k in range(nb):
            v = 1.2
            ops.append(Opening(k * s + s / 2 - .7, v, 1.4, 1.9))
            _win(m, gz, k * s + s / 2 - .7, v, 1.4, 1.9, r, sill=False)
    m.wall("concrete", gz, ops, color=GRANITE, reveal_color="#a97a6e")   # smooth granite, not the checkered 'stone' tex
    m.block("concrete", gz, 0, gz.H - .02, gz.L, .14, -.03, .06, color="#c9c0b0")
    # upper floors: regular maroon window grid
    nup = max(1, round(L / 3.2))
    s = L / nup
    skip = {4} if (idx == 1 and first) else set()
    taupe = idx == 1 and first and L > 15
    openings = []
    rows = [fl for fl in FL if fl + 2.45 < ztop - .3]
    for f in range(len(rows)):
        for k in range(nup):
            if k in skip:
                continue
            openings.append(Opening(k * s + (s - 1.45) / 2, rows[f] - GT + .85, 1.45, 1.75))
    if taupe:
        openings.append(Opening(12.6, 0, 1.6, ztop - GT - .3))
    if lod == 2:
        m.wall("flat", up, color=PLASTER)
        return
    m.wall("plaster", up, openings, color=PLASTER, reveal_color="#c4b89e")
    if lod:
        for o in openings[:-1] if taupe else openings:
            m.panel("glass", up, o.u + .06, o.v + .06, o.w - .12, o.h - .12, .02, GLASS)
        return
    for f in range(len(rows)):
        for k in range(nup):
            if k in skip:
                continue
            rr = rng(b.id, idx, f, k)
            _win(m, up, k * s + (s - 1.45) / 2, rows[f] - GT + .85, 1.45, 1.75, rr, sill=rr.random() < .8)
    # recessed taupe bay + maroon stripe, mid facade of the SE edge
    if taupe:
        ub, wb = 12.6, 1.6
        inner = Wall((p[0] + d[0] * ub, p[1] + d[1] * ub), (p[0] + d[0] * (ub + wb), p[1] + d[1] * (ub + wb)),
                     GT, ztop).sub(0, wb, GT, ztop, -.25)
        io = [Opening(.25, fl - GT + .85, 1.1, 1.6) for fl in rows]
        m.wall("plaster", inner, io, color=TAUPE, reveal_color=TAUPE_D)
        for fl in rows:
            _win(m, inner, .25, fl - GT + .85, 1.1, 1.6, r, sill=False)
        m.block("plaster", up, ub - .07, 0, .07, ztop - GT, -.25, 0, color=TAUPE)
        m.block("plaster", up, ub + wb, 0, .07, ztop - GT, -.25, 0, color=TAUPE)
        m.block("plaster", up, ub, ztop - GT - .3, wb, .3, -.25, 0, color=TAUPE)


def build(b, m, lod, r, P):
    R = list(b.ring)
    E = _edges(b)
    Z0, ZG = b.z0, b.zg
    GT = ZG + GF_H
    FL = [GT + UP * f for f in range(0, 4)]     # slab levels of the 4 upper floors
    Z1 = b.z1                              # 20.02, west parapet
    ZE = 17.72                             # east block parapet, one bay lower
    j1, j3 = _cut(b, E, CUT_U)
    west = [R[0], R[1], j1, j3]
    east = [j1, R[2], R[3], j3]
    seg = 9 if lod == 0 else 6

    if lod == 2:
        m.prism("flat", west, Z0, GT, top=True, bottom=False, color=GRANITE)
        m.prism("flat", west, GT, Z1, top=True, bottom=False, color=PLASTER)
        m.prism("flat", east, Z0, GT, top=True, bottom=False, color=GRANITE)
        m.prism("flat", east, GT, ZE, top=True, bottom=False, color=PLASTER)
        return

    # facade runs (edge 1 split at the cut), walls shortened to the stack tangents
    R1s, R2s = 1.9, 1.25
    e0, n0, L0 = E[0]
    e1, n1, L1 = E[1]
    e2, n2, L2 = E[2]
    T0 = (R[1][0] - e0[0] * R1s, R[1][1] - e0[1] * R1s)
    T1 = (R[1][0] + e1[0] * R1s, R[1][1] + e1[1] * R1s)
    T2 = (R[2][0] - e1[0] * R2s, R[2][1] - e1[1] * R2s)
    T3 = (R[2][0] + e2[0] * R2s, R[2][1] + e2[1] * R2s)
    _face(m, lod, b, r, R[0], T0, E[0], 0, Z1, FL, GT, False)
    _face(m, lod, b, r, T1, j1, E[1], 1, Z1, FL, GT, True)
    _face(m, lod, b, r, j1, T2, E[1], 1, ZE, FL[:3], GT, False)
    _face(m, lod, b, r, T3, R[3], E[2], 2, ZE, FL[:3], GT, False)
    _face(m, lod, b, r, R[3], j3, E[3], 3, Z1, FL, GT, False)
    _face(m, lod, b, r, j3, R[0], E[3], 3, Z1, FL, GT, False)
    wcut = Wall(j1, j3, Z0, Z1)
    m.wall("plaster", wcut, color=PLASTER)

    # rounded balcony stacks: south corner (full height), east corner (lower)
    _stack(m, lod, _corner_geom(R[1], (-e0[0], -e0[1]), e1, n0, n1, R1s, GT), Z0, Z1, FL, 1.15, 2.7, seg)
    _stack(m, lod, _corner_geom(R[2], (-e1[0], -e1[1]), e2, n1, n2, R2s, GT), Z0, ZE, FL[:3], .95, 1.9, seg)
    # rainwater downpipes at the facade joints, as in the photos
    for P, nrm, zt in [(T0, n0, Z1), (T1, n1, Z1), (T2, n1, ZE)]:
        x, y = P[0] + nrm[0] * .09, P[1] + nrm[1] * .09
        m.tube("metal", [(x, y, zt - .1), (x, y, ZG)], .05, sides=6, color=METAL)

    # parapets + coping, roof decks, hip roof
    m.polygon("roof_bitumen", west, Z1 - .55, color="#6f6a63")
    m.polygon("roof_bitumen", east, ZE - .6, color="#6f6a63")
    for p, q, zt in [(R[0], R[1], Z1), (R[1], j1, Z1), (j1, j3, Z1), (j3, R[0], Z1),
                     (j1, R[2], ZE), (R[2], R[3], ZE), (R[3], j3, ZE)]:
        w = Wall(p, q, zt, zt + .32)
        # closed box, not a single-sided wall: inner face must render from above
        m.block("plaster", w, 0, 0, w.L, .32, -.16, .0, color=PLASTER)
        m.block("concrete", w, 0, .24, w.L, .14, -.2, .12, color=COPING)
    _hiproof(m, lod, east, ZE, E)

    # maroon stripe at the roof step, mid SE facade
    w1 = Wall(R[1], R[2], GT, Z1)
    if lod == 0:
        m.block("metal", w1, 20.2, 0, .7, Z1 - GT, -.02, .05, color=MAROON)
    else:
        m.panel("flat", w1, 20.2, 0, .7, Z1 - GT, .02, MAROON)

    _terrace(m, lod, R, E, ZG)