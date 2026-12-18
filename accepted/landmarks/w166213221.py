"""Софийска градска художествена галерия (Sofia City Art Gallery, Ген. Гурко 1).

The 1930s gallery palace: a long, low two-storey slab (43 x 23 m, eaves 7.5 m,
flat roof) painted warm terracotta red with cream trim. Ground floor: red bays
between cream pilasters; on the garden side (NE, edge 7) big exhibition murals
and three dark side doors. Upper floor: a cream band of tall white-framed
windows under a red frieze and cornice. The NW end (edge 0) carries the stone
portal: rusticated stone wings, a proud cream-stone entrance frame with three
glass doors, the name "СОФИЙСКА ГРАДСКА ХУДОЖЕСТВЕНА ГАЛЕРИЯ" in bronze letters,
steps and a ramp. A glazed monitor rises over the exhibition hall (photo _4).

Params: wall_color (red), wall_color2 (cream trim), accent (bronze letters),
roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng
from arch.utility import _ccw, walls as ring_walls
from parts.windows import window

RED = "#a84b39"          # terracotta red render, sun-faded
RED2 = "#93402f"         # darker red for murals base / shadowed bays
CREAM = "#d9d2c0"        # cream trim, window band
TRIMW = "#e9e3d3"        # near-white frames and cornice
STONE = "#ccc6b4"        # rusticated stone wings and portal
STONE_D = "#a89f8a"      # groove lines in the stone
PLINTH = "#8d887c"       # grey stone plinth
DARK = "#2c2925"
DOORGL = "#3c464d"       # dark blue-grey door glass
GOLD = "#8a6a32"         # bronze letters and monogram
CREAM_C = "#d9d2c0"      # (default for the wall_color2 override)
METAL = "#53565a"
MONGL = "#7e93a0"        # monitor glass, clean sky grey-blue
PLASTER = "#cfc9b8"

# level marks above zg (metres)
PL_T, GF_T = 0.28, 4.30          # plinth top, ground-floor top
BAND0, BAND1 = 4.62, 6.92        # cream window band
FRZ0, FRZ1 = 6.92, 7.14          # red frieze
CORN0 = 7.14                     # deep cornice to z1 (7.5), photo _4

GLYPH = {  # stroke capitals, unit box h=1, widths <= ~0.7
    "А": [(.02, 0, .32, .98), (.32, .98, .62, 0), (.13, .36, .5, .36)],
    "В": [(.02, 0, .02, 1), (.02, 1, .58, 1), (.58, 1, .58, .52), (.02, .52, .58, .52),
          (.58, .52, .58, 0), (.02, 0, .58, 0)],
    "Г": [(.02, 0, .02, 1), (.02, 1, .62, 1)],
    "Д": [(.1, 0, .1, .85), (.1, .85, .62, .85), (.62, .85, .62, 0), (.04, 0, .68, 0),
          (.1, 0, .04, -.16), (.62, 0, .68, -.16)],
    "Е": [(.02, 0, .02, 1), (.02, 1, .58, 1), (.02, .5, .5, .5), (.02, 0, .58, 0)],
    "Ж": [(.02, 0, .02, 1), (.35, 0, .35, 1), (.68, 0, .68, 1), (.02, .5, .68, .5)],
    "И": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, 1, .62, 0)],
    "Й": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, 1, .62, 0),
          (.2, 1.1, .32, 1.2), (.32, 1.2, .44, 1.1)],
    "К": [(.02, 0, .02, 1), (.6, 1, .06, .46), (.06, .54, .62, 0)],
    "Л": [(.06, 0, .2, 1), (.2, 1, .62, 1), (.62, 0, .62, 1)],
    "Н": [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, .46, .62, .46)],
    "О": [(.02, 0, .02, 1), (.02, 1, .62, 1), (.62, 1, .62, 0), (.02, 0, .62, 0)],
    "Р": [(.02, 0, .02, 1), (.02, 1, .55, 1), (.55, 1, .55, .48), (.02, .48, .55, .48)],
    "С": [(.6, 1, .06, 1), (.06, 1, .06, 0), (.06, 0, .6, 0)],
    "Т": [(.02, 1, .66, 1), (.34, 0, .34, 1)],
    "У": [(.02, 1, .34, .3), (.66, 1, .34, .3), (.34, .4, .34, -.14)],
    "Ф": [(.34, -.12, .34, 1.12), (.08, .16, .08, .86), (.08, .86, .6, .86),
          (.6, .86, .6, .16), (.08, .16, .6, .16)],
    "Х": [(.02, 1, .62, 0), (.62, 1, .02, 0)],
    "Я": [(.62, 0, .62, 1), (.12, 1, .62, 1), (.12, 1, .12, .48), (.12, .48, .62, .48),
          (.34, .48, .1, 0)],
}


def _seg(m, x0, y0, x1, y1, t, at, color):
    """One stroke box: (x0,y0)-(x1,y1) in wall-local metres; at(u,v,n) -> 3D."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [at(*a, .14) for a in (A, B, C, D)] + [at(*a, .10) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n=.14):
    """Stroke-capital text on a wall, baseline v, centred on u. Returns width."""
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


