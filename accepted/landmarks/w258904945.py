"""Ст. Николай Чудотворец (St. Nicholas Miraculous Church, об. Цар Калоян).

A small single-storey white chapel (11.8 x 6.3 m, eaves 4.0 m) with a shallow
gabled roof of warm brown barrel tiles, ridge along the long axis. White
roughcast walls on a grey-stone plinth; the west gable (edge 0, toward the
road) carries the recessed round-arch portal: dark wood double doors, a
plaque "СВЕТИ НИКОЛАЙ ЧУДОТВОРЕЦ", a blue icon lunette with gold halo, an
arch band, a black bracket lantern and an apex cross. The long walls have
two round-arch windows each with stone surrounds and grilles, and the south
wall a small gabled porch canopy. A low iron fence stands around the plot.

Params: wall_color (white plaster), roof_color (tiles), accent (bronze)."""
import math
import numpy as np
from arch.utility import _ccw, walls as ring_walls
from ks import rng

WHITE = "#d8cbab"        # weathered tan roughcast (photo _5)
WHITE_D = "#c8bb9c"      # shaded / weathered plaster
PLINTH = "#9a9284"       # grey stone plinth
PLINTH_D = "#7d766a"     # plinth joints
TILE = "#7f5c4d"         # barrel tiles, muted grey-brown (photo _5)
TILE_A, TILE_B = "#8a6555", "#77604f"
RIDGE_C = "#5f4436"
BOARD = "#ece7db"        # bargeboards, eaves fascia
WOOD = "#6a4630"         # door wood
WOOD_D = "#4a2f1e"       # door frame, panels
RECESS = "#57503f"       # shadowed arch recess
ICON = "#2e5f6e"         # lunette background
GOLD = "#c9a83c"
DARK = "#26221e"         # iron: grilles, fence, lantern, cross
GLASS = "#3c464d"
SURROUND = "#cfc3a6"     # window / portal arch surround (wall-toned)

# level marks above zg (metres)
PL_T = 0.55              # plinth top
Z1 = 4.0                 # eaves
RIDGE = 6.3              # ridge
WIN_V, WIN_W, WIN_H = 1.15, 0.75, 1.30    # arched window: rect part
DOOR_W, DOOR_H = 1.70, 2.45

GLYPH = {  # stroke capitals
    "А": [(.02, 0, .32, .98), (.32, .98, .62, 0), (.13, .36, .5, .36)],
    "В": [(.02, 0, .02, 1), (.02, 1, .58, 1), (.58, 1, .58, .52), (.02, .52, .58, .52),
          (.58, .52, .58, 0), (.02, 0, .58, 0)],
    "Е": [(.02, 0, .02, 1), (.02, 1, .58, 1), (.02, .5, .5, .5), (.02, 0, .58, 0)],
    "И": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, 1, .62, 0)],
    "Й": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, 1, .62, 0),
          (.2, 1.1, .32, 1.2), (.32, 1.2, .44, 1.1)],
    "К": [(.02, 0, .02, 1), (.6, 1, .06, .46), (.06, .54, .62, 0)],
    "Н": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, .46, .62, .46)],
    "О": [(.02, 0, .02, 1), (.02, 1, .62, 1), (.62, 1, .62, 0), (.02, 0, .62, 0)],
    "Р": [(.02, 0, .02, 1), (.02, 1, .55, 1), (.55, 1, .55, .48), (.02, .48, .55, .48)],
    "С": [(.6, 1, .06, 1), (.06, 1, .06, 0), (.06, 0, .6, 0)],
    "Т": [(.02, 1, .66, 1), (.34, 0, .34, 1)],
    "У": [(.02, 1, .34, .3), (.66, 1, .34, .3), (.34, .4, .34, -.14)],
    "Ч": [(.04, .45, .04, 1), (.04, .5, .6, .5), (.6, 0, .6, 1)],
    "Ц": [(.04, 0, .04, 1), (.04, 1, .6, 1), (.6, 0, .6, 1), (.62, .02, .74, -.16)],
    "Л": [(.06, 0, .2, 1), (.2, 1, .62, 1), (.62, 0, .62, 1)],
}


