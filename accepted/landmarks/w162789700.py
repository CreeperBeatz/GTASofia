"""Света Неделя - Sofia's central metropolitan cathedral (пл. Света Неделя 20).

Late-19th-c. Serbian-Byzantine cathedral (1896-1914): pale pinkish-beige brick
with white stone trim, steep verdigris metal roofs. The data ring (45.5 x 25.9 m,
eaves 14.7 m) is the basilica body with a rounded apse at the east end; on top
of it rises the huge central dome on a windowed drum ringed by a scalloped
arcade, four small corner cupolas, a steep green roof over the arms, and the
square brick bell tower at the SW with its own cupola. The west end carries the
porch: a giant round-arched glass screen with dark mullions, flanked by white
columns. Long walls: one row of tall round-arched windows (stone arch band,
dark glass) plus a spoked rose window high up; the apse has small arched windows.

Params: wall_color, accent (trim), roof_color, wall_color2."""
import math
from ks import Wall, Opening

BRICK = "#cfb295"          # pale pinkish-beige brick
BRICK2 = "#c4a184"         # slightly darker brick, apse / tower
TRIM = "#e3d9c3"           # white stone cornice, arch bands, columns
PLINTH = "#a29a8b"         # grey stone plinth
ROOF = "#5c6b5e"           # steep dark green-grey metal roof
DOME = "#7cab92"           # verdigris copper domes
GLASS = "#46525f"          # dark blue-grey church glass
DOOR = "#4a3a2c"
GOLD = "#c8a13c"
METAL = "#8f9094"
CD = (2698.0, 2135.4)      # dome centre (crossing), world coords
DRUM_R = 5.5
TOW = (2678.5, 2124.3)     # bell tower centre, half-width 2.6


