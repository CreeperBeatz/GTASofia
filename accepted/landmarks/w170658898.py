"""w170658898 — Sofia Ring Mall (Околовръстен път 214, Simeonovo East, opened 2010).

The real building: a long, gently curving three-storey mall band (OSM footprint
330 x 162 m, eaves 11.4 m above ground) wrapped by service roads and parking.
Look (no photos in the dataset - built from map data + the known building):
  - light warm-grey panel cladding with a darker shadow-gap band under the roof,
  - ground floor: continuous aluminium-mullioned shopfront glass with tenant
    light-box signs at the mapped POIs (Lorena, Mr. Bricolage, SOpharmacy,
    Техномаркет, Starbucks, ...),
  - two ribbon-glazing bands (floors 2-3) with spandrel panels between,
  - glazed entrance portals with a cantilevered canopy: the MAIN one on the SW
    facade carrying "SOFIA RING MALL" in the mall's blue block letters, smaller
    portals at the west end and the east facade, and a dark Cinegrand portal on
    the south facade,
  - a concrete plinth where the terrain falls away on the south/east sides,
  - flat roof: grey membrane, parapet with metal coping, rows of AC units,
    three skylight strips over the sales halls, two plant housings.

Wall-local frame: u along the wall, v up from b.z0, n outwards. Ground zg sits
at BASE = zg - z0 above the wall base.

Params: wall_color, roof_color, accent (sign letters)."""
import math
from ks import Wall
from signs import sign_uv

# ------------------------------------------------------------------ palette
PANEL = "#c9c6bd"        # light warm-grey panel cladding
PANEL_D = "#b4b1a8"      # shadow-gap / sign bands
PLINTH = "#98948a"       # board-marked concrete base (visible on the low side)
GLASS = "#7e93a1"        # blue-grey reflective shop glass (reads lighter in the renderer)
GLASS_D = "#4a5a64"      # entrance / lobby glass
SPAND = "#aeaba2"        # spandrel panels between the ribbon bands (panel grey, not dark)
MULL = "#41474d"         # aluminium mullions
STEEL = "#33383c"        # portal frames, canopy edge
ROOF = "#5e5b56"         # roof membrane (dark dusty grey; sunlight washes it lighter)
COPING = "#a9a69d"       # sun-lit parapet coping
BLUE = "#1d4f9e"         # the mall's blue - the only saturated colour
WHITE = "#eef0ee"        # cinema letters
MIXED = "#b9b6ad"        # lod2 flat
GFGLASS = "#5a6f7d"      # shopfront glass (darker than the ribbon glass)

# ------------------------------------------------------------------ levels (m above zg)
GFH = 4.4                # ground-floor shopfront height
SP1 = .50                # spandrel under ribbon A
GA = 2.4                 # ribbon A (floor 2)
SP2 = .80                # spandrel between ribbons
GB = 1.6                 # ribbon B (floor 3)
PAR = .9                 # parapet band at the eaves
TOP = None               # set in build() = z1 - z0

# entrances: (edge, u centre, width, kind)
PORTALS = [(28, 41.5, 16.0, "main"), (31, 5.0, 10.0, "sub"), (27, 5.0, 9.0, "sub"),
           (8, 22.9, 10.0, "sub"), (0, 2.6, 12.0, "cinema")]

# ------------------------------------------------------------------ block letters (strokes, 5 x 7 grid)
GL = {
    "S": [(.3, 6.3, 4.7, 6.3), (.55, 3.4, .55, 6.7), (.3, 3.5, 4.7, 3.5), (4.45, .3, 4.45, 3.6), (.3, .7, 4.7, .7)],
    "O": [(.55, .2, .55, 6.8), (4.45, .2, 4.45, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55)],
    "F": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, 3.6, 3.9, 3.6)],
    "I": [(.55, .2, .55, 6.8)],
    "A": [(.5, .2, 2.2, 6.8), (4.5, .2, 2.8, 6.8), (1.2, 2.6, 3.8, 2.6)],
    "R": [(.55, .2, .55, 6.8), (.3, 6.45, 4.2, 6.45), (4.45, 3.4, 4.45, 6.6), (.3, 3.5, 4.7, 3.5), (2.6, 3.5, 4.6, .2)],
    "N": [(.55, .2, .55, 6.8), (4.45, .2, 4.45, 6.8), (.7, 6.2, 4.3, .8)],
    "G": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55), (4.45, .2, 4.45, 3.4), (2.6, 3.5, 4.7, 3.5)],
    "M": [(.55, .2, .55, 6.8), (4.45, .2, 4.45, 6.8), (.7, 6.5, 2.5, 2.8), (4.3, 6.5, 2.5, 2.8)],
    "L": [(.55, .2, .55, 6.8), (.3, .55, 4.7, .55)],
    "C": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55)],
    "E": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, 3.6, 4.2, 3.6), (.3, .55, 4.7, .55)],
    "D": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55), (4.45, .2, 4.45, 6.8)],
}
ADV = {"I": 2.4, " ": 3.0}


