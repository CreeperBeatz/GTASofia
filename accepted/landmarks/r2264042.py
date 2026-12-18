"""Университет за национално и световно стопанство (UNSS), Studentski grad.

The main building of the economic university on the sloped Studentski-campus
plateau: a long six-storey institutional slab (~1.1 km of facades around two
courtyards) with a narrow tower-like wing at the north end. Late-1960s / 70s
socialist modernist: pale warm-grey plaster, a regular 3.6 m bay of brown
aluminium windows, strong floor trim bands, a concrete podium / retaining band
where the ground falls away to the east and south-east (up to 5.5 m below the
first floor), flat roof with a low parapet.

Visible parts:
  - pale plaster facade, one wall per outline edge, regular window grid
    (6 storeys of 3.65 m, sill 0.9 m, windows 1.9 x 1.8 m, brown aluminium),
    a trim band at every floor line and at the eaves;
  - the podium band: where the terrain is below the first-floor level the lower
    part of the facade is board-marked concrete (retaining base) with a cornice
    ledge at the top and expansion joints; where the ground is level a thin
    concrete plinth instead;
  - the main entrance on the WEST face of the north wing (edge 4, towards the
    forecourt): a projecting portal of two piers and a deep beam carrying the
    block letters "УНИВЕРСИТЕТ ЗА НАЦИОНАЛНО / И СВЕТОВНО СТОПАНСТВО", a wide
    canopy on two struts, glazed doors and a flight of steps down to the yard;
  - Банка ДСК (edge 26, mapped POI) as an aluminium shopfront with a light-box
    fascia sign; four side entrances as panel doors with steps / ramps;
  - the lower-level entrance on the east facade (edge 42) as a door with a stoop
    at the bottom of the podium;
  - flat roof: bitumen deck, gravel margin, 0.5 m parapet, stair house, vents.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, ground
from parts.windows import facade
from parts.roofs import flat_roof
from parts.entrances import entrance
from parts.shops import shopfront

# ---- colours (pale warm-grey plaster, concrete podium, dark letters)
WALL = "#d9d6cb"          # pale warm-grey plaster
TRIM = "#c7c3b4"          # floor bands / cornices / portal
POD = "#9d998d"           # concrete podium / plinth
POD2 = "#8d897d"          # podium joints
CONC = "#b6b1a6"          # steps, canopy, stoops
LETTER = "#2f3e4e"        # dark blue name letters
GLASSD = "#3c4854"        # door glass
MULL = "#767b81"          # mullions
CAP = "#b3ac9c"           # wall top / parapet face

FLOORS = 6
STOREY = 3.65
BAY = 3.6
WW, WH = 1.9, 1.8
MAIN_EDGE = 4             # west face of the north wing: the main portal
BANK_EDGE, BANK_U = 26, 53.58      # Банка ДСК on the long west facade
PODIUM_MIN = 0.5          # drop below first-floor level that starts the podium band
PORT_UC = 17.0            # main portal centre on edge 4 (the mapped door is at the end)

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
    v0, v1 = gv - .25, gv + drop               # .25 buried so the base never floats
    m.block("concrete", w, 0, v0, w.L, v1 - v0, 0, .10, POD)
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


def portal_mass(m, w, g0, color):
    """lod-1 massing of the main portal: piers, beam, canopy, dark door band.
    The entrance must still read as an entrance from the background lod."""
    uc = PORT_UC
    for du in (-4.9, 4.9):
        m.block("plaster", w, uc + du - .6, g0 - 2.6, 1.2, 10.4, 0, .45, TRIM)
    m.block("plaster", w, uc - 6.2, g0 + 5.6, 12.4, 2.2, 0, .5, TRIM)
    m.block("concrete", w, uc - 5.8, g0 + 2.9, 11.6, .18, 0, 2.2, CONC)
    m.panel("glass_shop", w, uc - 4.3, g0 + .05, 8.6, 2.85, .03, GLASSD)   # loggia glazing
    m.panel("glass_shop", w, uc - 4.3, g0 + 3.08, 8.6, 2.52, .03, GLASSD)
    m.panel("glass_shop", w, uc - 2.1, g0 + .05, 4.2, 2.6, .12, GLASSD)


def main_steps(m, w, uc, g0, z0):
    """Flight of steps from the portal doors down to the forecourt ground."""
    pt = w.at(uc, g0, 0)
    d = (z0 + g0) - ground(pt[0], pt[1])
    if d < .3:
        return
    n = max(4, min(14, round(d / .17)))
    rr, tread = d / n, .30
    for i in range(n):
        m.block("concrete", w, uc - 2.3, g0 - (i + 1) * rr, 4.6, rr, i * tread, (i + 1) * tread, CONC)
    for s in (-1, 1):
        m.tube("rail", [w.at(uc + s * 2.25, g0 + .92, .10), w.at(uc + s * 2.25, g0 - d + .92, n * tread - .08)],
               .022, 4, "#70747a")


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    g0 = zg - z0                                    # first-floor level in wall coords
    color = P.get("wall_color") or WALL
    roof_c = P.get("roof_color")

    if lod == 2:
        ring = [tuple(p[:2]) for p in b.ring]
        m.prism("flat", ring, z0, z1, [tuple(tuple(p[:2]) for p in h) for h in b.holes or []],
                top=True, color=color)
        return

    ws = walls(b)
    full = {MAIN_EDGE, BANK_EDGE} | {e["i"] for e in b.edges if e.get("road") and e.get("road_dist", 99) <= 25}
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
        # ---- blank the bays behind the portal / the bank / a side entrance
        skips = []
        if outer and i == MAIN_EDGE:
            skips.append(lambda a, bb, s=s: abs(bb * s + s / 2 - PORT_UC) < 5.9)
        if outer and i == BANK_EDGE:
            skips.append(lambda a, bb, s=s: a == 0 and abs(bb * s + s / 2 - BANK_U) < 6.1)
            skips.append(lambda a, bb, s=s: a == 0 and abs(bb * s + s / 2 - 31.95) < 2.0)
        skip = (lambda a, bb, L=skips: any(f(a, bb) for f in L)) if skips else None
        lod_f = 0 if (outer and i in full) else 1
        facade(m, w, lod_f if lod == 0 else 1, r, "plaster", color, FLOORS, n, STOREY, g0,
               ww=min(WW, s - .4), wh=WH, sillh=.9, style="brown", skip=skip)
        if outer and i == MAIN_EDGE and lod:
            portal_mass(m, w, g0, color)
        if lod:
            continue
        if drop >= PODIUM_MIN:
            podium(m, w, gv, drop, lod)
        else:
            m.block("concrete", w, 0, gv - .25, w.L, .58, 0, .06, POD)  # thin plinth at ground level
        for f in range(1, FLOORS):                                  # floor trim bands
            m.block("plaster", w, 0, g0 + f * STOREY - .35, w.L, .30, 0, .12, TRIM)
        m.block("plaster", w, 0, w.H - .55, w.L, .50, 0, .14, TRIM)  # eaves band
        if not outer:
            continue
        # ---- side entrances (mapped): panel doors with steps / ramps down
        if i == 26:
            entrance(m, w, 31.95, g0, 0, "panel", r)
        elif i == 28:
            entrance(m, w, min(7.52, w.L - 1.5), g0, 0, "panel", r)
        elif i == 30:
            entrance(m, w, min(3.36, w.L - 1.5), g0, 0, "panel", r)
        elif i == 12:
            entrance(m, w, min(2.89, w.L - 1.5), g0, 0, "panel", r)
        # ---- the lower-level entrance on the east facade: door at the podium base
        if i == 42 and drop >= 2.5:
            pt = w.at(38.11, 0, 0)
            pod_door(m, w, 38.11, ground(pt[0], pt[1]) - z0)
        # ---- Банка ДСК shopfront on the west facade
        if i == BANK_EDGE:
            shopfront(m, w, BANK_U - 4.5, BANK_U + 4.5, g0 + .02, 3.15, 0, r,
                      name="Банка ДСК", kind="amenity=bank")
        # ---- main entrance portal on the west face of the north wing
        if i == MAIN_EDGE:
            uc = PORT_UC
            gv2 = min(gv, ground(w.at(uc - 5, 0, 0)[0], w.at(uc - 5, 0, 0)[1]) - z0,
                      ground(w.at(uc + 5, 0, 0)[0], w.at(uc + 5, 0, 0)[1]) - z0)
            top = min(gv2 + 9.6, w.H - .35)
            for du in (-4.9, 4.9):                                     # piers
                m.block("plaster", w, uc + du - .6, gv2 - .3, 1.2, top - gv2 + .3, 0, .45, TRIM)
            m.block("plaster", w, uc - 6.2, top - 2.2, 12.4, 2.2, 0, .5, TRIM)
            m.block("plaster", w, uc - 6.4, top - .18, 12.8, .18, 0, .58, TRIM)   # beam cap
            m.block("concrete", w, uc - 5.8, g0 + 2.9, 11.6, .18, 0, 2.2, CONC)   # canopy
            for du in (-4.6, 4.6):                                     # canopy struts
                m.tube("metal_dark", [w.at(uc + du, g0 + 3.08, 2.05), w.at(uc + du, top - 2.05, .5)],
                       .045, sides=6, color=MULL)
            # glazed loggia: dark glass band between the piers, filling the wall
            # above the canopy and the sidelights beside the door, so the portal
            # reads deep instead of a blank plaster field
            lg_top = max(top - 2.25, g0 + 3.18)
            m.panel("glass_shop", w, uc - 4.3, g0 + .05, 8.6, 2.85, .03, GLASSD)
            if lg_top - g0 - 3.08 > .1:
                m.panel("glass_shop", w, uc - 4.3, g0 + 3.08, 8.6, lg_top - g0 - 3.08, .03, GLASSD)
                for du in (-4.3, -2.9, -1.45, 0.0, 1.45, 2.9, 4.3):
                    m.block("metal_dark", w, uc + du - .04, g0 + 3.08, .08, lg_top - g0 - 3.08,
                            .04, .10, MULL)
            for du in (-4.3, -2.9, -1.45, 0.0, 1.45, 2.9, 4.3):
                m.block("metal_dark", w, uc + du - .04, g0 + .05, .08, 2.85, .04, .10, MULL)
            m.block("metal_dark", w, uc - 4.34, g0 + 3.02, 8.68, .12, .04, .12, MULL)  # transom
            # glazed doors set into the wall between the piers
            m.panel("glass_shop", w, uc - 2.1, g0 + .05, 4.2, 2.6, .12, GLASSD)
            for du in (-1.4, 0.0, 1.4):
                m.block("metal_dark", w, uc + du - .05, g0 + .05, .1, 2.6, .10, .18, MULL)
            m.block("metal_dark", w, uc - 2.1, g0 + 2.5, 4.2, .1, .10, .18, MULL)
            m.block("metal_dark", w, uc - 2.3, g0 + .05, .2, 2.75, .08, .20, MULL)
            m.block("metal_dark", w, uc + 2.1, g0 + .05, .2, 2.75, .08, .20, MULL)
            m.block("metal_dark", w, uc - 2.3, g0 + 2.7, 4.6, .15, .08, .20, MULL)
            main_steps(m, w, uc, g0, z0)
            # the name, in two lines on the beam
            t1 = "УНИВЕРСИТЕТ ЗА НАЦИОНАЛНО"
            t2 = "И СВЕТОВНО СТОПАНСТВО"
            h = .44
            w1 = text_width(t1, h)
            w2 = text_width(t2, h)
            block_text(m, w, uc - w1 / 2, top - 1.03, t1, h, LETTER, .52, depth=.07)
            block_text(m, w, uc - w2 / 2, top - 1.61, t2, h, LETTER, .52, depth=.07)

    flat_roof(m, b, z1, lod, r, parapet=.5, color=roof_c)