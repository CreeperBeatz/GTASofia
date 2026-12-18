"""Националното сдружение на общините в Република България, Голаш 23 (w306179865).

A small three-storey administrative office (19.6 x 11.0 m rotated rectangle,
eaves 11.4 m) in a quiet villa neighbourhood next to the Armenian embassy.
Not a monument: a plain sun-faded institutional building of the 1970s-80s,
warm cream plaster over a stone plinth, a regular six-bay window grid on the
long facades, tall floors with deep sills, a shallow cornice band and a flat
roof with a concrete parapet. The entrance faces Голаш street (edge 1):
recessed wooden double door under a thin concrete canopy, steps down to the
pavement and a white sign board with the association's name in block letters.
A couple of AC units and downpipes at the corners break the plaster.

Params: wall_color, roof_color, accent (sign board letters)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground, rng
from parts.windows import window, GLASS

WALL = "#d7cdb6"          # sun-faded warm cream plaster
TRIM = "#e7e1d3"          # cornices, window surrounds, sign board
PLINTH = "#a49b8a"        # stone base
COPING = "#b5b1a6"        # parapet coping / canopy concrete
ROOF = "#8b8a86"          # bitumen membrane
DARK = "#3c3a36"          # shadow gap under the cornice
DOOR = "#4e4034"          # stained wooden door leaves
STEEL = "#8f9499"
INK = "#2c3a4a"           # sign letters, muted institutional blue

ST = 3.8                  # storey height (3 x 3.8 = 11.4 m eaves)
PAR = 0.5                 # parapet above the eaves
SIGN_W, SIGN_H = 5.6, 1.05
SIGN_LINES = ("НАЦИОНАЛНОТО СДРУЖЕНИЕ", "НА ОБЩИНИТЕ В РЕПУБЛИКА БЪЛГАРИЯ")

# block capitals on a 5 x 7 grid, same style as the other landmarks
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 0, 5, 3)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 0, 5, 3)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 1, 1, 6), (4, 1, 5, 6), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(0, 0, 1, 6), (4, 0, 5, 6), (2, 0, 3, 7), (1, 2.5, 4, 3.5)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [(.5, 0, 1.5, 7), (4, 0, 5, 7), (1.5, 6, 4, 7)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(1, 6, 5, 7), (0, 4.5, 1, 6.5), (0, .5, 1, 2.5), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.2, 7), (3.4, 2.4), (2.2, 2.4)], (4, 2.4, 5, 7), (2.2, 0, 3.2, 2.8)],
    "Ц": [(0, 0, 1, 6), (3.6, 0, 4.6, 6), (1, 5, 3.6, 6), (3.6, -1.6, 4.6, .8)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4), (0, 4, 1, 6),
          [(0.9, 3.4), (2.3, 3.4), (1.0, 0), (0, 0)]],
    "Щ": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1), (3.6, -1.8, 5, .8)],
}
ADV = 6.0


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    """Block capitals laid on wall w at (u, v), letter height h, protruding n."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.quad("flat", w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y1, n), color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def walls(b, top):
    R = b.ring
    for i in range(len(R)):
        yield i, Wall(R[i], R[(i + 1) % len(R)], b.z0, top)


