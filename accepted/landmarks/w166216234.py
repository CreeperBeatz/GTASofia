"""National Polytechnic Museum (Национален политехнически музей), Опълченска 66, Krasno Selo.

Data: one 4-level rectangular block, 39.4 x 24.4 m, eaves zg+11.4 m (4 x 2.85 m
floors), entrance on edge 0 at u=5.36. Photo cityphotos/w166216234_2.jpg (from
the street in front of edge 0) shows: sun-faded grey-beige plaster with a darker
ground band and a cream string course, tall white-framed windows two per bay, a
steep grey tile gable roof (ridge along the long axis) with roof windows and a
chimney, and a street frontage: beige panel wall with a huge blue museum banner
in a white frame, a white guard pillar with notice board, a black iron gate and
railing, and big dark steel letters "ПМ" on the wall.

Params: wall_color, roof_color, accent."""
import math

from ks import Wall, Opening
from parts.roofs import pitched_roof
from parts import entrances as ENT
from parts import windows as WIN

C_WALL = "#b6b1a4"          # grey-beige plaster, sun-faded
C_PLINTH = "#8f8a7d"        # darker ground band
C_BAND = "#ded7c3"          # cream string course
C_GABLE = "#d9d5c9"         # light plaster on the gable ends, as in the photo
C_ROOF = "#8f8c82"          # light grey tile roof (the photo roof is pale)
C_FENCE = "#cfc9b9"         # beige fence panels
C_CAP = "#d9d4c6"           # fence / pillar cap
C_PILLAR = "#e5e3da"        # whitewashed guard pillar
C_IRON = "#33363a"          # black iron gate and railing
C_LETTER = "#4b5056"        # dark steel letters
C_BANNER = "#2d5f92"        # museum blue banner
C_FRAME = "#e8e6e0"         # white banner frame

FL = 2.85                   # storey height
PITCH = 40                  # roof pitch, degrees (the photo gable is very steep)
FENCE_OFF = 1.4             # fence stand-off from the street wall


