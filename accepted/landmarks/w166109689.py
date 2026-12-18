"""Камбоджа (the old Mladost-2 restaurant / club), бул. Андрей Сахаров 52.

No survey photo of the facade exists, so the model follows the map record plus
what such a building on the Mladost-2 grid is: a plain 1980s two-storey
commercial box (26.8 x 16.8 m, 7.5 m to the eaves, flat roof) turned ~11 deg
with the grid, its long side (edge 2, 26.8 m) to the boulevard 19 m away.
The 1990s restaurant fit-out is what makes it recognisable:

  * ground floor (~3.7 m): a continuous shop glazing band in dark metal frames,
    9 bays, clinker plinth under it, recessed glass entrance near u = 13.2 m
    (the OSM POI) with a thin concrete canopy on two struts and steps down to
    the falling pavement (site ground 10.49 -> 10.95 m);
  * a dark-maroon sign band (0.95 m) above the glazing, carrying the name
    "КАМБОДЖА" in big pale-gold letters (stroke lettering, no logo);
  * first floor: sun-faded beige plaster, 8 white-framed windows with sills,
    a thin cornice under the parapet;
  * flat roof: grey bitumen, 0.5 m plaster parapet with concrete coping,
    vents and two AC boxes towards the rear;
  * the rear (edge 0) is plain: service door, small windows, AC units,
    downpipes at the corners.

Params: wall_color, accent (sign band), roof_color."""
import math
import numpy as np
from ks import Opening, ground
from arch.utility import _ccw, walls
from parts.windows import window
from parts import clutter

WALL = "#c9c2b0"        # sun-faded warm beige plaster
WALL_D = "#b3ac9b"      # shaded plaster / reveals
WALL_P = ["#c4bda9", "#d0c9b7", "#bfb8a6"]   # faded repaint patches
TRIM = "#e4ddcb"        # cornice, sills, window surrounds
PLINTH = "#8a7360"      # dusty clinker under the shop glass
BAND = "#6e2f28"        # dark maroon sign band
LETTER = "#f0e2b0"      # pale gold letters
ROOF = "#5d6165"        # weathered grey bitumen flat roof
ROOF_G = "#8b877c"      # gravel ballast border
COPING = "#b6b2a6"      # concrete coping
FRAME = "#3a3d40"       # dark aluminium shop frames
FRAME_L = "#70767a"     # lighter door frame
GLASS = "#5f7280"       # sky glass
GLASS_T = ["#5f7280", "#54666f", "#6a7c8c"]   # per-bay glass tints
GLASS_D = "#46545f"     # door glass, darker
FABRIC = "#c6bfae"      # a lowered blind / poster board behind the glass
DOOR = "#33383c"
STONE = "#b0aba0"       # steps
IRON = "#3a3b36"
TEXT = "КАМБОДЖА"

# ---------------------------------------------------- stroke lettering (own subset of the Cyrillic caps)
GLYPHS = {
    "К": [[(0, 0), (0, .93)], [(.6, .93), (.07, .42)], [(.15, .5), (.62, 0)]],
    "А": [[(0, 0), (.32, .93), (.64, 0)], [(.15, .32), (.49, .32)]],
    "М": [[(0, 0), (0, .93)], [(0, .93), (.34, .02)], [(.34, .02), (.68, .93)], [(.68, .93), (.68, 0)]],
    "Б": [[(0, 0), (0, .93)], [(0, .93), (.5, .93)],
          [(0, .55), (.4, .55), (.52, .3), (.4, .03), (0, .03)]],
    "О": [[(.32 * (1 - math.cos(a)), .465 + .465 * math.sin(a))
           for a in [2 * math.pi * k / 8 for k in range(9)]]],
    "Д": [[(.08, .78), (.08, 0)], [(.56, .78), (.56, 0)], [(0, .78), (.64, .78)],
          [(0, 0), (.18, 0)], [(.46, 0), (.64, 0)]],
    "Ж": [[(.33, 0), (.33, .93)], [(.33, .6), (.02, .9)], [(.33, .6), (.64, .9)],
          [(.33, .33), (.02, .03)], [(.33, .33), (.64, .03)]],
}
ADV = {"К": .66, "А": .68, "М": .72, "Б": .62, "О": .68, "Д": .68, "Ж": .7, " ": .36}


