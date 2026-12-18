"""Къща-музей "Александър Божинов" - a 1920s villa of Lozenets (Николай Павлович 5).

A two-storey country villa of the young Sofia: cream plaster with white trim on
a grey stone plinth, a columned entrance canopy over the double door with the
museum's two-line name board above it, tall white-framed windows, a one-storey
bay window on the south-east street side, a string course between the floors
and a low hipped tile roof with a chimney. The data gives a 10.1 x 9.0 m volume,
2 floors of 3.1 m up to 6.2 m; the entrance is on the north-east (main street)
side at u=6.9; every side is free-standing.

Params: wall_color, accent (trim), roof_color."""
import math
from ks import Wall, Opening
from parts.windows import window
from parts.roofs import pitched_roof
from parts.clutter import downpipe

WALL = "#ddd2b4"          # sun-faded cream plaster
TRIM = "#f0e9d6"          # white-painted trim
STONE = "#b0a794"         # grey stone plinth
ROOF = "#8f4a35"          # dark red-brown tile
WOOD = "#5c3d28"          # entrance door
GLASS = "#46525c"         # window glass
INK = "#26262a"           # letters on the name board

# --------------------------------------------------------------- block letters
# glyphs on a 5 x 7 grid: ("r", x0, y0, x1, y1) rect, ("q", 4 corner points)
GL = {
    "А": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 6, 4, 7), ("r", 1, 2.8, 4, 3.8)],
    "Б": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 3.2, 4.4, 4.2), ("r", 3.4, 0, 4.4, 4.2), ("r", 1, 0, 4.4, 1)],
    "В": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.2, 7), ("r", 3.4, 3.6, 4.4, 7), ("r", 1, 3.2, 4.2, 4.2), ("r", 3.4, 0, 4.4, 3.6), ("r", 1, 0, 4.2, 1)],
    "Е": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 3.2, 4.0, 4.2), ("r", 1, 0, 4.4, 1)],
    "З": [("r", 0.6, 6, 4.4, 7), ("r", 3.4, 3.6, 4.4, 7), ("r", 1.4, 3.0, 4.4, 4.0), ("r", 3.4, 0, 4.4, 3.4), ("r", 0.6, 0, 4.4, 1)],
    "И": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0, 0), (1, 0), (5, 7), (4, 7))],
    "Й": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0, 0), (1, 0), (5, 7), (4, 7)), ("r", 1.6, 7.5, 3.4, 8.1)],
    "К": [("r", 0, 0, 1, 7), ("q", (1.0, 3.9), (2.1, 3.9), (5.0, 7.0), (3.9, 7.0)), ("q", (1.0, 3.1), (2.1, 3.1), (5.0, 0.0), (3.9, 0.0))],
    "Л": [("r", 4, 0, 5, 7), ("r", 0, 6, 5, 7), ("q", (0, 0), (1.0, 0), (1.9, 6), (0.9, 6))],
    "Д": [("r", 0.8, 6, 4.2, 7), ("q", (0.8, 6), (1.8, 6), (1.0, 0), (0.0, 0)), ("q", (3.2, 6), (4.2, 6), (5.0, 0), (4.0, 0))],
    "Ж": [("r", 2.4, 0, 2.6, 7),
          ("q", (2.4, 3.8), (2.6, 3.8), (1.7, 7.0), (0.6, 7.0)), ("q", (2.4, 3.2), (2.6, 3.2), (1.7, 0.0), (0.6, 0.0)),
          ("q", (2.4, 3.8), (2.6, 3.8), (3.3, 7.0), (4.4, 7.0)), ("q", (2.4, 3.2), (2.6, 3.2), (3.3, 0.0), (4.4, 0.0))],
    "М": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("q", (0.4, 7), (1.5, 7), (2.9, 1.0), (2.0, 1.0)), ("q", (3.5, 7), (4.6, 7), (3.0, 1.0), (2.1, 1.0))],
    "Н": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 3, 4, 4)],
    "О": [("r", 0, 0, 1, 7), ("r", 4, 0, 5, 7), ("r", 1, 6, 4, 7), ("r", 1, 0, 4, 1)],
    "Р": [("r", 0, 0, 1, 7), ("r", 1, 4, 4.2, 5), ("r", 3.4, 1.6, 4.4, 5), ("r", 1, 1.6, 4.4, 2.6)],
    "С": [("r", 0, 0, 1, 7), ("r", 1, 6, 4.4, 7), ("r", 1, 0, 4.4, 1)],
    "Т": [("r", 0, 6, 5, 7), ("r", 2, 0, 3, 6)],
    "У": [("q", (0, 7), (1.1, 7), (2.9, 2.6), (2.0, 2.6)), ("q", (3.9, 7), (5, 7), (3.0, 2.6), (2.1, 2.6)), ("r", 2, 0, 3, 3.2)],
    "Ъ": [("r", 0, 0, 1, 7), ("r", 1, 4.6, 2.4, 5.6), ("r", 1.4, 2.6, 2.4, 5.6), ("r", 2.4, 6, 5, 7), ("r", 3.2, 0, 4.2, 6)],
    "Щ": [("r", 0, 0, 1, 7), ("r", 2, 0, 3, 7), ("r", 4, 0, 5, 7), ("r", 0, 0, 5, 1), ("r", 3.7, -1.5, 4.3, 0)],
    "-": [("r", 1, 3.2, 4, 4.2)],
}


