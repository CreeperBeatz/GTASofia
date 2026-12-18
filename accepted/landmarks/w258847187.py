# -*- coding: utf-8 -*-
"""Landmark: church Св. Преподобни Паисий Хилендарски (Saint Paisius of Hilendar),
Sofia (w258847187). A small cross-domed parish church built from the mapped parts:

  * body = the three mapped volumes: E-W arm (14.9 x 2.85 m, 8.0 m high), N-S arm
    (2.95 x 9.1 m, 8.0 m) and crossing block (8.7 x 8.3 m, 7.5 m): a Greek-cross
    plan with a stepped roofline, cream plaster, white cornices, a dark stone
    plinth, gravel decks, on a paved court 2.4 m beyond the plot;
  * crossing dome: round drum r 1.45 with arched windows, white cornice ring and
    a verdigris dome to ~+11.5 m with a gold cross;
  * east apse (r 1.27, h 4.5) under a small half-dome to ~+5.5 m;
  * four corner annexes (h 5.2) at the re-entrant corners of the cross, each
    capped by its own small verdigris dome;
  * the west arm projects 4.6 m beyond the central block as the entrance porch:
    arched portal with white surround, dark wood doors, the name plaque
    «СВ. ПРЕПОДОБНИ / ПАИСИЙ ХИЛЕНДАРСКИ» and steps down to the terrace.

Params: wall_color, roof_color (domes), accent (trim)."""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from ks import Wall

# ---- colours (muted, Sofia sun) ----
WALL = "#ded4bf"        # warm cream plaster
TRIM = "#f0ebdd"        # white mouldings
TRIM2 = "#d9d2c0"       # mouldings in the shade
PLINTH = "#8d8474"      # dark grey-brown stone plinth (like the real parish churches)
DOME = "#6e9c8a"        # verdigris copper dome
DOME_D = "#5d8877"
DECK = "#a8a59a"        # gravel roof deck
GOLD = "#b08d3e"
WOOD = "#4a3a28"
GLASS = "#39424c"
PLATE = "#3d5548"       # dark green plaque
PAVE = "#b6afa2"
KERB = "#a29a8c"
STEP = "#aca89e"

# ---- the mapped parts, world coordinates (x east, y north) ----
# part rings say: drum r ~1.58 with a pyramidal cap from 9.75, dome cap to 11.0
DC = (784.10, 1720.63)          # crossing dome
DRUM_R = 1.55
DRUM_TOP = 9.75
DOME_R = 1.42
DOME_H = 1.30
APSE_C = (790.48, 1720.69)
APSE_R = 1.28
# the four corner annexes (h 5.5, roof=dome): dome centre on each lobe
ANNEX_DOME = {                    # (dome cx, cy)
    "nw": (778.50, 1723.00), "sw": (778.55, 1718.05),
    "ne": (788.98, 1723.08), "se": (789.00, 1718.12),
}


# ------------------------------------------------------------------ stroke letters
_GL = {}


def _init_glyphs():
    X0, X1 = .07, .59
    YB, YM, YT = .05, .49, .93
    H = lambda y, a=X0, b=X1: (a, y, b, y)
    V = lambda x, a, b: (x, a, x, b)
    _GL.update({
        "С": (.59, [V(X0, YB, YT), H(YT), H(YB)]),
        "В": (.59, [V(X0, 0, YT), H(YT), V(X1, YM, YT), H(YM), V(X1, YB, YM), H(YB)]),
        "П": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YT)]),
        "Р": (.59, [V(X0, 0, YT), H(YT), V(X1, YM, YT), H(YM)]),
        "Е": (.59, [H(YT), V(X0, 0, YT), H(YM), H(YB)]),
        "О": (.59, [V(X0, YB, YT), V(X1, YB, YT), H(YT), H(YB)]),
        "Д": (.59, [V(X0, .22, YT), V(X1, .22, YT), H(YT), H(.22),
                    V(X0 + .12, 0, .22), V(X1 - .12, 0, .22)]),
        "Б": (.59, [H(YT), V(X0, 0, YT), H(YM), V(X1, 0, YM)]),
        "Н": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YM)]),
        "И": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .10, X1, .90)]),
        "А": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YM)]),
        "Й": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .10, X1, .90),
                    (X0 + .16, 1.03, X0 + .33, .90), (X0 + .33, .90, X0 + .50, 1.03)]),
        "Х": (.59, [(X0, 0, X1, YT), (X0, YT, X1, 0)]),
        "Л": (.59, [V(X1, 0, YT), H(YT), (X0, 0, X0 + .14, YT)]),
        "К": (.59, [V(X0, 0, YT), (X0, YM, X1, YT), (X0, YM, X1, YB)]),
        ".": (.30, [(.12, .05, .26, .05)]),
    })


