"""Министерство на вътрешните работи — Bulgarian Ministry of Interior, бул. 6-ти септември 29, Sofia.

Facts (bg wiki + Commons photo of the 6-ти септември facade): a 5-storey (18.4 m) pale limestone
slab on a zig-zag plan with a courtyard, flat roof under a deep cornice with a dark metal
fascia. Punched rectangular windows (~1.25 x 1.9 m, dark bronze frames, ~3.3 m spacing) in a
regular grid on every facade; a shadow string course marks the ground-floor lintel; the entrance
is a recessed bay with a granite surround, a bronze МВР plaque and the flag on a tall pole in
front; low hedges run along the pavement.

The data ring (29 verts + a courtyard hole) is the whole ministry quarter block; the boulevard
6-ти септември runs along the long south-west facade (edge 7, 105.8 m), Ген. Гурко to the
north-east, Ген. Паренсов to the south.

Params: wall_color, accent, roof_color, height."""
import math
from ks import Opening
from ks.data import rng
from arch.utility import _ccw, walls

# ---- colours (muted, sun-faded limestone) ----
WALL = "#d6cdb7"         # pale warm limestone
FRAME = "#4a3b2c"        # dark bronze window frames
GLASSC = "#3f4b55"       # dark blue-grey glass
GRANITE = "#7c7a72"      # entrance surround / plaque
TRIM = "#e3ddca"         # cornice, a touch brighter than the wall
FASCIA = "#494c4f"       # dark metal roof fascia
PLINTH = "#8f887a"       # base plinth
STRING = "#a89f8c"       # ground-floor string course
DOOR = "#463627"         # entrance doors
DECK = "#7d7c76"         # flat roof deck
GOLD = "#c39a45"         # plaque lettering
AC = "#d6d5cf"           # air-conditioning units
FLAG = ("#e9e7e1", "#37794f", "#b8493e")   # white / green / red

ENT_U = .62              # entrance position along the boulevard facade (fraction of its length)
FLAG_D = 8.0             # flag pole: metres further along the same facade
POLE_H = 24.0            # flag pole height above ground


