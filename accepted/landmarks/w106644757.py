"""TD Mitnitsa Sofia (ТД Митница София, 1952 customs office), веслец 84.

A plain 3-storey 1950s office block: cream plaster with a stone plinth, two thin
string courses and a cornice under a low parapet. Regular grid of white-framed
windows (1.6 m wide, higher on the floor above the ground row). The main street
facade (edge 7, 46 m, WNW) has the entrance portal - stone side blocks, a
recessed dark door, a thin canopy and the blue letters "АГЕНЦИЯ МИТНИЦИ" -
and the SW facade (edge 0) carries the UniCredit Bulbank shopfront.

Params: wall_color (plaster), accent (portal letters), roof_color (deck)."""
import math
from ks import Wall, Opening, rng
from parts.shops import shopfront
from parts.windows import window

PLASTER = "#e0d6bd"       # cream plaster, sun-faded
TRIM = "#d9cfb2"          # string courses / portal frame
PLINTH = "#7b7466"        # stone plinth: dark enough to read at street level
CORN = "#e9e0c9"          # cornice
DECK = "#a09b90"
INK = "#20406e"           # portal letters, dark blue
DOOR = "#2c3840"

ROWS = ((.95, 1.6, 2.7), (5.0, 1.5, 2.2), (8.6, 1.5, 2.0))   # (sill, w, h) above ground
PORTAL = (20.5, 27.0)     # entrance zone on edge 7
BANK = (12.0, 24.0)       # bulbank zone on edge 0

# --------------------------------------------------------------- block letters
GL = {
    "А": [[(0, 0), (1.3, 0), (3.0, 7), (2.0, 7)], [(3.7, 0), (5, 0), (3.0, 7), (2.0, 7)],
          (1.0, 2.6, 4.0, 3.6)],
    "Г": [(0, 0, 1, 7), (0, 6, 4.6, 7)],
    "Е": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.2, 4.2), (0, 0, 4.6, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 6), (0, 0, 5, 1), [(3.8, 0), (5.0, 0), (5.8, -1.3), (4.6, -1.3)]],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 0), (1.4, 0), (5, 7), (3.6, 7)]],
    "Я": [(4, 0, 5, 7), (0.8, 6, 5, 7), (0.8, 3.2, 4.4, 4.2), (0.1, 0, 1.1, 3.2)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.2, 7), (1.4, 7), (2.9, 3.2), (2.1, 3.2)],
          [(3.6, 7), (4.8, 7), (2.9, 3.2), (2.1, 3.2)]],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}


def _ccw(q):
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    return q if a > 0 else q[::-1]


def _text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters, flat, on wall w at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch) or GL.get(ch.upper())
        if g:
            for st in g:
                if isinstance(st, tuple):
                    st = [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(x + p[0] * sc, v + p[1] * sc) for p in st])
                m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (2.7 if ch == " " else 5.9)
    return x - u


