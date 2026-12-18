"""House museum "Hristo Smirnenski" (Къща музей "Христо Смирненски"), Овче поле 116, Krasno Selo.

Data: one small 2-level house, 11.0 x 9.3 m footprint (6-point outline, one 0.6 m
notch), eaves zg+6.2 m, ground floor 0.47 m above the wall base. Edge 0 (11.0 m)
faces the road Овче поле 2.9 m off and carries the entrance; edge 5 is party
(neighbouring house) so it stays blank. No photo on file: a typical Sofia
interwar house museum - white sun-faded plaster on a grey stone plinth, steep
red tile hipped roof with one chimney, white-framed windows, dark green door
with a small hood, concrete stoop, bronze plaque, and a low garden fence with a
gate and a paved path on the street side.

Params: wall_color, roof_color, accent."""
import math

from ks import Wall, Opening, ground
from parts.roofs import pitched_roof
from parts import entrances as ENT
from parts import windows as WIN

C_WALL = "#e9e4d6"          # sun-faded white plaster
C_PLINTH = "#9b968b"        # grey stone plinth
C_ROOF = "#94503b"          # muted red tile
C_IRON = "#3a3d40"          # dark iron railing
C_FENCE = "#ddd8ca"         # low garden wall, white-washed
C_CAP = "#e6e2d6"
C_PATH = "#b9b4a8"

FL = 3.1                    # storey height (6.2 / 2)
PITCH = 32                  # roof pitch, degrees
FENCE_OFF = 2.0             # garden fence stand-off from the street wall


