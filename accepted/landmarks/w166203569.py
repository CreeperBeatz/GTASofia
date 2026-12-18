"""Институт по биофизика и биомедицинско инженерство (Institute of Biophysics and
Biomedical Engineering, БАН), Акад. Георги Бончев бл. 105 - cell c40_05, region r4_0.

A modest two-storey functionalist research pavilion of the Bulgarian Academy of
Sciences campus (the data ring: a 36.1 x 12.6 m bar on the ESE-WNW axis, two
floors of 3.75 m, eaves 7.5 m, flat roof). Look, in the same family as the other
campus buildings modelled here (NAA applied arts, Faculty of Economics):
  - sun-faded warm light plaster, a grey plinth band and one thin darker string
    course at the floor line;
  - regular punched windows on a ~3.3 m bay rhythm (11 bays on the long sides,
    4 on the ends), white PVC frames dominant with brown / dark / old wooden
    ones mixed in, concrete sills, a couple of AC units and corner downpipes;
  - the entrance on the service-road facade (edge 2, the main edge per the data):
    a projecting plaster portal 7 m wide with a recessed glass storefront (two
    sidelights, 1.9 m double door, transom), a thin concrete canopy, a landing,
    and the name in dark stroke lettering on two lines:
        ИНСТИТУТ ПО БИОФИЗИКА И
        БИОМЕДИЦИНСКА ИНЖЕНЕРСТВО
    a Bulgarian tricolour on a pole beside the portal;
  - flat bitumen roof behind a plaster parapet in the wall tone with a metal cap,
    a stair bulkhead on the rear (SW) long wall, two vent shafts, one aerial.

No reference photo exists for this building; colours follow the district's
faded-plaster palette (docs/SOFIA.md) and the neighbouring campus landmarks.
Terrain is flat around -23.2, the entrance floor at zg = -23.02.

Params: wall_color, accent (portal + bands tint), roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from parts.clutter import ac_unit, downpipe

# ------------------------------------------------------------------ palette (muted, sun-faded)
WALL_COLS = ("#cfc8b6", "#c9c1ae", "#d3ccbc")     # warm faded plaster, the campus family
PLINTH = "#8d887c"                                # grey plinth band
CANOPY = "#b1aca0"                                # concrete canopy / landing
FRAME = "#3c4044"                                 # entrance door frames, dark aluminium
SIGN_TX = "#43474b"                               # dark grey lettering on the plaster
DECK = "#6b6862"                                  # dusty grey-brown bitumen roof deck
BULGARIA = ("#e9e7e0", "#009663", "#d62612")     # white, green, red
PAR_H = .55                                       # parapet height above the eaves

BAY = 3.3                                         # window bay rhythm, m
ENT_EDGE = 2                                      # the service-road facade with the entrance
PORT_U0, PORT_U1 = 14.57, 21.57                   # portal span on edge 2 (L = 36.13, centred)
PORT_OUT = 1.0                                    # portal projection
PORT_TOP = 4.70                                   # portal head: flush with the 2F sill line (dv+st+.95)
SIGN1, SIGN2 = "ИНСТИТУТ ПО БИОФИЗИКА И", "БИОМЕДИЦИНСКА ИНЖЕНЕРСТВО"


def _shade(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ------------------------------------------------------------------ stroke lettering (the campus system)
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
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .105 * h, n, color)
        x += .80 * h


def sign_block(m, pw, dv):
    """The name, two lines centred over the portal front (u relative to the portal)."""
    span = PORT_U1 - PORT_U0
    h1, h2 = .30, .26
    sign_text(m, pw, span / 2 - _text_width(SIGN1, h1) / 2, dv + 3.82, h1, SIGN1, SIGN_TX, .03)
    sign_text(m, pw, span / 2 - _text_width(SIGN2, h2) / 2, dv + 3.42, h2, SIGN2, SIGN_TX, .03)


# ------------------------------------------------------------------ helpers
def parapet(m, ring, z, col):
    """Plaster parapet + metal cap around the outline, in the wall's own tone."""
    t = .10
    m.sweep("plaster", [(-t, 0.), (-t, PAR_H), (t, PAR_H), (t, 0.)], ring, z, closed=True, color=col)
    m.sweep("metal_dark", [(-.22, PAR_H - .02), (-.22, PAR_H + .05), (.22, PAR_H + .05), (.22, PAR_H - .02)],
            ring, z, closed=True, color="#5c5f63")


