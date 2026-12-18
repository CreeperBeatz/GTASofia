"""Национална спортна академия „Васил Левски" (National Sports Academy), Studentski grad.

The academy's main building on the sloped Studentski-campus plateau: a long, low
three-storey institutional block (the mapped ring, ~975 m of facades around two
courtyards) from the late 1950s / early 1960s - faded cream plaster, a regular
3.2 m bay of white-framed windows, a darker concrete plinth / podium band where
the ground falls away to the south-east, flat roof with a low parapet.

Visible parts:
  - cream plaster facade, one wall per outline edge, regular window grid
    (3 storeys of 3.0 m, sill 0.9 m, windows 1.6 x 1.7 m), thin trim band at the
    eaves and at every floor line;
  - the podium band: where the terrain is below the first-floor level the lower
    part of the facade is board-marked concrete (retaining base) with a cornice
    ledge at the top and a small door with a stoop at the bottom;
  - the main entrance on the EAST facade (edge 19, towards the rectorate / the
    service road): a projecting portal of two piers and a beam carrying the dark
    block letters "НАЦИОНАЛНА СПОРТНА АКАДЕМИЯ „ВАСИЛ ЛЕВСКИ"", a thin canopy and
    glazed doors in the podium;
  - faculty doors (Треньорски факултет, edge 15) as plain glass doors in the podium;
  - flat roof: bitumen deck, gravel margin, 0.5 m parapet, one stair house.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, ground, rng
from parts.windows import window, facade, GLASS
from parts.roofs import flat_roof

# ---- colours (sun-faded cream plaster, concrete podium, dark letters)
WALL = "#cfc6ae"          # faded cream plaster
TRIM = "#c1b79d"          # floor bands / cornices
POD = "#a49e90"           # concrete podium / plinth
POD2 = "#948e80"          # podium joints
CONC = "#b6b1a6"          # steps, canopy, stoops
LETTER = "#33424e"        # dark blue-grey name letters
GLASSD = "#3c4854"        # door glass
MULL = "#767b81"          # mullions
CAP = "#b3ac9c"           # wall top / parapet face

FLOORS = 3
STOREY = 3.0
BAY = 3.2
WW, WH = 1.6, 1.7
MAIN_EDGE = 19            # long east facade with the rectorate
FACULTY = (15,)           # Треньорски факултет
PODIUM_MIN = 0.5          # drop below first-floor level that starts the podium band

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "Ц": [(0, 0, 1, 7), (3.2, 0, 4.2, 7), (0, 0, 4.2, 1), (3.7, -1.5, 4.7, 0.3)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.6, 6.8), (1.4, 6.8), (2.8, 2.8), (2.0, 2.8)],
          [(3.6, 6.8), (4.4, 6.8), (3.0, 2.8), (2.2, 2.8)]],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (4, 4, 5, 6), (1, 3, 4, 4), (0, 4, 1, 6),
          [(1.5, 3), (2.5, 3), (1.2, 0), (0.2, 0)]],
    "У": [[(0.2, 6.8), (1.0, 6.8), (3.0, 2.8), (2.2, 2.8)],
          [(4.0, 6.8), (4.8, 6.8), (2.4, 0.2), (1.6, 0.2)]],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "З": [(0.5, 6, 4.5, 7), (4, 3.6, 5, 6), (1, 3, 4.5, 4), (0.5, 0, 4.5, 1), (4, 1, 5, 3.6)],
    "„": [(0, 0, 0.55, 1.4), (0.95, 0, 1.5, 1.4)],
    "“": [(0, 5.5, 0.55, 6.9), (0.95, 5.5, 1.5, 6.9)],
}
ADV = 7.0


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
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- helpers
def walls(b):
    """(edge record or None, Wall) for the outline and the courtyards."""
    R = [tuple(p[:2]) for p in b.ring]
    E = {e["i"]: e for e in b.edges}
    out = []
    for i in range(len(R)):
        out.append((E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)))
    for h in b.holes or []:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)):
            out.append((None, Wall(h[i], h[(i + 1) % len(h)], b.z0, b.z1)))
    return out


def podium(m, w, gv, drop, lod):
    """Concrete retaining band from local ground up to the first-floor level."""
    if drop < PODIUM_MIN:
        return
    v0, v1 = gv, gv + drop
    m.block("concrete", w, 0, v0, w.L, drop, 0, .10, POD)
    m.block("concrete", w, 0, v1 - .22, w.L, .22, 0, .16, CAP)          # cornice ledge
    u = 3.0
    while u < w.L - 1.0:                                                # expansion joints
        m.panel("concrete", w, u, v0 + .1, .07, drop - .4, .105, POD2)
        u += 6.0


def pod_door(m, w, uc, gv):
    """Small door with a stoop at the bottom of the podium (lower-level entrance)."""
    m.block("concrete", w, uc - 1.5, gv - .02, 3.0, .30, .10, 1.1, CONC)
    m.block("concrete", w, uc - 1.2, gv + .28, 2.4, .12, .10, .7, CONC)
    m.panel("door", w, uc - .75, gv + .05, 1.5, 2.2, .115, GLASSD)
    m.block("metal_dark", w, uc - .85, gv + .05, .1, 2.3, .10, .16, MULL)
    m.block("metal_dark", w, uc + .75, gv + .05, .1, 2.3, .10, .16, MULL)
    m.block("metal_dark", w, uc - .85, gv + 2.25, 1.7, .1, .10, .16, MULL)


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    g0 = zg - z0                                    # first-floor level in wall coords
    color = P.get("wall_color") or WALL
    roof_c = P.get("roof_color")
    main = P.get("accent")

    if lod == 2:
        ring = [tuple(p[:2]) for p in b.ring]
        m.prism("flat", ring, z0, z1, [tuple(tuple(p[:2]) for p in h) for h in b.holes or []],
                top=True, color=color)
        return

    ws = walls(b)
    full = {MAIN_EDGE} | {e["i"] for e in b.edges if e.get("road") and e.get("road_dist", 99) <= 25}
    for hi, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        p, q = w.p, w.q
        g = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        gv = g - z0
        drop = zg - g
        outer = e is not None
        i = e["i"] if e else -1
        n = max(1, round(w.L / BAY))
        s = w.L / n
        skip = None
        if outer and i == MAIN_EDGE:
            u0, u1 = w.L / 2 - 6.2, w.L / 2 + 6.2
            skip = (lambda a, bb, u0=u0, u1=u1, s=s: u0 < bb * s + s / 2 < u1)
        lod_f = 0 if (outer and i in full) else 1
        facade(m, w, lod_f if lod == 0 else 1, r, "plaster", color, FLOORS, n, STOREY, g0,
               ww=min(WW, s - .4), wh=WH, sillh=.9, style="white", skip=skip)
        if lod:
            continue
        podium(m, w, gv, drop, lod)
        for f in range(1, FLOORS):                                  # floor trim bands
            m.block("plaster", w, 0, g0 + f * STOREY - .35, w.L, .30, 0, .12, TRIM)
        m.block("plaster", w, 0, w.H - .55, w.L, .50, 0, .14, TRIM)  # eaves band
        if not outer:
            continue
        # ---- faculty door in the podium
        if i in FACULTY and drop >= PODIUM_MIN:
            pod_door(m, w, 22.1, gv)
        # ---- main entrance portal on the east facade
        if i == MAIN_EDGE:
            uc = w.L / 2
            gv2 = gv
            top = min(gv2 + 9.3, w.H - .35)
            for du in (-5.6, 5.6):
                m.block("plaster", w, uc + du - .55, gv2 - .0, 1.1, top - gv2, 0, .5, TRIM)
            m.block("plaster", w, uc - 6.6, top - 1.8, 13.2, 1.8, 0, .55, TRIM)
            m.block("plaster", w, uc - 6.8, top - .18, 13.6, .18, 0, .62, TRIM)
            m.block("concrete", w, uc - 4.8, gv2 + 3.15, 9.6, .22, 0, 2.5, CONC)   # canopy
            for du in (-4.4, 4.4):
                m.tube("metal_dark", [w.at(uc + du, gv2 + 3.15, 2.3), w.at(uc + du, top - 1.8, .55)],
                       .05, sides=6, color=MULL)
            # glazed doors set into the podium between the piers
            m.panel("glass_shop", w, uc - 1.9, gv2 + .05, 3.8, 2.5, .12, GLASSD)
            for du in (-1.9, -.65, .65, 1.9):
                m.block("metal_dark", w, uc + du - .05, gv2 + .05, .1, 2.5, .10, .18, MULL)
            m.block("metal_dark", w, uc - 1.95, gv2 + 2.55, 3.9, .1, .10, .18, MULL)
            m.block("concrete", w, uc - 2.6, gv2 - .02, 5.2, .30, .10, 1.2, CONC)   # stoop
            # the name, in two lines on the beam
            t1 = "НАЦИОНАЛНА СПОРТНА АКАДЕМИЯ"
            t2 = "„ВАСИЛ ЛЕВСКИ“"
            h = .44
            w1 = text_width(t1, h)
            w2 = text_width(t2, h)
            block_text(m, w, uc - w1 / 2, top - .83, t1, h, LETTER, .57, depth=.07)
            block_text(m, w, uc - w2 / 2, top - 1.41, t2, h, LETTER, .57, depth=.07)

    flat_roof(m, b, z1, lod, r, parapet=.5, color=roof_c)