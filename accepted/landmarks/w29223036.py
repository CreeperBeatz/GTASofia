"""Geological Exploration Faculty (МГУ "Св. Иван Рилски", Дървеница-север): a folded
four-storey strip of the 1970s campus plan. Faded warm-grey plaster over a grey plinth,
a regular 3.2 m bay of recessed windows with pale frames and concrete sills, thin
string courses at every floor, a flat roof behind a 0.9 m parapet with a stair bulkhead
and vents, and at the north-west corner the entrance: a recessed portal under a thin
concrete canopy, steps down the slope and the faculty name in dark block letters.

Params: wall_color, wall_color2, accent, roof_color, height, levels."""
import math
import numpy as np
from ks import Wall, Opening, rng, ground
from arch.utility import _ccw, walls, _tint

PLASTER = "#c6c2b3"        # sun-faded warm grey plaster
PLASTER2 = "#b8b4a6"       # shaded / patched plaster
TRIM = "#e9e5d7"           # pale frame and string-course trim
PLINTH = "#8f8b82"         # grey plinth and steps
GLASS = "#46525b"          # dark blue-grey window glass
INSET = "#20262b"          # unlit interior seen behind the glass
FRAME = "#d9d6ce"          # window frames, off-white PVC
ROOF = "#7d8078"           # flat roof deck
CONC = "#a5a199"           # canopy, sills, steps
LETTER = "#3c4147"         # dark name letters
DOOR = "#4c5a52"           # muted green entrance leaves
PIPE = "#8e8b83"

ENT_U = 3.59               # entrance along the long north-west facade (edge 1)
SIGN1 = "ГЕОЛОГОПРОУЧВАТЕЛЕН"
SIGN2 = "ФАКУЛТЕТ"

