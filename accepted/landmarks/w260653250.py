"""Св. Петка Самарджийска (Church of St Petka of the Saddlers), centre of Sofia.

A small 14th-century single-nave Orthodox church: fieldstone masonry (river
cobbles in mortar, patched with cement and brick), a steep gabled roof of
weathered red clay tiles over the nave, a semicircular apse to the east with a
lower tile cone, standing on a raised concrete terrace (~1.9 m) with staircases
and metal railings down to the boulevards. The west gable carries the entrance:
a dark bronze door, a marble name plate and an arched icon niche with a brick
surround; a light stone cross stands on the ridge over the gable.

Params: wall_color, roof_color, accent."""
import math
import numpy as np
import shapely
from ks import Wall, Opening, ground, rng

# ------------------------------------------------------------------ constants
ZP = 1.9                    # terrace top above ground floor level (m)
TERR = 2.0                  # terrace extends this far beyond the church walls
EAVE_PITCH = 40.0           # gable roof pitch, degrees
OVER_EAVE = 0.4             # eave overhang beyond the walls
OVER_GABLE = 0.22           # roof overhang past the gable walls
ST = "#b3a68e"              # masonry base tint (multiplies the stone texture)
PLASTER_F = "#b1a795"       # cement repair patches
BRICK = "#a4593f"
TILE = "#7e4a38"            # weathered red clay tiles
TILE_D = "#5c342a"          # ridge / barge shade
EAVE_SH = "#40261e"         # shadow line under the eaves
CONC = "#aaa496"            # terrace concrete
DOOR = "#46392c"            # dark bronze door
STONE_L = "#d8d4c8"         # light stone: cross, plates
GLASS = "#5d6d78"
RAIL = "#4c4f52"
STONES = ["#9a958c", "#b5a184", "#a58f74", "#b8b1a1", "#7d766c", "#bfae90", "#8f887c", "#9a958c", "#b5a184"]

LINES = ("ХРАМ «СВЕТА ПЕТКА", "САМАРДЖИЙСКА»")

