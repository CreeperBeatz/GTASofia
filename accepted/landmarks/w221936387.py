"""Кока-Кола ХБК България, Рачо Петков Казанджията 8 (w221936387, c42_-24, Sofia Park).

The Coca-Cola HBC Bulgaria headquarters: a corporate office slab, 62 x 29 m,
6 storeys, 21.9 m to the eaves, rotated ~3 deg to the streets - the long south
front to "София парк", the long north front to the service road, the east end
to Рачо Петков Казанджията (the address).

Look: modern corporate curtain wall - dark blue-grey vision glass with WHITE
aluminium spandrel bands over every slab (the white horizontals are what makes
it read as a Coca-Cola plant office, not a grey box), dark mullions on a 1.5 m
module, white corner piers on the long fronts; a glazed entrance vestibule in
the middle of the south front under a full-width red fascia band; the red/white
COCA-COLA HBC sign on the south parapet (the band stays letter-free: the
projecting vestibule head would clip letters seen from above). A grey service
door with louvre vents on the north (service) front. Flat roof, 0.9 m
light-grey parapet, roof plant.

Params: wall_color (vision glass), accent (sign red), roof_color (deck)."""
import math
import numpy as np
from ks import Wall, Opening, ground, rng

GLASS = "#5f7280"        # dark blue-grey vision glass
SPAND = "#dfe2e4"        # white spandrel band over the slabs
FRAME = "#43484e"        # dark aluminium mullions
PIER = "#e6e8e9"         # white corner piers / fascia
BASE = "#8f8b83"         # concrete base wall below ground floor
PARAP = "#ccd0d2"        # parapet face
DECK = "#6b6862"
RED = "#c8102e"          # Coca-Cola red, signs only
WHITE = "#f2f2f0"
VEST = "#3e4e57"         # vestibule glass

BAY = 1.5                # curtain-wall module
ENT_EDGE = 1             # south front, to "София парк"
ENT_W = 5.0              # vestibule width
PAR_H = 0.9              # parapet height

# ---------------------------------------------------------------- block letters
GL = {
    "C": [(0, .6, 1, 6.4), (1, 6, 5, 7), (1, 0, 5, 1)],
    "O": [(0, .4, 1, 6.4), (4, .4, 5, 6.4), (1, 6, 4, 7), (1, 0, 4, 1)],
    "A": [[(0, 0), (1.2, 0), (2.6, 7), (1.4, 7)], [(3.8, 0), (5, 0), (3.6, 7), (2.4, 7)],
          (1.4, 2.4, 3.6, 3.4)],
    "-": [(1, 3.2, 4, 4.2)],
    "L": [(0, 0, 1, 7), (1, 0, 5, 1)],
    "B": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.2, 4.6, 4.2), (1, 0, 4.6, 1),
          (4, 4.2, 5, 6.4), (4, .6, 5, 2.8)],
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
}
ADV = 6.0
SIGN_TXT = "COCA-COLA HBC"