def _n(a, b, c):
    return ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
            (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
            (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _q(m, mat, a, b, c, d, color, ref):
    """Quad a,b,c,d seen CCW from outside; reverses it so the normal faces ref."""
    n = _n(a, b, c)
    if n[0] * (ref[0] - a[0]) + n[1] * (ref[1] - a[1]) + n[2] * (ref[2] - a[2]) < 0:
        m.quad(mat, a, d, c, b, color)
    else:
        m.quad(mat, a, b, c, d, color)


def _out(p, q, z, d=2.0):
    """A point d metres outside the CCW outline edge p->q, at height z."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-6
    return ((p[0] + q[0]) / 2 + dy / L * d, (p[1] + q[1]) / 2 - dx / L * d, z)


def build(b, m, lod, r, P):
    WALL = P.get("wall_color", C_WALL)
    ROOF = P.get("roof_color", C_ROOF)
    ring = b["ring"]
    zg, z0, z1 = b.zg, b.z0, b.z1
    gv = zg - z0
    cx, cy = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)

    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=WALL, top=False)
        # hipped massing: slope quads from the eaves ring up to a ring scaled
        # toward the centroid, closed by a flat top polygon
        span = min(math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2]))
        rise = math.tan(math.radians(PITCH)) * span / 2
        rmax = max(math.dist((cx, cy), pt) for pt in ring)
        s = max(.2, 1.0 - (rise / math.tan(math.radians(PITCH))) / rmax)
        top = [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in ring]
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            _q(m, "flat", (*ring[i], z1), (*ring[j], z1), (*top[j], z1 + rise), (*top[i], z1 + rise),
               ROOF, _out(ring[i], ring[j], z1 + rise * .4))
        m.polygon("flat", top, z1 + rise, [], ROOF)
        return

    n = len(ring)
    walls = [Wall(ring[i], ring[(i + 1) % n], z0, z1) for i in range(n)]
    Ls = [w.L for w in walls]
    party = [e.get("party", 0) for e in b["edges"]]

    ent_u = Ls[0] / 2                                       # door centred on the street wall

    # ---- openings: bays of ~3.2 m, none on party or tiny edges
    ops = {i: [] for i in range(n)}
    for i, w in enumerate(walls):
        if w.L < 1.2 or party[i] > .5:
            continue
        nb = max(1, round(w.L / 3.2))
        pitch = w.L / nb
        ww = min(1.3, pitch - 1.2)                          # narrow tall lights, as on the
        for k in range(nb):                                 # house-museum photos
            cu = pitch * (k + .5)
            if i == 0 and abs(cu - ent_u) < 1.3:
                continue                                    # door bay
            ops[i].append(Opening(cu - ww / 2, gv + .9, ww, 1.9, depth=.14))          # floor 0
            ops[i].append(Opening(cu - ww / 2, gv + FL + .8, ww, 1.7, depth=.14))     # floor 1
        if i == 4:
            ops[i] = [o for o in ops[i] if o.v > gv + 1]     # the 2.3 m notch: upper floor only

    for i, w in enumerate(walls):
        m.wall("plaster", w, color=WALL, openings=ops[i])
        if lod == 0:
            for op in ops[i]:
                st = "white" if r.random() > .25 else "brown"
                WIN.window(m, w, op.u, op.v, op.w, op.h, lod, style=st, r=r,
                           blind=r.random() < .15)

    # ---- stone plinth: separate wall 2 cm proud, split around the door
    for i, w in enumerate(walls):
        nn = w.n
        p2 = (w.p[0] + nn[0] * .02, w.p[1] + nn[1] * .02)
        q2 = (w.q[0] + nn[0] * .02, w.q[1] + nn[1] * .02)
        segs = [(p2, q2)]
        if i == 0:
            pa = (p2[0] + w.d[0] * (ent_u - .8), p2[1] + w.d[1] * (ent_u - .8))
            pb = (p2[0] + w.d[0] * (ent_u + .8), p2[1] + w.d[1] * (ent_u + .8))
            segs = [(p2, pa), (pb, q2)]
        for a, bq in segs:
            m.wall("stone", Wall(a, bq, z0, zg + .9), color=C_PLINTH)

    # ---- entrance: dark green house door with hood, stoop down to the ground
    ENT.entrance(m, walls[0], ent_u, gv, lod, "house", r)
    # dark maroon museum plaque beside the door, as on the house-museum photos
    m.panel("concrete", walls[0], ent_u + .85, gv + 1.3, .45, .65, .05, "#5a3530")
    m.panel("concrete", walls[0], ent_u + .92, gv + 1.38, .31, .49, .06, "#7c473e")

    # ---- roof
    if lod == 1:
        # pitched_roof's stepped planes fall apart on this zigzag outline; draw
        # the clean hipped massing directly, same as the lod2 block
        span = min(math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2]))
        rise = math.tan(math.radians(PITCH)) * span / 2
        rmax = max(math.dist((cx, cy), pt) for pt in ring)
        s = max(.2, 1.0 - (rise / math.tan(math.radians(PITCH))) / rmax)
        top = [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in ring]
        for i in range(n):
            j = (i + 1) % n
            _q(m, "roof_tile", (*ring[i], z1), (*ring[j], z1), (*top[j], z1 + rise), (*top[i], z1 + rise),
               ROOF, _out(ring[i], ring[j], z1 + rise * .4))
        m.polygon("roof_tile", top, z1 + rise, [], ROOF)
        # chimney near the ridge
        cs = .3
        chr = [(cx - cs, cy - cs), (cx + cs, cy - cs), (cx + cs, cy + cs), (cx - cs, cy + cs)]
        m.prism("plaster", chr, z1 + rise * .5, z1 + rise + .8, color="#7d6a5c")
    else:
        pitched_roof(m, b, z1, lod, r, "hipped", PITCH, .45, ROOF, dormers=0, chimneys=1)

    # ---- low garden fence along the street edge, gate aligned with the door
    w0 = walls[0]
    nn = w0.n
    f0 = (w0.p[0] + nn[0] * FENCE_OFF, w0.p[1] + nn[1] * FENCE_OFF)
    f1 = (w0.q[0] + nn[0] * FENCE_OFF, w0.q[1] + nn[1] * FENCE_OFF)
    fw = Wall(f0, f1, z0, zg + 1.6)
    Lf = fw.L
    zt = lambda h: h - z0
    gu0, gu1 = ent_u - .9, ent_u + .9
    # low white wall + iron railing, gate opening in the middle
    for u0, u1 in ((0, gu0), (gu1, Lf)):
        m.block("plaster", fw, u0, zt(zg - .5), u1 - u0, zt(zg + .45) - zt(zg - .5), -.11, 0, C_FENCE)
        m.block("concrete", fw, u0 - .02, zt(zg + .45), u1 - u0 + .04, .06, -.14, .03, C_CAP)
        if lod == 0:
            npk = max(2, int((u1 - u0) / .22))
            for k in range(npk + 1):
                u = u0 + (u1 - u0) * (k + .5) / (npk + 1)
                m.block("metal_dark", fw, u - .025, zt(zg + .45), .05, zt(zg + 1.35) - zt(zg + .45), -.02, .02, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + 1.35), u1 - u0, .04, -.02, .02, C_IRON)
    # chunky stone gate posts + simple leaves
    for u in (gu0 - .24, gu1):
        m.block("stone", fw, u, zt(zg - .5), .24, zt(zg + 1.5) - zt(zg - .5), -.14, .14, C_PLINTH)
        m.block("concrete", fw, u - .04, zt(zg + 1.5), .32, .06, -.17, .17, C_CAP)
    if lod == 0:
        for s in (0, 1):
            u0 = gu0 + s * (gu1 - gu0) / 2
            lw = (gu1 - gu0) / 2
            m.block("metal_dark", fw, u0, zt(zg + .1), .05, zt(zg + 1.3) - zt(zg + .1), -.02, .02, C_IRON)
            m.block("metal_dark", fw, u0 + lw - .05, zt(zg + .1), .05, zt(zg + 1.3) - zt(zg + .1), -.02, .02, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + 1.3), lw, .04, -.02, .02, C_IRON)
            m.block("metal_dark", fw, u0, zt(zg + .1), lw, .04, -.02, .02, C_IRON)
    else:
        m.panel("metal_dark", fw, gu0, zt(zg + .1), gu1 - gu0, zt(zg + 1.25) - zt(zg + .1), 0, C_IRON)

    # paved path from the gate to the stoop, draped on the terrain
    gp = fw.at(ent_u, 0, 0)
    dp = w0.at(ent_u, 0, .9)
    m.ribbon("paving", [(gp[0], gp[1]), ((gp[0] + dp[0]) / 2, (gp[1] + dp[1]) / 2), (dp[0], dp[1])],
             1.3, lambda xs, ys: ground(xs, ys) + .04, C_PATH)