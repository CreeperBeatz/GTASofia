# -*- coding: utf-8 -*-
"""Landmark: SkyCity shopping mall, Коста Лулчев 52, cell c41_09.
Photos cityphotos/w111605510_1..5.jpg.

A 2009-era mall: one sales storey (Фантастико in the basement) wrapped in muted
blue sandwich panels, read from the photos as:
  * the mapped parallelogram (82.5 x 73.8 m). Front = edge 3 (WNW, parking side):
    a low blue wing (eaves 7.5 m) from u=0 to u=62;
  * the entrance volume (u 32..62): protrudes 2.2 m, light-grey stone-look panels,
    a slightly curved curtain glass between two stone piers, a striated stone top
    band, a recessed dark shopfront with square stone columns and a dark fascia
    over the doors;
  * the tall wedge block (u 62..82.5, full depth): its roof is one plane, highest
    (14.8 m) at the corner where the entrance volume ends, falling along the
    front to 13.1 m at the south corner and along the depth to ~7.5 m at the
    back. On the entrance side a steep sloped fin (u 59..62) rises from the wing
    roof to the apex - the bright sliver in photos 1/3;
  * the silver "SkyCity" letters with the two swooshes stand on the tall front
    face only, centred over the ramp (photo 4; photo 2 shows every other face plain);
  * the ФАНТАСТИКО sign of the underground parking sits on the same front face at
    the A end, under the logo: red letters on a blue band with white down-arrows,
    above an arched translucent-blue canopy with radial ribs (photos 2 and 5);
  * blue panels have fine horizontal joints and sparse vertical joints, a few
    narrow slit windows, service doors; flat roofs with a thin metal coping.
"""
import math
import numpy as np
from ks import Wall

# ------------------------------------------------------------------ colours (muted, sun-faded)
BLUE = "#52708e"          # sandwich-panel cladding, muted slate blue (photo 4)
JOINT = "#46617e"         # panel joint lines
COPING = "#7c8b99"        # metal coping / flashings
STONE = "#b9bdc0"         # entrance volume: light grey stone-look panels
STONE_D = "#9ba1a5"       # stone joints / shadow bands
GLASS = "#3c5a68"         # dark teal curtain glass (photo 2: dark, reflective)
GLASS_D = "#232e36"       # dark shop glass at the doors
MULL = "#9aa4ac"          # light-grey curtain-wall mullions, read at distance
ROOF = "#6e6d68"          # bitumen roof
SIGN = "#dde2e6"          # silver logo letters
FASS = "#20486e"          # Fantastico fascia blue
RED = "#c0392f"           # Fantastico letters
CONC = "#8f8c86"          # concrete steps / apron
CANO = "#4a7ba6"          # parking canopy: translucent mid blue (photo 5)
CANO_R = "#33567a"        # canopy ribs, a shade darker

# entrance volume geometry (metres, along the front edge from D and outwards)
ENT_U0, ENT_U1 = 32.0, 62.0
ENT_OUT = 2.2             # protrusion of the entrance volume
ENT_BULGE = 0.7           # extra bulge of the curved curtain-glass front
ENT_H = 7.8               # top of the stone band
TALL_U = 62.0             # tall block starts here (along edge 3 from D)
FIN_U0 = 59.0             # foot of the sloped fin on the wing roof
APEX_H = 14.8             # roof height at the entrance/tall-block corner
SLOPE_U = 0.085           # roof fall along the front (towards the south corner)
SLOPE_D = 0.075           # roof fall along the depth (towards the back)
WING_H = 7.5
DEPTH = 73.76             # depth of the parallelogram (edge 0 length)
FRONT_L = 82.48           # length of the front edge

# Fantastico parking entrance on the FRONT face (edge 3), at the A end under the logo
FAS_U0, FAS_U1 = 65.3, 79.3         # u along the front from D; corner A is at u=82.48
CANO_OUT = 4.6            # canopy projection from the facade
CANO_H = 3.55             # canopy height at the wall


