# -*- coding: utf-8 -*-
"""Landmark: church Храм Св.вмчк Георги Победоносец, Gorublyane south (w218864608).

From the reference photo (cityphotos/w218864608_1.jpg, seen from the south-west)
and the survey ring:

  * one-storey church, white plaster over a beige stone plinth;
  * hall 15.6 x 10.6 m, gable roof, ridge east-west, eaves 4.0 m (OSM),
    ridge ~7.7 m; roof of brown scalloped shingles; white barge boards;
  * west narthex annex 5.3 x 13 m, wider than the hall, lower, shed roof
    falling to the west; the tall west gable rises behind it;
  * the west gable carries the icon of St George in a golden arch frame,
    golden Cyrillic "СВ. ВЪЧК ГЕОРГИ" arched around it and a small gold cross
    below the apex;
  * semicircular apse on the east (R 3.5 m) with a half-dome of the same
    brown shingles;
  * white bell tower rising behind the north side of the narthex: square
    shaft, open belfry on posts with round arches, grey dome, rust-red cross;
  * wooden veranda (posts + beam, shed roof of the same shingles) along the
    south facade, from the narthex corner to the east end; brown-framed
    windows and a glazed door behind it;
  * paved terrace one step above the ground.

Ring orientation: seg 1 = hall north, 7 = hall south, 3/4/5 = narthex
north/west/south, 9..13 = apse, 2/6 = steps at the narthex/hall junction.
Wall-local v is measured from b.z0.
"""
import math
import numpy as np
from ks import Wall

# ---- colours (muted, from the photo) ----
WHITE = "#e9e6dd"        # wall plaster, warm white
WHITE2 = "#d8d4c9"       # trim in the shade
PLINTH = "#c6ac86"       # beige stone plinth (travertine-like)
ROOF = "#6a5c50"         # taupe-grey metal shingles (photo)
ROOF_D = "#4a4038"
WOOD = "#a5703a"         # veranda posts and beams, orange-tan
WOOD_D = "#7d5527"
FRAME = "#6b4a2f"        # window/door frames, brown
GLASS = "#3c4650"        # dark window glass
DOME = "#7b6a58"         # brown-grey faceted metal: tower dome
CROSS = "#b8502a"        # rust-red cross on the tower
GOLD = "#a9852f"         # dark bronze-gold: frame, letters, crosses
ICONBG = "#cfc7b8"       # light silver icon field
TERRA = "#b9b2a4"
KERB = "#a49c8e"
STEP = "#aca89e"

# ---- heights above zg (metres) ----
EAVE = 4.0               # hall eaves (OSM height)
RIDGE = 7.7              # hall ridge
NART = 3.4               # narthex wall head
SHED_W = 3.05            # shed roof, west edge
SHED_E = 3.7             # shed roof at the hall wall
APSE_D = 1.9             # apse half-dome rise
T_OFF = 0.12             # terrace above zg
PORCH_WALL = 2.98        # veranda roof at the wall
PORCH_OUT = 2.62         # veranda roof at the outer edge
TOWER_TOP = 8.0          # shaft head
BELFRY = 1.35            # open belfry height

# stroke font for the golden letters: unit square, y up
FONT = {
    "С": [((1, 1), (0, 1)), ((0, 1), (0, 0)), ((0, 0), (1, 0))],
    "В": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, .5), (1, .5)),
          ((0, 0), (1, 0)), ((1, .9), (1, .1))],
    "Ъ": [((0, 0), (0, 1)), ((-.3, 1), (0, 1)), ((0, 1), (.55, 1)),
          ((.55, 1), (.55, 0)), ((.55, 0), (0, 0))],
    "Ч": [((0, 1), (0, .45)), ((0, .45), (1, .45)), ((1, 1), (1, 0))],
    "К": [((0, 0), (0, 1)), ((.9, 1), (.1, .5)), ((.9, 0), (.1, .5))],
    "Г": [((0, 1), (1, 1)), ((0, 0), (0, 1))],
    "Е": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, .5), (.8, .5)),
          ((0, 0), (1, 0))],
    "О": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, 0)), ((1, 0), (0, 0))],
    "Р": [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, .45), (1, .45)),
          ((1, 1), (1, .45))],
    "И": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 0), (1, 1))],
    ".": [((.2, .05), (.6, .05))],
}


