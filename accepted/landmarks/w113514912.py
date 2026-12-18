"""Интерпред - Световен търговски център София (World Trade Center Sofia), c34_04.

A 1990s/2000s curtain-wall office block: a long NNW-SSE bar, 10 levels, 35.9 m.
No photo in the folder, so the look follows the cadastre (10 osm levels, 35.9 m)
and the standard Sofia office-curtain-wall language of that era:
  - blue-grey reflective glass in 1.5 m bays, light anodised aluminium mullions
    and transoms, sun-faded light-grey spandrel bands between the floors;
  - recessed dark-glass ground floor (lobby) on round concrete columns;
  - the boulevard front (edges 13/15/16, бул. Драган Цанков) gets a taller
    parapet band carrying the roof sign: ИНТЕРПРЕД over СВЕТОВЕН ТЪРГОВСКИ
    ЦЕНТЪР СОФИЯ, drawn as Cyrillic glyph strokes (no photo texture);
  - main entrance with a cantilevered canopy in the middle of edge 13;
  - flat bitumen roof with stair bulkheads and plant, light parapet elsewhere.
Params: wall_color (glass tint), accent (sign blue), roof_color (parapet)."""
import math
import numpy as np
from ks import Wall, ground, rng

GF = 4.2               # lobby floor height
NF = 9                 # office floors above the lobby
TOP = 35.9             # eaves (cadastre height, 10 levels)
OF = (TOP - GF) / NF   # 3.522 office floor height
PAR = 0.55             # normal parapet above eaves
PAR_T = 2.6            # tall sign parapet on the boulevard front
BAY = 1.5              # curtain-wall bay (mullion spacing only)

# flat, not glass_curtain: the env-probe reflection of the metallic materials
# breaks into grey checkerboard squares on shaded faces at street level.
GLASS = "#4a626e"      # blue-grey reflective glass
BASE = "#394046"       # shadowed interior behind the glass
SPAND = "#82807a"      # spandrel band, sun-faded mid grey
FRAME = "#b7b5ae"      # mullions / transoms, light anodised aluminium
GFDARK = "#3c525c"     # lobby glass, dark teal
COL = "#c2bdb0"        # round lobby columns, concrete
PAR_C = "#bcbab3"      # parapet, light sun-faded
ROOF_C = "#6b6e70"     # bitumen membrane, cool dark grey
SIGN_C = "#3d5f85"     # roof-sign letters, blue
PLANT = "#9b9e9f"

