"""Златен век ("Golden Age") - the 31-storey tower on Златен рог / Кап. Тодор Ночев.

A modern curtain-wall tower of the early 2020s: a 46.4 x 25.7 m plate, 31 floors
of 2.88 m (89.3 m to the eaves). The skin is a champagne-bronze mullion grid over
blue-green glass: a two-storey glass lobby on a stone base course, a recessed
entrance portal with a bronze canopy on the Златен рог side (edge 3, the main
edge) and a smaller one on Кап. Тодор Ночев (edge 0), a bronze crown fascia and
parapet at the top carrying the name "ЗЛАТЕН ВЕК" in gold block letters facing
the street, and a set-back mechanical penthouse with a red aviation beacon on
the roof. Glass strips drift in tone floor by floor so the shaft glints unevenly
like real curtain wall.

The OSM outline carries party=1.0 on the SSW (edge 1) and ESE (edge 2) sides
because a two-storey construction shed on the neighbouring lot overlaps the
plate by ~0.2 m2 (measured against w1471131376) - the ways were unioned, the
walls do not touch (the same data artefact as r18092022 Splendid Palace). All
four sides are therefore glazed as one continuous curtain wall; the two party
sides get no doors, signs or clutter, only the grid.

Params: wall_color (glass), accent (mullion bronze), roof_color, sign.
"""
import math
import numpy as np
from ks import Wall

# ---- colours (muted; the gold is reserved for the sign)
GLASS = "#7d94a0"          # blue-green curtain glass, sky-reflecting
LOBBY = "#54626b"          # darker lobby glass
SPAND = "#5a5245"          # spandrel panels: dark bronze glass
FRAME = "#8d7752"          # champagne-bronze mullions
FRAMED = "#63543c"         # darker bronze: corner posts, parapet
COPING = "#9c8a64"         # parapet cap
BASE = "#7b776f"           # stone base course
CONC = "#a5a096"           # landing slabs
DOORGLASS = "#46545e"      # lobby doors
GOLD = "#c9a13f"           # the name sign
DECK = "#6b6862"           # roof bitumen deck
SIGN_TEXT = "ЗЛАТЕН ВЕК"

ST = 2.88                  # storey height, m
BASE_H = 1.05              # base course top (just above the ground-floor level)
PODIUM_FLOORS = 2          # lobby = two storeys
CROWN_H = 1.10             # parapet above the eaves
LH = 2.1                   # height of the crown letters


# ---------------------------------------------------------------- block letters
GL = {
    "З": [(.7, 6, 4.5, 7), (3.5, 5, 4.5, 6.4), (.7, 3.2, 4.5, 4.2), (3.5, .6, 4.5, 3.6), (.7, 0, 4.5, 1)],
    "Л": [(0, 6, 5, 7), [(0, 0), (1.2, 0), (1.2, 6), (.2, 6)], [(3.8, 0), (5, 0), (4.8, 6), (3.8, 6)]],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Е": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.2, 4), (0, 0, 5, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3.3, 4.3, 4.3), (4, .8, 5, 3.6), (1, 0, 4.3, 1)],
    "К": [(0, 0, 1, 7), [(1, 3.5), (1, 5.0), (5, 7), (5, 6)], [(1, 3.5), (1, 2.0), (5, 0), (5, 1)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Solid prism on the wall between offsets n0..n1 (same technique as r18092022)."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="metal", depth=.12):
    """Block Cyrillic letters standing on the wall at offset n, u, v = lower-left."""
    s = h / 7.0
    for ch in text:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += s * (3.0 if ch == " " else ADV)


def text_width(text, h):
    return sum(3.0 if c == " " else ADV for c in text) * h / 7.0


# ---------------------------------------------------------------- helpers
def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _dark(c, k):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * k * 255))) for v in _rgb(c))


