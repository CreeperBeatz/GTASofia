# -*- coding: utf-8 -*-
"""Ramada Sofia hotel, bul. "Hristo Botev" / Maria Louiza side.

A 1970s brutalist hotel: a 4-storey concrete podium (data height 14.9 m) with an
18-storey slab tower (part w519109583, 52.7 m) rising from its western half, the
tower's west face flush with the podium's west edge. Ribbon glazing between
concrete spandrels on every floor, continuous around all four sides - the whole
building reads as horizontal bands of glass and sun-faded warm concrete.

The entrance is on the east face (edge 6, the wall closest to the road): a
recessed 8 m glass portal under a thin concrete canopy on two steel columns,
white RAMADA letters on a fascia above it. The same letters stand on a fascia
band in front of the tower parapet on the longest east face, facing the plaza.

No reference photo exists for this building; the palette follows the district's
faded-concrete look (docs/SOFIA.md). Geometry from the cadastre ring.
"""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _ccw, walls, _tint, _deck

# ------------------------------------------------------------------ palette (faded, muted)
C_CONC = "#b0a99b"       # warm sun-faded concrete, podium + tower
C_CONC_D = "#8f887a"     # shaded concrete: plinth, bulkhead
C_BAND = "#7e7869"       # ribbon frame, mullions
C_DECK = "#75726a"       # roof deck: faded grey like the district's roofs, not chocolate
C_GLASS = "#3a4a54"      # hotel glass: dark, slightly warm
C_PLINTH = "#87816f"     # ground-floor band
C_SIGN = "#e9e7df"       # RAMADA letters, off-white

POD_H = 14.9             # podium roof = tower base (data height)
POD_LV = 4               # podium storeys
TWR_LV = 18              # tower storeys (part w519109583)

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "A": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "D": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.55, .7)), ((.55, .7), (.55, .23)), ((.55, .23), (.4, 0)), ((0, 0), (.4, 0))],
    "M": [((0, 0), (0, .93)), ((0, .93), (.295, .30)), ((.295, .30), (.59, .93)), ((.59, .93), (.59, 0))],
    "R": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5)), ((.28, .5), (.58, 0))],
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
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h


# ------------------------------------------------------------------ facade helpers
def _bands(m, w, lod, r, vg, lv, fh, inset=.3, sill=.95, head=.5):
    """Ribbon glazing: one recessed band per floor, cut as an opening, glass 7 cm back,
    thin dark mullions near the reveal face at lod 0, dark shadow line under each band.
    vg = ground floor line in wall coordinates (0 for walls that start at the ground line)."""
    ops = []
    for f in range(lv):
        v0 = vg + f * fh + sill
        vh = fh - sill - head
        if v0 + vh > w.H - .25 or vh < .6:
            continue
        ops.append(Opening(inset, v0, w.L - 2 * inset, vh, .12))
    ops = m.wall("concrete_panel" if lod == 0 else "flat", w, ops, color=P_COL)
    for o in ops:
        # "pvc", not "glass": the env probe on glass turned ~2 bays in 5 into white
        # blocks (read as broken windows). Tinted pvc keeps the ribbon clean; the
        # irregularity comes from a few drawn blinds instead.
        m.panel("pvc", w, o.u, o.v, o.w, o.h, -.07, _tint(C_GLASS, 1.0))
        if lod == 0 and o.w > 1.4:
            nb = max(1, round(o.w / 1.7))
            for k in range(1, nb):
                u = o.u + k * o.w / nb
                m.block("metal_dark", w, u - .04, o.v, .08, o.h, -.05, -.015, C_BAND)
            for k in range(nb):
                if r.random() < .22:
                    m.panel("pvc", w, o.u + k * o.w / nb + .03, o.v + .05, o.w / nb - .06,
                            o.h - .1, -.06, _tint(C_GLASS, r.choice((1.35, 1.6, .8))))
            m.panel("concrete", w, o.u, o.v - .13, o.w, .13, .03, _tint(P_COL, .8))
    return ops


