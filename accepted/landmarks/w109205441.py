"""Национален център за социална рехабилитация (w109205441, ул. Кукуш 2).

A two-storey 1980s institutional block on a zigzag plan (two wings joined by a
short link): warm cream plaster over a grey plinth, a regular grid of white-frame
windows (1.5 x 1.6 m, sills 0.95 m above each floor line), white string course at
the floor split and a white cornice under the parapet. The entrance is on the
longest north face (towards Кукуш): two stone piers, a wide recessed glazing with
a central double door, a concrete canopy, and the centre's name on a white board
in dark-blue block letters. Flat bitumen roof with parapet, stair house and the
usual rooftop kit. The floor is nearly flush with the ground: a paved forecourt,
no steps. One flagpole by the forecourt.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, _tint, _weather
from parts.windows import window, GLASS
from parts.clutter import downpipe, wall_lamp, ac_unit
from parts.roofs import flat_roof, DECK

WALL = "#d5cfc1"          # grey-cream plaster, sun-faded (cooler than it looks on plan)
PLINTH = "#8f897a"        # grey stone base
TRIM = "#f1efe5"          # white string course, cornice, lintel heads, sign board
ROOF = DECK               # weathered grey bitumen
PAVE = "#a19b8f"          # concrete forecourt
DOORG = "#3b4a52"         # slate-blue door leaves
LETTER = "#274a78"        # dark blue sign letters
PIER = "#a39d8f"          # entrance piers, greyish
FLAG = ("#e8e6e0", "#2f7d52", "#b03a30")

WW, WH = 1.5, 1.6         # window size
SILL = .95                # above each floor line
OPEN_W, OPEN_H = 4.0, 2.6     # entrance glazing
NAME1 = "НАЦИОНАЛЕН ЦЕНТЪР"
NAME2 = "ЗА СОЦИАЛНА РЕХАБИЛИТАЦИЯ"

# ------------------------------------------------------------------ block letters
# Glyphs on a 5 x 7 unit grid (baseline y=0), stroke 1; standalone copy.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4.5, 5, 6.5), (1, 3.2, 4, 4.2), (1, 0, 5, 1), (4, 0.5, 5, 2.5)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(2, 0, 3, 7), [(1.8, 4.4), (0.2, 6.8), (0, 5.9), (1.5, 3.7)], [(1.5, 3.3), (0, 1.1), (0.2, 0.2), (1.8, 2.6)],
          [(3.2, 4.4), (4.8, 6.8), (5, 5.9), (3.5, 3.7)], [(3.5, 3.3), (5, 1.1), (4.8, 0.2), (3.2, 2.6)]],
    "З": [(1, 6, 5, 7), (4, 5, 5, 7), (2, 3, 4, 4), (4, 0, 5, 2), (1, 0, 4, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(1.4, 7), (0.1, 0), (1.4, 0), (2.6, 7)], (0.9, 6, 5, 7), (4, 0, 5, 7)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
    "Ч": [(0, 4, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Ш": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Ь": [(0, 0, 1, 7), (1, 6, 4, 7), (3, 3, 4, 5), (1, 3, 3, 4), (1, 0, 4, 1), (3, 1, 4, 3)],
    "Ю": [(0, 0, 1, 7), (0, 3, 1.6, 4), (2.6, 6, 5, 7), (2.6, 0, 3.6, 7), (4, 4.5, 5, 6.5), (4, 0.5, 5, 2.5), (2.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    " ": [],
}
ADV = 6.0


def sign_width(s, h):
    return sum(2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Flat block Cyrillic letters on a wall at offset n. u, v = lower-left."""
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
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (2.6 if ch == "." else ADV) * sc
    return x - u