_init_glyphs()


def _rect(x0, y0, x1, y1, t):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    ax, ay = x0 - ex, y0 - ey; bx, by = x1 + ex, y1 + ey
    return [(ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)]


def _bar(m, w, cs, n0, n1, color):
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad("plastic", K[0][1], K[1][1], K[2][1], K[3][1], color)
    m.quad("plastic", K[3][1], K[2][1], K[2][0], K[3][0], color)
    m.quad("plastic", K[0][0], K[1][0], K[1][1], K[0][1], color)
    m.quad("plastic", K[0][0], K[0][1], K[3][1], K[3][0], color)
    m.quad("plastic", K[1][1], K[1][0], K[2][0], K[2][1], color)


def sign_width(s, h):
    return sum(.40 * h if ch == " " else (_GL[ch][0] + .21) * h for ch in s)


def sign_text(m, w, u, v, h, s, color, n0=.03, n1=.085, lod=0):
    t = .17 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .40 * h; continue
        gw, segs = _GL[ch]
        if lod:
            cs = [c for sg in segs for c in _rect(x + sg[0] * h, v + sg[1] * h,
                                                  x + sg[2] * h, v + sg[3] * h, t)]
            xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
            m.block("plastic", w, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), n0, n1, color)
        else:
            for x0, y0, x1, y1 in segs:
                _bar(m, w, _rect(x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t), n0, n1, color)
        x += (gw + .21) * h
    return x - u


# ------------------------------------------------------------------ helpers
def _ring(part):
    return [(p[0], p[1]) for p in part["ring"]]


def _ccw(ring):
    """Counter-clockwise ring (outward wall normals with Wall(p, q))."""
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _circle(ring, c):
    """circularity of a part ring around centre c."""
    from shapely.geometry import Point
    g = Polygon(ring)
    return 4 * math.pi * g.area / (g.length ** 2 + 1e-9)


def _fan(m, mat, w, cu, cv, R, n, color, nseg=6):
    tri = []
    for i in range(nseg):
        a0, a1 = math.pi * i / nseg, math.pi * (i + 1) / nseg
        tri += [w.at(cu, cv, n),
                w.at(cu + R * math.cos(a0), cv + R * math.sin(a0), n),
                w.at(cu + R * math.cos(a1), cv + R * math.sin(a1), n)]
    m.tri(mat, np.array(tri), None, color)


def _arch_band(m, w, cu, cv, R, band, a0, a1, nseg, n, color, mat="plaster"):
    for i in range(nseg):
        aa = math.radians(a0 + (a1 - a0) * i / nseg)
        ab = math.radians(a0 + (a1 - a0) * (i + 1) / nseg)
        p0 = (cu + R * math.cos(aa), cv + R * math.sin(aa))
        p1 = (cu + R * math.cos(ab), cv + R * math.sin(ab))
        q0 = (cu + (R + band) * math.cos(aa), cv + (R + band) * math.sin(aa))
        q1 = (cu + (R + band) * math.cos(ab), cv + (R + band) * math.sin(ab))
        m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n), color)