def build(b, m, lod, r, P):
    RED = P.get("wall_color", "#a84b39")
    CREAM = P.get("wall_color2", CREAM_C)
    GOLD = P.get("accent", "#8a6a32")
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    ring = _ccw(b.ring)
    ws = ring_walls(ring, [], z0, z1)
    cen = np.mean(ring, axis=0)

    # ------------------------------------------------------------ lod 2: colour stack
    if lod >= 2:
        m.prism("flat", ring, z0, zg + GF_T, color=RED)
        m.prism("flat", ring, zg + GF_T, zg + BAND1, color=CREAM)
        m.prism("flat", ring, zg + BAND1, z1, color=RED)
        d = np.asarray(ws[7][1].q) - np.asarray(ws[7][1].p)          # monitor axis along e7
        d /= np.linalg.norm(d)
        c = cen + d * 0.0
        a = np.array([c[0] + d[0] * 12, c[1] + d[1] * 12])
        bpt = np.array([c[0] - d[0] * 12, c[1] - d[1] * 12])
        nrm = np.array([-d[1], d[0]]) * 5.5
        rr = [tuple(a + nrm), tuple(a - nrm), tuple(bpt - nrm), tuple(bpt + nrm)]
        if sum((rr[i][0] * rr[(i + 1) % 4][1] - rr[(i + 1) % 4][0] * rr[i][1] for i in range(4))) < 0:
            rr = rr[::-1]
        m.prism("flat", rr, z1, z1 + 2.0, top_color="#8a9298", color=MONGL)
        return

    # ------------------------------------------------------------ walls
    e = {x["i"]: x for x in b["edges"]}
    portal_i = 0
    for i, (er, w) in enumerate(ws):
        if w.L < 1.2:
            continue
        L = w.L
        ops = []
        if i == portal_i:
            cu = 10.69
            pu0, pu1 = cu - 4.75, cu + 4.75
            PT = BAND0                                          # portal entablature top
            for s in (-2.9, 0.0, 2.9):                          # three door openings
                ops.append(Opening(cu + s - .925, gv + .5, 1.85, 2.55, .30))
            for s in (-2.9, 0.0, 2.9):                          # three windows above
                ops.append(Opening(cu + s - .575, gv + 5.2, 1.15, 1.6, .18))
            m.wall("plaster", w, ops, color=RED)
            m.panel("plaster", w, 0, gv, L, PL_T, .04, PLINTH)  # plinth strip
            # ---- stone wings with rustication grooves
            for u0, u1 in ((0.0, pu0 - .2), (pu1 + .2, L)):
                if u1 - u0 < 1.0:
                    continue
                m.panel("plaster", w, u0, gv + PL_T, u1 - u0, PT - .15 - PL_T, .05, STONE)
                if lod == 0:
                    v = PL_T + .62
                    while v < PT - .6:
                        m.panel("plaster", w, u0 + .05, gv + v, u1 - u0 - .1, .03, .04, STONE_D)
                        v += .62
            # ---- exhibition banners hung on the red wall beside the portal
            if lod == 0:
                for s in (-1, 1):
                    bu = cu + s * 5.55
                    m.panel("flat", w, bu - .68, gv + .95, 1.36, 3.4, .07, "#23262c")
                    cols = ("#b3542e", "#c9a13a", "#7a8f9c", "#8a4a68", "#4d7a52")
                    for row in range(4):
                        for k in range(5):
                            _disc(m, "flat", w, bu - .52 + k * .26 + (row % 2) * .08,
                                  gv + 1.35 + row * .27, .085, .09,
                                  cols[(row + k + (1 if s > 0 else 0)) % 5], segs=8)
                    m.panel("flat", w, bu - .68, gv + 4.02, 1.36, .3, .09, "#c9c5bb")
            # ---- portal frame: cream stone, four slim pilasters + entablature
            pf = 0.12                                           # proud of the wall
            m.panel("plaster", w, pu0, gv + 3.02, pu1 - pu0, 1.10, .05, CREAM)
            for pu in (pu0, pu1 - .62, cu - 1.45 - .31, cu + 1.45 - .31):
                m.block("plaster", w, pu, gv + PL_T, .62, 4.12 - PL_T, .05, pf, TRIMW)
            m.block("plaster", w, pu0, gv + 4.12, pu1 - pu0, .5, .05, pf, CREAM)    # frieze
            m.block("plaster", w, pu0 - .3, gv + PT, pu1 - pu0 + .6, .25, .05, pf + .14, TRIMW)
            if lod == 0:
                # ---- name in bronze letters, four lines, centre panel
                nl = ("СОФИЙСКА", "ГРАДСКА", "ХУДОЖЕСТВЕНА", "ГАЛЕРИЯ")
                vh = gv + 3.92
                for line in nl:
                    _text(m, w, cu, vh, .21, line, GOLD)
                    vh -= .27
                for s in (-1, 1):                               # small СГХГ monograms
                    _text(m, w, cu + s * 2.9, gv + 3.4, .19, "СГХГ", GOLD)
            # ---- doors: dark frames with glass leaves, kick plates
            for s in (-2.9, 0.0, 2.9):
                du = cu + s
                # cream filler strips between pilasters and doors (no red showing)
                gaps = ((pu0 + .62, du - .925), (du + .925, cu - 1.76)) if s < 0 else \
                       ((cu + 1.76, du - .925), (du + .925, pu1 - .62)) if s > 0 else \
                       ((cu - 1.14, du - .925), (du + .925, cu + 1.14))
                for a, bb in gaps:
                    if bb - a > .02:
                        m.panel("plaster", w, a, gv + .5, bb - a, 2.52, .045, CREAM)
                # frame: stiles, centre mullion, kick, head, transom
                m.block("metal_dark", w, du - .925, gv + .5, .15, 2.55, .0, .03, DARK)
                m.block("metal_dark", w, du + .775, gv + .5, .15, 2.55, .0, .03, DARK)
                m.block("metal_dark", w, du - .05, gv + .5, .1, 2.55, .0, .03, DARK)
                m.block("metal_dark", w, du - .925, gv + .5, 1.85, .55, .0, .03, DARK)
                m.block("metal_dark", w, du - .925, gv + 2.85, 1.85, .2, .0, .03, DARK)
                m.block("metal_dark", w, du - .775, gv + 2.32, 1.55, .1, .0, .03, DARK)
                # glass: upper light + lower light of each leaf
                for gu in (du - .775, du + .05):
                    m.panel("glass", w, gu, gv + 1.05, .725, 1.27, .012, DOORGL)
                    m.panel("glass", w, gu, gv + 2.42, .725, .43, .012, DOORGL)
            # ---- windows above the portal: white frame, red sill
            for s in (-2.9, 0.0, 2.9):
                uc = cu + s
                window(m, w, uc - .575, gv + 5.2, 1.15, 1.6, lod, "white", r, depth=.18)
                m.block("plaster", w, uc - .68, gv + 5.12, 1.36, .09, 0, .07, RED2)
            # ---- steps, platform
            m.block("concrete", w, cu - 5.25, 0, 10.5, gv + .5, 0, 2.0, PLINTH)
            for n0, n1, top in ((2.0, 2.7, .34), (2.7, 3.4, .18), (3.4, 4.1, .03)):
                m.block("concrete", w, cu - 4.4, 0, 8.8, gv + top, n0, n1, PLINTH)
            m.block("paving", w, cu - 5.25, gv + .47, 10.5, .04, 0, 2.0, "#b9b4a6")
            # ramp on the right of the steps, with rail
            ru0, ru1 = cu + 2.1, cu + 3.7
            p1, p2 = w.at(ru0, gv + .5, 2.0), w.at(ru1, gv + .5, 2.0)
            p3, p4 = w.at(ru1, gv, 4.2), w.at(ru0, gv, 4.2)
            m.tri("concrete", [p2, p1, p4, p2, p4, p3], color="#b3ada0")
            for u in (ru0, ru1):
                m.tri("concrete", [w.at(u, gv, 2.0), w.at(u, gv + .5, 2.0), w.at(u, gv, 4.2)], color="#a9a396")
            for t in (0.0, .25, .5, .75, 1.0):
                uu = ru1
                nn = 2.0 + 2.2 * t
                vv = gv + .5 - .5 * t
                m.tube("metal_dark", [w.at(uu, vv, nn), w.at(uu, vv + .95, nn)], .025, 5, DARK)
            m.tube("metal_dark", [w.at(ru1, gv + 1.45, 2.0), w.at(ru1, gv + .95, 4.2)], .03, 5, DARK)
            # roofline cornice on this wall too
            m.block("plaster", w, 0, gv + CORN0 - .07, L, .07, .02, .09, "#9a948a")  # shadow reveal
            m.block("plaster", w, 0, gv + CORN0, L, z1 - (zg + CORN0), .02, .26, TRIMW)
            m.block("plaster", w, 0, z1 - z0 - .12, L, .46, .02, .30, TRIMW)          # parapet rim
            continue

        # -------------------------------------------------- ordinary facade wall
        nb = max(1, round(L / 3.1)) if L > 6 else 0               # upper-floor bays
        sp = L / nb if nb else 0
        ww = 1.5 if nb else 0
        for k in range(nb):
            ops.append(Opening(w.L * (k + .5) / nb - ww / 2, gv + BAND0 + .28, ww, 1.95, .18))
        if i in (3, 7) and L > 20:                                # side doors on e3/e7
            nd = 3 if i == 7 else 1
            nb2 = max(1, round(L / 3.1))
            for k in range(nd):
                kk = nb2 // 2 - 1 + k if i == 7 else nb2 // 2
                ops.append(Opening(L * (kk + .5) / nb2 - .8, gv + .35, 1.6, 2.6, .2))
        m.wall("plaster", w, ops, color=RED)
        # plinth
        m.panel("stone", w, 0, gv, L, PL_T, .04, PLINTH)
        # ground floor: per-bay render tone patches (weathered, photo _4)
        if L > 6 and lod == 0 and nb:
            rr2 = rng(b["id"], "bay%d" % i)
            tones = ("#a2483a", "#9c4433", "#ab5040", "#98412f")
            for k in range(nb):
                m.panel("flat", w, L * k / nb + .38, gv + PL_T + .18, L / nb - .76,
                        GF_T - PL_T - .44, .02, tones[int(rr2.uniform(0, 3.999))])
        # ground floor: pilasters at bay lines
        if L > 6:
            for k in range(nb + 1):
                x = L * k / nb
                m.block("plaster", w, x - .31, gv + PL_T, .62, GF_T - PL_T, .02, .13, CREAM)
                m.block("plaster", w, x - .4, gv + GF_T - .22, .8, .22, .02, .16, CREAM)
                m.block("plaster", w, x - .4, gv + PL_T, .8, .16, .02, .16, CREAM)
            # murals on the garden side (NE long wall, edge 7)
            if i == 7:
                mur = {0: "#46709b", 2: "#55793f", 9: "#3a6b85"}
                for k, col in mur.items():
                    if k >= nb:
                        continue
                    u0 = L * k / nb + .40
                    m.panel("flat", w, u0, gv + .46, L / nb - .8, GF_T - .76, .15, col)
                    if k == 0:
                        _disc(m, "flat", w, u0 + (L / nb - .8) / 2, gv + 2.3, .8, .16, "#c9a83c")
            # side doors: dark leaves
            nd = 3 if i == 7 else (1 if i == 3 else 0)
            for k in range(nd):
                kk = nb // 2 - 1 + k if i == 7 else nb // 2
                du = L * (kk + .5) / nb
                m.block("metal_dark", w, du - .8, gv + .35, 1.6, 2.6, -.02, .04, DARK)
                m.panel("glass", w, du - .72, gv + .45, 1.44, 2.4, .0, DOORGL)
                m.block("metal_dark", w, du - .04, gv + .45, .08, 2.4, .005, .04, DARK)
        # upper band: cream panels between the windows
        if nb:
            for k in range(nb + 1):
                a = 0.0 if k == 0 else L * (k - .5) / nb + ww / 2 + .02
                bb = L if k == nb else L * (k + .5) / nb - ww / 2 - .02
                if bb - a > .05:
                    m.panel("plaster", w, a, gv + BAND0, bb - a, BAND1 - BAND0, .03, CREAM)
            for k in range(nb):
                window(m, w, L * (k + .5) / nb - ww / 2, gv + BAND0 + .28, ww, 1.95, lod, "white", r, depth=.18)
        # string course, frieze edge, cornice
        m.block("plaster", w, 0, gv + GF_T, L, .32, .02, .09, TRIMW)
        m.block("plaster", w, 0, gv + CORN0 - .07, L, .07, .02, .09, "#9a948a")  # shadow reveal
        m.block("plaster", w, 0, gv + CORN0, L, z1 - (zg + CORN0), .02, .26, TRIMW)
        m.block("plaster", w, 0, z1 - z0 - .12, L, .46, .02, .30, TRIMW)          # parapet rim

    # ------------------------------------------------------------ roof + glass monitor
    m.polygon("roof_bitumen", ring, z1, color="#7d776a")     # light grey gravel deck
    dvec = None
    for i, (er, w) in enumerate(ws):
        if i == 7 and w.L > 20:
            dvec = np.asarray(w.q) - np.asarray(w.p)
    if dvec is None:
        dvec = np.asarray(ring[5]) - np.asarray(ring[0])
    dvec = dvec / np.linalg.norm(dvec)
    nrm = np.array([-dvec[1], dvec[0]])
    ML, MW, ER, RG = 24.0, 11.0, z1 + .35, z1 + 2.35
    A = cen + dvec * (ML / 2)
    B = cen - dvec * (ML / 2)
    # glass slopes (two planes from the eaves up to the ridge)
    for s in (1, -1):
        e0 = cen + nrm * (s * MW / 2) + dvec * (ML / 2)
        e1 = cen + nrm * (s * MW / 2) - dvec * (ML / 2)
        q = [(*e0, ER), (*e1, ER), (*(cen - dvec * (ML / 2)), RG), (*(cen + dvec * (ML / 2)), RG)]
        if s < 0:
            q = q[::-1]
        n = np.array([*(nrm * s * (RG - ER) / (MW / 2)), 1.0])
        n /= np.linalg.norm(n)
        m.tri("glass", [q[0], q[1], q[2], q[0], q[2], q[3]], normals=[n] * 6, color=MONGL)
    # monitor end walls (plaster gable + base) and eaves/ridge beams
    for s in (1, -1):
        p0 = cen + dvec * (s * ML / 2)
        eA, eB = p0 + nrm * (MW / 2), p0 - nrm * (MW / 2)
        m.quad("plaster", (*eA, z1), (*eB, z1), (*eB, ER), (*eA, ER), color=PLASTER)
        m.tri("plaster", [(*eA, ER), (*eB, ER), (*p0, RG)], color=PLASTER)
    for s in (1, -1):
        e0 = cen + nrm * (s * MW / 2) + dvec * (ML / 2)
        e1 = cen + nrm * (s * MW / 2) - dvec * (ML / 2)
        m.tube("metal_dark", [(*e0, ER), (*e1, ER)], .09, 5, DARK)
    m.tube("metal_dark", [(*(cen + dvec * (ML / 2)), RG), (*(cen - dvec * (ML / 2)), RG)], .1, 5, "#6d7276")
    # mullion grid on the slopes
    ns = 8 if lod == 0 else 4
    for s in (1, -1):
        for k in range(ns + 1):
            t = -ML / 2 + ML * k / ns
            p = cen + dvec * t
            m.tube("metal_dark", [(*(p + nrm * (s * MW / 2)), ER), (*p, RG)], .035, 4, DARK)
        if lod == 0:
            for f in (.33, .66):
                z = ER + (RG - ER) * f
                p0 = cen + nrm * (s * (MW / 2) * (1 - f)) + dvec * (ML / 2)
                p1 = cen + nrm * (s * (MW / 2) * (1 - f)) - dvec * (ML / 2)
                m.tube("metal_dark", [(*p0, z), (*p1, z)], .03, 4, DARK)

    m.cover(b["id"])