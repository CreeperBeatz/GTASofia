"""Митница (Customs house), south of Sofia Airport terminal 1, cell c56_14.

A 4-level functionalist office block (11.4 m, eubucco estimate) from the socialist
office-architecture era: warm grey plaster, a stone plinth, brown aluminium
windows in a regular grid on the two street facades (north 24 m + west 25 m; the
long south and east sides are party walls against neighbours). The main entrance
sits in the middle of the north facade: glazed doors under a thin cantilever
canopy, three steps, and the blue name letters "МИТНИЦА / CUSTOMS" on the
plaster above. Flat bitumen roof with a light parapet coping, vent boxes and a
stair bulkhead. A few window AC units on the west facade.

No reference photos exist for this building; massing and heights come from the
map data, the facade treatment from the era's standard custom-house offices.
Params: wall_color (plaster), accent (name letters).
"""
import math
import numpy as np
from ks import Wall, rng
from parts.windows import facade

PLASTER_DEF = "#c9c3b4"     # warm grey plaster, sun-faded
PLASTER2 = "#c2bcaa"        # slightly darker patch tone
STONE = "#a9a294"           # plinth
CAP = "#d6d3ca"             # parapet coping
COPING = "#7e8285"          # dark metal coping strip
BLUE = "#274f86"            # name letters
FRAME_D = "#3d4247"         # entrance door frame / canopy edge
GLASSD = "#38444c"          # entrance glazing, dark
ROOF_C = "#8f9491"
AC = "#b9bcb8"

# stroke capitals (copied, standalone): char -> (width, segments)
GLYPH = {
    "А": (.66, [(.02, 0, .33, 1), (.33, 1, .64, 0), (.14, .40, .52, .40)]),
    "В": (.60, [(.02, 0, .02, 1), (.02, 1, .50, 1), (.50, 1, .50, .55), (.02, .55, .50, .55),
                (.50, .55, .50, 0), (.02, 0, .50, 0)]),
    "И": (.64, [(.02, 0, .02, 1), (.02, 1, .62, 0), (.62, 0, .62, 1)]),
    "М": (.72, [(.02, 0, .02, 1), (.02, 1, .36, .30), (.36, .30, .70, 1), (.70, 1, .70, 0)]),
    "Н": (.64, [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, .50, .62, .50)]),
    "О": (.64, [(.06, .02, .58, .02), (.58, .02, .58, .98), (.58, .98, .06, .98), (.06, .98, .06, .02)]),
    "С": (.62, [(.58, 1, .06, 1), (.06, 1, .06, 0), (.06, 0, .58, 0)]),
    "Т": (.66, [(.02, 1, .64, 1), (.33, 0, .33, 1)]),
    "У": (.64, [(.02, 1, .32, .34), (.62, 1, .32, .34), (.32, .34, .32, -.14)]),
    "Ц": (.68, [(.02, 0, .02, 1), (.50, 0, .50, 1), (.02, 0, .50, 0), (.50, .08, .66, -.16)]),
    "C": (.62, [(.58, 1, .06, 1), (.06, 1, .06, 0), (.06, 0, .58, 0)]),
    "U": (.64, [(.02, 1, .02, 0), (.02, 0, .62, 0), (.62, 0, .62, 1)]),
    "S": (.60, [(.06, 1, .54, 1), (.54, 1, .54, .54), (.06, .54, .54, .54), (.06, .54, .06, 0), (.06, 0, .54, 0)]),
    "T": (.66, [(.02, 1, .64, 1), (.33, 0, .33, 1)]),
    "M": (.72, [(.02, 0, .02, 1), (.02, 1, .36, .30), (.36, .30, .70, 1), (.70, 1, .70, 0)]),
}


