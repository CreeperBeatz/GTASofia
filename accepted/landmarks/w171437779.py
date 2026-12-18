"""Президентство / Presidency of Bulgaria (бул. Княз Александър Дондуков 2, former ЦК building).

The big Stalinist-era (1948-50s) government palace on Tsar Osvoboditel boulevards:
an L-shaped block, 5 levels, 18.4 m to the eaves. Ground storey is rusticated
rosy-brown sandstone with a row of tall round-arched openings; above it four
floors of pale cream stone with a regular window grid, a heavy cornice and low
parapet. The boulevard front (edge 3, 89 m) carries the central risalit: six
columns spanning two floors under an entablature, flanked by two pier towers
that rise above the roofline, a semicircular relief above. The state entrance
(edge 9, per the data) is a giant rusticated arch with burgundy glazed doors,
the gilded emblem and "РЕПУБЛИКА БЪЛГАРИЯ / ПРЕЗИДЕНТ" in gold letters, two
guard huts and flag poles. In the courtyard stands the brick rotunda of St
George with its conical red-tile roof.

Params: wall_color (cream stone), accent (rusticated sandstone), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng
from parts.windows import facade
from parts.roofs import flat_roof

RUST = "#9b7260"           # rosy-brown rusticated sandstone, ground storey
RUST2 = "#b28a74"          # arch bands / pilasters, a shade lighter
CREAM = "#d9d3c3"          # pale cream stone, upper floors
TRIM = "#e6dfcf"           # cornice, columns, reliefs
DARK = "#33302c"           # arched openings, deep shade
BURG = "#7c4046"           # burgundy entrance joinery
BURG2 = "#5e2f35"          # door leaves
GOLD = "#c9a227"
GOLD2 = "#a1801d"
GLASSD = "#3c4650"         # entrance glazing
ROOF = "#4c4a48"
BRICK = "#8f5a49"          # St George rotunda brick
CONE = "#a3563c"           # rotunda cone, terracotta tile
GUARD = "#4a4d52"          # guard hut
STEP = "#b3aea3"

GH = 5.2                   # ground-storey height (arches)
COR = 1.1                  # cornice band height
NFLOOR = 4                 # upper floors
ADV = 6.0                  # letter advance

# ---------------------------------------------------------------- block letters (5 x 7 grid)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ъ": [(0, 5.0, 0.6, 6.4), (0, 4.4, 1.4, 5.0), (1.9, 0, 2.7, 7), (4.1, 0, 4.9, 7), (2.7, 6.3, 4.1, 7)],
}
ADV_C = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV_C for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left."""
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
        x += sc * (3.0 if ch == " " else ADV_C)
    return x - u


def _fan(m, mat, w, cu, cv, rad, n, color, segs=8, a0=0.0, a1=math.pi):
    """Half/full disc fan on a wall frame."""
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n) for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=8):
    """Moulded band following an arc."""
    for k in range(segs):
        ta = a0 + (a1 - a0) * k / segs
        tb = a0 + (a1 - a0) * (k + 1) / segs
        p = lambda rad, a, nn: w.at(cu + rad * math.cos(a), cv + rad * math.sin(a), nn)
        m.quad(mat, p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1), color)
        m.quad(mat, p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0), color)
        if k == segs - 1:
            m.quad(mat, p(r1, tb, n1), p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), color)


def _halfcyl(m, mat, w, u, v, r, ln, color, segs=8):
    """Half-cylinder roof: axis along u at height v, bulging up and out."""
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        q0 = w.at(u, v + r * math.sin(a0), r * math.cos(a0))
        q1 = w.at(u, v + r * math.sin(a1), r * math.cos(a1))
        m.quad(mat, q0, q1, w.at(u + ln, v + r * math.sin(a1), r * math.cos(a1)), w.at(u + ln, v + r * math.sin(a0), r * math.cos(a0)), color)


