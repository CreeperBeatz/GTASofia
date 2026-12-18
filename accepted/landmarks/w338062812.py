"""Държавна агенция "Архиви" (Archives State Agency), Московска 5, център на София.

From the street photo (cityphotos/w338062812_1.jpg): a 1970s government office
block, 9 levels, clad in sun-faded beige stone. The south front (Московска) is a
two-storey glass podium; above it six rows of punched windows with white frames,
separated by flat piers of which a random third are clad in glossy golden-brown
marble panels. Slim projecting sills under each window, split AC units hanging on
the spandrels, a blank stone band and parapet at the top, and the recognisable
steel pergola frame (~2.4 m) around the whole roof edge. The short south-east
edge (3) has a solid plinth with one shop window row instead of the glass podium.

Modelled parts (metres above the first floor zg):
  - podium 0..7.4: glass curtain wall, alu mullions every ~1.5, dark fascia at
    the top; entrance (glass doors, canopy, steps) on edge 2 with the agency name
    in white block letters on the fascia; edge 3 instead gets stone + one window
    row at 3.5..5.8;
  - window rows: 6 rows, floor height 4.0, windows 1.7 x 2.3, sill 1.0,
    golden marble pier panels at random bays, AC units on the spandrels;
  - blank band + parapet up to the eaves (32.4 above zg);
  - roof pergola: posts + two beam lines + cross rafters along edges 0..3.

Params: wall_color, roof_color, sign.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window
from parts.clutter import ac_unit
from parts.roofs import flat_roof

# ---- colours (muted, sun-faded)
STONE = "#cfc4a4"          # facade cladding
GOLD = ("#b6905a", "#a8854e", "#c19b63")   # glossy marble pier panels, random
BAND = "#b8ad92"           # weathered sill / band edges
POD_GLASS = "#8a99a4"      # podium glass, pale uniform sky reflection
FRAME = "#a7abae"          # light aluminium mullions
DARK = "#3a4148"           # fascia / recess
PERG = "#6e7276"           # steel pergola, dark weathered
ROOF = "#8f8b84"
PARTY = "#a89f8d"          # party wall, duller stone
LETTER = "#ece9df"

POD_H = 7.4                # podium height above zg
ROWS = 6                   # window rows above the podium
ROW_H = 4.0
WW, WH = 1.7, 2.3          # window size (two sashes)
SILL = 1.0
BAY = 2.4                  # window bay spacing on this office facade
PLINTH_ROW = 3.5           # edge 3: shop window row above the plinth
ENT_I = 2                  # entrance / name on the main front (Московска)
SIGN_TEXT = "ДЪРЖАВНА АГЕНЦИЯ АРХИВИ"

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (2.2, 0), (4, 7), (2.8, 7)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), [(0, 0), (1.2, 0), (1.2, 6), (.2, 6)], [(3.8, 0), (5, 0), (4.8, 6), (3.8, 6)]],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (0, 4, 1, 6), (1, 3, 4, 4),
          [(0, 0), (1.1, 0), (2.1, 3), (1, 3)]],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Ъ": [(0, 5.0, 0.6, 6.4), (0, 4.4, 1.4, 5.0), (1.9, 0, 2.7, 7), (4.1, 0, 4.9, 7), (2.7, 6.3, 4.1, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Е": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.2, 4), (0, 0, 5, 1)],
    "Ж": [(0, 0, 1, 7), (4, 0, 5, 7), (2, 0, 3, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "Г": [(0, 0, 1, 7), (0, 6, 5, 7)],
    "Ц": [(0, 0, 1, 7), (0, 0, 5, 1), (4, 0, 5, 6.5), (3.9, -0.9, 4.9, 0.5)],
    "Х": [[(0, 0), (1.2, 0), (5, 7), (3.8, 7)], [(3.8, 0), (5, 0), (1.2, 7), (0, 7)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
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
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


def _out_normal(ring, edges, i):
    """Outward unit normal of outline edge i (ring counter-clockwise)."""
    n = np.asarray(edges[i]["normal"], float)
    return n / (np.linalg.norm(n) or 1)


def _vn(ring, i):
    """Outward vertex normal: mean of the two adjacent edge normals."""
    k = len(ring)
    n1 = np.array([ring[i][0] - ring[i - 1][0], ring[i][1] - ring[i - 1][1]], float)
    n2 = np.array([ring[(i + 1) % k][0] - ring[i][0], ring[(i + 1) % k][1] - ring[i][1]], float)
    r1 = np.array([n1[1], -n1[0]]) / (np.linalg.norm(n1) or 1)
    r2 = np.array([n2[1], -n2[0]]) / (np.linalg.norm(n2) or 1)
    n = r1 + r2
    nn = np.linalg.norm(n)
    return n / nn if nn > 1e-9 else r1


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b.ring]
    color = P.get("wall_color") or STONE
    sign = P.get("sign") or SIGN_TEXT
    open_edges = [i for i, e in enumerate(b.edges) if e["party"] <= .5]

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=color)
        return

    pod_v = zg + POD_H - z0                      # podium top, wall frame
    ent_w = Wall(ring[ENT_I], ring[(ENT_I + 1) % len(ring)], z0, z1)
    ent_L = ent_w.L
    ent_u = ent_L / 2
    em = [(ring[ENT_I][k] + ring[(ENT_I + 1) % len(ring)][k]) / 2 for k in (0, 1)]
    gmid = ground(*em)
    ent_v = max(gmid - z0, zg - z0 - .35)        # door sill near zg, at the ground where it drops

    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        e = b.edges[i]
        w = Wall(p, q, z0, z1)
        L = w.L
        if L < 1.2:
            m.wall("plaster", w, color=color)
            continue
        if e["party"] > .5:                      # neighbour wall: dull plaster, no openings
            m.wall("plaster", w, color=PARTY)
            continue
        gm = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        gv = max(gm - z0, 0.0)
        n = max(2, round(L / BAY))
        pier = L / n - WW                        # flat stone pier between two windows

        if lod == 1:
            m.wall("plaster", w, color=color)
            if i == 3:                           # plinth + one shop row, no glass podium
                for k in range(n):
                    u = (k + .5) * L / n
                    m.panel("glass", w, u - WW / 2, zg - z0 + PLINTH_ROW, WW, WH, .02, "#5d6c78")
            else:
                m.panel("glass_shop", w, .3, gv, L - .6, (zg - z0 + POD_H - .2) - gv, .03, POD_GLASS)
            for k in range(ROWS):                # one glass strip per row
                m.panel("glass", w, .5, pod_v + k * ROW_H + SILL, L - 1.0, WH, .02, "#5d6c78")
            continue

        # ---- upper part: stone wall with punched windows (v measured from podium top)
        wu = w.sub(0, L, z0 + pod_v, z1)
        ops, wins = [], []
        for k in range(n):
            u = (k + .5) * L / n
            u0 = u - WW / 2
            if u0 < .35 or u0 + WW > L - .35:
                continue
            for f in range(ROWS):
                v = f * ROW_H + SILL
                if v + WH > wu.H - .8:
                    continue
                ops.append(Opening(u0, v, WW, WH, .16))
                wins.append((u0, v, f))
        m.wall("plaster", wu, ops, color=color)
        # golden marble panels on a random third of the pier x floor cells
        for k in range(1, n):
            u = k * L / n
            if pier <= .45:
                continue
            for f in range(ROWS):
                if r.random() < .38:
                    m.block("stone", wu, u - pier / 2 + .04, f * ROW_H + SILL - .05,
                            pier - .08, WH + .10, 0, .04, GOLD[r.randrange(len(GOLD))])
        # blank band under the parapet
        top_v = (ROWS - 1) * ROW_H + SILL + WH
        m.block("plaster", wu, 0, top_v + .25, L, wu.H - top_v - .25, 0, .04, STONE)
        for u0, v, f in wins:
            window(m, wu, u0, v, WW, WH, 0, "dark" if r.random() < .13 else "white", r,
                   sill=True, blind=r.random() < .3 and r.uniform(.15, .5))
            if r.random() < .35:
                ac_unit(m, wu, u0 + WW / 2 - .35 + r.uniform(-.45, .45), v - .80, r)

        # ---- podium zone
        wp = w.sub(0, L, z0, z0 + pod_v)
        vp0 = zg - z0
        if i == 3:                               # short south-east edge: solid plinth + shop row
            gops = []
            for k in range(n):
                u = (k + .5) * L / n
                gops.append(Opening(u - WW / 2, vp0 + PLINTH_ROW, WW, WH, .16))
            m.wall("plaster", wp, gops, color=color)
            for k in range(1, n):
                u = k * L / n
                if r.random() < .38 and pier > .45:
                    m.block("stone", wp, u - pier / 2 + .04, vp0 + PLINTH_ROW - .05,
                            pier - .08, WH + .10, 0, .04, GOLD[r.randrange(len(GOLD))])
            for k in range(n):
                u = (k + .5) * L / n
                window(m, wp, u - WW / 2, vp0 + PLINTH_ROW, WW, WH, 0, "white", r, sill=True)
        else:
            if i == ENT_I:
                m.wall("glass_shop", wp,
                       [Opening(ent_u - 1.7, ent_v, 3.4, (pod_v - .45) - ent_v, 1.0)],
                       color=POD_GLASS)
            else:
                m.wall("glass_shop", wp, [], color=POD_GLASS)
            nm = max(2, round(L / 1.6))
            for k in range(nm + 1):
                u = k * L / nm
                if i == ENT_I and abs(u - ent_u) < 1.9:
                    continue
                m.block("metal", wp, min(max(u - .03, 0), L - .06), vp0, .06,
                        pod_v - vp0 - .4, 0, .07, FRAME)
            m.block("plastic", wp, 0, vp0 + 3.3, L, .38, 0, .09, "#d9d6cb")  # head band, two storeys
            m.block("metal", wp, 0, pod_v - .45, L, .45, 0, .14, DARK)      # fascia band
            m.block("metal", wp, 0, pod_v - .62, L, .17, 0, .10, FRAME)

        if i == ENT_I:
            _entrance(m, wp, ent_u, ent_v, gmid - z0, pod_v, sign, L, r)

    # ---- roof
    flat_roof(m, b, z1, lod, r, parapet=.5, color=P.get("roof_color") or ROOF, details=True)
    if lod == 0:
        _roof_clutter(m, ring, z1, r)
        _pergola(m, ring, b.edges, z1, open_edges)
    else:
        for i in open_edges:                       # lod 1: outer beam ring only
            a = np.asarray(ring[i], float) + _vn(ring, i) * 1.1
            bb = np.asarray(ring[(i + 1) % len(ring)], float) + _vn(ring, (i + 1) % len(ring)) * 1.1
            m.tube("metal_dark", [(*a, z1 + 2.45), (*bb, z1 + 2.45)], .10, 5, PERG)


def _entrance(m, w, u, v, gv, pod_v, sign, L, r):
    """Glass door pair in a 1 m recess, steel frame, canopy, steps, name letters
    on the fascia band. v = door sill, gv = local ground, both in wall frame."""
    dh = 2.75
    m.panel("flat", w, u - 1.7, v, 3.4, (pod_v - .45) - v, -0.98, DARK)
    # glass above the door leaves, up to the fascia: the whole opening glazed
    m.panel("glass_shop", w, u - 1.66, v + dh + .02, 3.32, (pod_v - .47) - (v + dh + .02), -.55, POD_GLASS)
    m.block("metal", w, u - 1.7, v - .02, 3.4, .07, -.6, .0, "#565b60")     # threshold
    m.block("metal_dark", w, u - 1.75, v, .1, dh + .15, -.1, .08, "#565b60")
    m.block("metal_dark", w, u + 1.65, v, .1, dh + .15, -.1, .08, "#565b60")
    m.block("metal_dark", w, u - 1.75, v + dh + .03, 3.5, .12, -.1, .08, "#565b60")
    for s in (-1, 1):
        u0 = u + s * .8 - .72
        m.panel("glass", w, u0, v + .04, 1.44, dh - .08, -.5, "#4d5a64")
        m.block("metal", w, u0 - .03, v, .06, dh, -.55, -.45, "#70767b")
        m.block("metal", w, u0 + 1.41, v, .06, dh, -.55, -.45, "#70767b")
        m.block("metal_dark", w, u0 + s * .5 - .02, v + .85, .04, .6, -.44, -.38, "#c8cbcd")
    # glass sides of the recess
    for s in (-1, 1):
        a, bb = w.at(u + s * 1.7, v, 0), w.at(u + s * 1.7, v + dh + .15, 0)
        c, d = w.at(u + s * 1.7, v + dh + .15, -1.0), w.at(u + s * 1.7, v, -1.0)
        m.quad("glass_shop", a, bb, c, d, POD_GLASS)
    # slim steel canopy on two rods from the wall
    m.block("metal_dark", w, u - 2.15, v + dh + .62, 4.3, .10, 0, 1.25, "#4b5056")
    for s in (-1, 1):
        m.tube("metal_dark", [w.at(u + s * 1.85, v + dh + .60, 1.18), w.at(u + s * 1.85, v + dh - .45, .05)], .035, 5, "#4b5056")
    # steps down where the ground drops below the sill
    d = v - gv
    if d > .12:
        nst = max(1, min(3, round(d / .17)))
        riser = d / nst
        for k in range(nst):
            m.block("concrete", w, u - 2.0, v - (k + 1) * riser, 4.0, riser, 0, (k + 1) * .34, "#aaa69d")
    # name letters on the fascia band over the doors
    h = .34
    tw = text_width(sign, h)
    if tw < L - 1.5:
        vb = pod_v - .40
        block_text(m, w, u - tw / 2, vb, sign, h, LETTER, .16, depth=.05)


def _roof_clutter(m, ring, z1, r):
    """Roof plant: AC boxes with vent stacks, deterministic positions inside ring."""
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def inside(x, y):
        ins = False
        for i in range(len(ring)):
            ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                ins = not ins
        return ins

    for _ in range(6):
        x = y = None
        for _ in range(24):
            px = x0 + 2.5 + r.random() * (x1 - x0 - 5.0)
            py = y0 + 2.5 + r.random() * (y1 - y0 - 5.0)
            if inside(px, py):
                x, y = px, py
                break
        if x is None:
            continue
        s = .7 + r.random() * .8
        q = [(x - s, y - s * .7), (x + s, y - s * .7), (x + s, y + s * .7), (x - s, y + s * .7)]
        m.prism("metal", q, z1 + .02, z1 + .5 + s * .5, [], top=True, color="#9aa0a2")
        if r.random() < .6:
            m.tube("metal_dark", [(x + s * .6, y, z1 + .4 + s * .5), (x + s * .6, y, z1 + 1.2)], .06, 5, "#6d7276")


def _pergola(m, ring, edges, z1, open_edges):
    """Steel frame along the roof edge: posts, two beam lines, cross rafters."""
    IN1, IN2, HT = 1.1, 3.6, 2.45
    for i in open_edges:
        p = np.asarray(ring[i], float)
        q = np.asarray(ring[(i + 1) % len(ring)], float)
        nrm = _out_normal(ring, edges, i)
        a0, b0 = p + nrm * IN1, q + nrm * IN1
        a1, b1 = p + nrm * IN2, q + nrm * IN2
        nra = max(2, round(np.linalg.norm(b0 - a0) / 1.7))
        for k in range(nra + 1):
            t = k / nra
            pa, pb = a0 + (b0 - a0) * t, a1 + (b1 - a1) * t
            if k % 2 == 0:                                    # posts every other rafter bay
                m.tube("metal_dark", [(pa[0], pa[1], z1), (pa[0], pa[1], z1 + HT)], .11, 6, PERG)
            m.tube("metal_dark", [(pa[0], pa[1], z1 + HT - .06), (pb[0], pb[1], z1 + HT - .06)], .085, 6, PERG)
        m.tube("metal", [(*a0, z1 + HT), (*b0, z1 + HT)], .13, 6, PERG)
        m.tube("metal", [(*a1, z1 + HT - .02), (*b1, z1 + HT - .02)], .10, 6, PERG)