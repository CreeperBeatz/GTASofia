"""Храм "Св. мчк Георги Софийски Най-нови" (wikidata Q19705003), Красно село юг.

A small new parish church on a ~9.3 x 9.2 m plot in the medical-colony quarter:
a near-square white plastered hall (walls to 4.5 m eaves), a half-cylinder apse
on the north-west end with its own half-cone roof, a gabled red-tile roof with
the ridge over the hall, an octagonal drum with a copper-green dome and a gold
cross, arched windows with stone surrounds, a stone portal on the south-east
(front) side with steps and the church name in two lines of lettering, stone
plinth, corner pilasters and a paved plot. No survey photos exist, so the look
follows the type of a small Bulgarian Orthodox chapel built since 2000.

Params: wall_color, roof_color, accent (dome), height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.public import arch_win, COPPER, GOLD, GLASS, DARKGLASS, WHITE, STONE, TRIM_PLASTER

HALL = 8.5               # side of the square hall
EAVES = 4.5              # wall top above zg
PITCH = 35.0             # gable roof pitch, degrees
OVER = .35               # roof overhang
APSE_R = 2.1             # apse radius
APSE_AT = 4.05           # apse axis distance from hall centre (on +v wall)
DRUM_R = 1.0             # drum radius
PLASTER = "#e3ddcd"      # sun-faded white plaster
ROOF = "#9a4f3a"         # muted red tile
ROOF2 = "#8c4636"
STONE_C = "#cfc4ae"
DOOR = "#5a4632"
BOARD = "#41483d"        # dark green name board
LETTER = "#ece7d6"

# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "Х": [((0, 0), (.59, .93)), ((.59, 0), (0, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .46), (.55, .93)), ((0, .46), (.55, .46))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "М": [((0, 0), (0, .93)), ((0, .93), (.295, .05)), ((.295, .05), (.59, .93)), ((.59, .93), (.59, 0))],
    "С": [((0, .93), (.55, .93)), ((0, .93), (0, 0)), ((0, 0), (.55, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .46)), ((.5, .46), (0, .46)),
          ((0, .46), (.55, .46)), ((.55, .46), (.55, 0)), ((.55, 0), (0, 0))],
    "Ч": [((0, .93), (0, .46)), ((0, .46), (.59, .46)), ((.59, .93), (.59, 0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.52, .93))],
    "Е": [((0, .93), (.52, .93)), ((0, .46), (.48, .46)), ((0, 0), (.52, 0)), ((0, .93), (0, 0))],
    "О": [((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((.55, 0), (0, 0)), ((0, 0), (0, .93))],
    "И": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, .93), (.59, 0))],
    "Ф": [((.295, 1.05), (.295, -.1)), ((.295, .78), (0, .78)), ((0, .78), (0, .15)),
          ((0, .15), (.295, .15)), ((.295, .78), (.59, .78)), ((.59, .78), (.59, .15)), ((.59, .15), (.295, .15))],
    "Й": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((.045, .03), (.545, .90)),
          ((.17, 1.02), (.295, .96)), ((.295, .96), (.42, 1.02))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "-": [((.05, .40), (.54, .40))],
    ".": [((.24, .02), (.30, .02)), ((.30, .02), (.30, .08)), ((.30, .08), (.24, .08)), ((.24, .08), (.24, .02))],
    " ": [],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h; continue
        for a, b in GLYPHS.get(ch, GLYPHS["-"]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .14 * h, n, color)
        x += .72 * h


def name_board(m, w, uc, v):
    """Dark board with the church name in two lines of stroke lettering."""
    l1, l2 = "ХРАМ СВ. МЧК ГЕОРГИ СОФИЙСКИ", "НАЙ-НОВИ"
    h1, h2 = .155, .185
    tw = max(_text_width(l1, h1), _text_width(l2, h2))
    bw, bh = tw + .5, .78
    u0 = uc - bw / 2
    m.block("plastic", w, u0, v, bw, bh, .02, .10, BOARD)
    sign_text(m, w, uc - _text_width(l1, h1) / 2, v + bh - .16 - h1, h1, l1, LETTER, .115)
    sign_text(m, w, uc - _text_width(l2, h2) / 2, v + .10, h2, l2, LETTER, .115)
    return u0, u0 + bw


# ---------------------------------------------------------------- the church
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ze = zg + (P.get("height") or EAVES)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    dc = P.get("accent") or COPPER
    poly = Polygon(b.ring).buffer(0)
    rr = list(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    e0 = np.array(rr[1]) - np.array(rr[0]); e1 = np.array(rr[2]) - np.array(rr[1])
    u = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    u = u / (np.hypot(*u) or 1)
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    C = np.array(rr).mean(0)

    def W(a, bb):
        return C + u * a + v * bb

    h = HALL / 2 + OVER                       # roof half-width
    rise = h * math.tan(math.radians(PITCH))  # ridge above eaves
    hall = [tuple(W(sx * h, sy * h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hallw = [tuple(W(sx * HALL / 2, sy * HALL / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    # ---- paved plot, a little above the terrain (lod2 stays material 'flat' only)
    if lod != 2:
        m.drape("paving", Polygon(b.ring).buffer(2.0), .10, 2.0, "#a9a396")
    if lod == 0:
        # low plaster fence with piers and two rails around the plot
        fp = list(Polygon(b.ring).buffer(1.2).exterior.coords)[:-1]
        for i in range(len(fp)):
            p, q = np.array(fp[i]), np.array(fp[(i + 1) % len(fp)])
            n = max(1, round(math.dist(p, q) / 2.8))
            for k in range(n):
                pt = p + (q - p) * (k / n)
                m.box("plaster", (pt[0], pt[1], zg + 1.05), (.09, .09, 2.1), color="#e2dbc9")
            m.box("plaster", (p[0], p[1], zg + 1.15), (.30, .30, 2.3), color="#e2dbc9")
            m.box("plaster", (p[0], p[1], zg + 2.38), (.40, .40, .12), color="#d8d1bf")
            m.tube("metal", [(*p, zg + 1.10), (*q, zg + 1.10)], .030, 4, "#8a8578")

    if lod == 2:
        m.prism("flat", hall, z0, ze, color=wc, top_mat="flat", top_color=rc)
        m.revolve("flat", [(APSE_R, 0), (APSE_R, ze - zg)], (W(0, APSE_AT)[0], W(0, APSE_AT)[1], zg), sides=6, color=wc)
        m.revolve("flat", [(APSE_R + .2, 0), (.05, 1.5)], (W(0, APSE_AT)[0], W(0, APSE_AT)[1], ze), sides=6, color=rc)
        m.revolve("flat", [(DRUM_R + .15, 0), (.05, 1.1)], (C[0], C[1], ze + rise - .2), sides=6, color=dc)
        return

    # ---- hall walls
    ws = [Wall(hallw[i], hallw[(i + 1) % 4], z0, ze) for i in range(4)]
    # walls: 0 = +v end? order of hallw: (-,-),(+,-),(+,+),(-,+) in (u,v): wall i from corner i to i+1
    #   wall 0: v=-h side (front, entrance)  wall 1: u=+h  wall 2: v=+h (apse)  wall 3: u=-h
    ops = {i: [] for i in range(4)}
    front, back, side1, side2 = ws[0], ws[2], ws[1], ws[3]
    # entrance opening on the front wall
    du, dv, dw, dh = front.L / 2 - .8, .75, 1.6, 2.35
    ops[0].append(Opening(du, dv, dw, dh, .2))
    # two arched windows each side wall, one small each side of the door on the front,
    # none on the apse wall
    for wi, w in ((1, side1), (3, side2)):
        for k, vv in ((-1.6, 1.7), (1.6, 1.7)):
            ops[wi].append(Opening(w.L / 2 + k - .45, vv, .9, 1.75, .16))
    for k, uu in ((-2.2, 1.5), (2.2, 1.5)):
        ops[0].append(Opening(front.L / 2 + k - .4, uu, .8, 1.6, .16))
    for i in (1, 3):
        m.wall("plaster", ws[i], ops[i], wc)
        # rhythm on the long blank walls: string course at sill height + mid pilasters
        if ws[i].L > 3:
            m.block("plaster", ws[i], 0, 1.56, ws[i].L, .14, 0, .06, TRIM_PLASTER)
            for uu in (ws[i].L * .16, ws[i].L * .84):
                m.block("plaster", ws[i], uu - .15, .55, .30, ze - zg - .85, 0, .08, "#eae3d2")
    m.wall("plaster", front, ops[0], wc)
    m.wall("plaster", back, [], wc)
    # glazing + arched surrounds
    for wi in (0, 1, 3):
        for o in ops[wi]:
            if abs(o.w - 1.6) < .01:
                continue
            arch_win(m, ws[wi], o.u, o.v, o.w, o.h, 0, frame=STONE_C, glass=GLASS)
    # door
    m.panel("door", front, du, dv, dw, dh, -.05, DOOR)
    m.panel("glass", front, du + .18, dv + 1.35, dw - .36, .8, -.03, "#6d7d8a")
    m.block("stone", front, du - .16, dv, .16, dh + .1, .02, .12, STONE_C)
    m.block("stone", front, du + dw, dv, .16, dh + .1, .02, .12, STONE_C)
    vs = dv + dh + .1
    aa = np.linspace(0, math.pi, 9)
    tri = []
    Rw = dw / 2
    for i in range(8):
        tri += [front.at(du + dw / 2, vs, .03),
                front.at(du + dw / 2 + (Rw + .06) * math.cos(aa[i]), vs + (Rw + .06) * math.sin(aa[i]), .03),
                front.at(du + dw / 2 + (Rw + .06) * math.cos(aa[i + 1]), vs + (Rw + .06) * math.sin(aa[i + 1]), .03)]
    m.tri("stone", np.array(tri), None, STONE_C)
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("stone",
               front.at(du + dw / 2 + Rw * math.cos(ab[i]), vs + Rw * math.sin(ab[i]), .04),
               front.at(du + dw / 2 + (Rw + .22) * math.cos(ab[i]), vs + (Rw + .22) * math.sin(ab[i]), .04),
               front.at(du + dw / 2 + (Rw + .22) * math.cos(ab[i + 1]), vs + (Rw + .22) * math.sin(ab[i + 1]), .04),
               front.at(du + dw / 2 + Rw * math.cos(ab[i + 1]), vs + Rw * math.sin(ab[i + 1]), .04), STONE_C)
    # steps down to the plot (paving drape sits ~.10 above terrain)
    for vn, vh, nn in ((.56, .66, 1.8), (.65, .76, 1.5)):
        m.block("concrete", front, du - 1.4, vn, 2.8, vh - vn, .0, nn, "#aca89e")
    name_board(m, front, front.L / 2, dv + dh + .75)

    # ---- plinth, pilasters, cornice
    for i, w in enumerate(ws):
        m.block("stone", w, 0, 0, w.L, .55, 0, .06, "#b3a897")
        m.block("plaster", w, 0, w.H - .30, w.L, .18, 0, .07, TRIM_PLASTER)
    for i in range(4):
        p, q = np.array(hallw[i]), np.array(hallw[(i + 1) % 4])
        w = Wall(p, q, z0, ze)
        for uu in (.0, w.L - .32):
            m.block("plaster", w, uu, .55, .32, ze - zg - .85, 0, .05, "#d8d1bf")

    # ---- gable roof, ridge along v (front-to-apse)
    zR = ze + rise
    # two slopes: west side (u-) and east side (u+), ridge line W(0,-h)-W(0,h)
    m.quad("roof_tile", (*W(-h, -h), ze), (*W(0, -h), zR), (*W(0, h), zR), (*W(-h, h), ze), rc)
    m.quad("roof_tile", (*W(0, -h), zR), (*W(h, -h), ze), (*W(h, h), ze), (*W(0, h), zR), rc)
    m.tube("metal", [(*W(0, -h), zR + .02), (*W(0, h), zR + .02)], .08, 5, ROOF2)
    # fascia boards along eaves and rakes so the overhang reads solid
    for s2 in (-1, 1):
        m.tube("metal", [(*W(-h, s2 * h), ze - .04), (*W(h, s2 * h), ze - .04)], .07, 5, ROOF2)
        for su in (-1, 1):
            m.tube("metal", [(*W(su * h, s2 * h), ze - .04), (*W(0, s2 * h), zR - .02)], .07, 5, ROOF2)
    # gable triangles (plaster) front and back at the WALL plane + round oculus in the front gable
    for sgn in (-1, 1):
        g1, g2 = (W(-HALL / 2, sgn * HALL / 2), W(HALL / 2, sgn * HALL / 2))
        ap = W(0, sgn * HALL / 2)
        m.tri("plaster", np.array([[*g1, ze], [*g2, ze], [*ap, zR - .05]]), None, wc)
        gi1, gi2 = (W(-HALL / 2, sgn * (HALL / 2 - .04)), W(HALL / 2, sgn * (HALL / 2 - .04)))
        m.tri("plaster", np.array([[*gi2, ze], [*gi1, ze], [*W(0, sgn * (HALL / 2 - .04)), zR - .05]]), None, wc)
    ctr = W(0, -HALL / 2)
    nrm = -v
    tng = np.array([-nrm[1], nrm[0]])
    zc = ze + rise * .42
    arc = []
    for a in np.linspace(0, 2 * math.pi, 13):
        p2 = ctr + nrm * .03 + .42 * math.cos(a) * tng
        arc.append([p2[0], p2[1], zc + .42 * math.sin(a)])
    tri = []
    for i in range(12):
        tri += [[ctr[0] + nrm[0] * .03, ctr[1] + nrm[1] * .03, zc], arc[i], arc[i + 1]]
    m.tri("plaster", np.array(tri), None, TRIM_PLASTER)
    arc = []
    for a in np.linspace(0, 2 * math.pi, 13):
        p2 = ctr + nrm * .05 + .30 * math.cos(a) * tng
        arc.append([p2[0], p2[1], zc + .30 * math.sin(a)])
    tri = []
    for i in range(12):
        tri += [[ctr[0] + nrm[0] * .05, ctr[1] + nrm[1] * .05, zc], arc[i], arc[i + 1]]
    m.tri("glass", np.array(tri), None, DARKGLASS)

    # ---- apse: half-cylinder + half-cone + three narrow windows
    ac = W(0, APSE_AT)
    m.revolve("plaster", [(APSE_R, z0), (APSE_R, ze)], (ac[0], ac[1], 0), sides=16, color=wc)
    m.revolve("roof_tile", [(APSE_R + .22, ze - .15), (APSE_R * .75, ze + .8), (.04, ze + 1.55)],
              (ac[0], ac[1], 0), sides=16, color=rc)
    if lod == 0:  # tile-course rings: the revolve loses the tile texture projection
        for rad, zz in ((2.08, ze + .22), (1.68, ze + .70), (0.92, ze + 1.13)):
            ring = [(ac[0] + rad * math.cos(t), ac[1] + rad * math.sin(t), zz)
                    for t in np.linspace(0, 2 * math.pi, 17)]
            m.tube("metal", ring, .05, 5, ROOF2)
    for ang in (-.7, 0, .7):
        dirv = math.cos(ang) * u + math.sin(ang) * v
        if dirv @ v < .2:
            continue
        tng2 = np.array([-dirv[1], dirv[0]])
        p0 = np.array(ac) + dirv * (APSE_R + .03)
        m.quad("glass", [*(p0 - tng2 * .22), zg + 1.6], [*(p0 + tng2 * .22), zg + 1.6],
               [*(p0 + tng2 * .22), zg + 3.4], [*(p0 - tng2 * .22), zg + 3.4], DARKGLASS)
        p1 = np.array(ac) + dirv * (APSE_R + .01)
        m.quad("glass", [*(p1 + tng2 * .22), zg + 1.6], [*(p1 - tng2 * .22), zg + 1.6],
               [*(p1 - tng2 * .22), zg + 3.4], [*(p1 + tng2 * .22), zg + 3.4], DARKGLASS)
    m.revolve("stone", [(APSE_R + .05, zg + .55), (APSE_R + .05, zg)], (ac[0], ac[1], 0), sides=16, color="#b3a897")

    # ---- drum, dome, cross
    sides = 12
    dring = [(C[0] + DRUM_R * math.cos(t), C[1] + DRUM_R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    dz0 = zR - .55
    m.prism("plaster", dring, dz0, dz0 + 1.55, top=False, color=WHITE)
    for i in range(0, sides, 2):
        w = Wall(dring[i], dring[(i + 1) % sides], dz0, dz0 + 1.55)
        m.panel("glass", w, w.L * .3, .35, w.L * .4, .95, .03, DARKGLASS)
    rr2 = DRUM_R + .14
    dring2 = [(C[0] + rr2 * math.cos(t), C[1] + rr2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    m.prism("plaster", dring2, dz0 + 1.55, dz0 + 1.78, top=False, color=TRIM_PLASTER)
    zt = dz0 + 1.78
    m.revolve("roof_metal", [(DRUM_R + .18, 0), (DRUM_R + .14, .42), (DRUM_R * .95, .78),
                             (DRUM_R * .55, 1.02), (.03, 1.16)], (C[0], C[1], zt), sides=14, color=dc)
    zc2 = zt + 1.16
    m.tube("metal", [[C[0], C[1], zc2 - .05], [C[0], C[1], zc2 + .85]], .045, 6, GOLD)
    m.tube("metal", [[C[0] - .27, C[1], zc2 + .52], [C[0] + .27, C[1], zc2 + .52]], .038, 6, GOLD)
    m.tube("metal", [[C[0] - .17, C[1], zc2 + .18], [C[0] + .17, C[1], zc2 + .18]], .032, 5, GOLD)