def _rotunda(m, cx, cy, z, lod, r):
    """St George rotunda: tall brick drum, steep conical terracotta roof, gold cross."""
    sides = 12 if lod == 0 else 8
    m.revolve("stone", [(6.2, 0), (6.2, .5)], (cx, cy, z), sides, "#8b7f6e")
    m.revolve("brick", [(5.2, .3), (5.2, 8.0), (5.75, 8.1), (5.75, 8.6), (4.95, 8.6)], (cx, cy, z), sides, "#9b6a52")
    m.revolve("roof_tile", [(5.9, 8.4), (.15, 14.2)], (cx, cy, z), sides, "#a06048")
    if lod == 0:
        # tall arched window slits around the drum
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            tx, ty = -math.sin(a), math.cos(a)
            mx, my = cx + 5.28 * math.cos(a), cy + 5.28 * math.sin(a)
            w = Wall((mx - tx * 1.1, my - ty * 1.1), (mx + tx * 1.1, my + ty * 1.1), z + 2.8, z + 6.2)
            m.panel("flat", w, .55, .2, 1.0, 2.7, .03, DARK)
            _fan(m, "flat", w, 1.05, 2.9, .5, .03, DARK, 6)
        # gold cross on the cone apex
        m.box("plastic", (cx, cy, z + 14.7), (.09, .09, 1.1), 0, GOLD)
        m.box("plastic", (cx, cy, z + 15.0), (.55, .09, .09), 0, GOLD)


