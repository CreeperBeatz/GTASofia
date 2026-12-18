"""Лагера Тюлип Бутик (Krasno selo, addr 41Б, Добротица Деспот): a 1970s six-storey
plastered residential slab - 46.2 x 24.5 m skewed rectangle, 19.4 m to a flat roof -
renovated as a boutique hotel.

Look: warm sun-faded plaster, taller ground storey with dark shopfront glazing facing
the street, a dark steel portal + glass door + steel canopy at the centre, the name
"ЛАГЕРА ТЮЛИП БУТИК" in deep-red stroke letters on the plaster above the canopy, a
white "41Б" plate, open balconies in two vertical stacks on street and back plus
scattered glazed ones, a concrete string course at the ground/upper-floor line, an
adaptive concrete plinth (the ground slopes 2.45 -> 4.0 m under it), AC units under
some sills, satellite dishes on the back, flat roof with parapet, a stair bulkhead
over the entrance side, vents and an antenna.

Params: wall_color, accent (sign letters), roof_color, height, levels,
        balcony ("open" "glazed" "mixed" "none")."""
import math
from ks import Opening, ground, rng
from arch.utility import _ccw, walls, same, _tint, _Shim, _weather
from parts.windows import window, GLASS
from parts.balconies import balcony
from parts.entrances import entrance
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe, satellite, vent, wall_lamp

NAME = "ЛАГЕРА ТЮЛИП БУТИК"
WALL = "#cdc2aa"        # sun-faded beige plaster (deeper than white: sits with the taupe neighbours)
PLINTH = "#a29b8d"      # dusty concrete plinth
COURSE = "#c2baa9"      # string course between ground and upper floors
PORTAL = "#3b3f43"      # dark steel entrance portal
SIGN = "#93312a"        # deep muted red letters
ROOF = "#716c64"        # weathered bitumen grey-brown (aerial views: neighbours' roofs read dark)
FASCIA = "#4b463e"      # dark sign board above the entrance
GFPNT = "#5d574d"       # dark painted ground storey, shopfront look (photo 126)
PLATE = "#e9e6da"
INK = "#33342f"
GFH = 3.8               # ground-storey height, m (taller than the flats above)


# ------------------------------------------------------------------ stroke lettering
_GL = {}


def _init_glyphs():
    """Block-stroke Cyrillic: (advance width in h, segments (x0,y0,x1,y1) in h units)."""
    X0, X1, XW = .07, .59, .68
    YB, YM, YT = .05, .49, .93
    H = lambda y, a=X0, b=X1: (a, y, b, y)
    V = lambda x, a, b: (x, a, x, b)
    _GL.update({
        "Л": (.59, [H(YT), (X0, 0, X0 + .17, YT), V(X1, 0, YT)]),
        "А": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .30, X1, .30)]),
        "Г": (.59, [H(YT), V(X0, 0, YT)]),
        "Е": (.59, [H(YT), V(X0, 0, YT), H(YM), H(YB)]),
        "Р": (.59, [V(X0, 0, YT), H(YT), V(X1, YM, YT), H(YM)]),
        "Т": (.59, [H(YT), V(.33, 0, YT)]),
        "Ю": (.75, [V(X0, 0, YT), V(XW, 0, YT), (X0, YM, XW, YM)]),
        "И": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .10, X1, .90)]),
        "П": (.59, [V(X0, 0, YT), V(X1, 0, YT), H(YT)]),
        "Б": (.59, [H(YT), V(X0, 0, YT), H(YM), V(X1, 0, YM)]),
        "У": (.59, [(X0 + .01, YT, .34, .40), (X1 - .01, YT, .34, .40), V(.34, .02, .42),
                    (.04, .74, .46, .74)]),
        "К": (.59, [V(X0, 0, YT), (X0, .49, X1, .93), (X0, .49, X1, .05)]),
        "4": (.59, [V(X0, .45, YT), V(X1, .05, YT), (X0, .45, X1, .45)]),
        "1": (.38, [V(.31, 0, YT), (.07, .72, .31, .93)]),
    })


_init_glyphs()