def _fan(m, mat, w, cu, cv, R, a0, a1, nseg, n, color):
    """Triangle fan in the wall plane at offset n."""
    pts = [(cu + R * math.cos(math.radians(a0 + (a1 - a0) * i / nseg)),
            cv + R * math.sin(math.radians(a0 + (a1 - a0) * i / nseg)))
           for i in range(nseg + 1)]
    tri = []
    for i in range(nseg):
        tri += [w.at(cu, cv, n), w.at(pts[i][0], pts[i][1], n),
                w.at(pts[i + 1][0], pts[i + 1][1], n)]
    m.tri(mat, np.array(tri), None, color)


def _arc_band(m, mat, w, cu, cv, R, band, a0, a1, nseg, n, color):
    for i in range(nseg):
        aa = math.radians(a0 + (a1 - a0) * i / nseg)
        ab = math.radians(a0 + (a1 - a0) * (i + 1) / nseg)
        p0 = (cu + R * math.cos(aa), cv + R * math.sin(aa))
        p1 = (cu + R * math.cos(ab), cv + R * math.sin(ab))
        q0 = (cu + (R + band) * math.cos(aa), cv + (R + band) * math.sin(aa))
        q1 = (cu + (R + band) * math.cos(ab), cv + (R + band) * math.sin(ab))
        m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n),
               color)