def _shade(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def text_w(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def text(m, w, u, v, h, s, color, n=.08):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n),
                                   w.at(x0, y0, n), w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    if (sum(st[i][0] * st[(i + 1) % len(st)][1] - st[(i + 1) % len(st)][0] * st[i][1]
                            for i in range(len(st))) < 0):
                        st = st[::-1]                          # ccw in (u, v): front face outwards
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


# ---------------------------------------------------------------- entrance
def vestibule(m, w, uc, vg, hh, frame):
    P = 1.4                                   # projection of the glazed box
    m.panel("glass", w, uc - ENT_W / 2, vg, ENT_W, hh, P, VEST)
    for s in (-1, 1):                          # glass sides, both windings
        a, b = w.at(uc + s * ENT_W / 2, vg, 0), w.at(uc + s * ENT_W / 2, vg + hh, 0)
        c, d = w.at(uc + s * ENT_W / 2, vg + hh, P), w.at(uc + s * ENT_W / 2, vg, P)
        m.quad("glass", a, b, c, d, color=VEST)
        m.quad("glass", d, c, b, a, color=VEST)
    m.block("flat", w, uc - ENT_W / 2 - .1, vg + hh, ENT_W + .2, .14, 0, P + .15, "#b5b1a8")   # head slab
    for s in (-1, 1):                          # steel posts at the front corners
        m.block("metal_dark", w, uc + s * (ENT_W / 2 - .07) - .06, vg, .12, hh, P - .12, P, frame)
    for u0 in (uc - 1.05, uc + .05):           # two glass door leaves
        m.panel("glass", w, u0, vg + .03, 1.0, 2.3, P + .03, "#333f47")
        m.block("metal_dark", w, u0 - .03, vg, .06, 2.45, P, P + .09, frame)
    m.block("metal_dark", w, uc - 1.11, vg + 2.33, 2.22, .08, P, P + .09, frame)
    # no extra canopy: the vestibule head slab + the red fascia band are the entrance header
    # landing and steps down to the pavement
    gz = ground(w.at(uc, 0, P)[0], w.at(uc, 0, P)[1])
    drop = (w.z0 + vg) - gz
    m.block("concrete", w, uc - ENT_W / 2 - .5, vg - .12, ENT_W + 1.0, .12, 0, P + .5, "#aaa69d")
    if drop > .3:
        nst = max(2, min(6, round(drop / .16)))
        for k in range(nst):
            m.block("concrete", w, uc - ENT_W / 2 - .5, vg - .12 - .16 * (k + 1), ENT_W + 1.0, .16,
                    P + .5 + k * .34, P + .5 + (k + 1) * .34, "#aaa69d")


# ---------------------------------------------------------------- one curtain wall
def curtain(m, w, i, C, lod):
    L, vg, vh = w.L, C["zg"] - w.z0, C["z1"] - w.z0
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else "concrete_panel", w, color=BASE)
        return
    ops = []
    if C["ent"] == i and lod < 2:
        ops.append(Opening(C["ent_u"] - ENT_W / 2, vg, ENT_W, C["gh"] - .7, 1.0))
    m.wall("glass_curtain" if lod < 2 else "flat", w, ops, color=C["glass"])
    if lod == 2:
        return
    if lod == 1:
        for f in range(1, C["levels"]):
            m.panel("glass_curtain", w, .1, vg + f * C["uh"] - .5, L - .2, 1.0, .03, SPAND)
        m.panel("flat", w, 0, vg + C["gh"] - .7, L, .7, .05, RED if C["ent"] == i else PIER)
        m.panel("flat", w, 0, vh - .45, L, .45, .05, PIER)
        m.panel("concrete", w, 0, 0, L, vg, .03, BASE)
        if C["ent"] == i:
            m.panel("glass", w, C["ent_u"] - 2.2, vg, 4.4, C["gh"] - .8, .04, _shade(VEST, .8))
            m.block("flat", w, C["ent_u"] - ENT_W / 2 - .9, vg + C["gh"] - .55, ENT_W + 1.8, .18, 0, 2.3, PARAP)
        return
    # ---- lod 0
    ez = C["ent"] == i                         # entrance zone: no mullions across the opening
    n = max(1, round(L / BAY)); s = L / n
    for k in range(n + 1):                     # mullion grid
        u = k * s
        if ez and abs(u - C["ent_u"]) < ENT_W / 2 + .15:
            continue
        m.block("metal_dark", w, min(max(u - .05, 0), L - .10), vg, .10, vh - vg - .45, 0, .10, FRAME)
    for f in range(1, C["levels"]):            # white spandrel band over every slab
        v0 = vg + f * C["uh"] - .5
        if ez and f == 1 and v0 < vg + C["gh"] - .7:      # band stops at the entrance opening
            m.panel("glass_curtain", w, .12, v0, C["ent_u"] - ENT_W / 2 - .22, .9, .03, SPAND)
            m.panel("glass_curtain", w, C["ent_u"] + ENT_W / 2 + .1, v0,
                    L - .12 - (C["ent_u"] + ENT_W / 2 + .1), .9, .03, SPAND)
        else:
            m.panel("glass_curtain", w, .12, v0, L - .24, .9, .03, SPAND if f % 2 else _shade(SPAND, .96))
    if ez:                                     # lobby glass, only slightly darker than the vision glass
        m.panel("glass_curtain", w, .12, vg + .05, C["ent_u"] - ENT_W / 2 - .22, C["gh"] - .75, .03, _shade(C["glass"], .8))
        m.panel("glass_curtain", w, C["ent_u"] + ENT_W / 2 + .1, vg + .05,
                L - .12 - (C["ent_u"] + ENT_W / 2 + .1), C["gh"] - .75, .03, _shade(C["glass"], .8))
    else:
        m.panel("glass_curtain", w, .12, vg + .05, L - .24, C["gh"] - .75, .03, _shade(C["glass"], .8))
    for k in range(0, n + 1, 3):               # slim white piers, every 3 bays
        u = min(max(k * s - .16, 0), L - .32)
        if i in (1, 3) and (u < .6 or u > L - .92):
            continue                           # the corner piers already stand there
        if ez and abs(u + .16 - C["ent_u"]) < ENT_W / 2 + .3:
            continue
        m.panel("flat", w, u, vg, .32, C["gh"] - .7, .12, PIER)
    m.panel("flat", w, 0, vg + C["gh"] - .7, L, .7, .06, RED if C["ent"] == i else PIER)   # head band
    if i in (1, 3):                            # white corner piers, full height
        for u0 in (0., L - .55):
            m.panel("flat", w, u0, vg, .55, vh - vg - .45, .12, PIER)
    if i == 3:                                 # service door + vents on the north (service) facade
        uc = L / 2
        m.block("metal", w, uc - 1.1, vg, 2.2, 2.4, .05, .12, "#5d6266")
        m.block("metal_dark", w, uc - 1.22, vg, .12, 2.55, .05, .14, FRAME)
        m.block("metal_dark", w, uc + 1.10, vg, .12, 2.55, .05, .14, FRAME)
        m.block("metal_dark", w, uc - 1.22, vg + 2.43, 2.44, .12, .05, .14, FRAME)
        for dv in (-8., 8.):                   # louvre vents over the head band
            m.block("metal", w, uc + dv - .45, vg + C["gh"] - .55, .9, .4, .08, .13, "#7c8186")
        m.block("metal", w, uc + 2.2, vg + 1.0, .9, .7, .06, .5, "#9aa0a4")   # wall AC unit
    # no letters on the red band: the projecting vestibule head slab clips them from above;
    # the name lives on the parapet sign
    m.panel("flat", w, 0, vh - .45, L, .45, .06, PIER)        # parapet fascia
    m.panel("concrete", w, 0, 0, L, vg, .03, BASE)
    if C["ent"] == i:
        vestibule(m, w, C["ent_u"], vg, C["gh"] - .75, FRAME)