def _rect(x0, y0, x1, y1, t):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    return [(x0 - ex - px, y0 - ey - py), (x1 + ex - px, y1 + ey - py),
            (x1 + ex + px, y1 + ey + py), (x0 - ex + px, y0 - ey + py)]


def _bar(m, w, cs, n0, n1, color):
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad("plastic", K[0][1], K[1][1], K[2][1], K[3][1], color)
    m.quad("plastic", K[3][1], K[2][1], K[2][0], K[3][0], color)
    m.quad("plastic", K[0][0], K[1][0], K[1][1], K[0][1], color)
    m.quad("plastic", K[0][0], K[0][1], K[3][1], K[3][0], color)
    m.quad("plastic", K[1][1], K[1][0], K[2][0], K[2][1], color)


def sign_width(s, h):
    return sum(ADV.get(c, 6.0) for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n0=.05, n1=.13, t=1.0):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for x0, y0, x1, y1 in g:
                _bar(m, w, _rect(x + x0 * sc, v + y0 * sc, x + x1 * sc, v + y1 * sc, t * sc), n0, n1, color)
        x += ADV.get(ch, 6.0) * sc
    return x - u


def _tint(c, f):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * f))) for i in (0, 2, 4))


def _walls(ring, z0, z1):
    return [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]


