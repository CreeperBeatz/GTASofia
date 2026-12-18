""""Сайт Граунд" Бизнес център, Олимпийска 6 (w791850500, c41_-23, Sofia Park).

A 2000s glass business centre: 6 storeys, 18 m, on an irregular wedge plan
(48 x 41 m box) with the long front (41 m) to Олимпийска and a second front
(28 m) to Panorama Sofia; the south edge touches the neighbour business centre
(party > .5) and stays a blank panel wall.

Look: full-height curtain wall - blue-grey vision glass, dark aluminium
mullions on a 1.5 m module, dark spandrel band over every floor slab, light
grey aluminium fascia at the ground floor head and at the parapet; a glazed
entrance vestibule with canopy on the Олимпийска front; white sign board with
navy SITEGROUND letters on the parapet and a navy БИЗНЕС ЦЕНТЪР plate over
the door. Flat roof, 1.0 m grey parapet, roof plant.

Params: wall_color (vision glass), accent (sign board), roof_color (deck)."""
import math
import numpy as np
from ks import Wall, Opening, ground

GLASS = "#7b93a1"        # blue-grey vision glass
SPAND = "#42525e"        # spandrel band over the slabs
FRAME = "#3a3f45"        # dark aluminium mullions
PANEL = "#c9ccd0"        # light grey aluminium fascia / piers
BASE = "#9b988f"         # concrete base wall below ground floor
PARAP = "#b4b8bc"        # parapet face
DECK = "#6b6862"
NAVY = "#27476a"         # sign letters
WHITE = "#eceae4"        # sign board
VEST = "#46565f"         # vestibule glass

BAY = 1.5                # curtain-wall module
ENT_U = 20.6             # entrance centre along the front edge (6)
ENT_W = 4.6              # vestibule width
PAR_H = 1.0              # parapet height