def _face(m, w, i, mi, C):
    """One facade of the tower: base, lobby, shaft grid, crown, and the portals."""
    lod, L = C["lod"], w.L
    vg, vpod, ve = C["vg"], C["vpod"], C["ve"]
    glass, frame, framed = C["glass"], C["frame"], C["framed"]
    # ---- base course and lobby
    m.block("concrete", w, 0, 0, L, BASE_H, 0, .07, C["base"])
    m.panel("glass_curtain", w, 0, BASE_H, L, vpod - BASE_H, -.12, LOBBY)
    if not lod:
        n = max(2, round(L / 2.9))
        for k in range(1, n):
            m.block("metal", w, k * L / n - .07, BASE_H, .14, vpod - BASE_H, 0, .12, frame)
    m.block("metal", w, 0, vpod - .22, L, .22, 0, .12, frame)               # lobby head transom
    # ---- shaft: glass strips and spandrel bands, floor by floor
    nf = C["nf"]
    for f in range(nf):
        vf = vpod + f * ST
        m.panel("glass_curtain", w, 0, vf + .62, L, ST - .92, -.10,
                _dark(glass, .93 + .14 * ((f * 5 + int(L)) % 4) / 3))
        m.panel("metal", w, 0, vf - .30, L, .92, .05,
                _dark(C["spand"], .90 + .20 * ((f * 3 + int(L)) % 3) / 2))
    # ---- mullion grid and corner post
    sp = 1.55 if not lod else 3.10
    n = max(2, round(L / sp))
    for k in range(1, n):
        m.block("metal", w, k * L / n - .05, vpod, .10, ve - vpod, 0, .10, frame)
    m.block("metal_dark", w, -.07, vpod, .40, ve - vpod, -.12, .12, framed)
    # ---- crown: fascia, parapet, cap
    m.block("metal", w, 0, ve - .45, L, .45, 0, .09, frame)
    m.block("metal_dark", w, 0, ve, L, CROWN_H, -.30, .06, framed)
    m.block("metal", w, 0, ve + CROWN_H, L, .09, -.36, .12, COPING)
    # ---- entrance portal on the main edge (Златен рог)
    if i == mi:
        uc = L / 2
        for s in (-1, 1):
            m.block("metal_dark", w, uc + s * 3.65 - (.55 if s < 0 else 0), BASE_H, .55, vpod - BASE_H + .15, 0, .50, framed)
        m.block("metal_dark", w, uc - 3.95, vpod - .45, 7.9, .60, 0, .50, framed)
        for s in (-1, 1):
            m.panel("glass", w, uc + s * 1.16 - (1.10 if s < 0 else 0), BASE_H - .04, 1.10, 2.44, -.10, DOORGLASS)
        m.block("metal", w, uc - .06, BASE_H - .04, .12, 2.62, -.12, .02, frame)
        m.block("metal", w, uc - 4.5, vpod + .25, 9.0, .16, 0, 2.30, frame)          # canopy
        m.block("concrete", w, uc - 4.6, .45, 9.2, .58, 0, 1.70, CONC)               # landing
        # ---- the name in gold letters on the parapet
        if lod < 2:
            tw = text_width(C["text"], LH)
            m.block("metal_dark", w, uc - tw / 2 - .4, ve + CROWN_H + .09, tw + .8, .12, -.10, .10, framed)
            block_text(m, w, uc - tw / 2, ve + CROWN_H + .21, C["text"], LH, GOLD, n=-.07, mat="metal", depth=.14)
    # ---- smaller secondary entrance on Кап. Тодор Ночев (edge 0)
    elif i == 0:
        uc = L / 2
        for s in (-1, 1):
            m.panel("glass", w, uc + s * 1.16 - (1.10 if s < 0 else 0), BASE_H - .04, 1.10, 2.44, -.10, DOORGLASS)
        m.block("metal", w, uc - .06, BASE_H - .04, .12, 2.62, -.12, .02, frame)
        m.block("metal", w, uc - 3.0, vpod + .25, 6.0, .14, 0, 1.80, frame)
        m.block("concrete", w, uc - 3.2, .45, 6.4, .58, 0, 1.60, CONC)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    glass = P.get("wall_color") or GLASS
    frame = P.get("accent") or FRAME
    deckc = P.get("roof_color") or DECK
    me = b.main_edge()
    mi = me["i"] if me else 3
    vg = zg - z0                                   # ground-floor level in the wall frame
    vpod = vg + PODIUM_FLOORS * ST                 # top of the lobby
    ve = z1 - z0                                   # eaves
    walls = [Wall(p, q, z0, z1) for p, q in zip(ring, ring[1:] + ring[:1])]

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=glass)
        c = np.mean(ring, axis=0)
        a = math.degrees(math.atan2(*(np.array(ring[(mi + 1) % 4]) - np.array(ring[mi]))[::-1]))
        m.box("flat", (float(c[0]), float(c[1]), z1 + 1.5), (16, 9, 3.0), rot=a, color=framed_dark(frame))
        return

    C = dict(lod=lod, vg=vg, vpod=vpod, ve=ve, nf=int(round((ve - .3 - vpod) / ST)),
             glass=glass, frame=frame, framed=_dark(frame, .72), spand=SPAND, base=BASE,
             conc=CONC, text=P.get("sign") or SIGN_TEXT)
    for i, w in enumerate(walls):
        _face(m, w, i, mi, C)

    # ---- roof: deck, mechanical penthouse with louvres, beacon
    m.polygon("roof_bitumen", ring, z1 + .03, color=deckc)
    c = np.mean(ring, axis=0)
    p, q = np.array(ring[mi]), np.array(ring[(mi + 1) % 4])
    d = (q - p) / np.linalg.norm(q - p)
    a = math.degrees(math.atan2(d[1], d[0]))
    nrm = np.array([d[1], -d[0]])
    zph = z1 + 1.55
    m.box("metal", (float(c[0]), float(c[1]), zph), (16, 9, 3.1), rot=a, color=_dark(frame, .72))
    for s in (-1, 1):
        lc = c + nrm * s * 4.53
        for h in (.75, 1.60, 2.45):
            m.box("metal_dark", (float(lc[0]), float(lc[1]), z1 + h), (13.6, .10, .48), rot=a, color="#4a4438")
    bc = c + d * 7.4 + nrm * 3.9
    m.tube("metal_dark", [(float(bc[0]), float(bc[1]), z1 + 3.1), (float(bc[0]), float(bc[1]), z1 + 4.0)], .03, 4, "#4c4a45")
    m.box("light_red", (float(bc[0]), float(bc[1]), z1 + 4.12), (.17, .17, .17), rot=a, color="#c23a2c")
    return m


def framed_dark(c):
    return _dark(c, .72)