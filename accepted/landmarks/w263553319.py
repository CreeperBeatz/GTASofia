"""w263553319: Храм "Св. вмч. Георги Победоносец", Sofia (Krasno Selo, Траян Танев 42).

Small village-style orthodox chapel (17 x 9.2 m, mapped) in a walled yard:
white limewashed plaster on a rubble-stone plinth, low gabled roof of dark
weathered clay tiles with wide eaves on exposed rafters, a framed icon on the
west gable, arched window, wooden double door and a third arched opening with
a diamond-lattice iron grille on the front (west) wall; the south wall is plain
as in the photos. The yard is fully flagstoned with a timber planter, pots and
a stone bench.
Behind the front gable: octagonal bell tower - white shaft, open colonnade
with a bell, octagonal drum with arched openings, shallow dull-gold dome and
cross. The street wall: stone plinth + white plaster with a wavy tiled crest
and framed icons, rubble-stone gate posts, timber beam + tiled canopy, grey
name sign "СВ. ГЕОРГИ + cross + ПОБЕДОНОСЕЦ", black iron gate, flagstone path.

Photos: cityphotos/w263553319_1.jpg, _2.jpg (camera from the west, looking
east at the gate and gable).

Params: wall_color, roof_color, accent (sign letters / icon frame)."""
import math
from shapely.geometry import Polygon, LineString
from ks import Wall, Opening, ground, rng
from parts.windows import window

# ---------------------------------------------------------------- colours
PLASTER = "#e7e2d6"       # limewashed plaster, sun-faded white
PLASTER2 = "#dcd6c8"      # gable / inner faces, a shade off so edges read
STONE = "#9b948a"         # rubble stone plinth and gate posts
STONE2 = "#8d877b"
ROOF = "#4e3129"          # dark weathered clay tile
ROOF2 = "#3c251e"         # ridge, verge boards, coping
WOOD = "#4b3626"          # beams, rafters, barge boards
DOOR = "#5f452a"
DOOR2 = "#6b4e2e"
IRON = "#2e2b27"
GLASS = "#5d6f7a"
FRAME = "#39423c"         # dark green-grey window frames
DARK = "#23282c"          # openings in shadow (drum, belfry)
TOWERW = "#ece7db"
DOME = "#8f7d3f"          # dull gold dome
SIGNC = "#b3aea4"         # name sign panel
ICONF = "#7a5a2e"         # icon frames

HALF_L = 8.485            # long half (east-west), from the ring
HALF_W = 4.59             # short half (north-south)
PITCH = math.radians(27)
RISE = HALF_W * math.tan(PITCH)          # eaves -> ridge
OV = 0.5                  # roof overhang
A_TOWER = -4.6            # tower axis, a bit behind the front gable
T_R = 1.35                # octagon circumradius
A_GATE = -13.4            # street wall axis (inside the 6 m landmark limit)
GATE_HALF = 1.8           # gate opening, half width
YARD_HALF = 9.2           # street wall half length
WALL_H = 2.15             # street wall top above its local ground
PLINTH_H = 0.85
CREST = 0.22              # wavy crest amplitude, period CREST_P
CREST_P = 3.0
COPING = "#7d4636"        # terracotta tile coping on the wall crest
GATE_TOP = 2.55

# local frame: a along the long axis (west -> east), b across (south -> north)
import numpy as _np
_F = None
_WN = None


def set_frame(b):
    global _F
    S = [tuple(p[:2]) for p in b.ring]
    a = sum(S[i][0] * S[(i + 1) % len(S)][1] - S[(i + 1) % len(S)][0] * S[i][1] for i in range(len(S)))
    if a < 0:
        S = S[::-1]
    eu = _np.asarray(S[3]) - _np.asarray(S[0])
    eu = eu / _np.hypot(*eu)
    ev = _np.asarray([-eu[1], eu[0]])
    o = sum((_np.asarray(p) for p in S), _np.zeros(2)) / len(S)
    _F = (eu, ev, o)
    global _WN
    _WN = (-float(eu[0]), -float(eu[1]), 0.0)   # outward normal of the west (front) wall


def W(a, b, z):
    """local (along, across, z) -> world 3D point."""
    eu, ev, o = _F
    p = o + a * eu + b * ev
    return (float(p[0]), float(p[1]), float(z))


def W2(a, b):
    eu, ev, o = _F
    p = o + a * eu + b * ev
    return (float(p[0]), float(p[1]))


def ANG():
    return math.degrees(math.atan2(_F[0][1], _F[0][0]))


def EUV():
    eu, ev = _F[0], _F[1]
    return (eu[0], eu[1], 0.0), (ev[0], ev[1], 0.0)


def _ccw(q):
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    return q if a > 0 else q[::-1]


def _q(m, mat, pts, color, want):
    """Quad through 3D points, flipped so its normal points along `want` (3D)."""
    a = _np.asarray(pts[0], float); e1 = _np.asarray(pts[1], float) - a; e2 = _np.asarray(pts[3], float) - a
    if _np.cross(e1, e2) @ _np.asarray(want, float) < 0:
        pts = pts[::-1]
    m.quad(mat, *pts, color)
    return m


def _t(m, mat, pts, color, want):
    a = _np.asarray(pts[0], float); e1 = _np.asarray(pts[1], float) - a; e2 = _np.asarray(pts[2], float) - a
    if _np.cross(e1, e2) @ _np.asarray(want, float) < 0:
        pts = pts[::-1]
    m.tri(mat, pts, None, color)
    return m


