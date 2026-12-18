"""Спортна зала „Христо Ботев“ (Hristo Botev Sports Hall, Studentski grad,
бул. Джон Ленън / Университетски парк). The university sports hall of Sofia
University: one large plain gymnasium volume on the real hexagonal footprint
(~80 x 64 m, eaves 9 m), sun-faded light-grey plaster, a row of pilasters
between bays, one continuous band of tall clerestory windows high on the walls
(halls light from above, the lower wall stays blank), a stone plinth and a
flat roof with a parapet. The main entrance is a proud glazed vestibule on
the John Lennon side with a flat canopy, steps and the name in two lines of
dark Cyrillic letters above it; the park sides get a fitness-centre and a
cafe shopfront (real POIs), the service side two big metal doors.

Params: wall_color, wall_color2 (pilasters/trim), roof_color, accent (letters)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, rng, ground
from parts.shops import shopfront

# ------------------------------------------------------------------ palette
WALL = "#c6c9c3"          # sun-faded light grey-green plaster
PIL = "#d3d5ce"           # pilasters, a touch lighter
PLINTH = "#8f8a7e"        # plinth, smooth dark concrete (the stone atlas reads as rust up close)
TRIM = "#b4b7b1"          # cornice / parapet face
COPING = "#8f9494"        # metal coping
ROOF = "#6e7377"          # grey roof membrane, a little darker than the walls
GLASS = "#4e5c66"         # hall glass, sky-reflected blue-grey
FRAME = "#3a4046"         # dark metal mullions, door frames
DOOR = "#7c8286"          # service door steel
LETTER = "#2f3438"        # name letters, charcoal
CONC = "#aca89e"          # steps, landing
STEEL = "#8f9498"         # roof plant casings

# ------------------------------------------------------------------ dimensions (m above the ground floor)
EAVES = 9.0               # data height
CLER_V0, CLER_H = 6.6, 1.8     # clerestory band: base above floor, height (above the name letters)
PLINTH_H = 0.75           # plinth band
VEST_W, VEST_D, VEST_H = 7.2, 1.3, 4.3   # entrance vestibule width, depth, height
CAN_T, CAN_D = 0.25, 2.7      # canopy thickness, projection beyond the vestibule
LET_H = 0.75              # cap height of the name letters

# stroke letters: char -> (advance width, polylines in a 1.0-high box)
GL = {
    "С": (.62, [[(.58, .86), (.40, 1), (.16, .97), (.02, .78), (0, .5), (.02, .22), (.16, .03), (.40, 0), (.58, .14)]]),
    "П": (.62, [[(0, 0), (0, 1), (.62, 1), (.62, 0)]]),
    "О": (.66, [[(.33, 1), (.54, .88), (.66, .6), (.66, .4), (.54, .12), (.33, 0), (.12, .12), (0, .4), (0, .6), (.12, .88), (.33, 1)]]),
    "Р": (.62, [[(0, 0), (0, 1), (.40, 1), (.60, .86), (.60, .66), (.40, .52), (0, .52)]]),
    "Т": (.62, [[(0, 1), (.62, 1)], [(.31, 1), (.31, 0)]]),
    "Н": (.62, [[(0, 0), (0, 1)], [(.62, 0), (.62, 1)], [(0, .52), (.62, .52)]]),
    "А": (.62, [[(0, 0), (.31, 1), (.62, 0)], [(.125, .4), (.495, .4)]]),
    "З": (.58, [[(.54, .85), (.38, 1), (.17, .97), (.05, .80), (.16, .62), (.34, .52)],
                [(.34, .52), (.13, .42), (.02, .24), (.14, .05), (.38, 0), (.55, .16)]]),
    "Л": (.62, [[(0, 0), (.12, 1), (.62, 1), (.62, 0)]]),
    "Х": (.62, [[(0, 0), (.62, 1)], [(0, 1), (.62, 0)]]),
    "И": (.62, [[(0, 1), (0, 0), (.62, 1), (.62, 0)]]),
    "Б": (.60, [[(.60, 1), (0, 1), (0, 0), (.38, 0), (.58, .14), (.58, .40), (.38, .54), (0, .54)]]),
    "Е": (.56, [[(.55, 1), (0, 1), (0, 0), (.55, 0)], [(0, .52), (.44, .52)]]),
    "В": (.60, [[(0, 0), (0, 1)],
                [(0, 1), (.38, 1), (.56, .87), (.56, .68), (.38, .55), (0, .55)],
                [(0, .55), (.42, .55), (.60, .40), (.60, .16), (.42, 0), (0, 0)]]),
}


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke segment: a thin box on the wall from n0 to n1 out."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(a[0], a[1], n0) for a in (A, B, C, D)]
    hi = [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    P = lo + hi
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    """Stroke-letter text on a wall, baseline v, cap height h, starting at u."""
    t = .20 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .34 * h
            continue
        gw, polys = GL[ch]
        for poly in polys:
            for (a, b) in zip(poly, poly[1:]):
                _seg(m, mat, w, u + x + a[0] * h, v + a[1] * h, u + x + b[0] * h, v + b[1] * h, t, n0, n1, color)
        x += (gw + .12) * h
    return x


def _text_w(h, s):
    return sum(.34 * h if ch == " " else (GL[ch][0] + .12) * h for ch in s)


# ------------------------------------------------------------------ facade pieces
def _clerestory(m, w, vg, lod, col, skip=()):
    """The high band of windows: one long opening, recessed glass, mullions."""
    L = w.L
    if L < 2.4 or lod >= 2:
        return
    u0, u1 = .7, L - .7
    v0 = vg + CLER_V0
    if lod == 0:
        nb = max(1, round((u1 - u0) / 1.5))
        sw = (u1 - u0) / nb
        for k in range(nb):
            u = u0 + k * sw
            if any(a - .3 < u + sw / 2 < b + .3 for a, b in skip):
                m.panel("plaster", w, u, v0, sw, CLER_H, -.02, _tint(col, .93))   # spandrel where the band is skipped
                continue
            m.panel("glass", w, u + .03, v0, sw - .06, CLER_H, -.14, _tint(GLASS, 1.0 + .05 * math.sin(u * .8)))
            m.block("metal_dark", w, u - .035, v0 - .04, .07, CLER_H + .08, -.16, -.02, FRAME)
        m.block("metal_dark", w, u0 - .04, v0 - .05, u1 - u0 + .08, .05, -.16, -.02, FRAME)
        m.block("metal_dark", w, u0 - .04, v0 + CLER_H, u1 - u0 + .08, .05, -.16, -.02, FRAME)
    else:
        m.panel("glass", w, u0, v0, u1 - u0, CLER_H, .02, GLASS)


def _pilasters(m, w, vg, zt, col, step=6.3):
    """zt = local top of the wall (z1 - z0)."""
    L = w.L
    if L < 3:
        return
    n = max(1, round(L / step))
    for k in range(1, n):
        u = k * L / n
        m.block("plaster", w, u - .18, vg + PLINTH_H, .36, (zt - .75) - (vg + PLINTH_H), 0, .18, col)


def _service_door(m, w, u, vg, lod):
    """Big metal hall door 4.0 x 3.6 with slats and a frame."""
    wd, hh = 4.0, 3.6
    if lod == 0:
        m.block("metal_dark", w, u - .12, vg, .12, hh + .12, 0, .1, FRAME)
        m.block("metal_dark", w, u + wd, vg, .12, hh + .12, 0, .1, FRAME)
        m.block("metal_dark", w, u - .12, vg + hh, wd + .24, .12, 0, .1, FRAME)
        m.panel("metal", w, u, vg, wd, hh, .05, DOOR)
        for k in range(1, 10):
            m.panel("metal", w, u + .06, vg + k * hh / 10, wd - .12, .05, .07, _tint(DOOR, .82))
    else:
        m.panel("metal", w, u, vg, wd, hh, .04, _tint(DOOR, .9))


def _vestibule(m, w, u, vg, lod, lc):
    """Proud glazed entrance vestibule + canopy + steps + name letters above."""
    L = w.L
    u0, u1 = u - VEST_W / 2, u + VEST_W / 2
    if lod == 0:
        # side walls and head of the vestibule
        m.block("plaster", w, u0, vg, .25, VEST_H, 0, VEST_D, _tint(lc, .97))
        m.block("plaster", w, u1 - .25, vg, .25, VEST_H, 0, VEST_D, _tint(lc, .97))
        m.block("plaster", w, u0, vg + VEST_H - .25, VEST_W, .25, 0, VEST_D, _tint(lc, .97))
        # glazed front: frame, two door leaves, side lights
        fw = VEST_W - .5
        gu0, gu1 = u0 + .25, u1 - .25        # glass extent between the side walls
        m.panel("glass", w, gu0, vg + .05, fw, VEST_H - .5, VEST_D - .06, GLASS)
        for uu in (gu0, u - .04, gu1 - .08):     # jambs and centre mullion
            m.block("metal_dark", w, uu, vg, .08, VEST_H - .3, VEST_D - .12, VEST_D, FRAME)
        m.block("metal_dark", w, gu0, vg + VEST_H - .38, fw, .08, VEST_D - .12, VEST_D, FRAME)
        # doors: two darker glass leaves beside the centre mullion, each with a push rail
        for du in (u - 1.21, u + .13):
            m.panel("glass", w, du, vg + .1, 1.08, 2.35, VEST_D - .02, _tint(GLASS, .8))
            m.block("metal", w, du, vg + 1.05, 1.08, .06, VEST_D - .06, VEST_D + .02, STEEL)
        # canopy
        m.block("concrete", w, u0 - 1.0, vg + VEST_H, VEST_W + 2.0, CAN_T, -.05, VEST_D + CAN_D, _tint(CONC, 1.05))
        m.block("metal_dark", w, u0 - 1.0, vg + VEST_H + CAN_T - .06, VEST_W + 2.0, .06, VEST_D + CAN_D - .1, VEST_D + CAN_D, FRAME)
        # steps down to the terrain
        p = w.at(u, vg, VEST_D + 1.0)[:2]
        g = float(ground(p[0], p[1]))
        drop = (w.z0 + vg) - g
        if drop > .12:
            n = int(math.ceil(drop / .17))
            riser = drop / n
            for k in range(n):
                v = vg - (k + 1) * riser
                m.block("concrete", w, u0 - .6 + .1 * k, v, VEST_W + 1.2 - .2 * k, riser + .02,
                        VEST_D + k * .34, VEST_D + (k + 1) * .34, CONC)
        elif drop > -.3:
            m.block("concrete", w, u0 - .6, vg - .06, VEST_W + 1.2, .1, VEST_D, VEST_D + 1.2, _tint(CONC, .97))
    else:
        m.panel("glass", w, u0 + .2, vg + .05, VEST_W - .4, VEST_H - .3, .06, GLASS)
        m.block("concrete", w, u0 - 1.0, vg + VEST_H, VEST_W + 2.0, CAN_T, -.05, VEST_D + CAN_D, _tint(CONC, 1.05))
    # name letters, two lines above the canopy (every lod: they identify the hall)
    h = LET_H
    for i, s in enumerate(("СПОРТНА ЗАЛА", "ХРИСТО БОТЕВ")):
        tw = _text_w(h, s)
        v = vg + VEST_H + CAN_T + .23 + (1 - i) * (h + .25)
        _text(m, w, u - tw / 2, v, h, s, LETTER if lod < 2 else _tint(LETTER, 1.2), .04, .1 if lod < 2 else .06)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    vg = zg - z0
    wc = P.get("wall_color") or WALL
    pc = P.get("wall_color2") or PIL
    rc = P.get("roof_color") or ROOF
    lc = P.get("accent") or LETTER
    n = len(ring)

    if lod == 2:
        ring2 = list(Polygon(ring).simplify(.8).exterior.coords)[:-1]
        m.prism("flat", ring2, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        w4 = Wall(ring[4], ring[5], z0, z1)
        m.panel("flat", w4, w4.L / 2 - 1.6, vg, 3.2, 2.6, .08, _tint(GLASS, 1.1))
        m.panel("flat", w4, w4.L / 2 - _text_w(.62, "СПОРТНА ЗАЛА") / 2, vg + 5.4, _text_w(.62, "СПОРТНА ЗАЛА"), .8, .08, _tint(lc, 1.3))
        return

    ws = []
    for i in range(n):
        ws.append(Wall(ring[i], ring[(i + 1) % n], z0, z1))

    # entrance position on edge 4 (John Lennon side, near the volleyball-federation POI)
    w4 = ws[4]
    ent_u = min(max(19.3, w4.L * .35), w4.L - VEST_W / 2 - 1.5)

    for i in range(n):
        w = ws[i]
        L = w.L
        col = _tint(wc, 1.0 if i % 2 else .97)
        zt = z1 - z0                                   # local top of the wall
        if L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        # the wall with the clerestory opening already cut (lod 0)
        if lod == 0 and i != 0:
            ops = [Opening(.7, vg + CLER_V0, L - 1.4, CLER_H, .18)]
            m.wall("plaster", w, ops, color=col)
        else:
            m.wall("plaster", w, color=col)
        m.block("concrete", w, 0, 0, L, vg + PLINTH_H, 0, .07, PLINTH)
        m.block("plaster", w, 0, zt - .55, L, .3, 0, .09, _tint(col, 1.06))
        _pilasters(m, w, vg, zt, pc)

        if i == 4:                                   # main entrance side
            _vestibule(m, w, ent_u, vg, lod, lc)
            _clerestory(m, w, vg, lod, col, skip=((ent_u - VEST_W / 2 - 1, ent_u + VEST_W / 2 + 1),))
        elif i == 1:                                 # park side: fitness centre "23 up"
            u = 18.53
            shopfront(m, w, u - 4.2, u + 4.2, vg + .02, 3.4, lod, rng(r, "shop", "23up"), "23 up", "leisure=fitness_centre")
            _clerestory(m, w, vg, lod, col)
        elif i == 2:                                 # park side: cafe
            u = 25.64
            shopfront(m, w, u - 3.4, u + 3.4, vg + .02, 3.2, lod, rng(r, "shop", "cafe"), None, "amenity=cafe")
            _clerestory(m, w, vg, lod, col)
        elif i == 0:                                 # service side: two big doors
            _service_door(m, w, 8.0, vg, lod)
            _service_door(m, w, 22.0, vg, lod)
            m.panel("door", w, 33.0, vg, 1.1, 2.3, .04, "#5a4632")
            if lod == 0:
                m.block("concrete", w, 7.6, vg + 3.72, 4.8, .14, 0, .9, _tint(CONC, 1.02))
                m.block("concrete", w, 21.6, vg + 3.72, 4.8, .14, 0, .9, _tint(CONC, 1.02))
        else:                                        # 3, 5: plain hall walls, one exit door on 5
            _clerestory(m, w, vg, lod, col)
            if i == 5:
                m.panel("door", w, L / 2 - .6, vg, 1.2, 2.4, .03, "#5a4632")

    # ---- flat roof with parapet (blocks, not a sweep: the outer face must read from the street)
    m.polygon("roof_bitumen", ring, z1, color=rc)
    zt = z1 - z0
    for i in range(n):
        w = ws[i]
        if w.L < 1.2:
            continue
        m.block("plaster", w, 0, zt, w.L, .66, -.02, .14, _tint(wc, .96))
        m.block("metal", w, -.02, zt + .62, w.L + .04, .1, -.18, .2, COPING)
    if lod == 1:
        return
    # roof plant: hatch box, HVAC units, vents, and a concrete walkway so the plant reads planned
    R = np.array(ring, float)
    c = R.mean(0)
    d = np.roll(R, -1, 0) - R
    Ln = np.hypot(d[:, 0], d[:, 1])
    k = int(np.argmax(Ln))
    ax = d[k] / Ln[k]
    pe = np.array([-ax[1], ax[0]])
    ang = math.degrees(math.atan2(ax[1], ax[0]))
    q = c + pe * 6.0
    m.box("plaster", (q[0], q[1], z1 + .55), (2.4, 2.0, 1.1), ang, "#b5b1a8")
    m.box("concrete", (c[0] + pe[0] * -1, c[1] + pe[1] * -1, z1 + .05), (14.0, 1.4, .1), ang + 90, "#98948a")     # path hatch -> plant row
    m.box("concrete", (c[0] + ax[0] * -4, c[1] + ax[1] * -4 + pe[1] * -8, z1 + .05), (20.0, 1.4, .1), ang, "#98948a")
    for f in (-14.0, -4.0, 6.0):
        q = c + ax * f + pe * (-8.0)
        m.box("metal", (q[0], q[1], z1 + .6), (3.0, 2.0, 1.2), ang, _tint(STEEL, .92 + .06 * (int(abs(f)) % 3)))
        m.box("metal_dark", (q[0], q[1], z1 + 1.24), (3.1, 2.1, .08), ang, FRAME)
    for f in (10.0, 16.0):
        q = c + ax * f + pe * 7.0
        m.box("metal", (q[0], q[1], z1 + .4), (.8, .8, .8), 0, STEEL)