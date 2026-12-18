"""Мегапарк (Megapark), бул. Цариградско шосе 115Г — the glass office complex at the
crossing with бул. Александър Малинов: 19 mapped parts stepping up the site, four of them
the real 63.9 m / 18-floor towers (two of which rise through holes in the 7-storey podium),
the rest a 20.8–49.8 m stepped curtain-wall slab, plus single-storey glazed link halls.
The photo (The Mall side, CC BY-SA Marcian) shows the language: blue-green glass curtain
wall, dark spandrel band over every floor slab, thin metal mullions at ~1.6 m, a few
top-hung windows standing open, dark base band at the street, flat roof with a thin metal
fascia. Entrances: the two mapped ones both land on the SW podium (Tsarigradsko side and
SE side): recessed glass hall, concrete canopy, and the name in white stroke letters on a
dark board above the main one.

Data parts: 19 prisms, heights 3.4 (5 link halls) … 63.9 m (4 towers); podium r14994034
with two holes (= rings of towers w1120936210/211) and r14994035 with one hole
(= tower w1120936216).

Params: wall_color2 (curtain glass tone), roof_color (deck)."""
import math
import numpy as np
from ks import Wall, Opening, rng
from shapely.geometry import Polygon

BAY = 1.6                 # mullion spacing, m
MULL_W = 0.10             # mullion face width, m
SPAND = 0.85              # dark spandrel band over each floor slab, m
GLASS = ["#7c9fab", "#89aeb9", "#739aa8", "#93b2ba", "#82a5b0"]   # muted teal-blues, per part
FRAME = "#41474d"         # mullions / fascia
FASC = "#5a6066"
DECK = "#67655f"          # roof bitumen, cool grey
CLAD = "#a9a59c"          # clad base of the podium: grey panels
CLADF = "#b3afa6"         # its vertical fins
RIBBON = "#31363b"        # dark glass ribbon over the slab lines of the clad base
HALL = "#39434b"          # entrance recess glass, darker than the curtain
BOARD = "#23272b"         # name board
LETTER = "#e9e7e1"

# ------------------------------------------------------------- stroke font (5 x 7 cell)
SEG = {
    "А": [((0.5, 0), (0.5, 7)), ((4.5, 0), (4.5, 7)), ((0.5, 6.4), (4.5, 6.4)), ((0.5, 3.1), (4.5, 3.1))],
    "Е": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.5, 6.4)), ((0.6, 3.3), (4.0, 3.3)), ((0.6, 0.6), (4.5, 0.6))],
    "Г": [((0.6, 7), (4.5, 7)), ((0.6, 0), (0.6, 7))],
    "Д": [((1.6, 6.4), (3.4, 6.4)), ((1.6, 6.4), (1.0, 0.9)), ((3.4, 6.4), (4.0, 0.9)),
          ((0.5, 0.9), (4.5, 0.9)), ((1.0, 0.9), (1.0, 0.0)), ((4.0, 0.9), (4.0, 0.0))],
    "К": [((0.6, 0), (0.6, 7)), ((0.6, 3.4), (4.4, 7)), ((0.6, 3.4), (4.4, 0))],
    "М": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.3), (2.5, 2.6)), ((2.5, 2.6), (4.4, 6.3))],
    "П": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.4), (4.4, 6.4))],
    "Р": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.4), (4.3, 3.4)), ((4.3, 3.5), (4.3, 6.3))],
}


def sign_width(s, h):
    sc = h / 7.0
    return sum(sc * (6.0 if c != " " else 3.0) for c in s)


def text(m, w, u, v, h, s, color, n=.06, t=.95):
    """Stroke Cyrillic letters, flat on a wall at offset n. u, v = lower-left of the text."""
    sc = h / 7.0
    th = t * sc
    x = u
    for ch in s:
        for (x0, y0), (x1, y1) in SEG.get(ch, ()):
            ax, ay = x + x0 * sc, v + y0 * sc
            bx, by = x + x1 * sc, v + y1 * sc
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1
            px, py = -dy / L * th / 2, dx / L * th / 2
            ex, ey = dx / L * th / 2, dy / L * th / 2
            m.quad("plastic", w.at(ax - ex + px, ay - ey + py, n), w.at(ax - ex - px, ay - ey - py, n),
                   w.at(bx + ex - px, by + ey - py, n), w.at(bx + ex + px, by + ey + py, n), color)
        x += sc * (6.0 if ch != " " else 3.0)
    return x - u


