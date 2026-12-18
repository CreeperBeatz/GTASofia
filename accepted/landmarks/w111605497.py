"""Институт по образование (Institute of Education), Krasno Selo, бул. Цариградско шосе 125, бл. 5.

A 5-storey socialist-era research-institute slab: 77.6 x 15.9 m rotated footprint,
18.4 m to the eaves (5 x 3.68 m storeys). Sun-faded warm beige plaster, stone
plinth, a regular grid of white PVC windows (24 bays on the long fronts), a
concrete entrance canopy on two posts with the institute name in dark-red
lettering, flat roof with parapet, stair box and vents. The mapped main entrance
is on the service-road front (edge 1, u = 39.9); the Христо Чернопеев front gets
the same grid without a door.

Params: wall_color, roof_color, name, levels, height."""
import math
from shapely.geometry import Polygon, Point
from ks import Wall, ground, rng
from parts.windows import facade
from arch.public import flat_top

WALL = "#d3c7ab"        # sun-faded warm beige plaster
TRIM = "#e2dccd"        # white cornice band
PLINTH = "#a29a89"      # stone base course
ROOF = "#8b8a86"        # grey waterproofing
PORTAL = "#c9c0ab"      # entrance stone surround
CANOPY = "#b5b1a8"      # concrete canopy / posts
STEP = "#aca89e"        # entrance steps
DOOR = "#5a4632"        # brown institutional door (glass reads against it)
GLASS = "#5a6a76"       # door glass
SIGN = "#8c3a2c"        # dark-red lettering
SPAND = "#c3b89f"       # spandrel band between window rows, a shade darker
PIER = "#e0d8c3"        # corner / section piers, a shade lighter
BULK = "#dcd2ba"        # roof stair bulkhead
CURT = ["#b8b4a8", "#c9c4b4", "#8f9aa2", "#d4cfc2", "#77828c"]   # drawn curtains
AC = "#b6b4ad"          # AC units

GLYPHS = {
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.24, .36, .76, .36)],
    "Б": [(0, 0, 0, 1), (0, 1, .82, 1), (0, .55, .78, .55), (.78, .55, .78, 0), (.78, 0, 0, 0)],
    "В": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .8, .5), (0, 0, .8, 0), (.8, 1, .8, .5), (.8, .5, .8, 0)],
    "Г": [(0, 0, 0, 1), (0, 1, .82, 1)],
    "Д": [(0, .12, 0, .85), (0, .85, 1, .85), (1, .85, 1, .12), (0, .12, 1, .12), (0, .12, -.12, 0), (1, .12, 1.12, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .62, .5), (0, 0, .8, 0)],
    "Ж": [(.5, 0, .5, 1), (0, .92, .5, .5), (.5, .5, 1, .92), (0, .08, .5, .5), (.5, .5, 1, .08)],
    "З": [(0, 1, .72, 1), (.72, 1, .72, .5), (.15, .5, .72, .5), (.72, .5, .72, 0), (0, 0, .72, 0)],
    "И": [(0, 0, 0, 1), (0, 0, 1, 1), (1, 1, 1, 0)],
    "Й": [(0, 0, 0, 1), (0, 0, 1, 1), (1, 1, 1, 0), (.28, 1.08, .5, .97), (.5, .97, .72, 1.08)],
    "К": [(0, 0, 0, 1), (0, .5, .82, 1), (0, .5, .82, 0)],
    "Л": [(0, 0, .32, 1), (.32, 1, 1, 1), (1, 1, 1, 0)],
    "М": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "П": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .88, 1), (.88, 1, .88, .52), (0, .52, .88, .52)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "У": [(0, 1, .52, .32), (1, 1, .2, -.1)],
    "Х": [(0, 0, 1, 1), (0, 1, 1, 0)],
    "Ц": [(0, 0, 0, 1), (0, 0, 1, 0), (1, 0, 1, 1), (1, 0, 1.14, -.14)],
    "Ч": [(0, 1, 0, .45), (0, .45, 1, .45), (1, .45, 1, 0)],
    "Ш": [(0, 0, 0, 1), (0, 0, 1, 0), (1, 0, 1, 1), (.5, 0, .5, 1)],
    "Ъ": [(0, 1, .4, 1), (.2, 1, .2, 0), (.2, .5, .78, .5), (.78, .5, .78, 0), (.78, 0, .2, 0)],
    "Ь": [(0, 0, 0, 1), (0, .5, .78, .5), (.78, .5, .78, 0), (.78, 0, 0, 0)],
    "Ю": [(0, 0, 0, 1), (0, .5, .42, .5), (.42, 0, .42, 1), (.42, 1, 1, 1), (1, 1, 1, 0), (1, 0, .42, 0)],
    "Я": [(1, 0, 1, 1), (1, 1, .15, 1), (.15, 1, .15, .55), (.15, .55, 1, .55), (.5, .55, 1, 0)],
}