def _portal(m, w, lod, r, zg, z0, extra=()):
    """Entrance: recessed glass storefront in an 8 m opening, canopy on two columns,
    RAMADA letters on a fascia above, a step and bollards in front.
    extra = further openings of the same wall (upper-floor ribbons), cut in one pass."""
    pw = min(8.0, w.L - 4)
    u0 = (w.L - pw) / 2
    vg = zg - z0
    ops = [Opening(u0, vg, pw, 3.55, .15)] + list(extra)
    m.wall("concrete_panel" if lod == 0 else "flat", w, ops, color=P_COL)
    m.panel("glass", w, u0, vg, pw, 3.55, -.08, "#2e3d46")
    if lod == 0:
        for k in range(1, 4):                                   # door mullions
            u = u0 + k * pw / 4
            m.block("metal_dark", w, u - .04, vg, .08, 3.55, -.08, -.02, "#3a3a38")
        m.block("metal_dark", w, u0, vg + 2.55, pw, .08, -.08, -.02, "#3a3a38")   # transom
        for k in range(2):                                      # door-leaf hints
            m.panel("glass_shop", w, u0 + pw / 4 + k * pw / 2 - .7, vg + .1, 1.4, 2.4, -.05, "#2a3540")
    # canopy: thin slab 3.4 m out, on two steel columns
    cw = pw + 2.4
    cu0, cu1 = (w.L - cw) / 2, (w.L + cw) / 2
    ring = [tuple(w.at(u, 0, 0)[:2]) for u in (cu0, cu1)]
    ring += [tuple(w.at(u, 0, 3.4)[:2]) for u in (cu1, cu0)]
    m.prism("concrete", _ccw(ring), zg + 4.35, zg + 4.62, [], color="#a8a196", top_mat="concrete", top_color="#b5aea2", bottom=True)
    for s in (.18, .82):
        p = w.at(cu0 + (cu1 - cu0) * s, 0, 3.0)
        m.tube("metal_dark", [(p[0], p[1], zg), (p[0], p[1], zg + 4.35)], .09, 6, "#3f4245")
    # fascia + letters above the canopy: a solid band standing 6-16 cm off the wall
    fu0, fu1 = u0 - 2.0, u0 + pw + 2.0
    sw = Wall(w.at(fu0, 0, .1)[:2], w.at(fu1, 0, .1)[:2], zg + 4.75, zg + 6.15)
    m.block("concrete_panel", sw, 0, 0, sw.L, 1.4, -.04, .06, _tint(P_COL, 1.04))
    tw = _text_width("RAMADA", 1.05)
    sign_text(m, sw, (sw.L - tw) / 2, .22, 1.05, "RAMADA", C_SIGN, .09)
    if lod == 0:
        # step and bollards in front of the portal (step starts 5 cm clear of the wall face)
        c = w.at(w.L / 2, 0, .85)
        m.box("concrete", (c[0], c[1], zg + .09), (cw, 1.6, .18), w.angle, "#a19d93")
        for s in (.1, .3, .5, .7, .9):
            p = w.at(cu0 + (cu1 - cu0) * s, 0, 1.5)
            m.tube("metal_dark", [(p[0], p[1], zg), (p[0], p[1], zg + .8)], .07, 6, "#3f4245")