def entrance_portal(m, w, lod, r, col, dv, pcol):
    """Projecting plaster portal with glass door, canopy, landing and the name."""
    du0, du1 = PORT_U0, PORT_U1
    top = dv + PORT_TOP
    pw = w.sub(du0, du1, None, w.z0 + top, PORT_OUT)    # front face, PORT_OUT out of the wall
    for uu, order in ((du0, (0, 3, 2, 1)), (du1, (0, 1, 2, 3))):
        pts = [w.at(uu, dv, 0.), w.at(uu, dv, PORT_OUT), w.at(uu, top, PORT_OUT), w.at(uu, top, 0.)]
        m.quad("plaster", *[pts[i] for i in order], color=pcol)
    pts = [w.at(du0, top, 0.), w.at(du1, top, 0.), w.at(du1, top, PORT_OUT), w.at(du0, top, PORT_OUT)]
    m.quad("concrete", pts[0], pts[3], pts[2], pts[1], color=CANOPY)   # soffit, facing down
    # glass door: wide storefront cut into the portal front
    gwd, gh = 4.60, 2.60
    gu = (du1 - du0) / 2 - gwd / 2
    m.wall("plaster", pw, [Opening(gu, dv, gwd, gh, depth=.55)], color=pcol)
    if lod:
        m.panel("glass", pw, gu, dv, gwd, gh, -.45, GLASS)
        sign_block(m, pw, dv)
        landing(m, w, dv)
        return
    # frame + two sidelights + double door, recessed .45 m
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
    # the name, two lines, centred over the portal
    sign_block(m, pw, dv)
    landing(m, w, dv)


def landing(m, w, dv):
    """Concrete landing in front of the portal, a little above the local ground."""
    E = w.at((PORT_U0 + PORT_U1) / 2, 0., PORT_OUT - .3)
    gz = ground(E[0], E[1])
    m.box("concrete", (E[0], E[1], gz - .02), (PORT_U1 - PORT_U0 + .6, 2.6, .24), w.angle, CANOPY)
    S = w.at((PORT_U0 + PORT_U1) / 2, 0., PORT_OUT + 1.10)      # one low step, lapped into the landing
    m.box("concrete", (S[0], S[1], gz), (3.0, .34, .10), w.angle, CANOPY)


def flag(m, w, lod):
    """Bulgarian tricolour hanging in vertical bands from a short arm at the pole head."""
    if lod:
        return
    P = w.at(PORT_U0 - 2.6, 0., 1.2)
    gz = ground(P[0], P[1])
    m.tube("metal", [(P[0], P[1], gz - .1), (P[0], P[1], gz + 6.0)], .05, 6, "#8b8e92")
    d = w.d
    rot = w.angle
    za = gz + 5.80                                         # arm at the pole head
    m.tube("metal", [(P[0], P[1], za), (P[0] + d[0] * 1.55, P[1] + d[1] * 1.55, za)], .03, 5, "#8b8e92")
    for k, c in enumerate(BULGARIA):                       # white / green / red as hanging bands
        off = .28 + .5 * k
        cen = (P[0] + d[0] * off + w.n[0] * .06, P[1] + d[1] * off + w.n[1] * .06, za - .74)
        m.box("flat", cen, (.5, .04, 1.45), rot, c)


def drips(m, w, wins, col, mat, r):
    """Thin dirt streaks below the sills: no campus facade stays clean."""
    for f, u, v, wwid, hgt, stl in wins:
        if r.random() < .3:
            continue
        sh = r.uniform(.5, 1.2)
        m.quad(mat, w.at(u + wwid * .12, v - sh, .025), w.at(u + wwid * .88, v - sh, .025),
               w.at(u + wwid * .88, v, .025), w.at(u + wwid * .12, v, .025), _shade(col, .90))


