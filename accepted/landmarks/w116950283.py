"""Район Красно село (town hall, amenity=townhall, Столична община): the four-storey
zigzag office block on the service roads behind blk. 76 - the address says бул. Цар
Борис III but the building itself sits ~140 m south of the boulevard, in its own block.

Look: renovated civic office - warm faded plaster (#cfc8b8) on a stone plinth, a regular
grid of white PVC windows (taller ones on the ground floor), thin string courses between
the four 3.08 m storeys, a cornice under the parapet, AC units under some windows, a
modern glass entrance with steel canopy on the long south facade (data: edge 17, at 6.3 m),
a dark-blue plate "РАЙОН КРАСНО СЕЛО" in white stroke lettering above it, a flag pole with
the Bulgarian tricolour in front, concrete paving along the facade, flat roof with a
stair bulkhead.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Opening, ground
from arch.utility import _ccw, walls, same, _weather, _Shim
from parts.windows import window, GLASS
from parts.entrances import entrance
from parts.roofs import flat_roof

WALL = "#cfc8b8"        # warm sun-faded plaster
PLINTH = "#a29a8c"      # stone base
STRIP = "#b3aea3"       # string courses / cornice
ROOF = "#7a7973"
SIGN_BG = "#2e4257"     # dark blue plate
SIGN_TX = "#ece9df"     # off-white lettering
FLAG = ("#dedcd4", "#3a7d54", "#a84438")   # white, green, red - muted


# ------------------------------------------------------------------ stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height; any diagonal works.
GLYPHS = {
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Й": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((.045, .03), (.545, .90)),
          ((.17, 1.02), (.295, .96)), ((.295, .96), (.42, 1.02))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the wall from a to b (wall uv, metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h


def name_sign(m, w, uc, v, text):
    """Dark-blue plate with white stroke lettering, standing 10 cm off the wall."""
    h = .30
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .28
    m.block("plastic", w, u0, v, tw + .56, .62, .02, .10, SIGN_BG)
    sign_text(m, w, uc - tw / 2, v + .14, h, text, SIGN_TX, .125)
    return u0, u0 + tw + .56


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    levels = max(1, int(P.get("levels") or b.get("levels") or 4))
    st = (z1 - zg) / levels          # 3.075 m
    v0 = zg - z0                     # ground floor line in wall coords

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    ent = next((e for e in b.get("entrances") or [] if e.get("kind") == "yes"), None)
    ew = None
    if ent is not None:
        i = ent.get("edge", -1)
        if 0 <= i < len(ring):
            for _e, w in ws:
                if np.allclose(w.p, ring[i], atol=1e-6) and np.allclose(w.q, ring[(i + 1) % len(ring)], atol=1e-6):
                    ew = w; break
    eu = float(ent.get("at") or (ew.L / 2 if ew else 0))
    TEXT = "РАЙОН КРАСНО СЕЛО"
    su0, su1 = (eu - _text_width(TEXT, .30) / 2 - .28, eu + _text_width(TEXT, .30) / 2 + .28) if ew else (0, 0)

    for i, (e0, w) in enumerate(ws):
        if w.L < .4: continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        ops, wins = [], []
        if not party and w.L >= 1.2:
            n = max(1, round(w.L / 3.3)); s = w.L / n
            for f in range(levels):
                if f == 0: vv, ww, wh = v0 + .8, min(1.75, s - .5), 1.95
                else:      vv, ww, wh = v0 + f * st + .9, min(1.55, s - .5), 1.55
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if f == 0 and ew is not None and same(w, ew):
                        if u - .25 < eu + 1.35 and u + ww + .25 > eu - 1.35: continue   # door zone
                    wins.append((u, vv, ww, wh, f))
                    if lod == 0: ops.append(Opening(u, vv, ww, wh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, vv, ww, wh, _f) in wins:
            if lod == 0: window(m, w, u, vv, ww, wh, 0, "white", r)
            else: m.panel("glass", w, u, vv, ww, wh, .02, GLASS)
        if lod == 0:
            # stone plinth (kept clear of the entrance)
            if ew is not None and same(w, ew):
                m.block("stone", w, 0, 0, max(0, eu - 1.35), v0 + .30, 0, .045, PLINTH)
                if w.L > eu + 1.35: m.block("stone", w, eu + 1.35, 0, w.L - eu - 1.35, v0 + .30, 0, .045, PLINTH)
            elif w.L >= 1.2:
                m.block("stone", w, 0, 0, w.L, v0 + .30, 0, .045, PLINTH)
            # string courses between storeys (gap where the name sign sits)
            for f in range(1, levels):
                zf = v0 + f * st
                if f == 1 and ew is not None and same(w, ew):
                    if su0 - .15 > .1: m.block("concrete", w, 0, zf - .07, su0 - .15, .14, 0, .06, STRIP)
                    if w.L - (su1 + .15) > .1: m.block("concrete", w, su1 + .15, zf - .07, w.L - su1 - .15, .14, 0, .06, STRIP)
                else:
                    m.block("concrete", w, 0, zf - .07, w.L, .14, 0, .06, STRIP)
            # cornice under the eaves
            m.block("concrete", w, 0, w.H - .42, w.L, .16, 0, .07, "#c4bfb4")
            # AC units under some upper-floor windows
            for (u, vv, ww, wh, f) in wins:
                if f >= 1 and r.random() < .22:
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
        entrance(m, ew, eu, v0, 0 if lod == 0 else 1, "modern", r)
        if lod == 0:
            name_sign(m, ew, eu, v0 + 2.62, TEXT)
            # flag pole with the Bulgarian tricolour, in front of the facade
            L = ew.L
            tx, ty = (ew.q[0] - ew.p[0]) / L, (ew.q[1] - ew.p[1]) / L
            pt = ew.at(eu + 6.5, 0, 3.2)
            z = ground(pt[0], pt[1])
            m.tube("metal", [(pt[0], pt[1], z), (pt[0], pt[1], z + 7.2)], .045, 8, "#9a9da0")
            fx, fy = pt[0] + tx * .07, pt[1] + ty * .07
            ex, ey = pt[0] + tx * 1.57, pt[1] + ty * 1.57
            for k, c in enumerate(FLAG):
                zt, zb = z + 7.15 - k * .30, z + 6.85 - k * .30
                m.quad("flat", (fx, fy, zt), (ex, ey, zt), (ex, ey, zb), (fx, fy, zb), c)          # front
                m.quad("flat", (ex, ey, zt), (fx, fy, zt), (fx, fy, zb), (ex, ey, zb), c)          # back


    # concrete apron all round: the building stands on a yard, not on raw grass
    if lod == 0:
        m.drape("concrete", Polygon(ring).buffer(.9), .04, 2.0, "#9b968b")

    # flat roof with parapet, stair bulkhead, vents
    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.5, color=rc, details=False)
    if lod == 0:
        p = Polygon(ring).representative_point()
        aw = max(ws, key=lambda t: t[1].L)[1]
        tx, ty = math.cos(math.radians(aw.angle)), math.sin(math.radians(aw.angle))
        m.box("plaster", (p.x, p.y, z1 + 1.15), (3.6, 2.6, 2.3), aw.angle, "#b3afa6")
        for s in (-1, 1):
            vx, vy = p.x - s * 4.5 * aw.n[1], p.y + s * 4.5 * aw.n[0]
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .6)], .13, 8, "#7c7970")
        # roof-top AC group and a row of vent stacks, as on renovated office blocks
        m.box("metal", (p.x + tx * 7.0, p.y + ty * 7.0, z1 + .5), (1.8, 1.2, 1.0), aw.angle, "#b9b6ae")
        m.box("metal_dark", (p.x + tx * 7.0, p.y + ty * 7.0, z1 + 1.03), (1.5, .9, .06), aw.angle, "#8f8d85")
        for k in range(3):
            vx, vy = p.x - tx * (3.6 + k * .9), p.y - ty * (3.6 + k * .9)
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .5)], .1, 8, "#7c7970")
        m.tube("metal", [(p.x + 6, p.y - 3, z1), (p.x + 6, p.y - 3, z1 + 2.6)], .03, 5, "#77746c")