# ------------------------------------------------- engraved block letters
GL = {
    "С": [(0, 0, 1, 7), (0, 6, 4.2, 7), (0, 0, 4.2, 1)],
    "В": [(0, 0, 1, 7), (0, 6, 3.6, 7), (0, 0, 3.6, 1), (3, 3.6, 4, 7), (3, 0, 4, 3.6), (0, 3.2, 3.6, 4.1)],
    "Г": [(0, 0, 1, 7), (0, 6, 4.4, 7)],
    "Е": [(0, 0, 1, 7), (0, 6, 4.4, 7), (0, 3.2, 3.9, 4.1), (0, 0, 4.4, 1)],
    "О": [(0, 0, 1, 7), (3.4, 0, 4.4, 7), (0, 6, 4.4, 7), (0, 0, 4.4, 1)],
    "Р": [(0, 0, 1, 7), (0, 6, 3.8, 7), (3, 3.4, 4, 7), (0, 3.2, 3.8, 4.1)],
    "И": [(0, 0, 1, 7), (3.4, 0, 4.4, 7), [(0, 0), (1.2, 0), (4.4, 7), (3.2, 7)]],
    "П": [(0, 0, 1, 7), (3.4, 0, 4.4, 7), (0, 6, 4.4, 7)],
    "Б": [(0, 0, 1, 7), (0, 6, 3.8, 7), (3, 3.4, 4, 7), (0, 3.2, 3.8, 4.1), (3, 0, 4, 3.6), (0, 0, 3.8, 1)],
    "Д": [(0, 0, 1, 6), (3.4, 0, 4.4, 6), (0, 5, 4.4, 6), (0.5, -1.2, 1.2, 0), (3.2, -1.2, 3.9, 0)],
    "Н": [(0, 0, 1, 7), (3.4, 0, 4.4, 7), (0, 3, 4.4, 4.1)],
    "Ц": [(0, 0, 1, 6), (3.4, 0, 4.4, 6), (0, 5, 4.4, 6), [(3.4, 0), (4.4, 0), (5.1, -1.3), (4.1, -1.3)]],
    ".": [(1.6, 0, 2.6, 1.0)],
}


def _text(m, wall, u, v, h, s, color, n=.02):
    """Engraved-look block Cyrillic on wall w; u, v = lower-left. Returns width."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    st = [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(x + p[0] * sc, v + p[1] * sc) for p in st])
                m.quad("concrete", wall.at(q[0][0], q[0][1], n), wall.at(q[1][0], q[1][1], n),
                       wall.at(q[2][0], q[2][1], n), wall.at(q[3][0], q[3][1], n), color)
        x += sc * (3.0 if ch == " " else 5.6)
    return x - u


def _cross(m, wall, cx, cz, h, color, n=.02):
    """Plain cross with a slanted footrest, on a wall frame (u, v)."""
    bar = lambda u0, v0, u1, v1: m.quad("concrete", wall.at(u0, v0, n), wall.at(u1, v0, n),
                                        wall.at(u1, v1, n), wall.at(u0, v1, n), color)
    wv = h * .075
    bar(cx - wv, cz, cx + wv, cz + h)
    bar(cx - h * .30, cz + h * .62, cx + h * .30, cz + h * .62 + 2 * wv)
    bar(cx - h * .20, cz + h * .40, cx + h * .20, cz + h * .40 + 2 * wv)
    m.quad("concrete", wall.at(cx - h * .16, cz + h * .32, n), wall.at(cx + h * .16, cz + h * .38, n),
           wall.at(cx + h * .16, cz + h * .26, n), wall.at(cx - h * .16, cz + h * .20, n), color)


def _tint(hexc, f):
    """Multiply a #rrggbb by f (clamped) - per-bay plaster patches."""
    return "#%02x%02x%02x" % tuple(min(255, int(int(hexc[i:i + 2], 16) * f)) for i in (1, 3, 5))


# --------------------------------------------------------------- geometry
def _octa_ring(r, cx, cy):
    pts = []
    for k in range(8):
        t = math.pi / 8 + k * math.pi / 4
        pts.append(W2(cx + r * math.cos(t), cy + r * math.sin(t)))
    return _ccw(pts)


def _octa(m, r, z0, z1, mat, color, cx=0.0, cy=0.0):
    ring = _octa_ring(r, cx, cy)
    eu, ev = EUV()
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2 - W2(cx, cy)[0], (p[1] + q[1]) / 2 - W2(cx, cy)[1])
        n = _np.asarray(mid)
        n /= _np.hypot(*n)
        _q(m, mat, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)], color, (n[0], n[1], 0))
    return ring


def _octa_cap(m, r, z, mat, color, cx=0.0, cy=0.0, up=True):
    ring = _octa_ring(r, cx, cy)
    if not up:
        ring = ring[::-1]
    m.polygon(mat, ring, z, color=color)


def _arch(m, wall, cu, cv, r, h, color, n=.03, seg=8, mat="plaster", th=.09):
    """Semicircular arch band (outer radius r, rise h, thickness th) on a wall frame point."""
    nn = _np.asarray([wall.n[0], wall.n[1], 0.0])
    for k in range(seg):
        t0, t1 = math.pi * k / seg, math.pi * (k + 1) / seg
        a0 = (cu + r * math.cos(t0), cv + h * math.sin(t0))
        a1 = (cu + r * math.cos(t1), cv + h * math.sin(t1))
        b0 = (cu + (r - th) * math.cos(t0), cv + (h - th) * math.sin(t0))
        b1 = (cu + (r - th) * math.cos(t1), cv + (h - th) * math.sin(t1))
        _q(m, mat, [wall.at(*a0, n), wall.at(*a1, n), wall.at(*b1, n), wall.at(*b0, n)], color, nn)


