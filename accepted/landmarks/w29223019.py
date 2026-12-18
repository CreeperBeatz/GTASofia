"""Минно-електромеханичен факултет (Faculty of Mining and Electromechanical
Engineering, Mining University "St. Ivan Rilski"), Darvenitsa North, cell c35_-2.

The real building: a four-storey (14.9 m eaves, storey 3.7 m) socialist-era
faculty block with a folded zigzag plan: two long 4-storey bands meeting at
about 90 degrees, the outer fold turning the corner toward the street.
Sun-faded beige plaster, a grey plinth band, an ochre string course at each
floor line, regular punched windows with white frames and sills, flat bitumen
roof behind a plaster parapet. The main entrance (per the data on the long
north-west face, edge 3) is a projecting plaster portal with a wide glass
door, a concrete canopy and the name in dark stroke lettering:
    МИННО-ЕЛЕКТРОМЕХАНИЧЕН
    ФАКУЛТЕТ
A second, smaller door on edge 2 carries the university library sign.

Params: wall_color, accent (portal + bands tint), roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.clutter import ac_unit

# ------------------------------------------------------------------ palette (muted, sun-faded)
WALL_COLS = ("#d0c8b5", "#cac3b0", "#d4ccb9")     # faded beige plaster
PLINTH = "#827d70"                                # grey plinth band
BAND_COL = "#b2a48a"                              # ochre string course
CANOPY = "#b1aca0"                                # concrete canopy / landing
FRAME = "#3c4044"                                 # entrance door frames, dark aluminium
SIGN_TX = "#43474b"                               # dark grey lettering on the plaster
DECK = "#615f59"                                  # bitumen roof deck
PAR_H = .60                                       # parapet height above the eaves

PORT_U0, PORT_U1 = 64.5, 72.5                     # portal span on edge 3 (72.72 m wall, entrance at 68.92)
PORT_OUT = 1.10                                   # portal projection
PORT_TOP = 4.45                                   # portal head above the ground floor
ENT_EDGE = 3
SIDE_EDGE, SIDE_U = 2, 25.13                      # library door on edge 2 (27.55 m wall)


def _shade(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ------------------------------------------------------------------ stroke lettering (Cyrillic caps, thin stroke)
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)), ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.42, .93)), ((.42, .93), (.42, .55)), ((0, .55), (.42, .55)),
          ((0, .55), (.48, .55)), ((.48, .55), (.48, .06)), ((.48, .06), (0, .06))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.50, .93))],
    "Д": [((0, .10), (.55, .10)), ((.06, .10), (.06, .93)), ((.49, .10), (.49, .93)), ((.06, .93), (.49, .93)), ((.02, .10), (.02, 0)), ((.53, .10), (.53, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Ж": [((.295, 0), (.295, .93)), ((.295, .46), (0, .93)), ((.295, .46), (0, 0)),
          ((.295, .46), (.59, .93)), ((.295, .46), (.59, 0))],
    "З": [((.55, 0), (.55, .93)), ((.02, .93), (.55, .93)), ((.08, .465), (.55, .465)), ((.02, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((0, .93), (.59, 0)), ((.59, 0), (.59, .93))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "М": [((0, 0), (0, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93)), ((.59, .93), (.59, 0))],
    "Н": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .93), (.59, .46)), ((.59, .46), (0, .46))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14)), ((.30, .30), (.10, .30)), ((.10, .30), (.02, 0))],
    "Ф": [((.295, -.06), (.295, .99)), ((0, .24), (.59, .24)), ((0, .72), (.59, .72)), ((0, .24), (0, .72)), ((.59, .24), (.59, .72))],
    "Х": [((0, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Ч": [((0, .93), (0, .38)), ((0, .38), (.55, .38)), ((.55, .38), (.55, .93)), ((.55, .38), (.55, 0))],
    "Я": [((.44, 0), (.44, .93)), ((.10, .93), (.44, .93)), ((.10, .93), (.10, .52)), ((.10, .52), (.44, .52)), ((.10, .52), (0, 0))],
}


def _text_width(s, h):
    adv = sum((.40 if c == " " else .80) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .40 * h
            continue
        for a, b in GLYPHS.get(ch, GLYPHS["О"]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .12 * h, n, color)
        x += .80 * h


def sign_block(m, pw, dv):
    """The name, two lines centred over the portal (u is relative to the portal front)."""
    s1, s2 = "МИННО-ЕЛЕКТРОМЕХАНИЧЕН", "ФАКУЛТЕТ"
    h1, h2 = .28, .38
    cx = pw.L / 2
    sign_text(m, pw, cx - _text_width(s1, h1) / 2, dv + 3.90, h1, s1, SIGN_TX, .03)
    sign_text(m, pw, cx - _text_width(s2, h2) / 2, dv + 3.55, h2, s2, SIGN_TX, .03)


# ------------------------------------------------------------------ helpers
def parapet(m, ring, z, col):
    """Plaster parapet + metal cap around the outline (own copy so the colour matches the walls)."""
    t = .15
    m.sweep("plaster", [(-t, 0.), (-t, PAR_H), (t, PAR_H), (t, 0.)], ring, z, closed=True, color=col)
    m.sweep("metal_dark", [(-.24, PAR_H - .02), (-.24, PAR_H + .05), (.24, PAR_H + .05), (.24, PAR_H - .02)],
            ring, z, closed=True, color="#5c5f63")


def library_door(m, w, lod, r, col, dv):
    """Small recessed door with a flat canopy and the library sign above it."""
    u0, u1 = SIDE_U - 1.2, SIDE_U + 1.2
    m.wall("plaster", w, [Opening(u0, dv, u1 - u0, 2.45, depth=.40)], color=col)
    if lod:
        m.panel("glass", w, u0 + .1, dv + .1, u1 - u0 - .2, 2.25, -.30, GLASS)
    else:
        g = -.30
        m.panel("glass", w, u0 + .12, dv + .12, u1 - u0 - .24, 2.21, g, GLASS)
        F = []
        def bar(a0, b0, a1, b1):
            F.append((w.at(a0, b0, g + .04), w.at(a1, b0, g + .04), w.at(a1, b1, g + .04), w.at(a0, b1, g + .04)))
        bar(u0 + .06, dv + .06, u1 - .06, dv + .12)
        bar(u0 + .06, dv + 2.33, u1 - .06, dv + 2.39)
        bar(u0 + .06, dv + .06, u0 + .12, dv + 2.39)
        bar(u1 - .12, dv + .06, u1 - .06, dv + 2.39)
        bar((u0 + u1) / 2 - .03, dv + .12, (u0 + u1) / 2 + .03, dv + 2.39)
        m.tri("metal_dark", [q for quad in F for q in (quad[0], quad[1], quad[2], quad[0], quad[2], quad[3])], color=FRAME)
    m.block("concrete", w, u0 - .5, dv + 2.62, u1 - u0 + 1.0, .16, n0=-.02, n1=.95, color=CANOPY)
    if not lod:
        s = "БИБЛИОТЕКА"
        sign_text(m, w, SIDE_U - _text_width(s, .24) / 2, dv + 2.95, .24, s, SIGN_TX, .02)
        E = w.at(SIDE_U, 0., .5)
        gz = ground(E[0], E[1])
        top, bot = w.z0 + dv - .06, gz - .25
        m.box("concrete", (E[0], E[1], (top + bot) / 2), (3.0, 1.6, max(.3, top - bot)), w.angle, CANOPY)


# ------------------------------------------------------------------ one facade wall
def wall_facade(m, w, lod, r, mat, col, dv, st, levels, skip=None):
    """Regular punched-window grid: plinth, string courses, windows."""
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else mat, w, color=col)
        return
    n = max(1, round(w.L / 3.8))
    s = w.L / n
    ww = max(.9, min(2.0, s - 1.5))
    wins = []
    for f in range(levels):
        sill = .75 if f == 0 else .95
        wh = 2.40 if f == 0 else 2.10
        for k in range(n):
            if skip and skip(f, k * s + (s - ww) / 2, k * s + (s + ww) / 2):
                continue
            wj = min(ww, s - .6) * r.uniform(.94, 1.06)
            stl = r.choice(("white", "white", "white", "white", "white", "brown", "dark", "old"))
            wins.append((f, k * s + (s - wj) / 2, dv + f * st + sill, wj, wh, stl))
    if lod == 2:
        m.wall("flat", w, color=col)
        return
    if lod == 0:
        m.wall(mat, w, [Opening(u, v, wwid, hgt, .16) for _, u, v, wwid, hgt, _ in wins], color=col)
        for f, u, v, wwid, hgt, stl in wins:
            window(m, w, u, v, wwid, hgt, 0, stl, r, sill=r.random() < .82,
                   blind=r.random() < .18 and r.uniform(.12, .5))
    else:
        m.wall(mat, w, color=col)
        for _, u, v, wwid, hgt, _ in wins:
            m.panel("glass", w, u, v, wwid, hgt, .02, GLASS)
    # plinth band and an ochre string course at each floor line
    m.block(mat, w, 0., dv - .55, w.L, .60, n0=-.02, n1=.06, color=PLINTH)
    for f in range(1, levels):
        m.block(mat, w, 0., dv + f * st - .11, w.L, .22, n0=-.02, n1=.045, color=BAND_COL)


# ------------------------------------------------------------------ entrance portal (edge 3, north-west face)
def entrance_portal(m, w, lod, r, col, dv, pcol):
    """Projecting plaster portal with glass door, canopy and the name in lettering."""
    du0, du1 = PORT_U0, PORT_U1
    pw = w.sub(du0, du1, None, w.z0 + dv + PORT_TOP, PORT_OUT)    # front face, PORT_OUT out of the wall
    for uu, order in ((du0, (0, 3, 2, 1)), (du1, (0, 1, 2, 3))):
        pts = [w.at(uu, dv, 0.), w.at(uu, dv, PORT_OUT), w.at(uu, PORT_TOP, PORT_OUT), w.at(uu, PORT_TOP, 0.)]
        m.quad("plaster", *[pts[i] for i in order], color=pcol)
    pts = [w.at(du0, PORT_TOP, 0.), w.at(du1, PORT_TOP, 0.), w.at(du1, PORT_TOP, PORT_OUT), w.at(du0, PORT_TOP, PORT_OUT)]
    m.quad("concrete", pts[0], pts[3], pts[2], pts[1], color=CANOPY)   # soffit, facing down
    # glass door: wide storefront cut into the portal front
    gwd, gh = 4.60, 2.60
    gu = (du1 - du0) / 2 - gwd / 2
    m.wall("plaster", pw, [Opening(gu, dv, gwd, gh, depth=.55)], color=pcol)
    if lod:
        m.panel("glass", pw, gu, dv, gwd, gh, -.45, GLASS)
        sign_block(m, pw, dv)
        return
    g = -.45
    m.panel("glass", pw, gu + .05, dv + .05, gwd - .10, gh - .10, g, GLASS)
    F = []
    def bar(u0, v0, u1, v1):
        F.append((pw.at(u0, v0, g + .04), pw.at(u1, v0, g + .04), pw.at(u1, v1, g + .04), pw.at(u0, v1, g + .04)))
    bar(gu + .02, dv + .02, gu + gwd - .02, dv + .08)                 # threshold
    bar(gu + .02, dv + gh - .08, gu + gwd - .02, dv + gh - .02)       # head
    bar(gu + .02, dv + .02, gu + .08, dv + gh - .02)                  # jambs
    bar(gu + gwd - .08, dv + .02, gu + gwd - .02, dv + gh - .02)
    for x in (gu + .08 + 1.02, gu + gwd - .08 - 1.02):                # sidelight mullions
        bar(x - .03, dv + .08, x + .03, dv + gh - .08)
    for x in (gu + gwd / 2 - 1.22, gu + gwd / 2 + 1.22):              # door jambs
        bar(x - .03, dv + .08, x + .03, dv + 2.15)
    bar(gu + gwd / 2 - .03, dv + .08, gu + gwd / 2 + .03, dv + 2.15)  # double-door meeting stile
    bar(gu + .08, dv + 2.15, gu + gwd - .08, dv + 2.21)               # transom over the door
    m.tri("metal_dark", [q for quad in F for q in (quad[0], quad[1], quad[2], quad[0], quad[2], quad[3])], color=FRAME)
    # canopy over the door
    m.block("concrete", pw, gu - .7, dv + gh + .18, gwd + 1.4, .22, n0=-.02, n1=1.40, color=CANOPY)
    sign_block(m, pw, dv)
    # landing at the door: plinth down to the terrain (the site is sloped, no floating slab)
    E = pw.at((du1 - du0) / 2, 0., PORT_OUT / 2)
    gz = ground(E[0], E[1])
    top, bot = w.z0 + dv - .06, gz - .25
    m.box("concrete", (E[0], E[1], (top + bot) / 2), (du1 - du0 + .6, 2.6, max(.3, top - bot)), w.angle, CANOPY)


# ------------------------------------------------------------------ roof and ground
def roof_deck(m, b, z, lod, r, col, deck=DECK):
    """Plain bitumen deck, stair bulkhead on the service edge, two vents, one aerial."""
    import shapely
    from shapely.geometry import Polygon, Point
    P = Polygon([tuple(p) for p in b.ring])
    m.polygon("roof_bitumen", [tuple(p) for p in b.ring], z,
              [[tuple(p) for p in h] for h in (b.holes or [])], deck)
    if lod:
        return
    inner = P.buffer(-1.3, join_style=2)
    # stair bulkhead: longest edge that is not the entrance, set off the deck like the walls
    R = [np.asarray(p, float) for p in b.ring]
    best, bl = None, 0.
    for i in range(len(R)):
        a, bq = R[i], R[(i + 1) % len(R)]
        L = math.dist(a, bq)
        if L > bl and i != ENT_EDGE:
            best, bl = (a, bq), L
    a, bq = best
    d = (bq - a) / bl
    n_in = np.array([-d[1], d[0]])
    mid = (a + bq) / 2
    if not shapely.contains(P, Point(*(mid + n_in * .3))):
        n_in = -n_in
    W, Dp, H = 3.0, 2.4, 2.5
    cen = mid + n_in * (Dp / 2 + 1.0)
    ang = math.degrees(math.atan2(d[1], d[0]))
    m.box("plaster", (cen[0], cen[1], z + H / 2), (W, Dp, H), ang, _shade(col, .92))
    m.box("concrete", (cen[0], cen[1], z + H + .045), (W + .12, Dp + .12, .09), ang, "#a8a49b")
    fp = cen - n_in * (Dp / 2 + .01)
    p0, p1 = fp - d * .45, fp + d * .45
    m.quad("door", (p0[0], p0[1], z + .05), (p1[0], p1[1], z + .05),
           (p1[0], p1[1], z + 2.05), (p0[0], p0[1], z + 2.05), "#4a3a2a")
    used = [cen]
    x0, y0, x1, y1 = inner.bounds
    for _ in range(2):                                         # two vent shafts
        for _ in range(24):
            p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
            if shapely.contains(inner, Point(p)) and inner.boundary.distance(Point(p)) > .8 \
               and all(math.dist(p, q) > 2.5 for q in used):
                break
        else:
            continue
        used.append(p)
        h = r.uniform(.7, .9)
        m.tube("metal", [(p[0], p[1], z + .02), (p[0], p[1], z + h)], .13, 7, "#8d9094")
        m.box("metal", (p[0], p[1], z + h + .05), (.34, .34, .1), 0., "#7c7f83")
    for _ in range(24):                                        # one aerial
        p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
        if shapely.contains(inner, Point(p)) and inner.boundary.distance(Point(p)) > .9 \
           and all(math.dist(p, q) > 2.5 for q in used):
            break
    else:
        return
    h = r.uniform(1.8, 2.4)
    m.tube("metal_dark", [(p[0], p[1], z + .02), (p[0], p[1], z + h)], .028, 5, "#4e5155")
    aa = r.uniform(0, math.pi)
    ua = np.array([math.cos(aa), math.sin(aa)]) * .38
    for zz in (z + h - .18, z + h - .5):
        m.tube("metal_dark", [(p[0] - ua[0], p[1] - ua[1], zz), (p[0] + ua[0], p[1] + ua[1], zz)], .016, 4, "#4e5155")


def sidewalk(m, b):
    """Paved band around the block, draped on the terrain (the site is sloped),
    with a curb skirt so the edge reads as paving, not a floating ribbon."""
    import shapely
    from shapely.geometry import Polygon
    P = Polygon([tuple(p) for p in b.ring])
    band = P.buffer(4.0, join_style=2).difference(P)
    m.drape("paving", band, .13, 4.0, "#c9c4b8")
    for g in (band.geoms if band.geom_type == "MultiPolygon" else [band]):
        if g.is_empty or shapely.area(g) < .5:
            continue
        ring = list(np.asarray(g.exterior.coords)[:-1])
        for a, bq in zip(ring, ring[1:] + ring[:1]):            # curb skirt, outward facing
            mid = (np.asarray(a) + np.asarray(bq)) / 2
            g0 = ground(mid[0], mid[1])
            m.quad("concrete", (bq[0], bq[1], g0 + .13), (a[0], a[1], g0 + .13),
                   (a[0], a[1], g0 - .5), (bq[0], bq[1], g0 - .5), _shade("#c9c4b8", .82))


# ------------------------------------------------------------------ main
def build(b, m, lod, r, P):
    st = P.get("height") and P["height"] / max(1, b.levels) or b.storey
    dv = b.zg - b.z0
    levels = P.get("levels") or b.levels or 4
    col = P.get("wall_color") or r.choice(WALL_COLS)
    mat = "plaster"
    acc = P.get("accent")
    pcol = acc or _shade(col, 1.07)                      # sun-bleached tone: the volume reads against the wall
    if lod == 2:
        m.prism("flat", b.ring, b.z0, b.z1, color=col, top_color=DECK)
        return
    R = b.ring
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
        if w.L < 1.2:
            m.wall(mat, w, color=col)
            continue
        skip = None
        if i == ENT_EDGE:
            skip = (lambda f, u0, u1: f < 2 and u1 > PORT_U0 - 1.0 and u0 < PORT_U1 + 1.0)
        elif i == SIDE_EDGE:
            skip = (lambda f, u0, u1: f == 0 and u1 > SIDE_U - 2.0 and u0 < SIDE_U + 2.0)
        wall_facade(m, w, lod, r, mat, col, dv, st, levels, skip)
        # a couple of AC units on the long walls, upper floors only
        if lod == 0 and w.L > 12 and r.random() < .5 and i not in (ENT_EDGE, SIDE_EDGE):
            k = r.randint(0, max(0, round(w.L / 3.8) - 1))
            ac_unit(m, w, k * w.L / max(1, round(w.L / 3.8)) + .3, dv + st + .16, r)
    w = Wall(R[ENT_EDGE], R[(ENT_EDGE + 1) % len(R)], b.z0, b.z1)
    entrance_portal(m, w, lod, r, col, dv, pcol)
    w = Wall(R[SIDE_EDGE], R[(SIDE_EDGE + 1) % len(R)], b.z0, b.z1)
    library_door(m, w, lod, r, col, dv)
    sidewalk(m, b)
    roof_deck(m, b, b.z1, lod, r, col, deck=P.get("roof_color") or DECK)
    if lod <= 1:
        parapet(m, b.ring, b.z1, col)