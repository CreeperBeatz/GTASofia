"""Агенция по вписванията (Registry Agency, office=government): the eight-storey institutional
slab of 1973 at ул. Елисавета Багряна, Красно село - a 47 x 43 m block with jogs in the plan
(10 outline edges), built the year the cadastre says (year 1973, 8 floors, 3.61 m storeys).

Look: Eastern-Bloc office block - pale plaster (#d5cec0) over a darker stone plinth, a very
regular grid of white PVC windows (taller ground-floor ones), thin string courses on every
floor line, a cornice under the parapet, AC units under some windows, a modern glass entrance
with a concrete canopy on the west facade closest to the street (data: edge 7, 6.7 m from
ул. Елисавета Багряна), a dark plate "АГЕНЦИЯ ПО ВПИСВАНИЯТА" in white stroke lettering above
it, a Bulgarian tricolour on a pole, paved forecourt, flat roof with parapet, one stair
bulkhead, AC group and vent stacks.

Params: wall_color, roof_color, height, levels."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Opening, Wall, ground
from arch.utility import _ccw, walls, same, _weather
from parts.windows import window, GLASS, _style
from parts.entrances import entrance

WALL = "#d5cec0"        # pale plaster, 1973 institutional
PLINTH = "#96907f"      # darker stone / terrazzo base
STRING = "#c2bbae"      # string courses
CORNICE = "#b5ae9f"
ROOF = "#787670"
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
    parapet and stair house from a warm sand palette (the bulkhead read as a pink box on the
    grey deck) and its bitumen strips follow main_edge(), cutting diagonally across this
    jogged 10-edge plan. Here: grey membrane deck with a gravel margin, parapet in the
    building's own plaster tone with a metal cap, stair cores as (fraction along the longest
    edge, W, D, H)."""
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
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.55, .93))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "Ц": [((0, 0), (0, .93)), ((.55, 0), (.55, .93)), ((0, 0), (.55, 0)), ((.40, 0), (.60, -.15))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Я": [((.59, 0), (.59, .93)), ((.13, .93), (.59, .93)), ((.13, .93), (.13, .52)),
          ((.13, .52), (.59, .52)), ((.34, .52), (.02, 0))],
    "П": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, .93))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .52)), ((0, .52), (.56, .52)),
          ((.56, .52), (.56, 0)), ((0, 0), (.56, 0))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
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
    h = .28
    tw = _text_width(text, h)
    u0 = uc - tw / 2 - .28
    m.block("plastic", w, u0, v, tw + .56, .60, .02, .10, SIGN_BG)
    sign_text(m, w, uc - tw / 2, v + .13, h, text, SIGN_TX, .12)
    return u0, u0 + tw + .56


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    levels = max(1, int(P.get("levels") or b.get("levels") or 8))
    st = (z1 - zg) / levels                       # 3.61 m storey
    v0 = zg - z0                                  # ground floor line in wall coords

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    # main facade: the free wall closest to a road (ул. Елисавета Багряна, edge 7 at 6.7 m)
    cand = [e for e in b.get("edges") or [] if e.get("party", 0) < .5 and e.get("road_dist", 99) < 60 and e["len"] > 8]
    me = min(cand, key=lambda e: e.get("road_dist", 99)) if cand else max(b.get("edges") or [{"len": 10, "i": 0}], key=lambda e: e["len"])
    ew = None
    if 0 <= me.get("i", -1) < len(ring):
        for _e, w in ws:
            if np.allclose(w.p, ring[me["i"]], atol=1e-6) and np.allclose(w.q, ring[(me["i"] + 1) % len(ring)], atol=1e-6):
                ew = w; break
    eu = float(me.get("len", 10)) / 2
    TEXT = "АГЕНЦИЯ ПО ВПИСВАНИЯТА"
    # one frame type per floor (real buildings mix white PVC with a few old/brown/dark ones)
    fstyle = {f: _style(r, "white") for f in range(levels)}

    for i, (e0, w) in enumerate(ws):
        if w.L < .4: continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        wct = _shade(wc, r.uniform(.96, 1.04)) if lod == 0 else wc   # touched-up sections per wall
        ops, wins = [], []
        if not party and w.L >= 1.2:
            n = max(1, round(w.L / 3.3)); s = w.L / n
            for f in range(levels):
                if f == 0:
                    ww = min(1.8, s - .8); wh, vv = 2.10, v0 + 1.05
                else:
                    ww = min(1.7, s - .8); wh, vv = 1.65, v0 + f * st + .95
                if ww < .5: continue
                for k in range(n):
                    u = k * s + (s - ww) / 2
                    if f == 0 and ew is not None and same(w, ew):
                        if u - .25 < eu + 1.35 and u + ww + .25 > eu - 1.35: continue   # door zone
                    wins.append((u, vv, ww, wh, f))
                    if lod == 0: ops.append(Opening(u, vv, ww, wh, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wct)
        for (u, vv, ww, wh, f) in wins:
            if lod == 0: window(m, w, u, vv, ww, wh, 0, fstyle[f], r)
            else: m.panel("glass", w, u, vv, ww, wh, .02, GLASS)

        if lod == 0:
            # stone plinth (kept clear of the entrance)
            if ew is not None and same(w, ew):
                m.block("stone", w, 0, 0, max(0, eu - 1.35), v0 + .95, 0, .05, PLINTH)
                if w.L > eu + 1.35: m.block("stone", w, eu + 1.35, 0, w.L - eu - 1.35, v0 + .95, 0, .05, PLINTH)
            elif w.L >= 1.2:
                m.block("stone", w, 0, 0, w.L, v0 + .95, 0, .05, PLINTH)
            # string courses between storeys (gap where the name sign sits)
            for f in range(1, levels):
                zf = v0 + f * st
                if f == 1 and ew is not None and same(w, ew):
                    su0, su1 = eu - _text_width(TEXT, .28) / 2 - .43, eu + _text_width(TEXT, .28) / 2 + .43
                    if su0 - .15 > .1: m.block("concrete", w, 0, zf - .07, su0 - .15, .12, 0, .05, STRING)
                    if w.L - (su1 + .15) > .1: m.block("concrete", w, su1 + .15, zf - .07, w.L - su1 - .15, .12, 0, .05, STRING)
                else:
                    m.block("concrete", w, 0, zf - .07, w.L, .12, 0, .05, STRING)
            # cornice under the eaves
            m.block("concrete", w, 0, w.H - .50, w.L, .20, 0, .07, CORNICE)
            # repaint patch in the spandrel gap between two window rows
            if w.L >= 4 and not party and levels > 3 and n >= 2 and r.random() < .55:
                f = r.randint(1, levels - 2)
                k0 = r.randint(0, n - 2)
                k1 = min(n - 1, k0 + r.randint(1, 2))
                pu = k0 * s + .2
                pw = (k1 + 1) * s - .4 - pu
                if pw > 1.4:
                    m.block("plaster", w, pu, v0 + f * st + 2.78, pw, .5, .012, .03,
                            _shade(wct, r.choice([.92, 1.06, 1.12])))
            # AC units under some upper-floor windows
            for (u, vv, ww, wh, f) in wins:
                if f >= 2 and r.random() < .16:
                    uc = u + ww / 2
                    m.block("metal", w, uc - .325, vv - .55, .65, .40, .04, .30, "#c9c6bd")
                    m.panel("metal_dark", w, uc - .26, vv - .49, .52, .26, .325, "#8f8d85")
            # downpipe near one end of the longer walls
            if w.L > 8 and r.random() < .45:
                up = r.choice([.14, w.L - .23])
                m.block("metal", w, up, 0, .09, w.H - .6, .03, .13, "#8e8b83")
            _weather(m, w, r, wct, zg, tuple(ops))

    # entrance + canopy + name sign + flag on the street facade
    if ew is not None:
        if lod == 0:
            entrance(m, ew, eu, v0, 0, "modern", r)
            m.block("concrete", ew, eu - 1.7, v0 + 2.52, 3.4, .16, .02, 1.5, "#b0aba1")   # canopy
            name_sign(m, ew, eu, v0 + 2.88, TEXT)
            pt = ew.at(min(eu + 5.5, ew.L - 1.0), 0, 2.8)
            z = ground(pt[0], pt[1])
            m.tube("metal", [(pt[0], pt[1], z), (pt[0], pt[1], z + 10.5)], .05, 8, "#9a9da0")
            tx, ty = ew.d[0], ew.d[1]
            fx, fy = pt[0] + tx * .08, pt[1] + ty * .08
            ex, ey = pt[0] + tx * 1.8, pt[1] + ty * 1.8
            for k, c in enumerate(FLAG):
                zt, zb = z + 10.45 - k * .34, z + 10.11 - k * .34
                m.quad("flat", (fx, fy, zt), (ex, ey, zt), (ex, ey, zb), (fx, fy, zb), c)
                m.quad("flat", (ex, ey, zt), (fx, fy, zt), (fx, fy, zb), (ex, ey, zb), c)
        else:
            entrance(m, ew, eu, v0, 1, "modern", r)

    # paved forecourt: the building stands on a plot, not on raw grass
    if lod == 0:
        m.drape("paving", Polygon(ring).buffer(1.4), .04, 2.0, "#9d978a")

    # flat roof: our own (grey deck, plaster parapet in the building tone, one stair core)
    _flatroof(m, ring, holes, z1, lod, r, wc, rc, parapet=.45, cores=[(.38, 3.0, 2.4, 2.5)])
    if lod == 0:
        p = Polygon(ring).representative_point()
        aw = max(ws, key=lambda t: t[1].L)[1]
        tx, ty = aw.d[0], aw.d[1]
        m.box("metal", (p.x + tx * 6.0, p.y + ty * 6.0, z1 + .5), (1.8, 1.2, 1.0), aw.angle, "#b9b6ae")
        m.box("metal_dark", (p.x + tx * 6.0, p.y + ty * 6.0, z1 + 1.03), (1.5, .9, .06), aw.angle, "#8f8d85")
        for k in range(2):
            vx, vy = p.x - tx * (3.0 + k * .9), p.y - ty * (3.0 + k * .9)
            m.tube("metal", [(vx, vy, z1), (vx, vy, z1 + .5)], .1, 8, "#7c7970")
        P2 = Polygon(ring)
        for kx, ky, kh, ka in ((p.x - tx * 8.0, p.y - ty * 8.0, 2.4, aw.angle),
                               (p.x + tx * 2.0, p.y + ty * 9.0, 1.8, aw.angle + .9)):
            if P2.contains(Point(kx, ky)):
                _aerial(m, kx, ky, z1, kh, ka)