# ---------------------------------------------------------------- roof
def roof(m, b, z, lod, r, col):
    if lod == 2:
        m.polygon("flat", b.ring, z + .02, b.holes or (), _shade(col, 1.2))
        return
    m.polygon("roof_bitumen", b.ring, z, b.holes or (), col)
    t = .15
    m.sweep("concrete", [(-t, 0.), (-t, PAR_H), (t, PAR_H), (t, 0.)], b.ring, z, closed=True, color=PARAP)
    m.sweep("metal_dark", [(-.22, PAR_H - .02), (-.22, PAR_H + .05), (.22, PAR_H + .05), (.22, PAR_H - .02)],
            b.ring, z, closed=True, color="#5c5f63")
    if lod == 0:                               # roof plant, set back from the parapet
        from shapely.geometry import Polygon, Point
        q = Polygon(b.ring).buffer(-4.0)
        if q.is_empty or q.area < 8:
            return
        x0, y0, x1, y1 = q.bounds
        pts = []
        for t2 in range(24):
            pt = Point(x0 + (x1 - x0) * ((t2 * .37 + .13) % 1), y0 + (y1 - y0) * ((t2 * .61 + .29) % 1))
            if not q.contains(pt) or any(abs(pt.x - a.x) + abs(pt.y - a.y) < 10 for a in pts):
                continue
            pts.append(pt)
            if len(pts) == 3:
                break
        for k, p in enumerate(pts or [q.representative_point()]):
            a = rng(b["id"], "plant", k).uniform(0, 180)
            m.box("roof_metal", (p.x, p.y, z + .85), (3.6, 2.2, 1.7), a, "#aeb3b7")
            m.box("metal_dark", (p.x, p.y, z + 1.76), (3.8, 2.4, .12), a, "#7e8489")
            m.box("metal", (p.x, p.y, z + 1.15), (3.64, 2.24, .14), a, "#6d7276")   # louvre band
            m.tube("metal", [(p.x + 2.6, p.y - 1.0, z), (p.x + 2.6, p.y - 1.0, z + 1.0)], .09, 6, "#8d9296")


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    m.cover(b["id"])
    zg, z1, z0 = b.zg, b.z1, b.z0
    levels = max(1, int(P.get("levels") or b.levels or 6))
    gh = 4.0                                   # taller lobby storey
    C = dict(zg=zg, z1=z1, levels=levels, uh=(z1 - zg - gh) / max(1, levels - 1), gh=gh,
             glass=P.get("wall_color") or GLASS, ent=ENT_EDGE,
             ent_u=dict((e["i"], e["len"]) for e in b.edges)[ENT_EDGE] / 2)
    R = b.ring
    walls = [(Wall(R[i], R[(i + 1) % len(R)], z0, z1), i) for i in range(len(R))]
    if lod == 2:
        vg = zg - z0
        for w, i in walls:
            m.wall("flat", w, color=C["glass"])
            if w.L >= 1.2:
                for f in range(1, levels):       # white spandrel band over every slab
                    m.panel("flat", w, .1, vg + f * C["uh"] - .5, w.L - .2, .9, .04, SPAND)
                m.panel("flat", w, 0, vg + gh - .7, w.L, .7, .05,
                        RED if i == ENT_EDGE else PIER)          # head band, red at the entrance
        roof(m, b, z1, lod, r, P.get("roof_color") or DECK)
        sw = dict((i, w) for w, i in walls)[ENT_EDGE]
        bw = text_w(SIGN_TXT, .9) + 1.4
        m.panel("flat", sw, (sw.L - bw) / 2, z1 - z0 + .12, bw, 1.3, .30, P.get("accent") or RED)
        return
    for w, i in walls:
        curtain(m, w, i, C, lod)
    roof(m, b, z1, lod, r, P.get("roof_color") or DECK)
    # red/white sign on the south parapet, same size at every lod
    sw = dict((i, w) for w, i in walls)[ENT_EDGE]
    if lod < 2:
        h = .9
        bw = text_w(SIGN_TXT, h) + 1.4
        u0 = (sw.L - bw) / 2
        v0 = z1 - z0 + .12
        m.block("flat", sw, u0, v0, bw, h + .4, .26, .34, P.get("accent") or RED)
        text(m, sw, u0 + .7, v0 + .25, h, SIGN_TXT, WHITE, .36)
    return m