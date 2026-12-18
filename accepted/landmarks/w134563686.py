"""w134563686 — IKEA Sofia (Околовръстен път 216, Simeonovo East, opened 2004).

The real building is the classic first-generation IKEA box: a single tall hall
(OSM footprint ~163 x 126 m, eaves 11.4 m) clad in IKEA-blue ribbed steel sheet,
with a white fascia band at the roof line and a grey concrete plinth. The
entrance - the one people see from the big parking lot on the WNW - is marked by
the iconic YELLOW portal: two yellow pylons and a lintel framing the glass entry
wall, with the blue oval IKEA logo (yellow letters) mounted on the blue wall
above it. A second, smaller yellow-framed exit door sits further down the same
facade; the restaurant ("ИКЕА Ресторант", level 1) glazes the north facade right
at the entrance corner. The long side walls are plain ribbed blue (the mapped
party walls carry no windows). Flat roof: membrane, parapet, AC rows, vents.

Wall-local frame: u along the wall, v up from b.z0, n outwards. Ground zg sits
at BASE = zg - z0 above the wall base.

Params: wall_color, roof_color, accent (logo letters stay blue on yellow)."""
import math
from ks import Wall

# ------------------------------------------------------------------ palette
BLUE = "#0d4c8a"         # IKEA blue ribbed steel (sun-faded, not electric)
BLUE_D = "#0a4478"       # rib shadow / recessed bays
WHITE = "#e9e7e0"        # fascia band at the roof line
PLINTH = "#8f8b82"       # concrete base
YELLOW = "#f2c200"       # portal + logo (the only saturated colour)
GLASS_D = "#2f3d46"      # entrance glass
GLASS = "#48606c"        # restaurant glazing
STEEL = "#3a3f44"        # frames, coping, vents
ROOF = "#5e5b56"         # roof membrane (dark dusty grey; sunlight washes it lighter)
MIXED = "#41688f"        # lod2 flat (blue massing)

# ------------------------------------------------------------------ levels (m above zg)
FASCIA = 1.5             # white band at the top
UPSTAND = .55            # white parapet upstand above the eaves (hides the deck)
PLINTH_H = 1.0           # grey band above ground
PORT_H = 7.0             # yellow portal height
LOGO_H = 2.0             # logo oval height

# ------------------------------------------------------------------ block letters (strokes, 5 x 7 grid)
GL = {
    "I": [(.55, .2, .55, 6.8)],
    "K": [(.55, .2, .55, 6.8), (.55, 3.2, 4.5, 6.8), (.55, 3.2, 4.5, .2)],
    "E": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, 3.6, 4.2, 3.6), (.3, .55, 4.7, .55)],
    "A": [(.5, .2, 2.2, 6.8), (4.5, .2, 2.8, 6.8), (1.2, 2.6, 3.8, 2.6)],
    "Р": [(.55, .2, .55, 6.8), (.3, 6.45, 4.2, 6.45), (4.45, 3.4, 4.45, 6.6), (.3, 3.5, 4.7, 3.5)],
    "Е": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, 3.6, 4.2, 3.6), (.3, .55, 4.7, .55)],
    "С": [(.55, .2, .55, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55)],
    "Т": [(.3, 6.45, 4.7, 6.45), (2.5, .2, 2.5, 6.45)],
    "О": [(.55, .2, .55, 6.8), (4.45, .2, 4.45, 6.8), (.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55)],
    "Н": [(.55, .2, .55, 6.8), (4.45, .2, 4.45, 6.8), (.55, 3.2, 4.45, 3.2)],
    "З": [(.3, 6.45, 4.7, 6.45), (.3, .55, 4.7, .55), (.3, 3.5, 4.7, 3.5), (4.45, 3.4, 4.45, 6.6), (4.45, .4, 4.45, 3.6)],
    "Х": [(.4, .2, 4.6, 6.8), (4.6, .2, .4, 6.8)],
    "Д": [(.8, .9, .8, 6.6), (4.2, .9, 4.2, 6.6), (.8, 6.45, 4.2, 6.45), (.2, .55, 4.8, .55)],
}
ADV = {"I": 2.4, " ": 3.0}
NAME = "ИКЕА РЕСТОРАНТ"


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