# ------------------------------------------------------------------ one facade wall
def wall_facade(m, w, lod, r, mat, col, dv, st, levels, skip0=None, bcol=None):
    """Regular punched-window grid: plinth, string course, windows."""
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else mat, w, color=col)
        return
    n = max(1, round(w.L / BAY))
    s = w.L / n
    ww = max(.9, min(2.0, s - 1.35))
    wins = []
    for f in range(levels):
        sill = .75 if f == 0 else .95
        wh = 2.05 if f == 0 else 1.85
        for k in range(n):
            if skip0 and f == 0 and skip0(k * s + (s - ww) / 2, k * s + (s + ww) / 2):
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
                   blind=r.random() < .20 and r.uniform(.12, .5))
    else:
        m.wall(mat, w, color=col)
        for _, u, v, wwid, hgt, _ in wins:
            m.panel("glass", w, u, v, wwid, hgt, .02, GLASS)
    drips(m, w, wins, col, mat, r)
    # plinth band and a thin string course at each floor line
    m.block(mat, w, 0., dv - .55, w.L, .85, n0=-.02, n1=.06, color=PLINTH)
    for f in range(1, levels):
        m.block(mat, w, 0., dv + f * st - .13, w.L, .26, n0=-.02, n1=.05, color=bcol or _shade(col, .90))
    # thin lighter cornice under the parapet, finishing the top edge of the wall
    m.block(mat, w, 0., w.H - .30, w.L, .30, n0=-.02, n1=.07, color=_shade(col, 1.05))
    # subtle plaster repair patches in the spandrel bands above the window heads:
    # real campus walls are not one uniform tone, they show patched coats
    bands = [(dv + 2.85, .70)]
    if levels > 1:
        bands.append((dv + st + 2.85, .55))
    for v0, bh in bands:
        if r.random() < .25:
            continue
        for _ in range(int(r.uniform(1, 3.99))):
            pw0 = r.uniform(0., max(.01, w.L - 3.6))
            pwd = r.uniform(1.8, 3.6)
            if pw0 + pwd > w.L:
                continue
            ph = bh * r.uniform(.55, 1.)
            m.block(mat, w, pw0, v0 + (bh - ph), pwd, ph, n0=-.01, n1=.015,
                    color=_shade(col, r.choice((.955, 1.045))))