# ------------------------------------------------------------------ stroke font (logo + sign)
# unit box x 0..adv, y 0..1 (cap height); polylines of (x, y) points
LAT = {
    "S": (.78, [[(.62, .92), (.42, 1.), (.18, .94), (.08, .78), (.16, .62), (.42, .52), (.62, .42), (.70, .24), (.55, .06), (.28, 0.), (.08, .08)]]),
    "k": (.72, [[(.06, 0.), (.06, 1.)], [(.60, .70), (.06, .34)], [(.24, .48), (.64, 0.)]]),
    "y": (.72, [[(.10, .70), (.40, .18)], [(.70, .70), (.28, 0.)], [(.28, 0.), (.16, -.26)]]),
    "C": (.72, [[(.68, .86), (.40, 1.), (.14, .88), (.04, .50), (.14, .12), (.40, 0.), (.68, .14)]]),
    "i": (.28, [[(.10, 0.), (.10, .70)], [(.02, .86), (.20, 1.)]]),
    "t": (.42, [[(.30, .0), (.30, .86)], [(.28, .02), (.46, -.04)], [(.06, .70), (.62, .70)]]),
}
CYR = {
    "Ф": (.9, [[(.5, -.05), (.5, 1.05)], [(.12, .30), (.12, .70), (.30, .88), (.70, .88), (.88, .70), (.88, .30), (.70, .12), (.30, .12), (.12, .30)]]),
    "А": (.8, [[(.04, 0.), (.5, 1.)], [(.96, 0.), (.5, 1.)], [(.24, .34), (.76, .34)]]),
    "Н": (.8, [[(.05, 0.), (.05, 1.)], [(.95, 0.), (.95, 1.)], [(.05, .5), (.95, .5)]]),
    "Т": (.8, [[(.02, 1.), (.98, 1.)], [(.5, 1.), (.5, 0.)]]),
    "С": (.8, [[(.72, .86), (.42, 1.), (.14, .86), (.05, .5), (.14, .14), (.42, 0.), (.72, .14)]]),
    "И": (.8, [[(.05, 0.), (.05, 1.)], [(.95, 0.), (.95, 1.)], [(.05, 1.), (.95, 0.)]]),
    "К": (.8, [[(.05, 0.), (.05, 1.)], [(.95, 1.), (.15, .45)], [(.35, .60), (.95, 0.)]]),
    "О": (.8, [[(.4, 0.), (.12, .18), (.03, .5), (.12, .82), (.4, 1.), (.68, .82), (.77, .5), (.68, .18), (.4, 0.)]]),
}
LOGO_W = sum(LAT[c][0] + .10 for c in "SkyCity")


def _smooth(path, sub=4):
    """Catmull-Rom resample of a polyline; straight 2-point strokes pass through unchanged."""
    if len(path) < 3:
        return list(path)
    pts = [path[0]] + list(path) + [path[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(sub):
            t = k / sub
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                .5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                      + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3)
                for j in range(2)))
    out.append(path[-1])
    return out


def text(m, w, u, v, s, h, color, glyphs, n=0.0, thick=.14, gap=.10):
    """Stroke-letter text on a wall plane: s in glyph units * h metres high."""
    t = h * thick
    for ch in s:
        g = glyphs.get(ch)
        if not g:
            u += .4 * h
            continue
        adv, strokes = g
        for path in strokes:
            sp = _smooth(path)
            for (a, b) in zip(sp, sp[1:]):
                p0 = (u + a[0] * h, v + a[1] * h)
                p1 = (u + b[0] * h, v + b[1] * h)
                du, dv = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(du, dv) or 1e-9
                pu, pv = -dv / L * t / 2, du / L * t / 2
                m.quad("flat", w.at(p0[0] - pu, p0[1] - pv, n), w.at(p1[0] - pu, p1[1] - pv, n),
                       w.at(p1[0] + pu, p1[1] + pv, n), w.at(p0[0] + pu, p0[1] + pv, n), color)
        u += (adv + gap) * h
    return u