def _seg(m, x0, y0, x1, y1, t, at, color, n0=.03, n1=.06):
    """One stroke box: (x0,y0)-(x1,y1) in wall-local metres; at(u,v,n) -> 3D."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [at(*a, n1) for a in (A, B, C, D)] + [at(*a, n0) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color):
    """Stroke-capital text on a wall, baseline v, centred on u."""
    t = .19 * h
    x = -len(s) * .74 * h / 2
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPH.get(ch.upper(), GLYPH["О"]):
                _seg(m, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t,
                     lambda uu, vv, nn: w.at(uu, vv, nn), color)
        x += .74 * h
    return len(s) * .74 * h


def _disc(m, mat, w, cu, cv, rad, n, color, segs=12, a0=0.0, a1=2 * math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _qo(m, mat, pts, color, ref):
    """Quad/triangle fan facing away from ref (a point behind the surface)."""
    pts = [np.asarray(q, dtype=float) for q in pts]
    nrm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    c = np.mean(pts, axis=0)
    if np.dot(nrm, c - np.asarray(ref, dtype=float)) < 0:
        pts = pts[::-1]
    if len(pts) == 4:
        m.quad(mat, pts[0], pts[1], pts[2], pts[3], color=color)
    else:
        m.tri(mat, pts, color=color)


def _offset_ring(ring, d):
    """CCW ring pushed outwards by d metres."""
    out = []
    n = len(ring)
    for i in range(n):
        p, q, r = np.asarray(ring[i - 1]), np.asarray(ring[i]), np.asarray(ring[(i + 1) % n])
        e0 = q - p
        e0 = e0 / np.linalg.norm(e0)
        n1 = np.array([e0[1], -e0[0]])
        out.append(tuple(q + n1 * d))
    return out


def build(b, m, lod, r, P):
    WHITE = P.get("wall_color", "#d8cbab")
    TILE = P.get("roof_color", "#7f5c4d")
    GOLD = P.get("accent", "#c9a83c")
    z0, zg = b.z0, b.zg
    z1 = zg + Z1
    gv = zg - z0
    ring = _ccw(b.ring)
    cen = np.mean(ring, axis=0)
    p = {i: np.asarray(ring[i]) for i in range(len(ring))}
    Ro = _offset_ring(ring, 0.30)
    R = {i: np.asarray(Ro[i]) for i in range(len(Ro))}
    rA = (R[0] + R[1]) / 2          # ridge, west end
    rB = (R[2] + R[3]) / 2          # ridge, east end
    zR = zg + RIDGE
    ref = (*cen, zg + 2.0)

    # ------------------------------------------------------------ lod 2: flat massing
    if lod >= 2:
        m.prism("flat", ring, z0, zg + PL_T, color=PLINTH)
        m.prism("flat", ring, zg + PL_T, z1, color=WHITE)
        for a, bb in ((p[0], p[1]), (p[2], p[3])):
            mid = (a + bb) / 2
            _qo(m, "flat", [(*a, z1), (*bb, z1), (*mid, zR)], WHITE, ref)
        for c0, c1 in ((R[1], R[2]), (R[3], R[0])):
            _qo(m, "flat", [(*c0, z1), (*c1, z1), (*rB, zR), (*rA, zR)], TILE, ref)
        m.cover(b["id"])
        return

    # ------------------------------------------------------------ walls
    ws = ring_walls(ring, [], z0, z1)
    for i, (er, w) in enumerate(ws):
        if w.L < 1.2:
            continue
        L = w.L
        m.wall("plaster", w, [], color=WHITE)
        # plinth with block joints
        m.panel("concrete", w, 0, gv, L, PL_T, .04, PLINTH)
        if lod == 0:
            u = .9
            while u < L - .1:
                m.panel("concrete", w, u, gv, .03, PL_T - .04, .045, PLINTH_D)
                u += .9
        m.panel("plaster", w, 0, gv + Z1 - .18, L, .18, .03, WHITE_D)   # eaves shadow line

        if i in (1, 3):                                                 # long walls
            for uu in (L * .3, L * .7):
                _arch_window(m, w, uu, gv)
            if i == 1:                                                  # south porch canopy
                _porch(m, w, L, gv, ref)
        if i == 0:
            _portal(m, w, L, gv, lod, ref)

    # weathering stains on all walls (deterministic, photo _5)
    rr = rng(b["id"], "stain")
    for wi, (er, w) in enumerate(ws):
        Lw = w.L
        if Lw < 2.0:
            continue
        zones = ([(Lw * .3, .8), (Lw * .7, .8)] if wi in (1, 3) else
                 [(Lw / 2, 1.9)] if wi == 0 else [(Lw / 2, 1.6)])
        for k in range(9):
            dw = float(rr.uniform(1.4, 3.2))
            uu = float(rr.uniform(.2, max(.3, Lw - dw - .2)))
            if any(abs(uu + dw / 2 - zc) < zh + dw / 2 for zc, zh in zones):
                continue
            vv = gv + PL_T + .25 + float(rr.uniform(0, 1.3))
            m.panel("flat", w, uu, vv, dw, float(rr.uniform(.5, 1.3)), .02,
                    ("#b6a787", "#c8ba9a", "#ab9c7e")[k % 3])

    # ------------------------------------------------------------ roof
    NB = 7 if lod == 0 else 4
    for c0, c1 in ((R[1], R[2]), (R[0], R[3])):
        for k in range(NB):
            t0, t1 = k / NB, (k + 1) / NB
            z0t, z1t = z1 + (zR - z1) * t0, z1 + (zR - z1) * t1
            a0, a1 = c0 + (rA - c0) * t0, c0 + (rA - c0) * t1
            b0, b1 = c1 + (rB - c1) * t0, c1 + (rB - c1) * t1
            col = TILE if k % 2 == 0 else (TILE_A if k % 4 == 1 else TILE_B)
            _qo(m, "roof_tile", [(*a0, z0t), (*b0, z0t), (*b1, z1t), (*a1, z1t)], col, ref)
            _qo(m, "roof_tile", [(*a0, z0t - .04), (*a1, z1t - .04), (*b1, z1t - .04),
                                 (*b0, z0t - .04)], "#6a5a4c", (*cen, zR + 4))
    # gable triangles (wall plane)
    for a, bb in ((p[0], p[1]), (p[2], p[3])):
        _qo(m, "plaster", [(*a, z1), (*bb, z1), (*( (a + bb) / 2), zR)], WHITE, ref)
    # eaves fascia + flat bargeboards on the four rakes + ridge
    for a, bb in ((R[1], R[2]), (R[3], R[0])):
        _qo(m, "plaster", [(*a, z1 - .2), (*bb, z1 - .2), (*bb, z1 + .02), (*a, z1 + .02)],
            BOARD, ref)
    for a, ra in ((R[0], rA), (R[1], rA), (R[3], rB), (R[2], rB)):
        d = ra - a
        d = np.array([d[0], d[1], 0.0])
        d /= np.linalg.norm(d)
        npv = np.array([-d[1], d[0], 0.0])                 # horizontal, perpendicular
        mid = (np.asarray([*a, z1]) + np.asarray([*ra, zR])) / 2
        if np.dot(npv[:2], mid[:2] - cen) < 0:
            npv = -npv
        bl0 = np.asarray([*a, z1 + .01])
        bl1 = np.asarray([*ra, zR + .01])
        up = np.array([0, 0, .24])
        tl0, tl1 = bl0 + up + npv * .05, bl1 + up + npv * .05
        _qo(m, "plaster", [bl0, bl1, tl1, tl0], BOARD, mid - npv)
        _qo(m, "plaster", [tl0, tl1, tl1 - npv * .05, tl0 - npv * .05], BOARD, mid + up * 2)
    m.tube("plastic", [(*rA, zR + .08), (*rB, zR + .08)], .11, 6, RIDGE_C)

    # apex cross seated on the ridge, west end
    cx = np.asarray(rA)
    m.tube("metal_dark", [(*cx, zR + .02), (*cx, zR + .95)], .03, 5, DARK)
    m.tube("metal_dark", [(cx[0] - .18, cx[1], zR + .72), (cx[0] + .18, cx[1], zR + .72)],
           .028, 5, DARK)

    # ------------------------------------------------------------ fence
    Fr = _offset_ring(ring, 2.2)
    n = len(Fr)
    for i in range(n):
        a, bb = np.asarray(Fr[i]), np.asarray(Fr[(i + 1) % n])
        segs = [(a, bb)]
        if i == 0:                                  # gate gap on the west side
            segs = [(a, a + (bb - a) * .32), (a + (bb - a) * .68, bb)]
        for a2, b2 in segs:
            m.tube("metal_dark", [(*a2, zg + 1.45), (*b2, zg + 1.45)], .022, 5, DARK)
            m.tube("metal_dark", [(*a2, zg + .12), (*b2, zg + .12)], .02, 5, DARK)
            if lod <= 1:
                Lg = float(np.linalg.norm(b2 - a2))
                nk = max(1, int(Lg / .55))
                for k in range(nk + 1):
                    q = a2 + (b2 - a2) * k / nk
                    m.tube("metal_dark", [(*q, zg + .12), (*q, zg + 1.45)], .014, 4, DARK)
    for i in range(n):
        q = np.asarray(Fr[i])
        m.tube("metal_dark", [(*q, zg), (*q, zg + 1.55)], .03, 5, DARK)

    m.cover(b["id"])


def _arch_window(m, w, uu, gv):
    """Round-arch window: recess, stone surround, sill, dark glass, grille."""
    r = WIN_W / 2
    v0 = gv + WIN_V
    # recessed dark panel: rect + semicircular head
    m.panel("plaster", w, uu - r, v0, WIN_W, WIN_H, .03, RECESS)
    _disc(m, "plaster", w, uu, v0 + WIN_H, r, .03, RECESS, segs=10)
    # stone surround: jambs + arch band (proud)
    m.block("stone", w, uu - r - .14, v0, .14, WIN_H + .02, .04, .1, SURROUND)
    m.block("stone", w, uu + r, v0, .14, WIN_H + .02, .04, .1, SURROUND)
    for k in range(9):
        a0 = math.pi * k / 9 + .03
        a1 = math.pi * (k + 1) / 9 - .03
        pts = [w.at(uu + r * math.cos(a0), v0 + WIN_H + r * math.sin(a0), .04),
               w.at(uu + (r + .15) * math.cos(a0), v0 + WIN_H + (r + .15) * math.sin(a0), .04),
               w.at(uu + (r + .15) * math.cos(a1), v0 + WIN_H + (r + .15) * math.sin(a1), .04),
               w.at(uu + r * math.cos(a1), v0 + WIN_H + r * math.sin(a1), .04)]
        m.quad("stone", *pts, color=SURROUND)
    # sill
    m.block("stone", w, uu - r - .2, v0 - .1, WIN_W + .4, .1, .02, .14, "#cfc9b9")
    # dark glass + grille
    m.panel("glass", w, uu - r + .06, v0 + .08, WIN_W - .12, WIN_H - .1, .045, GLASS)
    _disc(m, "glass", w, uu, v0 + WIN_H, r - .06, .045, GLASS, segs=8)
    for k in (-1, 0, 1):
        m.tube("metal_dark", [w.at(uu + k * .22, v0 + .1, .06),
                              w.at(uu + k * .22, v0 + WIN_H + r - .1, .06)], .011, 4, DARK)
    m.tube("metal_dark", [w.at(uu - r + .08, v0 + WIN_H * .55, .06),
                          w.at(uu + r - .08, v0 + WIN_H * .55, .06)], .011, 4, DARK)


def _porch(m, w, L, gv, ref):
    """Gabled entrance porch on the south wall, centre (photo _5)."""
    uu = L / 2
    pw, out, zt, zf, rise = 2.9, 1.5, gv + 3.30, gv + 2.60, .40
    cref = w.at(uu, gv + 1.5, -1.0)                       # behind the wall
    for s in (1, -1):                                    # grey slopes up to the wall
        _qo(m, "roof_tile", [w.at(uu, zt + rise, 0), w.at(uu + s * pw / 2, zt, 0),
                             w.at(uu + s * pw / 2, zf, out), w.at(uu, zf + rise, out)],
            "#9a917f", cref)
    _qo(m, "plaster", [w.at(uu - pw / 2, zf, out), w.at(uu + pw / 2, zf, out),
                       w.at(uu, zf + rise, out)], "#ddd5c2", cref)   # front tympanum
    _qo(m, "plaster", [w.at(uu - pw / 2, zf, out), w.at(uu + pw / 2, zf, out),
                       w.at(uu + pw / 2, zf - .16, out), w.at(uu - pw / 2, zf - .16, out)],
        BOARD, cref)                                     # fascia under the tympanum
    for s in (1, -1):                                    # pediment rake trim
        m.tube("plastic", [w.at(uu + s * pw / 2, zf + .02, out + .03),
                           w.at(uu, zf + rise + .02, out + .03)], .045, 5, "#6a5f50")
    m.tube("plastic", [w.at(uu, zf + rise + .02, out), w.at(uu, zt + rise + .02, 0)],
           .06, 5, "#6a5f50")                            # ridge to the wall
    for s in (1, -1):                                    # posts under the eave corners
        m.block("stone", w, uu + s * (pw / 2 - .10) - .08, gv - .02, .16,
                zf - .16 - gv + .02, out - .34, out - .18, "#c4b79b")
    # side door under the canopy
    m.panel("plaster", w, uu - .5, gv + PL_T, 1.0, 1.85, .03, WOOD_D)
    m.panel("wood", w, uu - .42, gv + PL_T + .06, .84, 1.73, .045, WOOD)
    m.panel("wood", w, uu - .3, gv + PL_T + .85, .6, .75, .05, WOOD_D)


def _portal(m, w, L, gv, lod, ref):
    """West gable: recessed round-arch portal with doors, plaque, icon lunette."""
    cu = L / 2
    r = 1.05                                       # arch radius
    vD = gv + PL_T + DOOR_H                        # door head  (3.00)
    vS = gv + 3.45                                 # springing of the arch
    # recess: dark rect + semicircular head (shallow shadow panel)
    m.panel("plaster", w, cu - r, gv + PL_T, 2 * r, vS - gv - PL_T, .03, RECESS)
    _disc(m, "plaster", w, cu, vS, r, .03, RECESS, segs=14, a0=0, a1=math.pi)
    # icon lunette in the head
    _disc(m, "flat", w, cu, vS + .05, r - .13, .05, ICON, segs=14, a0=0, a1=math.pi)
    m.panel("flat", w, cu - .17, vS - .42, .34, .62, .06, "#b8b0a0")    # robe hint
    m.panel("flat", w, cu - .32, vS - .02, .64, .16, .06, "#8a3a30")    # shoulders
    _disc(m, "flat", w, cu, vS + .52, .19, .07, GOLD, segs=10)          # halo
    # arch band (proud, light stone): semicircle + jambs down to the door head
    for k in range(11):
        a0 = math.pi * k / 11 + .015
        a1 = math.pi * (k + 1) / 11 - .015
        pts = [w.at(cu + r * math.cos(a0), vS + r * math.sin(a0), .04),
               w.at(cu + (r + .18) * math.cos(a0), vS + (r + .18) * math.sin(a0), .04),
               w.at(cu + (r + .18) * math.cos(a1), vS + (r + .18) * math.sin(a1), .04),
               w.at(cu + r * math.cos(a1), vS + r * math.sin(a1), .04)]
        m.quad("stone", *pts, color=SURROUND)
    for s in (1, -1):
        m.block("stone", w, cu + s * r - (.18 if s > 0 else 0), vD, .18,
                vS - vD, .04, .1, SURROUND)
    # plaque with the church name, between door head and lunette
    m.block("wood", w, cu - .8, vD + .03, 1.6, .36, .05, .08, "#5a3428")
    if lod == 0:
        _text(m, w, cu, vD + .22, .13, "СВЕТИ НИКОЛАЙ", "#d8c9a0")
        _text(m, w, cu, vD + .07, .1, "ЧУДОТВОРЕЦ", "#d8c9a0")
    # wood double door
    dv0 = gv + PL_T
    m.panel("wood", w, cu - DOOR_W / 2, dv0, DOOR_W, DOOR_H, .05, WOOD)
    m.block("wood", w, cu - DOOR_W / 2 - .09, dv0, .09, DOOR_H + .09, .03, .08, WOOD_D)
    m.block("wood", w, cu + DOOR_W / 2, dv0, .09, DOOR_H + .09, .03, .08, WOOD_D)
    m.block("wood", w, cu - DOOR_W / 2 - .09, dv0 + DOOR_H, DOOR_W + .18, .09, .03, .08, WOOD_D)
    m.block("wood", w, cu - .03, dv0, .06, DOOR_H, .055, .07, WOOD_D)
    if lod == 0:
        for s in (1, -1):                          # door panel relief
            for vv in (.35, 1.05, 1.75):
                m.block("wood", w, cu + s * .12 - (.55 if s < 0 else 0), dv0 + vv,
                        .55, .5, .055, .065, WOOD_D)
    # steps
    m.block("concrete", w, cu - 1.3, gv - .02, 2.6, PL_T + .02, .3, 1.1, PLINTH)
    m.block("concrete", w, cu - 1.5, gv - .02, 3.0, .3, 1.1, 1.7, "#a9a396")
    # black bracket lantern, left of the arch, high on the gable
    lu, lv = cu - 1.55, gv + 4.6
    m.block("metal_dark", w, lu - .03, lv, .06, .3, .02, .3, DARK)          # bracket arm
    m.tube("metal_dark", [w.at(lu, lv + .3, .3), w.at(lu, lv + .05, .3)], .02, 4, DARK)
    m.block("glass", w, lu - .11, lv - .62, .22, .34, .2, .42, GLASS)       # lantern glass
    m.block("metal_dark", w, lu - .13, lv - .66, .26, .06, .18, .44, DARK)  # bottom
    m.block("metal_dark", w, lu - .13, lv - .28, .26, .06, .18, .44, DARK)  # top ring
    m.tube("metal_dark", [w.at(lu, lv - .22, .31), w.at(lu, lv + .02, .31)], .05, 4, DARK)