# ------------------------------------------------------- block Cyrillic letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(2, 0, 3, 7), [(0, 7), (1.1, 7), (2.3, 4.7), (2.3, 3.5)], [(0, 0), (1.1, 0), (2.3, 2.3), (2.3, 3.5)],
          [(4, 7), (5, 7), (3.8, 4.7), (3.8, 3.5)], [(4, 0), (5, 0), (3.8, 2.3), (3.8, 3.5)]],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)],
          [(1.6, 7.6), (2.6, 8.4), (3.4, 8.4), (4.4, 7.6), (4.4, 8.4), (3.4, 9.2), (2.6, 9.2), (1.6, 8.4)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)], [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Х": [[(0, 7), (1.3, 7), (5, 0), (3.7, 0)], [(3.7, 7), (5, 7), (1.2, 0), (0, 0)]],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ъ": [(0, 0, .9, 7), (0, 6.1, 3.1, 7), (2.2, 5.9, 5, 6.7), (4.1, 3.4, 5, 6.3), (2.2, 3.4, 5, 4.2)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "«": [[(0, 3.4), (1.5, 2.2), (2.3, 3.0), (0.8, 4.2)], [(0, 5.6), (1.5, 4.4), (2.3, 5.2), (0.8, 6.4)]],
    "»": [[(2.3, 3.4), (0.8, 2.2), (0, 3.0), (1.5, 4.2)], [(2.3, 5.6), (0.8, 4.4), (0, 5.2), (1.5, 6.4)]],
    ".": [(0, 0, 1.2, 1.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Block Cyrillic letters flat on a wall; u, v = lower-left, n = offset out."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def _circle_fit(pts):
    P = np.asarray(pts, float)
    Ax = np.column_stack([2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))])
    b = (P ** 2).sum(1)
    (cx, cy, c), *_ = np.linalg.lstsq(Ax, b, rcond=None)
    r = math.sqrt(c + cx * cx + cy * cy)
    return cx, cy, r


def _stair(m, w, uc, wd, lod, zp, z0, n0=2.0):
    """Staircase from the terrace edge (wall face at n=0, terrace ends at n=n0) down to ground."""
    p = w.at(uc, 0, n0 + .5)
    drop = zp - ground(p[0], p[1])
    if drop < .25:
        return
    K = max(2, math.ceil(drop / .165))
    tread = .30
    for k in range(K):                                   # k=0: top step at the terrace edge
        top = zp - k * drop / K
        m.block("concrete", w, uc - wd / 2 - .1, top - z0 - 2.5, wd + .2, 2.5 + drop / K,
                n0 + k * tread, n0 + (k + 1) * tread, CONC)
    if lod:
        return
    for s in (-1, 1):                                    # railings: sloped rail + posts
        un = uc + s * (wd / 2 + .06)
        top = w.at(un, zp + .95 - z0, n0 + .12)
        mid = w.at(un, zp + .95 - drop / 2 - z0, n0 + K * tread / 2)
        bot = w.at(un, max(ground(*w.at(un, 0, n0 + K * tread)[:2]) + .95, z0 + .3), n0 + K * tread)
        m.tube("metal_dark", [top, mid, bot], .028, 6, RAIL)
        for k in range(0, K + 1, 2):
            zz = zp - k * drop / K
            g = ground(*w.at(un, 0, n0 + k * tread)[:2])
            m.tube("metal_dark", [w.at(un, zz - z0, n0 + k * tread), w.at(un, max(zz, g) - z0 + .95, n0 + k * tread)], .022, 5, RAIL)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    zp = zg + ZP                                          # terrace top = church floor
    wc = P.get("wall_color") or ST
    tc = P.get("roof_color") or TILE
    R = np.asarray(ring)

    # nave frame: long axis west->east, perpendicular to the north
    p_ws = np.asarray(ring[11])                          # (2754.37, 2258.06) SW corner
    p_se = np.asarray(ring[12])                          # (2764.42, 2259.67) SE corner
    axis = (p_se - p_ws) / np.linalg.norm(p_se - p_ws)
    perp = np.array([-axis[1], axis[0]])                 # points north-ish
    if perp @ (np.asarray(ring[10]) - p_ws) < 0:
        perp = -perp
    t_ridge_e = float((np.asarray([(ring[0][0] + ring[8][0]) / 2, (ring[0][1] + ring[8][1]) / 2]) - p_ws) @ axis)
    half_v = float(abs((np.asarray(ring[10]) - p_ws) @ perp - (np.asarray(ring[11]) - p_ws) @ perp)) / 2
    rise = (half_v + OVER_EAVE) * math.tan(math.radians(EAVE_PITCH))
    z_ridge = z1 + rise

    if lod == 2:
        m.prism("flat", ring, z0, z_ridge, color=wc, top_mat="flat", top_color=tc)
        return

    # ------------------------------------------------------------ the terrace
    terr = shapely.Polygon(ring).buffer(TERR, join_style=2, quad_segs=2)
    m.prism("concrete", list(terr.exterior.coords)[:-1], z0, zp, color=CONC)
    terr2 = shapely.Polygon(ring).buffer(TERR + .07, join_style=2, quad_segs=2)
    m.prism("concrete", list(terr2.exterior.coords)[:-1], zp - .18, zp + .02, color="#989285")   # coping edge
    if lod == 0:
        ext = terr.exterior
        peri = ext.length
        for k in range(20):                              # drip streaks under the coping
            t0 = r.random()
            q1 = ext.interpolate(t0, normalized=True)
            nx, ny = q1.x - terr.centroid.x, q1.y - terr.centroid.y
            ln = math.hypot(nx, ny) or 1
            x1, y1 = q1.x + nx / ln * .05, q1.y + ny / ln * .05
            wd = .10 + r.random() * .22
            x2, y2 = x1 - ny / ln * wd, y1 + nx / ln * wd
            zt = zp - .20 - r.random() * .8
            m.quad("concrete", (x1, y1, ground(x1, y1) + .05), (x2, y2, ground(x2, y2) + .05),
                   (x2, y2, zt), (x1, y1, zt), color="#8a8477")
        for k in range(90):                              # weathering stains on the terrace wall
            t0 = r.random()
            q1 = ext.interpolate(t0, normalized=True)
            q2 = ext.interpolate(min(t0 + .5 / peri, 1.0), normalized=True)
            nx, ny = q1.x - terr.centroid.x, q1.y - terr.centroid.y
            ln = math.hypot(nx, ny) or 1
            x1, y1 = q1.x + nx / ln * .04, q1.y + ny / ln * .04
            x2, y2 = q2.x + nx / ln * .04, q2.y + ny / ln * .04
            zt = zp - .06 - r.random() * 1.2
            m.quad("concrete", (x1, y1, ground(x1, y1) + .05), (x2, y2, ground(x2, y2) + .05),
                   (x2, y2, zt), (x1, y1, zt), color="#8e887b")

    # ------------------------------------------------------------- wall bands
    apse_i = list(range(0, 9))                           # ring indices of the apse arc
    eave_a = {i: (z1 if i not in apse_i else z1 - .25) for i in range(len(ring))}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], zp, eave_a[i])
        if w.L < .3:
            continue
        ops = []
        if i == 10:                                      # west gable: door + icon niche
            ops.append(Opening(4.25 - .55, 0, 1.10, 2.30, .16))
            ops.append(Opening(4.25 - .48, 2.98, .96, 1.04, .14))
        m.wall("stone" if lod == 0 else "flat", w, ops, wc)
        if lod == 0:
            skip = []
            if i == 10:                                  # keep door / plate / niche clear
                skip = [(3.58, -.2, 1.34, 2.72), (3.45, 2.38, 1.60, 0.60), (3.58, 2.92, 1.34, 1.95)]

            def hits(su, sv, sw, sh):
                return any(su < x0 + w_ + .06 and su + sw > x0 - .06 and
                           sv < y0 + h_ + .06 and sv + sh > y0 - .06 for x0, y0, w_, h_ in skip)

            for gi in range(int(w.L / .30) + 1):         # running-bond grid, varied cells
                cw = .26 + r.random() * .18
                for gj in range(int(w.H / .26) + 1):
                    if r.random() < .10:
                        continue
                    ch = .22 + r.random() * .10
                    su = gi * .30 + (cw - .26) * .5 + (cw / 2 if gj % 2 else 0) + r.random() * .06 - .03
                    sv = gj * .26 + (ch - .22) * .5 + r.random() * .06 - .03
                    sw = min(cw * (.80 + r.random() * .20), max(.12, w.L - su - .06))
                    sh = min(ch * (.80 + r.random() * .20), max(.12, w.H - sv - .06))
                    if su < .04 or sv < .04 or su + sw > w.L - .04 or sv + sh > w.H - .04 or hits(su, sv, sw, sh):
                        continue
                    cu, cv = su + sw / 2, sv + sh / 2
                    if r.random() < .18:                 # diamonds: cobbles set on end
                        m.quad("stone", w.at(cu, sv, .048), w.at(su + sw, cv, .048), w.at(cu, sv + sh, .048),
                               w.at(su, cv, .048), color=r.choice(STONES))
                    else:
                        m.quad("stone", w.at(su, sv, .048), w.at(su + sw, sv, .048), w.at(su + sw, sv + sh, .048),
                               w.at(su, sv + sh, .048), color=r.choice(STONES))
            for k in range(int(w.L * w.H * 4.0)):        # grout: small cobbles fill the gaps
                sw = .10 + r.random() * .12
                sh = .08 + r.random() * .10
                su = r.random() * max(0, w.L - sw - .2) + .1
                sv = r.random() * max(0, w.H - sh - .18) + .08
                if hits(su, sv, sw, sh):
                    continue
                m.quad("stone", w.at(su, sv, .034), w.at(su + sw, sv, .034), w.at(su + sw, sv + sh, .034),
                       w.at(su, sv + sh, .034), color=r.choice(STONES))
            for k in range(max(2, int(w.L / 2))):        # big cement repair patches
                pw = min(1.4 + r.random() * 1.8, max(.5, w.L - .25))
                ph = min(1.0 + r.random() * 1.2, max(.5, w.H - .25))
                pu = r.random() * max(0, w.L - pw)
                pv = r.random() * max(0, w.H - ph)
                if hits(pu, pv, pw, ph):
                    continue
                m.quad("plaster", w.at(pu, pv, .022), w.at(pu + pw, pv, .022), w.at(pu + pw, pv + ph, .022),
                       w.at(pu, pv + ph, .022), color=r.choice([PLASTER_F, "#aba294", "#b8ad9c"]))
            if i in (9, 11):                             # stepped brick cornice under the eaves
                m.block("brick", w, 0, w.H - .30, w.L, .17, 0, .07, "#96543f")
                m.block("brick", w, 0, w.H - .13, w.L, .13, 0, .11, "#96543f")

    # ------------------------------------------------------- west gable wall
    w_w = Wall(ring[10], ring[11], zp, z1)               # entrance wall (u from north end)
    wNW, wSW = np.asarray(ring[10]), np.asarray(ring[11])
    apex = (wNW + wSW) / 2 + axis * 0.0
    z_apex = z1 + half_v * math.tan(math.radians(EAVE_PITCH))
    m.tri("stone", [(*wNW, z1), (*wSW, z1), (*apex, z_apex)], None, wc)   # gable triangle
    if lod == 0:
        for gi in range(int(8.5 / .34)):                 # fieldstones on the gable triangle
            for gj in range(int(3.6 / .27)):
                if r.random() < .16:
                    continue
                u = gi * .34 + r.random() * .05
                t = u / 8.5
                vt = (1 - abs(2 * t - 1)) * (z_apex - z1)
                vv = w_w.H + gj * .27 + r.random() * .05
                su = min(.34 * (.72 + r.random() * .34), max(.12, 8.4 - u))
                sh = min(.27 * (.72 + r.random() * .34), max(.12, w_w.H + vt - .12 - vv))
                if sh <= .08 or u + su > 8.3:
                    continue
                if 3.4 < u + su and u < 5.1 and vv < 4.85:   # keep the niche arch clear
                    continue
            cu, cv = u + su / 2, vv + sh / 2
            if r.random() < .4:                          # diamonds: cobbles set on end
                m.quad("stone", w_w.at(cu, vv, .045), w_w.at(u + su, cv, .045), w_w.at(cu, vv + sh, .045),
                       w_w.at(u, cv, .045), color=r.choice(STONES))
            else:
                m.quad("stone", w_w.at(u, vv, .045), w_w.at(u + su, vv, .045), w_w.at(u + su, vv + sh, .045),
                       w_w.at(u, vv + sh, .045), color=r.choice(STONES))
        for pu, pv, pw, ph in ((.5, .25, 3.0, 3.1), (5.15, .2, 3.0, 2.8), (1.7, 3.45, 1.8, .6), (5.0, 3.15, 2.0, .9),
                               (2.6, .4, 2.6, 2.2), (3.9, 1.2, 1.6, 1.8)):
            m.quad("plaster", w_w.at(pu, pv, .022), w_w.at(pu + pw, pv, .022), w_w.at(pu + pw, pv + ph, .022),
                   w_w.at(pu, pv + ph, .022), color=r.choice([PLASTER_F, "#aba294"]))

    # door, name plate, icon niche on the west gable
    m.panel("door", w_w, 4.25 - .52, .02, 1.04, 2.26, -.13, DOOR)
    m.block("stone", w_w, 4.25 - .72, 2.30, 1.44, .16, 0, .10, "#c9c3b4")        # door lintel
    m.block("stone", w_w, 4.25 - .72, 2.44, 1.44, .46, .02, .08, "#3a3733")      # name plate
    if lod == 0:
        h1 = .095
        sign_text(m, w_w, 4.25 - sign_width(LINES[0], h1) / 2, 2.68, h1, LINES[0], "#e8e4d8", n=.095)
        sign_text(m, w_w, 4.25 - sign_width(LINES[1], h1) / 2, 2.52, h1, LINES[1], "#e8e4d8", n=.095)
    # icon niche: recess, icon behind glass, arched brick surround
    m.panel("flat", w_w, 4.25 - .46, 3.00, .92, 1.00, -.12, "#2e2b26")
    m.panel("plastic", w_w, 4.25 - .32, 3.10, .64, .78, -.10, "#b9b2a2")         # the icon
    if lod == 0:
        for k in range(8):                              # dark arched head over the niche
            a0 = math.pi * k / 8
            a1 = math.pi * (k + 1) / 8
            m.tri("flat", [w_w.at(4.25, 4.02, .015), w_w.at(4.25 + .46 * math.cos(a0), 4.02 + .46 * math.sin(a0), .015),
                           w_w.at(4.25 + .46 * math.cos(a1), 4.02 + .46 * math.sin(a1), .015)], None, "#2e2b26")
        for k in range(8):                              # brick arch ring
            a0 = math.pi * k / 8 + .04
            a1 = math.pi * (k + 1) / 8 - .04
            r0, r1 = .48, .70
            p0 = (4.25 + r0 * math.cos(a0), 4.02 + r0 * math.sin(a0))
            p1 = (4.25 + r0 * math.cos(a1), 4.02 + r0 * math.sin(a1))
            p2 = (4.25 + r1 * math.cos(a1), 4.02 + r1 * math.sin(a1))
            p3 = (4.25 + r1 * math.cos(a0), 4.02 + r1 * math.sin(a0))
            m.quad("brick", w_w.at(*p0, .05), w_w.at(*p1, .05), w_w.at(*p2, .05), w_w.at(*p3, .05),
                   color=r.choice([BRICK, "#96543f", "#b06a4a"]))
        for s in (-1, 1):
            m.block("brick", w_w, 4.25 + s * .59 - .11, 2.96, .22, 1.06, .02, .07, BRICK)

    # ------------------------------------------------------------ nave roof
    t0 = -OVER_GABLE
    mS = (wNW + wSW) / 2                                # west wall top midpoint
    R0 = np.array([mS[0], mS[1]]) - axis * OVER_GABLE
    RE = np.array([mS[0], mS[1]]) + axis * (t_ridge_e + OVER_GABLE * .3)
    zR = z_ridge
    s0 = wSW - perp * OVER_EAVE
    s1 = RE - perp * (half_v + OVER_EAVE)
    n0 = wNW + perp * OVER_EAVE
    n1 = RE + perp * (half_v + OVER_EAVE)
    m.quad("roof_tile", (*s0, z1), (*s1, z1), (*RE, zR), (*R0, zR), color=tc)     # south slope
    m.quad("roof_tile", (*n0, z1), (*R0, zR), (*RE, zR), (*n1, z1), color=tc)     # north slope
    # eave fascias (shadow line under the tile edge)
    for a, bb in ((s0, s1), (n0, n1)):
        m.quad("brick", (*a, z1), (*bb, z1), (*bb, z1 - .13), (*a, z1 - .13), color=EAVE_SH)
    # gable barge boards: vertical fins along the two rakes + west eave
    for a, bb in ((s0, R0), (n0, R0)):
        m.quad("brick", (*a, z1 - .02), (*bb, zR - .02), (*bb, zR - .15), (*a, z1 - .15), color=TILE_D)
    m.quad("brick", (*s0, z1 - .02), (*n0, z1 - .02), (*n0, z1 - .15), (*s0, z1 - .15), color=TILE_D)
    # ridge cap
    m.quad("roof_tile", (*R0, zR + .10), (*RE, zR + .10), (*RE, zR - .02), (*R0, zR - .02), color=TILE_D)
    # east closure above the apse (stone triangle at the roof end)
    m.tri("stone", [(*s1, z1 - .25), (*n1, z1 - .25), (*RE, zR)], None, wc)

    # stone cross on the ridge over the west gable (slab plane facing west)
    cb = R0 + axis * .12
    m.quad("stone", (cb[0] - .14, cb[1], zR), (cb[0] + .14, cb[1], zR), (cb[0] + .14, cb[1], zR + .2),
           (cb[0] - .14, cb[1], zR + .2), color=STONE_L)
    m.wall("stone", Wall(cb - perp * .08, cb + perp * .08, zR + .18, zR + 1.12), color=STONE_L)
    m.wall("stone", Wall(cb - perp * .30 + axis * .02, cb + perp * .30 + axis * .02, zR + .68, zR + .82), color=STONE_L)
    m.wall("stone", Wall(cb - perp * .17 + axis * .04, cb + perp * .17 + axis * .04, zR + .94, zR + 1.04), color=STONE_L)

    # --------------------------------------------------------------- the apse
    arc = [ring[i] for i in range(1, 9)] + [ring[0]]
    cx, cy, rad = _circle_fit(arc)
    z_ae, z_aa = z1 - .25, z1 + .70
    if lod == 0:
        m.revolve("roof_tile", [(rad + .35, 0), (.02, z_aa - z_ae)], (cx, cy, z_ae), 14, tc)
    else:
        m.revolve("flat", [(rad + .35, 0), (.02, z_aa - z_ae)], (cx, cy, z_ae), 8, tc)
    if lod == 0:                                        # tile steps on the cone
        for k in range(3):
            f = (k + 1) / 4
            rr = (rad + .35) * (1 - f) + .02
            zz = z_ae + (z_aa - z_ae) * f
            m.revolve("roof_tile", [(rr + .06, zz - z_ae), (rr - .10, zz + .10 - z_ae)], (cx, cy, z_ae), 14, TILE_D)

    # ------------------------------------------------------------- staircases
    w_w2 = Wall(ring[10], ring[11], z0, z1)
    _stair(m, w_w2, 7.05, 1.9, lod, zp, z0)             # beside the door, toward the south end
    if lod == 0:                                        # fieldstone pillar ruin by the stair foot
        pfoot = w_w2.at(5.4, 0, 5.0)
        gz = ground(pfoot[0], pfoot[1])
        v0 = gz - z0 - .05
        m.block("stone", w_w2, 4.85, v0, 1.1, 2.15, 4.45, 5.55, "#b0a894")
        for k in range(18):                             # cobbles on its two visible faces
            su, sv = 4.88 + r.random() * .95, v0 + .06 + r.random() * 1.9
            sw, sh = .22 + r.random() * .28, .18 + r.random() * .22
            m.quad("stone", w_w2.at(su, sv, 5.57), w_w2.at(su + sw, sv, 5.57), w_w2.at(su + sw, sv + sh, 5.57),
                   w_w2.at(su, sv + sh, 5.57), color=r.choice(STONES))
            sn = 4.5 + r.random() * .9
            m.quad("stone", w_w2.at(4.83, sv, sn), w_w2.at(4.83, sv + sw, sn), w_w2.at(4.83, sv + sw, sn + sh),
                   w_w2.at(4.83, sv, sn + sh), color=r.choice(STONES))
        m.block("plastic", w_w2, 7.95, zp - z0 - 1.15, .5, .36, 2.0, 2.05, "#7a6742")  # plaque on terrace wall

    # a small recessed niche high on each long wall (as on the real church)
    if lod == 0:
        for i, uu in ((9, 3.0), (9, 7.2), (11, 6.8)):
            w = Wall(ring[i], ring[(i + 1) % len(ring)], zp, z1)
            m.panel("flat", w, uu - .18, 2.9, .36, .5, .03, "#8f887c")
            m.block("stone", w, uu - .26, 3.42, .52, .10, 0, .08, STONE_L)