def build(b, m, lod, r, P):
    S = _ccw([tuple(p[:2]) for p in b.ring])
    z0, zg, z1 = b.z0, b.zg, b.z1
    vz = zg - z0
    wallc = P.get("wall_color") or PLASTER
    ink = P.get("accent") or INK
    deck = P.get("roof_color") or DECK

    # ------------------------------------------------------- far away: massing
    if lod == 2:
        m.prism("flat", S, z0, z1, color=wallc, top_mat="flat", top_color=deck)
        return

    ws = [Wall(S[i], S[(i + 1) % len(S)], z0, z1) for i in range(len(S))]
    n = len(ws)
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        party = bool(b.edges) and b.edges[i].get("party", 0) > 0.5
        if lod == 0:
            ops = []
            nb = max(1, round(w.L / 3.4))
            for row, (vs, ww, wh) in enumerate(ROWS):
                if party and row < 2:
                    continue                          # party wall: fewer windows
                for k in range(nb):
                    cu = (k + .5) * w.L / nb
                    u0 = cu - ww / 2
                    if i == 7 and row == 0 and u0 + ww > PORTAL[0] - .6 and u0 < PORTAL[1] + .6:
                        continue                      # entrance portal
                    if i == 0 and row == 0 and u0 + ww > BANK[0] - .4 and u0 < BANK[1] + .4:
                        continue                      # bank shopfront
                    ops.append(Opening(u0, vz + vs, ww, wh, depth=.16))
            m.wall("plaster", w, ops, color=wallc, reveal_color="#b8ae94")
            for o in ops:
                window(m, w, o.u, o.v, o.w, o.h, lod=0, style="white", r=r, sill=True, depth=.15,
                       blind=r.uniform(.18, .68) if r.random() < .38 else 0)   # drawn blinds vary
        else:
            m.wall("plaster", w, color=wallc)
            if lod == 1:                              # dark glass strips, one per row
                for vs, ww, wh in ROWS:
                    m.panel("glass", w, .3, vz + vs - .1, w.L - .6, wh + .2, .02, "#3d4a52")
        # plinth (split around the portal and the bank)
        cuts = []
        if i == 7: cuts.append(PORTAL)
        if i == 0: cuts.append(BANK)
        segs, u = [], 0.0
        for c0, c1 in sorted(cuts):
            if c0 > u: segs.append((u, c0))
            u = c1
        if u < w.L: segs.append((u, w.L))
        for s0, s1 in segs:
            if s1 - s0 > 1.0:
                m.block("stone", w, s0, 0, s1 - s0, vz + .55, -.02, .16, PLINTH)
        # string courses + cornice + parapet above it
        for vs in (4.05, 7.75):
            m.block("plaster", w, 0, vz + vs, w.L, .20, -.02, .13, TRIM)
        m.block("plaster", w, -.06, vz + 10.85, w.L + .12, .30, -.02, .26, CORN)
        if lod < 2:
            m.block("plaster", w, 0, vz + 11.15, w.L, .30, -.02, .19, "#d5cbb0")

    # roof deck + kit so it reads from above like the neighbouring blocks
    m.polygon("concrete", S, z1 - .10, color=deck)
    if lod == 0:
        ax = math.atan2(S[1][1] - S[0][1], S[1][0] - S[0][0])
        ux, uy = math.cos(ax), math.sin(ax)
        px, py = -uy, ux
        cx = sum(p[0] for p in S) / len(S); cy = sum(p[1] for p in S) / len(S)
        zd = z1 - .10
        m.box("plaster", (cx - ux * 13 + px * 5, cy - uy * 13 + py * 5, zd + .8),
              (4.0, 2.8, 1.6), ax, wallc)                            # roof stair hut
        for du, dv in ((6.0, 3.0), (11.0, -4.0)):
            m.box("metal", (cx + ux * du + px * dv, cy + uy * du + py * dv, zd + .4),
                  (2.4, 1.7, .8), ax, "#8a8781")                     # plant boxes
        m.box("glass", (cx + ux * 2 + px * 8, cy + uy * 2 + py * 8, zd + .15),
              (12.0, 1.6, .3), ax, "#78848b")                        # stairwell skylight

    # ------------------------------------------------- entrance portal, edge 7
    w = ws[7]
    if lod < 2:
        u0, u1 = PORTAL
        uc = (u0 + u1) / 2
        m.block("stone", w, u0, vz, .9, 4.05, -.02, .30, "#c8bfa6")        # side blocks
        m.block("stone", w, u1 - .9, vz, .9, 4.05, -.02, .30, "#c8bfa6")
        m.block("stone", w, u0, vz + 3.15, u1 - u0, .9, -.02, .30, "#c8bfa6")   # lintel
        m.block("metal", w, u0 - .7, vz + 3.0, u1 - u0 + 1.4, .16, -.02, 1.1, "#a9a396")  # canopy
        m.panel("glass", w, uc - 1.7, vz, 3.4, 2.9, .06, DOOR)            # dark doors
        m.block("metal", w, uc - 1.8, vz, .1, 3.0, .04, .12, "#7d8286")
        m.block("metal", w, uc + 1.7, vz, .1, 3.0, .04, .12, "#7d8286")
        m.block("metal", w, uc - 1.8, vz + 2.9, 3.6, .1, .04, .12, "#7d8286")
        if lod == 0:                             # steps down to the pavement
            for k in range(4):
                j = 3 - k                        # lowest step sticks out furthest
                m.block("concrete", w, uc - 1.8 - .18 * j, k * vz / 4, 3.6 + .36 * j, vz / 4,
                        0, .30 + .24 * j, "#b3aea2")
        if lod == 0:
            s = "АГЕНЦИЯ МИТНИЦИ"
            twd = sum(2.7 if ch == " " else 5.9 for ch in s) * .55 / 7.0
            _text(m, w, uc - twd / 2, vz + 3.30, .55, s, ink, n=.36)

    # ------------------------------------------------------ bank, edge 0
    # own rng stream: the shared one rolled a closed shutter for this landmark bank
    shopfront(m, ws[0], BANK[0], BANK[1], vz, 3.4, lod, rng(b.id, "bank"),
              name="UniCredit Bulbank", kind="amenity=bank")