def tint(h, f):
    r, g, bl = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(bl * f)))


def _edges(ring):
    pts = [tuple(p[:2]) for p in ring]
    return list(zip(pts, pts[1:] + pts[:1]))


def _ov(w1, w2):
    """(lo, hi) along w1 where w2 is collinear and overlapping, else None."""
    (a1, a2), (b1, b2) = w1, w2
    a1, a2, b1, b2 = (np.array(p, float) for p in (a1, a2, b1, b2))
    d1 = a2 - a1
    L1 = float(np.linalg.norm(d1))
    d1 /= L1
    d2 = b2 - b1
    d2 /= float(np.linalg.norm(d2))
    if abs(abs(d1 @ d2) - 1) > 1e-6:
        return None
    if abs(d1[0] * (b1 - a1)[1] - d1[1] * (b1 - a1)[0]) > 1e-6:
        return None
    t1, t2 = float((b1 - a1) @ d1), float((b2 - a1) @ d1)
    lo, hi = max(min(t1, t2), 0.0), min(max(t1, t2), L1)
    return (lo, hi) if hi - lo > 0.05 else None


def _pushed(p, q, off=.05):
    """Same wall, moved `off` into the part (hidden against a taller neighbour)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L                      # inward for a CCW ring
    return (p[0] + nx * off, p[1] + ny * off), (q[0] + nx * off, q[1] + ny * off)


def _clad(m, w, ops, vg, lv, uh, vt, ent, lod):
    """Clad base (the 20.8 m podium and the single-storey link halls): grey panels,
    vertical fins on the bay lines, dark glass ribbon over the slab lines and a dark
    storefront band at the street — the photo shows no curtain glass down there."""
    m.wall("concrete", w, ops, color=CLAD)
    if lod == 2:
        return
    gh = min(uh + .55, vt - vg - .15)                  # storefront band height

    def ribbon(u0, u1, v, h):
        if u1 - u0 > .2:
            m.panel("glass", w, u0, v, u1 - u0, h, .05, RIBBON)

    if ent is not None:
        ribbon(0, ent - 2.7, vg, gh)
        ribbon(ent + 2.7, w.L, vg, gh)
    else:
        ribbon(0, w.L, vg, gh)
    if lod == 1:
        stp = 2 if lv > 12 else 1
        for f in range(1, lv, stp):
            ribbon(0, w.L, vg + f * uh - .4, .8)
        return
    nf = max(0, int(w.L // 1.6))                       # vertical fins
    for k2 in range(1, nf + 1):
        u = k2 * 1.6
        if ent is not None and abs(u - ent) < 3.1:
            continue
        m.block("concrete", w, u - .07, vg, .14, vt - vg - .55, 0, .13, CLADF)
    for f in range(1, lv):                             # ribbon over each slab line
        v = vg + f * uh - .40
        if ent is not None and v < vg + 3.3:
            ribbon(0, ent - 2.7, v, .8)
            ribbon(ent + 2.7, w.L, v, .8)
        else:
            ribbon(0, w.L, v, .8)


def _hall(m, w, u, vg, lod):
    wide, hh, dh, d = 5.0, 3.1, 2.3, 1.0
    m.panel("glass", w, u - wide / 2, vg, wide, hh, -d, HALL)
    m.block("metal_dark", w, u - wide / 2 - .12, vg, .12, hh, -d, 0, FRAME)
    m.block("metal_dark", w, u + wide / 2, vg, .12, hh, -d, 0, FRAME)
    m.block("metal_dark", w, u - wide / 2, vg + hh - .1, wide, .1, -d, 0, FRAME)
    if lod == 0:
        for u0 in (u - 1.0, u + .05):
            m.panel("glass", w, u0, vg + .05, .95, dh, -d + .03, tint(HALL, 1.2))
            m.block("metal_dark", w, u0 - .03, vg, .06, dh + .12, -d, -d + .09, FRAME)
        m.block("metal_dark", w, u - 1.03, vg + dh + .05, 2.06, .08, -d, -d + .09, FRAME)
    m.block("concrete", w, u - wide / 2 - 1.2, vg + hh + .1, wide + 2.4, .16, 0, 2.6, "#b5b1a8")
    for s in (-1, 1):
        m.block("metal_dark", w, u + s * (wide / 2 + 1.0) - .06, vg, .12, hh + .1, 2.35, 2.49, FRAME)
    m.block("concrete", w, u - wide / 2 - .4, vg - .13, wide + .8, .13, 0, .5, "#aaa69d")


def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    parts = b["parts"] or [dict(b, ring=b["ring"], holes=b["holes"])]
    infos = []
    for p in parts:
        ring = [tuple(q[:2]) for q in p["ring"]]
        lv = int(p.get("levels") or max(1, round(p["height"] / 3.55)))
        infos.append(dict(id=p["id"], ring=ring, edges=_edges(ring),
                          holes=[[tuple(q[:2]) for q in h] for h in (p.get("holes") or [])],
                          h=float(p["height"]), lv=lv, ztop=zg + float(p["height"]),
                          area=float(Polygon(ring, [[tuple(q[:2]) for q in h] for h in (p.get("holes") or [])]).area),
                          push=[False] * len(ring)))
    byid = {i["id"]: i for i in infos}
    # a wall against a taller (or, on ties, lower-id) neighbour is hidden: push it in, plain
    for i, pi in enumerate(infos):
        for j, qi in enumerate(infos):
            if i == j or not (qi["ztop"] > pi["ztop"] + .05 or (abs(qi["ztop"] - pi["ztop"]) <= .05 and qi["id"] < pi["id"])):
                continue
            for k, w1 in enumerate(pi["edges"]):
                if pi["push"][k]:
                    continue
                for w2 in qi["edges"]:
                    if _ov(w1, w2):
                        pi["push"][k] = True
                        break
    deck = P.get("roof_color") or DECK
    for i, pi in enumerate(infos):
        r2 = rng(b.id, "part", pi["id"])
        glass = P.get("wall_color2") or r2.choice(GLASS)
        vg = zg - z0                                   # floor level in wall coords
        uh = pi["h"] / pi["lv"]                        # floor-to-floor of this part
        ztop, lv = pi["ztop"], pi["lv"]
        small = pi["area"] < 120
        for k, (p, q) in enumerate(pi["edges"]):
            if lod == 2:
                break
            if pi["push"][k]:
                p2, q2 = _pushed(p, q)
                m.wall("glass_curtain", Wall(p2, q2, z0, ztop), color=tint(glass, .78))
                continue
            w = Wall(p, q, z0, ztop)
            if w.L < 1.2:
                m.wall("glass_curtain", w, color=glass)
                continue
            ent = None
            if pi["id"] == "r14994034":
                if k == 0:
                    ent = 28.06
                elif k == 1:
                    ent = 7.76
            has_ent = bool(ent) and ent + 2.8 < w.L
            ops = [Opening(ent - 2.6, vg, 5.2, 3.2, 1.0)] if has_ent else []
            if lod == 2:
                continue                               # prisms below
            clad = pi["id"] == "r14994034" or pi["h"] < 5.0
            if clad:
                _clad(m, w, ops, vg, lv, uh, ztop - z0, ent if has_ent else None, lod)
                if has_ent:
                    _hall(m, w, ent, vg, lod)
                    if k == 0 and lod == 0:            # name board over the main entrance
                        tw = sign_width("МЕГАПАРК", .78)
                        vb = vg + 3.55
                        m.block("flat", w, ent - tw / 2 - .45, vb - .18, tw + .9, 1.12, -.06, .30, BOARD)
                        text(m, w, ent - tw / 2, vb, .78, "МЕГАПАРК", LETTER, n=.32)
                continue
            m.wall("glass_curtain", w, ops, color=glass)
            if has_ent:
                _hall(m, w, ent, vg, lod)
                if k == 0 and lod == 0:
                    tw = sign_width("МЕГАПАРК", .78)
                    vb = vg + 3.55
                    m.block("flat", w, ent - tw / 2 - .45, vb - .18, tw + .9, 1.12, -.06, .30, BOARD)
                    text(m, w, ent - tw / 2, vb, .78, "МЕГАПАРК", LETTER, n=.32)
            if lod == 1:                               # stripes only, two floors per stripe
                stp = 2 if lv > 12 else 1
                for f in range(1, lv, stp):
                    m.panel("glass_curtain", w, .3, vg + f * uh - .35, w.L - .6, SPAND * stp, .03,
                            tint(glass, .64 + .04 * ((f + int(w.L)) % 3) / 2))
                m.panel("glass_curtain", w, .3, vg, w.L - .6, min(uh + .8, 3.6), .03, tint(glass, .58))
                continue
            # lod 0: mullion grid above the base band, spandrels, a few windows open
            nb = max(1, int(w.L // BAY))
            unit = w.L / nb
            gh = min(uh + .8, 3.6)
            m.panel("glass_curtain", w, 0, vg, w.L, gh, .03, tint(glass, .55))       # dark base band
            m.panel("flat", w, 0, vg + gh, w.L, .35, .05, FRAME)
            v0 = vg + gh + .35                                 # mullions stop above the band
            for k2 in range(nb + 1):                               # mullions on the bay lines
                u = min(w.L, k2 * unit)
                m.block("metal_dark", w, u - MULL_W / 2, v0, MULL_W, (ztop - z0) - v0 - .75, 0, .10, FRAME)
            for f in range(1, lv):
                m.panel("glass_curtain", w, 0, vg + f * uh - .35, w.L, SPAND + .35, .03,
                        tint(glass, .62 + .04 * ((f + int(w.L)) % 3) / 2))
            rw = rng(b.id, "open", pi["id"], k)
            for f in range(1, lv):
                vf = vg + f * uh + .5
                vh = uh - SPAND - .55
                if vh < .8:
                    continue
                for k2 in range(nb):
                    if rw.random() < .012:
                        u0, bw = (k2 + .5) * unit + .12, unit - .24
                        m.quad("glass", w.at(u0, vf, .05), w.at(u0 + bw, vf, .05),
                               w.at(u0 + bw, vf + vh, .14), w.at(u0, vf + vh, .14), tint(glass, 1.06))
        if lod == 2:
            ring2 = list(Polygon(pi["ring"]).simplify(.5).exterior.coords)[:-1]
            if len(ring2) < 3:
                ring2 = pi["ring"]
            m.prism("flat", ring2, z0, ztop, color=CLAD if (pi["id"] == "r14994034" or pi["h"] < 5.0) else glass,
                    top_color=deck)
            continue
        # roof: deck, metal fascia band, a little plant
        poly = Polygon(pi["ring"], pi["holes"])
        m.polygon("roof_bitumen", pi["ring"], ztop, pi["holes"], deck)
        m.sweep("metal_dark", [(.02, -.5), (.02, .8), (.20, .8), (.20, -.5)], pi["ring"], ztop, closed=True, color=FASC)
        if lod == 0 and pi["area"] > 150:
            rw3 = rng(b.id, "hvac", pi["id"])
            cands = []
            xs = [p[0] for p in pi["ring"]]
            ys = [p[1] for p in pi["ring"]]
            for gx in np.arange(min(xs) + 4, max(xs) - 4, 7.0):
                for gy in np.arange(min(ys) + 4, max(ys) - 4, 7.0):
                    if poly.contains(Polygon([(gx - 2, gy - 1.5), (gx + 2, gy - 1.5), (gx + 2, gy + 1.5), (gx - 2, gy + 1.5)])):
                        cands.append((gx, gy))
            rw3.shuffle(cands)
            for (gx, gy) in cands[:1 + int(pi["area"] // 420)]:
                m.box("roof_metal", (gx, gy, ztop + .6), (4.0, 2.2, 1.2), rot=rw3.uniform(0, 180), color="#8b8f92")
                m.tube("metal", [(gx + 1.2, gy, ztop + 1.2), (gx + 1.2, gy, ztop + 2.1)], .12)
        if lod == 0 and pi["lv"] >= 16:                # stair / lift core on the tall slabs
            c = poly.centroid
            if poly.contains(c):
                rw4 = rng(b.id, "core", pi["id"])
                m.box("concrete", (c.x, c.y, ztop + 1.3), (5.0, 3.4, 2.6), rot=rw4.uniform(0, 180), color="#a9a59b")