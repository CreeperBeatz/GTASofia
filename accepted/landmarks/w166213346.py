"""НЧ „Д-р Петър Берон - 1926“ (chitalishte, бул. Витоша 109, c17_07).

A four-storey chitalishte (reading-house / community centre) on an irregular
wedge footprint 34.5 x 26.8 m. No photo in the set, so it follows the Sofia
civic-building norm of the mid-20th century: four storeys under a flat roof with
a parapet, sun-faded ochre-cream plaster on a grey plinth, a white string course
between the floors and a cornice under the eaves; tall ground-floor openings
(two of them shops with fascia signs), rectangular windows 1.5 x 1.9 with sills
in a regular 3.4 m bay rhythm above; the main entrance on the north-east facade
(edge 4, бул. Витоша side being edge 5) with a stone surround, a small canopy
and steps, and the name in block letters on a dark fascia above it.
Ground floor 3.65 m, three upper floors 3.5 m, eaves 14.15 m above zg.

Params: wall_color, wall_color2, accent (fascia), roof_color, window (frame colour)."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from parts.windows import window
from parts.roofs import flat_roof
from parts.shops import shopfront
from parts.entrances import entrance

PLASTER = "#cfc1a2"        # sun-faded ochre-cream plaster
PLASTER2 = "#c2b493"
TRIM = "#e9e3d3"           # white string course / cornice
PLINTH = "#9b968a"         # grey plinth
GLASS = "#43505a"
SIGN_BG = "#33506b"        # dark blue fascia for the name
WHITE = "#efece2"

GF = 3.65                  # ground-floor height
UP = 3.5                   # upper floor height
EAVES = GF + 3 * UP        # 14.15 above zg

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Ч": [(0, 3.6, 1, 7), (4, 0, 5, 7), (1, 3.6, 4, 4.6)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Б": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.2, 4.2, 4.2), (1, 0, 5, 1), (4, .6, 5, 2.6)],
    "1": [(2, 0, 3, 7), (1.2, 5.6, 2.2, 6.8)],
    "9": [(0.5, 6, 4.5, 7), (4, 3.5, 5, 6.5), (0, 3.5, 1, 6.5), (0.5, 3.2, 4.5, 4.2), (4, 0.5, 5, 3.5), (0.5, 0, 4.5, 1)],
    "2": [(0.5, 6, 4.5, 7), (4, 4, 5, 6.5), (0.5, 3.2, 4.5, 4.2), (0, 0.5, 1, 3.5), (0.5, 0, 4.5, 1)],
    "6": [(0.5, 6, 4.5, 7), (0, 3.5, 1, 6.5), (0.5, 3.2, 4.5, 4.2), (0, 0.5, 1, 3.5), (0.5, 0, 4.5, 1), (4, 0.5, 5, 3.5)],
    "-": [(1, 3.2, 4, 4.2)],
    "„": [(0, 0, 0.55, 1.4), (0.95, 0, 1.5, 1.4)],
    "“": [(0, 5.5, 0.55, 6.9), (0.95, 5.5, 1.5, 6.9)],
}
ADV = 6.0
NAME = "НЧ „Д-Р ПЕТЪР БЕРОН“ - 1926"


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def sign_text(m, w, u, v, h, s, color, n=.04):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GLYPHS.get(ch)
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


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def build(b, m, lod, r, P):
    m.cover(b["id"])
    z0, zg = b.z0, b.zg
    vg = zg - z0                                   # ground-floor level on the wall
    ZE = zg + EAVES
    wall_c = P.get("wall_color") or PLASTER
    trim_c = P.get("wall_color2") or TRIM
    sign_c = P.get("accent") or SIGN_BG
    wstyle = P.get("window") or "white"
    R = b.ring

    if lod == 2:
        m.prism("flat", [tuple(p) for p in R], z0, ZE, top=True, color=wall_c)
        return

    E = {e["i"]: e for e in b.edges}
    pois = b.pois or []
    # shops / entrance positions per edge (u along the wall)
    special = {}
    for p in pois:
        special.setdefault(p["edge"], []).append(("shop", p["at"], p.get("name")))
    ents = [e["at"] for e in b.entrances if e["kind"] in ("main", "yes")]

    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, ZE)
        if w.L < 1.2:
            continue
        col = _tint(wall_c, .97 + .06 * rng(b.id, "wall", i).random())
        n = max(1, round(w.L / 3.4))
        s = w.L / n
        # ---- ground-floor bay plan: shops, entrance, else windows
        gf_skip = []
        if i in special:
            for kind, at, name in special[i]:
                k = min(n - 1, max(0, int(at / s)))
                gf_skip.append(k)
                if lod == 0:
                    shopfront(m, w, k * s + .12, (k + 1) * s - .12, vg, min(GF, 3.3), lod, r, name=name)
                else:
                    m.panel("glass_shop", w, k * s + .3, vg + .5, s - .6, 2.2, .03, "#46565f")
        if i == 4 and ents:
            for at in ents:
                k = min(n - 1, max(0, round(at / s - .5)))
                gf_skip.append(k)
                if lod == 0:
                    entrance(m, w, (k + .5) * s, vg, lod, "brick", r)
                else:
                    m.panel("door", w, (k + .5) * s - .6, vg, 1.2, 2.2, .03, "#5a4a3c")
        # ---- openings
        ops, kinds = [], []
        for f in range(4):
            v0 = vg + (0 if f == 0 else GF + (f - 1) * UP) + (0.8 if f == 0 else 0.9)
            wh = 2.5 if f == 0 else 1.9
            ww = 1.8 if f == 0 else 1.5
            for k in range(n):
                if f == 0 and k in gf_skip:
                    continue
                if w.L < 2.0:
                    break
                ops.append(Opening((k + .5) * s - ww / 2, v0, ww, wh))
                kinds.append((f, k))
        cut = m.wall("plaster", w, ops, color=col)
        # inner/back face so the wall reads solid from inside the court
        if lod == 0:
            for op, (f, k) in zip(cut, kinds):
                window(m, w, op.u, op.v, op.w, op.h, lod, r.choice(("white", "brown") if wstyle == "white" else (wstyle, wstyle)), r, sill=True)
        else:
            for op in cut:
                m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        # ---- plinth, string courses, cornice
        m.block("plaster", w, 0, 0, w.L, vg + .35, 0, .10, PLINTH)
        for f in (1, 2, 3):
            m.block("plaster", w, 0, vg + GF + (f - 1) * UP - .14, w.L, .22, 0, .07, trim_c)
        m.block("plaster", w, 0, ZE - z0 - .5, w.L, .3, 0, .12, trim_c)
        # ---- name sign over the main entrance
        if i == 4 and lod == 0 and ents:
            at = ents[0]
            bw = sign_width(NAME, .5) + 1.4
            u0 = min(max(at - bw / 2, .3), w.L - bw - .3)
            m.block("flat", w, u0, vg + 3.0, bw, 1.0, .04, .30, sign_c)
            sign_text(m, w, u0 + .7, vg + 3.25, .5, NAME, WHITE, n=.32)

    flat_roof(m, b, ZE, lod, r, parapet=.75, color=P.get("roof_color") or "#8b877e")