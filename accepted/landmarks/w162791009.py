"""Св. Николай Чудотворец - the Russian Orthodox church of St Nicholas
(бул. Цар Освободител 3, Sredets). Small early-20th-c. Russian-revival church,
one of the oldest in Sofia's centre:

  - white plastered body on the data ring (12-vertex plan, eaves 8.6 m) with a
    grey stone plinth, a blue-green glazed-tile frieze band and a thin gold
    cornice line just under the eaves;
  - steep weathered-GREEN metal roofs over the body;
  - central octagonal white drum with tall arched windows, a scalloped
    kokoshnik arcade, the pointed GREEN TENT (shatyor) roof, small white neck,
    small golden onion dome and cross (~26 m overall);
  - FOUR corner turrets with white drums, golden onion domes and crosses;
  - tall narrow lancet windows, dark glass, light stone surrounds, small
    square windows low on the walls, round medallions above;
  - stone entrance porch on the street (SW) side: square stone tower on a
    stepped plinth, big round-arched portal with brown doors, tall gable with
    gold barge boards, gold icon medallion in the gable, cross on top;
  - small white bell tower by the SW corner: gable roof with gold barge
    boards, dark belfry arches with bells, brown doors (photo 4).

Params: wall_color, accent (trim), roof_color, wall_color2.
"""
import math
import numpy as np
from ks import Wall, Opening
from parts.clutter import ac_unit, downpipe

WALL = "#e9e4d8"          # warm white plaster
PLINTH = "#8d897e"        # grey stone plinth
ROOF = "#4f7d5e"          # weathered green metal
GABLE = "#46524b"         # dark gable roofs (porch, bell tower)
GOLD = "#c8992c"
GOLD_D = "#9c761f"
TRIM = "#f2eee2"          # white trim
FRIEZE = "#2f6f68"        # blue-green glazed tile frieze
GLASS = "#39424c"         # dark church glass
STONE = "#dcd4bf"         # beige stone of the porch
DOOR = "#463322"
DARK = "#28221a"
BELL = "#b08d2e"
FRONT = 11                # edge with the entrance (street side, SW)

EAVE_R = 2.9              # roof ridge above the eaves over the body
DRUM_R = 3.0
TENT_H = 6.3


def _disc(m, mat, w, cu, cv, rad, n, color, segs=10, a0=0.0, a1=2 * math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=6):
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def _cross(m, x, y, z, s=1.0, color=GOLD):
    m.tube("metal", [[x, y, z], [x, y, z + 1.5 * s]], .055 * s, 6, color)
    m.tube("metal", [[x - .40 * s, y, z + .92 * s], [x + .40 * s, y, z + .92 * s]], .045 * s, 6, color)
    m.tube("metal", [[x - .26 * s, y, z + .50 * s], [x + .26 * s, y, z + .50 * s]], .04 * s, 5, color)


