"""Св. София (St. Sophia) - restored early-Christian brick basilica, 5th c. / 1960s.

Cruciform brick basilica on a low stone platform inside a fenced
archaeological site: wide west facade with a central portal (wooden door,
fanlight, brick fan archivolt), three round-arched windows above it, two
side-aisle wings with arched doors, oculi and windows; two storeys of
round-arched windows along the flanks, a green gable roof over the naos,
lower mono-pitch roofs over the west wings, a low choir with a
semi-circular apse and conical roof, and the octagonal pyramid with an
iron cross over the crossing. Muted terracotta brick, lime-white trim.

Params: wall_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground

# ---- colours (muted terracotta brick, sun-faded)
BRICK = "#ab6a50"       # main brickwork
ARCH = "#bd7d5f"        # relieving archivolts, lighter brick
TRIM = "#ece7da"        # lime-white frames, lattice
SILL = "#c9c2b2"
PATCH = "#b57f63"       # plaster repair patches
GLASS = "#2e3236"
ROOF = "#4f7a62"        # green metal roofs
ROOF2 = "#47705a"
PLAT = "#b3ab99"        # platform stone
WALL_C = "#9a917f"      # perimeter wall
WOOD = "#6a4f33"
WOOD2 = "#54402a"
IRON = "#3a3a3c"

# ---- plan frame: local (u east along the nave, v north), origin C
C = np.array([3525.0, 2113.2])
_ANG = math.radians(-10.0)
A = np.array([math.cos(_ANG), math.sin(_ANG)])
Bv = np.array([-A[1], A[0]])


def L2W(u, v):
    p = C + A * u + Bv * v
    return (float(p[0]), float(p[1]))


# ---- masses (metres above ground level zg)
NU0, NU1, NV = -11.8, 6.2, 5.8          # naos
EAVE, RIDGE = 11.35, 14.45              # naos roof
WU0, WU1 = -11.8, -6.0                  # west wings
WV0, WV1 = 5.8, 11.6
WTOP = 8.9                              # wing wall top
CU0, CU1, CV = 6.2, 9.6, 4.3            # choir
CTOP, CRIDGE = 9.7, 11.6
APSE_U, APSE_R, APSE_T = 9.6, 3.4, 9.7
CONE_T = 12.2
PYR_U, PYR_R, PYR_B, PYR_T = 4.6, 2.6, 13.0, 15.41
PLAT_U0, PLAT_U1, PLAT_V = -14.4, 13.6, 11.9


def _tint(c, f):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def _band(m, w, uc, vs, ri, ro, n0, n1, color, mat="brick", segs=8):
    """Half-annulus (arch band) springing at (uc, vs) on the wall plane."""
    P = []
    for k in range(segs + 1):
        a = math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        P.append(((uc + ri * ca, vs + ri * sa), (uc + ro * ca, vs + ro * sa)))
    for k in range(segs):
        (i0, o0), (i1, o1) = P[k], P[k + 1]
        m.quad(mat, w.at(*i0, n1), w.at(*o0, n1), w.at(*o1, n1), w.at(*i1, n1), color)
        m.quad(mat, w.at(*o0, n0), w.at(*o0, n1), w.at(*o1, n1), w.at(*o1, n0), _tint(color, .9))
        m.quad(mat, w.at(*i1, n0), w.at(*i1, n1), w.at(*i0, n1), w.at(*i0, n0), _tint(color, .82))


def _fan(m, w, uc, vc, r, n, color, mat="glass", segs=8, half=False):
    """Disc (or half-disc over an arch head) lying on the wall plane, winding
    matched to the wall normal so it is never back-face culled."""
    a0 = 0.0
    a1 = math.pi / segs if half else 2 * math.pi / segs
    c = np.array(w.at(uc, vc, n))
    p0 = np.array(w.at(uc + r * math.cos(a0), vc + r * math.sin(a0), n))
    p1 = np.array(w.at(uc + r * math.cos(a1), vc + r * math.sin(a1), n))
    flip = float(np.cross(p0 - c, p1 - c)[:2] @ np.array(w.n)) < 0
    for k in range(segs):
        b0, b1 = a0 + (math.pi if half else 2 * math.pi) * k / segs, a0 + (math.pi if half else 2 * math.pi) * (k + 1) / segs
        q0 = np.array(w.at(uc + r * math.cos(b0), vc + r * math.sin(b0), n))
        q1 = np.array(w.at(uc + r * math.cos(b1), vc + r * math.sin(b1), n))
        m.tri(mat, [c, q1, q0] if flip else [c, q0, q1], None, color)


def _hdisc(m, w, uc, vs, r, n, color, mat="glass", segs=8):
    _fan(m, w, uc, vs, r, n, color, mat, segs, half=True)


def _disc(m, w, uc, vc, r, n, color, mat="glass", segs=10):
    _fan(m, w, uc, vc, r, n, color, mat, segs, half=False)


def _spoke(m, w, uc, vc, a0, a1, r0, r1, t, n, color, mat="plastic"):
    m.quad(mat, w.at(uc + r0 * math.cos(a0 - t), vc + r0 * math.sin(a0 - t), n),
           w.at(uc + r1 * math.cos(a0 - t), vc + r1 * math.sin(a0 - t), n),
           w.at(uc + r1 * math.cos(a1 + t), vc + r1 * math.sin(a1 + t), n),
           w.at(uc + r0 * math.cos(a1 + t), vc + r0 * math.sin(a1 + t), n), color)


def _upq(m, mat, pts, col):
    """Quad with the winding fixed so its normal points up."""
    p = np.array(pts)
    if np.cross(p[1] - p[0], p[2] - p[1])[2] < 0:
        p = p[::-1]
    m.quad(mat, *p, col)


def build(b, m, lod, r, P):
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    bc = P.get("wall_color") or BRICK
    ac = P.get("accent") or TRIM

    # ---------------------------------------------------------------- lod 2
    if lod == 2:
        m.prism("flat", [L2W(PLAT_U0, -PLAT_V), L2W(PLAT_U1, -PLAT_V), L2W(PLAT_U1, PLAT_V), L2W(PLAT_U0, PLAT_V)],
                z0, Z(.45), color=PLAT)
        for s in (-1, 1):
            m.prism("flat", [L2W(WU0, s * WV0), L2W(WU1, s * WV0), L2W(WU1, s * WV1), L2W(WU0, s * WV1)],
                    z0, Z(WTOP), color=bc)
        m.prism("flat", [L2W(NU0, -NV), L2W(NU1, -NV), L2W(NU1, NV), L2W(NU0, NV)], z0, Z(EAVE), color=bc)
        m.prism("flat", [L2W(CU0, -CV), L2W(CU1, -CV), L2W(CU1, CV), L2W(CU0, CV)], z0, Z(CTOP), color=bc)
        circ = [(APSE_U + APSE_R * math.cos(t), APSE_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
        m.prism("flat", [L2W(*p) for p in circ], z0, Z(APSE_T), color=bc)
        _upq(m, "flat", [(*L2W(NU0 - .2, -NV - .35), Z(EAVE)), (*L2W(NU1, -NV - .35), Z(EAVE)),
                         (*L2W(NU1, 0), Z(RIDGE)), (*L2W(NU0 - .2, 0), Z(RIDGE))], ROOF)
        _upq(m, "flat", [(*L2W(NU0 - .2, NV + .35), Z(EAVE)), (*L2W(NU1, NV + .35), Z(EAVE)),
                         (*L2W(NU1, 0), Z(RIDGE)), (*L2W(NU0 - .2, 0), Z(RIDGE))], ROOF)
        m.tri("flat", [(*L2W(NU0, NV), Z(EAVE)), (*L2W(NU0, -NV), Z(EAVE)), (*L2W(NU0, 0), Z(RIDGE))], None, bc)
        m.tri("flat", [(*L2W(NU1, -NV), Z(EAVE)), (*L2W(NU1, NV), Z(EAVE)), (*L2W(NU1, 0), Z(RIDGE))], None, bc)
        pyr = [(PYR_U + PYR_R * math.cos(t), PYR_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7, endpoint=False)]
        m.prism("flat", [L2W(*p) for p in pyr], Z(PYR_B), Z(PYR_T), top=False, color=ROOF)
        m.prism("flat", ring, z0, zg + .3, color=WALL_C)
        m.cover(b.id)
        return

    # ---------------------------------------------------------------- helpers
    walls = {}

    def mk(name, pu, pv, qu, qv, zt):
        w = Wall(L2W(pu, pv), L2W(qu, qv), z0, Z(zt))
        du, dv = qu - pu, qv - pv
        if abs(du) >= abs(dv):
            walls[name] = (w, pu, 1.0 if du > 0 else -1.0)
        else:
            walls[name] = (w, pv, 1.0 if dv > 0 else -1.0)
        return walls[name]

    def lu(name, uw):
        w, us, sg = walls[name]
        return (uw - us) * sg

    cuts = {}

    def archwin(name, uw, vh, wd, hrect, kind="win", lod_=None):
        """Round-arched opening at world-local u=uw, bottom vh above ground."""
        w, us, sg = walls[name]
        uc, v0 = lu(name, uw), gv + vh
        ar, vs = wd / 2, v0 + hrect
        cuts.setdefault(name, []).append(Opening(uc - ar, v0, wd, hrect + ar, .22))
        if (lod_ if lod_ is not None else lod) >= 2:
            return
        det = (lod_ if lod_ is not None else lod) == 0
        if kind == "door":
            m.panel("door", w, uc - ar + .05, v0 + .02, wd - .1, hrect - .02, -.10, WOOD)
            for s in (-1, 1):
                m.panel("door", w, uc + s * ar * .45 - ar * .32, v0 + hrect * .18, ar * .64, hrect * .55, -.085, WOOD2)
                m.panel("door", w, uc + s * ar * .45 - ar * .32, v0 + hrect * .78, ar * .64, hrect * .18, -.085, WOOD2)
            _hdisc(m, w, uc, vs, ar - .05, -.10, _tint(GLASS, 1.15))
            if det:
                for k in range(1, 6):
                    a = math.pi * k / 6
                    _spoke(m, w, uc, vs, a, a, .06, ar - .06, .035, -.06, TRIM)
                _spoke(m, w, uc, vs, 0, math.pi, .06, ar - .06, .03, -.06, TRIM)
        else:
            m.panel("glass", w, uc - ar + .03, v0 + .03, wd - .06, hrect - .02, -.10, GLASS)
            _hdisc(m, w, uc, vs, ar - .04, -.10, _tint(GLASS, 1.2))
            if det:
                # dense white square lattice, clipped to the arch head
                gw = .042
                nc = max(2, int(round(wd / .22)))
                for k in range(1, nc):
                    dx = -wd / 2 + k * wd / nc
                    hh = hrect + math.sqrt(max(0.0, ar * ar - dx * dx)) - .06
                    m.block("plastic", w, uc + dx - gw / 2, v0 + .04, gw, hh, -.08, -.05, TRIM)
                nr = max(2, int(round((hrect + ar) / .22)))
                for k in range(1, nr):
                    zz = v0 + .04 + k * (hrect + ar - .12) / nr
                    du = ar if zz <= vs else math.sqrt(max(0.0, ar * ar - (zz - vs) ** 2))
                    if du > .08:
                        m.block("plastic", w, uc - du + .05, zz - gw / 2, 2 * du - .10, gw, -.08, -.05, TRIM)
                # spandrel bricks rebuilt over the corners of the rectangular cut
                s = ar / 3.5
                for ix in range(4):
                    for iz in range(4):
                        cx, cy = uc - ar + (ix + .5) * (2 * ar / 4), vs + (iz + .5) * (ar / 4)
                        if (cx - uc) ** 2 + (cy - vs) ** 2 > (ar + .02) ** 2:
                            m.block("brick", w, cx - s * .62, cy - s * .62, s * 1.24, s * 1.24, 0, .02,
                                    _tint(bc, r.uniform(.94, 1.06)))
        if det:
            _band(m, w, uc, vs, ar + .02, ar + (.30 if kind == "portal" else .26), 0, .06 if kind == "win" else .09,
                  ARCH, "brick", segs=8)
        m.block("stone", w, uc - ar - .09, v0 - .10, wd + .18, .10, 0, .11, SILL)

    def oculus(name, uw, vh, rr):
        """Surface-mounted round window on the wall face."""
        if lod >= 1:
            return
        w, us, sg = walls[name]
        uc, vc = lu(name, uw), gv + vh
        _disc(m, w, uc, vc, rr + .13, .02, TRIM, "plaster")
        _disc(m, w, uc, vc, rr, .045, GLASS)
        for k in range(6):
            a = math.pi * k / 6 + .26
            _spoke(m, w, uc, vc, a, a, .05, rr - .02, .05, .065, TRIM)

    def surfarch(w, uc, v0, wd, hrect):
        """Surface-mounted arched window (gable wall)."""
        ar, vs = wd / 2, v0 + hrect
        m.panel("glass", w, uc - ar, v0, wd, hrect, .02, GLASS)
        _hdisc(m, w, uc, vs, ar - .02, .02, GLASS)
        m.block("plaster", w, uc - ar - .09, v0 - .02, .09, hrect + .02, .02, .07, TRIM)
        m.block("plaster", w, uc + ar, v0 - .02, .09, hrect + .02, .02, .07, TRIM)
        m.block("plaster", w, uc - ar - .09, v0 - .10, wd + .18, .08, .02, .09, SILL)
        _band(m, w, uc, vs, ar + .01, ar + .14, .02, .07, TRIM, "plaster", segs=7)

    # ---------------------------------------------------------------- walls
    mk("ns_s", NU0, -NV, NU1, -NV, EAVE)
    mk("ns_n", NU1, NV, NU0, NV, EAVE)
    mk("ne", NU1, -NV, NU1, NV, EAVE)                       # naos east, plain
    mk("ws", NU0, -NV, NU0, -WV1, WTOP)                     # west facade, south wing
    mk("wn", NU0, WV1, NU0, NV, WTOP)                       # west facade, north wing
    mk("wl", NU0, NV, NU0, -NV, 10.35)                      # west facade, naos below mid band
    mk("wm", NU0, NV, NU0, -NV, EAVE)                       # west facade, mid band (plain)
    mk("so", WU0, -WV1, WU1, -WV1, WTOP)                    # south arm outer
    mk("no", WU1, WV1, WU0, WV1, WTOP)                      # north arm outer
    mk("se", WU1, -WV1, WU1, -NV, WTOP)                     # arm inner east walls (plain)
    mk("ne2", WU1, NV, WU1, WV1, WTOP)
    mk("cs", CU0, -CV, CU1, -CV, CTOP)                      # choir (plain)
    mk("cn", CU1, CV, CU0, CV, CTOP)

    # gable virtual walls (surface detail only)
    wg = Wall(L2W(NU0, NV), L2W(NU0, -NV), Z(EAVE), Z(RIDGE) + .02)     # west gable, faces west
    ge = Wall(L2W(NU1, -NV), L2W(NU1, NV), Z(EAVE), Z(RIDGE) + .02)     # east gable, faces east

    # ---- west facade openings
    for uw in (-3.4, 0.0, 3.4):                             # mid-storey arched windows
        archwin("wl", uw, 5.6, 1.5, 3.85)
    archwin("wl", 0.0, .45, 2.9, 2.95, kind="portal")       # central portal
    for nm, uw in (("ws", -6.6), ("wn", 6.6)):              # wing doors
        archwin(nm, uw, .45, 1.15, 2.3, kind="door")
    for nm, uw in (("ws", -10.1), ("wn", 10.1)):            # wing windows
        archwin(nm, uw, 1.3, 1.1, 1.5)
    oculus("ws", -6.6, 6.2, .42)
    oculus("wn", 6.6, 6.2, .42)

    # ---- flank openings
    for nm in ("ns_s", "ns_n"):
        for uw in (-4.6, -1.8, 1.0):
            archwin(nm, uw, 1.5, 1.25, 2.3)
        for uw in (-4.3, -0.9, 2.5):
            archwin(nm, uw, 7.6, 1.15, 1.9)
    archwin("ns_s", 4.3, .45, 1.1, 2.5, kind="door")        # south side door
    archwin("ns_n", 4.3, 1.5, 1.1, 2.3)                     # north 4th window
    oculus("ns_s", 5.4, 6.2, .45)
    oculus("ns_n", 5.4, 6.2, .45)
    for nm in ("so", "no"):
        archwin(nm, -8.9, 1.7, 1.15, 2.1)

    # ---- gable + portal extras
    if lod == 0:
        surfarch(wg, 5.8, .40, 1.3, .9)                     # centre gable window
        surfarch(wg, 3.85, .35, 1.1, .85)                   # side gable windows
        surfarch(wg, 7.75, .35, 1.1, .85)
        # notice board right of the portal
        m.block("plaster", walls["wl"][0], lu("wl", -2.15) - .4, gv + 1.5, .8, .65, .02, .05, "#f2efe6")
        m.block("plaster", walls["wl"][0], lu("wl", -2.15) - .46, gv + 1.44, .92, .10, .02, .06, "#8f887a")
        # brick teeth along the west gable rakes
        for (ra, rb) in (((0.0, 0.0), (5.8, RIDGE - EAVE)), ((11.6, 0.0), (5.8, RIDGE - EAVE))):
            for k in range(10):
                t = .07 + .86 * k / 9
                u, v = ra[0] + (rb[0] - ra[0]) * t, ra[1] + (rb[1] - ra[1]) * t
                m.block("brick", wg, u - .07, max(0.0, v - .04), .14, .17, 0, .06, _tint(ARCH, 1.02))
        # east gable oculus
        _disc(m, ge, 5.8, 12.2 - EAVE, .63, .02, TRIM, "plaster")
        _disc(m, ge, 5.8, 12.2 - EAVE, .5, .045, GLASS)

    # ---- build the walls
    for nm, (w, us, sg) in walls.items():
        m.wall("brick", w, cuts.get(nm, ()), color=_tint(bc, r.uniform(.97, 1.03)))
        m.block("brick", w, 0, 0, w.L, gv + .5, 0, .04, _tint(bc, .88))       # plinth band
    m.block("plaster", walls["wm"][0], 0, 0, walls["wm"][0].L, .14, 0, .07, TRIM)   # string course

    # plaster repair patches
    if lod == 0:
        for nm, uws, zhs in (("ns_s", (-7.5, 2.2), (2.2, 8.4)), ("ns_n", (-6.0, 3.5), (3.0, 7.2)),
                             ("wl", (-4.9,), (6.0,)), ("so", (-4.5,), (3.0,))):
            w = walls[nm][0]
            for uw, zh in zip(uws, zhs):
                u, v = lu(nm, uw), gv + zh
                pw, ph = r.uniform(.9, 1.7), r.uniform(.5, 1.0)
                m.quad("plaster", w.at(u - pw / 2, v - ph / 2, .015), w.at(u + pw / 2, v - ph / 2, .015),
                       w.at(u + pw / 2, v + ph / 2, .015), w.at(u - pw / 2, v + ph / 2, .015), PATCH)

    # gable triangles (wound to face outward)
    m.tri("brick", [(*L2W(NU0, NV), Z(EAVE)), (*L2W(NU0, -NV), Z(EAVE)), (*L2W(NU0, 0), Z(RIDGE))], None, _tint(bc, 1.0))
    m.tri("brick", [(*L2W(NU1, -NV), Z(EAVE)), (*L2W(NU1, NV), Z(EAVE)), (*L2W(NU1, 0), Z(RIDGE))], None, _tint(bc, .98))

    # ---------------------------------------------------------------- roofs
    ov = .35
    for s, col in ((-1, ROOF), (1, ROOF2)):
        _upq(m, "roof_metal", [(*L2W(NU0 - .25, s * (NV + ov)), Z(EAVE)), (*L2W(NU1 + .05, s * (NV + ov)), Z(EAVE)),
                               (*L2W(NU1 + .05, 0), Z(RIDGE)), (*L2W(NU0 - .25, 0), Z(RIDGE))], col)
    for s, col in ((-1, ROOF), (1, ROOF2)):
        _upq(m, "roof_metal", [(*L2W(CU0 - .2, s * (CV + .25)), Z(CTOP)), (*L2W(CU1 + .25, s * (CV + .25)), Z(CTOP)),
                               (*L2W(CU1 + .25, 0), Z(CRIDGE)), (*L2W(CU0 - .2, 0), Z(CRIDGE))], col)
    for s in (-1, 1):                                        # wing mono-pitch roofs
        v0, v1 = s * (WV0 - .1), s * (WV1 + .15)
        _upq(m, "roof_metal", [(*L2W(WU0 - .25, v0), Z(WTOP)), (*L2W(WU1 + .1, v0), Z(WTOP + 1.0)),
                               (*L2W(WU1 + .1, v1), Z(WTOP + 1.0)), (*L2W(WU0 - .25, v1), Z(WTOP))], ROOF)

    # apse + choir shoulder
    circ = [(APSE_U + APSE_R * math.cos(t), APSE_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    m.prism("brick", [L2W(*p) for p in circ], z0, Z(APSE_T), top=False, color=_tint(bc, .99))
    for s in (-1, 1):
        pts = [(*L2W(CU1, s * APSE_R), z0), (*L2W(CU1, s * CV), z0),
               (*L2W(CU1, s * CV), Z(CTOP)), (*L2W(CU1, s * APSE_R), Z(CTOP))]
        m.quad("brick", *(pts[::-1] if s < 0 else pts), _tint(bc, .99))
    if lod < 2:
        m.revolve("roof_metal", [(APSE_R + .18, 0), (2.1, 1.3), (.9, 2.0), (.02, CONE_T - APSE_T)],
                  (*L2W(APSE_U, 0), Z(APSE_T)), sides=10, color=ROOF, smooth=False)
        # crossing drum + pyramid + iron cross, rising clear of the naos roof
        drum = [(PYR_U + 2.35 * math.cos(t), 2.35 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
        m.prism("brick", [L2W(*p) for p in drum], Z(12.4), Z(14.35), color=_tint(bc, .97))
        m.revolve("roof_metal", [(2.55, 0), (1.95, 1.0), (1.05, 1.75), (.02, 2.0)],
                  (*L2W(PYR_U, 0), Z(14.35)), sides=8, color=ROOF, smooth=False)
        cx, cy = L2W(PYR_U, 0)
        m.tube("metal_dark", [(cx, cy, Z(16.3)), (cx, cy, Z(17.35))], .045, 6, IRON)
        m.tube("metal_dark", [(cx - .26, cy, Z(16.95)), (cx + .26, cy, Z(16.95))], .035, 6, IRON)

    # ---------------------------------------------------------------- platform
    plat = Polygon([L2W(PLAT_U0, -PLAT_V), L2W(PLAT_U1, -PLAT_V), L2W(PLAT_U1, PLAT_V), L2W(PLAT_U0, PLAT_V)])
    site = Polygon(ring).buffer(-.3)
    cl = plat.intersection(site)
    if not cl.is_empty:
        g = cl if cl.geom_type == "Polygon" else max(cl.geoms, key=lambda p: p.area)
        m.prism("stone", list(g.exterior.coords)[:-1], z0, Z(.45), color=PLAT)
    if lod == 0:
        for du_, top in ((-.5, .30), (-1.1, .15)):            # two west steps
            cu, cvv = L2W(PLAT_U0 + du_, 0)
            h = Z(top) - z0
            m.box("stone", (cu, cvv, z0 + h / 2), (1.0, 11.0, h), math.degrees(_ANG), _tint(PLAT, 1.03))

    # ---------------------------------------------------------------- perimeter wall of the site
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        zt = ground(mx, my) + .42
        w = Wall(p, q, z0, zt)
        m.wall("concrete", w, (), color=WALL_C)
        d = np.array(q) - np.array(p)
        L = float(np.hypot(*d)) or 1.0
        inw = -np.array([d[1], -d[0]]) / L * .35              # inwards
        m.quad("concrete", (*p, zt), (*q, zt),
               (q[0] + inw[0], q[1] + inw[1], zt), (p[0] + inw[0], p[1] + inw[1], zt), _tint(WALL_C, .92))

    m.cover(b.id)