# ------------------------------------------------------------------ roof
def roof_deck(m, b, z, lod, r, col, deck=DECK):
    """Plain bitumen deck with a few seam lines, a stair bulkhead on the rear long
    wall, two vents and one aerial. The parapet is added by the caller."""
    import shapely
    from shapely.geometry import Polygon, Point, LineString
    R = [np.asarray(p, float) for p in b.ring]
    zd = z - .05                                    # deck 5 cm below the eaves: parapet upstand,
    m.polygon("roof_bitumen", [tuple(p) for p in b.ring], zd,   # and no coplanar deck/parapet faces
              [[tuple(p) for p in h] for h in (b.holes or [])], deck)
    if lod:
        return
    inner = shapely.Polygon(b.ring).buffer(-1.3, join_style=2)
    try:
        nrm = np.array(b.main_edge()["normal"], float)
    except Exception:
        nrm = np.array([0., -1.])
    u = np.array([-nrm[1], nrm[0]])
    n = np.array([-u[1], u[0]])
    x0, y0, x1, y1 = inner.bounds
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    rad = math.hypot(x1 - x0, y1 - y0)
    for k in (-2, -1, 0, 1, 2):                               # four faint seam lines
        line = LineString([c + n * k * 6.0 - u * rad, c + n * k * 6.0 + u * rad])
        seg = inner.intersection(line)
        if seg.is_empty or seg.geom_type not in ("LineString", "MultiLineString"):
            continue
        for part in (seg.geoms if seg.geom_type == "MultiLineString" else [seg]):
            cs = np.asarray(part.coords)
            if len(cs) < 2 or math.dist(cs[0], cs[-1]) < 2.0:
                continue
            a, bq = cs[0], cs[-1]
            wv = n * .035
            m.quad("roof_bitumen", (*(a - wv), zd + .03), (*(bq - wv), zd + .03),
                   (*(bq + wv), zd + .03), (*(a + wv), zd + .03), _shade(deck, 1.10))
    # stair bulkhead: the longest edge that is not the entrance, set off the deck like the walls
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
    if not shapely.contains(shapely.Polygon(b.ring), Point(*(mid + n_in * .3))):
        n_in = -n_in
    W, Dp, H = 3.0, 2.4, 2.5
    cen = mid + n_in * (Dp / 2 + 0.4)
    ang = math.degrees(math.atan2(d[1], d[0]))
    m.box("plaster", (cen[0], cen[1], zd + H / 2), (W, Dp, H), ang, _shade(col, .92))
    m.box("concrete", (cen[0], cen[1], zd + H + .045), (W + .12, Dp + .12, .09), ang, "#a8a49b")
    fp = cen - n_in * (Dp / 2 + .01)                            # dark door on the deck-facing side
    p0, p1 = fp - d * .45, fp + d * .45
    m.quad("door", (p0[0], p0[1], zd + .05), (p1[0], p1[1], zd + .05),
           (p1[0], p1[1], zd + 2.05), (p0[0], p0[1], zd + 2.05), "#4a3a2a")
    wp = fp - n_in * 1.15                                       # concrete walkway out of the door
    m.box("concrete", (wp[0], wp[1], zd + .03), (1.2, 2.3, .06), ang, "#9b978d")
    used = [cen]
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
        m.tube("metal", [(p[0], p[1], zd + .02), (p[0], p[1], zd + h)], .13, 7, "#8d9094")
        m.box("metal", (p[0], p[1], zd + h + .05), (.34, .34, .1), 0., "#7c7f83")
    for _ in range(24):                                        # one aerial
        p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
        if shapely.contains(inner, Point(p)) and inner.boundary.distance(Point(p)) > .9 \
           and all(math.dist(p, q) > 2.5 for q in used):
            break
    else:
        return
    h = r.uniform(1.8, 2.4)
    m.tube("metal_dark", [(p[0], p[1], zd + .02), (p[0], p[1], zd + h)], .028, 5, "#4e5155")
    aa = r.uniform(0, math.pi)
    ua = np.array([math.cos(aa), math.sin(aa)]) * .38
    for zz in (zd + h - .18, zd + h - .5):
        m.tube("metal_dark", [(p[0] - ua[0], p[1] - ua[1], zz), (p[0] + ua[0], p[1] + ua[1], zz)], .016, 4, "#4e5155")


# ------------------------------------------------------------------ main
def build(b, m, lod, r, P):
    st = P.get("height") and P["height"] / max(1, b.levels) or b.storey
    dv = b.zg - b.z0
    levels = P.get("levels") or b.levels or 2
    col = P.get("wall_color") or r.choice(WALL_COLS)
    mat = "plaster"
    acc = P.get("accent")
    pcol = acc or _shade(col, 1.07)                      # sun-bleached tone: the portal reads against the wall
    bcol = acc or _shade(col, .90)
    if lod == 2:
        m.prism("flat", b.ring, b.z0, b.z1, color=col, top_color=DECK)
        m.cover(b.id)
        return
    R = b.ring
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)
        if w.L < 1.2:
            m.wall(mat, w, color=col)
            continue
        skip0 = None
        if i == ENT_EDGE and w.L > 12:
            skip0 = (lambda u0, u1: u1 > PORT_U0 - 1.0 and u0 < PORT_U1 + 1.0)
        wall_facade(m, w, lod, r, mat, col, dv, st, levels, skip0, bcol)
        if lod == 0 and w.L > 12:
            # a couple of AC units on the upper floor, away from the portal
            n = max(1, round(w.L / BAY))
            ks = (1, n - 2) if i == ENT_EDGE else (2, n - 3)
            for k in ks:
                if r.random() < .8:
                    ac_unit(m, w, k * w.L / n + (w.L / n - .8) / 2, dv + st + .06, r)
            downpipe(m, w, .18, .35, w.H - .15)
    # ---- entrance portal + flag on the service-road facade
    w = Wall(R[ENT_EDGE], R[(ENT_EDGE + 1) % len(R)], b.z0, b.z1)
    entrance_portal(m, w, lod, r, col, dv, pcol)
    flag(m, w, lod)
    roof_deck(m, b, b.z1, lod, r, col, deck=P.get("roof_color") or DECK)
    if lod <= 1:
        parapet(m, b.ring, b.z1, col)
    m.cover(b.id)