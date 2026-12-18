"""Former Hotel "Prentan" (Бивш хотел „Прентан"), Сердика 20 / ъгъл Екзарх Йосиф, Sofia.
A 1920s four-storey corner hotel from the reference photo (cityphotos/w303883064_1.jpg):
warm ochre plaster with cream trim, a chamfered street corner with three tiers of curved
wrought-iron balconies wrapping it, a column of arched (lunette) windows with small
balconies over the grand arched entrance, tall rectangular windows with white surrounds,
draped garland swags and framed spandrel panels in the bands between floors, and a big
dentilled cornice projecting under a flat roof.
Ground floor: grey plinth at pavement level, cream rusticated piers, continuous shop
glazing under a photo-strip fascia (the real tenant names from the map data go on the
fascia), the arched hotel portal on the Serdika facade and a plain door at the end.

Params: wall_color, wall_color2 (trim), roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from ks import Wall, Opening, ground
from arch.utility import _ccw, walls, _tint
from signs import sign_uv
from parts.clutter import ac_unit, downpipe

PLASTER = "#e2be62"          # warm ochre plaster, sun-faded
TRIM = "#efe8d4"             # cream-white trim
PLINTH = "#8f8b83"           # grey stone plinth
IRON = "#232528"             # wrought-iron railings
GLASS = "#66798a"            # sky-reflecting window glass
SHOPGL = "#3a474f"           # dark shop glass
DOOR = "#2f4038"             # dark green portal doors
SBFR = "#54342c"             # shop-front frame, dark red-brown
SLAB = "#ddd6c4"             # painted concrete balcony slab
ROOF = "#5f5b54"             # flat roof gravel
RED = "#a32b23"              # the oval "Supa Bar" sign
WHITE = "#f0ede2"
# muted food-photo tiles for the fascia photo strip
FOOD = ["#7a4a2c", "#96382a", "#5c6e3e", "#b98a3e", "#6b4a33", "#8a3324", "#4f6a45", "#a3763a"]

# levels above zg (metres)
L1, L2, L3, WT, TOP = 4.35, 7.65, 10.95, 14.25, 14.9
WW, WH = 1.35, 2.5           # regular window
SILL = .62
AW, AR = 1.5, .75            # arched window width / head radius
ASPR = 1.75                  # arched window: rect part height above its sill
# chamfered corner: setback along each facade from the sharp corner
CH = 1.5
BAL_D, BAL_RUN = 1.15, 3.2   # balcony slab projection / straight run past the corner

GLYPH = {  # stroke letters, unit box, for the oval sign
    "S": [(.56, .8, .1, .98), (.1, .98, 0, .72), (0, .72, .14, .53), (.14, .53, .44, .42),
          (.44, .42, .6, .22), (.6, .22, .44, 0), (.44, 0, .02, .14)],
    "U": [(0, 1, 0, .25), (0, .25, .25, 0), (.25, 0, .5, .25), (.5, .25, .5, 1)],
    "P": [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .85), (.62, .85, .62, .65), (.62, .65, .5, .5), (.5, .5, 0, .5)],
    "A": [(0, 0, .31, .98), (.31, .98, .62, 0), (.12, .38, .5, .38)],
    "B": [(0, 0, 0, 1), (0, 1, .5, .95), (.5, .95, .6, .8), (.6, .8, .6, .65), (.6, .65, .5, .52),
          (.5, .52, 0, .52), (.52, .52, .65, .38), (.65, .38, .65, .15), (.65, .15, .5, 0), (.5, 0, 0, 0)],
    "R": [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .85), (.62, .85, .62, .65), (.62, .65, .5, .5),
          (.5, .5, 0, .5), (.3, .5, .62, 0)],
}


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, D)] + [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0, n1):
    t = .17 * h
    x = 0.0
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPH[ch]:
                _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += .74 * h
    return x


def _sign(m, w, u, v, wd, h, key, n=.08):
    """Fascia light-box sign from the atlas."""
    uv = sign_uv(key)
    m.block("plastic", w, u - .06, v - .05, wd + .12, h + .1, .02, n - .01, "#d9d1b9")
    m.quad("sign", w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, v + h, n), w.at(u, v + h, n), uv=uv)


# ------------------------------------------------------------------ window units
def _surround(m, w, u, v, wd, h, t=.11, p=.045, col=TRIM):
    """Flat white band around an opening: two jambs + lintel."""
    m.block("plaster", w, u - t, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u + wd, v - .02, t, h + .02 + t, .005, p, col)
    m.block("plaster", w, u - t, v + h, wd + 2 * t, t, .005, p, col)


def _sill(m, w, u, v, wd, p=.06, col=TRIM):
    m.block("concrete", w, u - .09, v - .07, wd + .18, .07, .005, p, col)


def _win(m, w, u, v, wd, h, r):
    """Frame, glass, glazing bars and sill of one already-cut opening."""
    g = -.09
    m.panel("glass", w, u + .02, v + .02, wd - .04, h - .04, g, _tint(GLASS, r.uniform(.9, 1.12)))
    f = .055                                                     # frame strips on the glass plane
    m.panel("pvc", w, u, v, wd, f, -.03, TRIM)
    m.panel("pvc", w, u, v + h - f, wd, f, -.03, TRIM)
    m.panel("pvc", w, u, v, f, h, -.03, TRIM)
    m.panel("pvc", w, u + wd - f, v, f, h, -.03, TRIM)
    m.panel("pvc", w, u + wd / 2 - .025, v, .05, h, -.05, TRIM)   # centre mullion
    m.panel("pvc", w, u, v + h * .68, wd, .05, -.05, TRIM)        # transom
    _sill(m, w, u, v, wd)
    _surround(m, w, u, v, wd, h)


def _arch_openings(uc, v0, wd, hrect, r_head, depth=.16):
    """Rectangular opening + stepped semicircular head approximating an arch.
    The steps only touch (never overlap) - overlapping openings are skipped by m.wall."""
    ops = [Opening(uc - wd / 2, v0, wd, hrect, depth)]
    n = 5
    for k in range(n):
        yb = r_head * k / n
        hw = math.sqrt(max(r_head ** 2 - yb ** 2, .02))
        ops.append(Opening(uc - hw, v0 + hrect + yb, 2 * hw, r_head / n, depth))
    return ops


def _arch_head(m, w, uc, v_s, R, r):
    """White archivolt + fan glass + radial bars over the springing line v_s."""
    g = -.09
    pts = [(uc + R * math.cos(a), v_s + R * math.sin(a)) for a in np.linspace(math.pi, 0, 9)]
    for (a, b), (c, d) in zip(zip(pts, pts[1:]), zip(pts[1:], pts[2:])):
        m.quad("glass", w.at(a[0], a[1], g), w.at(b[0], b[1], g), w.at(c[0], c[1], g), w.at(d[0], d[1], g),
               _tint(GLASS, r.uniform(.9, 1.1)))
    for a in np.linspace(math.pi, 0, 9):                          # radial fan bars
        x1, y1 = uc + (R - .02) * math.cos(a), v_s + (R - .02) * math.sin(a)
        _seg(m, w, uc, v_s, x1, y1, .04, g - .01, g + .02, TRIM)
    for k in range(9):                                            # archivolt blocks
        a0, a1 = math.pi - k * math.pi / 9, math.pi - (k + 1) * math.pi / 9
        am = (a0 + a1) / 2
        cu, cv = uc + (R + .09) * math.cos(am), v_s + (R + .09) * math.sin(am)
        m.block("plaster", w, cu - .08, cv - .065, .16, .13, .005, .05, TRIM)
    m.block("plaster", w, uc - .11, v_s + R + .02, .22, .2, .005, .06, _tint(TRIM, .96))   # keystone


def _panel_frame(m, w, u, v, wd, h, t=.09, p=.04, col=TRIM):
    """White rectangular frame panel (spandrel decoration between floors)."""
    m.block("plaster", w, u, v, wd, t, .005, p, col)
    m.block("plaster", w, u, v + h - t, wd, t, .005, p, col)
    m.block("plaster", w, u, v, t, h, .005, p, col)
    m.block("plaster", w, u + wd - t, v, t, h, .005, p, col)


def _garland(m, w, uc, v, rx=.85, dep=.34, col=TRIM):
    """Draped garland swag: catenary band with end knots and a centre pendant."""
    n = 12
    xs = np.linspace(-rx, rx, n + 1)
    ys = v - dep * (1 - (xs / rx) ** 2)
    for x0, y0, x1, y1 in zip(xs, ys, xs[1:], ys[1:]):
        m.quad("plaster", w.at(x0 + uc, y0, .02), w.at(x1 + uc, y1, .02),
               w.at(x1 + uc, y1 + .11, .05), w.at(x0 + uc, y0 + .11, .05), col)
    for sx in (-1, 1):
        m.block("plaster", w, uc + sx * rx - .05, v - .06, .1, .12, .02, .055, col)
    m.block("plaster", w, uc - .045, v - dep - .16, .09, .17, .02, .05, col)


def _pilaster(m, w, u, v0, v1, wd=.22, p=.045, col=TRIM):
    m.block("plaster", w, u - wd / 2, v0, wd, v1 - v0, .005, p, col)
    m.block("plaster", w, u - wd / 2 - .03, v1 - .12, wd + .06, .12, .005, p + .015, col)


def _rusticated(m, w, u, v0, v1, wd=.3, p=.055, col=None):
    """Cream rusticated pilaster: stacked blocks with fine shadow joints."""
    col = col or _tint(TRIM, .97)
    n = max(1, int((v1 - v0) / .52))
    for k in range(n):
        m.block("plaster", w, u - wd / 2, v0 + k * .52, wd, .49, .005, p, col)


def _juliet(m, w, uc, v, wd=1.9, dep=.85):
    """Small balcony on the lunette column: slab + wrought-iron rail on three sides."""
    m.block("concrete", w, uc - wd / 2, v - .17, wd, .17, 0, dep, SLAB)
    m.tube("metal_dark", [w.at(uc - wd / 2 + .03, v + .92, dep - .04), w.at(uc + wd / 2 - .03, v + .92, dep - .04)], .022, 4, IRON)
    m.tube("metal_dark", [w.at(uc - wd / 2 + .03, v + .1, dep - .04), w.at(uc + wd / 2 - .03, v + .1, dep - .04)], .016, 4, IRON)
    for sx in (-1, 1):
        m.tube("metal_dark", [w.at(uc + sx * (wd / 2 - .03), v + .92, .03), w.at(uc + sx * (wd / 2 - .03), v + .92, dep - .04)], .022, 4, IRON)
        _seg(m, w, uc + sx * (wd / 2 - .03), v + .08, uc + sx * (wd / 2 - .03), v + .92, .05, dep - .07, dep - .01, IRON)
        _seg(m, w, uc + sx * (wd / 2 - .03), v + .08, uc + sx * (wd / 2 - .03), v + .92, .05, .005, .055, IRON)
        for nb in np.arange(.22, dep - .1, .24):                  # side balusters
            _seg(m, w, uc + sx * (wd / 2 - .03), v + .1, uc + sx * (wd / 2 - .03), v + .9, .026, nb - .014, nb + .014, IRON)
    for u in np.arange(uc - wd / 2 + .12, uc + wd / 2 - .1, .16):  # front balusters
        _seg(m, w, u, v + .1, u, v + .9, .026, dep - .055, dep - .025, IRON)


# ------------------------------------------------------------------ balconies
def _rail(m, path, z, lod):
    """Wrought-iron railing along a world-space polyline: rails + balusters + end posts."""
    if lod > 1 or len(path) < 2:
        return
    P = [np.asarray(p, float) for p in path]
    top = [(p[0], p[1], z + .93) for p in P]
    m.tube("metal_dark", top, .024, 6, IRON)
    m.tube("metal_dark", [(p[0], p[1], z + .1) for p in P], .018, 6, IRON)
    for p in (P[0], P[-1]):
        m.box("metal_dark", (p[0], p[1], z + .5), (.055, .055, 1.0), 0, IRON)
    if lod > 0:
        return
    acc, nxt = 0.0, .17
    for a, b in zip(P, P[1:]):
        d = b - a
        L = float(np.hypot(*d[:2]))
        if L < 1e-6:
            continue
        while acc + L >= nxt:
            t = (nxt - acc) / L
            x, y = a[0] + d[0] * t, a[1] + d[1] * t
            m.box("metal_dark", (x, y, z + .48), (.028, .028, .9), 0, IRON)
            nxt += .17
        acc += L


def _slab(m, poly, z, th=.22):
    """Concrete balcony slab from a world-space polygon (shapely)."""
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    ring = list(poly.exterior.coords)[:-1]
    m.prism("concrete", ring, z - th, z, bottom=True, color=SLAB)


def _rail_from_slab(m, slab, main, z, lod, min_out=.24):
    pts = [np.asarray(p[:2]) for p in slab.exterior.coords]
    keep = [p for p in pts if main.distance(Point(p)) > min_out]
    if len(keep) > 2:
        _rail(m, keep, z, lod)


def _steps(m, w, uc, gz, gv, wd):
    """Steps from pavement level gz up to the floor level gv (wall-local v)."""
    if gv - gz < .06:
        return
    nst = max(1, min(6, int(round((gv - gz) / .16))))
    rise = (gv - gz) / nst
    for k in range(nst):
        m.block("concrete", w, uc - wd / 2, gz + k * rise, wd, rise + .004, .04, .04 + (nst - k) * .3, "#b4afa5")


# ------------------------------------------------------------------ ground floor
def _piers(m, w, us, g0, wd=.85, p=.07, top=3.85):
    """Cream rusticated piers: stacked blocks with shadow joints."""
    v = g0 + .45
    n = max(1, int((top - .45) / .44))
    for u in us:
        for k in range(n):
            m.block("plaster", w, u - wd / 2, v + k * .44, wd, .41, .005, p, _tint(TRIM, .97))


def _photostrip(m, w, u0, u1, v, h, r):
    """The band of food photos over the shop glazing, as in the photo."""
    m.quad("plastic", w.at(u0, v, .02), w.at(u1, v, .02), w.at(u1, v + h, .02), w.at(u0, v + h, .02), "#cfc6b0")
    n = max(3, int((u1 - u0) / .55))
    k0 = r.randint(0, len(FOOD) - 1)
    for k in range(n):
        a, c = u0 + (u1 - u0) * k / n + .02, u0 + (u1 - u0) * (k + 1) / n - .02
        m.quad("plastic", w.at(a, v + .03, .035), w.at(c, v + .03, .035),
               w.at(c, v + h - .03, .035), w.at(a, v + h - .03, .035), FOOD[(k0 + k) % len(FOOD)])


def _shopglaze(m, w, u0, u1, g0, gv, r, door=False, lod=0):
    """One shop bay: glazed opening with frame, transom and (maybe) a glass door."""
    v0, v1 = g0 + .55, gv + 3.3
    if lod == 0:
        m.panel("glass_shop", w, u0, v0, u1 - u0, v1 - v0, -.07, _tint(SHOPGL, r.uniform(.92, 1.1)))
        m.block("metal", w, u0 - .05, v1 - .09, u1 - u0 + .1, .09, .0, .06, SBFR)
        m.block("metal", w, u0 - .05, v0, .09, v1 - v0, .0, .06, SBFR)
        m.block("metal", w, u1 - .04, v0, .09, v1 - v0, .0, .06, SBFR)
        m.block("metal", w, u0, v0, u1 - u0, .12, .0, .05, SBFR)
        m.block("metal", w, u0, gv + 2.42, u1 - u0, .07, .0, .05, SBFR)
        for um in np.arange(u0 + 1.55, u1 - .4, 1.6):       # slim mullions
            m.block("metal", w, um - .03, v0, .06, v1 - v0, .0, .05, SBFR)
        if door:
            uc = (u0 + u1) / 2
            m.block("metal", w, uc - .55, v0, 1.1, 2.25, .01, .07, SBFR)
            m.panel("glass", w, uc - .5, v0 + .05, 1.0, 2.15, .03, GLASS)
            m.block("metal", w, uc - .03, v0, .06, 2.25, .02, .08, SBFR)
            m.quad("fabric", w.at(uc - .7, gv + 2.32, .06), w.at(uc - .7, gv + 2.0, .82),
                   w.at(uc + .7, gv + 2.0, .82), w.at(uc + .7, gv + 2.32, .06), "#4a7a52")
    else:
        m.panel("glass_shop", w, u0, v0, u1 - u0, v1 - v0, .02, SHOPGL)


# ------------------------------------------------------------------ the building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    gv = zg - z0
    wc = P.get("wall_color") or PLASTER
    tc = P.get("wall_color2") or TRIM
    rc = P.get("roof_color") or ROOF
    E = {e["i"]: e for e in b.get("edges") or []}
    C = np.array(ring[4], float)                       # the street corner (Serdika x Eksarkh Yosif)
    u3 = (np.array(ring[3], float) - C) / np.linalg.norm(np.array(ring[3], float) - C)
    u5 = (np.array(ring[5], float) - C) / np.linalg.norm(np.array(ring[5], float) - C)
    Ca, Cb = C + u3 * CH, C + u5 * CH                  # chamfered corner
    ring2 = list(ring[:4]) + [tuple(Ca), tuple(Cb)] + [tuple(ring[5])]
    n3 = np.array(E[3]["normal"], float)               # outward normals, straight from the data
    n5 = np.array(E[5]["normal"], float)
    foot = Polygon(ring2)

    # ==================================================== lod 2: one flat block
    if lod == 2:
        m.prism("flat", ring2, z0, zg + TOP, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== shared layout
    bays5 = [2.6, 5.8, 8.6]                            # Serdika, u from Cb; 2.6 = lunette column
    arch_u = 2.6
    ent_u = 2.6                                        # grand portal under it
    bays3 = [2.3, 5.5, 8.7]                            # Eksarkh Yosif, u from ring[3]
    door3 = .95                                        # the mapped entrance
    piers5 = [4.2, 7.2]
    piers3 = [3.9, 7.1]
    pois = [(p.get("edge"), p.get("at"), p) for p in b.get("pois") or [] if p.get("name")]
    ws = walls(ring2, None, z0, zg + TOP)
    street = {3, 4, 5}
    # cornice profile: side = LEFT of travel = inward on a CCW ring, so project outward
    prof = [(0, 0), (-.04, 0), (-.04, .1), (-.02, .1), (-.02, .3), (-.2, .38), (-.28, .52), (-.3, .65)]

    # curved balcony slab wrapping the chamfered corner + a short run along each street
    band = foot.buffer(BAL_D, join_style=1, resolution=10).difference(foot)
    P3e, P5e = Ca - u3 * BAL_RUN, Cb - u5 * BAL_RUN
    corridor = LineString([tuple(P3e), tuple(Ca), tuple(Cb), tuple(P5e)]).buffer(
        BAL_D + .25, cap_style=1, join_style=1)
    slab = band.intersection(corridor)

    # ==================================================== lod 1
    if lod == 1:
        m.prism("plaster", ring2, z0, zg + TOP, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        m.sweep("plaster", prof, ring2, zg + WT, closed=True, color=tc)
        deck = foot.buffer(.3)
        m.shape("roof_bitumen", deck, zg + TOP, rc)
        for i in street:
            _, w = ws[i]
            g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
            bs = bays5 if i == 5 else bays3 if i == 3 else None
            if bs:
                for f, Lf in ((1, L1), (2, L2), (3, L3)):
                    for u in bs:
                        m.panel("glass", w, u - WW / 2, gv + Lf + SILL, WW, WH, .02, GLASS)
                if i == 5:
                    for f, Lf in ((1, L1), (2, L2), (3, L3)):
                        m.block("concrete", w, arch_u - .95, gv + Lf + .18, 1.9, .17, 0, .85, SLAB)
                        m.panel("metal_dark", w, arch_u - .95, gv + Lf + .35, 1.9, .9, .82, IRON)
            else:
                for f, Lf in ((1, L1), (2, L2), (3, L3)):
                    m.panel("glass", w, w.L / 2 - .55, gv + Lf + .08, 1.1, 2.45, .02, GLASS)
            m.panel("glass_shop", w, .4, g0 + .55, w.L - .8, gv + 3.3 - g0 - .55, .02, SHOPGL)
            m.panel("plastic", w, .4, gv + 3.3, w.L - .8, .5, .02, "#cfc6b0")
            m.panel("plaster", w, 0, gv + 3.85, w.L, .5, .02, tc)
            m.panel("concrete", w, 0, g0, w.L, .45, .02, PLINTH)
        for Lf in (L1, L2, L3):
            if slab.geom_type == "Polygon":
                m.prism("concrete", list(slab.exterior.coords)[:-1], zg + Lf - .22, zg + Lf,
                        [], color=SLAB)
        return

    # ==================================================== lod 0
    for i in range(len(ring2)):
        e, w = ws[i]
        col = _tint(wc, r.uniform(.96, 1.04))
        if i not in street or w.L < 1.2:
            m.wall("plaster", w, color=col)
            continue
        g0 = ground(*w.at(w.L / 2, 0, .9)[:2]) - z0
        bs = bays5 if i == 5 else bays3 if i == 3 else None
        ps = [u for u in (piers5 if i == 5 else piers3 if i == 3 else []) if .5 < u < w.L - .5]
        sbays = []                                       # shop-glazing bays (cut as openings!)
        if bs is not None:
            edges_u = sorted(set([.45, w.L - .45] + ps))
            for a, c in zip(edges_u, edges_u[1:]):
                mid = (a + c) / 2
                if i == 5 and abs(mid - ent_u) < 1.5:
                    continue
                if i == 3 and abs(mid - door3) < .9:
                    continue
                u0, u1 = a + .5, c - .5
                if u1 - u0 >= 1.2:
                    sbays.append((u0, u1))
        ops = []
        for u0, u1 in sbays:
            ops.append(Opening(u0, g0 + .55, u1 - u0, gv + 3.3 - g0 - .55, .2))
        bs = bays5 if i == 5 else bays3 if i == 3 else None
        for f, Lf in ((1, L1), (2, L2), (3, L3)):
            if bs is None:                             # chamfer face: one tall door per floor
                ops.append(Opening(w.L / 2 - .55, gv + Lf + .08, 1.1, 2.45, .16))
            else:
                for u in bs:
                    if i == 5 and abs(u - arch_u) < .01:
                        ops += _arch_openings(u, gv + Lf + .55, AW, ASPR, AR)
                    else:
                        ops.append(Opening(u - WW / 2, gv + Lf + SILL, WW, WH, .16))
        if i == 5:                                    # grand arched portal
            ops += _arch_openings(ent_u, g0 + .02, 2.3, 2.3, 1.15, .3)
        elif i == 3:
            ops.append(Opening(door3 - .55, g0 + .02, 1.1, 2.4, .2))
        m.wall("plaster", w, ops, col)
        # ---- window furniture
        for f, Lf in ((1, L1), (2, L2), (3, L3)):
            if bs is None:
                u, v = w.L / 2, gv + Lf + .08
                _win(m, w, u - .55, v, 1.1, 2.45, r)
                _surround(m, w, u - .55, v, 1.1, 2.45, .09, .04, tc)
                continue
            for u in bs:
                if i == 5 and abs(u - arch_u) < .01:
                    _arch_head(m, w, u, gv + Lf + .55 + ASPR, AR, r)
                    _surround(m, w, u - AW / 2, gv + Lf + .55, AW, ASPR, .09, .035, tc)
                    _sill(m, w, u - AW / 2, gv + Lf + .55, AW, .05)
                    m.panel("glass", w, u - AW / 2 + .03, gv + Lf + .58, AW - .06, ASPR - .06, -.09,
                            _tint(GLASS, r.uniform(.9, 1.1)))
                    m.panel("pvc", w, u - .025, gv + Lf + .58, .05, ASPR - .06, -.06, TRIM)
                    m.panel("pvc", w, u - AW / 2 + .03, gv + Lf + .55 + ASPR * .55, AW - .06, .05, -.06, TRIM)
                    _juliet(m, w, u, gv + Lf + .35)
                else:
                    _win(m, w, u - WW / 2, gv + Lf + SILL, WW, WH, r)
                if f in (1, 2) and r.random() < .45:
                    ac_unit(m, w, u + .8, gv + Lf + 3.2, r, 0)
        # ---- bands between floors: draped garlands under the top floor,
        #      framed spandrel panels under the lower ones (as in the photo)
        if bs is not None:
            for f, Lf in ((1, L1), (2, L2), (3, L3)):
                Lp = L1 if f == 2 else L2 if f == 3 else None
                for u in bs:
                    if i == 5 and abs(u - arch_u) < .01:
                        continue
                    if Lp is None:
                        _panel_frame(m, w, u - .6, gv + 4.42, 1.2, .5)
                    elif f == 3:
                        _garland(m, w, u, gv + Lp + 3.55)
                    else:
                        _panel_frame(m, w, u - .75, gv + Lp + 3.28, 1.5, .55)
        # ---- rusticated pilasters at the facade ends and at the chamfer junction
        _rusticated(m, w, .15, g0, gv + WT - .02)
        _rusticated(m, w, w.L - .15, g0, gv + WT - .02)
        # ---- ground floor: plinth, piers, glazing, photo strip, fascia
        m.block("concrete", w, 0, g0, w.L, .45, .005, .04, PLINTH)
        _piers(m, w, ps, g0)
        for u0, u1 in sbays:
            key = None
            for ei, at, p in pois:
                if ei == i and u0 - 1.8 < at < u1 + 1.8:
                    key = p["name"]
            _shopglaze(m, w, u0, u1, g0, gv, r, door=bool(key), lod=0)
            _photostrip(m, w, u0, u1, gv + 3.32, .5, r)
            if key:
                sw = min(2.3, u1 - u0 - .3)
                _sign(m, w, (u0 + u1) / 2 - sw / 2, gv + 3.9, sw, .44, key)
        m.block("plaster", w, 0, gv + 3.85, w.L, .5, .005, .03, tc)
        if i == 5:
            _oval_sign(m, w, 3.9, gv + 2.55)
            _portal(m, w, ent_u, g0, gv, r)
        elif i == 3:
            _plain_door(m, w, door3, g0, gv, r)
        # ---- downpipes
        if ps:
            downpipe(m, w, ps[-1], gv + .4, gv + WT, 0)
        downpipe(m, w, w.L - 1.2, gv + .4, gv + WT, 0)

    # ---- corner balconies: curved slab + iron rail on three tiers
    for Lf in (L1, L2, L3):
        if slab.geom_type == "Polygon":
            _slab(m, slab, zg + Lf)
            _rail_from_slab(m, slab, foot, zg + Lf, 0)
    # bay cornice + roof deck over everything
    m.sweep("plaster", prof, ring2, zg + WT, closed=True, color=tc)
    deck = foot.buffer(.3)
    m.shape("roof_bitumen", deck, zg + TOP, rc)
    _dentils(m, ws, street, gv, tc)


# ------------------------------------------------------------------ extras
def _dentils(m, ws, street, gv, col):
    """A row of small dentil blocks under the cornice on the street facades."""
    for i in street:
        _, w = ws[i]
        n = max(2, int(w.L / .34))
        for k in range(n + 1):
            u = k * w.L / n
            m.block("plaster", w, u - .05, gv + WT + .12, .1, .16, .02, .15, col)


def _oval_sign(m, w, u, v):
    """The little oval red 'SUPA BAR' sign on a bracket, as in the photo."""
    n = 16
    cx, cz, rx, rz = u, v + .42, .42, .34
    ring = [(cx + rx * math.cos(2 * math.pi * k / n), cz + rz * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(1, n - 1):                           # red face
        m.tri("plastic", [w.at(*ring[0], .3), w.at(*ring[k], .3), w.at(*ring[k + 1], .3)], color=RED)
    for k in range(n):                                  # rim, .12 deep
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        m.quad("plastic", w.at(cx + rx * math.cos(a0), cz + rz * math.sin(a0), .12),
               w.at(cx + rx * math.cos(a1), cz + rz * math.sin(a1), .12),
               w.at(cx + rx * math.cos(a1), cz + rz * math.sin(a1), .3),
               w.at(cx + rx * math.cos(a0), cz + rz * math.sin(a0), .3), _tint(RED, .8))
    for k in range(n):                                  # white border ring
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        m.quad("plastic", w.at(cx + rx * math.cos(a0), cz + rz * math.sin(a0), .3),
               w.at(cx + rx * math.cos(a1), cz + rz * math.sin(a1), .3),
               w.at(cx * .9 + rx * .9 * math.cos(a1), cz + rz * .9 * math.sin(a1), .315),
               w.at(cx * .9 + rx * .9 * math.cos(a0), cz + rz * .9 * math.sin(a0), .315), WHITE)
    h = .13
    _text(m, w, cx - _tw(h, "SUPA") / 2, cz + .03, h, "SUPA", WHITE, .32, .36)
    _text(m, w, cx - _tw(h, "BAR") / 2, cz - .19, h, "BAR", WHITE, .32, .36)
    m.block("metal_dark", w, cx - .02, v - .1, .04, .5, .05, .3, IRON)


def _tw(h, s):
    return sum(.74 * h for _ in s)


def _portal(m, w, uc, g0, gv, r):
    """The grand arched hotel portal: recessed doors, fanlight, steps."""
    R, hs = 1.15, 2.3
    g = -.28
    m.panel("door", w, uc - 1.05, g0 + .02, 2.1, hs - .02, g, _tint(DOOR, .9))
    m.panel("metal_dark", w, uc - .035, g0 + .02, .07, hs - .02, g + .02, IRON)
    for sx in (-.55, .55):                             # door leaves' panels
        m.block("door", w, uc + sx - .38, g0 + .3, .76, .9, g + .01, g + .04, _tint(DOOR, 1.15))
        m.block("door", w, uc + sx - .38, g0 + 1.35, .76, .8, g + .01, g + .04, _tint(DOOR, 1.15))
    pts = [(uc + R * .92 * math.cos(a), gv + hs + R * .92 * math.sin(a)) for a in np.linspace(math.pi, 0, 9)]
    for (a, b2), (c, d) in zip(zip(pts, pts[1:]), zip(pts[1:], pts[2:])):
        m.quad("glass", w.at(a[0], a[1], g), w.at(b2[0], b2[1], g), w.at(c[0], c[1], g), w.at(d[0], d[1], g), "#41525c")
    for a in np.linspace(math.pi, 0, 7):
        _seg(m, w, uc, gv + hs, uc + R * .92 * math.cos(a), gv + hs + R * .92 * math.sin(a), .05, g, g + .03, "#d9d1b9")
    _arch_head(m, w, uc, gv + hs, R, r)
    for sx in (-1, 1):                                 # jamb bands
        m.block("plaster", w, uc + sx * 1.15 - (.09 if sx > 0 else 0), g0 + .02, .09, hs, .005, .05, TRIM)
    _steps(m, w, uc, g0, gv, 2.6)


def _plain_door(m, w, uc, g0, gv, r):
    """Simple panel door with surround and steps (Eksarkh Yosif facade)."""
    m.panel("door", w, uc - .52, g0 + .02, 1.04, 2.36, -.16, DOOR)
    m.panel("glass", w, uc - .46, g0 + 1.7, .92, .6, -.14, "#41525c")
    _surround(m, w, uc - .52, g0 + .02, 1.04, 2.36, .1, .04, TRIM)
    m.block("plaster", w, uc - .75, g0 + 2.5, 1.5, .12, .005, .09, TRIM)     # little hood
    _steps(m, w, uc, g0, gv, 1.6)
    m.block("plastic", w, uc + .62, g0 + 1.5, .16, .22, .01, .035, WHITE)    # number plate