def entrance(m, w, uc, gv, lod, r, col, ink):
    """Recessed wooden double door, concrete canopy on steel rods, steps,
    sign board with the association name above."""
    pw = 2.0
    if lod == 0:
        d = -.30
        for sgn in (-1, 1):                                   # two leaves
            lu = uc + (0 if sgn > 0 else -pw / 2 + .08)
            m.panel("door", w, lu, gv, pw / 2 - .08, 2.45, d, DOOR)
            m.panel("glass", w, lu + .10, gv + 1.35, pw / 2 - .30, .95, d + .02, _tint(GLASS, .85))
            m.panel("wood", w, lu + .08, gv + .35, pw / 2 - .26, .06, d + .02, _tint(DOOR, 1.25))
        m.panel("glass", w, uc - pw / 2 + .08, gv + 2.5, pw - .16, .42, d, _tint(GLASS, .8))   # transom
        m.block("plaster", w, uc - pw / 2 - .14, gv, .14, 2.95, 0, .10, TRIM)                  # surround
        m.block("plaster", w, uc + pw / 2, gv, .14, 2.95, 0, .10, TRIM)
        m.block("plaster", w, uc - pw / 2 - .14, gv + 2.95, pw + .28, .14, 0, .10, TRIM)
        m.panel("concrete", w, uc - pw / 2 - .1, gv - .04, pw + .2, .16, .10, COPING)          # threshold
    else:
        m.panel("door", w, uc - .9, gv, 1.8, 2.4, .02, DOOR)
    cv = gv + 3.05                                               # canopy slab on two steel rods
    m.block("concrete", w, uc - 1.4, cv, 2.8, .14, 0, 1.15, COPING)
    if lod == 0:
        m.block("concrete", w, uc - 1.4, cv + .14, 2.8, .05, 1.10, 1.15, _tint(COPING, .92))   # drip edge
        for sgn in (-1, 1):
            m.tube("metal_dark", [w.at(uc + sgn * 1.1, cv + .45, .04), w.at(uc + sgn * 1.1, cv + .14, 1.05)], .045, 6, STEEL)
        gz = ground(*w.at(uc, 0, 1.3)[:2])                       # steps down to the pavement
        drop = (w.z0 + gv) - gz
        if drop > .2:
            nst = max(2, min(5, round(drop / .17)))
            rise = drop / nst
            for k in range(nst):
                zt = w.z0 + gv - rise * (k + 1)
                m.box("concrete", (w.at(uc, 0, 0)[0] + w.n[0] * (.32 + k * .34),
                                   w.at(uc, 0, 0)[1] + w.n[1] * (.32 + k * .34), zt - .07),
                      (2.5, .36, .15), rot=math.degrees(math.atan2(w.d[1], w.d[0])), color="#aca89e", bottom=False)
    bv = cv + .45                                                # sign board above the canopy
    m.block("plaster", w, uc - SIGN_W / 2, bv, SIGN_W, SIGN_H, 0, .06, TRIM)
    for k, s in enumerate(SIGN_LINES):
        h = .23 if k == 0 else .195
        sign_text(m, w, uc - sign_width(s, h) / 2, bv + SIGN_H - .12 - k * .42 - h, h, s, ink, .07)