def build(b, m, lod, r, P):
    R = b.ring
    E = {e["i"]: e for e in b["edges"]}
    zg, z1 = b.zg, b.z1
    rust = P.get("accent") or RUST
    cream = P.get("wall_color") or CREAM
    ztop = zg + GH                       # top of the rusticated ground storey
    fh = (z1 - COR + .3 - ztop) / NFLOOR  # upper-floor height
    vg = zg - b.z0                        # ground level in wall coords

    MAIN, ENT = 3, 9                      # boulevard facade, state-entrance facade

    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], b.z0, z1 + .45)
        e = E.get(i)
        L = w.L
        if L < 1.2:
            m.wall("flat" if lod == 2 else "stone", w, color=cream if lod else rust)
            continue
        party = e and e["party"] > .5
        # ------------------------------------------------ ground storey: rusticated sandstone
        if lod == 2:
            m.wall("flat", Wall(R[i], R[(i + 1) % len(R)], b.z0, ztop), color=rust)
            m.wall("flat", Wall(R[i], R[(i + 1) % len(R)], ztop, z1 + .45), color=cream)
        else:
            wA = Wall(R[i], R[(i + 1) % len(R)], b.z0, ztop)
            m.wall("stone", wA, color=rust)
            n = max(1, round(L / 4.8))
            if i == ENT:
                n = 11                           # wider bays on the entrance facade
            s = L / n
            if lod == 0 and not party and L > 5.5:
                ent = i == ENT
                for k in range(n):
                    uc = (k + .5) * s
                    if ent and k == 5: continue      # the state entrance arch goes here
                    ow, vs = 1.5, vg + 3.0           # arch radius, springing level
                    m.panel("flat", wA, uc - ow, vg + .4, 2 * ow, vs - vg - .4, .06, DARK)
                    _fan(m, "flat", wA, uc, vs, ow, .06, DARK, 8)
                    _arcband(m, "stone", wA, uc, vs, ow, ow + .38, 0, math.pi, 0, .16, RUST2, 8)
                    for sg in (-1, 1):
                        m.block("stone", wA, uc + sg * ow - (.19 if sg < 0 else 0), vg + .4, .19, vs - vg - .4, 0, .16, RUST2)
                    if k < n - 1:
                        bu = (k + 1) * s             # pilaster between the arches ...
                        m.block("stone", wA, bu - .28, vg + .3, .56, GH - .5, 0, .13, RUST2)
                        _fan(m, "stone", wA, bu, vg + 3.6, .42, .14, RUST2, 10, 0, 2 * math.pi)   # ... with a carved medallion
            elif lod == 1 and not party and L > 5.5:
                for k in range(n):
                    uc = (k + .5) * s
                    m.panel("flat", wA, uc - 1.25, vg + .4, 2.5, 3.9, .02, DARK)
                    _fan(m, "flat", wA, uc, vg + 4.3, 1.25, .02, DARK, 6)
        # ------------------------------------------------ upper storeys: cream stone + windows
        wB = Wall(R[i], R[(i + 1) % len(R)], ztop, z1 - COR + .3)
        if lod == 2:
            m.wall("flat", wB, color=cream)
        elif party:
            m.wall("plaster", wB, color=cream)
        else:
            n = max(1, round(L / 3.6))
            s2 = L / n
            skip = None
            if i == MAIN and lod == 0:
                uc, half = wB.L / 2, 15.0
                skip = lambda f, k: abs((k + .5) * s2 - uc) < half
            facade(m, wB, lod, r, "plaster", cream, NFLOOR, n, fh, .62, ww=1.5, wh=2.15, style="dark", skip=skip)
            if lod == 0 and not party:
                for k in range(1, n):                  # slim pilaster strips between the window bays
                    m.block("plaster", wB, k * s2 - .22, 0, .44, wB.H, 0, .10, "#e4ddcc")
                if i in (5, 6):                        # arched heads on the courtyard-facing wing
                    for f in range(NFLOOR):
                        vtop = .62 + f * fh + 2.15 + .06
                        for k in range(n):
                            _fan(m, "flat", wB, (k + .5) * s2, vtop, .85, .03, DARK, 6)
        # ------------------------------------------------ cornice + parapet on every free edge
        if lod < 2:
            m.block("plaster", w, 0, z1 - COR - b.z0, L, COR - .35, 0, .38, TRIM)
            m.block("plaster", w, 0, z1 - .35 - b.z0, L, .8, 0, .18, cream)
            m.block("plaster", w, 0, ztop - b.z0 - .18, L, .35, 0, .22, TRIM)   # string course over the arches

    # ---------------------------------------------------------------- central portico, boulevard front (edge 3)
    if lod < 2:
        w3 = Wall(R[3], R[4], b.z0, z1)
        ang = w3.angle
        n3 = np.asarray(w3.n)
        uc = w3.L / 2
        RISW, PR, COLH = 26.0, 1.6, 9.6
        c0 = w3.at(uc - RISW / 2, 0, 0); c1 = w3.at(uc + RISW / 2, 0, 0)
        mid = ((c0[0] + c1[0]) / 2 + n3[0] * (PR - .4) / 2, (c0[1] + c1[1]) / 2 + n3[1] * (PR - .4) / 2)
        gz = zg - b.z0
        if lod == 0:
            # risalit: rusticated base + recessed cream loggia wall, columns in front
            m.box("stone", (mid[0], mid[1], (b.z0 + ztop) / 2), (RISW, PR + .4, ztop - b.z0), ang, rust)
            m.box("plaster", (mid[0] - n3[0] * .7, mid[1] - n3[1] * .7, (ztop + z1 + .5) / 2),
                 (RISW, 1.0, z1 + .5 - ztop), ang, cream)
            # recessed wall behind the columns: cream stone with dark window bays
            vf = Wall((c0[0] + n3[0] * .44, c0[1] + n3[1] * .44),
                      (c1[0] + n3[0] * .44, c1[1] + n3[1] * .44), ztop, ztop + COLH + 1.2)
            m.wall("plaster", vf, color="#c9c2b0")
            for k in range(5):
                wu = 13.0 + (k - 2) * 3.6          # bays between the columns, in vf coords
                m.panel("flat", vf, wu - .9, 1.0, 1.8, COLH - 2.2, .03, DARK)
                _fan(m, "flat", vf, wu, COLH - 1.2, .9, .03, DARK, 6)
            # six columns
            for k in range(6):
                uu = uc + (k - 2.5) * 3.6
                px, py = w3.at(uu, 0, PR - .55)[:2]
                m.revolve("plaster", [(.78, 0), (.78, .5), (.62, .75), (.56, COLH - .8), (.72, COLH - .55), (.72, COLH)],
                          (px, py, ztop), 10, TRIM)
            # entablature + parapet over the columns
            m.block("plaster", w3, uc - RISW / 2, ztop - b.z0 + COLH, RISW, 1.5, -.4, PR + .3, TRIM)
            m.block("plaster", w3, uc - RISW / 2 - .3, ztop - b.z0 + COLH + 1.5, RISW + .6, .4, -.4, PR + .45, TRIM)
            m.block("plaster", w3, uc - RISW / 2, ztop - b.z0 + COLH + 1.9, RISW, 1.3, 0, PR + .1, cream)
            _fan(m, "plaster", w3, uc, z1 + .5 - b.z0, 3.0, PR + .12, TRIM, 12)
            _fan(m, "plaster", w3, uc, z1 + .5 - b.z0, 1.85, PR + .16, "#d4cbb6", 12)
            # flanking pier towers, above the roofline
            for sg in (-1, 1):
                pu = uc + sg * (RISW / 2 + 2.6)
                pc = w3.at(pu, 0, .1)
                m.box("plaster", (pc[0] + n3[0] * .35, pc[1] + n3[1] * .35, (ztop + z1 + 2.6) / 2), (4.6, 1.5, z1 + 2.6 - ztop), ang, cream)
                m.box("plaster", (pc[0] + n3[0] * .42, pc[1] + n3[1] * .42, z1 + 2.85), (5.2, 1.8, .5), ang, TRIM)
                m.box("plaster", (pc[0] + n3[0] * .5, pc[1] + n3[1] * .5, z1 + 3.3), (3.6, 1.4, .4), ang, cream)
        else:
            m.box("flat", (mid[0], mid[1], (b.z0 + z1 + .5) / 2), (RISW, PR + .4, z1 + .5 - b.z0), ang, cream)
            for sg in (-1, 1):
                pu = uc + sg * (RISW / 2 + 2.6)
                pc = w3.at(pu, 0, .1)
                m.box("flat", (pc[0] + n3[0] * .35, pc[1] + n3[1] * .35, (ztop + z1 + 2.6) / 2), (4.6, 1.5, z1 + 2.6 - ztop), ang, cream)

    # ---------------------------------------------------------------- state entrance, edge 9
    if lod < 2:
        w9 = Wall(R[9], R[10], b.z0, z1 + .45)
        uc = 27.76                                    # bay 5 of 11 on this facade
        vg = zg - b.z0
        ang = w9.angle
        R_a, vs = 1.6, vg + 3.4                       # arch radius / springing level
        if lod == 0:
            _arcband(m, "stone", w9, uc, vs, R_a, R_a + .38, 0, math.pi, 0, .16, RUST2, 10)
            for sg in (-1, 1):
                m.block("stone", w9, uc + sg * R_a - (.19 if sg < 0 else 0), vg + .4, .19, vs - vg - .4, 0, .16, RUST2)
        # burgundy glazed screen inside the arch
        m.panel("flat", w9, uc - R_a + .15, vg + .2, 2 * (R_a - .15), vs - vg - .2, .07, BURG)
        _fan(m, "flat", w9, uc, vs, R_a - .15, .07, BURG, 10)
        m.panel("flat", w9, uc - R_a + .45, vg + .5, 2 * (R_a - .45), vs - vg - .8, .09, GLASSD)
        _fan(m, "flat", w9, uc, vs, R_a - .45, .09, GLASSD, 10)
        for k in range(-1, 2):
            m.block("flat", w9, uc + k * .8 - .04, vg + .5, .08, vs - vg - .3, .09, .13, BURG)
        m.block("flat", w9, uc - R_a + .45, vg + 2.6, 2 * (R_a - .45), .1, .09, .13, BURG)
        # doors
        for sg in (-1, 1):
            m.block("flat", w9, uc + sg * 1.1 - (1.13 if sg < 0 else 0), vg + .2, 1.13, 2.4, .12, .18, BURG2)
            hx, hy = w9.at(uc + sg * .15, 0, .21)[:2]
            m.tube("metal", [(hx, hy, zg + 1.1), (hx, hy, zg + 1.9)], .03, 5, GOLD)
        if lod == 0:
            # gold emblem on the arch glazing
            ev = vs + .9
            _fan(m, "flat", w9, uc, ev, .55, .12, GOLD, 10)
            _fan(m, "flat", w9, uc, ev, .42, .14, GOLD2, 10)
            # name band with gold letters above the doors
            m.block("flat", w9, uc - 1.9, vg + 2.75, 3.8, 1.0, .10, .16, BURG)
            h = .24
            t1 = "РЕПУБЛИКА БЪЛГАРИЯ"; t2 = "ПРЕЗИДЕНТ"
            sign_text(m, w9, uc - sign_width(t1, h) / 2, vg + 3.35, h, t1, GOLD, n=.18)
            sign_text(m, w9, uc - sign_width(t2, h) / 2, vg + 2.95, h, t2, GOLD, n=.18)
            # guard huts
            for sg in (-1, 1):
                gu = uc + sg * 3.6
                gx, gy = w9.at(gu, 0, 1.35)[:2]
                m.box("metal_dark", (gx, gy, zg + 1.35), (2.3, 2.3, 2.7), ang, GUARD)
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                wg = Wall((gx - ca * 1.15, gy - sa * 1.15), (gx + ca * 1.15, gy + sa * 1.15), zg, zg + 2.7)
                _halfcyl(m, "metal_dark", wg, 0, 0, 1.15, wg.L, "#565a60", 6)
        else:
            m.panel("flat", w9, uc - 1.6, vg + .2, 3.2, 3.4, .09, BURG)

    # ---------------------------------------------------------------- flag poles on the boulevard front
    if lod == 0:
        w3 = Wall(R[3], R[4], b.z0, z1)
        for uu, kind in ((w3.L / 2 - 20, "bg"), (w3.L / 2 - 17, "eu"), (w3.L / 2 - 14, "bg")):
            p = w3.at(uu, 0, 2.2)
            top = zg + 12.0
            m.tube("metal", [(p[0], p[1], zg), (p[0], p[1], top)], .06, 6, "#8f9294")
            E2 = np.asarray(w3.d)
            zt = top - .3
            if kind == "bg":
                for (c0, c1), col in (((0, 1 / 3), "#f2f0ea"), ((1 / 3, 2 / 3), "#2a7f62"), ((2 / 3, 1), "#b53233")):
                    a = (p[0] + E2[0] * c0 * 1.5, p[1] + E2[1] * c0 * 1.5, zt - .5)
                    bq = (p[0] + E2[0] * c1 * 1.5, p[1] + E2[1] * c1 * 1.5, zt - .5)
                    m.quad("fabric", a, (a[0], a[1], zt), (bq[0], bq[1], zt), bq, col)
            else:
                a = (p[0], p[1], zt - 1.0); bq = (p[0] + E2[0] * 1.5, p[1] + E2[1] * 1.5, zt - 1.0)
                m.quad("fabric", a, (a[0], a[1], zt), (bq[0], bq[1], zt), bq, "#27357f")

    # ---------------------------------------------------------------- roof + courtyard rotunda
    if lod == 2:
        m.polygon("flat", R, z1, color="#5a5754")
    else:
        m.polygon("roof_bitumen", R, z1, color=P.get("roof_color") or ROOF)
        _rotunda(m, 2856, 2148, zg - .1, lod, r)