def _disc(m, mat, w, cu, cv, rad, n, color, segs=12, a0=0.0, a1=2 * math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=7):
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def _cross(m, x, y, z, s=1.0, color=GOLD):
    m.tube("metal", [[x, y, z], [x, y, z + 1.5 * s]], .06 * s, 6, color)
    m.tube("metal", [[x - .42 * s, y, z + .92 * s], [x + .42 * s, y, z + .92 * s]], .05 * s, 6, color)
    m.tube("metal", [[x - .27 * s, y, z + .52 * s], [x + .27 * s, y, z + .52 * s]], .04 * s, 5, color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    H = z1 - z0
    bc = P.get("wall_color") or BRICK
    bc2 = P.get("wall_color2") or BRICK2
    tr = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    m.cover(b.id)

    if lod == 2:
        m.prism("flat", ring, z0, z1, color=bc, top_mat="flat", top_color=rc)
        m.revolve("flat", [(DRUM_R, 0), (DRUM_R * .9, DRUM_R * .5), (DRUM_R * .5, DRUM_R * .82), (.03, DRUM_R * .95)],
                  (CD[0], CD[1], z1 + 4.0), sides=6, color=DOME)
        m.prism("flat", [(TOW[0] - 2.6, TOW[1] - 2.6), (TOW[0] + 2.6, TOW[1] - 2.6),
                         (TOW[0] + 2.6, TOW[1] + 2.6), (TOW[0] - 2.6, TOW[1] + 2.6)], z0, z1 + 6.0, color=bc2)
        return

    # ================= roof over the whole body: shrunk ring lifted to a ridge
    sh = [(CD[0] + (p[0] - CD[0]) * .42, CD[1] + (p[1] - CD[1]) * .42) for p in ring]
    RL = 2.4
    if lod == 0:
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            p2, q2 = sh[i], sh[(i + 1) % len(sh)]
            m.quad("roof_metal", (*p, z1), (*q, z1), (*q2, z1 + RL), (*p2, z1 + RL), rc)
        m.polygon("roof_metal", sh, z1 + RL, color=rc)
    else:
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            p2, q2 = sh[i], sh[(i + 1) % len(sh)]
            m.quad("flat", (*p, z1), (*q, z1), (*q2, z1 + RL), (*p2, z1 + RL), rc)
        m.polygon("flat", sh, z1 + RL, color=rc)

    # ================= walls
    edges = {e["i"]: e for e in (b.edges or [])}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        e = edges.get(i, {})
        nx, ny = e.get("normal", (0, 0))
        apse = nx > .4
        col = bc2 if apse else bc
        ops = []
        long_side = abs(ny) > .85 and w.L > 8
        west = nx < -.85 and w.L > 8
        if lod == 0 and long_side:
            n = max(2, round(w.L / 5.3))
            for k in range(n):
                cu = (k + .5) * w.L / n
                if abs(cu - w.L * .5) < 2.0 and ny < 0:      # leave room near porch on south? no
                    pass
                ops.append(Opening(cu - .78, 3.1, 1.56, 4.6, .18))   # rect part incl. springing
        if lod == 0 and west:
            ops.append(Opening(w.L * .5 - 3.7, 2.2, 7.4, 5.2, .3))   # porch glass screen
        if lod == 0 and apse and w.L > 1.6:
            ops.append(Opening(w.L * .5 - .6, 3.4, 1.2, 4.4, .16))
        m.wall("brick", w, ops, col)

        if lod == 0:
            # plinth, string course, cornice on every face
            m.block("stone", w, 0, 0, w.L, 1.95, 0, .13, PLINTH)
            m.block("plaster", w, 0, H - .62, w.L, .62, 0, .26, tr)
            m.block("plaster", w, 0, H - 5.1, w.L, .16, 0, .10, tr)
            if long_side:
                n = max(2, round(w.L / 5.3))
                for k in range(n):
                    cu = (k + .5) * w.L / n
                    vv = 3.1 + 4.6          # springing line
                    _disc(m, "glass", w, cu, vv, .78, -.10, GLASS, segs=8, a0=0, a1=math.pi)
                    _arcband(m, "plaster", w, cu, vv, .78, 1.12, 0, math.pi, .02, .10, tr)
                    m.block("glass", w, cu - .78, 3.1, 1.56, 4.6, -.12, -.06, GLASS)
                    m.block("plaster", w, cu - .98, 3.0, .20, 4.75, .02, .09, tr)     # jambs
                    m.block("plaster", w, cu + .78, 3.0, .20, 4.75, .02, .09, tr)
                    m.block("plaster", w, cu - 1.0, 2.86, 2.0, .16, .02, .10, tr)     # sill
                    m.block("metal_dark", w, cu - .03, 3.1, .06, 5.3, -.05, -.02, METAL)  # mullion
                # rose window high up
                cu, cv, rad = w.L * .38, H - 2.6, 1.15
                _disc(m, "glass", w, cu, cv, rad, .03, GLASS, segs=12)
                for k in range(6):
                    a = math.pi * k / 6
                    ca, sa = math.cos(a), math.sin(a)
                    q0 = w.at(cu - rad * ca - .06 * sa, cv - rad * sa + .06 * ca, .02)
                    q1 = w.at(cu + rad * ca - .06 * sa, cv + rad * sa + .06 * ca, .02)
                    q2 = w.at(cu + rad * ca + .06 * sa, cv + rad * sa - .06 * ca, .02)
                    q3 = w.at(cu - rad * ca + .06 * sa, cv - rad * sa - .06 * ca, .02)
                    m.quad("plaster", q0, q1, q2, q3, tr)
                _arcband(m, "plaster", w, cu, cv, rad, rad + .3, 0, 2 * math.pi, 0, .09, tr, segs=12)
            if west:
                cu, vv = w.L * .5, 2.2
                _disc(m, "glass", w, cu, vv + 5.2, 3.7, -.12, GLASS, segs=12, a0=0, a1=math.pi)
                m.block("glass", w, cu - 3.7, vv, 7.4, 5.2, -.14, -.08, GLASS)
                _arcband(m, "plaster", w, cu, vv + 5.2, 3.7, 4.15, 0, math.pi, .02, .14, tr, segs=10)
                for s in (-2.47, -1.23, 0, 1.23, 2.47):        # mullions
                    m.block("metal_dark", w, cu + s - .05, vv, .10, 8.9, -.06, -.02, METAL)
                for hh in (2.0, 4.2, 6.4):
                    m.block("metal_dark", w, cu - 3.7, vv + hh, 7.4, .09, -.06, -.02, METAL)
                for k in range(1, 6):                           # radial bars in the fan
                    a = math.pi * k / 6
                    ca, sa = math.cos(a), math.sin(a)
                    p0 = w.at(cu - .05 * sa, vv + 5.2 - .05 * ca, -.04)
                    p1 = w.at(cu + 3.6 * ca - .05 * sa, vv + 5.2 + 3.6 * sa - .05 * ca, -.04)
                    p2 = w.at(cu + 3.6 * ca + .05 * sa, vv + 5.2 + 3.6 * sa + .05 * ca, -.04)
                    p3 = w.at(cu + .05 * sa, vv + 5.2 + .05 * ca, -.04)
                    m.quad("metal_dark", p0, p1, p2, p3, METAL)
                m.block("door", w, cu - 1.2, vv, 2.4, 3.1, -.07, -.03, DOOR)         # central door
                for s in (-4.9, 4.9):                           # white columns at the porch
                    cp = w.at(cu + s, 0, 1.3)
                    m.revolve("plaster", [(.42, 0), (.42, 6.4), (.6, 6.7), (.6, 7.0)],
                              (cp[0], cp[1], zg), sides=10, color=tr)
                    m.block("plaster", w, cu + s - .62, 7.7, 1.24, .5, .7, 1.95, tr)
                m.block("stone", w, cu - 5.6, 0, 11.2, 1.0, .13, 2.6, PLINTH)        # porch platform
                m.block("concrete", w, cu - 6.0, 0, 12.0, .5, 2.6, 3.4, "#aca89e")   # step down
            if apse and w.L > 1.6:
                cu, vv = w.L * .5, 3.4
                _disc(m, "glass", w, cu, vv + 4.4, .6, -.08, GLASS, segs=6, a0=0, a1=math.pi)
                m.block("glass", w, cu - .6, vv, 1.2, 4.4, -.10, -.05, GLASS)
                _arcband(m, "plaster", w, cu, vv + 4.4, .6, .88, 0, math.pi, .02, .08, tr, segs=5)
        else:
            if long_side or apse:
                n = max(2, round(w.L / 5.3)) if long_side else (1 if w.L > 1.6 else 0)
                for k in range(n):
                    cu = (k + .5) * w.L / n
                    wd = 1.56 if long_side else min(1.2, w.L * .5)
                    m.panel("glass", w, cu - wd / 2, 3.1 if long_side else 3.4, wd, 4.6 if long_side else 4.4, .03, GLASS)
            if west:
                m.panel("glass", w, w.L * .5 - 3.7, 2.2, 7.4, 8.9, .03, GLASS)
            m.block("flat", w, 0, 0, w.L, 1.95, 0, .13, PLINTH)
            m.block("flat", w, 0, H - .62, w.L, .62, 0, .26, tr)

    # ================= central drum, scalloped arcade, big dome
    sides = 16 if lod == 0 else 10
    dz0 = z1 + 1.6                                   # drum rises out of the roof
    m.revolve("brick", [(DRUM_R, 0), (DRUM_R, 4.3)], (CD[0], CD[1], dz0), sides=sides, color=bc)
    if lod == 0:
        for k in range(8):                                        # arched drum windows + pilasters
            a = 2 * math.pi * k / 8 + math.pi / 8
            R2 = DRUM_R + .18
            px, py = CD[0] + R2 * math.cos(a), CD[1] + R2 * math.sin(a)
            wx = Wall((px - .7 * math.sin(a), py + .7 * math.cos(a)),
                      (px + .7 * math.sin(a), py - .7 * math.cos(a)), dz0 + .7, dz0 + 3.9)
            m.panel("glass", wx, .1, .3, wx.L - .2, 3.0, .02, GLASS)
            a2 = a + math.pi / 8
            qx, qy = CD[0] + (DRUM_R + .05) * math.cos(a2), CD[1] + (DRUM_R + .05) * math.sin(a2)
            m.revolve("plaster", [(.17, 0), (.17, 3.7)], (qx, qy, dz0 + .4), sides=6, color=tr)
        m.revolve("plaster", [(DRUM_R + .28, 0), (DRUM_R + .28, .38)], (CD[0], CD[1], dz0 + 4.3), sides=sides, color=tr)
        for k in range(14):                                        # scalloped arcade ring
            a = 2 * math.pi * k / 14
            px, py = CD[0] + (DRUM_R + .1) * math.cos(a), CD[1] + (DRUM_R + .1) * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            sw = Wall((px - .62 * tx, py - .62 * ty), (px + .62 * tx, py + .62 * ty), dz0 + 4.68, dz0 + 5.9)
            _disc(m, "plaster", sw, sw.L / 2, .05, .62, .02, tr, segs=6, a0=0, a1=math.pi)
            m.revolve("plaster", [(.09, 0), (.09, .75)], (px - .62 * tx, py - .62 * ty, dz0 + 4.68), sides=5, color=tr)
        m.revolve("roof_metal", [(DRUM_R - .1, 0), (DRUM_R - .15, .9), (DRUM_R * .9, 2.1),
                                 (DRUM_R * .7, 3.3), (DRUM_R * .45, 4.3), (DRUM_R * .2, 4.95), (.04, 5.25)],
                  (CD[0], CD[1], dz0 + 4.7), sides=sides, color=DOME)
        _cross(m, CD[0], CD[1], dz0 + 9.9, s=1.2)
    else:
        m.revolve("flat", [(DRUM_R + .2, 0), (DRUM_R + .2, .35)], (CD[0], CD[1], dz0 + 4.3), sides=sides, color=tr)
        m.revolve("flat", [(DRUM_R - .1, 0), (DRUM_R * .9, 2.1), (DRUM_R * .45, 4.3), (.04, 5.25)],
                  (CD[0], CD[1], dz0 + 4.7), sides=sides, color=DOME)

    # ================= four corner cupolas
    for (cx, cy) in ((2680.5, 2127.6), (2680.5, 2143.4), (2703.0, 2128.6), (2703.0, 2142.6)):
        zb = z1 + 1.2
        m.revolve("brick", [(1.05, 0), (1.05, zb - z1 + 1.5)], (cx, cy, z1 - .8), sides=8 if lod else 10, color=bc)
        m.revolve("roof_metal", [(1.22, 0), (1.1, .5), (.75, 1.0), (.3, 1.35), (.03, 1.5)],
                  (cx, cy, zb + 1.5), sides=8 if lod else 10, color=DOME)
        if lod == 0:
            _cross(m, cx, cy, zb + 3.0, s=.55)

    # ================= bell tower (SW)
    hw = 2.6
    tring = [(TOW[0] - hw, TOW[1] - hw), (TOW[0] + hw, TOW[1] - hw),
             (TOW[0] + hw, TOW[1] + hw), (TOW[0] - hw, TOW[1] + hw)]
    m.prism("brick", tring, z0, z1 + 6.0, color=bc2)
    for i in range(4):
        w = Wall(tring[i], tring[(i + 1) % 4], z0, z1 + 6.0)
        if lod == 0:
            m.block("stone", w, 0, 0, w.L, 2.2, 0, .12, PLINTH)
            m.block("plaster", w, 0, z1 + 5.35 - z0, w.L, .5, 0, .22, tr)
            m.block("plaster", w, 0, z1 + 2.6 - z0, w.L, .18, 0, .10, tr)
            for cu in (w.L * .3, w.L * .7):                        # belfry arches
                m.block("metal_dark", w, cu - .5, z1 + 2.9 - z0, 1.0, 2.2, .02, .05, "#2e2a26")
                _disc(m, "metal_dark", w, cu, z1 + 5.1 - z0, .5, .05, "#2e2a26", segs=6, a0=0, a1=math.pi)
            m.block("metal_dark", w, w.L * .5 - .45, 6.0, .9, 2.0, .02, .05, "#2e2a26")   # stair window
        else:
            m.block("flat", w, 0, 0, w.L, 2.2, 0, .12, PLINTH)
    m.revolve("brick", [(2.1, 0), (2.1, 2.3)], (TOW[0], TOW[1], z1 + 6.0), sides=10 if lod else 14, color=bc2)
    if lod == 0:
        for k in range(6):
            a = 2 * math.pi * k / 6
            px, py = TOW[0] + 2.1 * math.cos(a), TOW[1] + 2.1 * math.sin(a)
            sw = Wall((px - .55 * -math.sin(a), py - .55 * math.cos(a)),
                      (px + .55 * -math.sin(a), py + .55 * math.cos(a)), z1 + 6.3, z1 + 8.1)
            m.panel("metal_dark", sw, .1, .1, sw.L - .2, 1.5, .05, "#2e2a26")
    m.revolve("plaster", [(2.3, 0), (2.3, .3)], (TOW[0], TOW[1], z1 + 8.3), sides=10 if lod else 14, color=tr)
    m.revolve("roof_metal", [(2.2, 0), (2.0, .7), (1.4, 1.4), (.6, 1.9), (.03, 2.1)],
              (TOW[0], TOW[1], z1 + 8.6), sides=10 if lod else 14, color=DOME)
    if lod == 0:
        _cross(m, TOW[0], TOW[1], z1 + 10.7, s=.7)