def _flagpole(m, w, u, n, hgt):
    """Ground flagpole on the forecourt, tricolour hanging from the top."""
    p = w.at(u, 0, n)
    gz = ground(p[0], p[1])
    top = gz + hgt
    m.tube("metal", [(p[0], p[1], gz - .3), (p[0], p[1], top)], .045, 6, "#8f8c84")
    E = np.array([w.d[0], w.d[1], 0.])
    for k in range(3):
        za = top - .05 - .26 * k
        zb = za - .25
        m.quad("fabric", (p[0], p[1], za), (p[0] + E[0] * .85, p[1] + E[1] * .85, za - .05),
               (p[0] + E[0] * .85, p[1] + E[1] * .85, zb - .05), (p[0], p[1], zb), color=FLAG[k])


def _streaks(m, w, r, color, H, ops):
    """Long vertical rain streaks from the parapet down the wall: the tell-tale of an old
    institutional block. Never over an opening."""
    if w.L < 2. or H < 3.:
        return

    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h) for o in ops)
    for _ in range(r.randint(2, 5)):
        pw = r.uniform(.1, .26)
        hgt = r.uniform(1.2, min(3.6, H * .5))
        pu = r.uniform(.1, max(.2, w.L - .1 - pw))
        pv = H - hgt
        if hit(pu, pv, pw, hgt):
            continue
        m.panel("plaster", w, pu, pv, pw, hgt, .02, _tint(color, r.uniform(.76, .88)))


def _patches(m, w, r, color, ops, v0):
    """Broad sun-faded / re-plastered patches: a few large soft quads, never over an opening."""
    if w.L < 2.4 or w.H < 2.:
        return

    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h) for o in ops)
    for _ in range(r.randint(2, 4)):
        pw = r.uniform(1.2, 3.2)
        ph = r.uniform(.8, min(2.2, w.H - v0 - .8))
        pu = r.uniform(.2, max(.3, w.L - .2 - pw))
        pv = r.uniform(v0 + .3, max(v0 + .4, w.H - .6 - ph))
        if hit(pu, pv, pw, ph):
            continue
        m.quad("plaster", w.at(pu, pv, .025), w.at(pu + pw, pv, .025),
               w.at(pu + pw, pv + ph, .025), w.at(pu, pv + ph, .025),
               _tint(color, r.choice([.92, .95, 1.05, 1.07, .89])))