def arch_win(m, w, u, v, ww, wh, lod, frame=TRIM, glass=GLASS):
    """Arched window: ww wide, glass n=2 cm proud-recessed look, white surround."""
    r = ww / 2.0
    rh = wh - r
    if lod == 2:
        return
    if lod == 1:
        m.panel("glass", w, u, v, ww, wh, .025, glass)
        return
    m.panel("glass", w, u, v, ww, rh, .025, glass)
    _fan(m, "glass", w, u + r, v + rh, r, .025, glass)
    # white surround: jambs, sill, arch band
    ab = 7
    _arch_band(m, w, u + r, v + rh, r, .14, 0, 180, ab, .05, frame)
    m.block("plaster", w, u - .14, v, .14, rh, .02, .08, frame)
    m.block("plaster", w, u + ww, v, .14, rh, .02, .08, frame)
    m.block("plaster", w, u - .21, v - .07, ww + .42, .1, 0, .1, TRIM2)
    # glazing bars
    m.block("plaster", w, u + ww / 2 - .03, v, .06, rh + r * .7, .025, .04, frame)


def _cross(m, x, y, z, s, color=GOLD):
    m.tube("metal", [[x, y, z - .05], [x, y, z + s]], .045 * s, 6, color)
    m.tube("metal", [[x - .3 * s, y, z + .62 * s], [x + .3 * s, y, z + .62 * s]], .038 * s, 6, color)
    m.tube("metal", [[x - .18 * s, y, z + .22 * s], [x + .18 * s, y, z + .22 * s]], .032 * s, 5, color)


def _dome(m, mat, cxy, z, R, H, sides, color, fine=True):
    """Verdigris dome: rounded profile from base radius R, height H."""
    if fine:
        prof = [(R, 0), (R * .98, .3 * H), (R * .93, .55 * H), (R * .84, .74 * H),
                (R * .7, .87 * H), (R * .52, .96 * H), (R * .3, 1.0 * H), (.06 * R, 1.04 * H)]
    else:
        prof = [(R, 0), (R * .86, .6 * H), (R * .55, .95 * H), (.06 * R, 1.04 * H)]
    m.revolve(mat, prof, (cxy[0], cxy[1], z), sides=sides, color=color)