def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    roofc = P.get("roof_color") or ROOF
    ink = P.get("accent") or INK
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0
    m.cover(b["id"])

    if lod == 2:                                      # far: flat blocks only
        for i, w in walls(b, z1):
            m.wall("flat", w, color=col)
        m.polygon("flat", b.ring, z1, (), roofc)
        return

    for i, w in walls(b, z1 + PAR):
        L = w.L
        if L < 1.2:
            continue
        n = max(1, round(L / 3.3))
        s = L / n
        ops, kinds = [], []
        ent = (i == 1)                                 # entrance on the Golash side
        for k in range(n):
            cu = (k + .5) * s
            if ent and k == n // 2:
                ops.append(Opening(cu - 1.0, gv, 2.0, 2.95, depth=.22)); kinds.append("ent")
                continue
            for f in range(3):
                v0 = gv + f * ST + .95
                wh = 2.2 if f == 0 else 1.9
                ops.append(Opening(cu - .75, v0, 1.5, wh, depth=.18)); kinds.append("win")
        cut = m.wall("plaster", w, ops, color=col)
        # stone plinth: 1 m of stone above the local ground (plain concrete,
        # the textured stone material reads as noise at street distance)
        g0 = ground(*((w.p + w.q) / 2))
        v0 = max(0.0, g0 - z0 - .05)
        m.block("concrete", w, 0, v0, L, g0 - z0 + 1.0 - v0, 0, .05, PLINTH)
        if lod == 0:
            tcol = _tint(col, 1.07)          # surrounds a touch lighter than the wall
            # sun-faded / repainted plaster patches in the spandrel bands only
            # (never over glass: they stay between window head and next sill)
            rp = rng(b.id, "patch", i)
            for f in range(3):
                vs = gv + f * ST + (3.25 if f == 0 else 2.95)
                ve = gv + (f + 1) * ST + .88
                k = 0
                while k < n:
                    if rp.random() < .38:
                        wdu = s * rp.uniform(.8, min(2.5, n - k))
                        uu = (k + .5) * s - wdu / 2
                        m.panel("plaster", w, uu, vs, wdu, ve - vs, .02,
                                _tint(col, rp.choice((.93, 1.0, 1.05, 1.09))))
                        k += max(1, int(round(wdu / s)))
                    else:
                        k += 1
            for op, kd in zip(cut, kinds):
                u, v, wd, h = op.u, op.v, op.w, op.h
                if kd == "ent":
                    entrance(m, w, u + wd / 2, gv, lod, r, col, ink)
                    continue
                window(m, w, u, v, wd, h, 0, style="white", r=r, sill=True)
                t = .08
                m.panel("plaster", w, u - t, v + h, wd + 2 * t, t, .03, tcol)
                m.panel("plaster", w, u - t, v - .02, t, h + .02, .03, tcol)
                m.panel("plaster", w, u + wd, v - .02, t, h + .02, .03, tcol)
            ra = rng(b.id, "ac", i)
            for k in range(1, n):                      # wall-mounted condensers,
                if k < n and ra.random() < .45:        # body + dark grill + bracket
                    au = (k + .5) * s
                    az = gv + (1 if ra.random() < .6 else 2) * ST - .62
                    m.block("metal", w, au - .36, az, .72, .50, .07, .52, "#b3b1aa")
                    m.panel("metal_dark", w, au - .32, az + .04, .64, .42, .52, "#4a4844")
                    m.block("metal_dark", w, au - .30, az - .10, .60, .06, .07, .30, STEEL)
            if i in (0, 2):                            # downpipes at the corners
                for uu in (.18, L - .27):
                    m.block("metal", w, uu, v0, .09, z1 - z0 - v0 - .2, .05, .13, STEEL)
        elif lod == 1:
            for op, kd in zip(cut, kinds):
                if kd == "ent":
                    entrance(m, w, op.u + op.w / 2, gv, lod, r, col, ink)
                else:
                    m.panel("glass", w, op.u, op.v, op.w, op.h, .02, GLASS)
        # cornice band, shadow gap, parapet above the eaves
        m.block("plaster", w, 0, z1 - z0 - .62, L, .30, 0, .10, TRIM)
        m.block("flat", w, 0, z1 - z0 - .32, L, .12, 0, .02, DARK)
        m.block("concrete", w, 0, z1 - z0, L, PAR, 0, .04, COPING)

    # flat roof recessed under the parapet: weathered membrane with repair
    # patches, coping, vents and a couple of condensers
    m.polygon("roof_bitumen" if lod == 0 else "flat", b.ring, z1, (), roofc)
    Pp = Polygon(b.ring)
    cap = Pp.buffer(.20, join_style=2).difference(Pp.buffer(-.20, join_style=2))
    if lod == 0 and not cap.is_empty:
        m.shape("concrete", cap, z1 + PAR, "#a8a49a")
        rp = rng(b.id, "roof")
        p = Pp.representative_point()
        inner = Pp.buffer(-1.2, join_style=2)
        bx = inner.bounds if not inner.is_empty else Pp.bounds
        for k in range(4):                             # patch repairs in the membrane
            px, py = rp.uniform(bx[0], bx[2]), rp.uniform(bx[1], bx[3])
            m.quad("flat", (px, py, z1 + .02), (px + rp.uniform(.8, 2.2), py, z1 + .02),
                   (px + rp.uniform(.8, 2.2), py + rp.uniform(.8, 1.8), z1 + .02),
                   (px, py + rp.uniform(.8, 1.8), z1 + .02), _tint(roofc, rp.choice((.82, .9, 1.12))))
        for k in range(3):                             # vent pipes with caps
            vx, vy = p.x + rp.uniform(-4, 4), p.y + rp.uniform(-3, 3)
            m.tube("metal_dark", [(vx, vy, z1), (vx, vy, z1 + .55)], .07, 6, "#8f8c85")
            m.box("metal_dark", (vx, vy, z1 + .60), (.26, .26, .06), 0, "#7c7973")
        m.box("metal_dark", (p.x + 2.5, p.y + 1.5, z1 + .45), (.7, .7, .9), 0, "#8f8c85")
        m.tube("metal_dark", [(p.x - 3.0, p.y - 2.0, z1), (p.x - 3.0, p.y - 2.0, z1 + 2.2)], .03, 5, STEEL)