def _onion(m, x, y, z, s, color=GOLD, sides=10):
    """Golden onion dome: radius ~1.3*s, height ~2.75*s, standing at z."""
    m.revolve("metal", [(.10 * s, 0), (.75 * s, .10 * s), (1.22 * s, .55 * s), (1.30 * s, 1.0 * s),
                        (1.10 * s, 1.55 * s), (.72 * s, 2.0 * s), (.38 * s, 2.35 * s),
                        (.14 * s, 2.62 * s), (.02, 2.75 * s)], (x, y, z), sides=sides, color=color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or WALL
    tr = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    m.cover(b.id)

    cx, cy = np.mean(ring, axis=0)                    # crossing centre
    n_front = np.asarray(b.edges[FRONT]["normal"], float)
    d_front = np.array([-n_front[1], n_front[0]])     # along the front facade

    # ---------------- lod 2: massing only
    if lod == 2:
        m.prism("flat", ring, z0, z1, top=True, color=wc, top_color=rc)
        m.revolve("flat", [(DRUM_R, 0), (DRUM_R, 6.4), (1.2, 12.2), (.03, 12.6)],
                  (cx, cy, z1 + 1.9), sides=6, color=rc)
        m.revolve("flat", [(.75, 0), (.62, 1.0), (.10, 1.4), (.02, 1.5)],
                  (cx, cy, z1 + 13.0), sides=6, color=GOLD)
        for su in (-1, 1):
            for sv in (-1, 1):
                px = cx + su * 3.5 * (-n_front[0]) + sv * 3.5 * d_front[0]
                py = cy + su * 3.5 * (-n_front[1]) + sv * 3.5 * d_front[1]
                m.revolve("flat", [(1.12, 0), (1.12, 2.9)], (px, py, z1 + .4), sides=6, color=wc)
                m.revolve("flat", [(.9, 0), (.5, 1.6), (.02, 2.3)], (px, py, z1 + 3.3), sides=6, color=GOLD)
        return

    # ================= roof over the body: shrunk ring lifted to a ridge
    sh = [(cx + (p[0] - cx) * .45, cy + (p[1] - cy) * .45) for p in ring]
    rmat = "flat"          # clean weathered green; roof_metal's tex streaks read as thatch
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        p2, q2 = sh[i], sh[(i + 1) % len(sh)]
        m.quad(rmat, (*p, z1), (*q, z1), (*q2, z1 + EAVE_R), (*p2, z1 + EAVE_R), rc)
    m.polygon(rmat, sh, z1 + EAVE_R, color=rc)

    # ================= walls
    edges = {e["i"]: e for e in (b.edges or [])}
    p_a = np.asarray(ring[FRONT], float)
    p_bq = np.asarray(ring[(FRONT + 1) % len(ring)], float)
    d = (p_bq - p_a) / np.linalg.norm(p_bq - p_a)
    if d @ d_front < 0:
        d = -d
    porch_u = edges[FRONT].get("at", 6.1)             # entrance along the front edge

    elen = [e["len"] for e in b.edges]
    good = {i for i in range(len(ring))
            if min(elen[i - 1], elen[i]) >= 4.9}          # corners that get a rainwater pipe

    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        L, H = w.L, w.H
        ops = []
        if lod == 0 and L > 4.0:
            n_win = max(1, round(L / 4.2))
            for k in range(n_win):
                cu = (k + .5) * L / n_win
                if i == FRONT and abs(cu - porch_u) < 3.2:
                    continue                          # the porch covers it
                ops.append(Opening(cu - .5, zg - z0 + 1.55, 1.0, 3.8, .16))
        m.wall("plaster", w, ops, wc)
        # plinth, frieze, gold line, white cornice band
        m.block("concrete_panel", w, 0, 0, L, zg - z0 + 1.35, 0, .13, PLINTH)
        m.block("tiles", w, 0, H - 1.85, L, 1.0, 0, .10, FRIEZE)
        m.block("metal", w, 0, H - .85, L, .16, 0, .14, GOLD)
        m.block("plaster", w, 0, H - .69, L, .5, 0, .24, tr)
        if lod == 0:
            if i in good:                                 # green rainwater pipe at the corner
                downpipe(m, w, .18, zg - z0 + .3, z1 - z0 - .25, 0)
            if i in (2, 4, 8) and L > 6:                  # a couple of AC units, between the bays
                nw = max(1, round(L / 4.2))
                for k in range(nw - 1):
                    ac_unit(m, w, L * (k + 1) / nw - .38,
                            zg - z0 + 1.9 + 1.6 * ((i + k) % 2), r)
        if L > 4.0:
            n_win = max(1, round(L / 4.2))
            for k in range(n_win):
                cu = (k + .5) * L / n_win
                if i == FRONT and abs(cu - porch_u) < 3.2:
                    continue
                v0 = zg - z0 + 1.55
                if lod == 0:
                    m.panel("glass", w, cu - .5, v0, 1.0, 3.3, -.10, GLASS)
                    _disc(m, "glass", w, cu, v0 + 3.3, .5, -.08, GLASS, segs=7, a0=0, a1=math.pi)
                    m.block("stone", w, cu - .68, v0 - .12, .18, 3.55, .02, .09, STONE)
                    m.block("stone", w, cu + .50, v0 - .12, .18, 3.55, .02, .09, STONE)
                    m.block("stone", w, cu - .74, v0 - .28, 1.48, .16, .02, .11, STONE)
                    _arcband(m, "stone", w, cu, v0 + 3.3, .5, .68, 0, math.pi, .02, .10, STONE, segs=6)
                    _disc(m, "plaster", w, cu, v0 + 4.55, .30, .04, tr, segs=8)
                    _arcband(m, "stone", w, cu, v0 + 4.55, .30, .42, 0, 2 * math.pi, .02, .08, STONE, segs=8)
                    vv = zg - z0 + .45                # small square window
                    m.panel("glass", w, cu - .32, vv, .64, .72, -.06, GLASS)
                    m.block("stone", w, cu - .44, vv - .10, .88, .10, .02, .08, STONE)
                else:
                    m.panel("flat", w, cu - .5, v0, 1.0, 3.8, .03, GLASS)

    # ================= central drum + tent + dome
    sides = 12 if lod == 0 else 8
    dz = z1 + 1.9                                    # drum base, out of the roof
    m.revolve("plaster", [(DRUM_R + .25, 0), (DRUM_R + .25, .35), (DRUM_R, .5), (DRUM_R, 6.2)],
              (cx, cy, dz), sides=sides, color=wc)
    if lod == 0:
        for k in range(8):                           # tall arched drum windows
            a = 2 * math.pi * k / 8 + math.pi / 8
            px, py = cx + (DRUM_R + .15) * math.cos(a), cy + (DRUM_R + .15) * math.sin(a)
            wx = Wall((px - .62 * math.sin(a), py + .62 * math.cos(a)),
                      (px + .62 * math.sin(a), py - .62 * math.cos(a)), dz + .8, dz + 5.6)
            m.panel("glass", wx, .1, .3, wx.L - .2, 4.4, .03, GLASS)
            _disc(m, "glass", wx, wx.L / 2, 4.7, wx.L / 2 - .1, .03, GLASS, segs=6, a0=0, a1=math.pi)
            m.block("stone", wx, .02, .2, .14, 4.6, .03, .09, STONE)
            m.block("stone", wx, wx.L - .16, .2, .14, 4.6, .03, .09, STONE)
        m.revolve("metal", [(DRUM_R + .30, 0), (DRUM_R + .30, .30)], (cx, cy, dz + 6.2), sides=sides, color=GOLD)
        for k in range(14):                          # scalloped kokoshnik arcade
            a = 2 * math.pi * k / 14
            px, py = cx + (DRUM_R + .08) * math.cos(a), cy + (DRUM_R + .08) * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            sw = Wall((px - .58 * tx, py - .58 * ty), (px + .58 * tx, py + .58 * ty), dz + 6.5, dz + 7.6)
            _disc(m, "plaster", sw, sw.L / 2, .04, .58, .02, tr, segs=6, a0=0, a1=math.pi)
            _arcband(m, "metal", sw, sw.L / 2, .04, .58, .70, 0, math.pi, .02, .07, GOLD_D, segs=6)
    else:
        m.revolve("flat", [(DRUM_R + .3, 0), (DRUM_R + .3, .3)], (cx, cy, dz + 6.2), sides=sides, color=GOLD)
    m.revolve(rmat, [(DRUM_R + .35, 0), (DRUM_R + .05, 1.0), (2.5, 2.4), (1.9, 3.8),
                     (1.3, 5.0), (.8, 5.7), (.45, 6.05), (.22, TENT_H)],
              (cx, cy, dz + 6.6), sides=sides, color=rc)
    m.revolve("plaster", [(.55, 0), (.55, .8)], (cx, cy, dz + 6.6 + TENT_H - .15), sides=8, color=tr)
    m.revolve("metal", [(.10, 0), (.52, .18), (.62, .55), (.42, 1.05), (.10, 1.35), (.02, 1.5)],
              (cx, cy, dz + 7.3 + TENT_H - .15), sides=8 if lod else 10, color=GOLD)
    _cross(m, cx, cy, dz + 8.85 + TENT_H, s=.9)

    # ================= four corner turrets with onion domes
    # huddled at the crossing corners, drums reaching down into the roof slopes
    for su in (-1, 1):
        for sv in (-1, 1):
            px = cx + su * 3.5 * (-n_front[0]) + sv * 3.5 * d_front[0]
            py = cy + su * 3.5 * (-n_front[1]) + sv * 3.5 * d_front[1]
            zb = z1 - 1.2
            m.revolve("plaster", [(1.12, 0), (1.12, 3.5)], (px, py, zb), sides=8 if lod else 10, color=wc)
            if lod == 0:
                m.revolve("stone", [(1.18, 0), (1.18, .22)], (px, py, zb + 2.3), sides=8, color=STONE)
            _onion(m, px, py, zb + 3.5, 1.05, GOLD, sides=8 if lod else 10)
            if lod == 0:
                m.revolve("plaster", [(.16, 0), (.16, .45)], (px, py, zb + 6.3), sides=6, color=tr)
                _cross(m, px, py, zb + 6.75, s=.5)
            else:
                _cross(m, px, py, zb + 6.5, s=.4)

    # ================= entrance porch (stone, street side)
    n = np.array([-d[1], d[0]])
    if n @ n_front < 0:
        n = -n
    c = p_a + d * porch_u + n * 1.55                 # porch centre
    pw, pd = 4.6, 3.4
    zt = zg + 5.0                                    # top of the portal walls
    rg = zg + 9.4                                    # gable ridge

    def P2(a, bb, h):                                # local (along, out) -> world at height h
        return (c[0] + a * d[0] + bb * n[0], c[1] + a * d[1] + bb * n[1], h)

    def rect(a0, a1, b0, b1, h):
        return [P2(a0, b0, h), P2(a1, b0, h), P2(a1, b1, h), P2(a0, b1, h)]

    # plinth + steps down to the pavement
    m.prism("concrete_panel", rect(-pw / 2 - .5, pw / 2 + .5, -pd / 2 - .35, pd / 2 + .15, 0), z0, zg + .72, color=PLINTH)
    for k in range(3):
        b0, b1 = pd / 2 + .15 + k * .38, pd / 2 + .15 + (k + 1) * .38
        m.prism("concrete", rect(-2.0, 2.0, b0, b1, 0), z0, zg + .72 - (k + 1) * .24, color="#a9a49a")
    # front wall with the big round arch and two flanking niches
    fw = Wall(rect(-pw / 2, pw / 2, pd / 2 - .45, pd / 2 - .45, 0)[0][:2],
              rect(-pw / 2, pw / 2, pd / 2 - .45, pd / 2 - .45, 0)[1][:2], zg + .72, zt)
    m.wall("plaster", fw, [Opening(fw.L / 2 - 1.1, 0, 2.2, 3.5, .3)], STONE)
    m.panel("flat", fw, fw.L / 2 - 1.1, 0, 2.2, 3.5, -.30, DARK)      # portal interior
    m.block("door", fw, fw.L / 2 - .85, .05, 1.7, 2.6, -.22, -.16, DOOR)
    _disc(m, "flat", fw, fw.L / 2, 3.5, 1.1, -.14, DARK, segs=9, a0=0, a1=math.pi)
    _arcband(m, "stone", fw, fw.L / 2, 3.5, 1.1, 1.32, 0, math.pi, .03, .12, STONE, segs=8)
    m.block("stone", fw, fw.L / 2 - 1.32, 0, .22, 3.5, .03, .12, STONE)
    m.block("stone", fw, fw.L / 2 + 1.10, 0, .22, 3.5, .03, .12, STONE)
    if lod == 0:
        for s in (-1, 1):                          # flanking arched niches
            cu = fw.L / 2 + s * 1.95
            m.panel("flat", fw, cu - .34, .9, .68, 1.9, .04, DARK)
            _disc(m, "flat", fw, cu, 2.8, .34, .04, DARK, segs=6, a0=0, a1=math.pi)
            _arcband(m, "metal", fw, cu, 2.8, .34, .46, 0, math.pi, .04, .09, GOLD_D, segs=6)
        m.block("plaster", fw, 0, zt - zg - .72 - .35, fw.L, .35, 0, .20, tr)   # cornice
    for sgn in (-1, 1):                              # side walls
        aw = rect(sgn * (pw / 2 - .25), sgn * (pw / 2 - .25), -pd / 2, pd / 2 - .45, 0)[0][:2]
        bw2 = rect(sgn * (pw / 2 - .25), sgn * (pw / 2 - .25), -pd / 2, pd / 2 - .45, 0)[1][:2]
        w = Wall(aw, bw2, zg + .72, zt)
        m.wall("plaster", w, [], STONE)
    # gable roof (two slopes) + front triangle with the icon medallion
    m.quad(rmat, P2(-(pw / 2 + .45), -pd / 2 - .35, zt + .15), P2(-(pw / 2 + .45), pd / 2 + .25, zt + .15),
           P2(0, pd / 2 + .25, rg), P2(0, -pd / 2 - .35, rg), GABLE)
    m.quad(rmat, P2((pw / 2 + .45), pd / 2 + .25, zt + .15), P2((pw / 2 + .45), -pd / 2 - .35, zt + .15),
           P2(0, -pd / 2 - .35, rg), P2(0, pd / 2 + .25, rg), GABLE)
    g = Wall(P2(-(pw / 2 + .1), pd / 2 - .45, 0)[:2], P2((pw / 2 + .1), pd / 2 - .45, 0)[:2], zt, rg)
    m.tri("plaster", np.array([g.at(-.1, 0), g.at(g.L + .1, 0), g.at(g.L / 2, rg - zt)]), color=STONE)
    if lod == 0:
        # icon mosaic: blue field in the gable, gold medallion with the saint
        gh = rg - zt
        m.quad("flat", g.at(.85, .30, .05), g.at(g.L - .85, .30, .05),
               g.at(g.L - 1.55, gh * .52, .05), g.at(1.55, gh * .52, .05), "#33517e")
        _disc(m, "flat", g, g.L / 2, gh * .45, .92, .07, "#b98f28", segs=10)
        _disc(m, "flat", g, g.L / 2, gh * .45, .60, .09, "#d8b23e", segs=10)
        for a, b3 in (((-.30, -.10), (g.L / 2, gh)), ((g.L / 2, gh), (g.L + .30, -.10))):
            p0, p1 = g.at(a[0], a[1], .06), g.at(b3[0], b3[1], .06)
            p2, p3 = (p1[0], p1[1], p1[2] + .26), (p0[0], p0[1], p0[2] + .26)
            m.tri("metal", np.array([p0, p1, p2]), color=GOLD)
            m.tri("metal", np.array([p0, p2, p3]), color=GOLD)
        xc, yc, zc = P2(0, pd / 2 - .1, rg)
        _cross(m, xc, yc, zc + .05, s=.6)

    # ================= bell tower at the SW corner of the plot (photo 4)
    cc = np.asarray(ring[FRONT], float)             # the corner where front meets west
    bt = cc + n * 2.6 + d * 0.4
    bhw = 1.3
    bring = [(bt[0] + su * bhw * d[0] + sv * bhw * n[0],
              bt[1] + su * bhw * d[1] + sv * bhw * n[1])
             for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    zt2, rg2 = z1 + 1.6, z1 + 4.1                    # eaves, ridge
    m.prism("plaster", bring, z0, zt2, color=wc)
    for i in range(4):
        w = Wall(bring[i], bring[(i + 1) % 4], z0, zt2)
        m.block("concrete_panel", w, 0, 0, w.L, zg - z0 + 1.0, 0, .12, PLINTH)
        m.block("plaster", w, 0, zt2 - z0 - .45, w.L, .45, 0, .18, tr)
        if lod == 0:
            for cu in (w.L * .32, w.L * .68):        # belfry arch openings + bells
                v0 = z1 - z0 - .25
                m.panel("flat", w, cu - .38, v0, .76, 1.3, .03, DARK)
                _disc(m, "flat", w, cu, v0 + 1.3, .38, .03, DARK, segs=6, a0=0, a1=math.pi)
                _disc(m, "metal", w, cu, v0 + 1.05, .20, .05, BELL, segs=6, a0=math.pi * .15, a1=math.pi * .85)
            # brown double door on the street-facing side
            if w.n @ n > .7:
                m.block("door", w, w.L / 2 - .55, zg - z0 + .1, 1.1, 2.1, .02, .06, DOOR)
                _disc(m, "door", w, w.L / 2, zg - z0 + 2.2, .55, .04, DOOR, segs=7, a0=0, a1=math.pi)
    # gable roof: ridge runs along n, gables face the street (+n) and back
    o = bhw * 1.15
    zr = zt2 + .08
    P3 = lambda a, bb, h: (bt[0] + a * d[0] + bb * n[0], bt[1] + a * d[1] + bb * n[1], h)
    m.quad(rmat, P3(-o, -o, zr), P3(-o, o, zr), P3(0, o, rg2), P3(0, -o, rg2), GABLE)
    m.quad(rmat, P3(o, o, zr), P3(o, -o, zr), P3(0, -o, rg2), P3(0, o, rg2), GABLE)
    for sgn in (-1, 1):                              # gable triangles + gold barge boards
        gw = Wall(P3(-o, sgn * o, 0)[:2], P3(o, sgn * o, 0)[:2], zr, rg2)
        ap, gh = gw.L / 2, rg2 - zr
        m.tri("plaster", np.array([gw.at(0, 0), gw.at(gw.L, 0), gw.at(ap, gh)]), color=wc)
        if lod == 0:
            for (u0, u1) in ((-.15, ap), (gw.L + .15, ap)):
                m.quad("metal", gw.at(u0, -.04, .05), gw.at(u1, gh + .02, .05),
                       gw.at(u1, gh + .20, .05), gw.at(u0, .14, .05), GOLD)
    _cross(m, bt[0], bt[1], rg2 + .02, s=.4)