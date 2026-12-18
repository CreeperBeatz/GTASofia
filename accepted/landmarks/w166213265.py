"""Гръцка църква "Св. вмчк Георги Победоносец" (Greek St. George Church), бул. Македония 11.

Small one-storey Bulgarian-revival church from the early 1900s: cream scored-plaster
nave 17.9 x 10.9 m with a round apse at the east end, steep dark gable roof with
dentiled raking cornices, a three-arch exposed-red-brick portico on six white columns
at the west entrance (teal-painted porch ceiling, three cream gables), tall arched
windows with white architraves and pilasters between, round window and diamond relief
on the front gable, a small bell turret with a curved pediment and red cap on the
ridge, brick chimney.

Params: wall_color, accent (trim), roof_color, height."""
import math
import numpy as np
from mapbox_earcut import triangulate_float64
from shapely.geometry import Polygon
from ks import Mesh, Wall

# ---- colours (muted, sun-faded; sampled from the photos) ----
WALL = "#dcd0a2"       # butter-cream plaster
LINE = "#cec294"       # score joint (slightly darker than the wall)
PIL = "#e3d7ab"        # pilaster shafts, a touch lighter
TRIM = "#efe9d9"       # white mouldings
BRICK = "#a85c3e"      # exposed red brick
BRICK2 = "#8f4c34"     # brick in shadow (arch soffits)
TILE = "#9d5640"       # portico roof tiles
ROOF = "#4e4f48"       # main roof: dark charcoal
GLASS = "#39424a"
DARK = "#2c333a"
DOOR = "#4a3524"
TEAL = "#3d7a76"       # porch ceiling
PLINTH = "#aca493"
POD = "#a9a294"        # podium concrete
CAP = "#a54a35"        # turret cap
NICHE = "#2e2a25"
STEPB = "#96684c"      # brick steps
CHIM = "#9c6a4e"

# portico geometry (metres above ground floor zg, local frame: u along the nave from
# the entrance end, v across; the apse sits at u = LU)
PD = 2.62              # front face of the portico, out from the facade
UF = -PD               # front plane
UT = 0.42              # thickness of the brick front
FLR = 0.45             # porch floor over the podium
COLV = (-4.91, -1.56, -1.04, 1.04, 1.56, 4.91)      # column offsets from vc
OPEN = ((-3.40, 1.10, 2.60), (0.0, 1.30, 2.60), (3.40, 1.10, 2.60))  # (dv, R, springing)


