"""ТП Георги Аврамов бл. 139Б (Krasno selo): the big one-storey distribution substation
serving blk. 139Б, between the Niшава road and the back of the block. From the survey
photos it is a plain dusty-concrete box (14.3 x 12.2 m, 3.4 m to a flat roof) seen over
a stone retaining wall of the parking ramp.

Look: board-marked concrete walls on a plinth, one big louvred steel door with a
concrete canopy toward the street, steel vent grilles with concrete sills high on the
walls, a white name plate "ТП 139Б" and the yellow high-voltage triangle by the door,
gravel apron and a concrete path to the door, cable boxes and a conduit up the wall.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, road_wall, same, warn_sign, _Shim
from parts.roofs import flat_roof

WALL = "#b9b3a4"        # dusty concrete
STAIN = ["#a29c8e", "#9a9486", "#a8a294"]
PLINTH = "#9c988e"
DOOR = "#6e7b74"        # grey-green steel
FRAME = "#a19d93"
VENT = "#57554f"
ROOF = "#7d7c78"
PLATE = "#e9e6da"
INK = "#33342f"


# ------------------------------------------------------------------ stroke lettering
def _glyph(ch, h):
    """Stroke boxes (x0, y0, x1, y1) in metres, origin lower-left, cap height h."""
    t = .16 * h; X0, X1 = .07 * h, .59 * h; XG = .33 * h; YB, YM, YT = .05 * h, .49 * h, .93 * h
    H = lambda y: (X0 - t / 2, y - t / 2, X1 + t / 2, y + t / 2)
    V = lambda x, a, b: (x - t / 2, a - t / 2, x + t / 2, b + t / 2)
    return {
        "0": [H(YT), H(YB), V(X0, YM, YT), V(X1, YM, YT), V(X0, YB, YM), V(X1, YB, YM)],
        "1": [V(X1, YB, YT)],
        "2": [H(YT), V(X1, YM, YT), H(YM), V(X0, YB, YM), H(YB)],
        "3": [H(YT), V(X1, YB, YT), H(YM), V(X1, YB, YM), H(YB)],
        "4": [V(X0, YM, YT), V(X1, YB, YT), H(YM)],
        "5": [H(YT), V(X0, YM, YT), H(YM), V(X1, YB, YM), H(YB)],
        "6": [H(YT), V(X0, YB, YT), V(X1, YB, YM), H(YM), H(YB), V(X0, YB, YM)],
        "7": [H(YT), V(X1, YB, YT)],
        "8": [H(YT), H(YM), H(YB), V(X0, YB, YT), V(X1, YB, YT)],
        "9": [H(YT), V(X0, YM, YT), V(X1, YB, YT), H(YM), H(YB), V(X1, YB, YM)],
        "Т": [H(YT), V(XG, 0, YT)],
        "П": [V(X0, 0, YT), V(X1, 0, YT), H(YT)],
        "Б": [H(YT), V(X0, 0, YT), H(YB), V(X1, 0, YM)],
    }[ch]


def tp_text(m, w, u, v, h, s, color, n0=.055, n1=.08):
    """Block-letter text on a wall (ТП, digits, Б only - the glyphs a substation plate has)."""
    t = .16 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .34 * h; continue
        for x0, y0, x1, y1 in _glyph(ch, h):
            m.block("plastic", w, x + x0, v + y0, x1 - x0, y1 - y0, n0, n1, color)
        x += .72 * h + t


# ------------------------------------------------------------------ pieces
def tp_door(m, w, u, v, wd, h, color):
    """Louvred steel substation door: concrete jambs, dark backing, stacked slat blocks."""
    m.block("concrete", w, u - .09, v - .03, .09, h + .12, -.02, .03, "#a5a199")   # left jamb
    m.block("concrete", w, u + wd, v - .03, .09, h + .12, -.02, .03, "#a5a199")    # right jamb
    m.panel("metal_dark", w, u, v, wd, h, -.14, "#494e4b")
    k = max(4, int(h / .19)); sh = h / k
    for i in range(k):
        m.block("metal", w, u + .02, v + i * sh + .012, wd - .04, sh * .85, -.125, -.06, color)
    m.block("metal_dark", w, u + wd / 2 - .015, v, .03, h, -.12, -.05, "#3a3f3c")             # leaf gap
    for s in (-.14, .10):
        m.block("metal_dark", w, u + wd / 2 + s, v + h * .42, .04, .2, -.10, -.04, "#33363a")  # handles


def grille(m, w, u, v, wd, h):
    """Steel vent grille in a cut opening: recessed dark back, slats, concrete sill + lintel."""
    m.panel("metal_dark", w, u, v, wd, h, -.09, VENT)
    k = max(2, int(h / .13))
    for i in range(k):
        m.block("metal", w, u + .05, v + .03 + i * (h - .06) / k, wd - .10, (h - .06) / k * .5, -.02, .05, "#82807a")
    m.block("concrete", w, u - .08, v - .08, wd + .16, .08, -.02, .07, "#a5a199")
    m.block("concrete", w, u - .08, v + h, wd + .16, .08, -.02, .07, "#a5a199")


def name_plate(m, w, u, v, text):
    """White plastic plate with ТП text, bolted beside the door."""
    h = .24; wd = len(text) * (.72 * h + .04 * h) - .10 * h
    m.block("plastic", w, u - .09, v - .09, wd + .18, h + .18, .02, .045, PLATE)
    tp_text(m, w, u, v, h, text, INK, n0=.065, n1=.085)
    for bu, bv in ((u - .05, v - .05), (u + wd + .05, v - .05), (u - .05, v + h + .05), (u + wd + .05, v + h + .05)):
        m.block("metal_dark", w, bu - .015, bv - .015, .03, .03, .03, .065, "#5a5750")
    return wd


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    # door wall: the long free edge toward Niшава
    dwall = road_wall(b, ws)
    mat = "concrete" if lod == 0 else "flat"

    for e, w in ws:
        if w.L < .4: continue
        op = []
        is_door = dwall is not None and same(w, dwall) and w.L > 3
        if is_door:
            wd = min(2.2, w.L - 2.6); u = (w.L - wd) / 2
            h = min(2.25, w.H - (zg - z0) - 1.0)
            op.append(Opening(u, zg - z0, wd, h, .16))
        elif w.L > 2.6:  # high vent grilles
            n = 2 if w.L > 7 else 1
            for k in range(n):
                u = w.L * (k + .5) / n - .55
                op.append(Opening(u, w.H - .78, 1.1, .42, .12))
        m.wall(mat, w, op, wc)

        if lod == 0:
            # plinth skirt (skipped at the door)
            vtop = (zg - z0) + .38
            if is_door:
                wd = min(2.2, w.L - 2.6); u = (w.L - wd) / 2
                m.block("concrete", w, 0, 0, u - .02, vtop, -.02, .06, PLINTH)
                m.block("concrete", w, u + wd + .02, 0, w.L - u - wd - .02, vtop, -.02, .06, PLINTH)
            else:
                m.block("concrete", w, 0, 0, w.L, vtop, -.02, .06, PLINTH)
            # thin rain-drip streaks from the parapet
            for k in range(r.randint(1, 3)):
                su = r.uniform(.2, max(.3, w.L - .4))
                m.panel("concrete", w, su, w.H - r.uniform(1.8, 2.8), r.uniform(.14, .3), r.uniform(.8, 1.6), .035, r.choice(STAIN))
            if is_door:
                tp_door(m, w, op[0].u, op[0].v, op[0].w, op[0].h, DOOR)
                o = op[0]
                m.block("concrete", w, o.u - .35, o.v + o.h + .04, o.w + .7, .14, -.02, .5, "#a5a199")   # canopy
                su = o.u + o.w + .45 if o.u + o.w + 1.8 < w.L else max(.15, o.u - 1.75)
                name_plate(m, w, su, o.v + 1.25, "ТП 139Б")
                warn_sign(m, w, su + .1, o.v + .35, .4, 0)
            else:
                for o in op:
                    grille(m, w, o.u, o.v, o.w, o.h)
                    if r.random() < .7:  # drip streak under the grille
                        m.panel("concrete", w, o.u + .2, max(.45, o.v - r.uniform(1.0, 1.5)), r.uniform(.18, .34), r.uniform(.8, 1.3), .035, r.choice(STAIN))
        elif lod == 1 and op:
            if is_door:
                m.panel("metal", w, op[0].u, op[0].v, op[0].w, op[0].h, -.02, DOOR)
            for o in op[1:] if is_door else op:
                m.panel("metal_dark", w, o.u, o.v, o.w, o.h, -.02, VENT)

    # flat roof with a low parapet
    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.35, color=rc, details=False)

    if lod == 0:
        # roof plant: exhaust vents on concrete kerbs, ballast patch repairs, cable junction box
        p = Polygon(ring).representative_point()
        for x, y in ((p.x - 2.4, p.y - 1.7), (p.x + 2.6, p.y + 1.9)):
            m.box("concrete", (x, y, z1 + .07), (.8, .8, .24), 0, "#9b968c")
            m.tube("roof_metal", [(x, y, z1 + .1), (x, y, z1 + .7)], .19, 10, "#6a675f")
            m.tube("flat", [(x, y, z1 + .7), (x, y, z1 + .84)], .3, 10, "#4b4944")
        for x, y, sx, sy in ((p.x + 4.4, p.y - 3.2, 2.2, 1.5), (p.x - 4.2, p.y + 3.6, 1.2, 2.0)):
            m.box("flat", (x, y, z1 + .035), (sx, sy, .02), 0, "#68655d")
        m.box("flat", (p.x - 4.6, p.y - 3.8, z1 + .17), (.8, .5, .34), 0, "#57544e")
        far = max((w for _e, w in ws if dwall is not None and not same(w, dwall)), key=lambda w: w.L)
        cu = far.L * .72
        a = far.at(cu, 0, .09)
        m.tube("metal", [(a[0], a[1], z0 + .2), (a[0], a[1], z1 + .12)], .05, 6, "#77746c")
        m.block("metal", far, cu - .05, (z1 - z0) - 1.2, .1, .06, .02, .12, "#77746c")   # bracket

        # gravel court on a concrete kerb, path to the door, cable boxes
        pad = Polygon(ring)
        m.drape("concrete", pad.buffer(2.3), .04, 2.0, "#a6a29a")
        m.drape("gravel", pad.buffer(2.1), .09, 2.0, "#9e9787")
        if dwall is not None:
            o_w = dwall
            wd = min(2.2, o_w.L - 2.6)
            p0 = o_w.at((o_w.L - wd) / 2 - .5, 0, 0); p1 = o_w.at((o_w.L + wd) / 2 + .5, 0, 0)
            n = o_w.n
            path = Polygon([p0[:2], p1[:2], (p1[0] + n[0] * 3.2, p1[1] + n[1] * 3.2), (p0[0] + n[0] * 3.2, p0[1] + n[1] * 3.2)])
            m.drape("concrete", path, .13, 2.0, "#b1ada3")
            for k in (-1, 1):  # cable boxes flanking the path
                pt = o_w.at((o_w.L + k * wd) / 2 + k * 1.1, 0, 1.5)
                z = ground(pt[0], pt[1])
                m.box("concrete", (pt[0], pt[1], z + .17), (.6, .42, .34), o_w.angle, "#a29e94")
        # meter cabinet on a side wall
        side = min((w for _e, w in ws if dwall is not None and not same(w, dwall) and w.L > 4), key=lambda w: w.L)
        cu = side.L * .3
        m.block("metal", side, cu, (zg - z0) + .35, .7, .9, -.02, .28, "#8f948e")
        m.block("metal_dark", side, cu + .62, (zg - z0) + .35, .05, .9, .28, .30, "#4c4f4a")