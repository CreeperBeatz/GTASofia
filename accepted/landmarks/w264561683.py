"""ГД ГВА — Civil Aviation Administration (w264561683, c55_12).

A modest two-storey socialist-era office block for the Civil Aviation
Administration on the approach to Sofia's old airport: a 34 x 16 m rectangle,
two floors of ~3.1 m under a flat roof with a low parapet; sun-faded warm
beige plaster over a darker plinth band; a regular grid of 1.75 m windows with
dark metal frames and concrete sills; a glazed entrance porch on the north
face whose dark aviation-blue fascia carries big white "ГД ГВА" letters, with
the full agency name on a small plate beside the door; a flagpole with the
tricolour in front.

No photos exist for this building — built from the map data plus the type of
building.  Params: wall_color, roof_color."""
import math
from ks import Wall, Opening
from parts.windows import window, GLASS
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe, wall_lamp

# ---------------------------------------------------------------- colours
WALL = "#d8cdb4"        # sun-faded warm beige plaster (parts.roofs PLASTER[0])
PLINTH = "#99927f"      # darker plinth band
PLINTH_C = "#aca593"    # plinth coping strip
BAND = "#ece2cb"        # floor string course, a shade lighter than the wall
CORNICE = "#f0e8d4"     # band under the parapet
CONC = "#c9c3b3"        # porch canopy concrete
AVIATION = "#2f4d6b"    # dark aviation-blue fascia
FRAME = "#3a3f45"       # porch frame metal, dark blue-grey
DOORGL = "#5a6a76"      # door-leaf glass, a shade darker than window glass
DARKIN = "#26262a"      # the dark vestibule behind the porch glass
PLATE = "#e3ded1"       # name plate
PLATE_TX = "#35352f"
LETTER = "#f2f0e8"      # sign letters
DECK = "#646259"        # bitumen deck, cooler and darker than parts.roofs DECK
CAP = "#5c5f63"         # parapet metal cap

# ---------------------------------------------------------------- sizes (m)
PU0, PU1 = 14.87, 18.07   # porch on the north wall (edge 3), u from p3
ENT = 16.47               # entrance centre, from the data POI
PROJ = 1.25               # porch projection beyond the wall
WW, WH = 1.75, 1.7        # window width / height
SILL1, SILL2 = .95, 3.95  # window sills above ground, storey 1 / 2
V_BAND, V_CORN = 3.02, 5.80   # string course / cornice band above ground
PLINTH_H = .80            # plinth band height above ground
PAR_H = .45               # parapet height
FLAG_U, FLAG_N = 13.4, 2.0    # flagpole position on the north wall
DOOR_U = (12.55, 13.55)   # service door on the west wall (edge 0)

# ---------------------------------------------------------------- Cyrillic block letters
# 6 x 7 grid, x 0..5, y 0..7; rect strokes (x0, y0, x1, y1), polygons as point lists.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4.5, 5, 6.5), (1, 3.2, 4, 4.2), (1, 0, 5, 1), (4, .5, 5, 2.5)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(1, 6, 4, 7), [(1, 6), (2, 6), (1.5, 1), (.5, 1)], [(3, 6), (4, 6), (4.5, 1), (3.5, 1)],
          (0, 0, 1.8, 1), (3.2, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(0, 0, 1, 7), (4, 0, 5, 7), (2.5, 0, 3.5, 7),
          [(2.5, 3.1), (2.5, 4.3), (.6, 7), (0, 5.9)], [(2.5, 3.9), (2.5, 2.7), (.6, 0), (0, 1.1)],
          [(2.5, 3.1), (2.5, 4.3), (4.4, 7), (5, 5.9)], [(2.5, 3.9), (2.5, 2.7), (4.4, 0), (5, 1.1)]],
    "З": [(.7, 6, 4.7, 7), (3.7, 3.6, 4.7, 7), (1.3, 3.2, 4.7, 4.2), (3.7, 0, 4.7, 3.4), (.7, 0, 4.7, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [(.8, 6, 5, 7), (4, 0, 5, 7), [(.8, 6), (1.8, 6), (1, 0), (0, 0)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(.7, 7), (1.7, 7), (3.05, 1.2), (2.05, 1.2)],
          [(4.3, 7), (3.3, 7), (1.95, 1.2), (2.95, 1.2)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.3, 7), (2.9, 2.4), (1.9, 2.4)], (2, 1.6, 3, 7), [(2, 1.8), (3, 1.8), (2.1, 0), (1.1, 0)]],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), [(4, 0), (5, 0), (5.8, -1.2), (4.8, -1.2)]],
    "Я": [(4, 0, 5, 7), (1.2, 6, 5, 7), (1.2, 4.2, 2.2, 7), (1.2, 3.6, 4.6, 4.6),
          [(1.3, 3.9), (2.4, 3.9), (1.7, 0), (.6, 0)]],
}
ADV = 6.0
FASCIA_TXT = "ГД ГВА"
PLATE_TXT = ("ГРАЖДАНСКА", "ВЪЗДУХОПЛАВАТЕЛНА", "АДМИНИСТРАЦИЯ")


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def ccw(r):
    """Reverse a 2D ring if it runs clockwise, so polygons face up."""
    s = .5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1]
                 for i in range(len(r)))
    return r if s > 0 else r[::-1]


