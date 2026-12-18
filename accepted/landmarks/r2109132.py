"""Национален природонаучен музей при БАН - the white neoclassical corner palace
at бул. Цар Освободител 1 (photo cityphotos/r2109132_1.jpg, camera SW of the
south-west corner looking NE: edge 1 = the boulevard facade with the entrance,
edge 2 = the long 102 m facade receding to the right).

Built as the old city hall around 1900: two storeys over a raised ground floor
(the boulevard side sits ~3 m below the top floor - the ground floor windows and
the tall portal stand well above the pavement, with a stone base below), a
rusticated white plaster facade with a grey stone base band, quoined corners,
barred ground-floor windows with laurel wreath medallions under the sills,
pediment-hood windows on the piano nobile, small plain windows above, and a
deep dentil cornice under a flat roof. The entrance is a tall recessed portal
with grey stone piers at the corner, two lines of dark lettering above it
("НАЦИОНАЛЕН ПРИРОДОНАУЧЕН МУЗЕЙ" / "NATIONAL MUSEUM OF NATURAL HISTORY") and
the Bulgarian flag hanging at the corner. Two light wells (the data's holes)
stay open under the flat roof.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening, ground
from arch.utility import _ccw, walls, same, _Shim
from parts.roofs import flat_roof

WALL = "#e9e6dc"        # white plaster, a touch warm
JOINT = "#d6d3c8"       # rustication groove line
BASE = "#948e82"        # grey stone base band
STONE = "#7b766c"       # entrance pier stone, darker
TRIM = "#efece1"        # cornices, hoods, sills, frames
GLASS = "#5d6f7c"
DOOR = "#2e3438"
ROOF = "#7b776f"
LETTER = "#3b3833"
IRON = "#33342f"
# levels, v metres above the wall bottom (z0)
V_BASE = 2.5            # top of the grey base band
GF_SILL, GF_H, GF_W = 2.8, 2.1, 1.35
BELT1_V, BELT1_H = 5.15, .22
FF_SILL, FF_H, FF_W = 5.8, 2.5, 1.5
BELT2_V, BELT2_H = 8.62, .20
SF_SILL, SF_H, SF_W = 9.15, 1.55, 1.2
CORN_F0, CORN_F1 = 11.1, 11.9     # fascia band
CORN_D1 = 12.45                   # dentil top
CORN_C1 = 12.9                    # corona top
BAY = 3.55

TEXT1 = "НАЦИОНАЛЕН ПРИРОДОНАУЧЕН МУЗЕЙ"
TEXT2 = "NATIONAL MUSEUM OF NATURAL HISTORY"


# ------------------------------------------------------------------ stroke lettering (Cyrillic + Latin)
# Polylines in units of the cap height; each consecutive pair is one stroke.
GLYPHS = {
    "А": [[(0, 0), (.31, .93), (.62, 0)], [(.14, .34), (.48, .34)]],
    "Б": [[(0, 0), (0, .93)], [(0, .93), (.42, .93), (.42, .55), (0, .55)],
          [(0, .55), (0, .18), (.42, .18), (.5, .3), (.42, .42), (0, .42)]],
    "В": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.5, .72), (.4, .52), (0, .52)],
          [(0, .52), (.44, .52), (.54, .26), (.44, 0), (0, 0)]],
    "Г": [[(0, 0), (0, .93)], [(0, .93), (.5, .93)]],
    "Д": [[(.1, .8), (.1, 0)], [(.52, .8), (.52, 0)], [(.02, .8), (.6, .8)],
          [(.02, 0), (.2, 0)], [(.42, 0), (.6, 0)]],
    "Е": [[(.5, .93), (0, .93), (0, 0), (.5, 0)], [(0, .5), (.42, .5)]],
    "Й": [[(0, 0), (0, .93)], [(0, .93), (.55, 0)], [(.55, 0), (.55, .93)],
          [(.17, 1.12), (.275, 1.0), (.385, 1.12)]],
    "З": [[(.06, .8), (.2, .93), (.4, .9), (.46, .72), (.36, .55), (.16, .5)],
          [(.16, .5), (.4, .45), (.5, .25), (.4, .06), (.18, 0), (.04, .12)]],
    "И": [[(0, 0), (0, .93)], [(0, .93), (.55, 0)], [(.55, 0), (.55, .93)]],
    "К": [[(0, 0), (0, .93)], [(.58, .93), (.06, .42)], [(.14, .5), (.6, 0)]],
    "Л": [[(.02, 0), (.08, .6), (.08, .93), (.55, .93), (.55, 0)]],
    "М": [[(0, 0), (0, .93)], [(0, .93), (.33, .35), (.66, .93)], [(.66, .93), (.66, 0)]],
    "Н": [[(0, 0), (0, .93)], [(.55, 0), (.55, .93)], [(0, .5), (.55, .5)]],
    "О": [[(.28, 0), (.5, .12), (.56, .46), (.5, .8), (.28, .93), (.06, .8), (0, .46), (.06, .12), (.28, 0)]],
    "П": [[(0, 0), (0, .93), (.55, .93), (.55, 0)]],
    "Р": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)]],
    "С": [[(.52, .78), (.28, .93), (.06, .78), (0, .46), (.06, .14), (.28, 0), (.52, .12)]],
    "Т": [[(0, .93), (.6, .93)], [(.3, .93), (.3, 0)]],
    "У": [[(0, .93), (.3, .28)], [(.6, .93), (.3, .28), (.14, -.06)]],
    "Ф": [[(.31, -.05), (.31, 1.0)],
          [(.58, .62), (.5, .84), (.31, .9), (.12, .84), (.04, .62), (.04, .34), (.12, .12), (.31, .06), (.5, .12), (.58, .34), (.58, .62)]],
    "Х": [[(0, .93), (.55, 0)], [(0, 0), (.55, .93)]],
    "Ч": [[(.05, .93), (.05, .45), (.3, .38), (.52, .45), (.52, .93)], [(.52, .45), (.52, 0)]],
    "Ц": [[(0, .08), (0, .93), (.5, .93), (.5, .08)], [(.4, .08), (.62, -.1)]],
    "Я": [[(.55, 0), (.55, .93)], [(.55, .93), (.2, .93), (.06, .78), (.06, .6), (.2, .5), (.4, .48)],
          [(.2, .48), (.02, 0)]],
    "F": [[(.5, .93), (0, .93), (0, 0)], [(0, .5), (.4, .5)]],
    "H": [[(0, 0), (0, .93)], [(.55, 0), (.55, .93)], [(0, .5), (.55, .5)]],
    "L": [[(0, .93), (0, 0), (.5, 0)]],
    "S": [[(.5, .8), (.3, .93), (.1, .84), (.06, .64), (.46, .38), (.5, .18), (.3, 0), (.05, .1)]],
    "R": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)], [(.28, .5), (.58, 0)]],
    "Y": [[(0, .93), (.3, .45), (.6, .93)], [(.3, .45), (.3, 0)]],
    "A": [[(0, 0), (.31, .93), (.62, 0)], [(.13, .34), (.49, .34)]],
    "E": [[(.5, .93), (0, .93), (0, 0), (.5, 0)], [(0, .5), (.42, .5)]],
    "I": [[(0, 0), (0, .93)], [(-.09, .93), (.09, .93)], [(-.09, 0), (.09, 0)]],
    "M": [[(0, 0), (0, .93)], [(0, .93), (.32, .3), (.64, .93)], [(.64, .93), (.64, 0)]],
    "N": [[(0, 0), (0, .93)], [(0, .93), (.55, 0)], [(.55, 0), (.55, .93)]],
    "O": [[(.28, 0), (.5, .12), (.56, .46), (.5, .8), (.28, .93), (.06, .8), (0, .46), (.06, .12), (.28, 0)]],
    "T": [[(0, .93), (.6, .93)], [(.3, .93), (.3, 0)]],
    "U": [[(0, .93), (0, .25), (.12, .03), (.42, 0), (.55, .25), (.55, .93)]],
    "0": [[(.26, 0), (.46, .12), (.52, .46), (.46, .82), (.26, .93), (.06, .82), (0, .46), (.06, .12), (.26, 0)]],
    "5": [[(.5, .93), (.08, .93), (.06, .55), (.3, .62), (.48, .52), (.52, .22), (.32, 0), (.06, .08)]],
}
ADV = .74


def _adv(c):
    return .36 if c == " " else ADV


def _text_width(s, h):
    return sum(_adv(c) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, GLYPHS["О"]):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .13 * h, n, color)
        x += _adv(ch) * h


# ------------------------------------------------------------------ one window
def nwin(m, w, u, v, wd, h, kind, lod):
    """Neoclassical window in an opening already cut. kind: gf | ff | sf."""
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, GLASS)
        return
    f = .11
    # white frame ring, slightly proud
    for a, b, c, d in (((u, v), (u + wd, v), (u + wd, v + f), (u, v + f)),
                       ((u, v + h - f), (u + wd, v + h - f), (u + wd, v + h), (u, v + h)),
                       ((u, v + f), (u + f, v + f), (u + f, v + h - f), (u, v + h - f)),
                       ((u + wd - f, v + f), (u + wd, v + f), (u + wd, v + h - f), (u + wd - f, v + h - f))):
        m.quad("concrete", w.at(*a, .03), w.at(*b, .03), w.at(*c, .03), w.at(*d, .03), TRIM)
    # glass + thin white muntins, recessed
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.12, GLASS)
    m.block("pvc", w, u + wd / 2 - .03, v + f, .06, h - 2 * f, -.10, -.04, TRIM)
    m.block("pvc", w, u + f, v + h * .55, wd - 2 * f, .06, -.10, -.04, TRIM)
    # sill
    m.block("concrete", w, u - .16, v - .14, wd + .32, .14, 0, .13, TRIM)
    if kind == "ff":                                    # hood on two brackets
        m.block("concrete", w, u - .28, v + h + .18, wd + .56, .16, 0, .3, TRIM)
        m.block("concrete", w, u - .2, v + h + .34, wd + .4, .07, 0, .12, TRIM)
        for su in (u - .05, u + wd - .11):
            m.block("concrete", w, su, v + h + .02, .16, .16, 0, .1, TRIM)
    if kind == "gf":                                   # iron bars + wreath medallion
        nb = 6
        for k in range(nb):
            bu = u + (k + .5) * wd / nb - .018
            m.block("metal_dark", w, bu, v + f, .036, h - 2 * f, .02, .07, IRON)
        m.block("metal_dark", w, u + f, v + h * .45, wd - 2 * f, .05, .02, .07, IRON)
        mc = (u + wd / 2, v - .62)
        for rr, ss, off, col in ((.3, .4, .03, "#d9d4c6"), (.21, .28, .05, "#c6c1b2")):
            ring = [(mc[0] + rr * math.cos(t), mc[1] + ss * math.sin(t))
                    for t in np.linspace(0, 2 * math.pi, 11)]
            pts = []
            for a, bb in zip(ring, ring[1:]):
                pts += [w.at(mc[0], mc[1], off), w.at(*a, off), w.at(*bb, off)]
            m.tri("plaster", pts, color=col)


# ------------------------------------------------------------------ rustication grooves
def rusticate(m, w, v0, v1, ops, step=.58):
    """Thin darker joint lines between the openings, so they never float over a hole."""
    iv = sorted((o.u - .12, o.u + o.w + .12, o.v - .1, o.v + o.h + .1) for o in ops)
    v = v0
    while v < v1:
        spans = [(0.0, w.L)]
        for u0, u1, sv0, sv1 in iv:
            if sv0 - .02 < v < sv1 + .05:
                nxt = []
                for a, b in spans:
                    if u1 <= a or u0 >= b:
                        nxt.append((a, b))
                    else:
                        if u0 - a > .15:
                            nxt.append((a, u0))
                        if b - u1 > .15:
                            nxt.append((u1, b))
                spans = nxt
        for a, b in spans:
            m.panel("plaster", w, a, v, b - a, .04, .015, JOINT)
        v += step


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                       # ground line in wall coords
    n = len(R)

    if lod == 2:
        m.prism("flat", R, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    def find_wall(i):
        p, q = R[i], R[(i + 1) % n]
        for _e, w in ws:
            if np.allclose(w.p, p, atol=1e-6) and np.allclose(w.q, q, atol=1e-6):
                return w
        return None

    # ---- entrance: edge 1 (the boulevard), near the corner with the long facade
    mw = find_wall(1)
    pu = mw.L - 4.8 if mw is not None else 0.0
    PW = 6.4                                     # portal width
    portal = dict(u0=pu - PW / 2, u1=pu + PW / 2, v0=.6, v1=6.6) if mw is not None else None

    for i, (_e, w) in enumerate(ws):
        inner = i >= n                          # light-well walls
        if w.L < .4:
            continue
        ops, wins = [], []
        if (not inner) and w.L >= 1.2:
            e = E.get(i) or {}
            if e.get("party", 0) < .5:
                if mw is not None and same(w, mw):
                    ops.append(Opening(portal["u0"], portal["v0"], PW, portal["v1"] - portal["v0"], .16))
                nb = max(1, round(w.L / BAY))
                s = w.L / nb
                for k, (kind, ww, vh, sv) in enumerate((("gf", GF_W, GF_H, GF_SILL),
                                                        ("ff", FF_W, FF_H, FF_SILL),
                                                        ("sf", SF_W, SF_H, SF_SILL))):
                    for j in range(nb):
                        u = j * s + (s - ww) / 2
                        if mw is not None and same(w, mw) and u + ww > portal["u0"] - .5 and u < portal["u1"] + .5:
                            continue                                   # portal + lettering zone
                        if kind == "sf" and sv + vh > CORN_F0 - .2:
                            continue
                        wins.append((u, v0 + sv, ww, vh, kind))
                        ops.append(Opening(u, v0 + sv, ww, vh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else (), wc)
        for (u, vv, ww, vh, kind) in wins:
            nwin(m, w, u, vv, ww, vh, kind, lod)
        if lod == 0 and not inner:
            # grey stone base band
            m.block("plaster", w, 0, 0, w.L, V_BASE, 0, .05, BASE)
            # belts
            m.block("concrete", w, 0, BELT1_V, w.L, BELT1_H, 0, .07, TRIM)
            m.block("concrete", w, 0, BELT2_V, w.L, BELT2_H, 0, .06, TRIM)
            # rustication between the bands
            rusticate(m, w, V_BASE + .15, CORN_F0 - .1, tuple(ops))
            # dentil cornice: fascia, teeth, corona, cap
            m.block("concrete", w, 0, CORN_F0, w.L, CORN_F1 - CORN_F0, 0, .12, TRIM)
            u = .2
            while u < w.L - .3:
                m.block("concrete", w, u, CORN_F1, .2, CORN_D1 - CORN_F1 - .1, 0, .2, TRIM)
                u += .48
            m.block("concrete", w, 0, CORN_D1 - .1, w.L, CORN_C1 - CORN_D1 + .1, 0, .3, TRIM)
            m.block("concrete", w, 0, CORN_C1, w.L, z1 - z0 - CORN_C1, 0, .34, TRIM)
        elif lod and not inner:
            m.block("plaster", w, 0, 0, w.L, V_BASE, 0, .05, BASE)
            m.block("flat", w, 0, CORN_F0, w.L, z1 - z0 - CORN_F0, 0, .12, TRIM)

    # ---- entrance portal on the boulevard wall
    if mw is not None and portal:
        u0, u1, pv0, pv1 = portal["u0"], portal["u1"], portal["v0"], portal["v1"]
        if lod == 0:
            # grey stone piers and lintel, standing a little proud
            m.block("stone", mw, u0 - .95, pv0 - .25, .95, pv1 - pv0 + 1.15, 0, .08, STONE)
            m.block("stone", mw, u1, pv0 - .25, .95, pv1 - pv0 + 1.15, 0, .08, STONE)
            m.block("stone", mw, u0 - .95, pv1 + .45, PW + 1.9, .5, 0, .08, STONE)
            # step platform in front
            m.block("stone", mw, u0 - .4, 0, PW + .8, pv0, .05, .55, BASE)
            m.block("stone", mw, u0 - .7, 0, PW + 1.4, pv0 * .5, .55, .95, BASE)
        # recessed dark gates with a glazed transom
        m.panel("door", mw, u0 + .15, pv0, PW - .3, 4.0, -.55, DOOR)
        m.block("stone", mw, pu - .06, pv0, .12, 4.0, -.5, -.2, STONE)
        m.panel("glass", mw, u0 + .15, pv0 + 4.1, PW - .3, pv1 - pv0 - 4.1, -.55, "#42484d")
        for k in range(1, 6):
            m.block("metal_dark", mw, u0 + .15 + k * (PW - .3) / 6 - .02, pv0 + 4.1, .04,
                    pv1 - pv0 - 4.1, -.5, -.42, IRON)
        m.block("metal_dark", mw, u0 + .15, pv0 + 5.3, PW - .3, .06, -.5, -.42, IRON)
        if lod <= 1:
            # two lines of dark lettering on the white wall above the portal
            h1, h2 = .42, .27
            sign_text(m, mw, pu - _text_width(TEXT1, h1) / 2, v0 + 3.72, h1, TEXT1, LETTER, .035)
            sign_text(m, mw, pu - _text_width(TEXT2, h2) / 2, v0 + 4.5, h2, TEXT2, LETTER, .035)
        if lod == 0:
            # Bulgarian flag hanging at the corner
            fu = mw.L - 1.1
            fv = v0 + 4.1
            m.block("metal", mw, fu - .03, fv, .06, .9, 0, .5, "#55565a")       # bracket pole
            for k, fc in enumerate(("#f2f1ea", "#00966e", "#d62612")):
                a0 = (fu - 1.55, fv + .8 - k * .34)
                a1 = (fu - .05, fv + .95 - k * .34)
                m.quad("fabric", mw.at(a0[0], a0[1] - .3, .18), mw.at(a1[0], a1[1] - .3, .3),
                       mw.at(a1[0], a1[1], .3), mw.at(a0[0], a0[1], .18), fc)

    # ---- light wells: dark yard, open to the sky
    if lod == 0:
        for h in holes:
            m.polygon("paving", h, zg - 1.0, color="#8f8a80")
        m.drape("concrete", Polygon(R).buffer(1.0), .15, 2.0, "#a5a094")

    flat_roof(m, _Shim(R, holes, rc), z1, lod, r, parapet=.3, color=rc, details=False)