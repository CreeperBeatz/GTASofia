"""Hyatt Regency Sofia (пл. Васил Левски 1) - the 8-storey modernist hotel block.

A 1979-era reinforced-concrete hotel on the slope below NDK: 28.9 m to the
eaves, 8 floors. Long straight bars (68 m to the SE service lane, 50 m to the
N) with a strongly curved glass corner that wraps the NW toward Vasil Levski
square. Facade: horizontal ribbon windows between pale concrete spandrels, a
full glass curtain wall on the curved corner, darker clinker at the ground
floor, a recessed glazed entrance under a thin canopy on the square side with
white "HYATT REGENCY" letters above it, the bar "The Scene" glazing on the top
floor, flat roof with a low parapet.

Params: wall_color, accent (sign letters), roof_color."""
import math
from ks import Wall, Opening, ground, rng
from parts.roofs import flat_roof
from arch.utility import _Shim

CONC = "#b3afa5"           # pale concrete frame / spandrels
CONC_D = "#98948a"
GLASS = "#4d5e6a"          # blue-grey reflective glass
GLASS_D = "#39454e"
MULL = "#7e7a70"
CLINK = "#6e6156"          # dusty clinker ground floor
CANOPY = "#4b4a47"
ROOF = "#87847c"
WHITE = "#f2efe6"
ARC = (17, 18, 19, 20, 21, 22)      # curved glass corner toward the square
GH = 4.2                              # ground-storey height
# --------------------------------------------------------------- sign letters
GL = {
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Y": [[(0, 7), (1.1, 7), (2.5, 4.4), (3.9, 7), (5, 7), (3, 3.4), (3, 0), (2, 0), (2, 3.4)]],
    "A": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 2.6, 4, 3.6)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "R": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4),
          [(1, 3), (1, 2.4), (4, 0), (5, 0)]],
    "E": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "G": [(1, 6, 4, 7), (0, 1, 1, 6), (1, 0, 4, 1), (4, 0, 5, 1), (4, 0, 5, 3.2),
          (2.8, 2.4, 5, 3.2)],
    "C": [(1, 6, 4, 7), (0, 1, 1, 6), (1, 0, 4, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.4), (1, 7), (4, 1.8), (4, 0)]],
    "I": [(2, 0, 3, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "S": [(0, 6, 5, 7), (0, 3, 1, 7), (0, 3, 5, 4), (4, 0, 5, 4), (0, 0, 5, 1)],
}
ADV = 6.0
NAME = "HYATT REGENCY"


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.06):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                elif len(q) == 4:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                           w.at(*q[2], n), w.at(*q[3], n), color)
                else:                                   # fan-triangulate polygon strokes
                    for t in range(1, len(q) - 1):
                        m.tri("plastic", [w.at(*q[0], n), w.at(*q[t], n), w.at(*q[t + 1], n)],
                              None, color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    H = z1 - z0
    cc = P.get("wall_color") or CONC
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or WHITE
    levels = int(P.get("levels") or b.levels or 8)
    up = (z1 - zg - GH) / (levels - 1)
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=cc, top_mat="flat", top_color=rc)
        return

    party = {e["i"]: e["party"] > .5 for e in (b.edges or [])}
    ent_edge = 21                                    # entrance on the curved square side
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        if w.L < 1.2 or party.get(i):
            m.wall("flat" if lod else "plaster", w, color=cc)
            if w.L >= 1.2:
                m.block("clinker", w, 0, 0, w.L, zg - z0 + GH, 0, .05, CLINK)
            continue
        arc = i in ARC
        ops, mull, gzops = [], [], []
        gz0 = zg - z0 + .35                           # ground-floor glazing sill
        if arc:
            nn = max(2, round(w.L / 1.3))             # full-height curtain wall
            bay = w.L / nn
            for k in range(nn):
                cu = (k + .5) * bay
                if i == ent_edge and abs(cu - w.L / 2) < 3.4:
                    continue
                ops.append(Opening(cu - (bay - .12) / 2, gz0, bay - .12, (z1 - zg) - .85, .16))
                gzops.append((cu - (bay - .12) / 2, cu + (bay - .12) / 2))
            if i == ent_edge:                         # the entrance portal
                ops.append(Opening(w.L / 2 - 2.0, zg - z0, 4.0, 3.3, .16))
        else:
            n = max(2, round(w.L / 2.6))
            bay = w.L / n
            for k in range(n):
                cu = (k + .5) * bay
                if i == ent_edge and abs(cu - w.L / 2) < 3.4:
                    continue
                ops.append(Opening(cu - (bay - .8) / 2, gz0, bay - .8, 2.9, .16))
                gzops.append((cu - (bay - .8) / 2, cu + (bay - .8) / 2))
            if i == ent_edge:
                ops.append(Opening(w.L / 2 - 2.0, zg - z0, 4.0, 3.3, .16))
            # upper floors: ribbon windows (taller glazing on the top floor = the bar)
            for f in range(1, levels):
                base = zg - z0 + GH + (f - 1) * up
                hh = 2.2 if f == levels - 1 else 1.9
                nn = max(2, round(w.L / 3.0))
                bay = w.L / nn
                for k in range(nn):
                    cu = (k + .5) * bay
                    ops.append(Opening(cu - (bay - .55) / 2, base + .8, bay - .55, hh, .16))
                    if lod == 0:
                        mull.append(cu + (bay - .55) / 2 + .28)
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else [], cc)

        if lod == 0:
            for o in ops:
                if o.v < zg - z0 + 1.5 and o.w > 3.5:     # entrance portal glass
                    m.panel("glass", w, o.u, o.v, o.w, o.h, -.10, GLASS_D)
                    continue
                if arc:
                    m.panel("glass", w, o.u, o.v, o.w, o.h, -.10, GLASS_D)
                else:                                     # uniform glazing, no env mottle
                    m.panel("plastic", w, o.u, o.v, o.w, o.h, -.10, GLASS)
            for u in mull:                             # vertical mullions between the ribbons
                m.panel("metal", w, u, zg - z0 + GH, .14, (z1 - zg) - GH - .5, .04, MULL)
            # spandrel bands at each floor line
            for f in range(1, levels + 1):
                v = zg - z0 + GH + (f - 1) * up if f < levels else H - .5
                m.block("concrete_panel", w, 0, v - .26 if f < levels else H - .5,
                        w.L, .30 if f < levels else .5, 0, .07, CONC_D)
            if arc:
                for k in range(round(w.L / 1.3) + 1):    # curtain-wall verticals
                    m.panel("metal", w, min(k * 1.3, w.L - .1), zg - z0, .10, (z1 - zg) - .5, .05, MULL)
                for f in range(1, levels):               # floor transoms
                    m.panel("metal", w, 0, zg - z0 + GH + (f - 1) * up - .06, w.L, .12,
                            .05, MULL)
        elif lod == 1:
            for f in range(levels - 1):
                base = zg - z0 + GH + f * up
                m.panel("glass", w, .3, base + .8, w.L - .6, 1.9, .02, GLASS)

        # clinker base: piers between the ground-floor glazing + lintel above it
        gzops = sorted(gzops)
        if i == ent_edge:
            gzops.append((w.L / 2 - 2.0, w.L / 2 + 2.0))
            gzops.sort()
        prev = 0.0
        for (a0, a1) in gzops:
            if a0 - prev > .25:
                m.block("clinker", w, prev, 0, a0 - prev, zg - z0 + GH, 0, .06, CLINK)
            prev = max(prev, a1)
        if w.L - prev > .25:
            m.block("clinker", w, prev, 0, w.L - prev, zg - z0 + GH, 0, .06, CLINK)
        if arc:
            m.block("clinker", w, 0, 0, w.L, gz0, 0, .06, CLINK)     # plinth under the glass
        else:
            m.block("clinker", w, 0, gz0 + 2.9, w.L, GH - gz0 - 2.9, 0, .06, CLINK)
        if i == ent_edge and lod <= 1:
            m.block("metal_dark", w, w.L / 2 - 3.2, zg - z0 + 3.55, 6.4, .22, 0, 2.2, CANOPY)
            m.block("concrete_panel", w, w.L / 2 - 3.3, zg - z0 + 4.35, 6.6, .9, 0, .12, "#2e2d2b")
            if lod == 0:
                sign_text(m, w, w.L / 2 - sign_width(NAME, .6) / 2, zg - z0 + 4.5, .6, NAME,
                          ac, n=.14)
            else:
                m.panel("sign", w, w.L / 2 - 3.0, zg - z0 + 4.45, 6.0, .7, .14, WHITE)

    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.55, color=rc, details=False)
    if lod < 2:
        _roof_kit(m, ring, z1, r)
    return m