# ---- Cyrillic block letters, 5x7 grid, 6 advance (only the sign letters) ----
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 4.6, 7), (4, 4.6, 5, 6.2), (1, 3.2, 4.2, 4.2),
          (4, 0.8, 5, 2.4), (1, 0, 4.6, 1)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7), (0, 0, 1.2, 1.4), (3.8, 0, 5, 1.4)],
    "Е": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.2, 4.2, 4.2), (1, 0, 4.6, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7),
          (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Ц": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7),
          [(4, 1.8), (5, 1.8), (5.8, -.4), (4.8, -.4)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Я": [(4, 0, 5, 7), (1.2, 6, 5, 7), (.2, 4.4, 1.2, 7), (.2, 4.4, 4.6, 5.4),
          [(1.4, 4.6), (2.6, 4.6), (1.1, 0), (0, 0)]],
    "Ф": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 5.4, 4, 6.4), (1, 0.6, 4, 1.6)],
}
ADV = 6.0


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    """Cyrillic sign letters as flat glyph strokes on a wall plane at offset n."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [tuple(p) for p in st]
                    ar = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]
                             for i in range(len(P)))
                    if ar < 0:
                        P = P[::-1]
                    Q = [w.at(x + px * sc, v + py * sc, n) for px, py in P]
                    for k in range(1, len(Q) - 1):
                        m.tri("flat", [Q[0], Q[k], Q[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def _curtain(m, w, vgf, lod, tint, rr):
    """Blue-grey curtain wall: spandrels, glass strips, mullions."""
    L = w.L
    if L < 1.2:
        m.wall("flat", w, color=tint)
        return
    if lod == 2:
        return
    cheap = lod == 1
    m.panel("flat", w, 0, 0, L, vgf + GF + .4, -.95, color=BASE)   # dark shadow at GF
    m.panel("flat", w, 0, 0, L, vgf + GF + .2, -.55, color=GFDARK)   # lobby glass
    step = 3.0 if cheap else BAY
    n = max(1, round(L / step))
    s = L / n
    for f in range(1, NF + 1):
        v0 = vgf + GF + (f - 1) * OF          # office floor f, anchored on the lobby top
        m.block("flat", w, 0, v0 - .30, L, .55, .0, .10, color=SPAND)
        # one glass strip per floor, tint drifting slightly per floor so the
        # facade is not one flat blue box
        m.panel("flat", w, 0, v0 + .25, L, OF - .55, -.12,
                color=_tint(tint, .93 + .10 * (((f * 5 + int(L)) % 4) / 3)))
    m.block("flat", w, 0, vgf + TOP - .35, L, .35, .0, .10, color=SPAND)   # band under the parapet
    for k in range(n + 1):
        m.block("metal", w, k * s - .04, vgf + GF, .08, TOP - GF, .0, .14, color=FRAME)
    if cheap:
        return
    # recessed lobby: round columns under the band
    nc = max(1, round(L / 6.0))
    for k in range(nc + 1):
        u = min(max(k * L / nc, .3), L - .3)
        p = w.at(u, .0, -.25)
        m.tube("concrete", [(p[0], p[1], p[2]), (p[0], p[1], p[2] + GF - .3)], .24, sides=6, color=COL)


def build(b, m, lod, r, P):
    tint = P.get("wall_color") or GLASS
    sign_c = P.get("accent") or SIGN_C
    roof_c = P.get("roof_color") or ROOF_C
    zg, z0, z1 = b.zg, b.z0, b.z1
    vgf = zg - z0
    rr = rng(b.id, "facade")
    R = b.ring
    E = {e["i"]: e for e in b.edges}

    walls = [(i, Wall(R[i], R[(i + 1) % len(R)], z0, z1)) for i in range(len(R))]

    # ---- lod 2: masses only ------------------------------------------
    if lod == 2:
        for i, w in walls:
            if E.get(i) and E[i]["party"] > .5:
                continue
            m.wall("flat", w, color=tint)
        m.polygon("flat", list(b.ring), z1, [], roof_c)
        return

    for i, w in walls:
        e = E.get(i)
        if e and e["party"] > .5:
            continue
        _curtain(m, w, vgf, lod, tint, rr)

    # ---- parapet: tall sign band on the boulevard front ---------------
    for i, w in walls:
        e = E.get(i)
        if e and e["party"] > .5:
            continue
        h = PAR_T if i in (13, 15, 16) else PAR
        m.block("flat", w, 0, vgf + TOP, w.L, h, -.06, .16, color=PAR_C)
        m.block("metal_dark", w, 0, vgf + TOP + h - .06, w.L, .08, .16, .22, color="#6a6d70")
    # roof sign on the boulevard parapet, edge 13
    if lod == 0:
        w = Wall(R[13], R[14], z0, z1)
        s1 = "ИНТЕРПРЕД"
        s2 = "СВЕТОВЕН ТЪРГОВСКИ ЦЕНТЪР СОФИЯ"
        w1 = sign_width(s1, 1.30)
        w2 = sign_width(s2, 0.72)
        u0 = (w.L - w1) / 2
        sign_text(m, w, u0, vgf + TOP + .95, 1.30, s1, sign_c, n=.20)
        sign_text(m, w, (w.L - w2) / 2, vgf + TOP + .18, 0.72, s2, sign_c, n=.20)

    # ---- entrance + canopy in the middle of edge 13 -------------------
    if lod < 2:
        w = Wall(R[13], R[14], z0, z1)
        uc = w.L / 2
        m.panel("flat", w, uc - 3.2, vgf, 6.4, GF - .9, -.30, color=GFDARK)
        for du in (-3.2, -1.1, 1.1, 3.2):                       # door frames
            m.block("metal", w, uc + du - .06, vgf, .12, GF - .9, -.28, -.16, color="#cfcdc6")
        m.block("metal", w, uc - 3.2, vgf + GF - 1.0, 6.4, .12, -.28, -.16, color="#cfcdc6")
        m.block("concrete", w, uc - 4.6, vgf + 3.35, 9.2, .35, -.2, 3.0, color=PAR_C)   # canopy
        for du in (-4.3, 4.3):                                  # two slender posts
            p = w.at(uc + du, .0, 2.75)
            m.tube("metal", [(p[0], p[1], ground(p[0], p[1])), (p[0], p[1], zg + 3.35)], .09, sides=6,
                   color="#8d9092")

    # ---- roof ----------------------------------------------------------
    m.polygon("roof_bitumen", list(b.ring), z1, [], roof_c)
    if lod == 0:
        from shapely.geometry import Polygon, Point
        poly = Polygon(b.ring)
        rr2 = rng(b.id, "roof")
        xs = [p[0] for p in b.ring]
        ys = [p[1] for p in b.ring]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        # two stair/lift bulkheads on the long axis, then plant between them
        for fy in (.28, .66):
            bx, by = cx, min(ys) + fy * (max(ys) - min(ys))
            if poly.buffer(-6).contains(Point(bx, by)):
                m.box("concrete", (bx, by, z1 + 1.35), (4.2, 2.6, 2.6), color="#a5a29a")
                m.box("metal_dark", (bx, by, z1 + 2.72), (4.4, 2.8, .14), color="#7c8083")
        made = 0
        for _ in range(20):
            x, y = rr2.uniform(min(xs), max(xs)), rr2.uniform(min(ys), max(ys))
            if not poly.contains(Point(x, y)) or not poly.buffer(-5).contains(Point(x, y)):
                continue
            m.box("metal", (x, y, z1 + .6), (1.8, 1.2, 1.1), color=PLANT)
            m.box("metal_dark", (x, y, z1 + 1.2), (1.4, .9, .12), color="#7c8083")
            if made % 2 == 0:                                    # a vent pipe beside some units
                m.tube("metal_dark", [(x + 1.4, y, z1), (x + 1.4, y, z1 + 1.5)], .14, sides=6,
                       color="#7c8083")
            made += 1
            if made == 7:
                break
    return m