def _roofscape(m, w, lod, col):
    """RAMADA letters on a fascia band standing in front of the tower parapet
    (25 cm clear of the ring line so the parapet cap never shares a plane)."""
    bw = min(16.0, w.L - 6)
    u0 = (w.L - bw) / 2
    sw = Wall(w.at(0, 0, .25)[:2], w.at(w.L, 0, .25)[:2], w.z1 - .15, w.z1 + 1.85)
    m.block("concrete_panel", sw, u0, .0, bw, 2.0, -.05, .05, _tint(col, 1.03))
    tw = _text_width("RAMADA", 1.4)
    sign_text(m, sw, (w.L - tw) / 2, .3, 1.4, "RAMADA", C_SIGN, .08)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    global P_COL
    zg, z0 = b.zg, b.z0
    P_COL = P.get("wall_color") or C_CONC
    col = P_COL
    ring = _ccw(b["ring"])
    tp = [p for p in b["parts"] if p["id"] == "w519109583"]
    twr = _ccw(tp[0]["ring"]) if tp else []
    pod_top = zg + POD_H
    twr_top = zg + (tp[0]["height"] if tp else 52.7)

    if lod >= 2:
        # distance silhouette: two flat prisms, no detail
        m.prism("flat", ring, z0, pod_top, [], color=col, top_mat="flat", top_color=C_DECK)
        if twr:
            m.prism("flat", twr, pod_top, twr_top, [], color=_tint(col, .96), top_mat="flat", top_color=C_DECK)
        m.cover(b["id"])
        return

    # ---------------- podium: 4 storeys of ribbon glazing ----------------
    E = {e["i"]: e for e in b.get("edges") or []}
    ws = walls(ring, [], z0, pod_top)
    ent = None
    for i, (e, w) in enumerate(ws):
        if w.L > 10 and float(np.dot(w.n, (.975, .223))) > .9:
            rd = E.get(i, {}).get("road_dist")
            rd = 99 if rd is None else rd
            if ent is None or rd < ent[0]:
                ent = (rd, i, w)
    fh = POD_H / POD_LV
    for i, (e, w) in enumerate(ws):
        if w.L < 1.2:
            continue
        if ent is not None and i == ent[1]:
            # upper floors keep the ribbon rhythm; cut together with the portal in one wall pass
            ops = []
            for f in range(1, POD_LV):
                v0 = zg - z0 + f * fh + .95
                vh = fh - 1.45
                if v0 + vh > w.H - .25:
                    continue
                ops.append(Opening(.3, v0, w.L - .6, vh, .12))
            _portal(m, w, lod, r, zg, z0, ops)
            for o in ops:
                m.panel("pvc", w, o.u, o.v, o.w, o.h, -.07, _tint(C_GLASS, 1.0))
                if lod == 0:
                    nb = max(1, round(o.w / 1.7))
                    for k in range(1, nb):
                        m.block("metal_dark", w, o.u + k * o.w / nb - .04, o.v, .08, o.h, -.05, -.015, C_BAND)
                    for k in range(nb):
                        if r.random() < .22:
                            m.panel("pvc", w, o.u + k * o.w / nb + .03, o.v + .05, o.w / nb - .06,
                                    o.h - .1, -.06, _tint(C_GLASS, r.choice((1.35, 1.6, .8))))
                    m.panel("concrete", w, o.u, o.v - .13, o.w, .13, .03, _tint(col, .8))
            continue
        ops = _bands(m, w, lod, r, zg - z0, POD_LV, fh)
        if lod == 0 and w.L > 4:
            # plinth band and a little weathering on the longer walls
            m.panel("concrete", w, 0, 0, w.L, zg - z0 + .55, .03, C_PLINTH)
            if r.random() < .5:
                pw = r.uniform(1.5, 3.0)
                m.panel("concrete_panel", w, r.uniform(.4, max(.5, w.L - pw - .4)), r.uniform(zg - z0 + .7, max(zg - z0 + .8, pod_top - z0 - 2.6)), pw, r.uniform(.8, 1.2), .02, _tint(col, r.choice([.9, .95, 1.05])))

    # ---------------- tower: 18 storeys of ribbon glazing ----------------
    if twr:
        tfh = (twr_top - pod_top) / TWR_LV
        tws = walls(twr, [], pod_top, twr_top)
        sign_wall = None
        for e, w in tws:
            if w.L < 1.2:
                continue
            _bands(m, w, lod, r, 0.0, TWR_LV, tfh, inset=.45, sill=.62, head=.45)
            if sign_wall is None or (float(np.dot(w.n, (.974, .221))) > .9 and w.L > sign_wall.L):
                sign_wall = w if float(np.dot(w.n, (.974, .221))) > .9 else sign_wall
        _deck(m, twr, [], twr_top, lod, r, C_DECK, wall=col, parapet=.9)
        # stair bulkhead + vent near the middle of the roof, aligned with the long facade
        if lod == 0:
            w6 = max(tws, key=lambda t: t[1].L)[1]
            c = np.mean(np.array(twr), axis=0)
            m.box("concrete", (c[0], c[1] + 6.0, twr_top + 1.2), (3.6, 5.6, 2.4), w6.angle, "#8f887a")
            m.box("metal", (c[0] + 2.6, c[1] + 10.5, twr_top + .35), (.9, .9, .7), w6.angle, "#8d9094")
        # RAMADA sign on the parapet, facing ENE over the plaza
        if sign_wall is not None:
            _roofscape(m, sign_wall, lod, col)

    # ---------------- podium roof where the tower does not cover it ----------------
    _deck(m, ring, [], pod_top, lod, r, C_DECK, wall=col, parapet=.5)

    m.cover(b["id"])