def _stroke(m, w, u0, v0, u1, v1, t, mat, col, n):
    d = math.hypot(u1 - u0, v1 - v0)
    if d < 1e-6: return
    du, dv = (u1 - u0) / d, (v1 - v0) / d
    pu, pv = -dv * t / 2, du * t / 2
    m.quad(mat, w.at(u0 - pu, v0 - pv, n), w.at(u1 - pu, v1 - pv, n),
           w.at(u1 + pu, v1 + pv, n), w.at(u0 + pu, v0 + pv, n), col)


def text(m, w, u0, v0, s, h, t, mat, col, n=.06):
    """Stroke lettering along the wall, left to right, cap height h."""
    u = u0
    for c in s:
        g = GLYPHS.get(c)
        if g:
            for a, b, c2, d in g:
                _stroke(m, w, u + a * h * .62, v0 + b * h, u + c2 * h * .62, v0 + d * h, t, mat, col, n)
        u += h * (.42 if c == " " else .78)
    return u - u0


def _text_width(s, h):
    return sum(h * (.42 if c == " " else .78) for c in s) - h * .16


def _articulate(m, w, st, gw, levels, H, spand, pier):
    """Spandrel bands between window rows + corner/section piers: the horizontal
    striping real institute slabs have, and breaks in the bay repetition."""
    L = w.L
    nb = max(1, round(L / 3.3))
    s = L / nb
    cuts = [0.0, L - .45]
    if nb >= 12:
        cuts += [k * s - .22 for k in range(8, nb, 8)]                       # section joints
    for c0 in cuts:
        m.block("plaster", w, min(max(c0, 0.0), L - .45), .05, .45, H - .13, 0, .12, pier)
    for f in range(levels):
        v0 = gw + f * st + 3.0
        v1 = min(gw + (f + 1) * st + .8, H - .15)
        if v1 - v0 > .15:
            m.block("plaster", w, 0, v0, L, v1 - v0, 0, .03, spand)


def _curtains(m, w, n, s, gw, st, levels, ww, wh, rid, skip):
    """Drawn curtains in ~30% of the windows so the glass is not one blue mirror."""
    for f in range(levels):
        for k in range(n):
            if k == skip:
                continue
            rr = rng(rid, "curt", f, k)
            if rr.random() < .3:
                m.panel("fabric", w, (k + .5) * s - ww / 2 + .04, gw + f * st + .94,
                        ww - .08, wh - .08, -.04, rr.choice(CURT))


def _roof_kit(m, ring, z1, bulk, doorc):
    """Roof fittings: stair bulkhead with a door, vent row, an AC plant group."""
    P = Polygon([tuple(p) for p in ring])
    c = P.representative_point()
    m.box("plaster", (c.x, c.y, z1 + 1.2), (3.2, 2.6, 2.4), 0, bulk)
    m.box("door", (c.x, c.y - 1.32, z1 + 1.0), (1.0, .08, 2.0), 0, doorc)
    bx0, by0, bx1, by1 = P.bounds
    for fx, fy in ((.30, .62), (.22, .30), (.62, .38)):
        x, y = bx0 + fx * (bx1 - bx0), by0 + fy * (by1 - by0)
        if P.contains(Point(x, y)):
            m.box("metal_dark", (x, y, z1 + .4), (.8, .8, .8), 0, "#8f8c85")
    x, y = bx0 + .25 * (bx1 - bx0), by0 + .72 * (by1 - by0)
    if P.contains(Point(x, y)):
        m.box("metal", (x, y, z1 + .55), (2.2, 1.1, 1.1), 0, "#a9a69e")


