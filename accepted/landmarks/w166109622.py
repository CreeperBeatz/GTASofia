"""Посолство на Република Йемен, бул. Андрей Сахаров 50, София.

No photo of the building itself exists, so this follows what such embassies on
Andrei Sakharov bulvar are: a two-storey (7.5 m) gated villa on an irregular
38.5 x 25 m lot - ivory sun-faded plaster, a low terracotta hip roof with wide
eaves, a stone plinth and eaves cornice, two floors of tall 1.5 m windows with
white frames and sills, and a modest entrance: a half-round-arched portal risalit
a little proud of the facade with a dark double door, steps, gold block letters
and two Yemen flags (red/white/black) on poles.

Visible parts (metres, from the OSM ring and the street scene):
  - walls to eaves zg+5.6, hip ridge zg+7.5 (= OSM height), overhang 0.45;
  - plaster #e4dcc8, roof tiles #a3523c, plinth/cornices #cfc7b4 / #a89f8d;
  - windows 1.5 x 1.9 (floor 0, sill zg+0.9) and 1.5 x 1.7 (floor 1, sill zg+3.6);
  - portal risalit 4.2 wide, 0.8 proud, to the eaves, with its own cornice.

Params: wall_color, roof_color.
"""
import math
import numpy as np
import shapely
from ks import Wall, Opening, ground, rng
from parts.windows import window as _win, _style as _style_of, STYLES as _ST, BLIND_COLS as _BC

PLASTER = "#e4dcc8"      # ivory sun-faded plaster
PLASTER2 = "#d9d2bf"     # shade tone (portal returns)
PATCH = ("#efe8d5", "#d6ceb9", "#ece2cb", "#d3cbb7")   # faint plaster tone patches
GTONE = ("#6c7f90", "#5e7386", "#78899a", "#66798a", "#55697a")  # glass tints per bay
STONE = "#cfc7b4"        # cornices, sills, string course
PLINTH = "#a89f8d"       # ground band
ROOF = "#a26b52"         # weathered terracotta hip roof, dusty not saturated
DARK = "#33302a"         # door leaves
GLASS = "#6c7f90"        # same glass as parts.windows, so lods match
GOLD = "#c8a13a"         # lettering
METAL = "#4a4f52"        # flag poles
FLAG_R, FLAG_W, FLAG_B = "#c8102e", "#f2f2f0", "#20201e"   # Yemen stripes

EAVES = 5.6              # wall top above zg
RISE = 1.9               # hip rise above eaves (ridge = OSM z1)
OVER = 0.45              # roof overhang
HW = 13.0                # hip slope run (> half width: true ridge line, no plateau)
NP = 0.8                 # portal risalit protrusion
PW = 4.2                 # portal risalit width
WW, WH0, WH1 = 1.5, 1.9, 1.7          # window width / heights
SILL0, SILL1 = 0.9, 3.6               # window sills above zg


