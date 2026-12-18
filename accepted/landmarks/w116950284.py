"""Колеж по мениджмънт (management college, landuse=education) on бул. Цар Борис III, Krasno
Selo: a four-storey zigzag institutional block of the early 1980s following its 14-point
outline - sun-faded warm plaster over a grey ground-floor band, a regular grid of white
PVC windows (taller and sill-less on the ground floor), thin string courses between the
four 3.08 m storeys, a cornice under the parapet, AC units under some upper windows.

The main entrance (data: edge 6, at 0.0 m, i.e. the SW end of the long south-east facade
toward the boulevard) gets a concrete portal and canopy with the name plate
"КОЛЕЖ ПО МЕНИДЖМъНТ" in stroke lettering above; flat roof with parapet, stair bulkhead
and vents.  Ground is exactly at floor level, so no steps.

Params: wall_color, roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening, Wall, ground
from arch.utility import _ccw, walls, same, _weather, _Shim
from parts.windows import window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#c9c0ab"                      # sun-faded warm plaster
GF = "#9a9184"                        # greyer ground-floor band
PLINTH = "#8f887c"                    # stone base
STRIP = "#b6b0a4"                     # string courses / cornice
ROOF = "#7a7973"
SIGN_BG = "#2e4257"                   # dark-blue name plate
SIGN_TX = "#ece9df"

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "Д": [((.1, .93), (.48, .93)), ((.1, .93), (.02, 0)), ((.48, .93), (.56, 0)),
          ((0, 0), (.58, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "Ж": [((.29, 0), (.29, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93)),
          ((0, .93), (.29, .5)), ((.29, .5), (.58, .93)), ((0, 0), (.29, .5)), ((.29, .5), (.58, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .4)), ((.33, .4), (.66, .93))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "П": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.58, .93))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((0, .46), (.4, .46)),
          ((.4, .46), (.4, 0)), ((0, 0), (.4, 0)), ((.62, 0), (.62, .93))],
}
ADV = .74
TEXT = "КОЛЕЖ ПО МЕНИДЖМЪНТ"


def _text_width(s, h):
    return sum((.36 if c == " " else ADV) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def name_sign(m, w, uc, v, text):
    """Dark-blue plate with off-white stroke lettering, standing 10 cm off the wall."""
    h = .34
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .30
    m.block("plastic", w, u0, v, tw + .60, .66, .02, .12, SIGN_BG)
    x = uc - tw / 2
    for ch in text:
        if ch == " ":
            x += .36 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + .16 + a[1] * h), (x + b[0] * h, v + .16 + b[1] * h), .13 * h, .14, SIGN_TX)
        x += ADV * h
    return u0, u0 + tw + .60


def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    levels = max(1, int(P.get("levels") or b.get("levels") or 4))
    st = (z1 - zg) / levels
    v0 = zg - z0

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    ent = next((e for e in b.get("entrances") or [] if e.get("kind") == "main"), None)
    ew = None
    if ent is not None:
        i = ent.get("edge", -1)
        if 0 <= i < len(ring):
            for _e, w in ws:
                if same(w, Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)):
                    ew = w; break
    eu = float(ent.get("at") or 0) + 3.0 if ew else 0.0       # a portal + name plate fit just inside the corner
    h_b = .34
    su0, su1 = (eu - _text_width(TEXT, h_b) / 2 - .30, eu + _text_width(TEXT, h_b) / 2 + .30) if ew else (0, 0)

    for i, (e0, w) in enumerate(ws):
        if w.L < .4: continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        ops, wins = [], []
        if not party and w.L >= 1.2:
            n = max(1, round(w.L / 3.3)); s = w.L / n
            for f in range(levels):
                if f == 0: vv, ww, wh = v0 + .80, min(1.70, s - .6), 1.95
                else:      vv, ww, wh = v0 + f * st + .95, min(1.50, s - .6), 1.55
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if f == 0 and ew is not None and same(w, ew):
                        if u - .3 < eu + 1.75 and u + ww + .3 > eu - 1.75: continue   # portal zone
                    if f == 1 and ew is not None and same(w, ew):
                        if u - .1 < su1 and u + ww + .1 > su0: continue               # sign spandrel
                    style = "white" if r.random() < .82 else r.choice(["brown", "dark", "old"])
                    wins.append((u, vv, ww, wh, f, style))
                    if lod == 0: ops.append(Opening(u, vv, ww, wh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, vv, ww, wh, _f, style) in wins:
            if lod == 0: window(m, w, u, vv, ww, wh, 0, style, r)
            else: m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        if lod == 0:
            # grey ground-floor band + stone plinth (clear of the portal)
            if ew is not None and same(w, ew):
                m.block("plaster", w, 0, 0, max(0, eu - 1.75), v0 + .90, 0, .035, GF)
                if w.L > eu + 1.75: m.block("plaster", w, eu + 1.75, 0, w.L - eu - 1.75, v0 + .90, 0, .035, GF)
                m.block("stone", w, 0, 0, max(0, eu - 1.75), .30, .035, .06, PLINTH)
                if w.L > eu + 1.75: m.block("stone", w, eu + 1.75, 0, w.L - eu - 1.75, .30, .035, .06, PLINTH)
            elif w.L >= 1.2:
                m.block("plaster", w, 0, 0, w.L, v0 + .75, 0, .035, GF)
                m.block("stone", w, 0, 0, w.L, .30, .035, .06, PLINTH)
            # string courses between storeys (gap where the name plate sits)
            for f in range(1, levels):
                zf = v0 + f * st
                if f == 1 and ew is not None and same(w, ew):
                    if su0 - .15 > .1: m.block("concrete", w, 0, zf - .09, su0 - .15, .18, 0, .08, STRIP)
                    if w.L - (su1 + .15) > .1: m.block("concrete", w, su1 + .15, zf - .09, w.L - su1 - .15, .18, 0, .08, STRIP)
                else:
                    m.block("concrete", w, 0, zf - .09, w.L, .18, 0, .08, STRIP)
            # cornice under the eaves
            m.block("concrete", w, 0, w.H - .42, w.L, .16, 0, .07, "#c4bfb4")
            # AC units under some upper-floor windows
            for (u, vv, ww, wh, f, _s) in wins:
                if f >= 1 and r.random() < .20:
                    uc = u + ww / 2
                    m.block("metal", w, uc - .325, vv - .52, .65, .40, .04, .30, "#c9c6bd")
                    m.panel("metal_dark", w, uc - .26, vv - .46, .52, .26, .325, "#8f8d85")
            # downpipe near one end
            if w.L > 3 and r.random() < .4:
                up = r.choice([.14, w.L - .23])
                m.block("metal", w, up, 0, .09, w.H - .5, .03, .13, "#8e8b83")
            _weather(m, w, r, wc, zg, tuple(ops))

    # entrance + name sign on the main facade
    if ew is not None:
        m.block("concrete", ew, eu - 1.75, v0, 3.5, 3.30, 0, .14, "#a09a8f")       # portal frame, one tone down
        m.block("concrete", ew, eu - 1.95, v0 + 3.30, 3.9, .16, 0, .95, "#a9a49a")  # canopy slab over the door
        m.block("concrete", ew, eu - 1.75, v0 + 3.14, 3.5, .16, 0, .16, "#8f8a80")  # shadow line under it
        entrance(m, ew, eu, v0, 0 if lod == 0 else 1, "panel", r)
        if lod == 0:
            for s in (-1, 1):                                    # wall lamps flanking the portal
                m.block("lamp", ew, eu + s * 2.15 - .09, v0 + 2.55, .18, .34, 0, .14, "#55504a")
        name_sign(m, ew, eu, v0 + 3.55, TEXT)

    # flat roof with parapet, stair bulkhead, vents
    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.5, color=rc, details=False)
    if lod == 0:
        p = Polygon(ring).representative_point()
        aw = max(ws, key=lambda t: t[1].L)[1]
        m.box("plaster", (p.x, p.y, z1 + 1.15), (3.6, 2.6, 2.3), aw.angle, "#b3afa6")
        for s in (-1, 1):
            vx, vy = p.x - s * 4.5 * aw.n[1], p.y + s * 4.5 * aw.n[0]
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .6)], .13, 8, "#7c7970")