def _arcpts(cu, sv, r, sgn=1, seg=8):
    """Points of a semicircle from (cu+sgn*r, sv) over the top to (cu, sv+r)."""
    out = []
    for k in range(seg + 1):
        t = math.pi / 2 * k / seg
        out.append((cu + sgn * r * math.cos(t), sv + r * math.sin(t)))
    return out


def _spandrel(m, w, cu, sv, r, color, n=.025):
    """Plaster patches closing the rectangular hole corners above an arch spring line."""
    for sgn in (-1, 1):
        C = (cu + sgn * r, sv + r)
        arc = _arcpts(cu, sv, r, sgn, 6)
        for k in range(6):
            _t(m, "plaster", [w.at(*C, n), w.at(*arc[k], n), w.at(*arc[k + 1], n)], color, _WN)


def _trim(m, w, u0, u1, v0, s, r, color, n=.06, th=.14, mat="paving_slab"):
    """Stone surround: jamb boxes + semicircular band + sill, proud of the wall."""
    m.block(mat, w, u0 - th, v0 - .08, th, s - v0 + .08, -.01, n, color)
    m.block(mat, w, u1, v0 - .08, th, s - v0 + .08, -.01, n, color)
    _arch(m, w, (u0 + u1) / 2, s, r + th, r + th, color, n=n, seg=7, mat=mat, th=th)
    m.block(mat, w, u0 - th - .07, v0 - .18, (u1 - u0) + 2 * th + .14, .18, -.01, n + .03, color)


def _fan(m, w, cu, sv, r, bar, n=-.08):
    """Radial fan bars over an arched opening (the glazing behind is one flat pane)."""
    arc = _arcpts(cu, sv, r, 1, 8)
    for k in range(1, 8):
        p = arc[k]
        d = _np.asarray([p[0] - cu, p[1] - sv]); d /= _np.hypot(*d)
        pp = (-d[1] * .018, d[0] * .018)
        a = (cu + pp[0], sv + pp[1]); b = (cu - pp[0], sv - pp[1])
        c = (p[0] + pp[0], p[1] + pp[1]); e = (p[0] - pp[0], p[1] - pp[1])
        _q(m, "metal_dark", [w.at(*a, n + .02), w.at(*b, n + .02), w.at(*e, n + .02), w.at(*c, n + .02)],
           bar, _WN)


def _lattice(m, w, u0, u1, v0, s, r, color, n=-.06, step=.30):
    """Diamond-lattice iron grille filling an arched opening (shapely-clipped diagonals)."""
    arc = _arcpts(u0, s, r, 1, 10)
    reg = Polygon([(u0, v0), (u1, v0), (u1, s), *arc, (u0, s)])
    cu, top = (u0 + u1) / 2, s + r
    segs = []
    for sl in (1, -1):
        lo = (v0 - u1 if sl > 0 else v0 + u0) - 1.5
        hi = (top - u0 if sl > 0 else top + u1) + 1.5
        c = _np.arange(lo, hi, step)
        for cc in c:
            g = reg.intersection(LineString([(u0 - 2, (u0 - 2) * sl + cc), (u1 + 2, (u1 + 2) * sl + cc)]))
            for p in getattr(g, "geoms", [g]):
                if p.geom_type == "LineString" and p.length > .05:
                    segs.append(list(p.coords))
    for p0, p1 in segs:
        d = _np.asarray([p1[0] - p0[0], p1[1] - p0[1]]); d /= _np.hypot(*d)
        pp = (-d[1] * .02, d[0] * .02)
        _q(m, "metal_dark", [w.at(p0[0] + pp[0], p0[1] + pp[1], n), w.at(p0[0] - pp[0], p0[1] - pp[1], n),
                             w.at(p1[0] - pp[0], p1[1] - pp[1], n), w.at(p1[0] + pp[0], p1[1] + pp[1], n)],
           color, _WN)


def _icon(m, ctr, nrm, wd, ht, variant=0, field=None):
    """Framed icon on a vertical plane through ctr (3D), facing horizontal nrm (2D)."""
    nx, ny = nrm
    dx, dy = -ny, nx                     # wall direction: normal = (d.y, -d.x)
    c2 = ctr[:2]
    p2 = (c2[0] - dx * wd / 2, c2[1] - dy * wd / 2)
    q2 = (c2[0] + dx * wd / 2, c2[1] + dy * wd / 2)
    wall = Wall(p2, q2, ctr[2], ctr[2] + ht)
    m.block("wood", wall, 0, 0, wd, ht, -.03, .04, ICONF)            # frame, 1 cm sunk
    m.panel("plaster", wall, .07, .07, wd - .14, ht - .14, .06, "#c9b98e")
    field = field or ("#5a2a22", "#2e3a44", "#402c4a")[variant % 3]
    m.panel("fabric", wall, .12, .12, wd - .24, ht - .24, .08, field)
    m.panel("fabric", wall, wd / 2 - .10, .20, .20, ht - .62, .12, "#3a2a1c")    # figure
    m.panel("fabric", wall, wd / 2 - .16, ht - .62, .32, .18, .14, "#6a4a2a")    # shoulders
    m.panel("fabric", wall, wd / 2 - .15, ht - .55, .30, .30, .10, "#b99a4e")    # halo, peeks around the head


