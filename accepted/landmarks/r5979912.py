"""Район Оборище (Oborishte district administration), бул. Мадрид 1, София.

A four-storey (14.9 m to the eaves) socialist-era institutional block with an
enclosed light-well courtyard on the east side and a stepped north-east corner.
The OSM outline is a rotated ~40 x 34 m rectangle (area 1182 m2) with a
14.4 x 9.8 m courtyard hole.

Modelled parts (metres, z0 = bottom of the walls, zg = ground floor):
  - dusty grey-beige plaster over the whole block, ashlar stone plinth to the
    ground-floor window heads, thin string courses at every slab line and a
    cornice band under the eaves;
  - strict institutional window grid, bays 3.3 m: taller ground-floor windows
    (1.9 x 2.5), 1.6 x 2.05 above, white frames;
  - the main recessed entrance on the east facade (бул. Мадрид side): stone
    portal piers, dark recess, glazed doors, steel canopy, steps down to the
    pavement, and the name "РАЙОН ОБОРИЩЕ" - in Cyrillic РАЙОН ОБОРИЩЕ -
    in white block letters on a dark board above the portal;
  - the light-well: paved court, gravel centre, two planters, windows on all
    four courtyard walls;
  - flat roof with parapet, stair house and roof kit (parts.roofs.flat_roof);
  - the north edge (party = 0.5) stays blank.

Params: wall_color, roof_color, sign.
"""
import math
import numpy as np
from ks import Wall, Opening, ground, rng
from parts.windows import window
from parts.roofs import flat_roof

# ---- colours (muted, sun-faded)
PLASTER = "#c8c1ae"        # dusty grey-beige institutional plaster
PLASTER2 = "#d2cbba"       # cornice / portal trim
PLINTH = "#a49d8e"         # ashlar stone base
BAND = "#b3ab97"           # string courses
DARK = "#33383e"           # sign letters, recess
LETTER = "#f0ede2"
SIGN_BOARD = "#d9d3c3"     # light stone sign board (dark letters on it, as on the ministry)
ROOF = "#6f6b64"           # weathered grey bitumen deck, dark against the gravel margin
COURT = "#b9b2a2"          # courtyard paving
GRAVEL = "#98907f"
STONE = "#b6ae9d"          # portal piers
DARK_GLASS = ("#4c5964", "#545f6a", "#455059", "#5a6570")   # per-window glass tones
BLINDS = ("#c8c5ba", "#b4b1a5", "#bfbcb1")

G = 1.44                   # zg - z0 (bottom of walls below the ground floor)
GF_H = 4.10                # ground-floor storey
UH = 3.60                  # upper storeys (3 x 3.6 + 4.1 = 14.9 to the eaves)
BAY = 3.3
GW, GH, GS = 1.9, 2.5, 0.55          # ground-floor window w, h, sill above zg
WW, WH, WS = 1.6, 2.05, 0.95         # upper window
SIGN_TEXT = "РАЙОН ОБОРИЩЕ"         # РАЙОН ОБОРИЩЕ
ADDR_TEXT = "МАДРИД 1"
SIGN_EDGE = 2              # east facade, the Мадрид address side
ENT_U = 14.4               # entrance centre along edge 2
ENT_W, ENT_H = 5.0, 3.8

