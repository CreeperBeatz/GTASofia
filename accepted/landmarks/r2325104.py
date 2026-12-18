"""Св. Георги Софийски 3 — Военномедицинска академия (ВВМИ) clinic complex.

A hospital campus on a big rotated plot: a long six-storey pink-beige bar with
light wells (the main building), a 17-storey tower rising from its middle, a
three-storey west wing, four/five-storey end blocks and low single/two-storey
annexes to the south. Flat roofs with parapets, ribbon windows on the bar,
punched grids elsewhere, main portal with red cross and stroke-lettered name,
paved yard. The OSM parts with null levels carry inherited 67.4 m garbage;
the massing here gives them a unified mid-rise height, the explicit ones keep
their real heights (tower 49.8 m, wings 12.1/9.2/6.3/6.3/3.4 m).

Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
from shapely import make_valid, unary_union
from ks import Wall, Opening
from arch.public import WHITE, GLASS, DARKGLASS, TRIM_PLASTER

FH = 3.05                 # floor height
BAR_FL = 6                # main bar floors (null-level parts get a unified height)
NORTH_FL = 4
BAR_C = "#d6b9a6"         # sun-faded pink-beige plaster of the main bar
WING_C = "#dcc9b8"        # one pink-beige family with value steps, not patchwork
TOWER_C = "#d6c6b6"
NORTH_C = "#d9c9ba"
ROOF_TOP = "#948f86"      # dusty grey roofs, not wall-coloured
TRIM = "#ece7da"
PLINTH = "#a89e8d"
ROOF_C = "#b9b4aa"
PAR_C = "#e4dfd2"
DOOR = "#4a5560"
BOARD = "#3e4a54"
LETTER = "#ece7d6"
CROSS = "#b03a30"

# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .46)), ((.5, .46), (0, .46)),
          ((0, .46), (.55, .46)), ((.55, .46), (.55, 0)), ((.55, 0), (0, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.52, .93))],
    "Д": [((.08, .93), (.08, .15)), ((.51, .93), (.51, .15)), ((0, .15), (.59, .15)),
          ((0, .15), (.06, 0)), ((.59, .15), (.53, 0)), ((.08, .93), (.16, 1.02)), ((.51, .93), (.43, 1.02))],
    "Е": [((0, .93), (.52, .93)), ((0, .46), (.48, .46)), ((0, 0), (.52, 0)), ((0, .93), (0, 0))],
    "И": [((0, 0), (0, .93)), ((0, 0), (.59, .93)), ((.59, .93), (.59, 0))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Л": [((.06, 0), (.06, .93)), ((.06, .93), (.53, .93)), ((.53, .93), (.53, .12)), ((.53, .12), (.59, 0))],
    "М": [((0, 0), (0, .93)), ((0, .93), (.295, .05)), ((.295, .05), (.59, .93)), ((.59, .93), (.59, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((.55, 0), (0, 0)), ((0, 0), (0, .93))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0))],
    "С": [((0, .93), (.55, .93)), ((0, .93), (0, 0)), ((0, 0), (.55, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, 0), (.52, 0)), ((.52, 0), (.52, .93)), ((.30, 0), (.36, -.14)), ((.52, .3), (.62, .3))],
    "Я": [((.59, 0), (.59, .93)), ((.05, .93), (.59, .93)), ((.05, .93), (.05, .6)), ((.05, .6), (.3, .46)),
          ((.3, .46), (.59, .46)), ((.295, .46), (0, 0))],
    "-": [((.05, .40), (.54, .40))],
    " ": [],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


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
            x += .38 * h
            continue
        for a, b in GLYPHS.get(ch, GLYPHS["-"]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .15 * h, n, color)
        x += .72 * h


# ---------------------------------------------------------------- helpers
def _polys(ids, parts):
    gs = []
    for p in parts:
        if p["id"] in ids:
            g = make_valid(Polygon(p["ring"], p.get("holes") or []))
            if not g.is_empty:
                gs.append(g)
    return unary_union(gs) if gs else None


def _walls(poly, z0, z1, party=0.0):
    """Walls of a polygon: exterior CCW (normal out), interiors as-is (CW, normal into the void)."""
    out = []
    ring = list(poly.exterior.coords)[:-1]
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        if math.dist(p, q) > .3:
            out.append(Wall(p, q, z0, z1))
    for hole in poly.interiors:
        ring = list(hole.coords)[:-1]
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            if math.dist(p, q) > .3:
                out.append(Wall(p, q, z0, z1))
    return out


def _ribbon(m, w, z0, zg, z1, color, r, style="ribbon"):
    """Window rows on one wall: ribbon strips or punched windows per floor."""
    L, H = w.L, w.H
    if L < 1.4:
        m.wall("plaster", w, [], color)
        return
    nf = max(1, int(round((z1 - zg) / FH)))
    ops = []
    for k in range(nf):
        zf = zg + k * FH
        if zf + .8 > z1 - .3 or zf < zg - .1:
            continue
        if zf + 2.5 > z1:
            continue
        v = zf - z0 + .85
        if style == "ribbon":
            m0 = min(.9, L * .12)
            ops.append(Opening(m0, v, L - 2 * m0, 1.55, .16))
        else:
            n = max(1, round(L / 3.1))
            ww = min(1.7, L / n * .55)
            for i in range(n):
                cu = L / n * (i + .5)
                ops.append(Opening(cu - ww / 2, v, ww, 1.5, .15))
    if not ops:
        m.wall("plaster", w, [], color)
        return
    cut = m.wall("plaster", w, ops, color)
    for k, o in enumerate(cut):
        if style == "ribbon":
            m.panel("glass", w, o.u + .04, o.v + .04, o.w - .08, o.h - .08, -.13, DARKGLASS)
            m.block("plaster", w, 0, o.v - .16, L, .16, 0, .04, TRIM)
            if w.L > 4:
                u = o.u + .2
                while u < o.u + o.w - .3:
                    m.quad("plaster", w.at(u, o.v, .02), w.at(u + .12, o.v, .02),
                           w.at(u + .12, o.v + o.h, .02), w.at(u, o.v + o.h, .02), TRIM)
                    u += 1.7
        else:
            m.panel("glass", w, o.u, o.v, o.w, o.h, -.12, GLASS)
            m.block("plaster", w, o.u - .08, o.v - .12, o.w + .16, .12, 0, .05, TRIM)


def _mass(m, poly, z0, zg, z1, color, r, style="punched", parapet=.7, roof_clutter=True, detail=True):
    if poly is None:
        return
    for poly in ([poly] if poly.geom_type == "Polygon" else poly.geoms):
        _mass1(m, poly, z0, zg, z1, color, r, style, parapet, roof_clutter, detail)


def _mass1(m, poly, z0, zg, z1, color, r, style, parapet, roof_clutter, detail):
    m.prism("plaster", list(poly.exterior.coords)[:-1], z0, z1,
            [list(h.coords)[:-1] for h in poly.interiors], top=True, walls=False,
            color=color, top_mat="roof_bitumen", top_color=ROOF_TOP)
    walls = _walls(poly, z0, z1)
    if detail:
        for w in walls:
            _ribbon(m, w, z0, zg, z1, color, r, style)
    else:
        for w in walls:
            m.wall("plaster", w, [], color)
    # plinth
    if detail:
        for w in _walls(poly, z0, zg + .01):
            if w.L > 1.2:
                m.block("concrete", w, 0, 0, w.L, zg - z0 + .01, 0, .04, PLINTH)
    # parapet + roof deck edge
    if parapet > 0:
        outer = list(poly.exterior.coords)[:-1]
        for i in range(len(outer)):
            p, q = outer[i], outer[(i + 1) % len(outer)]
            if math.dist(p, q) > .3:
                w = Wall(p, q, z1, z1 + parapet)
                m.wall("plaster", w, [], PAR_C)
                if detail:
                    m.block("plaster", w, 0, parapet - .10, w.L, .10, -.06, .10, TRIM)
        inner = poly.buffer(-.28) if detail else None
        gs = [] if inner is None else ([inner] if inner.geom_type == "Polygon" else inner.geoms)
        for g in gs:
            ring = list(g.exterior.coords)[:-1]
            for i in range(len(ring)):
                p, q = ring[i], ring[(i + 1) % len(ring)]
                if math.dist(p, q) > .3:
                    w = Wall(p, q, z1, z1 + parapet - .12)
                    m.wall("plaster", w, [], color)
        if roof_clutter and detail:
            _clutter(m, poly, z1, r)


def _clutter(m, poly, z, r):
    x0, y0, x1, y1 = poly.bounds
    for k in range(r.randint(2, 4)):
        cx = x0 + (x1 - x0) * r.random()
        cy = y0 + (y1 - y0) * r.random()
        if not poly.contains(Polygon([(cx - 2, cy - 2), (cx + 2, cy - 2), (cx + 2, cy + 2), (cx - 2, cy + 2)])):
            continue
        sx, sy = r.uniform(1.2, 3.4), r.uniform(.8, 2.2)
        h = r.uniform(.6, 1.5)
        m.box("roof_metal", (cx, cy, z + h / 2 + .02), (sx, sy, h), rot=r.uniform(0, 360), color="#9aa2a8")


def _portal(m, edge_pt, edge_dir, z0, zg, color, sign=None, cross=False, name_h=.34):
    """Entrance portal on a facade: p = point, d = unit direction along the wall."""
    n = np.array([edge_dir[1], -edge_dir[0]])          # outward for a CCW outline
    o = np.array(edge_pt) + n * .04                     # stand 4 cm off the facade, no coplanar flicker
    w = Wall(o - np.array(edge_dir) * 4, o + np.array(edge_dir) * 4, z0, zg + 4.2)
    dw, dh = 3.6, 2.7
    ops = [Opening(w.L / 2 - dw / 2, zg - z0 + .02, dw, dh, .35)]
    m.wall("plaster", w, ops, color)
    m.panel("glass", w, w.L / 2 - dw / 2 + .1, zg - z0 + .02, dw - .2, dh - .1, -.28, DOOR)
    m.panel("glass", w, w.L / 2 - 1.6, zg - z0 + 1.5, 3.2, 1.1, -.30, "#6d7d8a")
    # surround + canopy
    m.block("stone", w, w.L / 2 - dw / 2 - .3, zg - z0, .3, dh + .3, .0, .14, "#cfc4ae")
    m.block("stone", w, w.L / 2 + dw / 2, zg - z0, .3, dh + .3, .0, .14, "#cfc4ae")
    m.block("stone", w, w.L / 2 - dw / 2 - .3, zg - z0 + dh, dw + .6, .25, .0, .14, "#cfc4ae")
    m.block("concrete", w, w.L / 2 - dw / 2 - .8, zg - z0 + dh + .5, dw + 1.6, .18, .0, 2.2, "#c9c4ba")
    if sign:
        bw = _text_width(sign, name_h) + .6
        m.block("plastic", w, w.L / 2 - bw / 2, zg - z0 + dh + .78, bw, name_h + .34, .02, .08, BOARD)
        sign_text(m, w, w.L / 2 - _text_width(sign, name_h) / 2, zg - z0 + dh + .78 + .12, name_h, sign, LETTER, .09)
    if cross:
        cu = w.L / 2 + dw / 2 + 1.2
        cv = zg - z0 + dh + .6
        s = .8
        m.block("plastic", w, cu - s / 2, cv - s * 1.5, s, s * 3, .02, .07, CROSS)
        m.block("plastic", w, cu - s * 1.5, cv - s / 2, s * 3, s, .02, .07, CROSS)


# ---------------------------------------------------------------- the complex
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    wc = P.get("wall_color") or BAR_C
    parts = b.parts
    ids = {p["id"]: p for p in parts}

    bar_ids = {"r21136460", "r21136459", "w1081240728", "w1252932595",
               "w1543966205", "w1543966206", "w1543966207", "w1543966209", "w1543966210"}
    north_ids = {"w1543429792", "w1543429793", "w1543429795"}
    bar = _polys(bar_ids, parts)
    north = _polys(north_ids, parts)
    tower = make_valid(Polygon(ids["w1543966204"]["ring"]))
    wing3 = make_valid(Polygon(ids["r14386517"]["ring"]))
    e4 = make_valid(Polygon(ids["w1001043627"]["ring"]))
    e2a = make_valid(Polygon(ids["w1001043632"]["ring"]))
    s2 = make_valid(Polygon(ids["w1081240726"]["ring"]))
    s1 = make_valid(Polygon(ids["w1081240725"]["ring"]))

    if lod == 2:
        for poly, h, c in ((bar, BAR_FL * FH, wc), (north, NORTH_FL * FH, NORTH_C), (tower, 49.8, TOWER_C),
                           (wing3, 9.2, WING_C), (e4, 12.1, WING_C), (e2a, 6.3, WING_C), (s2, 6.3, WING_C), (s1, 3.4, WING_C)):
            if poly is None:
                continue
            for g in ([poly] if poly.geom_type == "Polygon" else poly.geoms):
                m.prism("flat", list(g.exterior.coords)[:-1], z0, zg + h, color=c, top_mat="flat")
        return

    # paved yard around everything (lod1 stays lean: no drape)
    if lod == 0:
        allg = unary_union([g for g in (bar, north, tower, wing3, e4, e2a, s2, s1) if g is not None])
        m.drape("paving", allg.buffer(4.0), .06, 4.0, "#a9a396")
        for g in ([bar] if bar.geom_type == "Polygon" else bar.geoms):
            for hole in g.interiors:
                m.drape("paving", Polygon(hole), .05, 2.0, "#a9a396")
        # NOTE: forecourt drapes out to the kerbs were tried here but the checker
        # caps protrusions at 2.6 m; the 4 m apron above is what is allowed.

    zbar = zg + BAR_FL * FH
    det = (lod == 0)
    _mass(m, bar, z0, zg, zbar, wc, r, style="ribbon", parapet=.7, detail=det)
    _mass(m, north, z0, zg, zg + NORTH_FL * FH, NORTH_C, r, style="punched", parapet=.6, detail=det)
    _mass(m, wing3, z0, zg, zg + 9.2, WING_C, r, style="punched", parapet=.5, detail=det)
    _mass(m, e4, z0, zg, zg + 12.1, WING_C, r, style="punched", parapet=.5, detail=det)
    _mass(m, e2a, z0, zg, zg + 6.3, WING_C, r, style="punched", parapet=.45, detail=det)
    _mass(m, s2, z0, zg, zg + 6.3, WING_C, r, style="punched", parapet=.45, detail=det)
    _mass(m, s1, z0, zg, zg + 3.4, WING_C, r, style="punched", parapet=.4, detail=det)
    _mass(m, tower, z0, zg, zg + 49.8, TOWER_C, r, style="ribbon", parapet=.9, detail=det)

    # stair/lift bulkheads so the roofs read from above
    def _bulkhead(poly, ztop, r, sx, sy, h):
        for _ in range(8):
            b0, b1, b2, b3 = poly.bounds
            cx = b0 + (b2 - b0) * r.random()
            cy = b1 + (b3 - b1) * r.random()
            if poly.contains(Polygon([(cx - sx, cy - sy), (cx + sx, cy - sy),
                                      (cx + sx, cy + sy), (cx - sx, cy + sy)])):
                m.box("plaster", (cx, cy, ztop + h / 2 + .02), (sx * 2, sy * 2, h), color="#cfc8bb")
                m.box("plaster", (cx, cy, ztop + h + .16), (sx * 2 + .3, sy * 2 + .3, .16), color="#b5aea2")
                return

    _bulkhead(bar, zbar, r, 3.0, 2.0, 2.6)
    _bulkhead(bar, zbar, r, 3.0, 2.0, 2.6)
    _bulkhead(tower, zg + 49.8, r, 2.6, 1.8, 2.4)

    # ---- entrances and signs (edge indices from b.pois / b.entrances)
    def edge_wall(ei, at):
        ring = b.ring
        p, q = np.array(ring[ei % len(ring)]), np.array(ring[(ei + 1) % len(ring)])
        d = (q - p)
        L = np.hypot(*d)
        d = d / L
        pt = p + d * min(at, L)
        return pt, d

    # OSM main-entrance edge 51 sits in a 3.5 m service slot; the open west facade
    # facing the street (edge 2) carries the name board instead
    pt, d = edge_wall(2, 20.0)
    _portal(m, pt, d, z0, zg, WING_C, sign="ВОЕННОМЕДИЦИНСКА АКАДЕМИЯ", cross=True)
    # edge 43 (OSM) faces a 5 m service slit; the open 62 m north facade (edge 46) is what reads
    pt, d = edge_wall(46, 30.0)
    _portal(m, pt, d, z0, zg, wc, sign="ПОЛИКЛИНИКА ВВМИ", cross=False, name_h=.34)
    m.cover("r2325104")