def _walls(b):
    """(edge record or None, Wall) for the outline; every Wall faces outwards."""
    R = _ccw(b.ring)
    E = {e["i"]: e for e in b.edges or []}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                        # floor line in wall coords
    H = z1 - z0
    n_ring = len(R)
    storey = (z1 - zg) / max(1, b.levels or 2)          # 3.75 m floor-to-floor

    if lod == 2:
        m.prism("flat", R, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = list(_walls(b))
    # the entrance wall: longest face towards the north (Кукуш street side)
    front_i = max((i for i, (e, w) in enumerate(ws)
                   if e is not None and e["party"] < .5 and (e["normal"] or [0, 0])[1] > .3),
                  key=lambda i: ws[i][1].L, default=None)
    if front_i is None:
        front_i = max(range(n_ring), key=lambda i: ws[i][1].L)
    fw = ws[front_i][1]
    uc = fw.L / 2
    r_ac = rng(b.id, "ac")             # placement rngs, independent of the lod draw order
    r_pipe = rng(b.id, "pipe")
    r_roof = rng(b.id, "roof")         # so the parapet colour matches across lods
    r_wall = rng(b.id, "wall")         # plaster patches: same on every run

    for i, (e, w) in enumerate(ws):
        if w.L < .4:
            continue
        party = e is not None and e["party"] > .5
        is_front = (i == front_i) and not party
        ops, wins = [], []
        if (not party) and w.L >= 1.2:
            nb = max(1, round(w.L / 3.2))
            s = w.L / nb
            ww = min(WW, s - 1.2)
            if ww >= .8:
                for f in range(max(1, b.levels or 2)):
                    for k in range(nb):
                        u = k * s + (s - ww) / 2
                        if u < .35 or u + ww > w.L - .35:
                            continue
                        if is_front and f == 0 and u < uc + OPEN_W / 2 + .2 and u + ww > uc - OPEN_W / 2 - .2:
                            continue                                  # entrance glazing zone
                        wins.append((u, v0 + f * storey + SILL, ww, WH))
                        if lod == 0:
                            ops.append(Opening(u, v0 + f * storey + SILL, ww, WH, .16))
        if is_front:
            ops.append(Opening(uc - OPEN_W / 2, v0, OPEN_W, OPEN_H, .22))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)

        for (u, sv, ww, wh) in wins:
            if lod == 0:
                style = "white" if r.random() < .82 else "brown"
                window(m, w, u, sv, ww, wh, 0, style, r, sill=r.random() < .85,
                       blind=r.random() < .2 and r.uniform(.15, .5))
                # little concrete lintel head over every window: the reference blocks carry one
                m.block("concrete", w, u - .07, sv + wh, ww + .14, .08, -.02, .05, _tint(TRIM, .96))
            else:
                m.panel("glass", w, u, sv, ww, wh, .02, GLASS)

        if lod == 0 and not party:
            # grey plinth, split around the entrance
            gaps = [(uc - OPEN_W / 2 - .55, uc + OPEN_W / 2 + .55)] if is_front else []
            segs, u = [], 0.0
            for (g0, g1) in sorted(gaps):
                if g0 > u:
                    segs.append((u, g0))
                u = max(u, g1)
            if u < w.L:
                segs.append((u, w.L))
            for (u0, u1) in segs:
                m.block("stone", w, u0, 0, u1 - u0, v0 + .55, 0, .05, PLINTH)
            # white string course at the floor split, split around the sign board
            sv = v0 + storey - .13
            segs = [(0.0, w.L)]
            if is_front:
                segs = [(0.0, uc - OPEN_W / 2 - .75), (uc + OPEN_W / 2 + .75, w.L)]
            for (u0, u1) in segs:
                if u1 - u0 > .3:
                    m.block("concrete", w, u0, sv, u1 - u0, .18, 0, .06, TRIM)
            # white cornice under the parapet
            m.block("concrete", w, 0, H - .30, w.L, .30, 0, .08, TRIM)
            _weather(m, w, r, wc, zg, tuple(ops))
            _streaks(m, w, r, wc, H, ops)
            _patches(m, w, r_wall, wc, tuple(ops), v0)
        if not party and w.L > 5:
            if r_pipe.random() < .6:
                downpipe(m, w, r_pipe.choice([.18, w.L - .28]), v0 + .1, H - .35, lod)
            if lod == 0 and not is_front:
                for (u, sv, ww, wh) in wins:            # a couple of AC units under upper windows
                    if sv > v0 + storey and r_ac.random() < .3:
                        ac_unit(m, w, u + ww / 2 - .4, sv - .78, r_ac, 0)

    # ---- entrance on the front wall: piers, recessed glazing, canopy, name board
    if lod <= 1:
        m.block("stone", fw, uc - OPEN_W / 2 - .45, v0, .45, OPEN_H + .02, 0, .12, PIER)
        m.block("stone", fw, uc + OPEN_W / 2, v0, .45, OPEN_H + .02, 0, .12, PIER)
        m.block("concrete", fw, uc - OPEN_W / 2 - .6, v0 + OPEN_H + .02, OPEN_W + 1.2, .22, 0, 1.25, "#b5b0a4")  # canopy
        if lod == 0:
            # recessed glazing: fixed sidelights + central double door + transom
            n = -.18
            m.panel("glass", fw, uc - OPEN_W / 2 + .06, v0 + .05, .72, OPEN_H - .35, n, GLASS)
            m.panel("glass", fw, uc + OPEN_W / 2 - .78, v0 + .05, .72, OPEN_H - .35, n, GLASS)
            m.panel("door", fw, uc - 1.16, v0, 1.12, .85, n, DOORG)
            m.panel("door", fw, uc + .04, v0, 1.12, .85, n, DOORG)
            m.panel("glass", fw, uc - 1.16, v0 + .95, 1.12, OPEN_H - 1.25, n, GLASS)
            m.panel("glass", fw, uc + .04, v0 + .95, 1.12, OPEN_H - 1.25, n, GLASS)
            m.panel("glass", fw, uc - OPEN_W / 2 + .06, v0 + OPEN_H - .28, OPEN_W - .12, .22, n, GLASS)
            for mu in (uc - 1.22, uc + 1.16, uc - .03, uc - OPEN_W / 2 + .02, uc + OPEN_W / 2 - .08):
                m.block("metal_dark", fw, mu, v0, .06, OPEN_H - .06, n - .02, n + .06, "#33383c")
            m.block("metal_dark", fw, uc - OPEN_W / 2 + .02, v0 + OPEN_H - .32, OPEN_W - .04, .05, n - .02, n + .06, "#33383c")
            for sx in (-.16, .10):
                m.block("metal", fw, uc + sx, v0 + 1.0, .05, .5, n - .06, n + .02, "#9a9da1")   # door pulls
            wall_lamp(m, fw, uc - OPEN_W / 2 - .28, v0 + 2.3, r, 0)
            wall_lamp(m, fw, uc + OPEN_W / 2 + .18, v0 + 2.3, r, 0)
        else:
            m.panel("glass", fw, uc - OPEN_W / 2 + .06, v0 + .05, OPEN_W - .12, OPEN_H - .1, .02, GLASS)
        # the name on a white board above the canopy
        bw = max(sign_width(NAME1, .24), sign_width(NAME2, .24)) + .4
        bv = v0 + OPEN_H + .82
        m.block("concrete", fw, uc - bw / 2, bv, bw, .95, 0, .07, TRIM)
        sign_text(m, fw, uc - sign_width(NAME1, .24) / 2, bv + .50, .24, NAME1, LETTER, .09)
        sign_text(m, fw, uc - sign_width(NAME2, .24) / 2, bv + .16, .24, NAME2, LETTER, .09)
        # paved forecourt, flagpole (floor is flush with the ground - no steps)
        if lod == 0:
            d = np.array([fw.d[0], fw.d[1]], float)
            nn = np.array([d[1], -d[0]])
            if nn @ np.array(fw.n[:2]) < 0:
                nn = -nn
            a = np.array(fw.p[:2], float)
            pad = Polygon([a + d * (uc - 4.6), a + d * (uc + 4.6),
                           a + d * (uc + 4.6) + nn * 4.0, a + d * (uc - 4.6) + nn * 4.0])
            m.drape("concrete", pad, .05, 4.0, PAVE)
            _flagpole(m, fw, uc - 4.6, 2.9, 5.5)

    # ---- flat roof: bitumen deck, parapet, stair house, rooftop kit
    flat_roof(m, b, z1, lod, r_roof, parapet=.5)
    if lod == 0:
        # repair patches on the deck: tarred-over seams and replaced felt, so the roof is not
        # one flat sheet (same rng stream as the parapet: deterministic)
        inner = Polygon(R).buffer(-1.8, join_style=2)
        if not inner.is_empty:
            x0, y0, x1, y1 = inner.bounds
            zz = z1 + .075
            for _ in range(r_roof.randint(3, 5)):
                cx, cy = r_roof.uniform(x0, x1), r_roof.uniform(y0, y1)
                pw, ph = r_roof.uniform(1.2, 2.8), r_roof.uniform(.9, 2.)
                cs = [(cx - pw / 2, cy - ph / 2), (cx + pw / 2, cy - ph / 2),
                      (cx + pw / 2, cy + ph / 2), (cx - pw / 2, cy + ph / 2)]
                if not all(inner.contains(Point(c)) for c in cs):
                    continue
                m.quad("roof_bitumen", (*cs[0], zz), (*cs[1], zz), (*cs[2], zz), (*cs[3], zz),
                       _tint(DECK, r_roof.choice([.82, .9, 1.18, 1.3])))