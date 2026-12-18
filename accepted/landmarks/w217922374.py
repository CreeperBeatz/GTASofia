"""Metro City, бул. Александър Малинов 51 (Mladost, region r4_-1, cell c45_-10).

A 10-storey, ~36 m retail-and-office block completed around 2010 - the big
modern shopping centre of Mladost, wedge-shaped plan (68 x 60 m) with a notch
on the south side. No survey photo exists for it, so the model follows what
the data and the era say: a light grey concrete-panel commercial block, one
continuous dark-glass ribbon per office floor (sill 0.95 m, glass 1.75 m,
thin dark aluminium mullions every ~1.7 m) - but never one mirror: every
ribbon and the shopfront are split into per-bay glass panels, and a few
ribbon bays carry opaque spandrel panels, so the facade reads as assembly.
A fully glazed shopfront floor (4.2 m) sits on a dark base with a dark fascia
band above; a dark sign band with "METRO CITY" lettering names the main
entrance on the first office floor; a tall roof parapet carries the same
lettering on the two street facades - the boulevard one (edge 0, towards
бул. Александър Малинов across the parking) with the main glass entrance and
a wide steel canopy with a fascia, a second entrance on edge 4 (3.4 m from
Медовина st.). Edge 5 is a party wall (blank). Dark bitumen deck with AC
units, exhaust ducts and vents on top.

Params: wall_color, roof_color, accent, levels, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Opening, Wall, rng
from arch.utility import _ccw

WALL = "#c9c6bb"        # light grey concrete panel
BASE = "#4c4f52"        # dark shop-base band
GLASS = "#5a6a73"       # dark reflective glass, office floors
SHOPG = "#46565f"       # shop glazing
MULL = "#34383c"        # mullions, frames, rails
FASC = "#3e4245"        # fascia band above the shops
CANOP = "#585c60"       # entrance canopy steel
LETTER = "#2c3033"      # parapet lettering, dark anthracite
SIGNL = "#d9d6cc"       # lettering on the dark entrance sign band
SPAN = "#b1aea3"        # opaque spandrel panel, a shade under the wall
DECK = "#57544e"        # dark bitumen deck
DECK2 = "#82807a"       # lod-2 deck, brightened like parts.roofs does
CAP = "#5c5f63"         # parapet metal capping

GH = 4.2                # shop floor height, m
SILL = 0.95             # ribbon sill above floor level
RH = 1.75               # ribbon glass height
PAR_H = 1.25            # roof parapet height
BAY = 1.7               # mullion spacing target, m
TEXT = "METRO CITY"

# ---------------------------------------------------- stroke lettering (Latin subset)
GLYPHS = {
    "E": [[(0, 0), (0, .93)], [(0, .93), (.48, .93)], [(0, .465), (.40, .465)], [(0, 0), (.48, 0)]],
    "L": [[(0, .93), (0, 0)], [(0, 0), (.46, 0)]],
    "A": [[(0, 0), (.30, .93), (.60, 0)], [(.135, .34), (.465, .34)]],
    "T": [[(0, .93), (.58, .93)], [(.29, .93), (.29, 0)]],
    "P": [[(0, 0), (0, .93)], [(0, .93), (.40, .93), (.52, .72), (.40, .50), (0, .50)]],
    "Z": [[(0, .93), (.52, .93)], [(.52, .93), (0, 0)], [(0, 0), (.52, 0)]],
    "M": [[(0, 0), (0, .93)], [(0, .93), (.30, .40)], [(.30, .40), (.60, .93)], [(.60, .93), (.60, 0)]],
    "R": [[(0, 0), (0, .93)], [(0, .93), (.40, .93), (.52, .72), (.40, .50), (0, .50)], [(.26, .50), (.56, 0)]],
    "O": [[(.26, 0), (.46, .10), (.54, .30), (.54, .63), (.46, .83), (.26, .93), (.06, .83), (0, .63), (0, .30), (.08, .10), (.26, 0)]],
    "C": [[(.52, .72), (.42, .90), (.24, .93), (.08, .84), (0, .62), (0, .31), (.08, .09), (.24, 0), (.42, .03), (.52, .21)]],
    "I": [[(.06, .93), (.50, .93)], [(.28, .93), (.28, 0)], [(.06, 0), (.50, 0)]],
    "Y": [[(0, .93), (.29, .48)], [(.58, .93), (.29, .48)], [(.29, .48), (.29, 0)]],
}


def _adv(c):
    return .34 if c == " " else .80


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
        for pl in GLYPHS.get(ch, []):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += _adv(ch) * h


# ---------------------------------------------------- facade pieces
def _shopfront(m, w, vg, gh, lod, portal=0.0):
    """Ground floor: dark base, glazed shopfront behind thin mullions, fascia band.
    At lod 0 the glazing is one panel per bay - a single 50 m sheet of glossy glass
    picks up blobby sky reflections that read as missing panels. `portal` opens a
    gap in the fascia band so the entrance canopy can sit proud of it."""
    u0, u1 = .5, w.L - .5
    gv0, gv1 = vg + .35, vg + gh - .8
    if u1 - u0 < 1.5:
        return
    n = max(1, round((u1 - u0) / BAY)); s = (u1 - u0) / n
    if lod:
        m.panel("metal_dark", w, u0, gv0, u1 - u0, gv1 - gv0, -.16, SHOPG)
        for k in range(n + 1):                                    # flat mullion quads, cheap
            m.panel("metal_dark", w, u0 + k * s - .04, gv0, .08, gv1 - gv0, -.03, MULL)
    else:
        for k in range(n):
            m.panel("glass_shop", w, u0 + k * s + .05, gv0, s - .10, gv1 - gv0, -.16, SHOPG)
        for k in range(n + 1):
            m.block("metal_dark", w, u0 + k * s - .04, gv0, .08, gv1 - gv0, -.18, -.02, MULL)
        m.block("metal_dark", w, u0, gv0 - .03, u1 - u0, .10, -.18, -.02, MULL)
        m.block("metal_dark", w, u0, gv1 - .07, u1 - u0, .10, -.18, -.02, MULL)
    m.block("concrete", w, .3, vg, w.L - .6, .35, 0., .07, BASE)
    if portal:
        g0, g1 = w.L / 2 - portal / 2 - .3, w.L / 2 + portal / 2 + .3
        m.block("metal", w, .3, vg + gh - .88, g0 - .3, .82, 0., .13, FASC)
        m.block("metal", w, g1 + .3, vg + gh - .88, w.L - .3 - g1 - .3, .82, 0., .13, FASC)
    else:
        m.block("metal", w, .3, vg + gh - .88, w.L - .6, .82, 0., .13, FASC)


def _ribbon(m, w, vf, lod, r=None):
    """One office-floor ribbon window: recessed glass, mullions, rails.
    At lod 0: per-bay glass panels plus opaque spandrel panels in ~15% of the bays,
    so the long facade never reads as one uniform mirror."""
    u0, u1 = .8, w.L - .8
    if u1 - u0 < 1.5:
        return
    bv = vf + SILL
    n = max(1, round((u1 - u0) / BAY)); s = (u1 - u0) / n
    if lod:
        # calm semi-matte glazing at lod 1: the wide glossy quads of lod 0 pick
        # up cloud blobs from the environment map that read as missing panels
        m.panel("metal_dark", w, u0, bv, u1 - u0, RH, -.17, GLASS)
        for k in range(n + 1):                                    # flat mullion quads, cheap
            m.panel("metal_dark", w, u0 + k * s - .035, bv, .07, RH, -.03, MULL)
        m.panel("metal_dark", w, u0, bv - .035, u1 - u0, .07, -.05, MULL)   # 2 cm behind the mullions
        m.panel("metal_dark", w, u0, bv + RH - .035, u1 - u0, .07, -.05, MULL)
        return
    for k in range(n):
        if r is not None and r.random() < .15:                    # opaque spandrel bay
            m.panel("concrete_panel", w, u0 + k * s + .04, bv, s - .08, RH, -.15, SPAN)
        else:
            m.panel("glass", w, u0 + k * s + .04, bv, s - .08, RH, -.17, GLASS)
    for k in range(n + 1):
        m.block("metal_dark", w, u0 + k * s - .035, bv, .07, RH, -.19, -.03, MULL)
    m.block("metal_dark", w, u0, bv - .035, u1 - u0, .07, -.19, -.03, MULL)
    m.block("metal_dark", w, u0, bv + RH - .035, u1 - u0, .07, -.19, -.03, MULL)


def _entrance(m, w, vg, gh, lod, ew, canopy, big):
    """Glazed portal in the middle of a shopfront wall, with a steel canopy."""
    uc = w.L / 2
    u0, u1 = uc - ew / 2, uc + ew / 2
    if lod:
        p = w.at(uc, vg + gh - .3, canopy / 2 + .15)
        m.box("metal", (p[0], p[1], p[2]), (ew + 1.0, canopy, .2), w.angle, CANOP, bottom=False)
        return
    gv1 = vg + gh - .8
    m.panel("glass_shop", w, u0, vg + .02, ew, gv1 - vg + .02, -.05, SHOPG)
    for uu in (u0, uc - ew / 6, uc + ew / 6, u1):
        m.block("metal_dark", w, uu - .05, vg, .10, gv1 - vg + .04, -.10, .05, MULL)
    m.block("metal_dark", w, u0, gv1 - .06, ew, .10, -.10, .05, MULL)
    for sgn in (-1, 1):                                   # portal frame, proud of the shopfront
        m.block("metal", w, uc + sgn * (ew / 2 + .12) - .14, vg, .28, gh - .85, 0., .20, FASC)
    vcan = vg + gh - .96                                  # canopy caps the portal, in the fascia gap
    p = w.at(uc, vcan, canopy / 2 + .13)
    m.box("metal", (p[0], p[1], p[2]), (ew + 1.2, canopy, .22), w.angle, CANOP, bottom=False)
    p = w.at(uc, vcan - .05, canopy + .10)                       # fascia board under the canopy edge,
    m.box("metal", (p[0], p[1], p[2]), (ew + 1.2, .06, .34), w.angle, CANOP, bottom=False)   # so it does not read as a floating sheet
    for sgn in (-1, 1):                                   # two slim posts at the canopy edge
        a = w.at(uc + sgn * (ew / 2 - .3), vcan - .06, canopy - .3)
        c = w.at(uc + sgn * (ew / 2 - .3), vg + .0, canopy - .3)
        m.tube("metal_dark", [tuple(c), tuple(a)], .07, 6, MULL)


def _roofkit(m, poly, z1, r):
    """AC units, exhaust ducts, vents and a stair/lift house on the deck."""
    x0, y0, x1, y1 = poly.bounds
    pts = []
    for gx in np.linspace(x0 + 6, x1 - 6, 7):
        for gy in np.linspace(y0 + 6, y1 - 6, 6):
            if poly.contains(Point(gx, gy)):
                pts.append((gx, gy))
    r.shuffle(pts)
    for (x, y) in pts[:8]:
        m.box("metal", (x, y, z1 + .55), (1.9, 1.4, 1.1), r.uniform(0, 180), "#9a9c99", bottom=False)
    for (x, y) in pts[8:11]:
        m.box("concrete", (x, y, z1 + .8), (.8, .8, 1.6), 0, "#a9a59c", bottom=False)
    for (x, y) in pts[11:14]:                              # exhaust ducts, taller and thinner
        m.box("metal_dark", (x, y, z1 + 1.15), (.45, .45, 2.3), 0, "#7e8184", bottom=False)
    for (x, y) in pts[14:16]:                              # stair / lift house
        m.box("concrete_panel", (x, y, z1 + 1.5), (5.0, 3.4, 3.0), 0, "#bcb9ae", bottom=False)


def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    vg = zg - z0                                  # shop-floor level in wall coordinates
    lv = int(P.get("levels") or b.levels or 10)
    H = float(P.get("height") or b.height)
    gh = min(GH, (z1 - z0 - 1.0) / lv)            # shop floor, kept inside the building
    uf = (H - gh) / max(1, lv - 1)                # office floor height
    col = P.get("wall_color") or WALL
    deck = P.get("roof_color") or DECK
    E = {e["i"]: e for e in (b.edges or [])}
    # entrance walls: the boulevard facade (edge 0) primary, edge 4 secondary
    bl = [i for i, e in E.items() if "Малинов" in (e.get("road") or "")] or [0]
    i_main, i_sec = bl[0], (4 if 4 in E and 4 not in bl else (2 if 2 in E else None))

    for i in range(len(R)):
        e = E.get(i)
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        if w.L < .05:
            continue
        party = bool(e and e["party"] > .5)
        if lod == 2:
            m.wall("flat", w, color=col)
            continue
        if party:
            m.wall("concrete_panel", w, color=col)
            continue
        openings = [Opening(.5, vg + .35, w.L - 1.0, gh - 1.15, depth=.22)]
        for f in range(1, lv):
            openings.append(Opening(.8, vg + gh + (f - 1) * uf + SILL, w.L - 1.6, RH, depth=.24))
        m.wall("concrete_panel", w, openings, color=col)
        _shopfront(m, w, vg, gh, lod, 10.6 if i == i_main else 0.0)
        for f in range(1, lv):
            _ribbon(m, w, vg + gh + (f - 1) * uf, lod, r)
        if i == i_main:
            _entrance(m, w, vg, gh, lod, 10.0, 4.4, True)
            if not lod:                                    # full-height dark fins framing the portal
                for sgn in (-1, 1):
                    m.block("metal_dark", w, w.L / 2 + sgn * 5.8 - .3, vg, .6, z1 - z0 - vg, 0., .18, FASC)
                # named sign band across the first office floor over the portal,
                # so the entrance is readable from across the boulevard
                vf1, bw = vg + gh, 15.0
                m.block("metal", w, w.L / 2 - bw / 2, vf1 + .05, bw, uf - .35, 0., .08, FASC)
                th = .72
                sign_text(m, w, (w.L - _text_width(TEXT, th)) / 2, vf1 + (uf - .35 - th) / 2 + .05,
                          th, TEXT, SIGNL, .10)
        elif i == i_sec and w.L > 12:
            _entrance(m, w, vg, gh, lod, 5.0, 2.4, False)

    # ---- roof: deck, parapet, lettering on the two street walls
    if lod == 2:
        m.polygon("flat", R, z1, color=DECK2)
        return
    m.polygon("roof_bitumen", R, z1, color=deck)
    t = .15
    ring = np.asarray(R)
    m.sweep("concrete_panel", [(-t, 0.), (-t, PAR_H), (t, PAR_H), (t, 0.)], ring, z1, closed=True, color=col)
    m.sweep("metal_dark", [(-.19, PAR_H - .02), (-.19, PAR_H + .05), (.19, PAR_H + .05), (.19, PAR_H - .02)],
            ring, z1, closed=True, color=CAP)
    for i, h in ((i_main, .95), (i_sec, .75)):
        if i is None or i not in E or E[i]["party"] > .5:
            continue
        j = (i + 1) % len(R)
        wp = Wall(R[i], R[j], z1, z1 + PAR_H)
        if wp.L < _text_width(TEXT, h) + 2:
            continue
        sign_text(m, wp, (wp.L - _text_width(TEXT, h)) / 2, .2, h, TEXT, LETTER, .18)
    if lod == 0:
        _roofkit(m, Polygon(R), z1, r)