# ---- block letters (copy of the rectorate landmark's, plus the glyph for П)
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3.2, 4.5, 4.2), (1, 0, 5, 1)],
    "Й": [(0, 0, 1, 5.8), (4, 0, 5, 5.8), (1, 2.6, 4, 3.6),
          (1.5, 6.2, 2.2, 6.9), (2.8, 6.2, 3.5, 6.9)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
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


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                q = st if isinstance(st, list) else [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


def flag(m, x, y, zb, tx, ty):
    """Yemen flag hanging from a pole top: three stripes, 1.5 x 1.0, plane
    along the wall tangent (tx,ty)."""
    for za, zb2, c in ((zb - .34, zb, FLAG_R), (zb - .67, zb - .34, FLAG_W), (zb - 1.0, zb - .67, FLAG_B)):
        q = [(x, y, zb2), (x, y, za), (x + tx, y + ty, za), (x + tx, y + ty, zb2)]
        m.quad("flat", *q, c)
        m.quad("flat", *q[::-1], c)          # both windings: fly-out side differs


# ---- the build
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ZE = zg + EAVES
    PLASTER_C = P.get("wall_color") or PLASTER
    ROOF_C = P.get("roof_color") or ROOF
    ring = [tuple(p[:2]) for p in b.ring]
    R = shapely.Polygon(ring)
    n = len(ring)
    front = max(range(n), key=lambda i: b.edges[i]["len"])       # бул. side

    if lod == 2:
        m.prism("flat", ring, z0, ZE, color=PLASTER_C)
        Rp = R.buffer(OVER, join_style=1, resolution=2)
        shapely.prepare(Rp.boundary)
        z = lambda xs, ys: ZE + RISE * np.minimum(1.0, shapely.distance(Rp.boundary, shapely.points(xs, ys)) / HW)
        m.polygon("flat", list(Rp.exterior.coords)[:-1], z, color=ROOF_C)
        return

    # --- nave walls with the two-storey window grid
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        w = Wall(p, q, z0, ZE)
        L = w.L
        if L < 0.3:
            continue
        win = []
        us = []
        if L > 2.2:
            nb = max(1, round(L / 3.4))
            for j in range(nb):
                u = (j + .5) * L / nb
                if u < 1.1 or u > L - 1.1:
                    continue
                if i == front and abs(u - L / 2) < PW / 2 + .8:
                    continue                                    # entrance risalit
                us.append(u)
                for fl, (sv, wh) in enumerate(((SILL0, WH0), (SILL1, WH1))):
                    win.append((u, (zg - z0) + sv, wh, fl))
        ops = [Opening(u, v, WW, h, .16) for u, v, h, _ in win]
        m.wall("plaster", w, ops, color=PLASTER_C)
        # one frame style per floor per wall (varied, not confetti), then per-bay
        # glass tint / sill / blind so no two openings read identical
        fstyle = {fl: _style_of(rng(b.id, "wst", i), "white") for fl in (0, 1)}
        if lod == 0:
            for u, v, h, fl in win:
                st = fstyle[fl]
                f = _ST[st]["f"]
                rb = rng(b.id, "wb", i, round(u, 2), fl)
                _win(m, w, u, v, WW, h, 0, st, rb, sill=rb.random() < .85, blind=False)
                # tinted glass 2 cm in front of the part's pane (vents hide behind)
                m.panel("glass", w, u + f + .005, v + f + .005, WW - 2 * f - .01, h - 2 * f - .01,
                        -.03, rb.choice(GTONE))
                if rb.random() < .22:                           # half-lowered roller blind
                    bh = (h - 2 * f) * min(.6, max(.08, .12 + .4 * rb.random()))
                    m.panel("fabric", w, u + f + .005, v + h - f - .005 - bh, WW - 2 * f - .01, bh,
                            -.01, rb.choice(_BC))
            if len(us) > 1:                                     # faint plaster tone patches
                rp = rng(b.id, "patch", i)
                for a, bb in zip(us, us[1:]):
                    if rp.random() < .5:
                        uc = (a + bb) / 2
                        m.panel("plaster", w, uc - .65, (zg - z0) + .75, 1.3, (ZE - z0) - 1.3,
                                .025, rp.choice(PATCH))
        else:
            for u, v, h, _ in win:
                m.panel("glass", w, u, v, WW, h, .02, GLASS)
        m.block("concrete", w, 0, 0, L, (zg - z0) + .5, 0, .14, PLINTH)                      # plinth
        if L > 2.2:
            m.block("concrete", w, 0, (zg - z0) + SILL1 - .18, L, .12, 0, .09, STONE)        # string course
        m.block("concrete", w, 0, ZE - z0 - .3, L, .3, 0, .2, STONE)                         # eaves cornice

    # --- hip roof: distance tent over the buffered ring
    Rp = R.buffer(OVER, join_style=1, resolution=6)
    shapely.prepare(Rp.boundary)
    zfun = lambda xs, ys: ZE + RISE * np.minimum(1.0, shapely.distance(Rp.boundary, shapely.points(xs, ys)) / HW)
    m.polygon("roof_tile", list(Rp.exterior.coords)[:-1], zfun, color=ROOF_C)

    # --- entrance: proud risalit, dark double door, steps, gold letters, flags
    fw = Wall(ring[front], ring[(front + 1) % n], z0, ZE)
    uc = fw.L / 2
    gv = float(ground(*((ring[front][0] + ring[(front + 1) % n][0]) / 2,
                        (ring[front][1] + ring[(front + 1) % n][1]) / 2)))
    gz = gv - z0
    m.block("plaster", fw, uc - PW / 2, 0, PW, ZE - z0, 0, NP, PLASTER_C)
    m.block("concrete", fw, uc - PW / 2 - .3, ZE - z0 - .35, PW + .6, .35, 0, NP + .22, STONE)
    dw, dh = 2.0, 2.4
    for s in (-1, 1):                                    # double leaves, shadow gap
        m.panel("door", fw, uc + .02 if s > 0 else uc - dw / 2, gz + .02,
                dw / 2 - .02, dh, NP + .03, DARK)
    for s in (-1, 1):                                     # stone door surround
        m.block("concrete", fw, uc + s * (dw / 2 + .11) - .09, gz, .18, dh + .15, NP, NP + .12, STONE)
    m.block("concrete", fw, uc - dw / 2 - .2, gz + dh + .02, dw + .4, .16, NP, NP + .12, STONE)
    if lod == 0:
        for txt, vl in (("ПОСОЛСТВО", gz + 4.45), ("НА ЙЕМЕН", gz + 3.75)):
            block_text(m, fw, uc - text_width(txt, .5) / 2, vl, txt, .5, GOLD, NP + .02, depth=.10)
    gZ = zg - z0                                         # floor line, relative to wall base
    k = max(1, int(round((gZ - gz) / .16)))
    for s in range(k):                                   # steps down to the pavement
        top = gZ - s * (gZ - gz) / k
        m.block("concrete", fw, uc - 1.4, gz - .02, 2.8, max(.02, top - gz), NP, NP + .4 * (s + 1), STONE)
    for s in (-1, 1):                                    # flag poles + Yemen flags
        px, py, _z = fw.at(uc + s * (PW / 2 + 1.2), 0, .35)
        m.tube("metal_dark", [(px, py, gv), (px, py, gv + 6.2)], [.045, .04], sides=6, color=METAL)
        tx, ty = fw.d[0] * s, fw.d[1] * s                     # flags fly outward
        flag(m, px, py, gv + 6.1, tx * 1.5, ty * 1.5)