def _rect(x0, y0, x1, y1, t):
    """Corners (CCW in wall u-v) of a bar x0,y0 -> x1,y1, thickness t, ends extended t/2."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    ax, ay = x0 - ex, y0 - ey; bx, by = x1 + ex, y1 + ey
    return [(ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)]


def _bar(m, w, cs, n0, n1, color):
    """Solid bar from CCW corners cs (wall-local u,v), n0..n1 outwards; block() winding."""
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad("plastic", K[0][1], K[1][1], K[2][1], K[3][1], color)     # front
    m.quad("plastic", K[3][1], K[2][1], K[2][0], K[3][0], color)     # d-c edge
    m.quad("plastic", K[0][0], K[1][0], K[1][1], K[0][1], color)     # a-b edge
    m.quad("plastic", K[0][0], K[0][1], K[3][1], K[3][0], color)     # a-d edge
    m.quad("plastic", K[1][1], K[1][0], K[2][0], K[2][1], color)     # b-c edge


def sign_width(s, h):
    x = 0.0
    for ch in s:
        x += .40 * h if ch == " " else (_GL[ch][0] + .21) * h
    return x


def sign_text(m, w, u, v, h, s, color, n0=.03, n1=.085, lod=0):
    """Stroke-letter text on a wall; lod 1 = one block per letter."""
    t = .17 * h
    x = u
    for ch in s:
        if ch == " ":
            x += .40 * h; continue
        gw, segs = _GL[ch]
        if lod:
            cs = [c for sg in segs for c in _rect(x + sg[0] * h, v + sg[1] * h,
                                                  x + sg[2] * h, v + sg[3] * h, t)]
            xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
            m.block("plastic", w, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), n0, n1, color)
        else:
            for x0, y0, x1, y1 in segs:
                _bar(m, w, _rect(x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t), n0, n1, color)
        x += (gw + .21) * h
    return x - u


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    levels = int(P.get("levels") or b.levels or 6)
    wc = P.get("wall_color") or WALL
    ac = P.get("accent") or SIGN
    rc = P.get("roof_color") or ROOF
    bkind = P.get("balcony") or "mixed"
    FLV = zg - z0; H = z1 - z0
    storey = max(2.55, (H - FLV - GFH) / max(1, levels - 1))
    flr = [FLV + GFH + k * storey for k in range(levels - 1)]      # floor levels above the ground floor

    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    me = b.main_edge()
    street = ws[me["i"]][1] if me["i"] < len(ws) else None
    back = max((w for _e, w in ws if street is None or not same(w, street)), key=lambda w: w.L)

    for wi, (e, w) in enumerate(ws):
        if w.L < 1.2:
            m.wall("flat" if lod else "plaster", w, color=wc); continue
        is_street = street is not None and same(w, street)
        is_back = back is not None and same(w, back)
        n = max(1, round(w.L / 3.2)); pitch = w.L / n
        u_c = w.L / 2
        stack = ({3, n - 4} if (is_street or is_back) and bkind != "none" and n >= 9 else set())
        # ---- openings and what fills them
        ops, fills = [], []
        gww, ghh, gsv = (1.6, 2.5, .6) if is_street else (1.5, 1.9, .8)
        for k in range(n):
            cu = (k + .5) * pitch
            if is_street and abs(cu - u_c) < 1.78: continue                 # door zone
            ops.append(Opening(cu - gww / 2, FLV + gsv, gww, ghh, .16))
            fills.append((cu - gww / 2, FLV + gsv, gww, ghh, "g", 0, k))
        for f in range(1, levels):
            for k in range(n):
                cu = (k + .5) * pitch
                if k in stack:
                    ops.append(Opening(cu - .775, flr[f - 1] + .06, 1.55, 2.5, .16))
                    fills.append((cu - .775, flr[f - 1] + .06, 1.55, 2.5, "d", f, k))
                else:
                    ops.append(Opening(cu - .775, flr[f - 1] + .95, 1.55, 1.7, .16))
                    fills.append((cu - .775, flr[f - 1] + .95, 1.55, 1.7, "w", f, k))
        if is_street and w.L > 8:
            ops.append(Opening(u_c - 1.5, FLV, 3.0, 2.62, .16))             # entrance
        m.wall("plaster" if lod == 0 else "flat", w, ops if lod == 0 else [], wc)

        # ---- plinth (adaptive: the ground under the walls slopes 2.45 -> 4.0 m)
        gp = ground(*w.at(w.L / 2, 0)[:2])
        vpt = min(max(gp - z0 + .45, .35), 2.35)
        if is_street and w.L > 8:
            m.block("concrete", w, 0, 0, u_c - 1.72, vpt, -.02, .06, PLINTH)
            m.block("concrete", w, u_c + 1.72, 0, w.L - u_c - 1.72, vpt, -.02, .06, PLINTH)
        else:
            m.block("concrete", w, 0, 0, w.L, vpt, -.02, .06, PLINTH)
        # ---- string course at the ground/upper-floor line
        m.block("concrete", w, 0, FLV + GFH + .02, w.L, .16, 0, .08, COURSE)
        # ---- slim cornice band under the parapet (crisp roofline, clear of window tops)
        m.block("concrete", w, 0, H - .36, w.L, .18, 0, .07, _tint(wc, .90))

        # ---- fill the openings
        if lod == 0:
            fstyle = {f: r.choice(("white",) * 5 + ("brown", "dark")) for f in range(levels)}
            for (u, v, wd_, hh, kind, f, k) in fills:
                st = "dark" if (kind == "g" and is_street) else fstyle[f]
                if r.random() < .06: st = "old"
                window(m, w, u, v, wd_, hh, 0, st, rng(b["id"], "win", wi, k, f),
                       sill=(kind == "w"), depth=.16)
            # ---- balconies: open stacks + scattered glazed
            pg = .12 if is_street else (.10 if is_back else 0.0)
            if bkind in ("open", "glazed", "mixed") and (is_street or is_back):
                bwd = min(2.5, pitch - .5)
                for k in sorted(stack):
                    cu = (k + .5) * pitch
                    for f in range(1, levels):
                        # patchwork like photo 009: each floor of the stack glazed differently or open
                        kind = "open" if bkind == "open" else ("glazed" if (bkind == "glazed" or
                                rng(b["id"], "stackk", wi, k, f).random() < .38) else "open")
                        balcony(m, w, cu - bwd / 2, flr[f - 1], bwd, depth=1.15, lod=0,
                                kind=kind, rail="metal", r=rng(b["id"], "balc", wi, k, f), h=storey)
                if bkind == "mixed" and pg:
                    for f in range(1, levels):
                        for k in range(n):
                            if k in stack: continue
                            if rng(b["id"], "gbalc", wi, k, f).random() < pg:
                                cu = (k + .5) * pitch
                                balcony(m, w, cu - 1.1, flr[f - 1], 2.2, depth=1.1, lod=0, kind="glazed",
                                        r=rng(b["id"], "gbalc2", wi, k, f), h=storey)
            # ---- AC units under some sills, dishes on the back
            pca = .10 if is_street else (.20 if is_back else .04)
            for (u, v, wd_, hh, kind, f, k) in fills:
                if kind != "w" or k in stack: continue
                if rng(b["id"], "acpick", wi, k, f).random() < pca:
                    ac_unit(m, w, u + wd_ / 2 - .35, v - .85, rng(b["id"], "ac", wi, k, f), lod=0)
            if is_back:
                for j in range(3):
                    k = r.randrange(n); f = r.randint(levels - 2, levels - 1)
                    if k in stack: k = (k + 3) % n
                    satellite(m, w, (k + .5) * pitch + r.uniform(-.6, .6), flr[f - 1] + 2.2,
                              rng(b["id"], "dish", j), lod=0)
            _weather(m, w, rng(b["id"], "weather", wi), wc, zg, ops, "plaster")
        elif lod == 1:
            for (u, v, wd_, hh, kind, f, k) in fills:
                m.panel("glass", w, u, v, wd_, hh, .02, GLASS)
            if (is_street or is_back) and bkind in ("open", "glazed", "mixed"):
                bwd = min(2.5, pitch - .5)
                for k in sorted(stack):
                    cu = (k + .5) * pitch
                    for f in range(1, levels):
                        balcony(m, w, cu - bwd / 2, flr[f - 1], bwd, depth=1.15, lod=1,
                                kind="open", rail="metal", r=rng(b["id"], "balc", wi, k, f), h=storey)
                if bkind == "mixed":
                    pg = .12 if is_street else (.10 if is_back else 0.0)
                    for f in range(1, levels):
                        for k in range(n):
                            if k in stack: continue
                            if rng(b["id"], "gbalc", wi, k, f).random() < pg:
                                balcony(m, w, (k + .5) * pitch - 1.1, flr[f - 1], 2.2, depth=1.1, lod=1,
                                        kind="glazed", r=rng(b["id"], "gbalc2", wi, k, f), h=storey)

        # ---- downpipes at the ends of the long walls
        if (is_street or is_back) and w.L > 8:
            for u in (.18, w.L - .18):
                downpipe(m, w, u, .15, H - .25, lod=lod)

        # ---- entrance, portal, name sign, address plate (street wall)
        if is_street and w.L > 8:
            if lod == 0:
                # ---- dark painted ground storey: piers between openings + spandrels (photo 126)
                y0, y1 = vpt + .03, FLV + GFH - .02
                spans = sorted((u, u + wd_, FLV + gsv, FLV + gsv + ghh)
                               for (u, v_, wd_, hh, kind, f, k) in fills if kind == "g")
                spans.append((u_c - 1.5, u_c + 1.5, FLV, FLV + 2.62))            # entrance opening
                x = 0.0
                for (a, bx, vb0, vb1) in spans:
                    if a - x > .06:                                              # pier
                        m.block("plaster", w, x + .015, y0, a - x - .03, y1 - y0, .02, .055, GFPNT)
                    if bx - a > .3:                                              # opening: below/above
                        if vb0 - y0 > .12:
                            m.block("plaster", w, a + .02, y0, bx - a - .04, vb0 - y0, .02, .055, GFPNT)
                        if y1 - vb1 > .12:
                            m.block("plaster", w, a + .02, vb1, bx - a - .04, y1 - vb1, .02, .055, GFPNT)
                    x = max(x, bx)
                if w.L - x > .06:
                    m.block("plaster", w, x + .015, y0, w.L - x - .03, y1 - y0, .02, .055, GFPNT)
                for su in (-1, 1):
                    m.block("metal_dark", w, u_c + (su * 1.5 - (.18 if su < 0 else 0)), FLV,
                            .18, 2.80, -.02, .10, PORTAL)
                m.block("metal_dark", w, u_c - 1.68, FLV + 2.62, 3.36, .18, -.02, .10, PORTAL)
                m.panel("glass_shop", w, u_c - 1.46, FLV + 2.20, 2.92, .38, -.05, "#3c4854")
                wall_lamp(m, w, u_c - 2.2, FLV + 2.30, rng(b["id"], "lamp1"), lod=0)
                wall_lamp(m, w, u_c + 2.04, FLV + 2.30, rng(b["id"], "lamp2"), lod=0)
            entrance(m, w, u_c, FLV, lod, "modern", r=rng(b["id"], "ent"))
            if lod <= 1:
                h3 = .54
                sw3 = sign_width(NAME, h3)
                m.block("plaster", w, u_c - sw3 / 2 - .35, FLV + 3.13, sw3 + .70, .68, .02, .045, FASCIA)
                sign_text(m, w, u_c - sw3 / 2, FLV + 3.20, h3, NAME, ac, n0=.065, n1=.11, lod=lod)
            if lod == 0:
                h2 = .16
                pw = sign_width("41Б", h2)
                m.block("plastic", w, u_c + 1.95, FLV + 1.30, pw + .14, h2 + .14, .02, .045, PLATE)
                sign_text(m, w, u_c + 2.02, FLV + 1.37, h2, "41Б", INK, n0=.05, n1=.085, lod=0)

    # ---- roof
    flat_roof(m, _Shim(ring, holes, rc), z1, lod, r, parapet=.5, color=rc, details=False)
    if lod == 0 and street is not None:
        su_c = street.L / 2
        p = street.at(su_c + 5.5, 0, -2.3)
        m.box("plaster", (p[0], p[1], z1 + 1.4), (5.2, 3.0, 2.8), street.angle, _tint(wc, .96))
        m.box("concrete", (p[0], p[1], z1 + 2.86), (5.5, 3.3, .12), street.angle, "#a8a49a")
        for j, (uu, nn) in enumerate(((6.0, -3.5), (20.0, -8.0), (38.0, -4.0))):
            q = street.at(uu, 0, nn)
            vent(m, q[0], q[1], z1, rng(b["id"], "vent", j), lod=0)
        top = z1 + 2.92
        d = street.d
        m.tube("metal_dark", [(p[0], p[1], top), (p[0], p[1], top + 3.4)], .05, 6, "#565a5c")
        for dz in (2.2, 2.8):
            m.tube("metal_dark", [(p[0] - d[0] * .7, p[1] - d[1] * .7, top + dz),
                                  (p[0] + d[0] * .7, p[1] + d[1] * .7, top + dz)], .025, 4, "#565a5c")