# ---- stroke lettering for the plaque (cap height 1, width .59) ----
GLYPHS = {
    "М": [((0, 0), (0, .93)), ((0, .93), (.295, .02)), ((.295, .02), (.59, .93)), ((.59, .93), (.59, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.45, .93)), ((.45, .93), (.45, .5)), ((0, .5), (.45, .5)),
          ((.45, .5), (.45, 0)), ((0, 0), (.45, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.44, .93)), ((.44, .93), (.44, .54)), ((0, .54), (.44, .54))],
    " ": [],
}


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n, t=.14):
    x = u
    for ch in s:
        for a, b in GLYPHS.get(ch, GLYPHS[" "]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), t * h, n, color)
        x += .74 * h


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    wallc = P.get("wall_color") or WALL
    H = min(b.height or 18.4, 22.0)
    gv = zg - z0                                   # ground level in wall coordinates

    # ---- lod 2: one flat prism, nothing else
    R = _ccw(b.ring)
    if lod == 2:
        m.prism("flat", R, z0, zg + H, list(b.holes or []), color=wallc)
        return

    ws = walls(b.ring, b.holes, z0, zg + H)
    n_out = len(R)
    # map each outline wall to its data edge record (endpoint match, orientation-proof)
    E = {}
    for e in b.get("edges") or []:
        p = tuple(round(x, 2) for x in b.ring[e["i"]])
        q = tuple(round(x, 2) for x in b.ring[(e["i"] + 1) % len(b.ring)])
        E[(p, q)] = e
        E[(q, p)] = e

    def edge_of(i):
        p = tuple(round(x, 2) for x in R[i])
        q = tuple(round(x, 2) for x in R[(i + 1) % n_out])
        return E.get((p, q), {})

    roads = [i for i in range(n_out) if edge_of(i).get("road_dist", 99) < 12 and edge_of(i).get("party", 0) < .5]
    main = max(roads, key=lambda i: ws[i][1].L) if roads else max(range(n_out), key=lambda i: ws[i][1].L)
    wm = ws[main][1]
    ent_u = wm.L * ENT_U
    flag_u = min(wm.L - 3.0, ent_u + FLAG_D)

    # ---- window rows: ground floor + 4 upper floors
    rows = [(gv + 1.0, 2.3)]                                     # ground floor, taller
    rows += [(gv + 4.6 + i * 3.42, 1.9) for i in range(4)]       # upper floors

    rr = rng(b.id, "mvr")
    for i in range(n_out):
        w = ws[i][1]
        if w.L < 1.2:
            continue
        e = edge_of(i)
        party = e.get("party", 0)
        ops = []
        specs = []
        if party < .5 and w.L >= 2.6:
            n = max(1, round(w.L / 3.3))
            s = w.L / n
            for (v, wh) in rows:
                for k in range(n):
                    uc = (k + .5) * s - .625
                    if uc < .4 or uc + 1.25 > w.L - .4:
                        continue
                    if i == main and v < gv + 3.6 and ent_u - 2.7 < uc + .625 < ent_u + 2.7:
                        continue                                # entrance bay
                    specs.append((uc, v, 1.25, wh))
                    ops.append(Opening(uc, v, 1.25, wh, .16))
        if i == main:
            ops.append(Opening(ent_u - 2.1, gv, 4.2, 3.3, .5))
        if lod == 0:
            m.wall("plaster", w, ops, wallc)
        else:
            m.wall("plaster", w, [], wallc)
            for (uc, v, ww, wh) in specs:
                m.panel("glass", w, uc, v, ww, wh, .03, GLASSC)
        if lod == 0:
            for (uc, v, ww, wh) in specs:
                m.panel("plastic", w, uc - .05, v - .08, ww + .1, wh + .13, -.045, FRAME)      # frame + sill lip
                m.panel("glass", w, uc + .05, v + .05, ww - .1, wh - .15, -.02, GLASSC)        # glass in front of the frame
                if e.get("road_dist", 99) < 12 and v > gv + 4.0 and rr.random() < .07:
                    m.block("plastic", w, uc + ww - .45, v - .62, .52, .40, .03, .46, AC)      # AC unit
            # plinth, string course, cornice + metal fascia
            if w.L >= 1.6:
                m.block("plaster", w, 0, gv, w.L, .55, 0, .07, PLINTH)
                m.block("plaster", w, 0, gv + 3.52, w.L, .17, 0, .06, STRING)
                m.block("plaster", w, -.06, gv + H - 1.05, w.L + .12, .52, 0, .28, TRIM)
                m.block("metal_dark", w, -.04, gv + H - .53, w.L + .08, .53, 0, .06, FASCIA)
            if e.get("road_dist", 99) < 12:                  # rain-water downpipes down the facade
                up = 6.0 + rr.random() * 5.0
                while up < w.L - 2.0:
                    q = w.at(up, gv, .09)
                    m.tube("metal", [(q[0], q[1], zg + H - .55), (q[0], q[1], zg + .1)], .055, 5, "#9a9a92")
                    up += 11.0 + rr.random() * 3.0

    # ---- entrance on the boulevard facade: granite surround, recessed doors, МВР plaque
    if lod == 0:
        for s in (-1, 1):
            m.block("plastic", wm, ent_u + (2.1 if s > 0 else -2.62), gv, .52, 3.62, 0, .14, GRANITE)
        m.block("plastic", wm, ent_u - 2.62, gv + 3.3, 5.24, .42, 0, .14, GRANITE)
        m.panel("door", wm, ent_u - 1.05, gv + .02, 1.0, 2.5, -.46, DOOR)
        m.panel("door", wm, ent_u + .05, gv + .02, 1.0, 2.5, -.46, DOOR)
        m.panel("glass", wm, ent_u - 2.0, gv + 2.6, 3.95, .62, -.44, GLASSC)
        m.block("plastic", wm, ent_u - 2.05, gv + 2.52, 4.05, .1, -.45, -.40, FRAME)
        m.block("plastic", wm, ent_u + 2.62, gv + 1.4, .62, .82, 0, .06, GRANITE)             # plaque
        sign_text(m, wm, ent_u + 2.70, gv + 1.62, .18, "МВР", GOLD, .075)
    elif lod == 1:
        m.panel("door", wm, ent_u - 1.05, gv, 2.1, 2.6, .04, DOOR)

    # ---- flag pole with the tricolour, in front of the facade
    if lod == 0:
        p = wm.at(flag_u, gv, 2.3)
        top = zg + POLE_H
        m.tube("metal", [(p[0], p[1], zg - 1.2), (p[0], p[1], top)], .07, 6, "#b9bcbe")
        t = wm.d
        for k, c in enumerate(FLAG):                              # white / green / red, hanging from the top
            z1, z2 = top - .15 - k * .34, top - .15 - (k + 1) * .34
            m.quad("fabric", (p[0], p[1], z1), (p[0] + t[0] * 1.6, p[1] + t[1] * 1.6, z1),
                   (p[0] + t[0] * 1.6, p[1] + t[1] * 1.6, z2), (p[0], p[1], z2), c)
        # ---- low hedges along the pavement, broken into bushes with gaps
        rh = rng(b.id, "hedge")
        for i in roads:
            w = ws[i][1]
            if w.L < 5.0:
                continue
            u = 1.2
            while u < w.L - 3.0:
                seg = 4.5 + rh.random() * 4.0
                if u + seg > w.L - 1.2:
                    break
                m.block("plastic", w, u, gv, seg, .55 + rh.random() * .12, .95, 1.5, "#47513a")
                u += seg + 1.4 + rh.random() * 1.6

    # ---- flat roof deck over the ring, with the courtyard open
    m.polygon("flat", R, zg + H - .10, list(b.holes or []), DECK)