# ---------------------------------------------------------------- block letters
GL = {
    "S": [(0, 6, 5, 7), (0, 3.4, 1, 6.6), (0, 3, 5, 4), (4, .4, 5, 3.6), (0, 0, 5, 1)],
    "I": [(2, 0, 3, 7)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "E": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "G": [(0, .4, 1, 6.6), (1, 6, 5, 7), (1, 0, 4, 1), (4, 0, 5, 3.6), (2.6, 3.2, 5, 4.2)],
    "R": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3.6, 5, 7), (1, 3.4, 4, 4.4),
          [(1, 3.4), (2.4, 3.4), (5, 0), (3.5, 0)]],
    "O": [(0, .4, 1, 6.4), (4, .4, 5, 6.4), (1, 6, 4, 7), (1, 0, 4, 1)],
    "U": [(0, 1, 1, 7), (4, 1, 5, 7), (1, 0, 4, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(.8, 7), (2, 7), (4.2, 0), (3, 0)]],
    "D": [(0, 0, 1, 7), (1, 6, 4.2, 7), (1, 0, 4.2, 1), [(4.2, 7), (5, 5.8), (5, 1.2), (4.2, 0)]],
    "Б": [(0, 6, 4.6, 7), (0, 0, 1, 7), (1, 0, 4.6, 1), (4, 0, 5, 3.6), (1, 3.2, 4, 4.2)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (2.2, 0), (4, 7), (2.8, 7)]],
    "З": [(1, 6, 5, 7), (4, 3.8, 5, 6.4), (1, 3.2, 5, 4.2), (4, .6, 5, 3.4), (1, 0, 5, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "С": [(0, .6, 1, 6.4), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Ц": [(0, 0, 1, 7), (4, -1.4, 5, 7), (3.2, -1.4, 5, -.2), (1, 0, 4, 1)],
    "Ъ": [(0, 6, 5, 7), (0, 0, 1, 7), (1, 0, 3.6, 1), (3, 0, 4, 3.6), (1, 3.2, 3.6, 4.2), (4, 0, 5, 7)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}
ADV = 6.0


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
    P = 1.35                                   # projection of the glazed box
    m.panel("glass", w, uc - ENT_W / 2, vg, ENT_W, hh, P, VEST)
    for s in (-1, 1):                          # glass sides, both windings
        a, b = w.at(uc + s * ENT_W / 2, vg, 0), w.at(uc + s * ENT_W / 2, vg + hh, 0)
        c, d = w.at(uc + s * ENT_W / 2, vg + hh, P), w.at(uc + s * ENT_W / 2, vg, P)
        m.quad("glass", a, b, c, d, color=VEST)
        m.quad("glass", d, c, b, a, color=VEST)
    m.block("flat", w, uc - ENT_W / 2 - .1, vg + hh, ENT_W + .2, .14, 0, P + .15, "#b5b1a8")   # head slab
    for s in (-1, 1):                          # steel posts at the front corners
        m.block("metal_dark", w, uc + s * (ENT_W / 2 - .07) - .06, vg, .12, hh, P - .12, P, frame)
    for u0 in (uc - 1.0, uc + .05):            # two glass door leaves
        m.panel("glass", w, u0, vg + .03, .95, 2.15, P + .03, "#39434b")
        m.block("metal_dark", w, u0 - .03, vg, .06, 2.3, P, P + .09, frame)
    m.block("metal_dark", w, uc - 1.06, vg + 2.18, 2.12, .08, P, P + .09, frame)
    m.block("flat", w, uc - ENT_W / 2 - .8, vg + hh + .16, ENT_W + 1.6, .18, 0, P + .9, PARAP)  # canopy
    m.block("metal_dark", w, uc - ENT_W / 2 - .8, vg + hh + .34, ENT_W + 1.6, .05, P + .86, P + .92, frame)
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
    party = C["party"].get(i, 0) > .5
    if w.L < 1.2:
        m.wall("flat" if lod == 2 else "concrete_panel", w, color=BASE)
        return
    if party:                                  # blank wall to the neighbour centre
        m.wall("flat" if lod == 2 else "concrete_panel", w, color=_shade(PANEL, .82))
        if lod < 2:
            m.panel("concrete", w, 0, 0, L, vg, .03, BASE)
            jc = _shade(PANEL, .55)            # shadow-gap joints: reads as concrete panels
            for f in range(1, C["levels"]):
                m.panel("flat", w, .06, vg + f * C["uh"] - .04, L - .12, .08, .05, jc)
            for u in (L / 3, 2 * L / 3):
                m.panel("flat", w, u - .03, vg, .06, vh - vg - .5, .05, jc)
        return
    ops = []
    if C["ent"] == i and lod < 2:
        ops.append(Opening(C["ent_u"] - ENT_W / 2, vg, ENT_W, C["gh"] - .55, 1.0))
    m.wall("glass_curtain" if lod < 2 else "flat", w, ops, color=C["glass"])
    if lod == 2:
        return
    if lod == 1:
        for f in range(1, C["levels"]):
            m.panel("glass_curtain", w, .1, vg + f * C["uh"] - .5, L - .2, 1.0, .03, SPAND)
        m.panel("flat", w, 0, vg + C["uh"] - .55, L, .55, .05, PANEL)
        m.panel("flat", w, 0, vh - .5, L, .5, .05, PANEL)
        m.panel("concrete", w, 0, 0, L, vg, .03, BASE)
        if C["ent"] == i:
            m.panel("glass", w, C["ent_u"] - 2.3, vg, 4.6, C["gh"] - .6, .04, _shade(VEST, .8))
            m.block("flat", w, C["ent_u"] - ENT_W / 2 - .8, vg + C["gh"] - .4, ENT_W + 1.6, .18, 0, 2.2, PARAP)
        return
    # ---- lod 0
    ez = C["ent"] == i                         # entrance zone: no mullions across the opening
    n = max(1, round(L / BAY)); s = L / n
    for k in range(n + 1):                     # mullion grid
        u = k * s
        if ez and abs(u - C["ent_u"]) < ENT_W / 2 + .15:
            continue
        m.block("metal_dark", w, min(max(u - .05, 0), L - .10), vg, .10, vh - vg - .5, 0, .10, FRAME)
    for f in range(1, C["levels"]):            # spandrel band over every slab
        m.panel("glass_curtain", w, .12, vg + f * C["uh"] - .5, L - .24, .95, .03,
                _shade(SPAND, .96 if f % 2 else 1.04))
        m.panel("metal", w, .12, vg + f * C["uh"] + .45, L - .24, .07, .05, _shade(FRAME, 1.5))
    if ez:                                     # darker lobby glass, split around the opening
        m.panel("glass_curtain", w, .12, vg + .05, C["ent_u"] - ENT_W / 2 - .22, C["gh"] - .6, .03, _shade(C["glass"], .72))
        m.panel("glass_curtain", w, C["ent_u"] + ENT_W / 2 + .1, vg + .05,
                L - .12 - (C["ent_u"] + ENT_W / 2 + .1), C["gh"] - .6, .03, _shade(C["glass"], .72))
    else:
        m.panel("glass_curtain", w, .12, vg + .05, L - .24, C["gh"] - .6, .03, _shade(C["glass"], .72))
    if ez:                                     # head fascia stops at the entrance: the canopy reads
        m.panel("flat", w, 0, vg + C["uh"] - .55, C["ent_u"] - ENT_W / 2 - .9, .55, .06, PANEL)
        m.panel("flat", w, C["ent_u"] + ENT_W / 2 + .9, vg + C["uh"] - .55,
                L - (C["ent_u"] + ENT_W / 2 + .9), .55, .06, PANEL)
    else:
        m.panel("flat", w, 0, vg + C["uh"] - .55, L, .55, .06, PANEL)        # ground-floor head fascia
    m.panel("flat", w, 0, vh - .5, L, .5, .06, PANEL)                    # parapet fascia
    m.panel("concrete", w, 0, 0, L, vg, .03, BASE)
    if C["ent"] == i:
        vestibule(m, w, C["ent_u"], vg, C["gh"] - .6, FRAME)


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
            if not q.contains(pt) or any(abs(pt.x - a.x) + abs(pt.y - a.y) < 9 for a in pts):
                continue
            pts.append(pt)
            if len(pts) == 3:
                break
        for k, p in enumerate(pts or [q.representative_point()]):
            a = rng_deg(b, k)
            m.box("roof_metal", (p.x, p.y, z + .8), (3.2, 2.0, 1.6), a, "#aeb3b7")
            m.box("metal_dark", (p.x, p.y, z + 1.66), (3.4, 2.2, .12), a, "#7e8489")
            m.box("metal", (p.x, p.y, z + 1.1), (3.24, 2.04, .14), a, "#6d7276")   # louvre band
            m.tube("metal", [(p.x + 2.6, p.y - 1.0, z), (p.x + 2.6, p.y - 1.0, z + 1.0)], .09, 6, "#8d9296")


def rng_deg(b, k):
    from ks import rng
    return rng(b["id"], "plant", k).uniform(0, 180)


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    m.cover(b["id"])
    zg, z1, z0 = b.zg, b.z1, b.z0
    levels = max(1, int(P.get("levels") or b.levels or 6))
    gh = 3.0                                   # ground-floor glass height
    C = dict(zg=zg, z1=z1, levels=levels, uh=(z1 - zg - gh) / max(1, levels - 1), gh=gh,
             glass=P.get("wall_color") or GLASS, ent=6, ent_u=ENT_U,
             party={e["i"]: e.get("party", 0) for e in b.edges})
    R = b.ring
    walls = [(Wall(R[i], R[(i + 1) % len(R)], z0, z1), i) for i in range(len(R))]
    if lod == 2:
        vg, vh = zg - z0, z1 - z0
        for w, i in walls:
            pt = C["party"].get(i, 0) > .5
            m.wall("flat", w, color=_shade(PANEL, .82) if pt else C["glass"])
            if not pt and w.L >= 1.2:
                for f in range(1, levels):       # dark spandrel band over every slab
                    m.panel("flat", w, .12, vg + f * C["uh"] - .5, w.L - .24, .95, .03, SPAND)
                m.panel("flat", w, 0, vg + C["uh"] - .55, w.L, .55, .05, PANEL)   # ground-floor head
                m.panel("flat", w, 0, vh - .5, w.L, .5, .05, PANEL)               # parapet fascia
        roof(m, b, z1, lod, r, P.get("roof_color") or DECK)
        fw = dict((i, w) for w, i in walls)[6]
        bw = text_w("SITEGROUND", .8) + 1.0
        m.panel("flat", fw, (fw.L - bw) / 2, z1 - z0 + .25, bw, 1.1, .30, P.get("accent") or WHITE)
        return
    for w, i in walls:
        curtain(m, w, i, C, lod)
    roof(m, b, z1, lod, r, P.get("roof_color") or DECK)
    # name sign on the parapet of the Олимпийска front + plate over the door
    fw = dict((i, w) for w, i in walls)[6]
    if lod < 2:
        h = .8
        bw = text_w("SITEGROUND", h) + 1.0
        u0 = (fw.L - bw) / 2
        m.block("flat", fw, u0, z1 - z0 + .18, bw, h + .5, .28, .36, P.get("accent") or WHITE)
        text(m, fw, u0 + .5, z1 - z0 + .18 + .25, h, "SITEGROUND", P.get("accent2") or NAVY, .38)
    if lod == 0:
        h2 = .45
        s2 = "БИЗНЕС ЦЕНТЪР"
        bw2 = text_w(s2, h2) + .6
        v2 = zg - z0 + gh + .1
        m.block("flat", fw, C["ent_u"] - bw2 / 2, v2, bw2, h2 + .3, .06, .14, NAVY)
        text(m, fw, C["ent_u"] - text_w(s2, h2) / 2, v2 + .15, h2, s2, WHITE, .16)
    return m