def _seg(m, at, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [at(*a, n1) for a in (A, B, C, D)] + [at(*a, n0) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, at, u, v, h, s, color, n0=.05, n1=.13):
    t = .17 * h
    x = -len(s) * .80 * h / 2
    for ch in s:
        if ch != " ":
            w, segs = GLYPH.get(ch.upper(), GLYPH["О"])
            for x0, y0, x1, y1 in segs:
                _seg(m, at, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
            x += (w + .14) * h
        else:
            x += .40 * h


def build(b, m, lod, r, P):
    PLASTER = P.get("wall_color", PLASTER_DEF)
    BLUE_C = P.get("accent", BLUE)
    z0, zg, z1 = b.z0, b.zg, b.z1
    R = b.ring
    E = {e["i"]: e for e in b.edges}
    vg = zg - z0                       # ground level above z0 (0.45)
    H = z1 - z0                        # wall height 11.85
    STOREY = 2.55
    PLINTH = .9

    # ============================================================ lod 2
    if lod >= 2:
        m.prism("flat", R, z0, z1, color=PLASTER)
        m.polygon("flat", R, z1 + .02, color=ROOF_C)
        return

    # facade edges: visible (windows), party (plain), tiny jogs (plain)
    FACES = {7: 7, 9: 2, 0: 2, 2: 4, 4: 2}          # edge -> bays
    PLAIN = (1, 3, 5, 6, 8)

    for i in PLAIN:
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        col = PLASTER if E[i].get("party", 0) < .5 else PLASTER
        m.wall("plaster", w, color=col)

    for i, bays in FACES.items():
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        db = (3,) if i == 7 else ()
        facade(m, w, lod, r, "plaster", PLASTER, 4, bays, STOREY, vg,
               ww=1.7, wh=1.55, sillh=.9, style="brown", door_bays=db)
        # stone plinth + parapet coping on every faced wall
        m.block("stone", w, 0, 0, w.L, PLINTH + vg, -.02, .08, STONE)
        m.block("concrete", w, 0, H - .35, w.L, .35, -.02, .10, CAP)
        m.block("metal_dark", w, 0, H, w.L, .07, -.02, .14, COPING)

    # roof
    m.polygon("roof_bitumen", R, z1 + .02, color=ROOF_C)

    # ============================================================ entrance, middle of north facade (edge 7)
    w7 = Wall(R[7], R[8], z0, z1)
    at = w7.at
    uE = w7.L * .5 + .6                                  # door bay centre (bay 3)
    if lod == 0:
        # glazed door storefront standing 6 cm proud of the plaster
        dw, dh = 2.6, 2.5
        m.block("metal_dark", w7, uE - dw / 2 - .12, vg, .12, dh + .22, .02, .10, FRAME_D)
        m.block("metal_dark", w7, uE + dw / 2, vg, .12, dh + .22, .02, .10, FRAME_D)
        m.block("metal_dark", w7, uE - dw / 2 - .12, vg + dh + .10, dw + .24, .12, .02, .10, FRAME_D)
        m.panel("glass", w7, uE - dw / 2, vg + .05, dw, dh, .06, GLASSD)
        m.block("metal", w7, uE - .04, vg, .08, dh, .07, .11, "#8f9498")     # centre mullion
        for s in (-.28, .28):
            m.tube("metal", [at(uE + s, vg + 1.05, .13), at(uE + s, vg + 1.75, .13)], .03, 6, "#c8cbcc")
        # thin cantilever canopy
        m.block("concrete", w7, uE - 2.0, vg + 3.10, 4.0, .30, .02, 1.9, "#dedbd2")
        m.block("metal_dark", w7, uE - 2.0, vg + 3.10, 4.0, .30, 1.9, 1.99, COPING)
        # three steps down to the pavement + landing
        m.block("concrete", w7, uE - 1.7, 0, 3.4, vg, .02, 1.0, "#b3aea2")
        m.block("concrete", w7, uE - 1.9, 0, 3.8, vg - .14, 1.0, 1.35, "#b3aea2")
        m.block("concrete", w7, uE - 2.1, 0, 4.2, vg - .28, 1.35, 1.7, "#b3aea2")
        # name letters on the plaster above the canopy
        _text(m, lambda u, v, nn=0.0: at(u, v, nn), uE, vg + 4.30, .78, "МИТНИЦА", BLUE_C)
        _text(m, lambda u, v, nn=0.0: at(u, v, nn), uE, vg + 3.82, .30, "CUSTOMS", BLUE_C, .05, .10)

    # ============================================================ roof plant + bulkhead
    if lod == 0:
        m.block("plaster", Wall(np.array([9462.0, 1236.0]), np.array([9466.0, 1236.0]), z1, z1 + 2.6),
                0, 0, 4.0, 2.6, -3.0, 0, PLASTER2)                     # stair bulkhead
        m.block("metal_dark", Wall(np.array([9462.0, 1236.0]), np.array([9466.0, 1236.0]), z1 + 2.6, z1 + 2.72),
                0, 0, 4.2, .12, -3.1, .1, COPING)
        for cx, cy, s in ((9452.5, 1243.0, 1.4), (9455.0, 1234.0, 1.1), (9472.0, 1238.0, 1.6), (9468.0, 1226.0, 1.2)):
            m.box("metal", (cx, cy, z1 + .02 + s * .35), (s, s * .7, s * .7), color=AC)
        # window AC units under the sills of the west facade (edge 2), rng-driven
        w2 = Wall(R[2], R[3], z0, z1)
        rr = rng(b.id, "ac")
        for k in range(4):
            if rr.random() < .75:
                u = 1.9 + k * 3.0 + rr.uniform(-.3, .3)
                m.block("metal", w2, u, vg + .18, .72, .52, .05, .34, AC)

    return m