# ---------------------------------------------------------------- block letters
# 5 x 7 unit grid, rectangles (u0,v0,u1,v1) or convex polygons; no overlaps.
GLYPHS = {
    "Р": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Й": [(0, 0, 1, 5.6), (4, 0, 5, 5.6), [(1, 0), (2.1, 0), (4, 5.6), (2.9, 5.6)],
          [(1.0, 7.0), (1.9, 7.0), (2.6, 5.9), (2.2, 5.9)],
          [(3.2, 7.0), (4.1, 7.0), (3.0, 5.9), (2.6, 5.9)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 0, 5, 3)],
    "Щ": [(0, 0, 5, 1), (0, 1, 1, 6), (2, 1, 3, 6), (4, 1, 5, 6), (4.15, -1.5, 5.15, 0)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.2, 4), (1, 0, 5, 1)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1.0, 7), (1.85, 7), (2.45, 1.2), (1.7, 1.2)],
          [(3.15, 7), (4.0, 7), (3.3, 1.2), (2.55, 1.2)]],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (2.2, 0), (4, 7), (2.8, 7)]],
    "1": [(2.2, 0, 3.2, 7), (1.2, 5.3, 2.2, 6.5)],
    ".": [(2.0, 0, 3.2, 1.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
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
def _wall_frames(b, lod):
    """(edge index or None, Wall) for the outline and the light-well; walls face out."""
    R = [tuple(p[:2]) for p in b.ring]
    for i in range(len(R)):
        yield i, Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
    for h in b.holes:
        a = sum(h[k][0] * h[(k + 1) % len(h)][1] - h[(k + 1) % len(h)][0] * h[k][1] for k in range(len(h)))
        h = h if a < 0 else h[::-1]
        for k in range(len(h)):
            yield None, Wall(h[k], h[(k + 1) % len(h)], b.z0, b.z1)


def _bays(L, ww):
    n = max(1, round(L / BAY))
    s = L / n
    return [(k * s + (s - ww) / 2, k * s + (s + ww) / 2) for k in range(n)], n, s


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    H = z1 - z0
    color = P.get("wall_color") or PLASTER
    sign = P.get("sign") or SIGN_TEXT

    if lod == 2:
        m.prism("flat", b.ring, z0, z1, b.holes, top=True, color=color)
        return

    # entrance geometry on edge 2 (skip the bays it covers)
    ew, eh = ENT_W / 2 + .3, ENT_H
    ent_rect = (ENT_U - ew, ENT_U + ew, G, G + eh + .1)

    for i, w in _wall_frames(b, lod):
        L = w.L
        if L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        court = i is None
        if court:
            _court_wall(m, w, color, r, lod)
            continue
        if i == 5:                                        # party wall to the north: blank
            m.wall("plaster", w, color=color)
            m.panel("plaster", w, 0, 0, L, G + .8, .05, PLINTH)
            continue

        is_ent = (i == SIGN_EDGE)
        # ---- window openings
        openings, metas = [], []
        us, n, s = _bays(L, GW if True else 0)
        for f in range(4):
            if f == 0:
                ww, wh, vv = GW, GH, G + GS
            else:
                ww = WH
                wh = WH
                vv = G + GF_H + (f - 1) * UH + WS
            for (u0, u1) in us:
                if is_ent and f == 0 and u0 < ent_rect[1] and u1 > ent_rect[0]:
                    continue
                if is_ent and f == 1 and abs((u0 + u1) / 2 - ENT_U) < 2.2:
                    continue                             # sign board above the portal
                openings.append(Opening(u0, vv, u1 - u0, wh, .16))
                metas.append(f)
        holes = openings
        if is_ent:                                       # hole for the recessed portal
            holes = openings + [Opening(ent_rect[0], G, ent_rect[1] - ent_rect[0], ENT_H + .1, .20)]
        m.wall("plaster", w, holes, color=color)
        for o, f in zip(openings, metas):
            window(m, w, o.u, o.v, o.w, o.h, lod, "white", r, sill=True, depth=.14)
            if lod == 0:
                # lived-in office block: darker glass or a half-blind in most bays,
                # the pale sky glass only on a few - never one uniform blue grid
                rw = rng(b.id, "win", round(o.u, 2), f)
                t = rw.random()
                if t < .52:
                    m.panel("glass", w, o.u + .05, o.v + .05, o.w - .10, o.h - .10, -.10,
                            rw.choice(DARK_GLASS))
                elif t < .70:
                    bh = (o.h - .2) * rw.uniform(.3, .55)
                    m.panel("fabric", w, o.u + .05, o.v + o.h - .10 - bh, o.w - .10, bh, -.10,
                            rw.choice(BLINDS))
                if f >= 1 and rw.random() < .13:         # window AC unit under the sill
                    m.block("metal", w, o.u + o.w - .52, o.v - .44, .52, .36, .03, .24, "#c7c9cb")

        # ---- stone plinth, string courses, cornice
        m.panel("stone", w, 0, 0, L, G + .35, .05, PLINTH)
        # slab lines: top of ground floor, then every upper storey
        for vl in (G + GF_H - .12, G + GF_H + UH - .12, G + GF_H + 2 * UH - .12):
            m.block("plaster", w, 0, vl, L, .16, 0, .06, BAND)
        m.block("plaster", w, 0, H - .55, L, .55, 0, .10, PLASTER2)

        if is_ent:
            _entrance(m, w, z0, zg, color, r, lod, sign)

    # ---- the light-well floor
    for h in b.holes:
        m.polygon("paving", h, zg - .02, color=COURT)
        cx = sum(p[0] for p in h) / len(h); cy = sum(p[1] for p in h) / len(h)
        inner = [(cx + (p[0] - cx) * .62, cy + (p[1] - cy) * .62) for p in h]
        m.polygon("gravel", inner, zg - .005, color=GRAVEL)
        for k, p in enumerate(h):                         # a planter in every corner
            x, y = cx + (p[0] - cx) * .8, cy + (p[1] - cy) * .8
            q = [(x - .7, y - .7), (x + .7, y - .7), (x + .7, y + .7), (x - .7, y + .7)]
            m.prism("concrete", q, zg - .02, zg + .45, [], top=True, color="#a9a396")
            m.polygon("grass", [(x - .6, y - .6), (x + .6, y - .6), (x + .6, y + .6), (x - .6, y + .6)],
                      zg + .46, color="#7d8f5a")
            if lod == 0:                                  # a shrub mound in each planter
                hx = [ (x + .55 * math.cos(a * math.pi / 3), y + .55 * math.sin(a * math.pi / 3))
                       for a in range(6) ]
                m.prism("grass", hx, zg + .45, zg + .45 + .55, [], top=True, color="#5f7345")

    # ---- flat roof
    flat_roof(m, b, z1, lod, r, parapet=.6, color=P.get("roof_color") or ROOF, details=(lod == 0))
    if lod < 2:
        _roof_kit(m, b, z1, lod, r)


def _roof_kit(m, b, z1, lod, r):
    """Extra rooftop life so the slab does not read bare from above: AC groups on
    concrete pads and two capped vent stacks, kept 2.6 m apart from each other."""
    import shapely
    from shapely.geometry import Point
    P = shapely.Polygon(b.ring, b.holes)
    inner = P.buffer(-1.8, join_style=2)
    if inner.is_empty:
        return
    rr = rng(b.id, "roofkit")
    x0, y0, x1, y1 = inner.bounds
    placed = []

    def spot():
        for _ in range(40):
            p = np.array([rr.uniform(x0, x1), rr.uniform(y0, y1)])
            if shapely.contains(inner, Point(p)) and all(math.dist(p, q) > 2.6 for q in placed):
                placed.append(p)
                return p
        return None

    for _ in range(3 if lod == 0 else 4):                 # AC groups of 2-3 units
        p = spot()
        if p is None:
            continue
        ang = rr.uniform(0, 180)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for k in range(rr.randint(2, 3)):
            off = (k - 1) * .95
            c = (p[0] + ca * off, p[1] + sa * off)
            m.box("concrete", (c[0], c[1], z1 + .06), (1.0, .75, .12), ang, "#a5a19a")
            m.box("plastic", (c[0], c[1], z1 + .42), (.9, .65, .6), ang, "#c9c7c0")
    for _ in range(2):                                    # capped vent stacks
        p = spot()
        if p is None:
            continue
        h = rr.uniform(.9, 1.3)
        m.tube("metal", [(p[0], p[1], z1 + .02), (p[0], p[1], z1 + h)], .16, 7, "#8d9094")
        m.box("metal", (p[0], p[1], z1 + h + .06), (.42, .42, .12), 0., "#7c7f83")


def _court_wall(m, w, color, r, lod):
    """Inner light-well wall: plaster, smaller windows on the three upper floors."""
    L = w.L
    if L < 1.2:
        m.wall("plaster", w, color=color)
        return
    n = max(1, round(L / 3.6))
    s = L / n
    openings = []
    for f in range(1, 4):
        vv = G + GF_H + (f - 1) * UH + WS + .3
        for k in range(n):
            openings.append(Opening(k * s + (s - 1.3) / 2, vv, 1.3, 1.7, .16))
    openings.append(Opening(L / 2 - .6, G + .2, 1.2, 2.3, .16))   # court door
    m.wall("plaster", w, openings, color=color)
    for o in openings:
        window(m, w, o.u, o.v, o.w, o.h, lod, "white", r, sill=True, depth=.12)
    m.panel("stone", w, 0, 0, L, G + .35, .05, PLINTH)
    m.block("plaster", w, 0, w.H - .45, L, .45, 0, .07, PLASTER2)


def _entrance(m, w, z0, zg, color, r, lod, sign):
    """Recessed portal on the east facade with the name sign above it."""
    u, g = ENT_U, G
    top = g + ENT_H
    # portal piers and lintel of pale stone
    for s in (-1, 1):
        m.block("stone", w, u + s * (ENT_W / 2 + .3) - (.3 if s > 0 else 0), g - .02, .3, ENT_H + .75,
                0, .28, STONE)
    m.block("stone", w, u - ENT_W / 2 - .6, top + .02, ENT_W + 1.2, .4, 0, .22, STONE)
    # dark recess, glazed wall, door leaves
    m.panel("flat", w, u - ENT_W / 2, g, ENT_W, ENT_H, -1.15, DARK)
    m.panel("glass_shop", w, u - ENT_W / 2 + .08, g + .04, ENT_W - .16, ENT_H - .12, -.42, "#5d6c76")
    for s in (-1, 1):
        u0 = u + s * .8 - .72
        m.panel("glass", w, u0, g + .04, 1.44, 2.75, -.36, "#46535d")
        m.block("metal", w, u0 - .035, g, .07, 2.8, -.39, -.33, "#70767b")
        m.block("metal", w, u0 + 1.41, g, .07, 2.8, -.39, -.33, "#70767b")
        m.block("metal_dark", w, u0 + s * .5 - .02, g + .9, .04, .55, -.32, -.26, "#c8cbcd")
    m.block("metal", w, u - .03, g, .06, 2.8, -.39, -.33, "#70767b")
    # slim steel canopy on two rods -> pale concrete slab with a fascia edge
    m.block("concrete", w, u - 2.9, top + .42, 5.8, .20, .05, 1.7, "#b6b1a6")
    m.block("concrete", w, u - 2.9, top + .40, 5.8, .06, 1.66, 1.72, "#a8a49b")
    for s in (-1, 1):
        m.tube("metal_dark", [w.at(u + s * 2.5, top + .44, 1.6), w.at(u + s * 2.5, g + 2.6, .06)],
               .045, 5, "#4b5056")
    # steps down to the local pavement
    xf, yf = w.at(u, g, 1.0)[:2]
    d = (zg) - ground(xf, yf)
    if d > .12:
        nst = max(1, min(4, round(d / .17)))
        riser = d / nst
        for k in range(nst):
            m.block("concrete", w, u - ENT_W / 2 - .5, g - (k + 1) * riser, ENT_W + 1.0, riser,
                    0, (k + 1) * .34, "#aaa69d")
    # ---- the name sign above the portal: dark letters on a light stone band,
    # as on Sofia institutional buildings (the ministry reads best this way)
    h = .82
    tw = text_width(sign, h)
    v0 = top + .62
    m.block("flat", w, u - tw / 2 - .7, v0 - .28, tw + 1.4, h + .56, 0, .10, SIGN_BOARD)
    m.block("flat", w, u - tw / 2 - .7, v0 + h + .20, tw + 1.4, .10, 0, .14, "#c4bdac")  # drip lip
    if lod == 0:
        block_text(m, w, u - tw / 2, v0, sign, h, DARK, .12, depth=.12)
        for s in (-1, 1):                                 # two small lamps flank the board
            m.block("lamp", w, u + s * (tw / 2 + 1.02) - .09, v0 + .18, .18, .26, .02, .18, "#fff1cf")
    # address plate beside the portal: light plate, dark letters
    ha = .28
    twa = text_width(ADDR_TEXT, ha)
    m.panel("flat", w, u + ENT_W / 2 + .75, g + 1.5, twa + .34, .56, .04, SIGN_BOARD)
    if lod == 0:
        block_text(m, w, u + ENT_W / 2 + .92, g + 1.64, ADDR_TEXT, ha, DARK, .06, depth=.05)