def _epoly(m, mat, rings, to3, nrm, color):
    """Triangulated flat face: rings of 2D points mapped by to3(x, y) -> 3D, normal ~nrm."""
    rings = [np.asarray(r, float)[:, :2] for r in rings if len(r) > 2]
    nrm = np.asarray(nrm, float)
    if nrm.shape == (2,):
        nrm = [nrm[0], nrm[1], 0.0]
    if not rings:
        return
    v = np.concatenate(rings)
    idx = triangulate_float64(v, np.cumsum([len(r_) for r_ in rings]).astype(np.uint32))
    P = np.array([to3(x, y) for x, y in v])[idx].reshape(-1, 3, 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    if np.dot(n.sum(0), nrm) < 0:
        P = P[:, ::-1]
    m.tri(mat, P, None, color)


def _arch(cu, z0, zs, R, n=9):
    """Arch-topped opening polygon in (s, z): jambs up to the springing, semicircle."""
    pts = [(cu - R, z0), (cu - R, zs)]
    pts += [(cu + R * math.cos(t), zs + R * math.sin(t)) for t in np.linspace(math.pi, 0, n + 1)]
    pts.append((cu + R, z0))
    return pts


def _disc(c, R, n=16, a0=0.0):
    return [(c[0] + R * math.cos(a0 + 2 * math.pi * i / n), c[1] + R * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def _band(m, mat, c, r0, r1, to3, nrm, a0=0.0, a1=math.pi, n=12, color=None):
    """Annulus band (arch ring / oculus frame) as quads."""
    for i in range(n):
        t0 = a0 + (a1 - a0) * i / n
        t1 = a0 + (a1 - a0) * (i + 1) / n
        p = lambda r, t: to3(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
        m.quad(mat, p(r1, t0), p(r0, t0), p(r0, t1), p(r1, t1), color)


def _reveal(m, mat, ring2, to3, nrm, depth, color):
    """Jamb/soffit band from the face ring inwards (against nrm), facing the hole axis."""
    ring2 = np.asarray(ring2, float)[:, :2]
    c2 = ring2.mean(0)
    for (x0, y0), (x1, y1) in zip(ring2, np.roll(ring2, -1, 0)):
        a = np.array(to3(x0, y0)); b = np.array(to3(x1, y1))
        d = np.array(nrm) * depth
        ctr = np.array(to3(*c2)) + d * .5
        mid = (a + b) * .5
        q = np.cross(b - a, d)
        if np.dot(q, ctr - mid) < 0:
            m.quad(mat, a, a + d, b + d, b, color)
        else:
            m.quad(mat, a, b, b + d, a + d, color)


def _barge(m, mat, ub, v0, z0, v1, z1, dentils, color, sgn):
    """Raking cornice along a gable edge, outer face at u=ub. Pass v0/v1 so that
    v1 > v0 for west-facing (sgn=-1) rakes and v1 < v0 for east-facing ones."""
    a = np.array([ub, v0, z0]); b = np.array([ub, v1, z1])
    up = np.array([0, 0, .30]); inn = np.array([sgn * .24, 0, .13])
    m.quad(mat, a, a + up, b + up, b, color)                      # outer face
    m.quad(mat, a, a + inn, b + inn, b, color)                    # soffit under it
    if dentils:
        n = max(3, int(np.hypot(v1 - v0, z1 - z0) / .45))
        for i in range(n):
            p = a + (b - a) * ((i + .5) / n)
            q = np.array([ub, p[1] - .08, p[2] - .13]); r = np.array([ub, p[1] + .08, p[2] - .13])
            t = np.array([ub, p[1] + .08, p[2]]); s = np.array([ub, p[1] - .08, p[2]])
            if sgn > 0:
                m.quad(mat, q, s, t, r, color)                    # dentil front
            else:
                m.quad(mat, q, r, t, s, color)
            m.quad(mat, q, r, r + np.array([sgn * .10, 0, 0]), q + np.array([sgn * .10, 0, 0]), color)


def _ashlar(m, a, b, zs, color=LINE, tick_h=0.55):
    """Scored plaster: horizontal grooves + staggered vertical joints. a, b are 2D
    points on the offset plane, ordered so (b-a) turned -90 deg points outwards."""
    a = np.asarray(a[:2], float); b = np.asarray(b[:2], float)
    L = float(np.hypot(*(b - a)))
    d = (b - a) / L
    for i, z in enumerate(zs):
        m.quad("plaster", (a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + .035), (a[0], a[1], z + .035), color)
        t = .55 + (i % 2) * .55
        while t < L - .35:
            c = a + d * t; p = c - d * .016; q = c + d * .016
            m.quad("plaster", (p[0], p[1], z), (q[0], q[1], z), (q[0], q[1], z + tick_h), (p[0], p[1], z + tick_h), color)
            t += 1.1


def _column(m, u, v, z, lod):
    sides = 12 if lod == 0 else 6
    m.revolve("plaster" if lod == 0 else "flat",
              [(0.27, 0), (0.27, .10), (0.20, .18), (0.185, 2.30), (0.235, 2.38), (0.235, 2.50)],
              (u, v, z), sides=sides, color=TRIM)
    m.box("plaster" if lod == 0 else "flat", (u, v, z + 2.57), (.52, .52, .14), 0, TRIM)
    m.box("plaster" if lod == 0 else "flat", (u, v, z + .05), (.56, .56, .10), 0, "#d8d2c2")


def _shade(hexcol, d):
    v = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(max(0.0, min(1.0, c + d)) for c in v)


def _frame(b):
    """Local (u, v) frame: u from the entrance end towards the apse, origin at the corner."""
    pr = np.asarray(b.ring, float)[:, :2]
    rc = np.asarray(list(Polygon(pr).minimum_rotated_rectangle.exterior.coords)[:-1])
    e = np.diff(np.vstack([rc, rc[:1]]), axis=0); el = np.hypot(*e.T)
    u = e[el.argmax()] / el.max()
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    pu, pv = pr @ u, pr @ v
    if (pu > pu.max() - 1.0).sum() < 2:                # apse bulge at the wrong end: flip
        u, v = -u, np.array([u[0], -u[1]])
        if v[1] < 0:
            v = -v
        pu, pv = pr @ u, pr @ v
    lu, lv = pu - pu.min(), pv - pv.min()
    O = pu.min() * u + pv.min() * v                    # world point of local (0, 0)
    return (O, u, v), np.column_stack([lu, lv])


# ===================================================================== lod 2: far mass
def _lod2(mt, G):
    ring, bulge, LU, Wd, vc, Ra, Cv = G["ring"], G["bulge"], G["LU"], G["Wd"], G["vc"], G["Ra"], G["Cv"]
    Z0, ZG, ZE, RID = G["Z0"], G["ZG"], G["ZE"], G["RID"]
    wc, rc = G["wc"], G["rc"]
    m = mt
    m.prism("flat", ring, Z0, ZE, [], top=False, color=wc)
    m.quad("flat", (-.70, -.52, ZE - .10), (LU + .16, -.52, ZE - .10), (LU + .16, vc, RID), (-.70, vc, RID), rc)
    m.quad("flat", (LU + .16, Wd + .52, ZE - .10), (-.70, Wd + .52, ZE - .10), (-.70, vc, RID), (LU + .16, vc, RID), rc)
    m.tri("flat", [(0, 0, ZE), (0, vc, RID), (0, Wd, ZE)], None, wc)
    m.tri("flat", [(LU, Wd, ZE), (LU, vc, RID), (LU, 0, ZE)], None, wc)
    if bulge:
        m.prism("flat", bulge, Z0, ZG + 5.7, [], top=False, color=wc)
        m.revolve("flat", [(Ra + .1, 5.7), (Ra * .5, 7.0), (.05, 7.45)], (G["Cu"], Cv, ZG), sides=6, color=rc)
    m.box("flat", (-PD / 2 - .1, vc, (Z0 + ZG + 4.9) / 2), (PD + .5, Wd - .3, ZG + 4.9 - Z0), 0, G["bc"])
    for dv, R, _ in OPEN:
        m.tri("flat", [(UF - .06, vc + dv - R - .3, ZG + 4.85), (UF - .06, vc + dv + R + .3, ZG + 4.85),
                       (UF - .06, vc + dv, ZG + 6.1)], None, wc)
    m.box("flat", (.62, vc, ZG + 10.6), (1.16, 1.0, 1.6), 0, wc)
    m.box("flat", (.62, vc, ZG + 11.85), (.9, .8, .9), 0, G["cc"])
    m.box("flat", (15.4, vc, ZG + 9.7), (.74, .54, 2.4), 0, CHIM)


# ===================================================================== lod 1: near mass
def _lod1(mt, G):
    ring, bulge, LU, Wd, vc, Ra, Cv = G["ring"], G["bulge"], G["LU"], G["Wd"], G["vc"], G["Ra"], G["Cv"]
    Z0, ZG, ZE, RID = G["Z0"], G["ZG"], G["ZE"], G["RID"]
    wc, rc, bc, cc = G["wc"], G["rc"], G["bc"], G["cc"]
    m = mt
    m.prism("flat", ring, Z0, ZE, [], top=False, color=wc)
    m.quad("flat", (-.70, -.52, ZE - .10), (LU + .16, -.52, ZE - .10), (LU + .16, vc, RID), (-.70, vc, RID), rc)
    m.quad("flat", (LU + .16, Wd + .52, ZE - .10), (-.70, Wd + .52, ZE - .10), (-.70, vc, RID), (LU + .16, vc, RID), rc)
    m.tri("flat", [(0, 0, ZE), (0, vc, RID), (0, Wd, ZE)], None, wc)
    m.tri("flat", [(LU, Wd, ZE), (LU, vc, RID), (LU, 0, ZE)], None, wc)
    m.box("flat", (LU / 2, vc, RID + .04), (LU + 1.24, .26, .14), 0, rc)
    # side windows: dark arched panels
    for sgn in (-1, 1):
        for k in range(5):
            cu = 2.05 + 3.2 * k
            pts = _arch(cu, ZG + 1.15, ZG + 3.05, .575, 6)
            _epoly(m, "flat", [pts], lambda x, y, s=sgn: (x, (0 if s < 0 else Wd) + s * .03, y), (0, sgn, 0), G["gc"])
    # apse + dome
    if bulge:
        m.prism("flat", bulge, Z0, ZG + 5.7, [], top=False, color=wc)
        m.revolve("flat", [(Ra + .14, ZG + 5.5), (Ra + .14, ZG + 5.72)], (G["Cu"], Cv, 0), sides=10, color=G["ac"])
        m.revolve("flat", [(Ra + .10, ZG + 5.72), (Ra * .85, ZG + 6.3), (Ra * .55, ZG + 6.9), (Ra * .25, ZG + 7.3),
                           (.03, ZG + 7.5)], (G["Cu"], Cv, 0), sides=10, color=rc)
    # portico: brick front with three arches, gables, roof, columns
    outer = [(0.15, ZG + FLR - .05), (0.15, ZG + 4.62), (Wd - .15, ZG + 4.62), (Wd - .15, ZG + FLR - .05)]
    holes = [_arch(vc + dv, ZG + FLR - .02, ZG + FLR + sp, R, 8) for dv, R, sp in OPEN]
    _epoly(m, "flat", [outer] + holes, lambda x, y: (UF, x, y), (-1, 0, 0), bc)
    for h in holes:
        _reveal(m, "flat", h, lambda x, y: (UF, x, y), (-1, 0, 0), UT, cc)
    m.quad("flat", (UF - .2, 0.15, ZG + 4.88), (0.04, 0.15, ZG + 5.48), (0.04, Wd - .15, ZG + 5.48),
           (UF - .2, Wd - .15, ZG + 4.88), G["tc"])
    m.quad("flat", (-3.02, 0.15, ZG + 4.95), (0.04, 0.15, ZG + 5.55), (0.04, Wd - .15, ZG + 5.55),
           (-3.02, Wd - .15, ZG + 4.95), G["tlc"])
    for dv, R, sp in ((-3.40, 1.44, 2.60), (0.0, 1.72, 2.60), (3.40, 1.44, 2.60)):
        hgt = 6.05 if dv else 6.30
        m.tri("flat", [(UF - .06, vc + dv - R, ZG + 4.85), (UF - .06, vc + dv, ZG + hgt),
                       (UF - .06, vc + dv + R, ZG + 4.85)], None, wc)
    for cvv in COLV:
        _column(m, UF - .10, vc + cvv, ZG + FLR, 1)
    m.box("flat", (UF - .13, vc, ZG + 4.735), (.26, Wd - .3, .23), 0, G["ac"])
    # facade door + oculus
    _epoly(m, "flat", [_arch(vc, ZG + FLR, ZG + 2.50, .95, 6)], lambda x, y: (-.06, x, y), (-1, 0, 0), G["dc"])
    _epoly(m, "flat", [_disc((vc, ZG + 7.30), .58)], lambda x, y: (-.035, x, y), (-1, 0, 0), G["dc"])
    # turret, chimney, podium
    m.box("flat", (.62, vc, ZG + 9.55), (1.6, 1.4, .5), 0, wc)
    m.box("flat", (.62, vc, ZG + 10.55), (1.16, 1.0, 1.5), 0, wc)
    m.box("flat", (.62, vc, ZG + 11.9), (.9, .8, .9), 0, cc)
    m.box("flat", (15.4, vc, ZG + 9.7), (.74, .54, 2.4), 0, CHIM)
    m.box("flat", (-PD / 2 + .1, vc, (Z0 + ZG + FLR) / 2), (PD + .48, Wd - .1, ZG + FLR - Z0), 0, G["pc"])


# ===================================================================== lod 0: full detail
def _lod0(mt, G, r):
    ring, bulge, LU, Wd, vc, Ra, Cv = G["ring"], G["bulge"], G["LU"], G["Wd"], G["vc"], G["Ra"], G["Cv"]
    Z0, ZG, ZE, RID = G["Z0"], G["ZG"], G["ZE"], G["RID"]
    wc, ac, rc = G["wc"], G["ac"], G["rc"]
    m = mt
    # ---- body: rectangular nave + apse drum
    m.prism("plaster", ring, Z0, ZE, [], top=False, color=wc)
    if bulge:
        m.prism("plaster", bulge, Z0, ZG + 5.7, [], top=False, color=wc)
    # ---- scored plaster (ashlar) on the side walls and the gable above the portico
    SN = .022
    zs = [ZG + .70 + .55 * i for i in range(11)]
    _ashlar(m, (.05, -SN), (LU - .05, -SN), zs)
    _ashlar(m, (LU - .05, Wd + SN), (.05, Wd + SN), zs)
    _ashlar(m, (-SN, Wd - .05), (-SN, .05), [ZG + z for z in (5.05, 5.60, 6.15)])
    # ---- plinth, string course, eaves cornice
    ws = Wall((0, 0), (LU, 0), ZG, ZE + 1)
    wn = Wall((LU, Wd), (0, Wd), ZG, ZE + 1)
    for w in (ws, wn):
        m.block("plaster", w, .0, 0.0, LU, .5, .0, .07, PLINTH)
        m.block("plaster", w, .0, 4.35, LU, .22, .0, .10, ac)
        m.block("plaster", w, .0, ZE - .14 - ZG, LU, .30, .0, .12, ac)
    # ---- tall arched windows with architraves, and pilasters between
    for sgn, w in ((-1, ws), (1, wn)):
        f = (lambda x: x) if sgn < 0 else (lambda x: LU - x)
        at = (lambda x, y, n, w=w: w.at(x, y - ZG, n)) if sgn < 0 else (lambda x, y, n, w=w: w.at(LU - x, y - ZG, n))
        for k in range(5):
            cu = 2.05 + 3.2 * k
            _epoly(m, "glass", [_arch(cu, ZG + 1.15, ZG + 3.05, .575)], lambda x, y, at=at: at(x, y, .045), w.n, G["gc"])
            _band(m, "plaster", (cu, ZG + 3.05), .575, .75, lambda x, y, at=at: at(x, y, .075), w.n, color=ac)
            for u0, wd in ((min(f(cu - .75), f(cu - .575)), .175), (min(f(cu + .575), f(cu + .75)), .175)):
                m.block("plaster", w, u0, 1.10, wd, 1.95, .05, .10, ac)
            m.block("plaster", w, min(f(cu - .82), f(cu + .82)), 1.02, 1.64, .10, .04, .13, ac)
            m.block("plaster", w, min(f(cu - .09), f(cu + .09)), 3.62, .18, .26, .06, .12, ac)
        for k in range(6):
            cu = .45 + 3.2 * k
            u0 = min(f(cu - .26), f(cu + .26))
            m.block("plaster", w, u0, .50, .52, 3.69, .02, .09, PIL)
            m.block("plaster", w, min(f(cu - .30), f(cu + .30)), 4.19, .60, .16, .03, .12, ac)
            m.block("plaster", w, u0 - .04, .50, .60, .22, .02, .10, ac)
    # ---- west facade: door, side bays, oculus, diamond relief
    _epoly(m, "door", [_arch(vc, ZG + FLR, ZG + 2.50, .95)], lambda x, y: (-.06, x, y), (-1, 0, 0), G["dc"])
    _band(m, "plaster", (vc, ZG + 2.50), .95, 1.15, lambda x, y: (-.09, x, y), (-1, 0, 0), color=ac)
    for dv in (-1.05, 1.05):
        m.box("plaster", (-.08, vc + dv, (ZG + FLR + ZG + 2.50) / 2), (.06, .20, 2.50 - FLR), 0, ac)
    m.box("plaster", (-.09, vc, ZG + 2.50 + .95 + .10), (.08, .20, .26), 0, ac)
    for dv in (-3.40, 3.40):
        _epoly(m, "glass", [_arch(vc + dv, ZG + 1.15, ZG + 2.75, .5)], lambda x, y: (-.05, x, y), (-1, 0, 0), DARK)
        _band(m, "plaster", (vc + dv, ZG + 2.75), .5, .66, lambda x, y: (-.08, x, y), (-1, 0, 0), color=ac)
        for dv2 in (-.58, .58):
            m.box("plaster", (-.07, vc + dv + dv2, (ZG + 1.10 + ZG + 2.75) / 2), (.06, .16, 1.65), 0, ac)
        m.box("plaster", (-.075, vc + dv, ZG + 1.07), (.09, 1.44, .10), 0, ac)
    # oculus on the front gable
    _band(m, "plaster", (vc, ZG + 7.30), .60, .78, lambda x, y: (-.06, x, y), (-1, 0, 0),
          a0=0, a1=2 * math.pi, n=16, color=ac)
    _epoly(m, "glass", [_disc((vc, ZG + 7.30), .60)], lambda x, y: (-.04, x, y), (-1, 0, 0), DARK)
    m.box("plaster", (-.06, vc, ZG + 7.30), (.05, 1.20, .06), 0, ac)
    m.box("plaster", (-.06, vc, ZG + 7.30), (.05, .06, 1.20), 0, ac)
    # diamond relief
    dc = (2.90, ZG + 7.00); s = math.sqrt(.5)
    dia = lambda rad: [(dc[0] + rad * (s * a + s * b), dc[1] + rad * (s * a - s * b))
                       for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    _epoly(m, "plaster", [dia(.72)], lambda x, y: (-.05, x, y), (-1, 0, 0), ac)
    _epoly(m, "plaster", [dia(.55)], lambda x, y: (-.065, x, y), (-1, 0, 0), PIL)
    for sg in (1, -1):
        bar = [(dc[0] + sg * s * .55 - s * .04, dc[1] + sg * s * .55 + s * .04),
               (dc[0] - sg * s * .55 - s * .04, dc[1] - sg * s * .55 + s * .04),
               (dc[0] - sg * s * .55 + s * .04, dc[1] - sg * s * .55 - s * .04),
               (dc[0] + sg * s * .55 + s * .04, dc[1] + sg * s * .55 - s * .04)]
        _epoly(m, "plaster", [bar], lambda x, y: (-.08, x, y), (-1, 0, 0), ac)
    # ---- portico: brick front, arches, gables, porch, roof, columns
    outer = [(0.15, ZG + FLR - .05), (0.15, ZG + 4.62), (Wd - .15, ZG + 4.62), (Wd - .15, ZG + FLR - .05)]
    holes = [_arch(vc + dv, ZG + FLR - .02, ZG + FLR + sp, R, 10) for dv, R, sp in OPEN]
    _epoly(m, "brick", [outer] + holes, lambda x, y: (UF, x, y), (-1, 0, 0), G["bc"])
    for h in holes:
        _reveal(m, "brick", h, lambda x, y: (UF, x, y), (-1, 0, 0), UT, G["cc"])
    for dv, R, sp in OPEN:
        _band(m, "brick", (vc + dv, ZG + FLR + sp), R, R + .30, lambda x, y: (UF - .02, x, y), (-1, 0, 0), color=G["cc"])
    m.box("plaster", (UF - .13, vc, ZG + 4.735), (.26, Wd - .3, .23), 0, ac)
    for dv, R, _ in ((-3.40, 1.44, 0), (0.0, 1.72, 0), (3.40, 1.44, 0)):
        hgt = 6.05 if dv else 6.30
        p0 = (vc + dv - R, ZG + 4.85); p1 = (vc + dv, ZG + hgt); p2 = (vc + dv + R, ZG + 4.85)
        _epoly(m, "plaster", [[p0, p1, p2]], lambda x, y: (UF - .06, x, y), (-1, 0, 0), wc)
        for pa, pb in ((p0, p1), (p1, p2)):
            pa = np.array(pa); pb = np.array(pb)
            d = pb - pa; d = d / np.hypot(*d); per = np.array([-d[1], d[0]])
            if per[1] < 0:
                per = -per
            q0, q1 = pa + per * .26, pb + per * .26
            m.quad("plaster", (UF - .075, pa[0], pa[1]), (UF - .075, q0[0], q0[1]),
                   (UF - .075, q1[0], q1[1]), (UF - .075, pb[0], pb[1]), ac)
    m.quad("plaster", (UF - .15, 0.15, ZG + 4.80), (0.02, 0.15, ZG + 4.80), (0.02, Wd - .15, ZG + 4.80),
           (UF - .15, Wd - .15, ZG + 4.80), G["tc"])
    m.quad("plaster", (UF - .15, 0.15, ZG + 4.88), (0.04, 0.15, ZG + 5.48), (0.04, Wd - .15, ZG + 5.48),
           (UF - .15, Wd - .15, ZG + 4.88), G["tc"])
    m.quad("roof_tile", (-3.02, 0.15, ZG + 4.95), (0.04, 0.15, ZG + 5.55), (0.04, Wd - .15, ZG + 5.55),
           (-3.02, Wd - .15, ZG + 4.95), G["tlc"])
    m.quad("plaster", (-3.05, 0.15, ZG + 4.86), (-3.05, Wd - .15, ZG + 4.86), (-3.05, Wd - .15, ZG + 5.02),
           (-3.05, 0.15, ZG + 5.02), ac)
    for cvv in COLV:
        _column(m, UF - .10, vc + cvv, ZG + FLR, 0)
    # ---- main roof: slopes, gables, dentiled bargeboards, ridge
    m.quad("roof_bitumen", (-.70, -.52, ZE - .10), (LU + .16, -.52, ZE - .10), (LU + .16, vc, RID),
           (-.70, vc, RID), rc)
    m.quad("roof_bitumen", (LU + .16, Wd + .52, ZE - .10), (-.70, Wd + .52, ZE - .10), (-.70, vc, RID),
           (LU + .16, vc, RID), rc)
    _epoly(m, "plaster", [[(0, ZE), (vc, RID), (Wd, ZE)]], lambda x, y: (0, x, y), (-1, 0, 0), wc)
    _epoly(m, "plaster", [[(0, ZE), (Wd, ZE), (vc, RID)]], lambda x, y: (LU, x, y), (1, 0, 0), wc)
    for ub, sgn, va, za, vb, zb in ((-.74, -1, -.70, 6.30, vc, RID - ZG - .08),
                                    (-.74, -1, vc, RID - ZG - .08, Wd + .70, 6.30),
                                    (LU + .20, 1, vc, RID - ZG - .08, -.70, 6.30),
                                    (LU + .20, 1, Wd + .70, 6.30, vc, RID - ZG - .08)):
        _barge(m, "plaster", ub, va, ZG + za, vb, ZG + zb, True, ac, sgn)
    m.box("plaster", ((LU - .54) / 2, vc, RID + .05), (LU + 1.0, .30, .14), 0, rc)
    # ---- apse cornice + half-dome
    if bulge:
        m.revolve("plaster", [(Ra + .14, ZG + 5.50), (Ra + .14, ZG + 5.72)], (G["Cu"], Cv, 0), sides=16, color=ac)
        m.revolve("plaster", [(Ra + .10, ZG + 5.72), (Ra * .85, ZG + 6.30), (Ra * .55, ZG + 6.90),
                              (Ra * .25, ZG + 7.30), (.03, ZG + 7.50)], (G["Cu"], Cv, 0), sides=16, color=rc)
    # ---- bell turret on the west ridge: stubby pedestal, wide ogee pediment with an
    #      icon niche, terracotta dome on a drum rising behind it (per the photos)
    TU = .62
    m.box("plaster", (TU, vc, ZG + 9.52), (1.62, 1.62, .56), 0, wc)       # pedestal 9.24..9.80
    m.box("plaster", (TU, vc, ZG + 9.87), (1.46, 1.46, .14), 0, ac)       # pedestal cornice
    m.box("plaster", (TU, vc, ZG + 10.62), (1.30, 1.22, 1.36), 0, wc)     # shaft 9.94..11.30
    m.box("plaster", (TU, vc, ZG + 11.36), (1.46, 1.38, .13), 0, ac)      # shaft cornice
    ts = np.linspace(0, 1, 9)
    vo = lambda t: .31 + .47 * (1 - t ** 1.6)                            # ogee half-width
    zt = lambda t: ZG + 11.42 + 1.34 * t ** 1.15                          # height above cornice
    ped = [(vc - vo(t), zt(t)) for t in ts] + [(vc + vo(t), zt(t)) for t in ts[::-1]]
    ped2 = [(vc - vo(t) - .12, zt(t) + .05) for t in ts] + [(vc + vo(t) + .12, zt(t) + .05) for t in ts[::-1]]
    ctr = np.mean(np.array(ped), 0)
    for u0, u1, poly, nrm in ((.00, .16, ped, (-1, 0, 0)), (.16, .00, ped, (1, 0, 0))):
        _epoly(m, "plaster", [poly], lambda x, y, u0=u0: (u0, x, y), nrm, wc)
    for i in range(len(ped) - 1):
        f0 = np.array([.00, *ped[i]]); f1 = np.array([.00, *ped[i + 1]])
        b0 = np.array([.16, *ped[i]]); b1 = np.array([.16, *ped[i + 1]])
        n = np.cross(f1 - f0, b0 - f0)
        mid = np.array([0, *(((np.array(ped[i]) + np.array(ped[i + 1])) / 2) - ctr)])
        if np.dot(n, mid) > 0:
            m.quad("plaster", f0, f1, b1, b0, wc)
        else:
            m.quad("plaster", f0, b0, b1, f1, wc)
    _epoly(m, "plaster", [ped2, ped], lambda x, y: (-.02, x, y), (-1, 0, 0), ac)   # trim band
    niche = [(vc - .34, ZG + 11.62), (vc - .34, ZG + 12.10)] + \
            [(vc + .34 * math.cos(t), ZG + 12.10 + .34 * math.sin(t)) for t in np.linspace(math.pi, 0, 9)] + \
            [(vc + .34, ZG + 11.62)]
    _epoly(m, "plaster", [niche], lambda x, y: (-.03, x, y), (-1, 0, 0), "#5b6a72")   # icon panel
    _epoly(m, "plaster", [[(vc - .11, ZG + 11.70), (vc - .11, ZG + 12.02), (vc + .11, ZG + 12.02),
                           (vc + .11, ZG + 11.70)]],
           lambda x, y: (-.05, x, y), (-1, 0, 0), NICHE)                            # icon silhouette
    m.box("plaster", (.08, vc, ZG + 12.82), (.30, .26, .16), 0, wc)                 # capstone
    m.box("plaster", (.08, vc, ZG + 12.93), (.36, .32, .06), 0, ac)
    m.revolve("plaster", [(.46, 0), (.48, .12), (.46, .30)], (TU + .40, vc, ZG + 11.42), sides=12, color=wc)
    m.revolve("plaster", [(.46, .30), (.42, .52), (.34, .74), (.20, .92), (.04, 1.02)],
              (TU + .40, vc, ZG + 11.42), sides=12, color=CAP)                       # terracotta dome
    # ---- chimney, downpipes
    m.box("brick", (15.4, vc, ZG + 9.6), (.74, .54, 2.4), 0, CHIM)
    m.box("plaster", (15.4, vc, ZG + 10.86), (.90, .70, .12), 0, ac)
    for vv in (.14, Wd - .14):
        m.tube("plaster", [(-.07, vv, ZG + .40), (-.07, vv, ZE - .15)], .055, sides=6, color=ac)
    # ---- weathering patches (subtle tint breaks in the plaster)
    for pu0, pz, wd, ht, d in ((1.1, ZG + 4.7, 2.2, 1.1, -.030), (11.8, ZG + 5.1, 2.6, 1.2, .022),
                               (6.4, ZG + 5.6, 1.6, .8, -.022)):
        m.quad("plaster", (pu0, -.045, pz), (pu0 + wd, -.045, pz), (pu0 + wd, -.045, pz + ht),
               (pu0, -.045, pz + ht), _shade(wc, d))
    m.quad("plaster", (-.045, Wd - .4, ZG + 5.0), (-.045, Wd - 2.6, ZG + 5.0), (-.045, Wd - 2.6, ZG + 6.2),
           (-.045, Wd - .4, ZG + 6.2), _shade(wc, -.026))
    # ---- podium and steps
    m.box("concrete", (-PD / 2 + .1, vc, (Z0 + ZG + FLR) / 2), (PD + .48, Wd - .1, ZG + FLR - Z0), 0, POD)
    for u0, u1, tz in ((-3.76, -3.42, .15), (-3.42, -3.08, .30), (-3.08, -2.78, .45)):
        m.box("brick", ((u0 + u1) / 2, vc, (ZG - .6 + ZG + tz) / 2), (u1 - u0, 4.4, tz + .6), 0, STEPB)


def build(b, m, lod, r, P):
    (O, u, v), loc = _frame(b)
    Wd = float(loc[:, 1].max()); tipu = float(loc[:, 0].max())
    bm = (loc[:, 0] > tipu - 3.2) & (loc[:, 1] > .5) & (loc[:, 1] < Wd - .5)
    bulge = [tuple(p) for p in loc[bm]] if bm.sum() >= 3 else None
    LU = float(loc[~bm][:, 0].max()) if bulge else tipu
    Ra = tipu - LU if bulge else 0.0
    Cv = float(loc[bm][:, 1].mean()) if bulge else Wd / 2
    G = dict(ring=[(0, 0), (LU, 0), (LU, Wd), (0, Wd)], bulge=bulge, LU=LU, Wd=Wd, vc=Wd / 2,
             Ra=Ra, Cv=Cv, Cu=LU, Z0=b.z0, ZG=b.zg,
             ZE=b.zg + float(P.get("height") or b.height or 6.5),
             wc=P.get("wall_color") or WALL, ac=P.get("accent") or TRIM, rc=P.get("roof_color") or ROOF,
             bc=BRICK, cc=BRICK2, gc=GLASS, dc=DOOR, tc=TEAL, tlc=TILE, pc=POD)
    G["RID"] = G["ZE"] + 3.25
    mt = Mesh()
    if lod == 2:
        _lod2(mt, G)
    elif lod == 1:
        _lod1(mt, G)
    else:
        _lod0(mt, G, r)
    m.add(mt, pos=(O[0], O[1], 0), rot=math.degrees(math.atan2(u[1], u[0])))
    if lod < 2:
        m.drape("paving", Polygon(b.ring).buffer(1.0), .05, 2.0, "#a5a196")