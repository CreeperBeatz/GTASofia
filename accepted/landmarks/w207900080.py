"""Стопански факултет (Faculty of Economics and Business Administration, amenity=university,
Софийски университет "Св. Климент Охридски"): the five-storey modernist bar at бул. Цариградско
шосе 125, бл. 3 - a 74 x 21 m slab on the NE-SW axis, with a 4.9 m deep projecting entrance
bay in the middle of the SW facade (data: entrance kind "yes" on edge 3, at 8.4 m).

Look: 1970s university office block - light sun-faded plaster (#cfc9ba) on a stone plinth,
a regular grid of white PVC windows (wider, taller ones on the ground floor), thin concrete
spandrel bands on every floor line, a deeper cornice under the parapet; the projecting bay
is glazed at street level (curtain-wall screen with the glass entrance inside), a concrete
canopy, and a dark-blue plate "СТОПАНСКИ ФАКУЛТЕТ" in white stroke lettering above it;
the long NE facade carries the restaurant "Стол" (shopfront, edge 7 at 18.4 m) and a side
door; a Bulgarian tricolour on a pole in front of the entrance, concrete apron, flat roof
with parapet in the building's own tone, two stair cores at the bar ends and aerials.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Opening, Wall, ground
from arch.utility import _ccw, walls, same, _weather
from parts.windows import window, GLASS, _style
from parts.entrances import entrance
from parts.shops import shopfront

WALL = "#cfc9ba"        # light sun-faded plaster
BAND = "#b0a99b"        # spandrel bands / floor lines
PLINTH = "#9a9385"      # stone base
CORNICE = "#c2bbae"
ROOF = "#7a7973"
SIGN_BG = "#2e4257"     # dark blue plate
SIGN_TX = "#ece9df"     # off-white lettering
FLAG = ("#dedcd4", "#3a7d54", "#a84438")   # white, green, red - muted
PAR_T = .30                               # parapet wall thickness


# ------------------------------------------------------------------ small helpers
def _shade(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _longest_edge(ring):
    best, bl = None, 0.
    n = len(ring)
    for i in range(n):
        a, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
        L = math.dist(a, q)
        if L > bl:
            best, bl = (a, q), L
    return best, bl


def _bulkhead(m, cen, d, n_out, z, W, D, H, col, lod=0):
    """Stair / lift core: plaster box, concrete coping, brown door on the facade side."""
    ang = math.degrees(math.atan2(d[1], d[0]))
    m.box("plaster", (cen[0], cen[1], z + H / 2), (W, D, H), ang, col)
    m.box("concrete", (cen[0], cen[1], z + H + .04), (W + .12, D + .12, .08), ang, "#a8a49b")
    if lod:
        return
    fp = np.asarray(cen) + np.asarray(n_out) * (D / 2 + .02)
    p, q = fp - np.asarray(d) * .55, fp + np.asarray(d) * .55
    w = Wall(tuple(p), tuple(q), z, z + 2.12)
    if w.n @ np.asarray(n_out) < 0:
        w = Wall(tuple(q), tuple(p), z, z + 2.12)
    u0 = (w.L - .92) / 2
    m.wall("plaster", w, [Opening(u0, 0., .92, 2.02, .08)], color=_shade(col, .94))
    m.panel("door", w, u0 + .03, .02, .86, 1.96, n=-.02, color="#5d4630")
    m.panel("concrete", w, u0 - .08, 2.06, 1.08, .07, n=.05, color="#a8a49b")


def _aerial(m, x, y, z, h, ang):
    """Rooftop TV aerial: thin mast with two cross bars (the 'forest of aerials')."""
    m.tube("metal_dark", [(x, y, z + .02), (x, y, z + h)], .028, 5, "#4e5155")
    ux, uy = math.cos(ang) * .38, math.sin(ang) * .38
    for zz in (z + h - .18, z + h - .50):
        m.tube("metal_dark", [(x - ux, y - uy, zz), (x + ux, y + uy, zz)], .016, 4, "#4e5155")


def _flatroof(m, ring, holes, z, lod, r, wc, rc, parapet=.5, cores=()):
    """Our own flat roof - parts.roofs.flat_roof was rejected for this building: it colours the
    parapet and stair house from a warm sand palette (they read as pink boxes on the grey deck)
    and its 20 m rule repeats four identical bunkers along the 74 m bar. Here: grey membrane
    deck with a gravel margin, parapet in the building's own plaster tone with a metal cap,
    and stair cores given as (fraction along the longest edge, W, D, H)."""
    if lod >= 2:
        m.polygon("flat", ring, z + .02, holes, _shade(rc, 1.2))
        return
    m.polygon("roof_bitumen", ring, z, holes, rc)
    P = Polygon(ring, holes)
    if lod == 0:
        band = P.difference(P.buffer(-1.0, join_style=2))
        if not band.is_empty and band.area > .5:
            m.shape("gravel", band, z + .02, "#a79e8c")
    t = PAR_T / 2
    m.sweep("plaster", [(-t, 0.), (-t, parapet), (t, parapet), (t, 0.)], ring, z, closed=True,
            color=_shade(wc, .96))
    m.sweep("metal_dark", [(-.22, parapet - .02), (-.22, parapet + .045), (.22, parapet + .045), (.22, parapet - .02)],
            ring, z, closed=True, color="#5c5f63")
    if cores:
        (a, q), bl = _longest_edge(ring)
        d = (q - a) / bl
        n_in = np.array([-d[1], d[0]])
        if not P.contains(Point((a + q) / 2 + n_in * .3)):
            n_in = -n_in
        for tf, W, D, H in cores:
            cen = a + d * (tf * bl) + n_in * (D / 2 + .55)
            if not all(P.contains(Point(*(cen + d * sx * W / 2 + n_in * sy * D / 2)))
                       for sx in (-1, 1) for sy in (-1, 1)):
                rp = P.representative_point()
                cen = np.array([rp.x, rp.y])
            _bulkhead(m, cen, d, -n_in, z, W, D, H, _shade(wc, .93), lod)


# ------------------------------------------------------------------ stroke lettering
# Segments ((x0, y0), (x1, y1)) in units of the cap height; any diagonal works.
GLYPHS = {
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "П": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, .93))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Ф": [((.295, -.04), (.295, .97)), ((.06, .16), (.53, .16)), ((.53, .16), (.53, .76)),
          ((.53, .76), (.06, .76)), ((.06, .76), (.06, .16))],
    "У": [((0, .93), (.30, .26)), ((.59, .93), (.18, -.06))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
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
    levels = max(1, int(P.get("levels") or b.get("levels") or 5))
    st = (z1 - zg) / levels                       # 3.68 m storey
    v0 = zg - z0                                  # ground floor line in wall coords

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    ents = b.get("entrances") or []
    pois = b.get("pois") or []

    # axis of the bar (the long wall); other walls are facades, ends or bay returns by direction
    aw = max(ws, key=lambda t: t[1].L)[1]
    ax = math.cos(math.radians(aw.angle)); ay = math.sin(math.radians(aw.angle))

    def wall_by_edge(i):
        if not 0 <= i < len(ring): return None
        for _e, w in ws:
            if np.allclose(w.p, ring[i], atol=1e-6) and np.allclose(w.q, ring[(i + 1) % len(ring)], atol=1e-6):
                return w
        return None

    main = next((e for e in ents if e.get("kind") == "yes"), None)
    ew = wall_by_edge(main["edge"]) if main else None
    eu = float(main.get("at") or 0) if main else 0.0
    shop_ents = [e for e in ents if e.get("kind") == "shop"]
    rest = next((p for p in pois if "restaurant" in (p.get("kind") or "")), None)

    TEXT = "СТОПАНСКИ ФАКУЛТЕТ"
    su0, su1 = (eu - _text_width(TEXT, .30) / 2 - .28, eu + _text_width(TEXT, .30) / 2 + .28) if ew else (0, 0)
    # one frame type per floor (real buildings mix white PVC with a few old/brown/dark ones)
    fstyle = {f: _style(r, "white") for f in range(levels)}

    for i, (e0, w) in enumerate(ws):
        if w.L < .4: continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        wct = _shade(wc, r.uniform(.96, 1.04)) if lod == 0 else wc   # touched-up sections per wall
        par = abs(w.d[0] * ax + w.d[1] * ay) > .94           # parallel to the bar axis
        facade = par and not party and w.L >= 1.2
        end = (not par) and w.L >= 6.0 and not party          # the two gable ends
        skip = []                                             # u-ranges without windows
        if main is not None and ew is not None and same(w, ew):
            skip.append((eu - 1.45, eu + 1.45))
        for se in shop_ents:
            w2 = wall_by_edge(se.get("edge", -1))
            if w2 is not None and same(w, w2):
                skip.append((float(se["at"]) - 1.0, float(se["at"]) + 1.0))
        if rest is not None:
            w2 = wall_by_edge(rest.get("edge", -1))
            if w2 is not None and same(w, w2):
                a = float(rest["at"])
                skip.append((a - 3.7, a + 3.7))

        ops, wins = [], []
        if facade or end:
            n = max(1, round(w.L / (3.4 if facade else 3.9)))
            s = w.L / n
            for f in range(levels):
                if f == 0:
                    ww = min(2.55 if facade else 1.4, s - .7)
                    wh, vv = 2.25, v0 + .75
                else:
                    ww = min(2.35 if facade else 1.3, s - .7)
                    wh, vv = 1.85, v0 + f * st + .9
                if ww < .5: continue
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if any(u - .12 < z1r and u + ww + .12 > z0r for z0r, z1r in skip): continue
                    wins.append((u, vv, ww, wh, f))
                    if lod == 0: ops.append(Opening(u, vv, ww, wh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wct)
        for (u, vv, ww, wh, f) in wins:
            if lod == 0:
                window(m, w, u, vv, ww, wh, 0, fstyle[f], r)
            else:
                m.panel("glass", w, u, vv, ww, wh, .02, GLASS)

        if lod == 0:
            # stone plinth, kept clear of the entrance and side doors
            cuts = sorted((max(0., a), min(w.L, b_)) for a, b_ in skip) if skip else []
            u = 0.
            for a, b_ in cuts:
                if a > u: m.block("stone", w, u, 0, a - u, v0 + .35, 0, .045, PLINTH)
                u = max(u, b_)
            if u < w.L: m.block("stone", w, u, 0, w.L - u, v0 + .35, 0, .045, PLINTH)
            # spandrel bands on every floor line: the modernist horizontal lines
            for f in range(1, levels):
                zf = v0 + f * st
                m.block("concrete", w, 0, zf - .12, w.L, .16, 0, .065, BAND)
            # repaint patch in the spandrel gap between two window rows (facade walls only)
            if facade and levels > 3 and n >= 2 and r.random() < .6:
                f = r.randint(1, levels - 2)
                k0 = r.randint(0, n - 2)
                k1 = min(n - 1, k0 + r.randint(1, 2))
                pu = k0 * s + .2
                pw = (k1 + 1) * s - .4 - pu
                if pw > 1.4:
                    m.block("plaster", w, pu, v0 + f * st + 2.9, pw, .5, .012, .03,
                            _shade(wct, r.choice([.92, 1.06, 1.12])))
            # cornice under the eaves
            if facade or end:
                m.block("concrete", w, 0, w.H - .55, w.L, .22, 0, .07, CORNICE)
            # AC units under some upper-floor windows (street facade and both ends)
            if facade or end:
                for (u, vv, ww, wh, f) in wins:
                    if f >= 1 and r.random() < (.18 if facade else .10):
                        uc = u + ww / 2
                        m.block("metal", w, uc - .325, vv - .55, .65, .40, .04, .30, "#c9c6bd")
                        m.panel("metal_dark", w, uc - .26, vv - .49, .52, .26, .325, "#8f8d85")
            # downpipe near one end of the long walls
            if w.L > 8 and r.random() < .45:
                up = r.choice([.14, w.L - .23])
                m.block("metal", w, up, 0, .09, w.H - .6, .03, .13, "#8e8b83")
            _weather(m, w, r, wct, zg, tuple(ops))

    # ---- glazed vestibule + entrance + canopy + name sign on the projecting bay
    if ew is not None:
        if lod == 0:
            g0, g1 = eu - 6.0, eu + 6.0
            m.panel("glass_curtain", ew, g0, v0 + .12, g1 - g0, 2.62, .025, "#5d6e77")
            for k in range(9):                                  # mullions, gap at the door
                um = g0 + k * 1.5
                if abs(um - eu) < 1.3: continue
                m.block("metal", ew, um - .04, v0 + .06, .08, 2.74, .02, .14, "#4a4e52")
            for a, b2 in ((g0, eu - 1.32), (eu + 1.32, g1)):    # bottom rails
                m.block("metal", ew, a, v0 + .06, b2 - a, .10, .02, .14, "#4a4e52")
            m.block("metal", ew, g0, v0 + 2.42, g1 - g0, .08, .02, .14, "#4a4e52")   # transom
            entrance(m, ew, eu, v0, 0, "modern", r)
            m.block("concrete", ew, eu - 1.9, v0 + 2.50, 3.8, .18, .02, 1.75, "#b0aba1")   # canopy
            name_sign(m, ew, eu, v0 + 2.85, TEXT)
            # flag pole with the Bulgarian tricolour, in front of the bay
            pt = ew.at(eu + 6.5, 0, 3.0)
            z = ground(pt[0], pt[1])
            m.tube("metal", [(pt[0], pt[1], z), (pt[0], pt[1], z + 7.2)], .045, 8, "#9a9da0")
            tx, ty = ew.d[0], ew.d[1]
            fx, fy = pt[0] + tx * .07, pt[1] + ty * .07
            ex, ey = pt[0] + tx * 1.57, pt[1] + ty * 1.57
            for k, c in enumerate(FLAG):
                zt, zb = z + 7.15 - k * .30, z + 6.85 - k * .30
                m.quad("flat", (fx, fy, zt), (ex, ey, zt), (ex, ey, zb), (fx, fy, zb), c)
                m.quad("flat", (ex, ey, zt), (fx, fy, zt), (fx, fy, zb), (ex, ey, zb), c)
        else:
            entrance(m, ew, eu, v0, 1, "modern", r)

    # side doors and the restaurant shopfront on the NE facade
    if lod == 0:
        for se in shop_ents:
            w2 = wall_by_edge(se.get("edge", -1))
            if w2 is not None and w2.L >= 1.6:
                entrance(m, w2, float(se["at"]), v0, 0, "shop", r)
        if rest is not None:
            w2 = wall_by_edge(rest.get("edge", -1))
            if w2 is not None:
                a = float(rest["at"])
                shopfront(m, w2, a - 3.5, a + 3.5, v0 + .05, 3.30, 0, r, name="Стол", kind="amenity=restaurant")

    # concrete apron all round: the building stands on a yard, not on raw grass
    if lod == 0:
        m.drape("concrete", Polygon(ring).buffer(1.1), .04, 2.0, "#9b968b")

    # flat roof: our own (grey deck, plaster parapet in the building tone, two stair cores
    # at the ends of the bar) - see _flatroof
    _flatroof(m, ring, holes, z1, lod, r, wc, rc, parapet=.5,
              cores=[(.16, 3.0, 2.4, 2.5), (.85, 2.6, 2.2, 2.35)])
    if lod == 0:
        p = Polygon(ring).representative_point()
        tx, ty = aw.d[0], aw.d[1]
        m.box("metal", (p.x + tx * 7.0, p.y + ty * 7.0, z1 + .5), (1.8, 1.2, 1.0), aw.angle, "#b9b6ae")
        m.box("metal_dark", (p.x + tx * 7.0, p.y + ty * 7.0, z1 + 1.03), (1.5, .9, .06), aw.angle, "#8f8d85")
        for k in range(3):
            vx, vy = p.x - tx * (3.6 + k * .9), p.y - ty * (3.6 + k * .9)
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .5)], .1, 8, "#7c7970")
        P2 = Polygon(ring)
        for kx, ky, kh, ka in ((p.x - tx * 9.0, p.y - ty * 9.0, 2.3, aw.angle),
                               (p.x - tx * 1.5, p.y - ty * 13.0, 1.8, aw.angle + .7)):
            if P2.contains(Point(kx, ky)):
                _aerial(m, kx, ky, z1, kh, ka)