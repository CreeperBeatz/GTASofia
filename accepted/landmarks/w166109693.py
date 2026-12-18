"""Печатница на БНБ (w166109693), бул. Боян Дамянов — a 1970s printing plant.

No photo exists, so the design follows the map data and the socialist-era
industrial type it is: a long (~126 x 96 m) rotated block, 3 storeys (3.8 m
each), flat roof with a parapet, lime-beige plaster on a dark plinth.

* edge 13 (126 m, NW, along Боян Дамянов) is the front: a protruding glazed
  vestibule with canopy at the middle, a white sign panel with blue Cyrillic
  "ПЕЧАТНИЦА НА БНБ" above it, a guard booth and a barrier arm beside it.
* edges 10, 7, 9, 5 (the two long sides): regular industrial window grid -
  2.2 x 2.1 m windows at 3.0 m on floors 2-3, small high windows on the ground.
* the serrated SW end (edges 0, 2, 4): loading docks, 3.0 x 3.2 m doors with
  concrete aprons; the middle edge 2 sits in a recessed court.
* everything else: plain plaster, small vents. Flat roof, parapet 0.75 m,
  a couple of roof vents and one AHU block.

Params: wall_color (plaster), accent, roof_color."""
import math
from ks import Wall, Opening
from parts.windows import window

PLASTER = "#b6b2a6"       # sun-faded lime plaster
PLINTH = "#716c62"        # dark painted plinth
FRAME = "#4e5a63"         # steel window frames
GLASS = "#39474f"         # dusty industrial glass
DOOR = "#565d63"          # dock doors
ROOF = "#4a4d4f"
COPING = "#8d8f8c"
SIGN_W = "#e6e4dc"        # sign panel
SIGN_B = "#2b4d86"        # Cyrillic lettering
CANOPY = "#6d7073"
APRON = "#8e8a80"

FL = 3.8                  # storey height
DOCK_W, DOCK_H = 3.0, 3.2
WIN_W, WIN_H, BAY = 2.2, 2.1, 3.0

# stroke glyphs, unit cap height 1.0, x 0..W, y 0..1 (tail of Ц goes below 0)
GLYPH = {
    "П": (.72, [(0, 0, 0, 1), (0, 1, .72, 1), (.72, 1, .72, 0)]),
    "Е": (.56, [(0, 0, 0, 1), (0, 1, .56, 1), (0, .5, .44, .5), (0, 0, .56, 0)]),
    "Ч": (.66, [(0, .48, 0, 1), (0, .48, .66, .48), (.66, 0, .66, 1)]),
    "А": (.66, [(0, 0, .33, 1), (.33, 1, .66, 0), (.13, .42, .53, .42)]),
    "Т": (.64, [(0, 1, .64, 1), (.32, 1, .32, 0)]),
    "Н": (.66, [(0, 0, 0, 1), (.66, 0, .66, 1), (0, .5, .66, .5)]),
    "И": (.66, [(0, 0, 0, 1), (0, 0, .66, 1), (.66, 0, .66, 1)]),
    "Ц": (.72, [(0, 0, 0, 1), (0, 1, .72, 1), (.72, 1, .72, 0), (.5, 0, .78, -.22)]),
    "Б": (.62, [(0, 0, 0, 1), (0, 1, .62, 1), (0, .5, .62, .5), (.62, 0, .62, .5), (0, 0, .62, 0)]),
}


def _text(m, w, u, v, h, s, color, n=.03, t=.13):
    """Flat stroke lettering on a wall plane at n metres out; returns width."""
    x = u
    for ch in s:
        g = GLYPH.get(ch)
        if g:
            gw, segs = g
            for x0, y0, x1, y1 in segs:
                a, b = (x + x0 * h, v + y0 * h), (x + x1 * h, v + y1 * h)
                dx, dy = b[0] - a[0], b[1] - a[1]
                Ln = math.hypot(dx, dy) or 1.0
                px, py = -dy / Ln * t * h / 2, dx / Ln * t * h / 2
                m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
                       w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)
            x += (gw + .16) * h
        else:
            x += .38 * h
    return x - u