def swoosh(m, w, u, v, ln, h, color, n=0.0, flip=False):
    """Thin tapered calligraphic stroke beside the logo (photo 4): starts at .38 cap
    next to the letters, sags slightly, ends in a point; thickness .06 cap -> .012 cap."""
    s = -1.0 if flip else 1.0
    N = 8
    prev = None
    for k in range(N + 1):
        t = k / N
        x = u + s * ln * t
        y = v + h * (.38 * (1 - t) - .06 * t + .14 * math.sin(math.pi * t) * (1 - t))
        th = h * (.012 + .048 * (1 - t) ** 1.6)
        cur = w.at(x, y - th / 2, n), w.at(x, y + th / 2, n)
        if prev:
            m.quad("flat", prev[0], cur[0], cur[1], prev[1], color)
        prev = cur


# ------------------------------------------------------------------ helpers
def slope_wall(m, p, q, zb, zp, zq, color):
    """Vertical strip p->q (2D, counter-clockwise outline direction) from zb up to a
    sloping top: zp at p, zq at q. Faces outwards."""
    m.quad("metal", (p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], zq), (p[0], p[1], zp), color)


def coping(m, p, q, zp, zq, n=0.05, h=0.28):
    """Thin metal band just below a top edge, pushed n metres outwards.
    p->q must run in the counter-clockwise outline direction; zp/zq = top heights."""
    d = np.asarray(q, float) - np.asarray(p, float)
    d = d / (np.linalg.norm(d) or 1e-9)
    off = n * np.asarray([d[1], -d[0]])               # right of travel = outwards
    p = np.asarray(p, float) + off
    q = np.asarray(q, float) + off
    m.quad("metal", (p[0], p[1], zp - h), (q[0], q[1], zq - h), (q[0], q[1], zq), (p[0], p[1], zp), COPING)