def _area(q):
    return sum((q[i][0] - q[0][0]) * (q[(i + 1) % 4][1] - q[0][1])
               - (q[(i + 1) % 4][0] - q[0][0]) * (q[i][1] - q[0][1]) for i in range(4))


def _text(m, w, u, v, h, s, color, n=.06):
    """Flat block-Cyrillic letters on a wall, u,v = lower left, h = cap height."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if st[0] == "r":
                    _, x0, y0, x1, y1 = st
                    q = [(x + x0 * sc, v + y0 * sc), (x + x1 * sc, v + y0 * sc),
                         (x + x1 * sc, v + y1 * sc), (x + x0 * sc, v + y1 * sc)]
                else:
                    q = [(x + p[0] * sc, v + p[1] * sc) for p in st[1:5]]
                    if _area(q) < 0:
                        q = q[::-1]
                m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else 6.0)
    return x - u - sc


def _text_w(s, h):
    return (sum(3.0 if c == " " else 6.0 for c in s) - 1.0) * h / 7.0


def _shade(c, k):
    x = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{min(255, round(v * (1 + k))):02x}" for v in x)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    oc = P.get("wall_color") or WALL
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    st = 3.1                                   # storey height
    ST = zg + st                               # string course / floor line
    Corn = 0.3                                 # cornice height
    n = len(ring)

    # windows per edge as (u_left, u_right, z_sill, h); the tall one is the door
    ground = {3: [(1.4, 2.8, zg + .85, 1.7), (4.0, 5.4, zg + .85, 1.7),
                  (8.4, 9.8, zg + .85, 1.7), (5.9, 7.9, zg, 2.7)],
              2: [(1.6, 3.0, zg + .85, 1.7), (6.0, 7.4, zg + .85, 1.7)],
              1: [(1.95, 3.25, zg + .85, 1.6), (6.75, 8.05, zg + .85, 1.6)],
              0: [(3.95, 5.05, zg + .9, 1.5)]}
    upper = {3: [(1.325, 2.675, zg + 3.65, 1.7), (3.725, 5.075, zg + 3.65, 1.7),
                 (8.525, 9.875, zg + 3.65, 1.7)],
             2: [(1.1, 2.3, zg + 3.75, 1.6), (6.7, 7.9, zg + 3.75, 1.6)],
             1: [(1.95, 3.25, zg + 3.75, 1.6), (6.75, 8.05, zg + 3.75, 1.6)],
             0: [(3.95, 5.05, zg + 3.75, 1.5)]}

    if lod == 2:                               # far: massing and colours only
        m.prism("flat", ring, z0, z1, b.holes, color=oc)
        m.polygon("flat", ring, z1 + .02, b.holes, rc)
        a, f2 = ring[2], _unit(ring[3], ring[2])
        n2 = (f2[1], -f2[0])
        box = [(a[0] + f2[0] * u + n2[0] * d, a[1] + f2[1] * u + n2[1] * d)
               for u, d in ((3.15, 0), (5.85, 0), (5.85, .8), (3.15, .8))]
        m.prism("flat", box, ST + .06, zg + 5.84, [], color=oc)
        return

    for i in range(n):
        w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
        ops = [Opening(a, v - z0, bb - a, h, .16) for a, bb, v, h in ground.get(i, ())] + \
              [Opening(a, v - z0, bb - a, h, .16) for a, bb, v, h in upper.get(i, ())]
        m.wall("plaster", w, ops, color=oc)
        # stone plinth, split around the entrance on the main side
        segs = [(0, w.L)] if i != 3 else [(0, 5.75), (8.05, w.L)]
        for a, bb in segs:
            m.block("stone", w, a, 0, bb - a, zg + .75 - z0, 0, .06, STONE)
        # string course at the floor line, cornice at the eaves
        m.block("plaster", w, 0, ST - .06 - z0, w.L, .16, 0, .05, _shade(tc, -.08))
        m.block("plaster", w, 0, z1 - Corn - z0, w.L, Corn, 0, .13, _shade(tc, -.06))
        # windows
        if not lod:
            for a, bb, v, h in ground.get(i, ()):
                if h < 2.5:
                    window(m, w, a + .08, v - z0 + .08, bb - a - .16, h - .16, 0, "white", r, sill=True, depth=.12)
            for a, bb, v, h in upper.get(i, ()):
                window(m, w, a + .08, v - z0 + .08, bb - a - .16, h - .16, 0, "white", r, sill=True, depth=.12)
        elif lod == 1:
            for a, bb, v, h in list(ground.get(i, ())) + list(upper.get(i, ())):
                if h > 2.5:
                    m.panel("door", w, a, v - z0, bb - a, h, .02, WOOD)
                else:
                    m.panel("glass", w, a, v - z0, bb - a, h, .02, GLASS)
        if not lod and i == 3:
            downpipe(m, w, .12, 0, w.H)
        if not lod and i == 2:
            downpipe(m, w, w.L - .12, 0, w.H)

    if lod < 2:
        _entrance(m, Wall(ring[3], ring[0], z0, z1), zg, z0, tc, r, lod)
    if not lod:
        _bay(m, Wall(ring[2], ring[3], z0, z1), zg, z0, ST, tc, r, oc)

    pitched_roof(m, b, z1, lod, r, kind="hipped", pitch=30, overhang=.42, color=rc, chimneys=1)


def _unit(p, q):
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    return (d[0] / L, d[1] / L)


def _entrance(m, w, zg, z0, tc, r, lod):
    """Columned canopy, double door and the museum name board on the main side."""
    uc = 6.9
    # white surround of the portal
    for a, bb in ((uc - 1.15, uc - .95), (uc + .95, uc + 1.15)):
        m.block("plaster", w, a, zg - z0, bb - a, 2.95, 0, .07, tc)
    m.block("plaster", w, uc - 1.15, zg + 2.7 - z0, 2.3, .25, 0, .07, tc)
    # recessed double door with a fanlight above
    m.panel("door", w, uc - .95, zg + .02 - z0, .9, 2.3, -.12, WOOD)
    m.panel("door", w, uc + .05, zg + .02 - z0, .9, 2.3, -.12, WOOD)
    m.panel("glass", w, uc - .95, zg + 2.4 - z0, 1.9, .26, -.12, GLASS)
    if lod:
        return
    # canopy slab with a drip lip, carried by two square columns on plinths
    m.block("plaster", w, uc - 1.4, zg + 2.95 - z0, 2.8, .16, 0, 1.0, tc)
    m.block("plaster", w, uc - 1.4, zg + 3.11 - z0, 2.8, .06, .88, 1.04, _shade(tc, -.05))
    gz = z0 + (zg - z0) - .19                        # street at the door
    for s in (-1, 1):
        cu = uc + s * 1.28
        m.block("plaster", w, cu - .11, gz - z0 + .18, .22, zg + 2.95 - gz - .18, .80, 1.02, tc)
        m.block("plaster", w, cu - .15, gz - z0, .30, .20, .78, 1.04, _shade(tc, -.06))   # base
        m.block("plaster", w, cu - .15, zg + 2.83 - z0, .30, .12, .78, 1.04, tc)          # cap
    # broad steps down to the pavement
    a, f = w.p, w.d
    nn = (f[1], -f[0])
    rot = math.degrees(math.atan2(f[1], f[0]))
    for k, (f0, f1, zt, wd) in enumerate(((.02, .38, zg - .095, 2.7), (.38, .74, zg - .19, 2.9))):
        cx = a[0] + f[0] * uc + nn[0] * (f0 + f1) / 2
        cy = a[1] + f[1] * uc + nn[1] * (f0 + f1) / 2
        m.box("stone", (cx, cy, (zt + gz - .12) / 2), (wd, f1 - f0, zt - gz + .12), rot,
              _shade(STONE, .04 + .03 * k))
    # name board with the two lines of the museum's name
    bw = 2.7
    m.block("plaster", w, uc - bw / 2, zg + 3.35 - z0, bw, .9, 0, .08, tc)
    s1, s2 = "КЪЩА-МУЗЕЙ", "АЛЕКСАНДЪР БОЖИНОВ"
    c1, c2 = .25, .17
    _text(m, w, uc - _text_w(s1, c1) / 2, zg + 3.93 - z0, c1, s1, INK, n=.1)
    _text(m, w, uc - _text_w(s2, c2) / 2, zg + 3.44 - z0, c2, s2, INK, n=.1)
    # dark bracket lanterns beside the portal
    for s in (-1, 1):
        lu = uc + s * 1.62
        m.block("metal", w, lu - .05, zg + 2.62 - z0, .10, .34, 0, .05, "#33322f")     # plate
        m.block("metal", w, lu - .02, zg + 2.62 - z0, .04, .04, .05, .30, "#33322f")   # arm
        m.block("metal", w, lu - .08, zg + 2.36 - z0, .16, .26, .22, .38, "#33322f")   # lantern
        m.panel("glass", w, lu - .055, zg + 2.40 - z0, .11, .17, .385, "#d8c9a0")


def _bay(m, w, zg, z0, ST, tc, r, oc):
    """One-storey bay window on the south-east street side: slab, three faces
    with windows, cap slab.  Sits between the flanking upper windows."""
    bu, bw, proj = 4.5, 2.7, .8
    bz0, bz1 = ST + .16, zg + 5.7
    f = w.d
    nn = (f[1], -f[0])
    P2 = lambda u, d: (w.p[0] + f[0] * u + nn[0] * d, w.p[1] + f[1] * u + nn[1] * d)
    # bottom slab and cap
    m.block("plaster", w, bu - bw / 2 - .1, bz0 - .14 - z0, bw + .2, .14, 0, proj + .06, _shade(tc, -.04))
    m.block("plaster", w, bu - bw / 2 - .12, bz1 - z0, bw + .24, .14, 0, proj + .1, tc)
    m.block("plaster", w, bu - bw / 2 - .12, bz1 - .06 - z0, bw + .24, .2, proj + .04, proj + .14, _shade(tc, -.05))
    # three faces, each with its own window
    wF = Wall(P2(bu - bw / 2, proj), P2(bu + bw / 2, proj), bz0, bz1)
    wL = Wall(P2(bu - bw / 2, 0), P2(bu - bw / 2, proj), bz0, bz1)
    wR = Wall(P2(bu + bw / 2, proj), P2(bu + bw / 2, 0), bz0, bz1)
    m.wall("plaster", wF, [Opening(.275, (zg + 3.55) - bz0, .95, 1.9, .12),
                           Opening(1.475, (zg + 3.55) - bz0, .95, 1.9, .12)], color=oc)
    m.wall("plaster", wL, [Opening(.15, (zg + 3.7) - bz0, .5, 1.5, .1)], color=oc)
    m.wall("plaster", wR, [Opening(.15, (zg + 3.7) - bz0, .5, 1.5, .1)], color=oc)
    window(m, wF, .275, (zg + 3.55) - bz0, .95, 1.9, 0, "white", r, sill=False, depth=.1)
    window(m, wF, 1.475, (zg + 3.55) - bz0, .95, 1.9, 0, "white", r, sill=False, depth=.1)
    window(m, wL, .15, (zg + 3.7) - bz0, .5, 1.5, 0, "white", r, sill=False, depth=.08)
    window(m, wR, .15, (zg + 3.7) - bz0, .5, 1.5, 0, "white", r, sill=False, depth=.08)