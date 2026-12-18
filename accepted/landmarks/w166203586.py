"""Инструментален факултет, Акад. Людмил Стоянов 6 (w166203586).

A four-storey faculty building (1547 m2 plan, bent bar 66 x 28 m, eaves
14.9 m) on the forestry-university campus, between the veterinary faculty
and the Biovet institute. Plain socialist-era institutional architecture:
dusty beige plaster, continuous ribbon glazing with metal mullions on the
long facades, punched windows on the short ends, pale concrete floor bands
between the ribbons and a stone plinth. The entrance (edge 0, the service
road side) gets a recessed glazed door under a wide concrete canopy on two
square posts, a step and a sign board reading ИНСТРУМЕНТАЛЕН ФАКУЛТЕТ.
Flat roof with a concrete parapet, stair bulkhead and vents.

Params: wall_color, roof_color, accent (sign letters)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground, rng
from parts.windows import window

WALL = "#c9c2b1"          # dusty beige-grey plaster
BAND = "#d8d2c4"          # pale concrete floor bands
PLINTH = "#9b9488"        # stone base
COPING = "#b0aca2"        # parapet coping / canopy concrete
COL = "#a9a49a"           # canopy posts
ROOF = "#7b7a76"          # weathered bitumen membrane, darker than the coping
DARK = "#35342f"
GLASS = "#5d7182"          # sky-reflecting grey-blue, not a dark hole
GLASS_D = "#4c5c68"
MULL = "#5a6066"          # aluminium mullions
DOOR = "#414a52"          # glazed entrance doors
STEEL = "#8f9499"
INK = "#2c3a4a"

ST = 3.725                # storey height (4 x 3.725 = 14.9 m eaves)
PAR = 0.7                 # parapet above the eaves
RIB0, RIBH = .95, 1.85    # ribbon: sill above floor, glass height
SIGN_W, SIGN_H, SIGN_TXT = 5.8, 0.85, "ИНСТРУМЕНТАЛЕН ФАКУЛТЕТ"
RIB = (0, 1, 3, 5)        # edges with continuous ribbon glazing
ENT_EDGE = 0

GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [(.5, 0, 1.5, 7), (4, 0, 5, 7), (1.5, 6, 4, 7)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 6.6), (1, 6.6), (2.5, 3.2), (2.5, 1.6)],
          [(4, 6.6), (5, 6.6), (2.5, 1.6), (2.5, 3.2)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(1, 6, 5, 7), (0, 4.5, 1, 6.5), (0, .5, 1, 2.5), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.2, 7), (3.4, 2.4), (2.2, 2.4)], (4, 2.4, 5, 7), (2.2, 0, 3.2, 2.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3), (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
}
ADV = 6.0


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.quad("flat", w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y1, n), color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def walls(b, top):
    R = b.ring
    for i in range(len(R)):
        yield i, Wall(R[i], R[(i + 1) % len(R)], b.z0, top)


def ribbon(m, w, u0, u1, v, h, lod, col_glass):
    """One glazed band: recessed glass in 1.5 m modules with per-module tint
    (real ribbon glazing never reads as one flat colour), mullions over the
    joints, concrete head and sill bands."""
    k = max(1, int(round((u1 - u0) / 1.5)))
    rr = rng(round(w.p[0], 1), round(w.p[1], 1), round(u0, 2), round(v, 2))
    for j in range(k):
        a = u0 + (u1 - u0) * j / k
        bw = (u1 - u0) / k
        t = rr.random()
        c = col_glass if t < .55 else (_tint(col_glass, .90) if t < .75 else
                                      _tint(col_glass, 1.10) if t < .93 else "#a7b4bc")
        m.panel("glass", w, a, v, bw, h, -.15, c)
    if lod == 0:
        for j in range(1, k):
            uu = u0 + (u1 - u0) * j / k
            m.block("metal", w, uu - .04, v, .08, h, -.17, -.03, MULL)
        m.block("concrete", w, u0 - .06, v + h, u1 - u0 + .12, .16, 0, .06, BAND)   # head band
        m.block("concrete", w, u0 - .06, v - .16, u1 - u0 + .12, .16, 0, .06, BAND)  # sill band


def entrance(m, w, uc, gv, lod, z0, ink):
    """Glazed recessed door under a wide canopy on two posts, step, sign board."""
    pw = 2.6
    if lod == 0:
        d = -.38
        m.block("metal_dark", w, uc - pw / 2 - .10, gv, .10, 2.75, d, .05, DOOR)
        m.block("metal_dark", w, uc + pw / 2, gv, .10, 2.75, d, .05, DOOR)
        m.block("metal_dark", w, uc - pw / 2 - .10, gv + 2.65, pw + .20, .12, d, .05, DOOR)
        for sgn in (-1, 1):
            lu = uc + (0 if sgn > 0 else -pw / 2 + .06)
            m.panel("glass", w, lu, gv + .05, pw / 2 - .06, 2.55, d + .02, _tint(GLASS_D, 1.1))
            m.block("metal", w, lu + pw / 4 - .13, gv + 1.0, .05, .8, d + .03, .08, STEEL)   # pull handle
        m.panel("glass", w, uc - pw / 2 + .06, gv + 2.77, pw - .12, .30, d, _tint(GLASS, .8))
    else:
        m.panel("glass", w, uc - 1.1, gv, 2.2, 2.6, .02, _tint(GLASS_D, 1.1))
    cv = gv + 3.25                                               # canopy on two square posts
    m.block("concrete", w, uc - 2.2, cv, 4.4, .16, 0, 1.8, COPING)
    if lod == 0:
        for sgn in (-1, 1):
            pu = uc + sgn * 1.85
            gc = ground(*w.at(pu, 0, 1.55)[:2])
            v0c = max(0.0, gc - z0 - .1)
            m.block("concrete", w, pu - .13, v0c, .26, cv - v0c, 1.42, 1.68, COL)
        gz = ground(*w.at(uc, 0, 1.0)[:2])
        drop = (z0 + gv) - gz
        if drop > .2:
            nst = max(2, min(5, round(drop / .17)))
            rise = drop / nst
            for k in range(nst):
                zt = z0 + gv - rise * (k + 1)
                m.box("concrete", (w.at(uc, 0, 0)[0] + w.n[0] * (.3 + k * .34),
                                   w.at(uc, 0, 0)[1] + w.n[1] * (.3 + k * .34), zt - .07),
                      (4.2, .36, .15), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color="#aca89e", bottom=False)
    bv = cv + .35                                                # sign board (clear of the sill band)
    m.block("plaster", w, uc - SIGN_W / 2, bv, SIGN_W, SIGN_H, 0, .06, "#e8e4da")
    h = .28
    sign_text(m, w, uc - sign_width(SIGN_TXT, h) / 2, bv + (SIGN_H - h) / 2, h, SIGN_TXT, ink, .07)


def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    roofc = P.get("roof_color") or ROOF
    ink = P.get("accent") or INK
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0
    m.cover(b["id"])

    if lod == 2:                                      # far: flat blocks only
        for i, w in walls(b, z1):
            m.wall("flat", w, color=col)
        m.polygon("flat", b.ring, z1, (), roofc)
        return

    for i, w in walls(b, z1 + PAR):
        L = w.L
        if L < 1.2:
            continue
        ops, kinds = [], []
        rib = i in RIB
        ent = (i == ENT_EDGE)
        if rib:
            for f in range(4):
                v0 = gv + f * ST + RIB0
                spans = [(0.9, L - 0.9)]
                if ent and f == 0:
                    spans = [(0.9, L / 2 - 1.7), (L / 2 + 1.7, L - 0.9)]
                for a0, a1 in spans:
                    if a1 - a0 > 1.0:
                        ops.append(Opening(a0, v0, a1 - a0, RIBH, depth=.18)); kinds.append("rib")
        else:
            n = max(1, round(L / 3.2))
            s = L / n
            rw = rng(b.id, "wf", i)
            stf = {f: rw.choice(("white", "white", "brown", "dark")) for f in range(4)}
            for f in range(4):
                v0 = gv + .80 if f == 0 else gv + f * ST + RIB0   # ground floor taller
                wh = 2.05 if f == 0 else min(RIBH, ST - RIB0 - .8)
                for k in range(n):
                    ops.append(Opening((k + .5) * s - .72, v0, 1.44, wh, depth=.18)); kinds.append("w%d" % f)
        if ent:
            ops.append(Opening(L / 2 - 1.3, gv, 2.6, 3.1, depth=.22)); kinds.append("ent")
        cut = m.wall("plaster", w, ops, color=col)
        # stone plinth: 1 m above the local ground (plain concrete, the
        # textured stone material reads as noise at street distance)
        g0 = ground(*((w.p + w.q) / 2))
        v0 = max(0.0, g0 - z0 - .05)
        m.block("concrete", w, 0, v0, L, g0 - z0 + 1.0 - v0, 0, .05, PLINTH)
        # pale concrete band under each floor's ribbon line; proud enough to
        # read as a string course on the punched walls, clear of the ribbon
        # head band so the two never share a plane
        for f in range(1, 4):
            m.block("concrete", w, 0, gv + f * ST + RIB0 + RIBH + .1, L, .34, 0, .12, _tint(BAND, .94))
        if lod == 0:
            for op, kd in zip(cut, kinds):
                u, v, wd, h = op.u, op.v, op.w, op.h
                if kd == "ent":
                    entrance(m, w, u + wd / 2, gv, lod, z0, ink)
                elif kd == "rib":
                    ribbon(m, w, u, u + wd, v, h, lod, GLASS)
                elif kd.startswith("w"):
                    window(m, w, u, v, wd, h, 0, style=stf[int(kd[1:])], r=r, sill=True)
                    t = .08
                    m.panel("plaster", w, u - t, v + h, wd + 2 * t, t, .03, BAND)
                    m.panel("plaster", w, u - t, v - .02, t, h + .02, .03, BAND)
                    m.panel("plaster", w, u + wd, v - .02, t, h + .02, .03, BAND)
            if not rib:                               # lab condensers on the punched walls
                rc = rng(b.id, "fac", i)
                for f in (1, 2, 3):
                    for k in range(n):
                        if rc.random() < .28:
                            au = (k + .5) * s
                            az = gv + f * ST + RIB0 - .58
                            m.block("metal", w, au - .36, az, .72, .50, .07, .52, "#b3b1aa")
                            m.panel("metal_dark", w, au - .32, az + .04, .64, .42, .52, "#4a4844")
                            m.block("metal_dark", w, au - .30, az - .10, .60, .06, .07, .30, STEEL)
            if i in (5, 3):                           # downpipes at the bar ends
                for uu in (.2, L - .29):
                    m.block("metal", w, uu, v0, .1, z1 - z0 - v0 - .2, .05, .14, STEEL)
        elif lod == 1:
            for op, kd in zip(cut, kinds):
                if kd == "ent":
                    entrance(m, w, op.u + op.w / 2, gv, lod, z0, ink)
                else:
                    m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        # cornice band, shadow gap, parapet
        m.block("plaster", w, 0, z1 - z0 - .70, L, .34, 0, .10, BAND)
        m.block("flat", w, 0, z1 - z0 - .36, L, .14, 0, .02, DARK)
        m.block("concrete", w, 0, z1 - z0, L, PAR, 0, .04, COPING)

    # flat roof under the parapet, coping, stair bulkhead and vents
    m.polygon("roof_bitumen" if lod == 0 else "flat", b.ring, z1, (), roofc)
    Pp = Polygon(b.ring)
    cap = Pp.buffer(.16, join_style=2).difference(Pp.buffer(-.16, join_style=2))
    if lod == 0 and not cap.is_empty:
        m.shape("concrete", cap, z1 + PAR, "#a5a197")
        rr = rng(b.id, "roof")
        safe = Pp.buffer(-3.2, join_style=2)
        p = safe.representative_point() if not safe.is_empty else Pp.representative_point()
        m.box("plaster", (p.x, p.y, z1 + 1.4), (4.6, 3.0, 2.8), 0, "#b5b1a8")      # stair bulkhead
        m.box("concrete", (p.x, p.y, z1 + 2.86), (4.8, 3.2, .12), 0, COPING)
        m.box("metal_dark", (p.x, p.y - 1.52, z1 + 1.0), (1.2, .06, .9), 0, "#4a4844")   # louvred vent
        m.box("metal_dark", (p.x + 1.6, p.y - 1.52, z1 + .5), (.9, .7, 1.0), 0, "#8f8c85")  # condenser
        bx = safe.bounds if not safe.is_empty else Pp.bounds
        for k in range(5):                             # patch repairs in the membrane
            x = rr.uniform(bx[0], bx[2]); y = rr.uniform(bx[1], bx[3])
            m.quad("flat", (x, y, z1 + .02), (x + rr.uniform(1.0, 3.0), y, z1 + .02),
                   (x + rr.uniform(1.0, 3.0), y + rr.uniform(1.0, 2.4), z1 + .02),
                   (x, y + rr.uniform(1.0, 2.4), z1 + .02), _tint(roofc, rr.choice((.82, .9, 1.12))))
        for k in range(4):                             # vent pipes with caps
            vx, vy = p.x + rr.uniform(-6, 6), p.y + rr.uniform(-4, 4)
            m.tube("metal_dark", [(vx, vy, z1), (vx, vy, z1 + .5)], .07, 6, "#8f8c85")
            m.box("metal_dark", (vx, vy, z1 + .55), (.26, .26, .06), 0, "#7c7973")
        m.tube("metal_dark", [(p.x + 3.5, p.y, z1), (p.x + 3.5, p.y, z1 + 2.6)], .03, 5, STEEL)