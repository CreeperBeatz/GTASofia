"""ТП Емил Марков бл. 76 (Krasno selo): the small one-storey distribution substation by
blk. 76, between the service lane and Vorino street, box 10.8 x 6.4 m, 3.4 m to a flat
roof. Named after the musician Emil Markov; the plate on the wall reads "ТП 76".

Look: warm faded plaster kiosk on a concrete plinth, one louvred steel door (blue-grey)
toward the service lane, steel vent grilles with concrete sills high on the flanks, a
small barred window on the back wall, white plate "ТП 76" and the yellow high-voltage
triangle by the door, gravel pad and a concrete path to the door.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, road_wall, same, louvre, warn_sign, _Shim
from parts.roofs import flat_roof

WALL = "#c8c0ae"        # warm faded plaster
STAIN = ["#b8b0a0", "#b0a897", "#beb6a5"]
PLINTH = "#9b978c"
DOOR = "#6e7d86"        # blue-grey steel
VENT = "#57554f"
ROOF = "#7b7a75"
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


def tp_text(m, w, u, v, h, s, color, n0=.065, n1=.085):
    """Block-letter text on a wall (ТП, digits, Б only - the glyphs a substation plate has)."""
    t = .16 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .34 * h; continue
        for x0, y0, x1, y1 in _glyph(ch, h):
            m.block("plastic", w, x + x0, v + y0, x1 - x0, y1 - y0, n0, n1, color)
        x += .72 * h + t


def name_plate(m, w, u, v, text):
    """White plastic plate with ТП text, bolted beside the door."""
    h = .24; wd = len(text) * (.72 * h + .04 * h) - .10 * h
    m.block("plastic", w, u - .09, v - .09, wd + .18, h + .18, .02, .045, PLATE)
    tp_text(m, w, u, v, h, text, INK)
    for bu, bv in ((u - .05, v - .05), (u + wd + .05, v - .05), (u - .05, v + h + .05), (u + wd + .05, v + h + .05)):
        m.block("metal_dark", w, bu - .015, bv - .015, .03, .03, .03, .065, "#5a5750")
    return wd


def grille(m, w, u, v, wd, h):
    """Steel vent grille in a cut opening: recessed dark back, slats, concrete sill + lintel."""
    m.panel("metal_dark", w, u, v, wd, h, -.09, VENT)
    k = max(2, int(h / .13))
    for i in range(k):
        m.block("metal", w, u + .05, v + .03 + i * (h - .06) / k, wd - .10, (h - .06) / k * .5, -.02, .045, "#6d6a62")
    m.block("concrete", w, u - .08, v - .08, wd + .16, .08, -.02, .07, "#a5a199")
    m.block("concrete", w, u - .08, v + h, wd + .16, .08, -.02, .07, "#a5a199")


def barred_window(m, w, u, v, wd, h):
    """Small high window: white PVC frame, glass, three vertical steel bars in front."""
    m.panel("glass", w, u, v, wd, h, -.07, "#4c565c")
    m.block("pvc", w, u - .05, v - .05, wd + .10, .06, 0, .045, "#d9d6ce")
    m.block("pvc", w, u - .05, v + h - .01, wd + .10, .06, 0, .045, "#d9d6ce")
    m.block("pvc", w, u - .05, v, .06, h, 0, .045, "#d9d6ce")
    m.block("pvc", w, u + wd - .01, v, .06, h, 0, .045, "#d9d6ce")
    for k in range(3):
        bu = u + wd * (k + 1) / 4 - .015
        m.block("metal_dark", w, bu, v - .1, .03, h + .2, .05, .08, "#4c4f52")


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
    dwall = road_wall(b, ws)                    # nearest free road edge: the service lane
    mat = "plaster" if lod == 0 else "flat"

    for e, w in ws:
        if w.L < .4: continue
        op = []
        is_door = dwall is not None and same(w, dwall) and w.L > 2.4
        if is_door:
            wd = min(1.8, w.L - 2.4); u = (w.L - wd) / 2
            h = min(2.2, w.H - (zg - z0) - .85)
            op.append(Opening(u, zg - z0, wd, h, .15))
        elif w.L > 2.6:
            n = 2 if w.L > 6 else 1
            for k in range(n):
                u = w.L * (k + .5) / n - .55
                op.append(Opening(u, w.H - .78, 1.1, .42, .12))
        m.wall(mat, w, op, wc)

        if lod == 0:
            vtop = (zg - z0) + .36
            if is_door:
                wd = min(1.8, w.L - 2.4); u = (w.L - wd) / 2
                m.block("concrete", w, 0, 0, u - .02, vtop, -.02, .06, PLINTH)
                m.block("concrete", w, u + wd + .02, 0, w.L - u - wd - .02, vtop, -.02, .06, PLINTH)
            else:
                m.block("concrete", w, 0, 0, w.L, vtop, -.02, .06, PLINTH)
            for k in range(r.randint(1, 2)):
                su = r.uniform(.2, max(.3, w.L - 1.2))
                m.panel("plaster", w, su, (zg - z0) + .38, r.uniform(.25, .7), r.uniform(.8, 1.6), .035, r.choice(STAIN))
            if is_door:
                louvre(m, w, op[0].u, op[0].v, op[0].w, op[0].h, 0, DOOR)
                o = op[0]
                m.block("concrete", w, o.u - .3, o.v + o.h + .04, o.w + .6, .12, -.02, .42, "#a5a199")   # canopy
                su = o.u + o.w + .35 if o.u + o.w + 1.5 < w.L else max(.12, o.u - 1.45)
                name_plate(m, w, su, o.v + 1.15, "ТП 76")
                warn_sign(m, w, su + .05, o.v + .3, .38, 0)
            else:
                for o in op:
                    grille(m, w, o.u, o.v, o.w, o.h)
                    if r.random() < .6:
                        m.panel("plaster", w, o.u + .2, o.v - .95, .45, .87, .035, r.choice(STAIN))
        elif lod == 1 and op:
            if is_door:
                m.panel("metal", w, op[0].u, op[0].v, op[0].w, op[0].h, -.02, DOOR)
            for o in (op[1:] if is_door else op):
                m.panel("metal_dark", w, o.u, o.v, o.w, o.h, -.02, VENT)

    # one small barred window on the long wall opposite the door
    if lod == 0:
        back = max((w for _e, w in ws if dwall is not None and not same(w, dwall)), key=lambda w: w.L)
        barred_window(m, back, back.L * .5 - .45, (zg - z0) + 1.55, .9, .65)

    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.32, color=rc, details=False)

    if lod == 0:
        p = Polygon(ring).representative_point()
        m.tube("metal_dark", [(p.x - 1.2, p.y + .9, z1 - .1), (p.x - 1.2, p.y + .9, z1 + .45)], .08, 8, "#6b675e")
        for s in (1.4, 2.6):                       # two vent curbs on the roof
            m.box("concrete", (p.x + s, p.y - .7, z1 + .18), (.8, .6, .36), 0, "#9b978d")
        far = max((w for _e, w in ws if dwall is not None and not same(w, dwall)), key=lambda w: w.L)
        cu = far.L * .62
        a = far.at(cu, 0, .09)
        m.tube("metal", [(a[0], a[1], z0 + .2), (a[0], a[1], z1 + .1)], .05, 6, "#77746c")
        m.block("metal", far, cu - .05, (z1 - z0) - 1.1, .1, .06, .02, .12, "#77746c")   # bracket

        m.drape("gravel", Polygon(ring).buffer(1.15), .05, 2.0)
        if dwall is not None:
            wd = min(1.8, dwall.L - 2.4)
            p0 = dwall.at((dwall.L - wd) / 2 - .45, 0, 0); p1 = dwall.at((dwall.L + wd) / 2 + .45, 0, 0)
            n = dwall.n
            path = Polygon([p0[:2], p1[:2], (p1[0] + n[0] * 2.6, p1[1] + n[1] * 2.6), (p0[0] + n[0] * 2.6, p0[1] + n[1] * 2.6)])
            m.drape("concrete", path, .07, 2.0, "#8f8b81")
            pt = dwall.at((dwall.L + wd) / 2 + 1.1, 0, 1.3)
            z = ground(pt[0], pt[1])
            m.box("concrete", (pt[0], pt[1], z + .17), (.6, .42, .34), dwall.angle, "#8b877e")