def logo_oval(m, w, uc, vc, h, n0=.06, n1=.16, fg=YELLOW):
    """Blue oval with yellow IKEA letters (the real logo), centred at wall-local (uc, vc)."""
    a, b = h * 1.55, h / 2                      # semi-axes
    P = [(uc + a * math.cos(t), vc + b * math.sin(t)) for t in
         [math.pi * 2 * k / 20 for k in range(20)]]
    c = w.at(uc, vc, n1)
    for k in range(20):
        p, q = P[k], P[(k + 1) % 20]
        m.tri("plastic", [c, w.at(*p, n1), w.at(*q, n1)], color=BLUE_D)
    s = "IKEA"
    hh = h * .58
    tw = sign_width(s, hh)
    sign_text(m, w, uc - tw / 2, vc - hh / 2, hh, s, fg, n1 + .01, n1 + .07, t=1.1)


def _tint(c, f):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * f))) for i in (0, 2, 4))


def _walls(ring, z0, z1):
    return [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]


# mapped entrance / exit / restaurant (edge, u, kind)
ENTR = [(8, 25.6, "in"), (10, 45.8, "out")]
REST = (7, 8.0)                                    # restaurant band centre on e7

# ------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b["ring"]]
    N = len(ring)
    BASE = zg - z0
    TOP = z1 - z0
    blue = P.get("wall_color", BLUE)
    roof_c = P.get("roof_color", ROOF)
    ws = _walls(ring, z0, z1)

    def facade_wall(w, wi, lod):
        """ribbed blue cladding + plinth + white fascia; returns nothing"""
        L = w.L
        m.wall("metal", w, color=_tint(blue, .96 + .06 * r.random()))
        if L < 1.2: return
        m.panel("concrete", w, 0, 0, L, BASE + PLINTH_H, .03, _tint(PLINTH, .95 + .08 * r.random()))
        # vertical ribs (subtle alternation - sun catches them, not stripes)
        nb = max(1, int(round(L / 1.1)))
        for k in range(nb):
            u = k * L / nb
            m.panel("metal", w, u, BASE + PLINTH_H, .09, TOP - FASCIA - BASE - PLINTH_H, .06,
                    _tint(blue, .95 + .05 * (k % 2)))
        # horizontal sheet seams every 3 m so the wall reads as cladding, not paper
        vs = BASE + PLINTH_H + 3.0
        while vs < TOP - FASCIA - 1.0:
            m.panel("metal", w, 0, vs, L, .06, .07, _tint(blue, .80))
            vs += 3.0
        m.panel("plastic", w, 0, TOP - FASCIA, L, FASCIA - .15, .05, WHITE)
        m.block("concrete", w, 0, TOP - .15, L, .15, -.05, .14, WHITE)
        # white parapet upstand above the eaves so the roof deck is never seen
        # (no dark coping strip on top: it aliases into a dotted line at distance)
        m.block("concrete", w, 0, TOP, L, UPSTAND, -.05, .10, WHITE)

    # ============================== lod 2
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=MIXED, top_color=roof_c)
        return

    # ============================== lod 1
    if lod == 1:
        m.prism("metal", ring, z0, z1, [], top=True, color=blue, top_color=roof_c)
        for wi, w in enumerate(ws):
            if w.L < 1.2: continue
            m.panel("concrete", w, 0, 0, w.L, BASE + PLINTH_H, .03, PLINTH)
            m.panel("plastic", w, 0, TOP - FASCIA, w.L, FASCIA - .15, .05, WHITE)
            m.block("concrete", w, 0, TOP, w.L, UPSTAND, -.05, .10, WHITE)
        for e, at, kind in ENTR:
            w = ws[e]
            u0, u1 = at - (5.5 if kind == "in" else 3.2), at + (5.5 if kind == "in" else 3.2)
            h = PORT_H if kind == "in" else 4.6
            m.panel("glass", w, u0, BASE, u1 - u0, h, .07, GLASS_D)
            m.block("plastic", w, u0 - 1.2, BASE, 1.2, h + 1.2, .07, 1.4, YELLOW)
            m.block("plastic", w, u1, BASE, 1.2, h + 1.2, .07, 1.4, YELLOW)
            m.block("plastic", w, u0 - 1.2, BASE + h, u1 - u0 + 2.4, 1.2, .07, 1.4, YELLOW)
        logo_oval(m, ws[8], 25.6, BASE + PORT_H + 1.95, LOGO_H, .07, .15)
        return

    # ============================== lod 0
    for wi, w in enumerate(ws):
        facade_wall(w, wi, lod)
    # corner downpipes
    for i in range(N):
        w = ws[i]
        if w.L > 6:
            m.tube("metal", [w.at(w.L - .25, BASE + .2, .1), w.at(w.L - .25, TOP - FASCIA, .1)], .06, 6, STEEL)

    # ---- main entrance portal (edge 8) and exit (edge 10)
    for e, at, kind in ENTR:
        w = ws[e]
        half = 5.5 if kind == "in" else 3.2
        u0, u1 = at - half, at + half
        h = PORT_H if kind == "in" else 4.6
        pw = 1.2 if kind == "in" else .7
        # yellow pylons + lintel
        m.block("plastic", w, u0 - pw, BASE, pw, h + 1.3, .05, 1.5, YELLOW)
        m.block("plastic", w, u1, BASE, pw, h + 1.3, .05, 1.5, YELLOW)
        m.block("plastic", w, u0 - pw, BASE + h, u1 - u0 + 2 * pw, 1.3, .05, 1.5, YELLOW)
        m.block("metal_dark", w, u0 - pw, BASE + h + 1.3, u1 - u0 + 2 * pw, .1, .05, 1.55, STEEL)
        # glass entry wall + doors
        m.panel("glass", w, u0, BASE, u1 - u0, h, .08, _tint(GLASS_D, .95 + .08 * r.random()))
        nb = max(2, int(round((u1 - u0) / 2.2)))
        for k in range(nb + 1):
            u = u0 + k * (u1 - u0) / nb
            m.panel("metal_dark", w, u - .05, BASE, .1, h, .11, STEEL)
        dw = min(3.2, (u1 - u0) * .45)
        m.panel("glass", w, at - dw / 2, BASE + .05, dw, 2.8, .12, "#26343c")
        if kind == "in":
            logo_oval(m, w, at, BASE + PORT_H + 1.95, LOGO_H, .07, .17)
        else:
            h2 = .8
            sign_text(m, w, at - sign_width("ИЗХОД", h2) / 2, BASE + h + 1.5, h2, "ИЗХОД", YELLOW, .07, .14)

    # ---- restaurant: glazed level-1 band + sign on the north facade (e7)
    w = ws[REST[0]]
    u0, u1 = REST[1] - 9, REST[1] + 9
    u0, u1 = max(.4, u0), min(w.L - .4, u1)
    v0 = BASE + 4.9
    m.panel("glass", w, u0, v0, u1 - u0, 2.6, .07, _tint(GLASS, .92 + .1 * r.random()))
    nb = max(2, int(round((u1 - u0) / 2.4)))
    for k in range(nb + 1):
        m.panel("metal", w, u0 + k * (u1 - u0) / nb - .04, v0, .08, 2.6, .10, STEEL)
    m.block("metal", w, u0 - .2, v0 - .25, u1 - u0 + .4, .25, .07, .9, STEEL)     # balcony slab
    m.tube("metal", [w.at(u0, v0 + 1.05, .85), w.at(u1, v0 + 1.05, .85)], .03, 5, STEEL)
    h = .95
    sign_text(m, w, (u0 + u1 - sign_width(NAME, h)) / 2, v0 + 2.9, h, NAME, YELLOW, .07, .15)

    # ---- a few roof-level vents / extract louvres on the blank walls
    for e, us in ((2, (20, 50, 80)), (4, (12, 36)), (5, (18, 44, 70)), (11, (25, 60, 90))):
        w = ws[e]
        for u in us:
            if u > w.L - 3: continue
            m.block("metal", w, u - 1.2, TOP - FASCIA - 1.6, 2.4, 1.2, .06, .5, _tint(STEEL, 1.1))
            for s in range(4):
                m.panel("metal_dark", w, u - 1.1, TOP - FASCIA - 1.5 + s * .3, 2.2, .12, .55, STEEL)

    # ============================== roof
    m.polygon("roof_bitumen", ring, z1, color=roof_c)
    import shapely
    poly = shapely.Polygon(ring)
    inner = poly.buffer(-8)
    ang = 75.0
    cx, cy = poly.centroid.x, poly.centroid.y
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    vx, vy = -uy, ux
    # AC units in two neat rows parallel to the long facade, like the real roof
    for across in (-20.0, 20.0):
        for along in range(-84, 85, 14):
            gx, gy = cx + ux * along + vx * across, cy + uy * along + vy * across
            if not inner.contains(shapely.Point(gx, gy)): continue
            m.box("metal", (gx, gy, z1 + .25), (2.4, 1.6, .5), ang, _tint(STEEL, 1.25))
            m.box("metal_dark", (gx, gy, z1 + .52), (2.5, 1.7, .05), ang, STEEL)
    for gx, gy in ((5560, -6040), (5520, -5990)):
        if inner.contains(shapely.Point(gx, gy)):
            m.box("concrete", (gx, gy, z1 + 1.1), (8, 5, 2.2), ang, _tint(PLINTH, 1.0))
            m.box("metal", (gx, gy, z1 + 2.25), (8.4, 5.4, .1), ang, STEEL)