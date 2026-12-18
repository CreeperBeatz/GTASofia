"""Cell c00_-10 (Boyana East / Бояна-изток): a villa quarter of 1-3 floor houses on sett
lanes above the Boyana church, the small пл. Сборище with Боянско ханче, a war memorial
on the north green, a mapped playground point, garage rows and big grass terraces on the
slope.

What this file adds (the generic modules leave it empty):
  - the hanche's wooden terrace deck, pergola with vines, entrance and fascia sign,
  - the square paving strip and two kerbed flower beds by пл. Сборище,
  - a paved disc and bench at the military memorial (-1759,-3414),
  - the playground: sand pad, swing, slide, climbing frame (only a point is mapped),
  - concrete aprons in front of the eight garage / shed / workshop buildings,
  - three clothes lines in the yards,
  - low stone terrace walls tracing the contours of the big south-west grass slope.
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, Wall
from ks import roads as R

DECK_Z = 0.18       # wooden deck above terrain
PAVE_Z = 0.13       # paved surfaces, same as the ground/paths pavement
SAND_Z = 0.125      # playground sand: above the grass dry-grass patches (up to .115)
SOIL_Z = 0.17       # flower bed soil, on top of the paving strip
WALL_H = 0.62       # terrace wall height

HAN = "w1286690613"                                   # Боянско ханче, пл. Сборище 1
GARAGES = ["w171185397", "m1839616522", "w402260045", "w402260046", "w402260047",
           "w171185403", "w402262811", "w263949214"]  # aprons in front of these

# square paving strip between the hanche deck and the street-side parking
SQ_PAVE = (-1769.0, -3449.4, -1747.0, -3444.6)
# hanche deck on its north (square) side
DECK = (-1769.2, -3453.5, -1746.8, -3449.4)
PERGOLA_X = (-1768.0, -1762.6, -1757.2, -1751.8, -1747.6)
PERGOLA_Y = -3449.75
FLOWERBEDS = [(-1767.2, -3446.9, 1.25), (-1749.4, -3446.9, 1.25)]
MONUMENT = (-1758.9, -3413.8)
MON_DISC = 2.8
PLAY = (-1699.0, -3419.2, -1689.0, -3412.2)          # sand pad of the mapped playground point
PLAY_ITEMS = [("swing", -1696.6, -3415.0, 25), ("slide", -1691.7, -3416.4, 165),
              ("climbing_frame", -1694.6, -3418.1, 8), ("spring_rider", -1690.6, -3413.4, 210)]
# clothes lines in the yards, endpoints
CLINES = [((-1766.0, -3570.0), (-1761.0, -3568.2)),
          ((-1664.0, -3551.0), (-1659.0, -3549.2)),
          ((-1644.0, -3489.0), (-1639.0, -3487.2))]
# contour terrace walls on the big south-west grass slope
TERRACE = [((-1759.0, -3588.0), (-1756.0, -3552.0)),
           ((-1744.0, -3552.0), (-1741.0, -3520.0)),
           ((-1734.0, -3516.0), (-1733.0, -3496.0)),
           ((-1770.0, -3502.0), (-1768.0, -3486.0))]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
STONE = "#a29b91"


# ---------------------------------------------------------------- helpers (copied, cell files stand alone)
def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.24, 0.76) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * r.uniform(0.42, 0.55) for k in range(3))
        drop = r.uniform(0.5, 0.72)
        sway = r.uniform(-0.12, 0.12)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _disc(m, cx, cy, rad, dz, step, mat, color):
    """A round pad draped on the terrain."""
    g = Point(cx, cy).buffer(rad, 16)
    m.drape(mat, g, dz, step, color)
    return g


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "det")
    fine = lod == 0
    step = 4 if fine else 16
    bx = D.cells[cell]["bounds"]

    # ---- Боянско ханче: wooden terrace deck, pergola, entrance, fascia sign ----
    x0, y0, x1, y1 = DECK
    m.drape("wood", shapely.box(x0, y0, x1, y1), DECK_Z, step, "#a8946f")
    if fine:
        # plank joints: thin dark strips across the deck
        for x in np.arange(x0 + 1.2, x1, 1.2):
            m.drape("wood", shapely.box(x - 0.015, y0, x + 0.015, y1), DECK_Z + 0.015, 2, "#8d7d64")
    b = D.by_id[HAN]
    # north wall of the hanche (faces the square); ring[4] -> ring[5], normal out = north
    w = Wall(b.ring[4], b.ring[5], b.z0, b.z1)
    zg = b.zg - b.z0
    if fine:
        # entrance: door leaf + frame, 4 cm off the plaster
        u = w.L / 2 - 0.55
        m.block("door", w, u - 0.06, zg - 0.02, 1.72, 2.22, 0.0, 0.06, "#6b5b45")
        m.panel("door", w, u, zg, 1.6, 2.1, 0.06, "#7c6a4f")
        m.panel("glass", w, u + 0.25, zg + 1.15, 1.1, 0.75, 0.07, "#5f6e73")
        # wooden fascia over the door with the restaurant sign
        m.block("wood", w, u - 1.3, zg + 2.42, 3.8, 0.85, 0.02, 0.14, "#8d7d64")
        try:
            from signs import sign_uv
            m.panel("sign", w, u - 1.2, zg + 2.5, 3.6, 0.7, 0.155, uv=None) if False else None
            q = [w.at(u - 1.2, zg + 2.5, 0.155), w.at(u + 2.4, zg + 2.5, 0.155),
                 w.at(u + 2.4, zg + 3.2, 0.155), w.at(u - 1.2, zg + 3.2, 0.155)]
            m.quad("sign", q[0], q[1], q[2], q[3], uv=sign_uv("ресторант"))
        except Exception:
            pass
        # pergola: posts on the deck front, beam, rafters back to the wall, vines on top
        zb = None
        posts = []
        for px in PERGOLA_X:
            gz = ground(px, PERGOLA_Y)
            posts.append((px, gz))
            m.tube("wood", [(px, PERGOLA_Y, gz - 0.05), (px, PERGOLA_Y, gz + 2.45)], 0.07, 6, "#8d7d64")
        bz = max(gz for _, gz in posts) + 2.42
        m.tube("wood", [(PERGOLA_X[0] - 0.2, PERGOLA_Y, bz), (PERGOLA_X[-1] + 0.2, PERGOLA_Y, bz)], 0.09, 4, "#7c6a4f")
        for rx in np.arange(PERGOLA_X[0], PERGOLA_X[-1] + 0.1, 1.4):
            m.tube("wood", [(rx, PERGOLA_Y - 0.1, bz - 0.02), (rx, y0 + 0.3, bz - 0.12)], 0.045, 4, "#8d7d64")
        for _ in range(14):                                   # vine leaves on the rafters
            t = r.random()
            vx = PERGOLA_X[0] + (PERGOLA_X[-1] - PERGOLA_X[0]) * t
            vy = y0 + 0.4 + (PERGOLA_Y - y0 - 0.6) * r.random()
            vz = bz - 0.05 + r.uniform(-0.05, 0.12)
            s = r.uniform(0.5, 0.9)
            a = r.uniform(0, math.pi)
            ca, sa = math.cos(a) * s, math.sin(a) * s
            m.tri("leaf", [(vx - ca, vy - sa, vz), (vx + ca, vy + sa, vz), (vx + sa * 0.6, vy - ca * 0.6, vz + 0.25)],
                  uv=[(0, 0), (1, 0), (0.5, 1)])
            m.tri("leaf", [(vx - ca, vy - sa, vz), (vx + sa * 0.6, vy - ca * 0.6, vz + 0.25), (vx - sa * 0.6, vy + ca * 0.6, vz + 0.2)],
                  uv=[(0, 0), (0.5, 1), (1, 1)])

    # ---- the square: paving strip, kerbed flower beds with shrubs ----
    m.drape("paving_slab", shapely.box(*SQ_PAVE), PAVE_Z, step, "#c6c2b8")
    if fine:
        for _ in range(5):
            cx = r.uniform(SQ_PAVE[0] + 1, SQ_PAVE[2] - 1)
            cy = r.uniform(SQ_PAVE[1] + 0.6, SQ_PAVE[3] - 0.6)
            s = r.uniform(0.5, 1.2)
            m.drape("paving_slab", shapely.box(cx - s, cy - s * 0.6, cx + s, cy + s * 0.6),
                    PAVE_Z + 0.02, 2, r.choice(("#b2aea4", "#d6d2c8")))
    for (fx, fy, fr) in FLOWERBEDS:
        _disc(m, fx, fy, fr, SOIL_Z, step, "soil", "#6d5844")
        if fine:
            ring = [(fx + fr * math.cos(t), fy + fr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
            gz = ground(fx, fy)
            m.tube("stone", [(x, y, gz + 0.16) for x, y in ring], 0.09, 5, STONE)
            for _ in range(3):
                a = r.uniform(0, 2 * math.pi)
                sx, sy = fx + fr * 0.5 * math.cos(a), fy + fr * 0.5 * math.sin(a)
                m.tri("leaf", [(sx - 0.3, sy, gz + 0.2), (sx + 0.3, sy, gz + 0.2), (sx, sy + 0.15, gz + 0.85)],
                      uv=[(0, 0), (1, 0), (0.5, 1)])

    # ---- war memorial: paved disc + stone kerb ----
    _disc(m, MONUMENT[0], MONUMENT[1], MON_DISC, PAVE_Z, step, "paving_slab", "#c9c5bb")
    if fine:
        ring = [(MONUMENT[0] + MON_DISC * math.cos(t), MONUMENT[1] + MON_DISC * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 17)]
        gz = ground(*MONUMENT)
        m.tube("stone", [(x, y, gz + 0.15) for x, y in ring], 0.1, 5, STONE)

    # ---- playground: sand pad ----
    m.drape("sand", shapely.box(*PLAY), SAND_Z, 2 if fine else 4, None)

    # ---- garage / shed aprons: concrete in front of every open side ----
    blds = [q for q in D.buildings if q.cell == cell]
    others = shapely.union_all([q.poly() for q in blds if q.id not in GARAGES])
    for gid in GARAGES:
        gb = D.by_id.get(gid)
        if gb is None:
            continue
        ring = list(gb.ring)
        for i in range(len(ring)):
            p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
            d = q - p
            L = float(np.hypot(*d))
            if L < 1.5:
                continue
            dhat = d / L
            n = np.array([dhat[1], -dhat[0]])                  # outward for a ccw ring
            mid = (p + q) / 2 + n * 1.8
            if not (bx[0] + 1.5 < mid[0] < bx[2] - 1.5 and bx[1] + 1.5 < mid[1] < bx[3] - 1.5):
                continue
            if others.contains(Point(mid)) or R.in_lane(mid[0], mid[1], 0.4):
                continue
            a = p - dhat * 0.25
            cq = q + dhat * 0.25
            g = shapely.Polygon([a, cq, cq + n * 2.8, a + n * 2.8])
            m.drape("concrete", g, PAVE_Z, step, "#a9a59d")
            if fine:
                for _ in range(2):
                    t = r.random()
                    cx, cy = (a + (cq - a) * t)[:2] + n * r.uniform(0.6, 2.2)
                    s = r.uniform(0.3, 0.7)
                    m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                            PAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))

    # ---- clothes lines, terrace walls ----
    if fine:
        for p0, p1 in CLINES:
            _clothesline(m, p0, p1, r)
    for (p0, p1) in TERRACE:
        line = LineString([p0, p1])
        n = max(3, int(line.length / (4 if fine else 8)))
        pts = [line.interpolate(t / n).coords[0] for t in range(n + 1)]
        h = WALL_H
        prof = [(-0.14, 0.0), (-0.14, h), (0.14, h), (0.14, 0.0)]
        m.sweep("stone", prof, pts, z=lambda xs, ys: ground(xs, ys), caps=True, color=STONE)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    # tables on the hanche deck
    for (x, y, rot) in ((-1765.0, -3451.6, 12), (-1758.0, -3451.3, -8), (-1751.0, -3451.6, 25)):
        yield "furniture/picnic_table", x, y, ground(x, y) + DECK_Z, rot, 1.0
    # benches: one on the square strip, one by the memorial
    yield "furniture/bench", -1752.0, -3447.6, ground(-1752.0, -3447.6) + PAVE_Z, 102, 1.0
    yield "furniture/bench_iron", -1757.2, -3410.7, ground(-1757.2, -3410.7), -119, 1.0
    # playground equipment on the sand
    for (nm, x, y, rot) in PLAY_ITEMS:
        yield "furniture/" + nm, x, y, ground(x, y) + SAND_Z, rot + r.uniform(-5, 5), 0.95
    # shrubs in the two flower beds
    for (fx, fy, fr) in FLOWERBEDS:
        for a in (0.4, 2.4, 4.4):
            sx, sy = fx + fr * 0.55 * math.cos(a), fy + fr * 0.55 * math.sin(a)
            yield "trees/shrub", sx, sy, ground(sx, sy) + 0.05, r.uniform(0, 360), 0.5 + 0.12 * r.random()