def build(b, m, lod, r, P):
    plaster = P.get("wall_color") or PLASTER
    roof_c = P.get("roof_color") or ROOF
    R = [tuple(p[:2]) for p in b.ring]
    n = len(R)
    zg, z0, z1 = b.zg, b.z0, b.z1
    E = b.edges
    L = {e["i"]: e["len"] for e in E}
    NRM = {e["i"]: __import__("numpy").asarray(e["normal"], float) for e in E}
    PLT = zg + .9                          # top of the plinth
    G = zg - z0                            # ground floor level in wall-local v

    def wall(i, zz0, zz1):
        p = __import__("numpy").asarray(R[i], float) + NRM[i] * 0
        q = __import__("numpy").asarray(R[(i + 1) % n], float) + NRM[i] * 0
        return Wall(p, q, zz0, zz1)

    # ------------------------------------------------------------ lod 2: flat masses
    if lod == 2:
        m.prism("flat", R, z0, PLT, color=PLINTH, top=False)
        m.prism("flat", R, PLT, z1, color=plaster, top_color=roof_c)
        w13 = wall(13, PLT, z1)
        m.quad("flat", w13.at(55, 3.8, .06), w13.at(71, 3.8, .06), w13.at(71, 5.6, .06), w13.at(55, 5.6, .06), SIGN_W)
        m.cover(b.id)
        return

    # ------------------------------------------------------------ walls: plinth + plaster
    VEST0, VEST1 = 59.75, 64.25            # vestibule zone on edge 13
    BOOTH0, BOOTH1 = 52.8, 56.2            # guard booth zone
    SIGN0, SIGN1 = 55.0, 71.0              # sign panel zone (floors 2-3)

    GP = zg - PLT                        # ground level in wall-local v of the upper wall (PLT..z1)

    def grid_ops(i, skip_ground=(), skip_upper=()):
        ops = []
        nb = max(1, round(L[i] / BAY))
        s = L[i] / nb
        for k in range(nb):
            uc = (k + .5) * s
            if any(a - 1.3 < uc < c + 1.3 for a, c in skip_ground):
                continue
            ops.append(Opening(uc - .75, GP + 2.2, 1.5, 1.3, .16))         # high ground window
            for fl in (1, 2):
                if fl == 1 and any(a - 1.4 < uc < c + 1.4 for a, c in skip_upper):
                    continue
                ops.append(Opening(uc - WIN_W / 2, GP + fl * FL + .9, WIN_W, WIN_H, .16))
        return ops

    for i in range(n):
        w = wall(i, z0, PLT)
        m.wall("plaster", w, (), PLINTH if i % 2 else _tint(PLINTH, 1.06))
        if i in (0, 2, 4):                                             # loading docks
            wu = wall(i, PLT, z1)
            ops = []
            nb = max(1, round(L[i] / 6.0))
            s = L[i] / nb
            for k in range(nb):
                uc = (k + .5) * s
                ops.append(Opening(uc - DOCK_W / 2, 0, DOCK_W, DOCK_H, .2))       # door bottom at plinth top
            cut = m.wall("plaster", wu, ops, plaster)
            if lod == 0:
                for o in cut:
                    m.panel("metal", wu, o.u + .06, o.v + .05, o.w - .12, o.h - .1, .04, DOOR)
                    m.block("concrete", wu, o.u - .15, -.95, o.w + .3, .95, 0, 3.0, APRON)
            elif lod == 1:
                for o in ops:
                    m.panel("metal", wu, o.u + .06, o.v + .05, o.w - .12, o.h - .1, .02, DOOR)
                    m.block("concrete", wu, o.u - .15, -.95, o.w + .3, .95, 0, 3.0, APRON)
        else:
            wu = wall(i, PLT, z1)
            sg = [(BOOTH0, BOOTH1), (VEST0, VEST1)] if i == 13 else ([(43.5, 46.3)] if i == 7 else [])
            doors = [46.8] if i == 13 else ([44.9] if i == 7 else [])   # staff doors
            ops = list(grid_ops(i, skip_ground=sg,
                                skip_upper=[(VEST0, VEST1), (SIGN0, SIGN1)] if i == 13 else ()) if lod == 0 else ())
            if lod == 0:
                for uc in doors:
                    ops.append(Opening(uc - .525, 0, 1.05, 2.2, .2))
            cut = m.wall("plaster", wu, ops, plaster if i % 2 else _tint(plaster, .97))
            if lod == 0:
                for o in cut:
                    if any(abs(o.u + o.w / 2 - uc) < .1 for uc in doors):         # staff door + step + hood
                        m.panel("metal_dark", wu, o.u + .04, .04, o.w - .08, o.h - .06, .03, "#4a5157")
                        m.block("concrete", wu, o.u - .35, -.95, o.w + .7, .95, 0, 1.1, APRON)
                        m.block("concrete", wu, o.u - .3, 2.32, o.w + .6, .12, 0, .8, CANOPY)
                    else:
                        window(m, wu, o.u, o.v, o.w, o.h, 0, "dark", r, sill=False)
                if i not in (1, 3, 6, 8, 11):                                     # downpipes at the ends
                    for uu in (.25, wu.L - .25):
                        m.block("metal", wu, uu - .06, 0, .12, z1 - PLT, .02, .14, "#6a6f72")
                if i in (5, 7, 9, 10, 13):                                        # plaster repair patches,
                    for _ in range(9):                                            # spandrel bands only
                        uu = r.uniform(1.5, wu.L - 4.0)
                        if i == 13 and 50.0 < uu < 74.0:
                            continue
                        band = (5.2, 6.5) if r.random() < .5 else (9.0, 10.3)
                        ph = r.uniform(.6, 1.2)
                        m.panel("plaster", wu, uu, r.uniform(band[0], band[1] - ph),
                                r.uniform(1.2, 2.8), ph, .03, _tint(plaster, r.uniform(.92, 1.06)))
            elif lod == 1 and i not in (1, 3, 6, 8, 11):
                for fl in (1, 2):                                      # one glass strip per floor
                    m.panel("glass", wu, .6, GP + fl * FL + .9, w.L - 1.2, 1.8, .02, GLASS)
        # parapet + coping
        wp = wall(i, z1, z1 + .75)
        m.wall("plaster", wp, (), _tint(plaster, .98))
        m.block("concrete", wp, 0, .75, wp.L, .16, -.04, .06, COPING)

    # ------------------------------------------------------------ front: vestibule, sign, booth
    w13 = wall(13, z0, z1)
    d13 = w13.d
    vf_p = __import__("numpy").asarray(w13.at(VEST0, 0, 2.2), float)[:2]
    vf_q = __import__("numpy").asarray(w13.at(VEST1, 0, 2.2), float)[:2]
    vf = Wall(vf_p, vf_q, zg, zg + 3.9)
    if lod <= 1:
        ops = ([Opening(.5, .1, 1.5, 2.45, .2), Opening(2.5, .1, 1.5, 2.45, .2), Opening(.5, 2.75, 3.5, .8, .2)]
               if lod == 0 else ())
        cut = m.wall("plaster", vf, ops, _tint(plaster, 1.02))
        if lod == 0:
            m.panel("glass", vf, .5, .15, 3.5, 2.4, -.1, GLASS)
            m.panel("glass", vf, .5, 2.8, 3.5, .7, -.1, GLASS)
            for uu in (2.0, 2.5):
                m.block("metal_dark", vf, uu - .04, .1, .08, 2.5, -.1, .02, FRAME)
            m.block("metal_dark", vf, .5, 2.66, 3.5, .08, -.1, .02, FRAME)
        # side returns and canopy slab
        for uu, sgn in ((VEST0, 1.0), (VEST1, -1.0)):
            a = __import__("numpy").asarray(w13.at(uu, 0, 0), float)[:2]
            c = __import__("numpy").asarray(w13.at(uu, 0, 2.2), float)[:2]
            p, q = (a, c) if sgn > 0 else (c, a)
            m.wall("plaster", Wall(p, q, zg, zg + 3.9), (), _tint(plaster, .99))
        m.block("concrete", vf, -.25, 3.9, 5.0, .18, -2.4, .12, CANOPY)
        # sign panel + lettering
        m.panel("plastic", w13, SIGN0, G + 4.7, SIGN1 - SIGN0, 1.8, .06, SIGN_W)
        if lod == 0:
            _text(m, w13, 55.9, G + 5.0, 1.1, "ПЕЧАТНИЦА НА БНБ", SIGN_B, .1, .14)
        # guard booth + barrier arm
        m.block("plaster", w13, BOOTH0 + .3, G, 2.6, 2.6, 0, 1.8, _tint(plaster, 1.03))
        m.panel("glass", w13, BOOTH0 + .5, G + 1.0, 2.0, 1.0, 1.82, GLASS)
        m.block("concrete", w13, BOOTH0 + .2, G + 2.6, 2.8, .14, -.05, 1.9, CANOPY)
        m.tube("metal", [tuple(w13.at(BOOTH0 + 1.6, G + 1.05, 1.7)), tuple(w13.at(VEST0 - .3, G + 1.05, 1.7))],
               .05, 5, "#a04a37")

    # ------------------------------------------------------------ roof details
    m.polygon("roof_bitumen", R, z1, color=roof_c)
    if lod == 0:
        m.box("concrete", (8108.0, -1925.0, z1 + 1.23), (7.0, 3.4, 2.4), -45, "#9b9e9c")
        for (vx, vy) in ((8060.0, -1962.0), (8090.0, -1975.0), (8140.0, -1920.0), (8160.0, -1900.0), (8045.0, -1945.0)):
            m.box("metal", (vx, vy, z1 + .38), (1.6, 1.1, .7), -45, "#8d9194")
        ax, pv = (-.693, -.721), (.721, -.693)              # long axis / perpendicular of the block
        cx, cy = 8108.09, -1925.77

        def roof_pt(a, p):
            return (cx + ax[0] * a + pv[0] * p, cy + ax[1] * a + pv[1] * p)

        for a, p in ((-30.0, 20.0), (18.0, -24.0)):                     # roof monitors
            x, y = roof_pt(a, p)
            m.box("concrete", (x, y, z1 + .58), (5.0, 2.2, 1.1), 46, "#9b9e9c")
        for a, p in ((-40.0, -10.0), (-8.0, 26.0), (30.0, 8.0)):        # skylight strips, 2 cm off the roof
            x, y = roof_pt(a, p)
            m.box("glass", (x, y, z1 + .09), (7.0, 1.5, .14), 46, "#77858c")
        for a, p in ((45.0, 30.0), (-52.0, -30.0)):                     # more vents
            x, y = roof_pt(a, p)
            m.box("metal", (x, y, z1 + .38), (1.4, 1.0, .7), 46, "#8d9194")
    m.cover(b.id)


def _tint(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % max(0, min(255, round(x * k))) for x in v)