# ---------------------------------------------------------------- block letters (5x7 grid)
GLYPHS = {
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (4, 1, 5, 3), (1, 0, 5, 1)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "К": [(0, 0, 1, 7), [(1, 3.5), (1, 4.7), (5, 7)], [(1, 2.3), (1, 3.5), (5, 0)]],
    "Л": [(0, 6, 5, 7), [(0, 0), (1.2, 0), (1.2, 6), (.2, 6)], [(3.8, 0), (5, 0), (4.8, 6), (3.8, 6)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "У": [(1.95, 0, 3.05, 3.4), [(0, 7), (1.1, 7), (3.05, 3.4), (1.95, 3.4)],
          [(3.9, 7), (5, 7), (3.05, 3.4), (1.95, 3.4)]],
    "Ч": [(0, 0, 1, 7), (1, 3, 4, 4), (4, 3, 5, 7)],
    "Ф": [(2.1, 0, 2.9, 7), (1, 5, 2.1, 6), (2.9, 5, 4, 6), (0, 2, 1, 5), (4, 2, 5, 5),
          (1, 1, 2.1, 2), (2.9, 1, 4, 2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _solid(m, w, q, n0, n1, color):
    """One convex polygon extruded from n0 to n1 on the wall frame."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri("flat", np.array([out[0], out[i], out[i + 1]]), None, color)
        m.tri("flat", np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        des = np.array([w.d[0] * dv / L, w.d[1] * dv / L, -du / L])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad("flat", *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=.03, depth=.07):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, list):
                    q = [(u + a * s, v + b * s) for a, b in _quad_ccw(st)]
                else:
                    q = [(u + a * s, v + b * s) for a, b in
                         _quad_ccw([(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])])]
                _solid(m, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- wall helpers
def _gband(m, w, rects, top, off, color):
    """Band from the wall foot to `top`, split around rectangular openings."""
    segs = [(0.0, w.L, 0.0, top)]
    for u0, u1, v0, v1 in rects:
        u0, u1 = max(u0, .02), min(u1, w.L - .02)
        if u1 - u0 < .04 or v0 >= top - .02 or v1 <= 0:
            continue
        out = []
        for a0, a1, b0, b1 in segs:
            if u1 <= a0 + 1e-6 or u0 >= a1 - 1e-6:
                out.append((a0, a1, b0, b1))
                continue
            out.append((a0, u0, b0, b1))
            out.append((u1, a1, b0, b1))
            if v0 > b0 + .02:
                out.append((u0, u1, b0, v0))
            if b1 > v1 + .02:
                out.append((u0, u1, v1, b1))
        segs = [s for s in out if s[1] - s[0] > .02 and s[3] - s[2] > .02]
    for a0, a1, b0, b1 in segs:
        m.panel("concrete", w, a0, b0, a1 - a0, b1 - b0, off, color)


def _roof(m, ring, holes, z, r, rc, wc, parapet):
    """Flat roof: dark membrane, plaster parapet, light concrete coping so the edge
    reads from the street, a few mottled patches clipped to the roof shape."""
    from shapely.geometry import Polygon, box
    R = _ccw(ring)
    m.polygon("flat", R, z, holes, _tint(rc, .9))
    poly = Polygon(R, holes)
    for _ in range(3):                                   # mottled membrane patches
        p = poly.representative_point()
        g = box(p.x + r.uniform(-12, 2), p.y + r.uniform(-12, 2),
                p.x + r.uniform(2, 14), p.y + r.uniform(2, 10)).intersection(poly)
        if g.area > 3:
            m.shape("flat", g, z + .02, _tint(rc, r.uniform(.8, 1.15)))
    t = .12
    m.sweep("plaster", [(-t, 0.), (-t, parapet), (t, parapet), (t, 0.)], R, z, closed=True, color=_tint(wc, 1.05))
    m.sweep("concrete", [(-.16, parapet - .02), (-.16, parapet + .09), (.16, parapet + .09), (.16, parapet - .02)],
            R, z, closed=True, color=_tint(CONC, 1.1))


def _win(m, w, u, v, wd, h, r):
    """Institutional window in a cut opening: recessed glass, pale frame, mullion, sill."""
    m.panel("glass", w, u + .04, v + .04, wd - .08, h - .08, -.07, _tint(GLASS, r.uniform(.92, 1.1)))
    m.panel("flat", w, u + .04, v + .04, wd - .08, h - .08, -.32, _tint(INSET, r.uniform(.9, 1.15)))
    if r.random() < .25:                                   # half-lowered blind on some flats
        bh = (h - .08) * r.uniform(.25, .55)
        m.panel("fabric", w, u + .04, v + .04 + h - .08 - bh, wd - .08, bh, -.05,
                r.choice(("#c8c5ba", "#b4b1a5", "#bfbcb1")))
    fc = FRAME if r.random() > .12 else "#8f8a7e"          # the odd renewed window has a darker frame
    ns = 2 if wd > 1.7 and r.random() < .4 else 1
    m.block("pvc", w, u - .06, v - .05, .1, h + .1, .01, .07, fc)
    m.block("pvc", w, u + wd - .04, v - .05, .1, h + .1, .01, .07, fc)
    m.block("pvc", w, u - .06, v + h - .01, wd + .12, .09, .01, .07, fc)
    for k in range(1, ns + 1):
        m.block("pvc", w, u + wd * k / (ns + 1) - .035, v, .07, h, .0, .06, fc)
    m.block("concrete", w, u - .1, v - .1, wd + .2, .09, .01, .13, _tint(CONC, r.uniform(.95, 1.05)))


def _entrance(m, w, uc, gv, r, wide=2.2, sign=None):
    """Recessed portal, leaves, thin canopy, steps down to the street."""
    hw = wide / 2.0
    m.block("concrete", w, uc - hw - .18, gv, .18, 2.62, .0, .07, _tint(CONC, .92))
    m.block("concrete", w, uc + hw, gv, .18, 2.62, .0, .07, _tint(CONC, .92))
    m.block("concrete", w, uc - hw - .18, gv + 2.45, wide + .36, .17, .0, .07, _tint(CONC, .92))
    m.panel("glass", w, uc - hw + .06, gv + 2.06, wide - .12, .36, -.05, _tint(GLASS, .9))
    m.panel("flat", w, uc - hw + .06, gv + 2.06, wide - .12, .36, -.32, INSET)
    m.panel("metal_dark", w, uc - hw + .05, gv + .02, hw - .07, 2.02, -.06, DOOR)
    m.panel("metal_dark", w, uc + .02, gv + .02, hw - .07, 2.02, -.06, _tint(DOOR, 1.12))
    m.block("metal_dark", w, uc - .03, gv, .06, 2.42, -.05, .0, _tint(DOOR, .7))
    m.panel("glass", w, uc - hw + .14, gv + 1.3, hw - .28, .6, -.04, _tint(GLASS, 1.15))   # vision lights
    m.panel("glass", w, uc + .14, gv + 1.3, hw - .28, .6, -.04, _tint(GLASS, 1.15))
    for du in (-hw / 2, hw / 2):
        m.block("metal_dark", w, uc + du - .02, gv + 1.0, .04, .5, -.04, .0, "#3f4245")
    m.block("concrete", w, uc - hw - .5, gv + 2.62, wide + 1.0, .22, .0, 1.25, CONC)   # canopy
    m.block("concrete", w, uc - hw - .5, gv + 2.62, wide + 1.0, .22, 1.25, 1.33, _tint(CONC, .85))
    # steps down the slope to the pavement
    p = w.at(uc, 0, .9)
    g = ground(p[0], p[1])
    drop = gv - (g - w.z0)
    if drop > .12:
        nst = max(3, round(drop / .165))
        ris, tread = drop / nst, .3
        zb = g - .3
        for k in range(nst):
            c = w.at(uc, 0, (k + .5) * tread)
            top = gv - ris * (k + 1)
            m.box("concrete", (c[0], c[1], (top + zb) / 2), (wide + .8, tread, top - zb), w.angle,
                  _tint(CONC, r.uniform(.94, 1.06)))
        c = w.at(uc, 0, nst * tread + .45)
        m.box("concrete", (c[0], c[1], g - .06), (wide + 1.4, .9, .14), w.angle, _tint(CONC, .9))
    if sign:
        h = .55
        w1 = text_width(sign[0], h)
        block_text(m, w, min(max(uc - w1 / 2, .3), w.L - w1 - .3), gv + 3.42, sign[0], h, LETTER)
        w2 = text_width(sign[1], h)
        block_text(m, w, min(max(uc - w2 / 2, .3), w.L - w2 - .3), gv + 2.80, sign[1], h, LETTER)


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.get("holes") or []
    n = len(ring)
    z0, zg = b.z0, b.zg
    z1 = zg + (P.get("height") or b.height)
    gv = zg - z0
    levels = P.get("levels") or b.get("levels") or 4
    st = (z1 - zg) / levels
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    tc = P.get("accent") or TRIM
    ws = walls(ring, holes, z0, z1)
    ents = [(e["edge"], e["at"]) for e in (b.get("entrances") or [])]
    party = {e["i"] for e in (b.get("edges") or []) if (e.get("party") or 0) > .5}

    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return

    for i, (e, w) in enumerate(ws):
        wt = _tint(wc, r.uniform(.97, 1.03))   # per-wall plaster tone, so wings differ
        if w.L < 1.2:
            m.wall("plaster" if lod == 0 else "flat", w, color=wt)
            continue
        inner = i >= n                       # courtyard wall
        ent_u = next((a for ei, a in ents if ei == i), None)
        if lod == 1:
            # cheap version: one dark glass strip per floor, no cut openings
            m.wall("flat", w, color=wc)
            if i not in party:
                for f in range(levels):
                    v0 = gv + f * st + (.85 if f == 0 else .95)
                    hgt = 2.35 if f == 0 else 1.95
                    if w.L > 2.2:
                        m.panel("glass", w, 1.0, v0, w.L - 2.0, hgt, .02, GLASS)
                _gband(m, w, [], gv + .55, .03, PLINTH)
                if ent_u is not None and ent_u < w.L:
                    m.panel("wood", w, min(max(ent_u, 1.6), w.L - 1.6) - 1.0, gv + .02, 2.0, 2.3, .05, DOOR)
            continue
        op = []
        if i not in party:
            for f in range(levels):
                v0 = gv + f * st + (.85 if f == 0 else .95)
                hgt = 2.35 if f == 0 else 1.95
                nb = max(1, round(w.L / 3.2))
                s = w.L / nb
                wd = min(2.1, s - 1.15)
                if wd < .8:
                    continue
                for k in range(nb):
                    c = (k + .5) * s
                    if c < 1.1 or c > w.L - 1.1:
                        continue
                    if ent_u is not None and f == 0 and abs(c - ent_u) < 3.0:
                        continue
                    op.append(Opening(k * s + (s - wd) / 2, v0, wd, hgt, .16))
            if ent_u is not None and ent_u < w.L:
                op.append(Opening(min(max(ent_u, 1.6), w.L - 1.6) - 1.1, gv, 2.2, 2.45, .16))
        cut = m.wall("plaster" if lod == 0 else "flat", w, op, wt)
        rects = [(o.u, o.u + o.w, o.v, o.v + o.h) for o in cut]
        if i in party:
            rects = []
        if lod == 0:
            _gband(m, w, rects, gv + .55, .03, _tint(PLINTH, .95))
            for o in cut:
                if o.v < gv + .1:
                    continue                  # the door opening, filled by _entrance
                _win(m, w, o.u, o.v, o.w, o.h, r)
            if ent_u is not None and ent_u < w.L:
                _entrance(m, w, min(max(ent_u, 1.6), w.L - 1.6), gv, r,
                          sign=(SIGN1, SIGN2) if i == 1 else None)
            # rain streaks under the eaves and patched panels: not factory-clean
            if w.L > 6:
                for k in range(r.randint(2, 4)):
                    pw, hg = r.uniform(.1, .22), r.uniform(.8, min(2.6, w.H * .6))
                    pu = r.uniform(.2, max(.3, w.L - .2 - pw))
                    if not any(pu + pw < o.u or pu > o.u + o.w for o in cut):
                        m.panel("plaster", w, pu, w.H - hg - .1, pw, hg, .02, _tint(wc, r.uniform(.72, .88)))
                for k in range(r.randint(1, 2)):
                    pw, ph = r.uniform(1.2, 2.6), r.uniform(.8, 1.5)
                    pu = r.uniform(.3, max(.4, w.L - .3 - pw))
                    pv = r.uniform(gv + .8, max(gv + .9, w.H - ph - .3))
                    if not any(not (pu + pw < o.u or pu > o.u + o.w or pv + ph < o.v or pv > o.v + o.h) for o in cut):
                        m.panel("plaster", w, pu, pv, pw, ph, .02, _tint(PLASTER2, r.uniform(.94, 1.08)))
        if not inner and w.L > 4 and r.random() < .5:
            u = r.choice([.35, w.L - .44])
            m.block("metal", w, u, 0, .09, w.H - .3, .04, .13, PIPE)      # downpipe

    # string courses at every floor line
    prof = [(-.02, 0), (.09, .05), (.09, .17), (-.02, .22)]
    for f in range(1, levels):
        m.sweep("plaster", prof, ring, zg + f * st, closed=True, color=tc)
    _roof(m, ring, holes, z1, r, rc, wc, .9 if lod == 0 else .7)

    if lod == 0:
        # stair bulkhead with a door, roof vents, pipes and an AC unit
        from shapely.geometry import Polygon, Point
        poly = Polygon(ring)
        p = poly.representative_point()
        ang = max(((math.dist(ring[i], ring[(i + 1) % n]),
                    math.degrees(math.atan2(ring[(i + 1) % n][1] - ring[i][1],
                                            ring[(i + 1) % n][0] - ring[i][0])))
                   for i in range(n)), key=lambda t: t[0])[1]
        m.box("plaster", (p.x, p.y, z1 + 1.3), (4.6, 3.2, 2.6), ang, _tint(wc, 1.02))
        m.box("plaster", (p.x, p.y, z1 + 2.66), (4.8, 3.4, .12), ang, tc)
        ra = math.radians(ang)
        m.box("metal_dark", (p.x + math.sin(ra) * 1.62, p.y - math.cos(ra) * 1.62, z1 + .98),
              (.95, .1, 1.96), ang, _tint(DOOR, .8))
        for k in range(4):
            for _ in range(12):
                vx, vy = p.x + r.uniform(-10, 10), p.y + r.uniform(-10, 10)
                if poly.contains(Point(vx, vy)):
                    break
            else:
                continue
            m.box("concrete", (vx, vy, z1 + r.uniform(.25, .45)),
                  (r.uniform(.8, 1.5), r.uniform(.6, 1.0), r.uniform(.5, .9)), r.uniform(0, 180),
                  _tint(CONC, r.uniform(.9, 1.05)))
        m.tube("metal", [(p.x + 3.2, p.y - 1.6, z1), (p.x + 3.2, p.y - 1.6, z1 + 1.7)], .09, 6, "#77756c")
        m.tube("metal", [(p.x - 4.5, p.y + 2.2, z1), (p.x - 4.5, p.y + 2.2, z1 + 1.2)], .07, 6, "#77756c")
        for _ in range(12):
            vx, vy = p.x + r.uniform(-8, 8), p.y + r.uniform(-8, 8)
            if poly.contains(Point(vx, vy)):
                break
        else:
            vx, vy = p.x, p.y
        m.box("metal", (vx, vy, z1 + .38), (1.2, .9, .76), r.uniform(0, 180), _tint(CONC, 1.05))
    m.cover(b.id)