def _text_width(s, h):
    return sum(ADV.get(c, .7) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .145 * h, n, color)
        x += ADV.get(ch, .7) * h


# ---------------------------------------------------- building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or WALL
    bc = P.get("accent") or BAND
    rc = P.get("roof_color") or ROOF
    H = z1 - z0                     # wall height
    v0 = zg - z0                    # floor level above the wall bottom (~0.76)

    if lod == 2:
        m.prism("flat", R, z0, z1, color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, [], z0, z1)
    # the boulevard facade: the free edge with a road, else the longest wall
    E = {e["i"]: e for e in b.get("edges") or []}
    front = None
    cand = [i for i, e in E.items() if e.get("road_dist", 99) < 60 and e["party"] < .5 and i < len(ws)]
    if cand:
        i = min(cand, key=lambda i: E[i]["road_dist"])
        front = ws[i][1]
    if front is None:
        front = max(ws, key=lambda t: t[1].L)[1]
    fi = ws.index(next(t for t in ws if t[1] is front))

    # ---- level constants (v above z0)
    GF0, GF1 = v0 + .3, v0 + 3.5          # shop glazing band
    SB0, SB1 = v0 + 3.5, v0 + 4.62        # sign band, boulevard facade only
    WS0, WH, WW = v0 + 5.05, 1.85, 1.5    # first-floor windows
    CO = v0 + 7.06                        # cornice
    PAR = .5                              # parapet above the eaves

    # ================= the walls =================
    back_i = (fi + 2) % len(ws)
    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        ops, wins, doors = [], [], []
        is_front = w is front
        nb = max(1, round(w.L / 3.2))
        s = w.L / nb
        for j in range(nb):                                              # first-floor windows
            uc = j * s + s / 2
            wins.append((uc - WW / 2, WS0, WW, WH))
            ops.append(Opening(uc - WW / 2, WS0, WW, WH, .16))
        if is_front:
            ops.append(Opening(.9, GF0, w.L - 1.8, GF1 - GF0, .18))          # shop glazing
        elif i == back_i and w.L > 8:
            doors.append((w.L - 3.4, v0 + .05, 1.1, 2.15))               # service door
            ops.append(Opening(w.L - 3.4, v0 + .05, 1.1, 2.15, .1))
            ops.append(Opening(w.L / 2 - .6, v0 + 1.15, 1.2, 1.05, .1))  # small rear window
            wins.append((w.L / 2 - .6, v0 + 1.15, 1.2, 1.05))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else (), wc,
               reveal_color=WALL_D)
        if lod:
            if is_front:
                m.panel("glass", w, .9, GF0, w.L - 1.8, GF1 - GF0, .02, GLASS_D)
            for (u, vv, ww, hh) in wins:
                m.panel("glass", w, u, vv, ww, hh, .02, GLASS)
            continue

        # ---- lod 0 window filling
        for (u, vv, ww, hh) in wins:
            window(m, w, u, vv, ww, hh, lod, style="white", r=r, sill=True,
                   blind=r.choice([None, None, .3, .45, .6]))
        for (u, vv, ww, hh) in doors:
            m.panel("door", w, u + .04, vv + .02, ww - .08, hh - .04, -.14, DOOR)
            m.block("metal_dark", w, u - .05, vv - .03, ww + .1, .06, 0, .05, FRAME)

    # ================= front facade extras =================
    w = front
    L = w.L
    nb = max(1, round(L / 3.2))          # shop-front / window bays (same grid as the wall)
    if lod == 0:
        # clinker plinth under the glazing
        m.block("clinker", w, .85, v0 - .02, L - 1.7, GF0 - v0 + .04, 0, .05, PLINTH)
        # shop-front: per-bay glass tints, a lowered blind or two, dark mullions
        sg0, sw = .9, L - 1.8
        s2 = sw / nb
        blinds = {2, nb - 3}
        for j in range(nb):
            u0 = sg0 + j * s2
            m.panel("glass_shop", w, u0, GF0, s2, GF1 - GF0, -.15, GLASS_T[j % 3])
            if j in blinds:
                m.panel("fabric", w, u0 + .06, GF1 - 1.3, s2 - .12, 1.24, -.13, FABRIC)
        for j in range(nb + 1):
            m.block("metal_dark", w, sg0 + j * s2 - .06, GF0, .12, GF1 - GF0, -.17, .01, FRAME)
        m.block("metal_dark", w, sg0, GF1 - .08, sw, .08, -.17, .01, FRAME)         # head rail
        m.block("metal_dark", w, sg0, GF0, sw, .07, -.17, .01, FRAME)               # sill rail
        m.block("metal_dark", w, sg0, v0 + 2.62, sw, .07, -.17, .01, FRAME)         # transom
        # entrance: glazed double door in the bay nearest the POI (u ~ 13.2)
        jb = min(range(nb), key=lambda j: abs(sg0 + (j + .5) * s2 - 13.21))
        cu = sg0 + (jb + .5) * s2
        dw = min(s2 - .25, 2.0)
        m.block("metal_dark", w, cu - dw / 2 - .07, v0 + .05, dw + .14, 2.5, -.19, .02, FRAME)
        for sg in (-1, 1):
            m.panel("glass", w, cu + sg * dw / 4 - dw / 4 + .04, v0 + .1, dw / 2 - .08, 2.3, -.2, GLASS)
            m.block("metal_dark", w, cu + sg * dw / 2 - (.05 if sg > 0 else 0), v0 + .1,
                    .05, 2.3, -.22, -.17, FRAME)                                   # leaf stiles
        m.block("metal_dark", w, cu - .035, v0 + .1, .07, 2.3, -.22, -.17, FRAME_L)  # meeting stile
        for sg in (-1, 1):
            m.block("metal", w, cu + sg * .1 - .025, v0 + .95, .05, .65, -.26, -.2, "#aeb3b6")  # push bars
        m.panel("glass", w, cu - dw / 2 + .04, v0 + 2.42, dw - .08, .5, -.16, GLASS)  # fanlight
        m.block("metal_dark", w, cu - dw / 2, v0 + 2.38, dw, .05, -.18, -.14, FRAME)
        # canopy on two struts, under the sign band
        m.block("concrete", w, cu - 1.7, v0 + 3.02, 3.4, .12, 0, 1.3, COPING)
        m.block("concrete", w, cu - 1.7, v0 + 2.94, 3.4, .26, 1.22, 1.34, TRIM)     # fascia edge
        for sg in (-1, 1):
            m.tube("metal_dark", [w.at(cu + sg * 1.4, v0 + 2.15, .03), w.at(cu + sg * 1.4, v0 + 3.0, 1.2)],
                   .035, sides=6, color=IRON)
        clutter.wall_lamp(m, w, cu - 2.0, v0 + 2.9, r=r)
        clutter.wall_lamp(m, w, cu + 2.0, v0 + 2.9, r=r)
        # steps down to the pavement (the site falls towards the street)
        gp = (ground(*w.at(L * .35, 0, 1.5)[:2]) + ground(*w.at(L * .65, 0, 1.5)[:2])) / 2
        drop = v0 - (gp - z0) + .1
        ns = max(1, math.ceil(drop / .17))
        for k in range(ns):
            top = v0 - drop * k / ns
            m.block("concrete", w, cu - 2.0, top - drop / ns, 4.0, drop / ns,
                    .05 + .3 * k, .05 + .3 * (k + 1), STONE)
        # the name sign on its band
        th = .78
        sign_text(m, w, (L - _text_width(TEXT, th)) / 2, SB0 + (SB1 - SB0 - th) / 2, th, TEXT, LETTER, .16)
    else:
        # lod 1: just the letters on the band; keeps the name readable from far
        th = .78
        sign_text(m, w, (L - _text_width(TEXT, th)) / 2, SB0 + (SB1 - SB0 - th) / 2, th, TEXT, LETTER, .12)

    # sign band on the boulevard facade only; a thin cornice under the parapet everywhere
    m.block("plaster" if lod == 0 else "flat", w, 0, SB0, L, SB1 - SB0, 0, .07, bc)
    for i, (_e, w2) in enumerate(ws):
        if w2.L < 1.2:
            continue
        m.block("concrete" if lod == 0 else "flat", w2, 0, CO, w2.L, .16, 0, .09, TRIM)

    # ================= roof =================
    m.polygon("roof_bitumen" if lod == 0 else "flat", R, z1 + .01, color=rc)
    for i, (_e, w2) in enumerate(ws):
        if w2.L < .4:
            continue
        if lod == 0:
            m.quad("gravel", w2.at(0, H + .02, -.12), w2.at(w2.L, H + .02, -.12),
                   w2.at(w2.L, H + .02, -.95), w2.at(0, H + .02, -.95), ROOF_G)  # ballast border
            m.block("plaster", w2, 0, H, w2.L, PAR, -.26, .01, wc)          # parapet
            m.block("concrete", w2, -.02, H + PAR, w2.L + .04, .07, -.3, .05, COPING)
        else:
            m.block("flat", w2, 0, H, w2.L, PAR, -.26, .01, wc)
    if lod == 0:
        # equipment grouped against the rear parapet, vents here and there
        ang = front.angle
        uc = front.L / 2                       # at() measures u from the wall's
        for du, nv, sx, sy, sz, tone in ((-5.5, -13.0, 1.9, 1.3, .95, "#8e938c"),   # start corner,
                                         (5.0, -13.0, 1.5, 1.1, .8, "#878c86")):    # so centre it
            x, y, z = front.at(uc + du, H + .02, nv)
            m.box("metal", (x, y, z + sz / 2), (sx, sy, sz), ang, tone)
        for du, nv in ((-9.5, -11.5), (0.5, -14.5), (9.0, -11.0)):
            x, y, z = front.at(uc + du, H + .02, nv)
            m.revolve("metal", [(.14, 0), (.14, .75), (.2, .8), (.2, .86), (.05, .9)],
                      (x, y, z), sides=8, color="#8f9498")
        # downpipes at the two rear corners
        for wi in ((fi + 1) % len(ws), (fi + 3) % len(ws)):
            w2 = ws[wi][1]
            clutter.downpipe(m, w2, .18, 0, H + PAR, lod=0)
            clutter.downpipe(m, w2, w2.L - .18, 0, H + PAR, lod=0)
        # faded repaint patches on the blank ground-floor walls
        w0 = ws[back_i][1]
        if w0.L > 8:
            clutter.ac_unit(m, w0, 2.9, v0 + 5.05, r=r)
            clutter.ac_unit(m, w0, w0.L - 5.6, v0 + 1.25, r=r)
            clutter.patch(m, w0, 2.5, 6.0, v0 + .5, v0 + 2.6, WALL_P[0])
            clutter.patch(m, w0, w0.L - 8.2, w0.L - 5.0, v0 + .5, v0 + 2.6, WALL_P[1])
        w1 = ws[(fi + 1) % len(ws)][1]
        clutter.patch(m, w1, 5.0, 8.6, v0 + .4, v0 + 2.5, WALL_P[2])