def _letter(m, w, cu, cv, s, rot, ch, color, sw=.062):
    """One golden letter from stroke quads, rotated around its centre."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def pt(x, y):
        x, y = (x - .5) * s, (y - .5) * s
        return cu + x * ca - y * sa, cv + x * sa + y * ca
    for (x0, y0), (x1, y1) in FONT[ch]:
        ax, ay = pt(x0, y0)
        bx, by = pt(x1, y1)
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1e-9
        px, py = -dy / L * sw / 2, dx / L * sw / 2
        m.quad("flat", w.at(ax - px, ay - py, .05), w.at(bx - px, by - py, .05),
               w.at(bx + px, by + py, .05), w.at(ax + px, ay + py, .05), color)


def _gable_text(m, w, cu, cv, text, R, s0, s1, a0=160.0, a1=20.0):
    chars = [c for c in text if c != " "]
    for i, ch in enumerate(chars):
        a = a0 + (a1 - a0) * i / (len(chars) - 1)
        _letter(m, w, cu + R * math.cos(math.radians(a)),
                cv + R * math.sin(math.radians(a)),
                s0 + (s1 - s0) * i / (len(chars) - 1), a - 90.0, ch, GOLD)


def _win(m, w, u, v, ww, wh, frame=FRAME, glass=GLASS, door=False):
    """Surface-mounted window/door: frame blocks + glass, 3-4 cm off the wall."""
    t = .09 if door else .07
    m.panel("glass", w, u, v, ww, wh, .03, glass)
    fm = "wood" if door else "plaster"
    m.block(fm, w, u - t, v, t, wh, .02, .1, frame)
    m.block(fm, w, u + ww, v, t, wh, .02, .1, frame)
    m.block(fm, w, u - t, v + wh, ww + 2 * t, t, .02, .1, frame)
    if door:
        m.block("wood", w, u - t, v - .02, ww + 2 * t, .06, .02, .1, frame)
        m.block("wood", w, u + ww / 2 - .04, v, .08, wh, .04, .09, frame)
    else:
        m.block("plaster", w, u, v + wh / 2 - .03, ww, .06, .04, .08, frame)
        m.block("plaster", w, u + ww / 2 - .03, v, .06, wh, .04, .08, frame)
        m.block("plaster", w, u - .12, v - .07, ww + .24, .07, .02, .12, WHITE2)


def _half_dome(m, mat, cx, cy, z, R, hprof, a0, a1, sides, color):
    rings = []
    for (s, h) in hprof:
        rings.append([(cx + R * s * math.cos(math.radians(a0 + (a1 - a0) * i / sides)),
                       cy + R * s * math.sin(math.radians(a0 + (a1 - a0) * i / sides)),
                       z + h) for i in range(sides + 1)])
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(sides):
            m.quad(mat, a[i], a[i + 1], b[i + 1], b[i], color)


def _porch(m, lod, runs, zg, T):
    """Wooden veranda: posts on footings + beam + shed roof of the same shingles."""
    vT = T - zg
    for (p, q, dep, np_) in runs:
        w = Wall(p, q, zg, zg + 3)
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        off = dep + .3                                   # post / beam line
        ro = dep + .55                                   # roof outer edge
        for i in range(np_):
            t = (i + .5) / np_
            x = p[0] + dx * t + w.n[0] * off
            y = p[1] + dy * t + w.n[1] * off
            m.box("concrete", (x, y, T + .05), (.3, .3, .1), 0, STEP)
            h = PORCH_OUT - vT - .1
            m.box("wood", (x, y, T + .1 + h / 2), (.16, .16, h), 0, WOOD)
        a0, a1 = (p[0], p[1]), (q[0], q[1])               # roof up against the wall
        b0 = (p[0] + w.n[0] * ro, p[1] + w.n[1] * ro)
        b1 = (q[0] + w.n[0] * ro, q[1] + w.n[1] * ro)
        z_out, z_in = zg + PORCH_OUT, zg + PORCH_WALL
        m.quad("roof_tile", (b0[0], b0[1], z_out), (b1[0], b1[1], z_out),
               (a1[0], a1[1], z_in + .06), (a0[0], a0[1], z_in + .06), ROOF)
        m.box("wood", ((p[0] + w.n[0] * off + q[0] + w.n[0] * off) / 2,
                       (p[1] + w.n[1] * off + q[1] + w.n[1] * off) / 2,
                       z_out - .17),
              (L + .3, .09, .3), math.degrees(math.atan2(dy, dx)), WOOD_D)


def _tower(m, lod, tx, ty, zg, trim, dome_c, cross_c):
    s = .85
    ring = [(tx - s, ty - s), (tx + s, ty - s), (tx + s, ty + s), (tx - s, ty + s)]
    z_sh = zg + TOWER_TOP
    m.prism("plaster", ring, zg, z_sh, color=trim)
    z_c = z_sh
    big = [(tx - s - .15, ty - s - .15), (tx + s + .15, ty - s - .15),
           (tx + s + .15, ty + s + .15), (tx - s - .15, ty + s + .15)]
    m.prism("plaster", big, z_c, z_c + .25, color=trim)
    z_b = z_c + .25
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.box("plaster", (tx + dx * .72, ty + dy * .72, z_b + BELFRY / 2),
              (.2, .2, BELFRY), 0, trim)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        m.box("plaster", (tx + dx * .8, ty + dy * .8, z_b + BELFRY / 2),
              (.14, .14, BELFRY), 0, trim)
        if lod == 0:  # round arch over the opening, proud of the shaft face
            w = Wall((tx + dx * .92 - dy * .6, ty + dy * .92 + dx * .6),
                     (tx + dx * .92 + dy * .6, ty + dy * .92 - dx * .6),
                     z_b, z_b + 1)
            _arc_band(m, "plaster", w, w.L / 2, .55, .55, .1, 0, 180, 8, .02, trim)
    z_t = z_b + BELFRY
    m.prism("plaster", big, z_t, z_t + .25, color=trim)
    # octagonal drum under the dome
    oct_r = 1.06
    oct_ring = [(tx + oct_r * math.cos(math.radians(22.5 + 45 * k)),
                 ty + oct_r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    m.prism("plaster", oct_ring, z_t + .25, z_t + .45, color=trim)
    # faceted brown-grey dome (photo), flat-shaded
    m.revolve("roof_metal",
              [(1.0, 0), (1.03, .22), (.93, .58), (.7, .95), (.36, 1.24),
               (.07, 1.42)],
              (tx, ty, z_t + .45), sides=8, color=dome_c, smooth=False)
    zc = z_t + .45 + 1.42
    m.tube("metal_dark", [(tx, ty, zc - .05), (tx, ty, zc + .85)], .045, 6, cross_c)
    m.tube("metal_dark", [(tx - .26, ty, zc + .5), (tx + .26, ty, zc + .5)],
           .04, 6, cross_c)
    m.tube("metal_dark", [(tx - .17, ty, zc + .17), (tx + .17, ty, zc + .17)],
           .032, 5, cross_c)
    for ex in (tx - .26, tx + .26):                    # flared crossbar ends
        m.box("metal_dark", (ex, ty, zc + .5), (.09, .05, .16), 0, cross_c)
    m.box("metal_dark", (tx, ty, zc + .85), (.05, .14, .09), 0, cross_c)


def build(b, m, lod, r, P):
    ring = b.ring
    z0, zg = b.z0, b.zg
    T = zg + T_OFF
    EAVEz = zg + EAVE
    RIDGEz = zg + RIDGE
    NARTz = zg + NART
    base = P.get("wall_color") or WHITE
    roofc = P.get("roof_color") or ROOF
    trim = P.get("accent") or WHITE

    r0, r1, r2, r3, r4 = ring[0], ring[1], ring[2], ring[3], ring[4]
    r5, r6, r7, r8, r9 = ring[5], ring[6], ring[7], ring[8], ring[9]
    apse = ring[9:14]
    xn = (r1[1] + r2[1]) / 2.0          # hall north wall y
    xs = (r7[1] + r8[1]) / 2.0          # hall south wall y
    ymid = (xn + xs) / 2.0
    xw = r2[0] - .1                     # hall west (gable) wall plane
    xe = 9808.0                         # hall east (apse spring) plane
    # apse circle through r9, r11, r13
    A = np.array(r9)
    Bp = np.array(ring[11])
    C = np.array(ring[13])
    d = 2 * (A[0] * (Bp[1] - C[1]) + Bp[0] * (C[1] - A[1]) + C[0] * (A[1] - Bp[1]))
    ux = ((A[0] ** 2 + A[1] ** 2) * (Bp[1] - C[1]) + (Bp[0] ** 2 + Bp[1] ** 2) *
          (C[1] - A[1]) + (C[0] ** 2 + C[1] ** 2) * (A[1] - Bp[1])) / d
    uy = ((A[0] ** 2 + A[1] ** 2) * (C[0] - Bp[0]) + (Bp[0] ** 2 + Bp[1] ** 2) *
          (A[0] - C[0]) + (C[0] ** 2 + C[1] ** 2) * (Bp[0] - A[0])) / d
    R_ap = math.dist(A.tolist(), (ux, uy))
    a_ap0 = math.degrees(math.atan2(A[1] - uy, A[0] - ux))
    a_ap1 = math.degrees(math.atan2(C[1] - uy, C[0] - ux))
    tx, ty = (r3[0] + r4[0]) / 2.0 - .2, r3[1] - .35   # tower centre

    # ================================================================ lod 2
    if lod == 2:
        m.prism("flat", [(9788.1, -5682.9), (9793.5, -5682.9), (9793.5, -5669.9),
                         (9788.1, -5669.9)], z0, NARTz, color=base)
        m.prism("flat", [(xw, xs - .2), (xe, xs - .2), (xe, xn + .2), (xw, xn + .2)],
                z0, EAVEz, color=base)
        m.prism("flat", apse + [(xe, ring[13][1]), (xe, r9[1])], z0, EAVEz,
                color=base)
        m.polygon("flat", [(xw - .3, xs - .5), (xe, xs - .5), (xe, ymid),
                           (xw - .3, ymid)], RIDGEz, (), roofc)
        m.polygon("flat", [(xw - .3, xn + .5), (xe, xn + .5), (xe, ymid),
                           (xw - .3, ymid)], RIDGEz, (), roofc)
        m.prism("flat", [(tx - .85, ty - .85), (tx + .85, ty - .85),
                         (tx + .85, ty + .85), (tx - .85, ty + .85)], z0,
                zg + TOWER_TOP, color=base)
        m.revolve("flat", [(.98, 0), (1.0, .5), (.6, 1.1), (.05, 1.45)],
                  (tx, ty, zg + TOWER_TOP + .5), sides=6, color=DOME)
        return

    # ================================================================ walls
    def wz(p, q, hz):
        return Wall(p, q, z0, hz)

    walls = {
        0: wz(r0, r1, EAVEz), 1: wz(r1, r2, EAVEz), 2: wz(r2, r3, NARTz),
        3: wz(r3, r4, NARTz), 4: wz(r4, r5, NARTz), 5: wz(r5, r6, NARTz),
        6: wz(r6, r7, NARTz), 7: wz(r7, r8, EAVEz), 8: wz(r8, r9, EAVEz),
        14: wz(ring[14], r0, EAVEz), 15: wz(r1, ring[14], EAVEz),
    }
    for i in range(9, 14):
        walls[i] = wz(ring[i], ring[i + 1], EAVEz)
    wG = Wall(r2, r7, z0, RIDGEz)        # west gable wall, faces west
    for w in walls.values():
        m.wall("plaster", w, color=base)
    m.wall("plaster", wG, color=base)
    # east gable triangle behind the apse dome
    m.tri("plaster", np.array([[xe, r8[1], EAVEz], [xe, ring[14][1] - .3, EAVEz],
                               [xe, ymid, RIDGEz]]), None, base)

    # ================================================================ roofs
    # the hall is rotated ~5 deg in plan: build roof, ridge and fascias in
    # its own frame so the eave overhang is constant and nothing overhangs
    # the gable or floats past the east end
    ov = .45
    cw = ((r2[0] + r7[0]) / 2, (r2[1] + r7[1]) / 2)     # gable-wall midpoint
    ce = ((r1[0] + r8[0]) / 2, (r1[1] + r8[1]) / 2)     # east-end midpoint
    th = math.atan2(ce[1] - cw[1], ce[0] - cw[0])
    cu = (math.cos(th), math.sin(th))
    ps = (math.sin(th), -math.cos(th))                  # unit vector to the south
    half_s = (r7[0] - cw[0]) * ps[0] + (r7[1] - cw[1]) * ps[1]
    half_n = -((r2[0] - cw[0]) * ps[0] + (r2[1] - cw[1]) * ps[1])
    # the roof planes run past the apse tip like a deep eave overhang, so no
    # open wedge is left between slope cut edge, apse wall and half-dome
    a_ap = ((ux + R_ap + .12) - cw[0]) * cu[0] + (uy - cw[1]) * cu[1]
    u_e = max(math.dist(cw, ce) + .35, a_ap + .4)
    es, en = half_s + ov, -(half_n + ov)

    def hp(a, b, z):                                    # a along hall, b across (+south)
        return (cw[0] + cu[0] * a + ps[0] * b,
                cw[1] + cu[1] * a + ps[1] * b, z)
    m.quad("roof_tile", hp(0, es, EAVEz), hp(u_e, es, EAVEz),
           hp(u_e, 0, RIDGEz), hp(0, 0, RIDGEz), roofc)
    m.quad("roof_tile", hp(u_e, en, EAVEz), hp(0, en, EAVEz),
           hp(0, 0, RIDGEz), hp(u_e, 0, RIDGEz), roofc)
    # soffit slabs 6 cm under the roof planes plus boards at the east cut: the
    # attic void stays enclosed, so nothing is ever seen through the backfaces
    so = .06
    m.quad("plaster", hp(-.03, es, EAVEz - so), hp(-.03, 0, RIDGEz - so),
           hp(u_e, 0, RIDGEz - so), hp(u_e, es, EAVEz - so), WHITE)
    m.quad("plaster", hp(u_e, en, EAVEz - so), hp(u_e, 0, RIDGEz - so),
           hp(-.03, 0, RIDGEz - so), hp(-.03, en, EAVEz - so), WHITE)
    m.quad("plaster", hp(u_e, en, EAVEz), hp(u_e, en, EAVEz - so),
           hp(u_e, 0, RIDGEz - so), hp(u_e, 0, RIDGEz), WHITE)
    m.quad("plaster", hp(u_e, 0, RIDGEz), hp(u_e, es, EAVEz),
           hp(u_e, es, EAVEz - so), hp(u_e, 0, RIDGEz - so), WHITE)
    rot = math.degrees(th)
    m.box("roof_tile", hp(u_e / 2, 0, RIDGEz - .02), (u_e, .3, .14), rot, ROOF_D)
    # fascia boards under the eaves: block the see-through gap under the roof edge
    for be in (es, en):
        m.box("plaster", hp(u_e / 2, be, EAVEz - .12), (u_e, .07, .28), rot, WHITE)
    # backing board under the north fascia: east of the north wall end the apse
    # curves away and leaves a see-through slot between fascia and wall top
    m.box("plaster", hp(u_e / 2, en + .02, EAVEz - .175), (u_e, .06, .35), rot, WHITE)
    # slim metal cross on the ridge above the gable apex (photo)
    xr = hp(.12, 0, RIDGEz)
    m.tube("metal_dark", [xr, (xr[0], xr[1], RIDGEz + .72)], .03, 6, "#9a958c")
    m.tube("metal_dark", [hp(.12, -.2, RIDGEz + .5), hp(.12, .2, RIDGEz + .5)],
           .024, 6, "#9a958c")
    # apse half-dome
    hp = [(1.0, -.1), (.94, .4), (.8, .9), (.6, 1.4), (.32, 1.78), (.06, APSE_D)]
    _half_dome(m, "roof_tile", ux, uy, EAVEz, R_ap + .12, hp, a_ap0, a_ap1,
               14 if lod == 0 else 8, roofc)
    # narthex shed roof, falling to the west
    yn_o, ys_o = r3[1] - .35, r5[1] - .3
    m.quad("roof_tile", (r4[0] - .3, ys_o, zg + SHED_W), (r2[0] + .2, ys_o, zg + SHED_E),
           (r2[0] + .2, yn_o, zg + SHED_E), (r4[0] - .3, yn_o, zg + SHED_W), roofc)
    wWest = Wall((r4[0] - .3, ys_o), (r4[0] - .3, yn_o), z0, zg + SHED_W + .12)
    m.wall("plaster", wWest, color=WHITE)   # shed fascia

    if lod == 1:
        wS, wN = walls[7], walls[1]
        for u in (2.0, 5.0, 8.0, 11.0):
            m.panel("glass", wS, u, vT := (T - z0) + 1.0, 1.5, 1.7, .03, GLASS)
        for u in (2.2, 5.4, 8.6, 11.8):
            m.panel("glass", wN, u, (T - z0) + 1.2, 1.2, 1.5, .03, GLASS)
        _porch(m, lod, ((r5, r6, 1.45, 2), (r7, r8, 1.7, 6)), zg, T)
        _tower(m, lod, tx, ty, zg, trim, DOME, CROSS)
        m.polygon("paving", b.ring, T, (), TERRA)
        m.prism("kerb", b.ring, z0, T, top=False, color=KERB)
        return

    # ================================================= lod 0 detail =====
    vT = T - z0
    for i, w in walls.items():
        if w.L > 1.2:
            m.block("stone", w, 0, 0, w.L, vT + .9, 0, .06, PLINTH)
    m.block("stone", wG, 0, 0, wG.L, vT + .9, 0, .06, PLINTH)
    for i in (1, 7):
        w = walls[i]
        m.block("plaster", w, 0, w.H - .3, w.L, .3, 0, .12, WHITE2)

    # ---- west gable: icon, golden text, gold cross
    Lw = wG.L
    cu = Lw / 2.0
    v_ic = (zg + 4.5) - z0
    m.panel("flat", wG, cu - .4, v_ic, .8, 1.25, .04, ICONBG)
    _fan(m, "flat", wG, cu, v_ic + 1.25, .4, 0, 180, 9, .04, ICONBG)
    _fan(m, "flat", wG, cu, v_ic + .78, .15, 0, 360, 10, .06, GOLD)     # halo
    m.block("flat", wG, cu - .1, v_ic + .1, .2, .62, .06, .08, "#7a4032")
    m.block("flat", wG, cu - .24, v_ic + .4, .48, .13, .06, .08, "#7a4032")
    _arc_band(m, "flat", wG, cu, v_ic + 1.25, .4, .13, 0, 180, 9, .05, GOLD)
    m.block("flat", wG, cu - .53, v_ic - .12, .13, 1.37, .05, .09, GOLD)
    m.block("flat", wG, cu + .4, v_ic - .12, .13, 1.37, .05, .09, GOLD)
    m.block("flat", wG, cu - .53, v_ic - .18, 1.06, .1, .05, .09, GOLD)
    _gable_text(m, wG, cu, v_ic + 1.15, "СВ. ВЪЧК ГЕОРГИ", .92, .27, .33)
    zc = zg + 7.3
    m.block("flat", wG, cu - .035, zc - z0 - .35, .07, .62, .05, .09, GOLD)
    m.block("flat", wG, cu - .16, zc - z0 - .18, .32, .07, .05, .09, GOLD)
    # barge boards along the gable rakes
    for (ua, va) in ((0.0, EAVEz - z0), (Lw, EAVEz - z0)):
        ub, vb = Lw / 2.0, RIDGEz - z0
        du, dv = ub - ua, vb - va
        L2 = math.hypot(du, dv)
        pu, pv = -dv / L2 * .5, du / L2 * .5
        if ua < ub:
            m.quad("plaster", wG.at(ua, va, .16), wG.at(ub, vb, .16),
                   wG.at(ub + pu, vb + pv, .16), wG.at(ua + pu, va + pv, .16), trim)
        else:
            m.quad("plaster", wG.at(ua, va, .16), wG.at(ua + pu, va + pv, .16),
                   wG.at(ub + pu, vb + pv, .16), wG.at(ub, vb, .16), trim)

    # ---- south facade behind the veranda: windows + glazed door
    wS = walls[7]
    for u in (1.6, 4.6, 7.6, 10.4):
        _win(m, wS, u, vT + 1.0, 1.5, 1.7)
    _win(m, wS, 12.6, vT, 1.2, 2.3, door=True)
    # ---- north facade: windows
    wN = walls[1]
    for u in (2.2, 5.4, 8.6, 11.8):
        _win(m, wN, u, vT + 1.2, 1.2, 1.5)
    # ---- narthex: door on the west face, two windows south
    wWn = walls[4]
    _win(m, wWn, wWn.L / 2 - .6, vT, 1.2, 2.2, door=True)
    wSn = walls[5]
    for u in (1.0, 2.6):
        _win(m, wSn, u, vT + 1.1, 1.0, 1.3)
    # ---- apse: narrow window on the east facet
    wA = walls[11]
    _win(m, wA, wA.L / 2 - .3, vT + 1.5, .6, 1.6)

    _porch(m, 0, ((r5, r6, 1.45, 2), (r7, r8, 1.7, 6)), zg, T)
    _tower(m, 0, tx, ty, zg, trim, DOME, CROSS)

    # ---- terrace
    m.polygon("paving", b.ring, T, (), TERRA)
    m.prism("kerb", b.ring, z0, T, top=False, color=KERB)
    m.box("concrete", (9806.6, -5681.05, T - .07), (2.4, .8, .14), 5, STEP)