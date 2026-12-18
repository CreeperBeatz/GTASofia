"""Териториална дирекция „Държавен резерв" – София (Алдомировска 114).

A small single-storey government office bar (28.9 x 6.3 m, eaves 4.0 m) at the
edge of the Vazrazhdane west low-rise area - a plain functionalist building of
the socialist era, no photos in the dataset, so the look follows the map data +
the standard single-storey office type:

  - faded cream plaster (#cfc9ba) on a darker concrete plinth;
  - a regular grid of white PVC windows (9 bays, ~3.2 m) on both long faces,
    one small window on the west end, a service door on the north face;
  - the entrance at the EAST end (edge 1, 8.5 m from Алдомировска - the address
    street): double metal door with a transom, stone surround, thin concrete
    canopy, two short steps and a concrete apron;
  - the name sign "ДЪРЖАВЕН РЕЗЕРВ" - navy board, off-white stroke letters -
    centred above the canopy;
  - flat roof with a 0.55 m parapet and coping, roof_bitumen deck, two vent
    boxes, an exhaust stack and a slim aerial;
  - downpipes at the four corners.

Params: wall_color, wall_color2, accent (sign board), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, GLASS

# ---- colours (muted)
WALL = "#cfc9b8"          # faded cream plaster
WALL2 = "#d9d4c4"         # cornice / plinth coping, a shade lighter
PLINTH = "#96907f"        # concrete base band
ROOF = "#706e68"          # flat roof deck: dark bitumen, reads from above
COPING = "#b6b2a8"        # lighter cap so the roof edge reads crisply from the air
SIGN = "#33465f"          # sign board: muted official navy
LETTER = "#eceadf"        # off-white stroke letters
FRAME = "#ddd9cf"         # white PVC window frames
DOOR = "#54585e"          # metal double door, a touch lighter than black
DARKGLASS = "#5f6d7a"     # door glazing: sky-lit grey-blue, not a black hole
CONC = "#b4afa5"          # canopy, steps, apron
PIPE = "#8b8778"

PARA_H = 0.45             # parapet height above the eaves
COP_H = 0.11              # coping thickness
WIN_W, WIN_H = 1.5, 1.8   # window size on the long faces
SILL = 1.0                # sill above the floor level
DOOR_W, DOOR_H = 1.9, 2.1 # entrance double door

SIGN_TXT = "ДЪРЖАВЕН РЕЗЕРВ"

# ---------------------------------------------------------------- mini block font (copied helper, + Е and Ж)
GLYPHS = {
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Ъ": [(0, 5.0, 0.6, 6.4), (0, 4.4, 1.4, 5.0), (1.9, 0, 2.7, 7), (4.1, 0, 4.9, 7), (2.7, 6.3, 4.1, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "Ж": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (1, 3, 4, 4),
          [(1, 4), (2, 6.4), (2, 5.4), (1, 3)], [(3, 5.4), (3, 6.4), (4, 4), (4, 3)]],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat"):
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
                pts = [w.at(a, b, n) for a, b in (q[0], q[1], q[2], q[0], q[2], q[3])]
                m.tri(mat, np.array(pts), None, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, z1, zg = b.z0, b.z1, b.zg
    ring = [tuple(p[:2]) for p in b.ring]
    n = len(ring)
    vf = zg - z0                                   # floor level as v on the walls
    wall = P.get("wall_color") or WALL
    wall2 = P.get("wall_color2") or WALL2
    acc = P.get("accent") or SIGN
    rc = P.get("roof_color") or ROOF

    if lod == 2:
        m.prism("flat", ring, z0, z1, top=True, color=wall)
        return

    walls = [Wall(ring[i], ring[(i + 1) % n], z0, z1) for i in range(n)]

    # ---- window grid on the two long faces (edges 0 south, 2 north)
    wins = {}
    for ei in (0, 2):
        w = walls[ei]
        nb = max(1, round(w.L / 3.2))
        sp = w.L / nb
        wins[ei] = [(min(max((k + .5) * sp - WIN_W / 2, .4), w.L - WIN_W - .4), vf + SILL) for k in range(nb)]

    for ei, w in enumerate(walls):
        ops = [Opening(u, v, WIN_W, WIN_H, .16) for u, v in wins.get(ei, [])]
        if ei == 1:                                               # entrance opening on the east end
            ops.append(Opening((w.L - DOOR_W) / 2, vf, DOOR_W, DOOR_H + .1, .16))
        if ei == 3:                                               # small window on the west end
            ops.append(Opening(w.L / 2 - .45, vf + 2.2, .9, .7, .16))
        m.wall("plaster", w, ops, color=wall)
        if lod == 0:
            for u, v in wins.get(ei, []):
                # one calm office facade: white PVC everywhere, life comes from
                # half-lowered blinds and missing sills, not frame colour
                bl = r.uniform(.25, .5) if r.random() < .34 else None
                window(m, w, u, v, WIN_W, WIN_H, 0, "white", r, sill=r.random() < .8, depth=.08, blind=bl)
            if ei == 3:
                window(m, w, w.L / 2 - .45, vf + 2.2, .9, .7, 0, "white", r, sill=True, depth=.08)
        else:
            for u, v in wins.get(ei, []):
                m.panel("glass", w, u, v, WIN_W, WIN_H, .02, GLASS)
            if ei == 3:
                m.panel("glass", w, w.L / 2 - .45, vf + 2.2, .9, .7, .02, GLASS)

        # plinth band
        m.block("concrete", w, 0, .15, w.L, 1.30, 0, .04, PLINTH)
        # shadow-gap string course under the parapet
        m.block("flat", w, 0, 3.96, w.L, .06, 0, .06, "#b0aa99")
        # parapet band + coping (skip nothing; the sign stays below it)
        m.block("plaster", w, 0, 4.02, w.L, PARA_H, 0, .05, wall)
        m.block("concrete", w, 0, 4.02 + PARA_H, w.L, COP_H, 0, .12, COPING)
        if lod == 0 and ei in (0, 2):
            # faded repaint patches in the piers between the windows - only
            # subtle plaster tone shifts (dark variants read as wooden shutters)
            ws = sorted(wins[ei])
            for k in range(len(ws) - 1):
                if r.random() < .22:
                    u0 = ws[k][0] + WIN_W + .15
                    u1 = ws[k + 1][0] - .15
                    if u1 - u0 > 1.0:
                        pu = u0 + r.uniform(0, (u1 - u0) - min(1.4, u1 - u0))
                        pw = min(1.4, u1 - pu)
                        pv = vf + r.uniform(.3, .8)
                        ph = r.uniform(1.2, 2.0)
                        m.panel("plaster", w, pu, pv, pw, ph, .025, "#d8d2c2" if r.random() < .6 else "#cec8b7")

    # ---- entrance on the east end (edge 1, faces Алдомировска)
    w1 = walls[1]
    L1 = w1.L
    du = (L1 - DOOR_W) / 2                                       # door left edge
    if lod == 0:
        # stone surround
        m.block("concrete", w1, du - .25, vf, .25, DOOR_H + .4, 0, .08, WALL2)
        m.block("concrete", w1, du + DOOR_W, vf, .25, DOOR_H + .4, 0, .08, WALL2)
        m.block("concrete", w1, du - .25, vf + DOOR_H, DOOR_W + .5, .15, 0, .08, WALL2)
        # door leaves with upper glazing
        m.block("door", w1, du, vf, DOOR_W / 2 - .03, DOOR_H, .02, .07, DOOR)
        m.block("door", w1, du + DOOR_W / 2 + .03, vf, DOOR_W / 2 - .03, DOOR_H, .02, .07, DOOR)
        m.block("metal_dark", w1, du + DOOR_W / 2 - .05, vf, .1, DOOR_H, .02, .08, "#33363b")
        m.panel("glass", w1, du + .12, vf + 1.15, DOOR_W / 2 - .3, .75, .075, DARKGLASS)
        m.panel("glass", w1, du + DOOR_W / 2 + .18, vf + 1.15, DOOR_W / 2 - .3, .75, .075, DARKGLASS)
        # steel pull handles on the meeting stiles
        for su in (du + DOOR_W / 2 - .16, du + DOOR_W / 2 + .10):
            m.block("metal", w1, su, vf + .95, .06, .42, .08, .14, "#9a9da1")
        # thin concrete canopy (dropped a little: breathing room under the sign)
        m.block("concrete", w1, du - .5, vf + DOOR_H + .12, DOOR_W + 1.0, .14, 0, 1.05, CONC)
        m.block("concrete", w1, du - .5, vf + DOOR_H + .05, DOOR_W + 1.0, .07, .95, 1.05, CONC)
        # two short steps down to the yard, two tones so they read from the street
        gmid = ground(*w1.at(L1 / 2, 0)[:2])
        vg = gmid - z0
        m.block("concrete", w1, du - .35, vg + .10, DOOR_W + .7, vf - vg - .10, 0, .55, CONC)
        m.block("concrete", w1, du - .55, vg, DOOR_W + 1.1, .10, 0, .95, "#c2bdb2")
        # apron slab towards the pavement
        m.block("paving", w1, du - 1.2, vg - .02, DOOR_W + 2.4, .08, .95, 3.2, "#aaa59b")
        # address plate + wall lamps
        m.block("flat", w1, du + DOOR_W + .35, vf + 1.5, .18, .26, .02, .06, "#e8e6df")
        for su in (du - .55, du + DOOR_W + .3):
            m.block("metal_dark", w1, su, vf + 2.15, .22, .12, .02, .22, "#3a3d42")
        # name sign above the canopy
        hh = .40
        tw = text_width(SIGN_TXT, hh)
        su = (L1 - tw) / 2
        vb = 3.16
        m.block("flat", w1, su - .35, vb - .12, tw + .7, hh + .34, 0, .12, acc)
        block_text(m, w1, su, vb, SIGN_TXT, hh, LETTER, .16)
    else:
        m.panel("door", w1, du, vf, DOOR_W, DOOR_H, .03, DOOR)
        m.block("concrete", w1, du - .5, vf + DOOR_H + .12, DOOR_W + 1.0, .14, 0, 1.05, CONC)
        hh = .40
        tw = text_width(SIGN_TXT, hh)
        m.block("flat", w1, (L1 - tw) / 2 - .35, 3.04, tw + .7, hh + .34, 0, .12, acc)

    # ---- service door on the north face (edge 2), near the east end
    if lod == 0:
        w2 = walls[2]
        u = w2.L - 4.0
        m.block("concrete", w2, u - .12, vf, .12, 2.3, 0, .06, WALL2)
        m.block("concrete", w2, u + 1.02, vf, .12, 2.3, 0, .06, WALL2)
        m.block("concrete", w2, u - .12, vf + 2.15, 1.26, .15, 0, .06, WALL2)
        m.panel("metal", w2, u, vf, 1.0, 2.15, .03, "#7d8085")
        m.block("concrete", w2, u - .3, vf - .02, 1.6, .06, 0, .5, CONC)
    elif lod == 1:
        w2 = walls[2]
        m.panel("metal", w2, w2.L - 4.0, vf, 1.0, 2.15, .03, "#7d8085")

    # ---- flat roof: deck, vents, exhaust, aerial
    m.polygon("roof_bitumen", ring, z1, (), rc)
    if lod == 0:
        from shapely.geometry import Polygon, Point
        Pp = Polygon(ring)
        cx, cy = sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n
        for dx, dy in ((-8.0, 0.8), (5.5, -0.6)):
            x, y = cx + dx, cy + dy
            if Pp.contains(Point(x, y)):
                m.box("metal", (x, y, z1 + .28), (.9, .7, .56), 11, "#9b9992")
        m.tube("metal_dark", [(cx + 9.5, cy + .3, z1), (cx + 9.5, cy + .3, z1 + 1.0)], .09, 8, "#6f6c66")
        m.tube("metal", [(cx - 11.0, cy + .5, z1), (cx - 11.0, cy + .5, z1 + 2.6)], .035, 6, "#9a978f")
        m.tube("metal", [(cx - 11.6, cy + .5, z1 + 2.2), (cx - 10.4, cy + .5, z1 + 2.2)], .02, 5, "#9a978f")

    # ---- downpipes at the four corners
    for i in range(n):
        x, y = ring[i]
        m.tube("metal", [(x, y, z0 + .2), (x, y, z1 - .35)], .055, 6, PIPE)