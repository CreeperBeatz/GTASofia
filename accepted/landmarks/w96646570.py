"""Софийска синагога (Sofia Synagogue, 16 Георги Вашингтон, 1909).

Moorish-revival synagogue: a 28.5 x 39.3 m block with striped masonry
(pink-tan stone bands alternating with red brick courses). The MAIN
FACADE on the west is a white central section (13.8 m wide) carrying a
scalloped relief arch with six Star-of-David roundels over three door
bays with tan columns; flanking side sections have twin arched lights,
ochre triangle friezes and white pediments with domes behind; corner
turrets with ribbed domes frame a low melon-ribbed central dome.
Heights follow the photos (~21 m to the turret stars), not the OSM 31 m.

Params: wall_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening

# ---- colours (muted, sun-faded)
STONE = "#c8ab92"        # pink-tan stone bands of the stripe work
BRICK = "#9c5a43"        # red brick courses
WHITE = "#e9e5da"        # painted trim, arcades, arch bands
CREAM = "#e3d6bd"        # tympanum / niche fills
OCHRE = "#c9a87e"        # relief field inside the great arch
DOME = "#3e4348"         # dark weathered dome
RIB = "#33383d"
GLASS = "#343b41"        # dark window recess
COLUMN = "#c9bda6"       # tan columns
PLINTH = "#c4b699"
ROOF = "#4b4a45"
STAR = "#f0ead6"

# ---- plan / heights above ground (metres)
PLINTH_H = 0.70
EAVES = 13.35            # side-section wall top (box cornice below)
CORN1 = 13.95            # box cornice top = side roof
CEN0 = 15.20             # central-section cornice bottom
CEN1 = 16.15             # central-section cornice top = attic floor
ATTIC1 = 17.85           # attic arcade top / balustrade
PYL1 = 19.30             # central pylon top
TSH0, TSH1 = 12.90, 15.90   # turret shaft
TBE1, TCAP1 = 18.60, 18.95  # turret belfry top / cap top
BAY_W = 13.80            # central section width on the main facade
SIDE_W = 5.60            # side bay width
TUR_U = 5.90             # turret centres from facade centre
SDM_U = 9.60             # side dome centres from facade centre
TWR = 1.20               # half width of a turret shaft
DOME_C_R = 4.70          # central dome radius
DOME_S_R = 2.50          # side dome radius


def _tint(c, f):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def _seg(m, w, a, b, t, n, color):
    """One stroke in a wall frame: line a->b, width t, at offset n."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def _star(m, w, cu, cv, r, n, color):
    """Star of David as two overlapping triangle outlines."""
    for k in range(2):
        a0 = math.pi / 2 + k * math.pi / 3
        p = [(cu + r * math.cos(a0 + j * 2 * math.pi / 3), cv + r * math.sin(a0 + j * 2 * math.pi / 3))
             for j in range(4)]
        for i in range(3):
            _seg(m, w, p[i], p[i + 1], r * .14, n, color)


def _fan(m, w, cu, cv, r0, r1, n, color, a0=0.0, a1=math.pi, seg=12, mat="plaster"):
    """Semi-annular band (full ring when a1-a0 = 2pi) in a wall frame."""
    for i in range(seg):
        t0 = a0 + (a1 - a0) * i / seg
        t1 = a0 + (a1 - a0) * (i + 1) / seg
        m.quad(mat, w.at(cu + r0 * math.cos(t0), cv + r0 * math.sin(t0), n),
               w.at(cu + r1 * math.cos(t0), cv + r1 * math.sin(t0), n),
               w.at(cu + r1 * math.cos(t1), cv + r1 * math.sin(t1), n),
               w.at(cu + r0 * math.cos(t1), cv + r0 * math.sin(t1), n), color)


def _disc(m, w, cu, cv, r, n, color, seg=12, mat="glass"):
    for i in range(seg):
        t0 = 2 * math.pi * i / seg
        t1 = 2 * math.pi * (i + 1) / seg
        m.tri(mat, [w.at(cu, cv, n), w.at(cu + r * math.cos(t0), cv + r * math.sin(t0), n),
                    w.at(cu + r * math.cos(t1), cv + r * math.sin(t1), n)], None, color)


def _col(m, x, y, z0, z1, rad, color, sides=8):
    m.prism("plaster", [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in
                        np.linspace(0, 2 * math.pi, sides, endpoint=False)], z0, z1, top=False, color=color)