def _n(a, b, c):
    return ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
            (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
            (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _q(m, mat, a, b, c, d, color, ref):
    """Quad a,b,c,d seen CCW from outside; reverses it so the normal faces ref."""
    n = _n(a, b, c)
    if n[0] * (ref[0] - a[0]) + n[1] * (ref[1] - a[1]) + n[2] * (ref[2] - a[2]) < 0:
        m.quad(mat, a, d, c, b, color)
    else:
        m.quad(mat, a, b, c, d, color)


def _tri(m, mat, a, b, c, color, ref):
    """Triangle a,b,c; reverses it so the normal faces ref."""
    n = _n(a, b, c)
    if n[0] * (ref[0] - a[0]) + n[1] * (ref[1] - a[1]) + n[2] * (ref[2] - a[2]) < 0:
        b, c = c, b
    m.tri(mat, [a, b, c], color=color)


def _out(p, q, z, d=2.0):
    """A point d metres outside the CCW outline edge p->q, at height z."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-6
    return ((p[0] + q[0]) / 2 + dy / L * d, (p[1] + q[1]) / 2 - dx / L * d, z)


def _bar3(m, w, u0, v0, u1, v1, t, n0, n1, color):
    """One stroke of a sign letter: a closed bar from (u0,v0) to (u1,v1), n0..n1 out."""
    dx, dy = u1 - u0, v1 - v0
    L = math.hypot(dx, dy) or 1e-6
    px, py = -dy / L * t / 2, dx / L * t / 2
    a, b = w.at(u0 + px, v0 + py, n0), w.at(u1 + px, v1 + py, n0)
    c, d = w.at(u1 - px, v1 - py, n0), w.at(u0 - px, v0 - py, n0)
    a2, b2, c2, d2 = w.at(u0 + px, v0 + py, n1), w.at(u1 + px, v1 + py, n1), \
        w.at(u1 - px, v1 - py, n1), w.at(u0 - px, v0 - py, n1)
    m.quad("metal_dark", a2, b2, c2, d2, color)                      # front
    m.quad("metal_dark", d2, c2, c, d, color)                        # end
    m.quad("metal_dark", a, b, b2, a2, color)                        # side
    m.quad("metal_dark", d, a, a2, d2, color)                        # side
    m.quad("metal_dark", b, c, c2, b2, color)                        # side
    m.quad("metal_dark", d, c, b, a, color)                          # back


def _letters(m, w, u0, v0, color):
    """Steel letters П and М, 1.4 m tall, .16 strokes, 10 cm proud of the wall."""
    t, H, wl, gap, wm = .16, 1.4, 1.2, .5, 1.6
    _bar3(m, w, u0, v0, u0, v0 + H, t, .02, .12, color)
    _bar3(m, w, u0 + wl, v0, u0 + wl, v0 + H, t, .02, .12, color)
    _bar3(m, w, u0 - t / 2, v0 + H - t / 2, u0 + wl + t / 2, v0 + H - t / 2, t, .02, .12, color)
    u1 = u0 + wl + gap
    _bar3(m, w, u1, v0, u1, v0 + H, t, .02, .12, color)
    _bar3(m, w, u1 + wm, v0, u1 + wm, v0 + H, t, .02, .12, color)
    _bar3(m, w, u1, v0 + H, u1 + wm / 2, v0 + H - .62, t, .02, .12, color)
    _bar3(m, w, u1 + wm / 2, v0 + H - .62, u1 + wm, v0 + H, t, .02, .12, color)
    return u1 + wm


def build(b, m, lod, r, P):
    WALL = P.get("wall_color", C_WALL)
    ROOF = P.get("roof_color", C_ROOF)
    ring = b["ring"]
    zg, z0, z1 = b.zg, b.z0, b.z1
    gv = zg - z0
    rise = math.tan(math.radians(PITCH)) * min(math.dist(ring[1], ring[2]), math.dist(ring[3], ring[0])) / 2
    cx, cy = sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4

    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=WALL, top=False)
        # gable massing: two vertical end triangles + two slope quads
        e1p, e1q = ring[1], ring[2]
        e3p, e3q = ring[3], ring[0]
        ap1 = ((e1p[0] + e1q[0]) / 2, (e1p[1] + e1q[1]) / 2, z1 + rise)
        ap2 = ((e3p[0] + e3q[0]) / 2, (e3p[1] + e3q[1]) / 2, z1 + rise)
        _tri(m, "flat", (*e1p, z1), (*e1q, z1), ap1, C_ROOF, _out(e1p, e1q, z1 + rise / 2))
        _tri(m, "flat", (*e3p, z1), (*e3q, z1), ap2, C_ROOF, _out(e3p, e3q, z1 + rise / 2))
        _q(m, "flat", (*ring[0], z1), (*ring[1], z1), ap1, ap2, C_ROOF, (cx, cy, z1 + rise + 2))
        _q(m, "flat", (*ring[3], z1), (*ring[2], z1), ap1, ap2, C_ROOF, (cx, cy, z1 + rise + 2))
        return

    # ---------------------------------------------------------------- walls
    walls = [Wall(ring[i], ring[(i + 1) % 4], z0, z1) for i in range(4)]
    Ls = [w.L for w in walls]
    ent = (b.get("entrances") or [{}])[0]
    ent_u = ent.get("at", 5.36)

    ops = {i: [] for i in range(4)}
    for i, w in enumerate(walls):
        if w.L < 1.2:
            continue
        n = max(1, round(w.L / 3.2))
        pitch = w.L / n
        gap = .3
        ww = min(1.05, (pitch - 1.0 - gap) / 2)               # two tall lights per bay
        for k in range(n):
            cu = pitch * (k + .5)
            for fl in range(4):
                v0 = gv + fl * FL + .78
                if i == 0 and fl == 0 and abs(cu - ent_u) < 2.4:
                    continue                                  # entrance bay
                for s in (-1, 1):
                    ops[i].append(Opening(cu + s * (gap + ww) / 2 - ww / 2, v0, ww, 1.95, depth=.16))
    ops[0].append(Opening(ent_u - 1.45, gv, 2.9, 2.3, depth=.25))

    for i, w in enumerate(walls):
        m.wall("plaster", w, color=WALL, openings=ops[i])
        # windows into their openings
        if lod == 0:
            for op in ops[i]:
                if op.u + op.w > ent_u - 1.5 and op.u < ent_u + 1.5 and op.v < gv + .1 and op.v + op.h > gv + 2:
                    continue
                st = "white" if r.random() > .12 else "brown"
                WIN.window(m, w, op.u, op.v, op.w, op.h, lod, style=st, r=r,
                           blind=r.random() < .1)

    # ground band + string course: separate walls 2 cm proud (no z-fighting)
    for i, w in enumerate(walls):
        n = w.n
        p2 = (w.p[0] + n[0] * .02, w.p[1] + n[1] * .02)
        if i == 0:
            # split around the entrance so the band does not cross the door
            pa = (p2[0] + w.d[0] * (ent_u - 1.7), p2[1] + w.d[1] * (ent_u - 1.7))
            pb = (p2[0] + w.d[0] * (ent_u + 1.7), p2[1] + w.d[1] * (ent_u + 1.7))
            qb = (w.q[0] + n[0] * .02, w.q[1] + n[1] * .02)
            for a, bq in ((p2, pa), (pb, qb)):
                m.wall("plaster", Wall(a, bq, z0, zg + .85), color=C_PLINTH)
                m.wall("plaster", Wall(a, bq, zg + 2.72, zg + 3.06), color=C_BAND)
        else:
            m.wall("plaster", Wall(p2, (w.q[0] + n[0] * .02, w.q[1] + n[1] * .02), z0, zg + .85), color=C_PLINTH)
            m.wall("plaster", Wall(p2, (w.q[0] + n[0] * .02, w.q[1] + n[1] * .02), zg + 2.72, zg + 3.06), color=C_BAND)

    # entrance
    ENT.entrance(m, walls[0], ent_u, gv, lod, "modern", r)
    # plain name plaque beside the door
    m.panel("concrete", walls[0], ent_u + 1.9, gv + 1.35, 1.0, .55, .05, "#4a4640")
    m.panel("concrete", walls[0], ent_u + 1.98, gv + 1.43, .84, .39, .06, "#8d887c")

    # ---------------------------------------------------------------- roof
    if lod == 1:
        # pitched_roof's stepped planes fall apart at 40 deg (floating ridge,
        # open risers); draw the clean gable massing directly instead
        e1p, e1q = ring[1], ring[2]
        e3p, e3q = ring[3], ring[0]
        ap1 = ((e1p[0] + e1q[0]) / 2, (e1p[1] + e1q[1]) / 2, z1 + rise)
        ap2 = ((e3p[0] + e3q[0]) / 2, (e3p[1] + e3q[1]) / 2, z1 + rise)
        _tri(m, "plaster", (*e1p, z1), (*e1q, z1), ap1, C_GABLE, _out(e1p, e1q, z1 + rise / 2))
        _tri(m, "plaster", (*e3p, z1), (*e3q, z1), ap2, C_GABLE, _out(e3p, e3q, z1 + rise / 2))
        _q(m, "roof_tile", (*ring[0], z1), (*ring[1], z1), ap1, ap2, C_ROOF, (cx, cy, z1 + rise + 2))
        _q(m, "roof_tile", (*ring[3], z1), (*ring[2], z1), ap1, ap2, C_ROOF, (cx, cy, z1 + rise + 2))
        # chimney on the ridge (ridge passes over the centroid)
        rcx, rcy = cx, cy
        cs = .35
        chr = [(rcx - cs, rcy - cs), (rcx + cs, rcy - cs), (rcx + cs, rcy + cs), (rcx - cs, rcy + cs)]
        m.prism("plaster", chr, z1 + rise * .55, z1 + rise + .9, color="#7d6a5c")
    if lod == 0:
        pitched_roof(m, b, z1, lod, r, "gabled", PITCH, .55, ROOF, dormers=0, chimneys=1)
    # plaster gable-end overlays 3 cm proud of the facade (match the wall colour)
    if lod == 0:
        for i in (1, 3):
            w = walls[i]
            n = w.n
            g = Wall((w.p[0] + n[0] * .03, w.p[1] + n[1] * .03),
                     (w.q[0] + n[0] * .03, w.q[1] + n[1] * .03), z1, z1)
            a = g.at(0, 0)
            bq = g.at(w.L, 0)
            top = g.at(w.L / 2, rise)
            _tri(m, "plaster", a, bq, top, C_GABLE, _out(w.p, w.q, z1 + rise / 2, 1.0))

    # ---------------------------------------------------------------- street frontage
    w0 = walls[0]
    n = w0.n
    f0 = (w0.p[0] + n[0] * FENCE_OFF, w0.p[1] + n[1] * FENCE_OFF)
    f1 = (w0.q[0] + n[0] * FENCE_OFF, w0.q[1] + n[1] * FENCE_OFF)
    fw = Wall(f0, f1, z0, zg + 3.0)
    Lf = fw.L
    gu0, gu1 = ent_u - 1.9, ent_u + 1.9                      # gate opening, aligned with the door
    zt = lambda h: h - z0                                    # absolute height -> wall v

    def solid(u0, u1, hgt):
        m.block("concrete_panel", fw, u0, zt(zg - .6), u1 - u0, zt(hgt) - zt(zg - .6), -.16, 0.0, C_FENCE)
        m.block("concrete", fw, u0 - .02, zt(hgt), u1 - u0 + .04, .07, -.2, .04, C_CAP)
        if lod == 0:                                          # panel joints, as on the photo
            u = u0 + 2.45
            while u < u1 - .3:
                m.block("concrete", fw, u - .012, zt(zg - .3), .024, zt(hgt - .12) - zt(zg - .3), .0, .012, "#b3ad9d")
                u += 2.45

    def railing(u0, u1):
        m.block("concrete_panel", fw, u0, zt(zg - .6), u1 - u0, zt(zg + .7) - zt(zg - .6), -.14, 0.0, C_FENCE)
        m.block("concrete", fw, u0 - .02, zt(zg + .7), u1 - u0 + .04, .06, -.18, .03, C_CAP)
        if lod == 0:
            npk = max(2, int((u1 - u0) / .18))
            for k in range(npk + 1):
                u = u0 + (u1 - u0) * (k + .5) / (npk + 1)
                m.block("metal_dark", fw, u - .03, zt(zg + .7), .06, zt(zg + 2.05) - zt(zg + .7), -.02, .02, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + 2.05), u1 - u0, .05, -.02, .02, C_IRON)

    # sections along the frontage, in the order of the photo: banner wall | guard
    # pillar | gate | railing | solid wall with the steel letters
    bw1 = gu0 - .75
    solid(0, bw1, zg + 2.9)
    pu = bw1
    m.block("plaster", fw, pu, zt(zg - .6), .6, zt(zg + 3.1) - zt(zg - .6), -.25, .25, C_PILLAR)
    m.block("concrete", fw, pu - .05, zt(zg + 3.1), .7, .09, -.29, .29, C_CAP)
    # notice board + poster case on the pillar, street face
    m.panel("concrete", fw, pu + .08, zt(zg + 2.35), .44, .5, .27, "#7d8894")
    m.panel("concrete", fw, pu + .05, zt(zg + 1.15), .5, .7, .27, "#d9d6cc")
    rl1 = min(gu1 + 7.5, Lf - 8.0)
    railing(gu1, rl1)
    solid(rl1, Lf, zg + 2.9)
    # iron gate leaves in the opening
    if lod == 0:
        leaf = (gu1 - gu0) / 2
        for s in (0, 1):
            u0 = gu0 + s * leaf
            m.block("metal_dark", fw, u0, zt(zg + .05), .06, zt(zg + 2.15) - zt(zg + .05), -.025, .025, C_IRON)
            m.block("metal_dark", fw, u0 + leaf - .06, zt(zg + .05), .06, zt(zg + 2.15) - zt(zg + .05), -.025, .025, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + 2.15), leaf, .06, -.025, .025, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + .05), leaf, .05, -.025, .025, C_IRON)
            nb = max(3, int(leaf / .17))
            for k in range(nb):
                u = u0 + leaf * (k + .5) / nb
                m.block("metal_dark", fw, u - .025, zt(zg + .1), .05, zt(zg + 2.15) - zt(zg + .1), -.02, .02, C_IRON)
    else:
        m.panel("metal_dark", fw, gu0, zt(zg + .1), gu1 - gu0, zt(zg + 2.1) - zt(zg + .1), .0, C_IRON)

    # blue banner on the solid wall left of the pillar
    bu0, bu1 = .25, bw1 - .25
    if bu1 - bu0 > 2:
        m.panel("flat", fw, bu0, zt(zg + .15), bu1 - bu0, zt(zg + 2.7) - zt(zg + .15), .03, C_BANNER)
        fr = .09
        m.block("concrete", fw, bu0 - .03, zt(zg + 2.7 - fr), bu1 - bu0 + .06, fr, .03, .07, C_FRAME)
        m.block("concrete", fw, bu0 - .03, zt(zg + .15), bu1 - bu0 + .06, fr, .03, .07, C_FRAME)
        m.block("concrete", fw, bu0 - .03, zt(zg + .15), fr, zt(zg + 2.7) - zt(zg + .15), .03, .07, C_FRAME)
        m.block("concrete", fw, bu1 - .03, zt(zg + .15), fr, zt(zg + 2.7) - zt(zg + .15), .03, .07, C_FRAME)

    # steel letters ПМ on the long solid section, high on the wall
    if lod == 0:
        uL = min(rl1 + 1.2, Lf - 4.5)
        _letters(m, fw, uL, zt(zg + 1.35), C_LETTER)