def build(b, m, lod, r, P):
    ring = [np.asarray(p, float) for p in b.ring]
    A, B, C, D = ring[0], ring[1], ring[2], ring[3]
    zg, z0 = b.zg, b.z0
    OFF = zg - z0                     # v in Wall.at/panel/block counts up from z0, not from zg
    e3dir = (A - D) / np.linalg.norm(A - D)          # along the front, D -> A
    e3n = np.asarray([e3dir[1], -e3dir[0]])          # outward (WNW)
    e0dir = (B - A) / np.linalg.norm(B - A)          # along the depth, front -> back
    e0n = np.asarray([e0dir[1], -e0dir[0]])          # outward (SSW)

    wall_color = P.get("wall_color", BLUE)
    accent = P.get("accent", SIGN)
    roof_color = P.get("roof_color", ROOF)

    def P3(u, d, n=0.0):
        """Point on the site: u along the front from D, d into the depth, n outwards."""
        p = D + e3dir * u + e0dir * d + e3n * n
        return (p[0], p[1])

    def rz(u, d):
        """Roof height of the tall block at (u, d)."""
        return APEX_H - SLOPE_U * (u - TALL_U) - SLOPE_D * d

    def P3z(u, d, z, n=0.0):
        x, y = P3(u, d, n)
        return (x, y, zg + z)

    # ---------------------------------------------------------------- far away: plain massing
    if lod >= 2:
        m.prism("flat", [P3(0, 0), P3(TALL_U, 0), P3(TALL_U, DEPTH), P3(0, DEPTH)], z0, zg + WING_H, color=wall_color)
        m.prism("flat", [P3(TALL_U, 0), A, B, P3(TALL_U, DEPTH)], z0, zg + rz(TALL_U, DEPTH), color=wall_color)
        top = [P3z(TALL_U, 0, APEX_H), P3z(FRONT_L, 0, rz(FRONT_L, 0)), P3z(FRONT_L, DEPTH, rz(FRONT_L, DEPTH)), P3z(TALL_U, DEPTH, rz(TALL_U, DEPTH))]
        m.tri("flat", [top[0], top[1], top[2]], None, wall_color)
        m.tri("flat", [top[0], top[2], top[3]], None, wall_color)
        rot = math.degrees(math.atan2(e3dir[1], e3dir[0]))
        cx, cy = P3((ENT_U0 + ENT_U1) / 2, 0, ENT_OUT / 2)
        m.box("flat", (cx, cy, zg + ENT_H / 2), (ENT_U1 - ENT_U0, ENT_OUT + .3, ENT_H), rot=rot, color=wall_color)
        return

    # ---------------------------------------------------------------- lod 0 / 1: walls and roofs
    Wfront = Wall(D, P3(TALL_U, 0), z0, zg + WING_H)            # front wing, d=0
    Wback = Wall(P3(TALL_U, DEPTH), C, z0, zg + WING_H)         # back wing, d=DEPTH (outline B->C)
    Wnorth = Wall(C, D, z0, zg + WING_H)                        # north end, u=0
    slope_wall(m, P3(TALL_U, 0), A, z0, zg + rz(TALL_U, 0), zg + rz(FRONT_L, 0), wall_color)             # tall front
    slope_wall(m, A, B, z0, zg + rz(FRONT_L, 0), zg + rz(FRONT_L, DEPTH), wall_color)                   # south gable
    slope_wall(m, B, P3(TALL_U, DEPTH), z0, zg + rz(FRONT_L, DEPTH), zg + rz(TALL_U, DEPTH), wall_color)  # back, tall part
    m.wall("metal", Wfront, color=wall_color)
    m.wall("metal", Wback, color=wall_color)
    m.wall("metal", Wnorth, color=wall_color)
    # roofs: wing flat, tall block one plane, fin as a sloped wall (no roof over it)
    m.polygon("roof_bitumen", [P3(0, 0), P3(TALL_U, 0), P3(TALL_U, DEPTH), P3(0, DEPTH)], zg + WING_H, color=roof_color)
    top = [P3z(TALL_U, 0, APEX_H), P3z(FRONT_L, 0, rz(FRONT_L, 0)), P3z(FRONT_L, DEPTH, rz(FRONT_L, DEPTH)), P3z(TALL_U, DEPTH, rz(TALL_U, DEPTH))]
    m.tri("roof_bitumen", [top[0], top[1], top[2]], None, roof_color)
    m.tri("roof_bitumen", [top[0], top[2], top[3]], None, roof_color)
    # west gable of the tall block: vertical plane at u=TALL_U, from the wing roof up to the sloping roof edge
    g0, g1 = P3z(TALL_U, 0, WING_H), P3z(TALL_U, 0, APEX_H)
    g2, g3 = P3z(TALL_U, DEPTH, rz(TALL_U, DEPTH)), P3z(TALL_U, DEPTH, WING_H)
    m.tri("metal", [g0, g1, g2], None, wall_color)
    m.tri("metal", [g0, g2, g3], None, wall_color)
    coping(m, P3(TALL_U, DEPTH), P3(TALL_U, 0), zg + rz(TALL_U, DEPTH), zg + APEX_H)

    # coping bands along the top edges
    coping(m, P3(TALL_U, 0), A, zg + rz(TALL_U, 0), zg + rz(FRONT_L, 0))
    coping(m, A, B, zg + rz(FRONT_L, 0), zg + rz(FRONT_L, DEPTH))
    coping(m, B, P3(TALL_U, DEPTH), zg + rz(FRONT_L, DEPTH), zg + rz(TALL_U, DEPTH))
    coping(m, D, P3(TALL_U, 0), zg + WING_H, zg + WING_H)
    coping(m, P3(TALL_U, DEPTH), C, zg + WING_H, zg + WING_H)
    coping(m, C, D, zg + WING_H, zg + WING_H)

    # ---------------------------------------------------------------- entrance volume
    f0, f1 = P3(ENT_U0, 0.), P3(ENT_U1, 0.)
    o0, o1 = P3(ENT_U0, ENT_OUT), P3(ENT_U1, ENT_OUT)
    m.wall("stone", Wall(o0, f0, z0, zg + ENT_H), color=STONE)          # left return (faces D side)
    m.wall("stone", Wall(o1, f1, z0, zg + ENT_H), color=STONE)          # right return
    pier = 2.6
    band_v0 = 7.0               # top of the curved glass = bottom of the stone band
    glo_b = 4.3                 # bottom of the curved glass = top of the shopfront
    L = ENT_U1 - ENT_U0
    We0 = Wall(o0, o1, z0, zg + ENT_H)                                  # flat frame of the front
    m.wall("stone", We0.sub(0., pier), color=STONE)
    m.wall("stone", We0.sub(L - pier, L), color=STONE)
    # curved curtain glass + striated stone band between the piers
    chord = L - 2 * pier
    rad = chord * chord / (8 * ENT_BULGE) + ENT_BULGE / 2
    nseg = 12
    cen = np.asarray(P3((ENT_U0 + ENT_U1) / 2, ENT_OUT + ENT_BULGE)) - e3n * rad
    ang0 = math.asin(chord / 2 / rad)

    def curve(t, z, n_off=0.0):
        """Point on the curved front at parameter t 0..1, height z, n_off outwards."""
        a = -ang0 + 2 * ang0 * t
        d = e3n * math.cos(a) + e3dir * math.sin(a)
        p = cen + d * (rad - n_off)
        return (p[0], p[1], zg + z)

    if lod == 0:
        for k in range(nseg):
            t0, t1 = k / nseg, (k + 1) / nseg
            m.quad("stone", curve(t0, band_v0, -.012), curve(t1, band_v0, -.012), curve(t1, ENT_H, -.012), curve(t0, ENT_H, -.012), STONE)
            m.quad("glass_curtain", curve(t0, glo_b), curve(t1, glo_b), curve(t1, band_v0), curve(t0, band_v0), GLASS)
        e = .14 / nseg * 2
        for k in range(1, nseg):                                        # vertical mullions
            t = k / nseg
            m.quad("metal", curve(t - e, glo_b, .03), curve(t + e, glo_b, .03), curve(t + e, band_v0, .03), curve(t - e, band_v0, .03), MULL)
        for k in range(1, 3):                                           # horizontal mullions
            z = glo_b + (band_v0 - glo_b) * k / 3.
            for k2 in range(nseg):
                t0, t1 = k2 / nseg, (k2 + 1) / nseg
                m.quad("metal", curve(t0, z - .06, .03), curve(t1, z - .06, .03), curve(t1, z + .06, .03), curve(t0, z + .06, .03), MULL)
        for k in range(1, 32):                                          # striations of the stone band
            t = k / 32.
            m.quad("stone", curve(t - e / 4, band_v0, .02), curve(t + e / 4, band_v0, .02), curve(t + e / 4, ENT_H - .05, .02), curve(t - e / 4, ENT_H - .05, .02), STONE_D)
        for k in range(nseg):                                           # coping of the curved top
            t0, t1 = k / nseg, (k + 1) / nseg
            m.quad("metal", curve(t0, ENT_H - .22, .04), curve(t1, ENT_H - .22, .04), curve(t1, ENT_H, .04), curve(t0, ENT_H, .04), COPING)
    else:
        for k in range(nseg):
            t0, t1 = k / nseg, (k + 1) / nseg
            m.quad("stone", curve(t0, band_v0), curve(t1, band_v0), curve(t1, ENT_H), curve(t0, ENT_H), STONE)
            m.quad("glass_curtain", curve(t0, glo_b), curve(t1, glo_b), curve(t1, band_v0), curve(t0, band_v0), GLASS)
    # recessed ground storey: dark glass, square stone columns, fascia, doors
    m.panel("glass", We0, pier, OFF + 0.15, chord, 3.35, -1.25, GLASS_D)
    for k in range(6):
        x = pier + chord * k / 5.
        m.block("stone", We0, x - .35, OFF, .7, 4.4, -1.25, -0.05, STONE)
    m.panel("flat", We0, pier + .3, OFF + 3.5, chord - .6, 0.9, 0.02, "#101214")   # dark fascia over the doors
    for k in range(3):                                                     # door leaves
        m.panel("metal_dark", We0, pier + chord / 2 - 2.25 + k * 1.5, OFF + 0.05, .06, 2.3, -1.20, "#15181b")
    if lod == 0:
        for k in range(1, 6):                                              # horizontal joints on the piers
            z = k * 1.1
            m.panel("stone", We0, 0., OFF + z, pier, .03, 0.012, STONE_D)
            m.panel("stone", We0, L - pier, OFF + z, pier, .03, 0.012, STONE_D)
        m.panel("metal", We0, 0., OFF + ENT_H - 0.22, pier, 0.22, 0.03, COPING)
        m.panel("metal", We0, L - pier, OFF + ENT_H - 0.22, pier, 0.22, 0.03, COPING)
    # steps in front (two risers)
    m.block("concrete", We0, 3.0, OFF - 0.18, 24.0, 0.18, 0.0, 0.6, CONC)
    m.block("concrete", We0, 2.5, OFF - 0.36, 25.0, 0.18, 0.6, 1.1, CONC)

    # ---------------------------------------------------------------- panel joints + slit windows (lod 0)
    if lod == 0:
        def joints(w, u0, u1, v0, v1, hv=1.1, vv=2.6):
            for z in np.arange(v0 + OFF + hv, v1 + OFF - .1, hv):
                m.panel("metal", w, u0, z, u1 - u0, .035, 0.012, JOINT)
            for u in np.arange(u0 + vv, u1 - .1, vv):
                m.panel("metal", w, u, v0 + OFF, .03, v1 - v0, 0.012, JOINT)
        joints(Wfront, 0.3, ENT_U0 - .2, 0.3, WING_H - .3)
        joints(Wback, 0.3, TALL_U - .3, 0.3, WING_H - .3)
        joints(Wnorth, 0.3, DEPTH - .3, 0.3, WING_H - .3)
        def jwall(p, q, v0, v1):
            w = Wall(p, q, z0, zg + v1 + 1.)
            joints(w, 0.3, np.linalg.norm(np.asarray(q, float) - np.asarray(p, float)) - .3, v0, v1)
        jwall(P3(TALL_U, 0), A, 8.3, 12.8)
        # south gable: top falls from 13.1 to 7.5, so joints only low + near the front corner
        Wg2 = Wall(A, B, z0, zg + 12.0)
        joints(Wg2, 0.3, 17.0, 8.3, 11.2, hv=1.0)
        joints(Wg2, 0.3, DEPTH - .3, 6.2, 6.6, hv=1.1)
        def slot(w, u, z, h=2.4, wd=.7):
            m.panel("metal_dark", w, u - .06, OFF + z - .06, wd + .12, h + .12, 0.01, "#33475c")
            m.panel("glass", w, u, OFF + z, wd, h, -0.10, "#41607e")
        slot(Wfront, 6.5, 2.6)
        slot(Wfront, 13.5, 2.2, 2.0)
        slot(Wnorth, 30.0, 2.6)
        slot(Wback, 20.0, 2.4)
        slot(Wback, 40.0, 2.4)
        m.panel("door", Wfront, 8.0, OFF + 0.05, 1.2, 2.2, 0.02, "#3a4a58")   # service door

    # ---------------------------------------------------------------- the SkyCity logo (front face only;
    # photo 2 shows the south gable is plain blue)
    cap = 2.2
    Wlog = Wall(P3(TALL_U, 0), A, z0, zg + 15.0)
    u0 = (FRONT_L - TALL_U - LOGO_W * cap) / 2
    text(m, Wlog, u0, OFF + 9.6, "SkyCity", cap, accent, LAT, n=0.06, thick=.13)
    swoosh(m, Wlog, u0 - .6, OFF + 10.0, 2.8, cap, accent, n=0.06, flip=True)
    swoosh(m, Wlog, u0 + LOGO_W * cap + .4, OFF + 10.0, 2.8, cap, accent, n=0.06)

    # ------------------------------------------------- Fantastico parking entrance (front face, A end, under the logo;
    # photos 2 and 5): a dark ramp slot, an arched translucent-blue canopy with radial ribs,
    # and the red ФАНТАСТИКО sign band with white down-arrows on the facade above the arch.
    Wc = Wall(P3(FAS_U0, 0), P3(FAS_U1, 0), z0, zg + 3.6)
    m.panel("flat", Wc, 0., OFF + 0.0, FAS_U1 - FAS_U0, 3.4, 0.02, "#101c26")        # dark slot of the ramp
    nseg = 10
    CANO_HW = CANO_H                     # height of the arch at the wall
    CANO_DROP = 1.05                     # fall of the arch towards the outer edge

    def cq(u, t, dz=0.0):
        """Point on the canopy arch: u along the front, t 0 (wall) .. 1 (outer edge)."""
        p = P3(u, 0, 0.)
        return (p[0] + e3n[0] * CANO_OUT * t, p[1] + e3n[1] * CANO_OUT * t,
                zg + CANO_HW - CANO_DROP * t * t + dz)

    for k in range(nseg):                                            # arched roof + underside: full-width segments
        t0, t1 = k / nseg, (k + 1) / nseg
        u0, u1 = FAS_U0, FAS_U1
        m.quad("metal", cq(u0, t1), cq(u1, t1), cq(u1, t0), cq(u0, t0), CANO)                       # top, normal up
        m.quad("metal", cq(u0, t0, -.07), cq(u1, t0, -.07), cq(u1, t1, -.07), cq(u0, t1, -.07), CANO)  # underside, normal down
    if lod == 0:
        for k in range(1, 9):                                        # radial ribs on the underside
            u = FAS_U0 + (FAS_U1 - FAS_U0) * k / 9
            e = .06
            for j in range(nseg):
                t0, t1 = j / nseg, (j + 1) / nseg
                m.quad("metal", cq(u - e, t0, -.09), cq(u + e, t0, -.09), cq(u + e, t1, -.09), cq(u - e, t1, -.09), CANO_R)
    for uu, rev in ((FAS_U0, False), (FAS_U1, True)):                # side cheeks closing the arch
        pa = P3(uu, 0, 0.)
        pts = [(pa[0], pa[1], zg + CANO_HW)]
        for j in range(1, nseg + 1):
            t = j / nseg
            pts.append((pa[0] + e3n[0] * CANO_OUT * t, pa[1] + e3n[1] * CANO_OUT * t, zg + CANO_HW - CANO_DROP * t * t))
        pts.append((pa[0], pa[1], zg + 0.0))
        if rev:
            pts = pts[::-1]
        for j in range(1, len(pts) - 1):
            m.tri("metal", [pts[0], pts[j], pts[j + 1]], None, CANO)
    # sign band on the facade above the arch: blue board, red letters, white down-arrows
    Wfas = Wall(P3(FAS_U0 - 1.5, 0), P3(FAS_U1 + 1.5, 0), z0, zg + 6.0)
    SB0, SB1 = 1.5, FAS_U1 - FAS_U0 + 1.5                            # band starts 1.5 m before the ramp
    m.panel("flat", Wfas, SB0 - .3, OFF + 3.75, SB1 - SB0 + .6, 1.35, .06, FASS)
    if lod == 0:
        tw = sum(CYR[c][0] + .04 for c in "ФАНТАСТИКО") * .72
        text(m, Wfas, SB0 + (SB1 - SB0 - tw) / 2, OFF + 4.0, "ФАНТАСТИКО", .72, RED, CYR, n=0.10, thick=.16, gap=.04)
        for xa in (SB0 + .25, SB1 - .75):                            # white down-arrows at both ends
            m.panel("flat", Wfas, xa, OFF + 4.05, .5, .16, .10, "#e8eaec")
            m.tri("flat", [Wfas.at(xa + .25, OFF + 3.82, .10), Wfas.at(xa + .5, OFF + 4.05, .10), Wfas.at(xa, OFF + 4.05, .10)], None, "#e8eaec")

    m.cover(b["id"])