def _dome(m, cx, cy, z, r, h, sides, color, rib=False, finial=0.0, star=False):
    """Ribbed dome: revolve + meridian ribs + optional spike and star finial."""
    prof = [(r, 0), (r * .99, h * .18), (r * .93, h * .40), (r * .80, h * .62),
            (r * .58, h * .82), (r * .30, h * .95), (r * .06, h)]
    m.revolve("roof_metal", prof, (cx, cy, z), sides=sides, color=color, smooth=False)
    if rib:
        step = max(1, sides // 10)
        for k in range(0, sides, step):
            a = 2 * math.pi * k / sides
            pts = [(cx + (rr - .03) * math.cos(a), cy + (rr - .03) * math.sin(a), z + hh + .02)
                   for rr, hh in prof]
            m.tube("roof_metal", pts, .03, 4, RIB)
    if finial:
        m.tube("metal", [(cx, cy, z + h - .05), (cx, cy, z + h + finial)], .04, 5, STAR)
        if star:
            w = Wall((cx - 1, cy), (cx + 1, cy), z + h + finial - .5, z + h + finial + .6)
            _star(m, w, 1.0, .5, .30, 0, STAR)


def _stripe(m, w, v0, v1, skip, color):
    """One brick course as quads proud of a wall, skipping opening u-ranges."""
    us = [0.02, w.L - .02]
    for (a, b) in skip:
        us += [a - .05, a + .05, b - .05, b + .05]
    us = sorted(set(max(.02, min(w.L - .02, u)) for u in us))
    for a, b in zip(us, us[1:]):
        if b - a < .1:
            continue
        mid = (a + b) / 2
        if any(s0 < mid < s1 for s0, s1 in skip):
            continue
        m.quad("brick", w.at(a, v0, .02), w.at(b, v0, .02), w.at(b, v1, .02), w.at(a, v1, .02), color)


def build(b, m, lod, r, P):
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or STONE
    ac = P.get("accent") or WHITE
    poly = Polygon(ring)
    cen = np.array(poly.centroid.coords)[0]
    walls = [Wall(ring[i], ring[(i + 1) % n], z0, Z(EAVES)) for i in range(n)]
    Wf, Wn, We, Ws = walls[2], walls[1], walls[0], walls[3]     # main = west
    uc = Wf.L / 2.0
    c0, c1 = uc - BAY_W / 2, uc + BAY_W / 2
    s0, s1 = c0 - SIDE_W, c1 + SIDE_W
    fwd = np.array(Wf.at(uc, 0))[:2] - cen
    fwd = fwd / np.hypot(*fwd)          # outward from the main facade

    if lod == 2:
        m.prism("flat", ring, z0, Z(EAVES), top=False, color=wc)
        m.prism("flat", ring, Z(EAVES), Z(CORN1), top=False, color=ac)
        m.polygon("flat", ring, Z(CORN1 - .02), (), ROOF)
        m.prism("flat", ring, z0, Z(PLINTH_H), top=False, color=_tint(PLINTH, 1.0))
        m.block("flat", Wf, c0, gv + PLINTH_H, BAY_W, CEN1 - PLINTH_H, -.02, .45, ac)
        m.block("flat", Wf, uc - 4.8, gv + CEN1, 9.6, ATTIC1 - CEN1, .45, .62, ac)
        m.block("flat", Wf, uc - 1.25, gv + CEN1, 2.5, PYL1 - CEN1, .60, .80, ac)
        q = np.array(Wf.at(uc, 0))[:2] - fwd * 9.0
        m.revolve("flat", [(DOME_C_R, 0), (DOME_C_R * .55, DOME_C_R * .6), (.05, DOME_C_R * .62)],
                  (*q, Z(17.0)), sides=6, color=DOME)
        for s in (-1, 1):
            q2 = np.array(Wf.at(uc + s * SDM_U, 0))[:2] - fwd * 3.0
            m.revolve("flat", [(DOME_S_R, 0), (DOME_S_R * .5, DOME_S_R * .6), (.04, DOME_S_R * .66)],
                      (*q2, Z(14.5)), sides=6, color=DOME)
        for w, fw in ((Wf, fwd), (We, -fwd)):
            for su in (-1, 1):
                c = np.array(w.at(uc + su * TUR_U, 0))[:2] - fw * .4
                m.prism("flat", [(c[0] + 1.35 * math.cos(t), c[1] + 1.35 * math.sin(t)) for t in
                                 np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4],
                        Z(TSH1), Z(TCAP1), color=ac)
                m.revolve("flat", [(1.5, 0), (.9, .9), (.04, 1.5)], (*c, Z(TCAP1)), sides=6, color=DOME)
        m.cover(b.id)
        return

    if lod == 1:
        m.prism("plaster", ring, z0, Z(EAVES), top=False, color=wc)
        m.prism("stone", list(poly.buffer(.06, join_style=2).exterior.coords)[:-1], z0, Z(PLINTH_H),
                top=False, color=PLINTH)
        m.prism("plaster", ring, Z(EAVES), Z(CORN1), top=False, color=ac)
        m.polygon("roof_bitumen", ring, Z(CORN1 - .02), (), ROOF)
        m.block("plaster", Wf, c0, gv + PLINTH_H, BAY_W, CEN1 - PLINTH_H, -.02, .45, WHITE)
        m.block("plaster", Wf, uc - 7.1, gv + CEN0, 14.2, CEN1 - CEN0, .45, .70, ac)
        m.block("plaster", Wf, uc - 4.8, gv + CEN1, 9.6, ATTIC1 - CEN1, .45, .62, ac)
        m.block("plaster", Wf, uc - 1.25, gv + CEN1, 2.5, PYL1 - CEN1, .60, .80, WHITE)
        m.block("door", Wf, uc - 1.15, gv + PLINTH_H, 2.3, 3.5, .46, .50, _tint(GLASS, .8))
        for w, fw in ((Wf, fwd), (We, -fwd)):
            for su in (-1, 1):
                cu = uc + su * TUR_U
                c = np.array(w.at(cu, 0))[:2] - fw * .4
                m.prism("plaster", [(c[0] + 1.35 * math.cos(t), c[1] + 1.35 * math.sin(t)) for t in
                                    np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4],
                        Z(TSH1), Z(TCAP1), top=False, color=WHITE)
                m.revolve("roof_metal", [(1.5, 0), (.9, .9), (.04, 1.5)], (*c, Z(TCAP1)),
                          sides=8, color=DOME, smooth=False)
        for s in (-1, 1):
            q = np.array(Wf.at(uc + s * SDM_U, 0))[:2] - fwd * 3.0
            m.prism("plaster", [(q[0] + 2.4 * math.cos(t), q[1] + 2.4 * math.sin(t)) for t in
                                np.linspace(0, 2 * math.pi, 12, endpoint=False)], Z(CORN1 - .1), Z(14.6),
                    top=False, color=WHITE)
            m.revolve("roof_metal", [(DOME_S_R, 0), (DOME_S_R * .55, DOME_S_R * .6), (.04, DOME_S_R * .68)],
                      (*q, Z(14.5)), sides=8, color=DOME, smooth=False)
        q = np.array(Wf.at(uc, 0))[:2] - fwd * 9.0
        m.revolve("roof_metal", [(DOME_C_R, 0), (DOME_C_R * .6, DOME_C_R * .5), (.05, DOME_C_R * .56)],
                  (*q, Z(17.0)), sides=10, color=DOME, smooth=False)
        for w in (Wn, Ws):
            for bc in (6.6, 19.6, 32.6):
                m.panel("glass", w, bc - .8, gv + 4.6, 1.6, 4.8, .04, GLASS)
        for bc in (uc - 10.5, uc + 10.5):
            for s in (-1, 1):
                m.panel("glass", Wf, bc + s * 1.45 - .72, gv + 4.6, 1.44, 4.7, .04, GLASS)
        for cu in (5.5, 11.0, 17.5, 23.0):
            m.panel("glass", We, cu - .7, gv + 5.6, 1.4, 3.0, .04, GLASS)
        m.cover(b.id)
        return

    # opening u-ranges per wall (so the brick courses skip them)
    skip = {0: [], 1: [], 2: [], 3: []}
    cuts = {0: [], 1: [], 2: [], 3: []}

    def rect(wi, w, u0, v0, wd, hh):
        cuts[wi].append(Opening(u0, gv + v0, wd, hh, .18))
        skip[wi].append((u0, u0 + wd))
        m.panel("glass", w, u0 + .05, gv + v0 + .05, wd - .10, hh - .10, -.14, GLASS)
        m.block("stone", w, u0 - .1, gv + v0 - .12, wd + .2, .12, .02, .08, ac)

    # ---- side walls (north/south): tall arched lights + triangle frieze
    for wi, w in ((1, Wn), (3, Ws)):
        for bc in (6.6, 19.6, 32.6):
            rect(wi, w, bc - .7, .9, 1.4, 1.5)                      # ground opening
            rect(wi, w, bc - .8, 4.6, 1.6, 4.0)                     # tall light
            _fan(m, w, bc, gv + 8.6, .78, 1.02, .04, ac, 0, math.pi, 8)
            _disc(m, w, bc, gv + 8.6, .78, -.10, GLASS, 10)
            for s in (-1, 1):
                m.block("plaster", w, bc + s * .92 - .12, gv + 4.6, .24, 4.0, .02, .10, ac)
            m.block("plaster", w, bc - 1.15, gv + 4.3, 2.3, .3, .02, .10, ac)
            m.panel("plaster", w, bc - 1.8, gv + 2.7, 3.6, 1.5, .04, OCHRE)
            for k in range(3):
                u0 = bc - 1.8 + k * 1.2
                m.tri("plastic", [w.at(u0 + .12, gv + 2.8, .06), w.at(u0 + 1.08, gv + 2.8, .06),
                                  w.at(u0 + .6, gv + 4.1, .06)], None, WHITE)
            m.block("plaster", w, bc - 1.25, gv + 8.9, 2.5, .35, .02, .12, ac)

    # ---- main facade side bays: twin lights, ochre frieze, white pediment
    for bc in (uc - 10.5, uc + 10.5):
        for s in (-1, 1):
            cu = bc + s * 1.45
            rect(2, Wf, cu - .72, 4.6, 1.44, 4.0)
            _fan(m, Wf, cu, gv + 8.6, .72, .96, .06, ac, 0, math.pi, 8)
            _disc(m, Wf, cu, gv + 8.6, .72, -.10, GLASS, 10)
            m.block("plaster", Wf, cu - .86, gv + 4.6, .2, 4.0, .02, .10, ac)
        _col(m, *np.array(Wf.at(bc, 0))[:2], Z(1.1), Z(8.6), .16, COLUMN)
        m.block("plaster", Wf, bc - .26, gv + 8.6, .52, .35, .02, .16, _tint(COLUMN, .95))
        m.block("plaster", Wf, bc - .3, gv + 8.95, .6, .2, .02, .2, ac)
        rect(2, Wf, bc - 2.1, .9, 1.5, 1.5)
        rect(2, Wf, bc + .6, .9, 1.5, 1.5)
        m.panel("plaster", Wf, bc - 2.2, gv + 2.7, 4.4, 1.5, .04, OCHRE)
        for k in range(3):
            u0 = bc - 2.2 + k * 1.4667
            m.tri("plastic", [Wf.at(u0 + .14, gv + 2.8, .06), Wf.at(u0 + 1.32, gv + 2.8, .06),
                              Wf.at(u0 + .73, gv + 4.1, .06)], None, WHITE)
        m.block("plaster", Wf, bc - 2.6, gv + 4.3, 5.2, .3, .02, .10, ac)
        m.block("plaster", Wf, bc - 2.9, gv + 9.9, 5.8, .5, .02, .14, ac)   # entablature
        m.block("plaster", Wf, bc - 2.6, gv + 10.4, 5.2, .12, .02, .10, ac)
        m.tri("plastic", [Wf.at(bc - 2.6, gv + 10.52, .05), Wf.at(bc + 2.6, gv + 10.52, .05),
                          Wf.at(bc, gv + 12.75, .05)], None, WHITE)
        m.tri("plastic", [Wf.at(bc - 1.7, gv + 10.65, .07), Wf.at(bc + 1.7, gv + 10.65, .07),
                          Wf.at(bc, gv + 12.25, .07)], None, OCHRE)
        _disc(m, Wf, bc, gv + 11.35, .34, .09, WHITE, 10, mat="plastic")
        _star(m, Wf, bc, gv + 11.35, .24, .10, _tint(OCHRE, .8))
        for s in (-1, 1):
            _seg(m, Wf, (bc + s * 2.6, gv + 10.52), (bc, gv + 12.75), .2, .09, ac)
        m.block("plaster", Wf, bc - .4, gv + 12.6, .8, .45, .04, .12, CREAM)

    # ---- rear facade: plain rectangular windows
    for cu in (5.5, 11.0, 17.5, 23.0):
        rect(0, We, cu - .7, 5.6, 1.4, 3.0)
        m.block("stone", We, cu - .8, gv + 8.6, 1.6, .12, .02, .08, ac)

    # ---- plinth, walls with their openings, stripes
    m.prism("stone", list(poly.buffer(.06, join_style=2).exterior.coords)[:-1], z0, Z(PLINTH_H),
            top=False, color=PLINTH)
    m.polygon("paving", ring, zg + .05, (), "#a9a396")
    for wi in range(n):
        m.wall("plaster", walls[wi], cuts[wi], color=wc)
    v = PLINTH_H
    i = 0
    while v + .42 < EAVES - .1:
        col = BRICK if i % 2 == 0 else _tint(BRICK, .92)
        for wi in range(n):
            _stripe(m, walls[wi], v, v + .42, skip[wi], col)
        v += 1.37
        i += 1

    # ---- box eaves cornice + side roof
    for wi in range(n):
        w = walls[wi]
        m.block("plaster", w, -.05, gv + EAVES, w.L + .1, CORN1 - EAVES, -.05, .22, ac)
    m.polygon("roof_bitumen", ring, Z(CORN1 - .02), (), ROOF)

    # ---- white central section, protruding
    m.block("plaster", Wf, c0, gv + PLINTH_H, BAY_W, CEN0 - PLINTH_H, -.02, .45, WHITE)
    for s in (-1, 1):
        m.block("plaster", Wf, uc + s * 6.65 - .25, gv + PLINTH_H, .5, CEN0 - PLINTH_H, .45, .55, ac)

    # ---- door zone: three doors, columns, ochre medallions
    m.block("door", Wf, uc - 1.15, gv + PLINTH_H, 2.3, 3.5, .46, .50, _tint(GLASS, .8))
    _disc(m, Wf, uc, gv + 4.2, 1.15, .47, GLASS, 12)
    _fan(m, Wf, uc, gv + 4.2, 1.15, 1.42, .50, ac, 0, math.pi, 10)
    for s in (-1, 1):
        m.block("door", Wf, uc + s * 2.6 - .85, gv + PLINTH_H, 1.7, 3.1, .46, .50, _tint(GLASS, .8))
        _disc(m, Wf, uc + s * 2.6, gv + 3.8, .85, .47, GLASS, 10)
        _fan(m, Wf, uc + s * 2.6, gv + 3.8, .85, 1.06, .50, ac, 0, math.pi, 8)
        _disc(m, Wf, uc + s * 2.6, gv + 4.9, .48, .47, OCHRE, 10, mat="plastic")
        _star(m, Wf, uc + s * 2.6, gv + 4.9, .34, .49, WHITE)
    _disc(m, Wf, uc, gv + 5.75, .55, .47, OCHRE, 10, mat="plastic")
    _star(m, Wf, uc, gv + 5.75, .40, .49, WHITE)
    for s in (-1, 1):
        c = np.array(Wf.at(uc + s * 1.55, 0))[:2] + fwd * .75
        _col(m, c[0], c[1], Z(1.1), Z(8.3), .20, COLUMN)
        m.block("plaster", Wf, uc + s * 1.55 - .3, gv + 8.3, .6, .4, .45, .80, _tint(COLUMN, .92))
        m.block("plaster", Wf, uc + s * 1.55 - .26, gv + PLINTH_H, .52, .4, .45, .78, _tint(COLUMN, .9))

    # ---- great scalloped relief arch with six star round windows
    cu2, cv2 = uc, gv + 9.9
    m.panel("plaster", Wf, cu2 - 4.35, gv + 7.7, 8.7, 2.2, .47, OCHRE)
    _fan(m, Wf, cu2, cv2, .0, 4.35, .47, OCHRE, 0, math.pi, 16)
    for i in range(16):
        t0, t1 = math.pi * i / 16, math.pi * (i + 1) / 16
        ro = 5.05 if i % 2 == 0 else 4.72
        m.quad("plaster", Wf.at(cu2 + 4.35 * math.cos(t0), cv2 + 4.35 * math.sin(t0), .50),
               Wf.at(cu2 + ro * math.cos(t0), cv2 + ro * math.sin(t0), .50),
               Wf.at(cu2 + ro * math.cos(t1), cv2 + ro * math.sin(t1), .50),
               Wf.at(cu2 + 4.35 * math.cos(t1), cv2 + 4.35 * math.sin(t1), .50), ac)
    for s in (-1, 1):
        m.block("plaster", Wf, cu2 + s * 4.55 - .25, gv + 7.7, .5, 2.2, .45, .62, ac)
        _disc(m, Wf, cu2 + s * 3.7, gv + 9.6, .4, .49, WHITE, 10, mat="plastic")
        _star(m, Wf, cu2 + s * 3.7, gv + 9.6, .28, .50, _tint(OCHRE, .85))
    for (su, sv) in ((uc - 1.6, 9.3), (uc, 9.3), (uc + 1.6, 9.3),
                     (uc - .8, 10.9), (uc + .8, 10.9), (uc, 12.3)):
        _fan(m, Wf, su, gv + sv, .60, .80, .50, ac, 0, 2 * math.pi, 12)
        _disc(m, Wf, su, gv + sv, .60, .48, GLASS, 12)
        _star(m, Wf, su, gv + sv, .46, .52, STAR)

    # ---- central-section cornice + attic arcade + pylon
    m.block("plaster", Wf, uc - 7.1, gv + CEN0, 14.2, CEN1 - CEN0 - .2, .45, .70, ac)
    m.block("plaster", Wf, uc - 7.25, gv + CEN1 - .2, 14.5, .2, .45, .78, WHITE)
    m.block("plaster", Wf, uc - 4.8, gv + CEN1, 9.6, .3, .45, .62, ac)
    for k in range(7):
        cu = uc - 4.2 + k * 1.4
        m.block("plastic", Wf, cu - .5, gv + 16.5, 1.0, 1.05, .45, .52, CREAM)
        _fan(m, Wf, cu, gv + 17.55, .5, .68, .52, ac, 0, math.pi, 8)
    m.block("plaster", Wf, uc - 4.9, gv + 17.75, 9.8, ATTIC1 - 17.75, .45, .66, ac)
    m.block("plaster", Wf, uc - 1.25, gv + CEN1, 2.5, PYL1 - CEN1, .60, .80, WHITE)
    m.block("plastic", Wf, uc - .55, gv + 16.6, 1.1, 1.6, .81, .85, CREAM)
    _fan(m, Wf, uc, gv + 18.2, .55, .72, .85, ac, 0, math.pi, 8)
    m.block("plaster", Wf, uc - .8, gv + PYL1 - .15, 1.6, .25, .60, .86, WHITE)
    _star(m, Wf, uc, gv + PYL1 + .5, .38, .82, STAR)

    # ---- corner turrets (front and back of the central block)
    for w, fw in ((Wf, fwd), (We, -fwd)):
        for su in (-1, 1):
            cu = uc + su * TUR_U
            c = np.array(w.at(cu, 0))[:2] - fw * .4
            sq = lambda rr: [(c[0] + rr * math.cos(t), c[1] + rr * math.sin(t)) for t in
                             np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4]
            m.prism("plaster", sq(TWR), z0, Z(TSH1), top=False, color=WHITE)
            m.prism("plaster", sq(TWR + .15), Z(TSH1), Z(TBE1), top=False, color=WHITE)
            for n0, n1 in ((.93, .97), (-1.77, -1.73)):
                m.block("plastic", w, cu - .5, gv + 16.3, 1.0, 1.9, n0, n1, CREAM)
                _fan(m, w, cu, gv + 18.2, .5, .66, max(n0, n1), ac, 0, math.pi, 8)
            m.prism("plaster", sq(TWR + .3), Z(TBE1), Z(TCAP1), top=True, color=ac)
            _dome(m, c[0], c[1], Z(TCAP1 - .05), 1.5, 1.5, 10, DOME, rib=True, finial=.8, star=True)

    # ---- side domes and the great central dome (on the roofs)
    for s in (-1, 1):
        q = np.array(Wf.at(uc + s * SDM_U, 0))[:2] - fwd * 3.0
        m.prism("plaster", [(q[0] + 2.4 * math.cos(t), q[1] + 2.4 * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 12, endpoint=False)], Z(CORN1 - .1), Z(14.6),
                top=False, color=WHITE)
        _dome(m, q[0], q[1], Z(14.5), DOME_S_R, 1.7, 14, DOME, rib=True, finial=.6, star=True)
    q = np.array(Wf.at(uc, 0))[:2] - fwd * 9.0
    m.prism("plaster", [(q[0] + 4.3 * math.cos(t), q[1] + 4.3 * math.sin(t)) for t in
                        np.linspace(0, 2 * math.pi, 12, endpoint=False)], Z(CORN1 - .1), Z(17.0),
            top=False, color=WHITE)
    _dome(m, q[0], q[1], Z(17.0), DOME_C_R, 2.6, 16, DOME, rib=True, finial=1.0, star=True)

    m.cover(b.id)