def _portal(m, w, uc, gw, zg, lod, NAME, SIGNC):
    """Institutional entrance: stone portal, glazed double door, concrete canopy
    on two posts, steps down to the terrain, name lettering above."""
    if lod == 1:
        m.panel("door", w, uc - 1.05, gw, 2.1, 2.3, .03, DOOR)
        m.block("concrete", w, uc - 2.15, gw + 3.12, 4.3, .16, .02, 1.5, CANOPY)
        return
    if lod == 2:
        return
    m.block("stone", w, uc - 1.62, gw, .32, 2.98, 0, .14, PORTAL)              # jambs
    m.block("stone", w, uc + 1.30, gw, .32, 2.98, 0, .14, PORTAL)
    m.block("stone", w, uc - 1.62, gw + 2.70, 3.24, .32, 0, .14, PORTAL)       # lintel
    m.panel("door", w, uc - 1.05, gw, 2.1, 2.3, .03, DOOR)                      # leaves
    m.panel("glass", w, uc - .92, gw + 1.30, .8, 1.05, .05, GLASS)
    m.panel("glass", w, uc + .12, gw + 1.30, .8, 1.05, .05, GLASS)
    m.panel("glass", w, uc - 1.0, gw + 2.34, 2.0, .32, .04, GLASS)             # transom
    m.block("metal_dark", w, uc - .03, gw, .06, 2.3, .03, .08, "#3c4043")      # mullion
    xf, yf = w.at(uc, gw, 1.2)[:2]
    d = zg - ground(xf, yf)                                                     # drop to terrain
    d = max(0.0, d)
    if d > .1:
        nst = max(1, min(6, round(d / .165)))
        rr = d / nst
        vb = gw - d - .2
        for i in range(nst):
            m.block("concrete", w, uc - 2.15, vb, 4.3, gw - i * rr - vb, i * .3, (i + 1) * .3, STEP)
    for su in (-1.8, 1.8):                                                      # canopy posts
        m.block("concrete", w, uc + su - .09, gw - d, .18, 3.12 + d, 1.2, 1.38, CANOPY)
    m.block("concrete", w, uc - 2.15, gw + 3.12, 4.3, .16, .02, 1.5, CANOPY)   # canopy slab
    text(m, w, uc - _text_width(NAME, .52) / 2, gw + 3.7, NAME, .52, .075, "sign", SIGNC, n=.06)


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    gw = zg - z0
    H = z1 - z0
    WALLC = P.get("wall_color") or WALL
    ROOFC = P.get("roof_color") or ROOF
    SIGNC = P.get("accent") or SIGN
    NAME = P.get("name") or "ИНСТИТУТ ПО ОБРАЗОВАНИЕ"
    levels = int(P.get("levels") or b.levels or max(1, round((z1 - zg) / 3.68)))
    st = (z1 - zg) / levels
    ring = [tuple(p) for p in b.ring]
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=WALLC, top_color=ROOFC)
        return
    ent_edge, ent_at = None, None                                              # mapped main entrance
    for e in b.entrances or []:
        if e.get("kind") == "main":
            ent_edge, ent_at = e["edge"], e.get("at")
    if ent_edge is None:
        me = b.main_edge()
        if me is not None:
            ent_edge, ent_at = me["i"], None
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        if w.L < 1.2:
            continue
        is_ent = (ent_edge == i)
        n = max(1, round(w.L / 3.3))
        s = w.L / n
        eb = min(n - 1, max(0, int((ent_at if ent_at is not None else w.L / 2) / s))) if is_ent else -1
        uc = (eb + .5) * s
        facade(m, w, lod, r, "plaster", WALLC, levels, n, st, gw,
               ww=min(1.8, s - .7), wh=min(2.0, st - 1.3), sillh=.9,
               style="white", door_bays=(eb,) if is_ent else ())
        segs = [(0.0, uc - 2.3), (uc + 2.3, w.L)] if is_ent and eb >= 0 else [(0.0, w.L)]
        for a0, a1 in segs:                                                    # stone plinth
            if a1 - a0 > .4:
                m.block("concrete", w, a0, gw, a1 - a0, .6, 0, .07, PLINTH)
        m.block("plaster", w, 0, H - .42, w.L, .3, 0, .09, TRIM)                # cornice band
        if lod == 0:
            _articulate(m, w, st, gw, levels, H, SPAND, PIER)                   # spandrels, piers
            _curtains(m, w, n, s, gw, st, levels, min(1.8, s - .7), min(2.0, st - 1.3),
                      b.id, eb if is_ent else -1)
        if lod == 0:
            for f in range(2, levels):                                          # AC units, upper floors
                for k in range(n):
                    if is_ent and k == eb:
                        continue
                    if rng(b.id, "ac", i, f, k).random() < .12:
                        m.block("metal", w, (k + .5) * s - .31, gw + f * st + .28, .62, .44, .07, .36, AC)
        if is_ent and eb >= 0:
            _portal(m, w, uc, gw, zg, lod, NAME, SIGNC)
    flat_top(m, ring, [], z1, lod, r, ROOFC, parapet=.6, details=False)
    if lod <= 1:
        _roof_kit(m, ring, z1, BULK, DOOR)
    if lod == 1:                                                                # parapet silhouette
        m.prism("concrete", ring, z1, z1 + .6, top=False, color="#bdb9af")