# ------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    wall_c = P.get("wall_color") or WALL
    trim_c = P.get("accent") or TRIM
    dome_c = P.get("roof_color") or DOME
    sides = (14 if lod == 0 else 10 if lod == 1 else 8)

    parts = b.parts or []
    body_parts, annexes, apse, drum, small_dome = [], [], None, None, None
    for p in parts:
        if not p.get("ring"):
            continue
        h = p.get("height") or 0
        ring = _ring(p)
        cir = _circle(ring, None)
        if cir > .9 and (p.get("min_height") or 0) > 9:
            continue                                     # dome cap over the drum: skip
        if h >= 7.0:
            body_parts.append(p)
        elif cir > .9:
            if h >= 10:
                drum = p
            # else: the apse drum, covered by the apse half-dome
        elif p.get("roof") == "dome":
            annexes.append(p)
        elif h >= 4.4:
            apse = p

    # ---- terrace over the plot: a real paved court, not a thin apron
    plot = Polygon(b.ring).buffer(2.4, join_style=1)
    if lod == 2:
        plot = plot.simplify(.4)          # 274 verts -> 16: the pad reads the same from afar
    pe = [(q[0], q[1]) for q in plot.exterior.coords][:-1]
    m.polygon("flat" if lod == 2 else "paving", pe, zg + .15, (), PAVE)
    if lod < 2:
        m.prism("kerb", pe, zg - .3, zg + .13, top=False, color=KERB)

    # ---- body: the three mapped volumes - arms 8.0 m, crossing block 7.5 m (the data's step)
    body = unary_union([Polygon(_ring(p)) for p in body_parts])
    ext = _ccw([(q[0], q[1]) for q in body.exterior.coords][:-1])
    ZE = zg + 7.5
    for k, p in enumerate(sorted(body_parts, key=lambda q: -(q.get("height") or 0))):
        ring = _ccw(_ring(p))
        hp = zg + (p.get("height") or 7.5)
        m.prism("flat" if lod == 2 else "plaster", ring, z0, hp, top=(lod == 2),
                top_color=DECK if lod == 2 else None, color=wall_c)
        if lod < 2:
            band = Polygon(ring).buffer(.07, join_style=2).exterior
            m.prism("plaster", [(q[0], q[1]) for q in band.coords][:-1], hp - .3, hp, top=False, color=trim_c)
            band2 = Polygon(ring).buffer(.045, join_style=2).exterior
            m.prism("concrete", [(q[0], q[1]) for q in band2.coords][:-1], z0, zg + .7, top=False, color=PLINTH)
            m.polygon("gravel", ring, hp + .02 + .023 * k, (), DECK)   # 2.3 cm apart where the arms cross
    if lod < 2:
        m.prism("plaster", [(q[0], q[1]) for q in Polygon(ext).buffer(.07, join_style=2).exterior.coords][:-1],
                zg + .85, zg + .95, top=False, color=TRIM2)
        if lod == 0:
            # white corner pilasters on the convex corners of the cross, up to their own volume
            armgs = [Polygon(_ring(p)).buffer(.03) for p in body_parts if (p.get("height") or 0) >= 7.9]
            ctrgs = [Polygon(_ring(p)).buffer(-.03) for p in body_parts if (p.get("height") or 0) < 7.9]
            n = len(ext)
            for i in range(n):
                p0, p1, p2 = np.array(ext[(i - 1) % n]), np.array(ext[i]), np.array(ext[(i + 1) % n])
                d1, d2 = p1 - p0, p2 - p1
                if d1[0] * d2[1] - d1[1] * d2[0] <= 0:      # left turn = convex in a CCW ring
                    continue
                hp = 8.0 if any(g.contains(Point(p1)) for g in armgs) and not any(g.contains(Point(p1)) for g in ctrgs) else 7.5
                w1 = Wall(p0, p1, zg, zg + hp)
                w2 = Wall(p1, p2, zg, zg + hp)
                m.block("plaster", w1, w1.L - .34, .7, .34, hp - 1.0, .015, .07, TRIM)
                m.block("plaster", w2, 0, .7, .34, hp - 1.0, .015, .07, TRIM)

    # ---- facade rhythm: arched windows on the outer walls
    if lod < 2:
        for i in range(len(ext)):
            p, q = np.array(ext[i]), np.array(ext[(i + 1) % len(ext)])
            w = Wall(p, q, zg, ZE)
            if w.L < 2.0:
                continue
            mid = (p + q) / 2
            nrm = w.n
            # skip the east chord slivers and the apse-side strip
            if abs(mid[0] - 789.8) < 1.0 and abs(nrm[0]) > .5:
                continue
            if nrm[1] < -.7 or nrm[1] > .7:            # south / north walls
                n = max(1, round(w.L / 3.2))
                for j in range(n):
                    cu = (j + .5) * w.L / n
                    bay = w.L / n
                    if bay < 1.6:
                        continue
                    # no two bays alike: real plasterers had no two identical windows
                    ww = min(r.choice((.84, .84, .74, .66)), bay - .8)
                    wh = r.choice((1.7, 1.55, 1.8))
                    vv = 1.6 if r.random() < .7 else 1.78
                    fr = trim_c if r.random() < .75 else TRIM2
                    arch_win(m, w, cu - ww / 2, vv, ww, wh, lod, frame=fr)
                    if bay > 2.6 and r.random() < .45:      # small clerestory window above
                        arch_win(m, w, cu - .27, vv + wh + .6, .54, .95, lod, frame=TRIM2)
            elif nrm[0] < -.7 and mid[0] < 777.5:      # west porch wall: portal is there
                pass

    # ---- crossing drum + dome + cross
    m.prism("flat" if lod == 2 else "plaster",
            [(DC[0] + DRUM_R * math.cos(t), DC[1] + DRUM_R * math.sin(t))
             for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)],
            ZE - .05, zg + DRUM_TOP, top=(lod == 2), top_color=DECK if lod == 2 else None, color=wall_c)
    if lod < 2:
        for i in range(0, sides, 2):
            t0, t1 = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
            w = Wall([DC[0] + DRUM_R * math.cos(t0), DC[1] + DRUM_R * math.sin(t0)],
                     [DC[0] + DRUM_R * math.cos(t1), DC[1] + DRUM_R * math.sin(t1)],
                     zg + ZE - zg, zg + DRUM_TOP)
            if lod == 0:
                arch_win(m, w, w.L / 2 - .3, .3, .6, 1.7, 0, frame=trim_c)
            else:
                m.panel("glass", w, w.L * .25, .35, w.L * .5, 1.55, .025, GLASS)
        # cornice ring under the dome
        m.revolve("plaster", [(DRUM_R, 0), (DRUM_R + .18, .1), (DRUM_R + .18, .28), (DRUM_R + .02, .38)],
                  (DC[0], DC[1], zg + DRUM_TOP), sides=sides, color=trim_c)
    ztop = zg + DRUM_TOP + .38
    _dome(m, "flat" if lod == 2 else "roof_metal", DC, ztop, DOME_R, DOME_H,
          sides if lod else 16, dome_c, fine=not lod)
    if lod < 2:
        _cross(m, DC[0], DC[1], ztop + DOME_H * 1.02, 1.0)

    # ---- apse + its small dome
    if apse is not None:
        ar = [(p[0] - (.18 if p[0] < 790.0 else 0), p[1]) for p in _ring(apse)]   # chord tucked inside the body
        m.prism("flat" if lod == 2 else "plaster", ar, z0, zg + 4.5, top=(lod == 2),
                top_color=DECK if lod == 2 else None, color=wall_c)
        if lod < 2:
            ab_ = Polygon(ar).buffer(.06, join_style=2).exterior
            m.prism("plaster", [(q[0], q[1]) for q in ab_.coords][:-1], zg + 4.2, zg + 4.5, top=False, color=trim_c)
            m.prism("concrete", [(q[0], q[1]) for q in Polygon(ar).buffer(.04, join_style=2).exterior.coords][:-1],
                    z0, zg + .85, top=False, color=PLINTH)
        _dome(m, "flat" if lod == 2 else "roof_metal", APSE_C, zg + 4.5, APSE_R, .95,
              6 if lod == 2 else sides if lod else 12, dome_c, fine=not lod)
        if lod == 0:
            _cross(m, APSE_C[0], APSE_C[1], zg + 5.5, .55)

    # ---- four corner annexes with small domes (the data says h 5.5)
    for a in annexes:
        ar = _ring(a)
        za = zg + 5.5
        m.prism("flat" if lod == 2 else "plaster", ar, z0, za, top=(lod == 2),
                top_color=DECK if lod == 2 else None, color=wall_c)
        # which corner? pick the dome centre nearest this ring's centre
        cx = sum(p[0] for p in ar) / len(ar); cy = sum(p[1] for p in ar) / len(ar)
        key = min(ANNEX_DOME, key=lambda k: (ANNEX_DOME[k][0] - cx) ** 2 + (ANNEX_DOME[k][1] - cy) ** 2)
        dc = ANNEX_DOME[key]
        if lod < 2:
            ab_ = Polygon(ar).buffer(.06, join_style=2).exterior
            m.prism("plaster", [(q[0], q[1]) for q in ab_.coords][:-1], za - .22, za, top=False, color=trim_c)
            m.revolve("plaster", [(.92, 0), (.92, .22)], (dc[0], dc[1], za), sides=10, color=trim_c)
            m.polygon("gravel", [(dc[0] + .92 * math.cos(t), dc[1] + .92 * math.sin(t))
                                 for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], za + .0, (), DECK)
        _dome(m, "flat" if lod == 2 else "roof_metal", dc, za + .22, .98, .62,
              4 if lod == 2 else 8 if lod else 12, dome_c, fine=not lod)
        if lod == 0:
            # a small arched window on every face that looks away from the crossing
            acx = sum(p[0] for p in ar) / len(ar); acy = sum(p[1] for p in ar) / len(ar)
            dx, dy = dc[0] - acx, dc[1] - acy
            dl = math.hypot(dx, dy) or 1.0
            for p, q in zip(ar, ar[1:] + ar[:1]):
                w = Wall(p, q, zg, za)
                if w.L < 1.5:
                    continue
                if (w.n[0] * dx + w.n[1] * dy) / dl > .7:
                    arch_win(m, w, w.L / 2 - .35, 1.7, .7, 1.45, 0, frame=trim_c)

    # ---- entrance: west porch wall
    # find the west end wall of the body (shortest-x edge)
    best = None
    for i in range(len(ext)):
        p, q = np.array(ext[i]), np.array(ext[(i + 1) % len(ext)])
        if abs(p[0] - q[0]) < .3 and p[0] < 776.5 and abs(w_all_norm(p, q)[1]) < .3:
            best = (p, q)
    if best is not None and lod < 2:
        p, q = best                      # CCW ring: the west edge runs north -> south, normal out = west
        w = Wall(p, q, zg, zg + 8.0)     # the porch is the E-W arm: 8.0 m high
        cu = w.L / 2
        V0 = .15                               # door threshold on the terrace (v is from zg)
        Rw = min(.75, w.L / 2 - .5)
        dw = min(1.3, max(1.0, 2 * Rw - .25))
        # door leaf + fanlight, recessed
        m.panel("door", w, cu - dw / 2, V0, dw, 2.3, .03, WOOD)
        gw2 = min(.5, dw / 2 - .25)
        m.panel("glass", w, cu - gw2 - .1, V0 + 1.45, gw2, .75, .04, "#6d7d8a")
        m.panel("glass", w, cu + .1, V0 + 1.45, gw2, .75, .04, "#6d7d8a")
        if lod == 0:
            vs = V0 + 2.3
            # white arch surround
            _arch_band(m, w, cu, vs, Rw + .05, .24, 0, 180, 9, .06, trim_c)
            m.block("plaster", w, cu - Rw - .29, .75, .24, 2.3, .02, .09, trim_c)
            m.block("plaster", w, cu + Rw + .05, .75, .24, 2.3, .02, .09, trim_c)
            m.block("plaster", w, cu - .12, vs + Rw + .05, .24, .3, .02, .12, TRIM2)   # keystone
            # name plaque with two lines of gold letters
            l1, l2 = "СВ. ПРЕПОДОБНИ", "ПАИСИЙ ХИЛЕНДАРСКИ"
            h1 = .14
            wpl = max(sign_width(l1, h1), sign_width(l2, h1)) + .34
            vpl = vs + Rw + .62
            m.block("plastic", w, cu - wpl / 2, vpl, wpl, .62, .015, .06, PLATE)
            sign_text(m, w, cu - sign_width(l1, h1) / 2, vpl + .3, h1, l1, GOLD, n0=.06, n1=.1, lod=lod)
            sign_text(m, w, cu - sign_width(l2, h1) / 2, vpl + .07, h1, l2, GOLD, n0=.06, n1=.1, lod=lod)
            # round oculus above the plaque: breaks the tall blank porch wall
            vo = vpl + .62 + .62
            _arch_band(m, w, cu, vo, .34, .13, 0, 180, 8, .08, trim_c)
            _arch_band(m, w, cu, vo, .34, .13, 180, 360, 8, .08, trim_c)
            tri = []
            for i in range(12):
                a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
                tri += [w.at(cu, vo, .05),
                        w.at(cu + .3 * math.cos(a0), vo + .3 * math.sin(a0), .05),
                        w.at(cu + .3 * math.cos(a1), vo + .3 * math.sin(a1), .05)]
            m.tri("glass", np.array(tri), None, GLASS)
            # steps down to the ground
            for k in range(2):
                c0 = w.at(cu, 0, .22 + .34 * k)
                m.box("concrete", (c0[0], c0[1], zg + .11 - .075 * k),
                      (1.9 + .3 * k, .34, .09), rot=w.angle, color=STEP)


def w_all_norm(p, q):
    d = np.array(q) - np.array(p)
    L = math.hypot(*d) or 1e-9
    return np.array([d[1] / L, -d[0] / L])