# ------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    global TOP
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b["ring"]]
    N = len(ring)
    BASE = zg - z0
    TOP = z1 - z0
    panel = P.get("wall_color", PANEL)
    roof_c = P.get("roof_color", ROOF)
    accent = P.get("accent", BLUE)
    ws = _walls(ring, z0, z1)
    tints = [.96 + .07 * r.random() for _ in range(N)]

    # portal zones per edge: (u0, u1, kind)
    zones = {}
    for e, at, wd, kind in PORTALS:
        L = ws[e].L
        u0, u1 = max(.3, at - wd / 2), min(L - .3, at + wd / 2)
        zones.setdefault(e, []).append((u0, u1, kind))

    # ============================== lod 2: flat prism
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=MIXED, top_color=_tint(roof_c, 1.0))
        return

    # ============================== lod 1: prism + cheap bands
    if lod == 1:
        m.prism("concrete", ring, z0, z1, [], top=True, color=panel, top_color=roof_c)
        for wi, w in enumerate(ws):
            if w.L < 1.2: continue
            m.panel("concrete", w, 0, 0, w.L, BASE + .4, .03, PLINTH)
            m.panel("glass_shop", w, .2, BASE, w.L - .4, GFH - .2, .04, _tint(GFGLASS, .9 + .12 * r.random()))
            m.panel("plastic", w, 0, BASE + GFH, w.L, .5, .05, PANEL_D)
            m.panel("glass", w, .3, BASE + GFH + .5, w.L - .6, GA - .2, .03, _tint(GLASS, .92 + .1 * r.random()))
            m.panel("glass", w, .3, BASE + GFH + SP1 + GA + SP2, w.L - .6, GB - .2, .03, _tint(GLASS, .9 + .12 * r.random()))
            m.block("concrete", w, 0, TOP - PAR, w.L, PAR, 0, .12, panel)
            m.block("metal", w, 0, TOP - .12, w.L, .12, 0, .16, COPING)
        # entrances: glass box + canopy
        for e, at, wd, kind in PORTALS:
            w = ws[e]
            u0, u1 = max(.3, at - wd / 2), min(w.L - .3, at + wd / 2)
            h = 7.2 if kind == "main" else 6.2
            m.panel("glass", w, u0, BASE, u1 - u0, h, .07, GLASS_D)
            m.block("metal_dark", w, u0 - .3, BASE + h, u1 - u0 + .6, .3, .07, 3.2 if kind == "main" else 2.4, STEEL)
        # the name on the main portal fascia + north facade
        w = ws[28]
        u0, u1 = 41.5 - 8, 41.5 + 8
        h = 1.25
        sign_text(m, w, (u0 + u1 - sign_width("SOFIA RING MALL", h)) / 2, BASE + 8.0, h, "SOFIA RING MALL", accent, .08, .16)
        return

    # ============================== lod 0
    for wi, w in enumerate(ws):
        L = w.L
        m.wall("concrete", w, color=_tint(panel, tints[wi]))
        if L < 1.2:
            continue
        # plinth where the ground is low
        m.panel("concrete", w, 0, 0, L, BASE + .35, .03, _tint(PLINTH, .95 + .08 * r.random()))
        # ground floor: shopfront glass + mullions + fascia
        occ = sorted(zones.get(wi, []))
        segs, cur = [], 0.0
        for u0, u1, _ in occ:
            if u0 > cur: segs.append((cur, u0))
            cur = max(cur, u1)
        if cur < L: segs.append((cur, L))
        for u0, u1 in segs:
            if u1 - u0 < .6: continue
            m.panel("glass_shop", w, u0 + .1, BASE, u1 - u0 - .2, GFH - .15, .05, _tint(GFGLASS, .88 + .16 * r.random()))
            nb = max(1, int(round((u1 - u0) / 1.7)))
            for k in range(nb + 1):
                u = min(max(u0 + k * (u1 - u0) / nb - .035, .02), L - .1)
                m.panel("metal", w, u, BASE, .07, GFH - .15, .09, MULL)
            m.panel("metal", w, u0, BASE + GFH - .3, u1 - u0, .1, .09, MULL)   # head rail
        m.panel("plastic", w, 0, BASE + GFH, L, .5, .055, _tint(PANEL_D, tints[wi]))
        m.panel("metal_dark", w, 0, BASE + GFH + .5, L, .1, .07, STEEL)
        # upper: two ribbon bands with spandrels and mullions
        vA = BASE + GFH + .5 + SP1
        vB = vA + GA + SP2
        m.panel("concrete", w, 0, vA - SP1, L, SP1, .04, _tint(SPAND, tints[wi]))
        m.panel("concrete", w, 0, vA + GA, L, SP2, .04, _tint(SPAND, .97))
        m.panel("concrete", w, 0, vB + GB, L, TOP - PAR - vB - GB, .04, _tint(panel, tints[wi]))
        for v0, hh in ((vA, GA), (vB, GB)):
            m.panel("glass", w, .15, v0, L - .3, hh, .045, _tint(GLASS, .9 + .14 * r.random()))
            nb = max(1, int(round(L / 3.2)))
            for k in range(nb + 1):
                u = min(max(k * L / nb - .04, .02), L - .12)
                m.panel("metal", w, u, v0, .08, hh, .08, MULL)
        # parapet + coping
        m.block("concrete", w, 0, TOP - PAR, L, PAR, -.05, .14, _tint(panel, tints[wi]))
        m.block("metal", w, 0, TOP - .12, L, .12, 0, .18, COPING)
        m.panel("metal_dark", w, 0, TOP - PAR - .06, L, .06, .06, STEEL)   # shadow gap under coping

    # ---- tenant light-box signs at the mapped POIs (ground floor)
    for poi in b.get("pois") or []:
        e, at, nm, kd = poi.get("edge"), poi.get("at"), poi.get("name"), poi.get("kind")
        lv = poi.get("level")
        if e is None or at is None or lv not in (None, "0") or not (nm or kd): continue
        w = ws[e]
        wd, hh = 3.2, 1.05
        if at < wd / 2 + .4 or at > w.L - wd / 2 - .4: continue
        u0 = at - wd / 2
        v0 = BASE + GFH - 1.35
        try:
            uv = sign_uv(nm or kd)
        except Exception:
            uv = None
        if uv:
            m.quad("sign", w.at(u0, v0, .12), w.at(u0 + wd, v0, .12), w.at(u0 + wd, v0 + hh, .12),
                   w.at(u0, v0 + hh, .12), uv=uv)
            m.panel("plastic", w, u0 - .06, v0 - .06, wd + .12, hh + .12, .10, STEEL)

    # ---- entrance portals
    for e, at, wd, kind in PORTALS:
        w = ws[e]
        L = w.L
        u0, u1 = max(.3, at - wd / 2), min(L - .3, at + wd / 2)
        main = kind == "main"
        ph = 7.4 if main else (6.6 if kind == "cinema" else 6.2)
        fr = STEEL if kind != "cinema" else "#2c2f33"
        # sign band / solid panel over the portal above the glass (n = .10 keeps it
        # in front of the ribbon mullions behind it)
        m.panel("plastic", w, u0 - .4, BASE + ph + .2, u1 - u0 + .8, TOP - PAR - BASE - ph - .2, .10,
                _tint(PANEL_D, .97))
        # glass wall + frame
        m.panel("glass", w, u0, BASE, u1 - u0, ph, .08, _tint(GLASS_D, .95 + .08 * r.random()))
        nd = max(2, int(round((u1 - u0) / 2.6)))
        for k in range(nd + 1):
            u = min(max(u0 + k * (u1 - u0) / nd - .05, .02), L - .14)
            m.panel("metal_dark", w, u, BASE, .1, ph, .12, fr)
        m.panel("metal_dark", w, u0, BASE + ph - .12, u1 - u0, .12, .12, fr)
        # doors (darker centre bays)
        dw = min(3.6, (u1 - u0) * .4)
        m.panel("glass", w, (u0 + u1) / 2 - dw / 2, BASE + .05, dw, 3.0, .11, "#2b3941")
        # canopy
        m.block("metal_dark", w, u0 - .5, BASE + ph + .05, u1 - u0 + 1.0, .28, .1, 3.6 if main else 2.6, fr)
        m.block("metal", w, u0 - .5, BASE + ph + .33, u1 - u0 + 1.0, .06, .1, 3.6 if main else 2.6, STEEL)
        if main:
            h = 1.25
            tw = sign_width("SOFIA RING MALL", h)
            sign_text(m, w, (u0 + u1 - tw) / 2, BASE + ph + .8, h, "SOFIA RING MALL", accent, .12, .20)
        elif kind == "cinema":
            h = .95
            tw = sign_width("CINEGRAND", h)
            sign_text(m, w, (u0 + u1 - tw) / 2, BASE + ph + .7, h, "CINEGRAND", WHITE, .12, .18)

    # ---- the name high on the long north facade (seen from the Ring Road side):
    # a darker band drawn OVER the top ribbon on this one facade so the letters
    # never land on bare glass (band sits in front of the mullions, n = .12)
    w = ws[20]
    if w.L > 60:
        m.panel("plastic", w, 0, TOP - PAR - 2.2, w.L, 2.2, .12, _tint(PANEL_D, .98))
        h = 1.5
        tw = sign_width("SOFIA RING MALL", h)
        sign_text(m, w, (w.L - tw) / 2, TOP - PAR - 1.85, h, "SOFIA RING MALL", accent, .14, .20)

    # ============================== roof
    zr = z1 - .5
    m.polygon("roof_bitumen", ring, zr, color=roof_c)
    import shapely
    poly = shapely.Polygon(ring)
    inner = poly.buffer(-9)
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    ang = 69.0                                    # long-axis bearing (edge 20)
    # AC units in neat rows parallel to the long facade (real roofs are organised,
    # not sprinkled); kept low so the parapet hides them from street level
    cx, cy = poly.centroid.x, poly.centroid.y
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    vx, vy = -uy, ux
    k = 0
    for across in (-30.0, 0.0, 30.0):
        for along in range(-144, 145, 16):
            gx, gy = cx + ux * along + vx * across, cy + uy * along + vy * across
            if not inner.contains(shapely.Point(gx, gy)): continue
            k += 1
            if k % 2: continue
            m.box("metal", (gx, gy, zr + .22), (2.2, 1.5, .44), ang, _tint(MULL, .9 + .2 * r.random()))
            m.box("metal_dark", (gx, gy, zr + .46), (2.3, 1.6, .05), ang, STEEL)
    # skylight strips over the sales halls (parallel to the long facade)
    for gx, gy in ((5262, -5830), (5210, -5860), (5160, -5890)):
        if inner.contains(shapely.Point(gx, gy)):
            m.box("glass", (gx, gy, zr + .3), (26, 3.0, .6), ang, _tint(GLASS, 1.0))
            m.box("metal", (gx, gy, zr + .62), (26.5, 3.4, .08), ang, STEEL)
    # plant housings near the two ends
    for gx, gy in ((5130, -5860), (5390, -5930)):
        if inner.contains(shapely.Point(gx, gy)):
            m.box("concrete", (gx, gy, zr + 1.2), (9, 5, 2.4), ang, _tint(PANEL_D, .9))
            m.box("metal", (gx, gy, zr + 2.45), (9.4, 5.4, .1), ang, STEEL)