def shade(c, k):
    """Colour scaled by k, for the subtle repaint patches on the plaster."""
    c = c.lstrip("#")
    out = [max(0, min(255, round(int(c[i:i + 2], 16) / 255 * k * 255))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(out)


def sign_text(m, w, u, v, h, s, color, n=.04):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


# ---------------------------------------------------------------- the glazed entrance porch (north wall)
def porch(m, w, gv, lod, r):
    """Projecting glazed porch: two posts, glass front with a
    double door, glazed sides, a canopy slab and the blue fascia with the name."""
    far = lod > 0
    # posts at the two front corners, 2 cm below the canopy so it reads as a shadow gap
    m.block("metal_dark", w, PU0, 0, .12, gv + 2.80, PROJ - .12, PROJ, FRAME)
    m.block("metal_dark", w, PU1 - .12, 0, .12, gv + 2.80, PROJ - .12, PROJ, FRAME)
    # dark vestibule panel on the wall behind the glass (no opening cut - no interior)
    m.panel("plaster", w, PU0 + .05, gv, (PU1 - PU0) - .10, 2.82, .05, DARKIN)
    # canopy slab + fascia board
    m.block("concrete", w, PU0 - .15, gv + 2.82, (PU1 - PU0) + .30, .18, -.03, 1.42, CONC)
    m.block("metal", w, PU0 - .15, gv + 2.56, (PU1 - PU0) + .30, .44, 1.42, 1.48, AVIATION)
    if not far:
        # glazed sides
        for sgn in (-1, 1):
            uu = PU0 if sgn < 0 else PU1
            p0, p1 = w.at(uu, 0, 0), w.at(uu, 0, PROJ)
            a, b = (p0, p1) if sgn < 0 else (p1, p0)     # outward normal: left = -d, right = +d
            ws = Wall(a[:2], b[:2], w.z0, w.z1)
            g0, g1 = (.10, 1.10) if sgn < 0 else (.15, 1.15)
            m.panel("glass", ws, g0, gv + .06, g1 - g0, 2.68, .02, GLASS)
            m.block("metal_dark", ws, g0 - .06, gv, .06, gv + 2.80, .02, .06, FRAME)
            m.block("metal_dark", ws, .57, gv, .06, gv + 2.80, .02, .06, FRAME)
            m.block("metal_dark", ws, g0 - .06, gv + 2.74, (g1 - g0) + .12, .06, .02, .06, FRAME)
            m.block("metal_dark", ws, g0 - .06, gv, (g1 - g0) + .12, .06, .02, .06, FRAME)
        # front glazing: sidelights, double door with kick panels and push bars, transom band
        dl, dr = ENT - .85, ENT + .85                      # door 15.62..17.32
        m.panel("glass", w, PU0 + .12, gv + .06, dl - PU0 - .14, 2.22, 1.19, GLASS)
        m.panel("glass", w, dr + .02, gv + .06, PU1 - .12 - dr - .02, 2.22, 1.19, GLASS)
        m.panel("glass", w, dl + .03, gv + .30, ENT - dl - .06, 1.93, 1.19, DOORGL)
        m.panel("glass", w, ENT + .03, gv + .30, dr - ENT - .06, 1.93, 1.19, DOORGL)
        m.panel("glass", w, PU0 + .12, gv + 2.32, (PU1 - PU0) - .24, .48, 1.19, GLASS)
        m.block("metal_dark", w, dl - .06, gv, .06, gv + 2.80, 1.22, 1.26, FRAME)          # mullions
        m.block("metal_dark", w, dr, gv, .06, gv + 2.80, 1.22, 1.26, FRAME)
        m.block("metal_dark", w, PU0 + .12, gv + 2.28, (PU1 - PU0) - .24, .04, 1.26, 1.30, FRAME)   # head bar
        m.block("metal_dark", w, ENT - .03, gv + .30, .06, 1.98, 1.22, 1.26, FRAME)        # meeting stile
        m.block("metal_dark", w, dl + .03, gv + 2.23, ENT - dl - .06, .05, 1.22, 1.26, FRAME)
        m.block("metal_dark", w, ENT + .03, gv + 2.23, dr - ENT - .06, .05, 1.22, 1.26, FRAME)
        m.panel("metal_dark", w, dl + .03, gv + .02, ENT - dl - .06, .28, 1.22, FRAME)     # kick panels
        m.panel("metal_dark", w, ENT + .03, gv + .02, dr - ENT - .06, .28, 1.22, FRAME)
        m.block("metal", w, dl + .13, gv + 1.00, .55, .06, 1.27, 1.31, "#8f8c84")          # push bars
        m.block("metal", w, ENT + .13, gv + 1.00, .55, .06, 1.27, 1.31, "#8f8c84")
        m.block("metal_dark", w, PU0 + .12, gv, .06, gv + 2.80, 1.22, 1.26, FRAME)         # sidelight stiles
        m.block("metal_dark", w, PU1 - .18, gv, .06, gv + 2.80, 1.22, 1.26, FRAME)
    if lod == 0:
        # the name: big white letters on the blue fascia
        h = .30
        sign_text(m, w, ENT - sign_width(FASCIA_TXT, h) / 2, gv + 2.62, h, FASCIA_TXT, LETTER, 1.50)
        # the full agency name on a small plate right of the porch
        pu, pw = 18.14, 1.10
        m.block("plaster", w, pu, gv + 1.26, pw, .52, 0, .045, PLATE)
        for k, s in enumerate(PLATE_TXT):
            sign_text(m, w, pu + (pw - sign_width(s, .068)) / 2, gv + 1.63 - k * .146, .068, s, PLATE_TX, .07)
        wall_lamp(m, w, 18.55, gv + 2.35, r, 0)


# ---------------------------------------------------------------- flagpole with the tricolour
def flagpole(m, w, gv, lod):
    """8 m pole so the tricolour clears the parapet against the sky; the flag hangs
    limp as a narrow vertical banner folded on the pole (a flat plank reads wrong
    from above)."""
    px, py = w.at(FLAG_U, 0, FLAG_N)[:2]
    m.box("concrete", (px, py, w.z0 + gv + .025), (.55, .55, .23), 0, "#b0aba0")
    m.tube("metal", [(px, py, w.z0 + gv - .05), (px, py, w.z0 + gv + 8.0)], .05, 6, "#a9acae")
    ang = math.degrees(math.atan2(w.n[1], w.n[0]))
    for c, zc in (("#e9e7e1", 7.72), ("#2c7a51", 7.42), ("#c43e35", 7.12)):
        m.box("fabric", (px + w.n[0] * .09, py + w.n[1] * .09, w.z0 + zc), (.46, .04, .30), ang + 90, c)


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    deck = P.get("roof_color") or DECK
    m.cover(b["id"])
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    R = b.ring
    W = [Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))]

    if lod == 2:                                       # far: flat blocks only
        for w in W:
            m.wall("flat", w, color=col)
        m.block("flat", W[3], PU0 - .15, 0, (PU1 - PU0) + .30, gv + 3.0, -.03, 1.48, col)
        flat_roof(m, b, z1, lod, r, parapet=0., color=deck)
        return

    # ------------------------------------------------ facades
    for i, w in enumerate(W):
        L, n = w.L, (11 if w.L > 20 else 5)
        s = L / n
        ops, kinds = [], []
        for k in range(n):
            cu = (k + .5) * s
            ops.append(Opening(cu - WW / 2, gv + SILL2, WW, WH, depth=.18)); kinds.append("win")
            if not (i == 3 and abs(cu - 17.075) < 1.0):       # the porch takes the bay below
                ops.append(Opening(cu - WW / 2, gv + SILL1, WW, WH, depth=.18)); kinds.append("win")
        if i == 0:                                              # service door on the west face
            ops.append(Opening(DOOR_U[0], gv, DOOR_U[1] - DOOR_U[0], 2.1, depth=.18)); kinds.append("door")
        cut = m.wall("plaster", w, ops, color=col)
        # plinth, coping, string course, cornice band (plinth split around the service door)
        segs = ((0, DOOR_U[0]), (DOOR_U[1], L)) if i == 0 else ((0, L),)
        for a, b2 in segs:
            m.panel("plaster", w, a, 0, b2 - a, gv + PLINTH_H, .035, PLINTH)
            m.panel("plaster", w, a, gv + PLINTH_H, b2 - a, .07, .05, PLINTH_C)
        m.block("plaster", w, 0, gv + V_BAND, L, .16, 0, .10, BAND)
        m.block("plaster", w, 0, gv + V_CORN, L, .30, 0, .14, CORNICE)
        if lod == 0:
            # subtle repaint patches in the blank spandrel between the storeys
            for _ in range(r.randint(1, 2)):
                k0 = int(r.random() * n)
                cu = (k0 + .5) * s
                if i == 3 and PU0 - 1.7 < cu < PU1 + 1.7:
                    continue
                u0, uw = max(.15, k0 * s + .12), min(s - .24, L - k0 * s - .27)
                if uw > .8:
                    m.panel("plaster", w, u0, gv + 2.72, uw, 1.14, .02,
                            shade(col, r.choice((1.05, .965, 1.03, 1.0))))
            for op, kd in zip(cut, kinds):
                if kd == "win":
                    window(m, w, op.u, op.v, op.w, op.h, 0, style="dark", r=r, sill=True)
                else:
                    m.panel("metal", w, op.u + .02, op.v + .02, op.w - .04, op.h - .04, -.14, "#5a675d")
                    m.panel("metal_dark", w, op.u + op.w - .16, op.v + .95, .07, .14, -.12, "#8f8c84")
                    m.block("concrete", w, op.u - .15, op.v + op.h + .04, op.w + .30, .10, 0, .30, "#b0aba0")
        else:
            for op, kd in zip(cut, kinds):
                if kd == "win":
                    m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        if i == 3:
            porch(m, w, gv, lod, r)
        if lod == 0:
            if i == 1:                                             # clutter on the back and sides
                ac_unit(m, w, 7.0, gv + 3.22, r); ac_unit(m, w, 25.6, gv + 3.22, r)
                downpipe(m, w, 2.6, .3, 6.45); downpipe(m, w, 31.5, .3, 6.45)
            if i == 0:
                ac_unit(m, w, 10.6, gv + 3.22, r)
                downpipe(m, w, 2.8, .3, 6.45)

    # ------------------------------------------------ roof, parapet, flagpole
    flat_roof(m, b, z1, lod, r, parapet=0., color=deck, details=(lod == 0))
    ring = list(b.ring)
    m.sweep("plaster", [(-.15, 0), (-.15, PAR_H), (.15, PAR_H), (.15, 0)], ring, z1, closed=True, color=col)
    m.sweep("metal_dark", [(-.22, PAR_H - .02), (-.22, PAR_H + .045), (.22, PAR_H + .045), (.22, PAR_H - .02)],
            ring, z1, closed=True, color=CAP)
    # paved entrance court: the block must not stand straight on the lawn
    if lod < 2:
        rot3 = math.degrees(math.atan2(W[3].d[1], W[3].d[0]))
        cx, cy = W[3].at((11.6 + 21.4) / 2, 0, 2.0)[:2]
        m.box("concrete", (cx, cy, z0 + gv - .03), (21.4 - 11.6, 4.0, .10), rot3, "#b3ada0")
    if lod == 0:
        # weathered patches on the deck, and a pair of roof-top condensers at the ends
        for su, sn, sw, sd, k in ((6.2, 2.3, 4.6, 2.2, .78), (19.6, 3.1, 3.6, 1.7, .86),
                                  (29.2, 2.1, 4.0, 2.0, .76), (13.5, 4.8, 3.0, 1.4, .88)):
            ring2 = [W[3].at(su - sw / 2, 0, sn - sd / 2)[:2], W[3].at(su + sw / 2, 0, sn - sd / 2)[:2],
                     W[3].at(su + sw / 2, 0, sn + sd / 2)[:2], W[3].at(su - sw / 2, 0, sn + sd / 2)[:2]]
            m.polygon("roof_bitumen", ccw(ring2), z1 + .05, [], shade(DECK, k))
        for cu in (3.5, 31.0):
            cx, cy = W[3].at(cu, 0, 1.6)[:2]
            m.box("concrete", (cx, cy, z1 + .06), (1.0, .7, .12), rot3, "#a8a49b")
            m.box("plastic", (cx, cy, z1 + .395), (.8, .6, .55), rot3, "#dcdad4")
            m.box("metal_dark", (cx, cy, z1 + .685), (.6, .42, .03), rot3, "#5b5c55")
    flagpole(m, W[3], gv, lod)