def _verge(m, p0, p1, ea, color):
    """Barge board along a sloped roof edge at the gable end ea (-1 west, +1 east)."""
    eu = _F[0]
    d = (-ea * eu[0], -ea * eu[1], 0.0)
    o = (-ea * .03, -ea * .03, 0.0)
    a0 = (p0[0] + o[0], p0[1] + o[1], p0[2])
    a1 = (p1[0] + o[0], p1[1] + o[1], p1[2])
    b0 = (a0[0] + d[0] * .26, a0[1] + d[1] * .26, a0[2] + .02)
    b1 = (a1[0] + d[0] * .26, a1[1] + d[1] * .26, a1[2] + .02)
    _q(m, "wood", [a0, a1, b1, b0], color, (-ea * eu[0], -ea * eu[1], 0.0))


# =================================================================== build
def build(b, m, lod, r, P):
    set_frame(b)
    eu, ev, o = _F
    EU, EV = (eu[0], eu[1], 0.0), (ev[0], ev[1], 0.0)
    UP = (0, 0, 1.0)
    S = [tuple(p[:2]) for p in b.ring]
    if _ccw(S) is not S:
        S = S[::-1]
    z0, zg, z1 = b.z0, b.zg, b.z1
    wallc = P.get("wall_color") or PLASTER
    roofc = P.get("roof_color") or ROOF
    ink = P.get("accent") or "#6f6a60"
    ridge_z = z1 + RISE
    eave_z = z1 - OV * math.tan(PITCH)
    ang = ANG()

    # walls in ring order: 0 west (front), 1 south, 2 east, 3 north
    wW = Wall(W2(-HALF_L, HALF_W), W2(-HALF_L, -HALF_W), z0, z1)   # u from north end
    wS = Wall(W2(-HALF_L, -HALF_W), W2(HALF_L, -HALF_W), z0, z1)
    wE = Wall(W2(HALF_L, -HALF_W), W2(HALF_L, HALF_W), z0, z1)
    wN = Wall(W2(HALF_L, HALF_W), W2(-HALF_L, HALF_W), z0, z1)
    vw = zg - z0

    if lod == 2:
        m.prism("flat", S, z0, z1, color=wallc, top=False)
        for sgn in (-1, 1):
            _q(m, "flat", [W(-HALF_L - OV, sgn * (HALF_W + OV), eave_z), W(HALF_L + OV, sgn * (HALF_W + OV), eave_z),
                           W(HALF_L + OV, 0, ridge_z), W(-HALF_L - OV, 0, ridge_z)], roofc,
               (sgn * EV[0], sgn * EV[1], 1.0))
        _t(m, "flat", [W(-HALF_L, -HALF_W, z1), W(-HALF_L, HALF_W, z1), W(-HALF_L, 0, ridge_z)], wallc, (-eu[0], -eu[1], 0))
        _t(m, "flat", [W(HALF_L, HALF_W, z1), W(HALF_L, -HALF_W, z1), W(HALF_L, 0, ridge_z)], wallc, (eu[0], eu[1], 0))
        _octa(m, T_R, ridge_z - 1.0, ridge_z + 5.1, "flat", TOWERW, A_TOWER, 0)
        m.revolve("flat", [(T_R * .95, 0), (T_R * .7, .3), (T_R * .25, .6), (0, .8)],
                  W(A_TOWER, 0, ridge_z + 5.1), sides=8, color=DOME, smooth=False)
        gz = ground(*W(A_GATE, 0, 0)[:2])
        for s0, s1 in ((-YARD_HALF, -GATE_HALF), (GATE_HALF, YARD_HALF)):
            _q(m, "flat", [W(A_GATE, s0, gz), W(A_GATE, s1, gz), W(A_GATE, s1, gz + WALL_H),
                           W(A_GATE, s0, gz + WALL_H)], wallc, (-eu[0], -eu[1], 0))
            _q(m, "flat", [W(A_GATE - .12, s1, gz - .3), W(A_GATE - .12, s0, gz - .3),
                           W(A_GATE - .12, s0, gz + PLINTH_H), W(A_GATE - .12, s1, gz + PLINTH_H)], STONE,
               (-eu[0], -eu[1], 0))
        _q(m, "flat", [W(A_GATE - .3, -GATE_HALF, gz + 2.4), W(A_GATE - .3, GATE_HALF, gz + 2.4),
                       W(A_GATE - .3, GATE_HALF, gz + 3.5), W(A_GATE - .3, -GATE_HALF, gz + 3.5)], IRON,
           (-eu[0], -eu[1], 0))
        return

    # ------------------------------------------------------------ chapel
    u_d = HALF_W + .4           # door at b = -0.4, near the middle of the front wall
    u_w = HALF_W - 1.7          # arched window at b = +1.7
    u_g = HALF_W + 2.5          # third arched opening: iron grille at b = -3.0
    w_sp, g_sp = vw + 2.5, vw + 1.9          # arch spring lines, window / grille
    opsW = [Opening(u_d - .575, vw, 1.15, 2.15, depth=.16),
            Opening(u_w - .45, vw + 1.15, .9, 1.80, depth=.16),
            Opening(u_g - .5, vw + .55, 1.0, 1.85, depth=.16)]
    opsS = []                                    # south wall: plain white, as in the photos
    rN = rng(b.id, "winN").random
    opsN = [Opening((k + .5) * (2 * HALF_L) / 4 - (.38 + .08 * rN()), vw + 2.25,
                    .76 + .16 * rN(), 1.4 + .25 * rN(), depth=.16) for k in range(4)]
    opsE = [Opening(HALF_W + cb - .4, vw + 2.3, .8, 1.4, depth=.16) for cb in (-2.4, 2.4)]
    m.wall("plaster", wW, opsW, color=wallc, reveal_color=PLASTER2)
    m.wall("plaster", wS, opsS, color=wallc, reveal_color=PLASTER2)
    m.wall("plaster", wN, opsN, color=wallc, reveal_color=PLASTER2)
    m.wall("plaster", wE, opsE, color=wallc, reveal_color=PLASTER2)

    # stone plinth band around the chapel (top 0.55 above ground, clear of the yard pad)
    for w in (wW, wS, wN, wE):
        m.block("paving_slab", w, 0, -1.0, w.L, 1.55 + vw, -.01, .07, STONE)

    if lod == 0:
        for o_, w, hh in [(opsW[1], wW, 1.8)] + [(o_, wN, o_.h) for o_ in opsN] + \
                         [(o_, wE, o_.h) for o_ in opsE]:
            window(m, w, o_.u, o_.v, o_.w, hh, lod=0, style="dark", r=r, sill=False, depth=.12)
        # arched window: closed corners, recessed fan glazing, radial bars, stone trim
        _spandrel(m, wW, u_w, w_sp, .45, wallc)
        _fan(m, wW, u_w, w_sp, .45, FRAME, n=-.10)
        _trim(m, wW, u_w - .45, u_w + .45, vw + 1.15, w_sp, .45, STONE2)
        # third opening: dark recess, diamond-lattice iron grille, stone trim
        m.panel("glass", wW, u_g - .5, vw + .55, 1.0, 1.85, -.14, DARK)
        _spandrel(m, wW, u_g, g_sp, .5, wallc)
        _lattice(m, wW, u_g - .5, u_g + .5, vw + .55, g_sp, .5, IRON, step=.17)
        _trim(m, wW, u_g - .5, u_g + .5, vw + .55, g_sp, .5, STONE2)
        # wooden double door with hinges and a stone surround
        m.panel("wood", wW, u_d - .575, vw, 1.15, 2.15, -.10, DOOR)
        m.panel("wood", wW, u_d - .565, vw + .02, .55, 2.11, -.115, DOOR2)
        m.panel("wood", wW, u_d + .015, vw + .02, .55, 2.11, -.115, DOOR)
        for vz in (.5, 1.6):
            m.block("metal_dark", wW, u_d - .55, vw + vz, 1.1, .06, -.09, -.05, IRON)
        m.block("paving_slab", wW, u_d - .82, vw, .24, 2.5, -.01, .10, STONE)
        m.block("paving_slab", wW, u_d + .58, vw, .24, 2.5, -.01, .10, STONE)
        m.block("paving_slab", wW, u_d - .82, vw + 2.35, 1.64, .22, -.01, .10, STONE)
    else:
        for o_, w, hh in [(opsW[1], wW, 1.8)] + [(o_, wN, o_.h) for o_ in opsN] + \
                         [(o_, wE, o_.h) for o_ in opsE]:
            m.panel("glass", w, o_.u, o_.v, o_.w, hh, .02, GLASS)
        _spandrel(m, wW, u_w, w_sp, .45, wallc)
        _fan(m, wW, u_w, w_sp, .45, FRAME, n=-.10)
        _trim(m, wW, u_w - .45, u_w + .45, vw + 1.15, w_sp, .45, STONE2)
        m.panel("glass", wW, u_g - .5, vw + .55, 1.0, 1.85, -.14, DARK)
        _spandrel(m, wW, u_g, g_sp, .5, wallc)
        _lattice(m, wW, u_g - .5, u_g + .5, vw + .55, g_sp, .5, IRON, step=.17)
        _trim(m, wW, u_g - .5, u_g + .5, vw + .55, g_sp, .5, STONE2)
        m.panel("wood", wW, u_d - .575, vw, 1.15, 2.15, -.10, DOOR)

    # per-bay plaster patches on the plain south wall (photos show it blank)
    wsn = (-ev[0], -ev[1], 0.0)
    rp = rng(b.id, "south_patch").random
    for k in range(5):
        u0 = k * (2 * HALF_L) / 5 + .45
        _q(m, "plaster", [wS.at(u0, vw + 1.1, .025), wS.at(u0 + 2.5, vw + 1.1, .025),
                          wS.at(u0 + 2.5, wS.H - .5, .025), wS.at(u0, wS.H - .5, .025)],
           _tint(wallc, .95 + .07 * rp()), wsn)

    # gable triangles (west front with icon, east back)
    _t(m, "plaster", [W(-HALF_L, HALF_W, z1), W(-HALF_L, -HALF_W, z1), W(-HALF_L, 0, ridge_z)], PLASTER2, (-eu[0], -eu[1], 0))
    _t(m, "plaster", [W(HALF_L, -HALF_W, z1), W(HALF_L, HALF_W, z1), W(HALF_L, 0, ridge_z)], PLASTER2, (eu[0], eu[1], 0))

    # roof: two slopes, ridge cap, verge boards, eaves fascia + rafter tails
    for sgn in (-1, 1):
        _q(m, "roof_tile", [W(-HALF_L - OV, sgn * (HALF_W + OV), eave_z), W(HALF_L + OV, sgn * (HALF_W + OV), eave_z),
                            W(HALF_L + OV, 0, ridge_z), W(-HALF_L - OV, 0, ridge_z)], roofc,
           (sgn * EV[0], sgn * EV[1], 1.0))
    m.box("roof_tile", W(0, 0, ridge_z + .06), (2 * HALF_L + 2 * OV, .22, .14), ang, ROOF2)
    for ea in (-1, 1):
        for sgn in (-1, 1):
            _verge(m, W(ea * (HALF_L + OV), sgn * (HALF_W + OV), eave_z - .02),
                   W(ea * (HALF_L + OV), 0, ridge_z + .02), ea, ROOF2)
        m.box("wood", W(ea * (HALF_L + OV - .05), 0, eave_z - .12), (.10, 2 * (HALF_W + OV), .16), ang, WOOD)
    if lod == 0:
        n = 26
        for sgn in (-1, 1):
            for k in range(n + 1):
                a = -HALF_L - OV + k * (2 * HALF_L + 2 * OV) / n
                m.box("wood", W(a, sgn * (HALF_W + OV - .15), eave_z - .10), (.09, .34, .10), ang, WOOD)
            m.box("wood", W(0, sgn * (HALF_W + OV - .02), eave_z - .10),
                  (2 * HALF_L + 2 * OV, .06, .18), ang, WOOD)

    # icon on the west gable, small pediment above it (as in the photos)
    if lod == 0:
        _icon(m, W(-HALF_L - .03, 0, z1 + .55), (-eu[0], -eu[1]), .78, 1.0, 0, field="#9c8336")
        m.box("plaster", W(-HALF_L - .06, 0, z1 + 1.60), (.12, 1.34, .08), ang, PLASTER2)
        _t(m, "plaster", [W(-HALF_L - .04, -.62, z1 + 1.64), W(-HALF_L - .04, .62, z1 + 1.64),
                          W(-HALF_L - .04, 0, z1 + 2.05)], PLASTER2, (-eu[0], -eu[1], 0))
    else:
        m.quad("wood", W(-HALF_L - .05, -.4, z1 + .55), W(-HALF_L - .05, .4, z1 + .55),
               W(-HALF_L - .05, .4, z1 + 1.55), W(-HALF_L - .05, -.4, z1 + 1.55), ICONF)

    # ------------------------------------------------------------ tower
    tz0 = ridge_z - 1.0
    c1 = tz0 + 2.6                       # top of shaft
    _octa(m, T_R, tz0, c1, "plaster", TOWERW, A_TOWER, 0)
    _octa_cap(m, T_R, tz0, "plaster", TOWERW, A_TOWER, 0, up=False)
    _octa(m, T_R + .12, c1, c1 + .18, "plaster", TOWERW, A_TOWER, 0)
    cz0, cz1 = c1 + .18, c1 + 2.3        # open colonnade
    for k in range(8):
        t = math.pi / 8 + k * math.pi / 4
        m.box("plaster", W(A_TOWER + T_R * .82 * math.cos(t), T_R * .82 * math.sin(t), (cz0 + cz1) / 2),
              (.17, .17, cz1 - cz0), ang, TOWERW)
    if lod == 0:
        m.revolve("metal_dark", [(.02, 0), (.30, -.06), (.34, -.30), (.22, -.52), (.06, -.58)],
                  W(A_TOWER, 0, cz1 - .30), sides=8, color=IRON, smooth=False)
        m.box("wood", W(A_TOWER, 0, cz1 - .12), (.6, .6, .10), ang, WOOD)
    _octa(m, T_R + .10, cz1, cz1 + .34, "plaster", TOWERW, A_TOWER, 0)
    dz0 = cz1 + .34
    _octa(m, T_R - .12, dz0, dz0 + 1.15, "plaster", TOWERW, A_TOWER, 0)
    for k in range(8):               # arched openings in the drum faces
        fm = math.pi / 4 + k * math.pi / 4
        ap = (T_R - .12) * math.cos(math.pi / 8)
        fc = W2(A_TOWER + ap * math.cos(fm), ap * math.sin(fm))
        lx, ly = math.cos(fm), math.sin(fm)
        nwx, nwy = lx * eu[0] + ly * ev[0], lx * eu[1] + ly * ev[1]
        d = (-nwy, nwx)
        qw = Wall((fc[0] - d[0] * .28, fc[1] - d[1] * .28), (fc[0] + d[0] * .28, fc[1] + d[1] * .28),
                  dz0 + .15, dz0 + .95)
        m.panel("glass", qw, 0, 0, qw.L, .80, .02, DARK)
        if lod == 0:
            _arch(m, qw, qw.L / 2, .80, .28, .24, DARK, n=.05, seg=6)
    _octa(m, T_R + .10, dz0 + 1.15, dz0 + 1.30, "plaster", TOWERW, A_TOWER, 0)
    m.revolve("metal", [(T_R - .05, 0), (T_R * .82, .22), (T_R * .5, .45), (T_R * .18, .62), (0, .70)],
              W(A_TOWER, 0, dz0 + 1.30), sides=12, color=DOME, smooth=False)
    cross_z = dz0 + 2.0
    m.box("metal", W(A_TOWER, 0, cross_z + .28), (.05, .05, .56), 0, DOME)
    m.box("metal", W(A_TOWER, 0, cross_z + .40), (.05, .30, .05), 0, DOME)

    # ---------------------------------------------------------- yard wall
    gz = ground(*W(A_GATE, 0, 0)[:2])
    seg_n = 12
    for sgn in (-1, 1):
        b0, b1 = sgn * GATE_HALF, sgn * YARD_HALF
        for k in range(seg_n):
            c0, c1b = b0 + (b1 - b0) * k / seg_n, b0 + (b1 - b0) * (k + 1) / seg_n
            zs = gz if sgn > 0 else gz - .10
            # plinth, both faces
            _q(m, "paving_slab", [W(A_GATE - .12, c1b, zs - .3), W(A_GATE - .12, c0, zs - .3),
                                  W(A_GATE - .12, c0, zs + PLINTH_H), W(A_GATE - .12, c1b, zs + PLINTH_H)],
               STONE, (-eu[0], -eu[1], 0))
            _q(m, "paving_slab", [W(A_GATE + .13, c0, zs - .3), W(A_GATE + .13, c1b, zs - .3),
                                  W(A_GATE + .13, c1b, zs + PLINTH_H), W(A_GATE + .13, c0, zs + PLINTH_H)],
               STONE2, (eu[0], eu[1], 0))
            # plaster face with wavy crest + coping
            ns = 6
            prev_o = prev_i = None
            for j in range(ns + 1):
                bb = c0 + (c1b - c0) * j / ns
                zz = zs + WALL_H + CREST * math.sin(math.pi * (bb - b0) / CREST_P)
                po, pi = W(A_GATE - .12, bb, zz), W(A_GATE + .13, bb, zz)
                if j:
                    bb0 = c0 + (c1b - c0) * (j - 1) / ns
                    ob, ob2 = W(A_GATE - .12, bb0, zs + PLINTH_H), W(A_GATE - .12, bb, zs + PLINTH_H)
                    ib, ib2 = W(A_GATE + .13, bb0, zs + PLINTH_H), W(A_GATE + .13, bb, zs + PLINTH_H)
                    # outer face (street side), inner face (yard side), coping cap
                    _q(m, "plaster", [ob, ob2, po, prev_o], PLASTER, (-eu[0], -eu[1], 0))
                    _q(m, "plaster", [ib, ib2, pi, prev_i], PLASTER2, (eu[0], eu[1], 0))
                    _q(m, "roof_tile", [prev_o, po, pi, prev_i], COPING, UP)
                prev_o, prev_i = po, pi
        # gate posts
        for sgn2 in (-1, 1):
            cb = sgn2 * (GATE_HALF + .27)
            m.box("paving_slab", W(A_GATE, cb, gz + GATE_TOP / 2 - .3), (.48, .46, GATE_TOP + .6), ang, STONE)
    # beam, sign, canopy
    bz = gz + GATE_TOP
    m.box("wood", W(A_GATE, 0, bz + .16), (.30, 2 * GATE_HALF + 1.1, .32), ang, WOOD)
    signw = Wall(W2(A_GATE - .34, GATE_HALF - .12), W2(A_GATE - .34, -GATE_HALF + .12), gz + 2.30, gz + 2.72)
    m.block("concrete", signw, 0, 0, signw.L, .42, -.06, .0, SIGNC)
    if lod == 0:
        s1, s2 = "СВ. ГЕОРГИ", "ПОБЕДОНОСЕЦ"
        sc = .14 / 7.0
        w1 = sum(3.0 if ch == " " else 5.6 for ch in s1) * sc
        w2 = sum(3.0 if ch == " " else 5.6 for ch in s2) * sc
        _text(m, signw, .14, .13, .14, s1, ink)
        _text(m, signw, signw.L - w2 - .14, .13, .14, s2, ink)
        _cross(m, signw, signw.L / 2, .08, .26, ink)
    cr, ce = bz + .95, bz + .34
    for sgn in (-1, 1):
        _q(m, "wood", [W(A_GATE + sgn * .85, -GATE_HALF - 1.1, ce), W(A_GATE + sgn * .85, GATE_HALF + 1.1, ce),
                       W(A_GATE, GATE_HALF + 1.1, cr), W(A_GATE, -GATE_HALF - 1.1, cr)], WOOD,
           (sgn * EV[0], sgn * EV[1], 1.0))
        m.box("wood", W(A_GATE + sgn * .85, 0, ce - .05), (.06, 2 * (GATE_HALF + 1.1), .14), ang, WOOD)
    m.box("wood", W(A_GATE, 0, cr + .04), (.20, 2 * (GATE_HALF + 1.1), .10), ang, ROOF2)
    for sgn in (-1, 1):
        u0, u1 = W(A_GATE + sgn * .85, -GATE_HALF - 1.1, ce), W(A_GATE + sgn * .85, GATE_HALF + 1.1, ce)
        v0, v1 = W(A_GATE, GATE_HALF + 1.1, cr), W(A_GATE, -GATE_HALF - 1.1, cr)
        sh = (-sgn * EV[0] * .03, -sgn * EV[1] * .03, -.025)
        _q(m, "wood", [(p[0] + sh[0], p[1] + sh[1], p[2] + sh[2]) for p in (u0, u1, v1, v0)],
           WOOD, (-sgn * EV[0], -sgn * EV[1], -1.0))
        for s2 in (-1, 1):
            p0 = W(A_GATE + s2 * .88, sgn * (GATE_HALF + 1.14), ce + .02)
            p1 = W(A_GATE, sgn * (GATE_HALF + 1.14), cr + .02)
            _q(m, "wood", [p0, p1, (p1[0], p1[1], p1[2] - .15), (p0[0], p0[1], p0[2] - .15)],
               WOOD, (sgn * EV[0], sgn * EV[1], 0))
    # canopy corner posts with diagonal braces down to the ground (as in the photos)
    for sgn in (-1, 1):
        pb = sgn * (GATE_HALF + 1.0)
        m.box("wood", W(A_GATE - .85, pb, (gz + ce - .05) / 2), (.10, .10, ce - .05 - gz), ang, WOOD)
        a0, z0 = A_GATE - .80, ce - .45
        a1, z1 = A_GATE - .18, bz + .30
        d = _np.asarray([a1 - a0, z1 - z0]); d /= _np.hypot(*d)
        pp = (-d[1] * .045, d[0] * .045)
        _q(m, "wood", [W(a0 + pp[0], pb, z0 + pp[1]), W(a1 + pp[0], pb, z1 + pp[1]),
                       W(a1 - pp[0], pb, z1 - pp[1]), W(a0 - pp[0], pb, z0 - pp[1])],
           WOOD, (ev[0], ev[1], 0))
    # iron gate: bars + rails + scroll medallion
    for k in range(19):
        cb = -GATE_HALF + .12 + k * (2 * GATE_HALF - .24) / 18
        m.box("metal_dark", W(A_GATE, cb, gz + 1.05), (.05, .05, 2.1), ang, IRON)
    m.box("metal_dark", W(A_GATE, 0, gz + 2.05), (.06, 2 * GATE_HALF, .08), ang, IRON)
    m.box("metal_dark", W(A_GATE, 0, gz + .15), (.06, 2 * GATE_HALF, .08), ang, IRON)
    if lod == 0:
        for sgn in (-1, 1):
            m.tube("metal_dark", [W(A_GATE - .03, sgn * .5 * math.cos(i * math.pi / 6),
                                    gz + 1.15 + .45 * math.sin(i * math.pi / 6)) for i in range(13)],
                   .022, 5, IRON)
    # icons on the street wall
    for cb in (-7.4, -4.6, 4.6, 7.4):
        _icon(m, W(A_GATE - .16, cb, gz + 1.05), (-eu[0], -eu[1]), .62, .82, int(abs(cb)) % 2)
    # flag pole north of the gate, tricolor hanging
    fp = W(A_GATE - .55, 5.6, gz + 3.30)
    m.tube("metal", [W(A_GATE - .12, 5.6, gz + 2.55), fp], .02, 6, "#8a8f94")
    f1 = W(A_GATE - .55, 5.6 - .62, gz + 3.30)
    _q(m, "fabric", [(fp[0], fp[1], fp[2]), (f1[0], f1[1], f1[2]),
                     (f1[0], f1[1], f1[2] - .20), (fp[0], fp[1], fp[2] - .20)], "#e8e4da", (-eu[0], -eu[1], 0))
    _q(m, "fabric", [(fp[0], fp[1], fp[2] - .20), (f1[0], f1[1], f1[2] - .20),
                     (f1[0], f1[1], f1[2] - .40), (fp[0], fp[1], fp[2] - .40)], "#1d7a4a", (-eu[0], -eu[1], 0))
    _q(m, "fabric", [(fp[0], fp[1], fp[2] - .40), (f1[0], f1[1], f1[2] - .40),
                     (f1[0], f1[1], f1[2] - .60), (fp[0], fp[1], fp[2] - .60)], "#c22c1e", (-eu[0], -eu[1], 0))
    # whole yard flagstoned in one level plane (photos); flat pad at church pad
    # height - the analytic ground() is unreliable inside the yard
    zr = zg + .12
    for ring in ((A_GATE + .13, -9.0, -HALF_L, 9.0), (A_GATE - .15, -1.8, A_GATE + .13, 1.8)):
        a0, b0, a1, b1 = ring
        m.polygon("paving_slab", [W2(a0, b0), W2(a1, b0), W2(a1, b1), W2(a0, b1)], zr, up=True)
    # timber planter boxes with shrubs, terracotta pots by the path, stone bench
    for pa, pb in ((-11.3, -3.4), (-11.3, 3.4)):
        m.box("wood", W(pa, pb, zr + .25), (1.5, .55, .5), ang, "#6a5138")
        for da, s in ((-.42, .52), (.42, .44)):
            m.revolve("leaf", [(0, 0), (.5 * s, .12 * s), (.62 * s, .4 * s), (.4 * s, .75 * s), (0, .95 * s)],
                      W(pa + da, pb, zr + .48), sides=6, color="#4c5b38", smooth=False)
    for pb in (-1.8, 1.8):
        m.revolve("plaster", [(0, 0), (.15, 0), (.2, .3), (.22, .34)], W(-9.4, pb, zr),
                  sides=7, color="#8a5a3c", smooth=False)
        m.revolve("leaf", [(0, 0), (.16, .04), (.22, .3), (.14, .55), (0, .62)], W(-9.4, pb, zr + .28),
                  sides=6, color="#4c5b38", smooth=False)
    m.box("paving_slab", W(-12.8, 0, zr + .48), (.42, 1.7, .10), ang, STONE2)
    for pb in (-.6, .6):
        m.box("paving_slab", W(-12.8, pb, zr + .22), (.36, .12, .44), ang, STONE2)