def _roof_kit(m, ring, z1, r):
    """Tidy rooftop equipment: one stair/lift house and aligned rows of AC
    units and vent shafts on a 6 m grid, kept 3 m inside the outline."""
    from shapely.geometry import Point, Polygon as SPoly
    poly = SPoly(ring)
    x0, y0, x1, y1 = poly.bounds
    kit = []
    gx = x0 + 5.0
    while gx <= x1 - 5.0:
        gy = y0 + 5.0
        while gy <= y1 - 5.0:
            p = Point(gx, gy)
            if poly.contains(p) and poly.boundary.distance(p) > 3.0:
                kit.append((gx, gy))
            gy += 6.0
        gx += 6.0
    if not kit:
        return
    cx = sum(p[0] for p in kit) / len(kit)
    cy = sum(p[1] for p in kit) / len(kit)
    kit.sort(key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    hx, hy = kit[0]                                        # stair / lift house
    m.prism("concrete_panel", [(hx - 2.2, hy - 1.6), (hx + 2.2, hy - 1.6),
                               (hx + 2.2, hy + 1.6), (hx - 2.2, hy + 1.6)],
            z1, z1 + 2.6, [], color="#9d998f")
    m.panel("metal_dark", Wall((hx - 2.2, hy - 1.6), (hx + 2.2, hy - 1.6), z1, z1 + 2.6),
            1.6, 0, 1.0, 2.1, .03, "#3c3b38")
    for (ax, ay) in kit[1:7]:                              # AC units, aligned rows
        m.prism("metal", [(ax - .7, ay - .5), (ax + .7, ay - .5), (ax + .7, ay + .5), (ax - .7, ay + .5)],
                z1 + .18, z1 + .95, [], color="#8d8a82")
        m.prism("metal", [(ax - .8, ay - .6), (ax + .8, ay - .6), (ax + .8, ay + .6), (ax - .8, ay + .6)],
                z1, z1 + .18, [], color="#77746c")
    for (ax, ay) in kit[7:12]:                             # vent shafts
        m.revolve("metal", [(.38, 0), (.38, .8), (.30, .95)], (ax, ay, z1), sides=8, color="#8d8a82")
    return m