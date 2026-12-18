"""Synergy Tower (Синърджи Тауър), бул. "Цариградско шосе" 111Р, Mladost 1.

A 2020s glass office complex. The OSM data splits it into three joined
volumes: a 17-storey SW bar (49.8 m) and a 10-storey NE bar (29.5 m) standing
side by side along one 55 m shared diagonal (so from the NE you see the
10-floor wing with the 17-floor tower rising behind its roof), and a
one-storey glass annexe (3.4 m) wedged into the NW corner between them.
Cladding, like Sofia's new office blocks: a muted blue-grey curtain wall -
1.5 m bays, a dark slab band under every floor line, aluminium mullions and
scattered lighter/darker panes - over a dark storefront ground floor with a
deep fascia carrying the tenant light-boxes (LaCoquette, The Food Lab,
INSAIT) and three entrance portals with cantilevered canopies (mapped: SE
end, NE facade, SW facade). "SYNERGY TOWER" stands in light letters on a
dark board above the parapet of the SW facade, a smaller board on the NE
facade. Flat roofs: parapet with coping, dark deck, roof plant, and a
red aviation light on a mast over the tall bar.

Params: wall_color (glass tint), accent (sign letters), roof_color (deck)."""
import math
from ks import Wall
from shapely.geometry import Polygon, Point

# ---- colours (muted, sun-faded)
GLASS = "#4f6675"          # base curtain-wall glass, muted blue-grey
TINTS = ["#4a606f", "#546b7b", "#475d6c", "#587080", "#4b6170", "#526978"]
SPAND = "#333d46"          # slab band under each floor line
MULL = "#7f878c"           # aluminium mullions
PLINTH = "#4c4f52"
GFGLASS = "#31414b"        # dark storefront glass
FASCIA = "#2b3137"         # deep fascia over the ground floor
DARK = "#23282d"           # portal surround
PAR_C = "#7c8285"          # parapet cladding, mid grey
COPING = "#70767a"
DECK = "#494c50"           # dark roof deck
PLANT = "#82888b"          # roof plant casings
CURB = "#5b5e60"
SIGNBOARD = "#22262b"
INK = "#f2f1ea"
CANOPY = "#3a4046"
CONC = "#8b8d8a"

GF = 4.4                   # ground-floor height
PAR = 1.0                  # parapet height, tower / wing 0.9 / annexe 0.45
BAY = 1.5                  # curtain-wall bay
POST = 3.0                 # storefront post spacing

# --------------------------------------------------------------- block letters (Latin caps, 5 x 7)
GL = {
    "A": [[(0, 0), (1.1, 0), (2.8, 7), (1.8, 7)], [(3.9, 0), (5, 0), (3.2, 7), (2.2, 7)], (1.5, 2.4, 3.5, 3.3)],
    "B": [(0, 0, 1, 7), (0, 6, 4.2, 7), (0, 3.1, 4.2, 4.1), (0, 0, 4.2, 1), (3.4, 3.7, 4.4, 6.7), (3.4, 0.3, 4.4, 3.5)],
    "C": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "D": [(0, 0, 1, 7), (0, 6, 4, 7), (0, 0, 4, 1), (3.2, 0, 4.2, 7)],
    "E": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.2, 4), (0, 0, 5, 1)],
    "F": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.4, 4)],
    "G": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1), (3.6, 0, 4.6, 3.5), (2.2, 2.8, 4.6, 3.8)],
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "I": [(2, 0, 3, 7)],
    "L": [(0, 0, 1, 7), (0, 0, 5, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 6.2), (1.2, 7), (5, 1.6), (5, 0.3)]],
    "O": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "Q": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1), [(3.1, 1.4), (4.1, 0.8), (5.0, -0.6), (4.0, -0.6)]],
    "R": [(0, 0, 1, 7), (0, 6, 4.2, 7), (3.4, 3.6, 4.4, 6.8), (0, 3.1, 4.2, 4.1), [(1.2, 3.1), (2.4, 3.1), (4.9, 0), (3.6, 0)]],
    "S": [(0, 6, 5, 7), (0, 3.4, 1, 7), (0, 3, 5, 4), (3.6, 0, 4.6, 3.6), (0, 0, 5, 1)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "U": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 0, 5, 1)],
    "Y": [[(0, 7), (1.2, 7), (3.0, 3.2), (2.0, 3.2)], [(3.8, 7), (5, 7), (3.0, 3.2), (2.0, 3.2)], (2.0, 0, 3.0, 3.4)],
    "W": [[(0, 7), (1.1, 7), (2.1, 0), (1.0, 0)], [(0.9, 0), (2.0, 0), (3.0, 5.4), (1.9, 5.4)],
          [(1.9, 5.4), (3.0, 5.4), (4.1, 0), (3.0, 0)], [(3.0, 0), (4.1, 0), (5, 7), (3.9, 7)]],
}


def _ccw(q):
    (ax, ay), (bx, by), (cx, cy) = q[0], q[1], q[2]
    return q if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else q[::-1]


def _text(m, w, u, v, h, s, color, n=.05):
    """Block Latin letters on wall w at offset n. u, v = lower-left. Returns width."""
    sc = h / 7.0
    x = u
    k = 0
    for ch in s:
        g = GL.get(ch.upper())
        if ch == " ":
            x += 3.0 * sc
            continue
        if g:
            for st in g:
                if isinstance(st, tuple):
                    st = [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(x + p[0] * sc, v + p[1] * sc) for p in st])
                m.quad("plastic", w.at(*q[0], n + .004 * k), w.at(*q[1], n + .004 * k),
                       w.at(*q[2], n + .004 * k), w.at(*q[3], n + .004 * k), color)
                k += 1
        x += 6.0 * sc
    return x - u


def _tw(s, h):
    return (len(s) * 6.0 - 1.0) * h / 7.0


# ------------------------------------------------------------------------ one volume
def _walls(ring, top, others, self_i):
    """(Wall, partial?) for the outline; an edge shared with a neighbour volume
    is dropped, or kept only above the neighbour's roof."""
    R = [tuple(q[:2]) for q in ring]
    out = []
    for i in range(len(R)):
        a, c = R[i], R[(i + 1) % len(R)]
        mid = Point((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        nb = None
        for j, (poly, t) in enumerate(others):
            if j == self_i:
                continue
            if poly.boundary.distance(mid) < .25:
                nb = t if nb is None else max(nb, t)
        if nb is not None and nb >= top - .05:
            continue
        z_from = min(b_z0, nb) if nb is not None else b_z0
        out.append((Wall(a, c, z_from, top), nb is not None))
    return out


b_z0 = -25.84


def _curtain(m, w, grid, glass, lod, r):
    """Curtain wall from w.z0 to w.z1: base glass, slab bands on the floor
    grid, scattered tinted panes, aluminium mullions."""
    L, H = w.L, w.H
    if L < .05 or H < .3:
        return
    m.panel("glass_curtain", w, 0, 0, L, H, 0.0, glass)
    lines = [z for z in grid if w.z0 + .2 <= z <= w.z1 - 1.0]
    if lod == 1:
        for gz in lines:
            m.panel("plastic", w, .02, gz - w.z0, L - .04, .75, .02, SPAND)
        return
    for gz in lines:
        m.panel("plastic", w, .02, gz - w.z0, L - .04, .75, .02, SPAND)
    strips = list(zip(lines, lines[1:]))
    nb = max(1, round(L / BAY))
    bay = L / nb
    for za, zb in strips:
        fh = zb - za
        if fh < 1.6:
            continue
        for k in range(nb):
            if r.random() < .12:
                m.panel("glass_curtain", w, k * bay + .07, za - w.z0 + .81, bay - .14,
                        fh - .87, .045, r.choice(TINTS))
    for k in range(nb + 1):
        m.block("metal", w, k * bay - .0275, 0, .055, H, .04, .10, MULL)


def _parapet(m, w, par, lod):
    L = w.L
    if L < .05:
        return
    m.wall("plastic", w, color=PAR_C)
    if lod == 0:
        m.block("metal", w, -.03, par - .07, L + .06, .09, -.02, .06, COPING)


def _ground(m, w, lod, pois_here, entr_here, r):
    """Plinth + dark storefront with fascia, posts, portals, tenant signs."""
    L, H = w.L, w.H                      # wall spans zg+0.35 .. zg+GF
    if L < .3:
        return
    m.panel("glass_shop", w, 0, 0, L, H - .95, 0.0, GFGLASS)
    m.panel("plastic", w, .02, H - .95, L - .04, .95, .02, FASCIA)
    nb = max(1, round(L / POST))
    for k in range(nb + 1):
        u = k * L / nb
        if u < .1 or u > L - .1:
            u = min(max(u, .1), L - .1)
        m.block("metal", w, u - .07, 0, .14, H - .95, .03, .15, MULL)
    for uc in entr_here:
        uc = min(max(uc, 2.7), L - 2.7)
        m.panel("plastic", w, uc - 2.4, 0, 4.8, H - .95, .03, DARK)
        m.panel("glass_shop", w, uc - 1.6, 0, 3.2, 2.6, .05, "#2c3a42")
        for du in (-.8, .8):
            m.block("metal", w, uc + du - .04, 0, .08, 2.6, .06, .12, MULL)
        if lod == 0:
            p0 = w.at(uc - 2.9, 0, 0)
            m.box("metal", (p0[0] + w.n[0] * 1.3, p0[1] + w.n[1] * 1.3, w.z0 + 3.62),
                  (5.8, 2.6, .18), w.angle, CANOPY)
    for name, uc in pois_here:
        if L < 2.0:
            continue
        uc = min(max(uc, 1.2), L - 1.2)
        twd = _tw(name, .5)
        _text(m, w, uc - twd / 2, H - .74, .5, name, INK, n=.06)


def build(b, m, lod, r, P):
    global b_z0
    b_z0 = b.z0
    zg = b.zg
    glass = P.get("wall_color") or GLASS
    ink = P.get("accent") or INK
    deck = P.get("roof_color") or DECK
    ps = {int(p["levels"]): p for p in b.parts}
    tp, wp, ap = ps[17], ps[10], ps[1]
    tops = {17: zg + tp["height"], 10: zg + wp["height"], 1: zg + ap["height"]}
    vols = [(17, tp), (10, wp), (1, ap)]
    polys = [Polygon([tuple(q[:2]) for q in p["ring"]]) for _, p in vols]
    others = [(polys[i], tops[lv]) for i, (lv, _) in enumerate(vols)]

    # ---- far away: massing only
    if lod == 2:
        for i, (lv, p) in enumerate(vols):
            m.prism("flat", [tuple(q[:2]) for q in p["ring"]], b.z0, tops[lv],
                    color=glass, top_mat="flat", top_color=deck)
        return

    fh = {17: (tp["height"] - GF) / 16.0, 10: (wp["height"] - GF) / 9.0, 1: 0.0}
    n_up = {17: 16, 10: 9}
    grids = {lv: [zg + GF + k * fh[lv] for k in range(n_up[lv] + 1)] for lv in (17, 10)}
    grids[1] = []

    # map entrances / tenant pois onto wall + u along it
    def locate(edge_i, at):
        R = [tuple(q[:2]) for q in b.ring]
        a, c = R[edge_i], R[(edge_i + 1) % len(R)]
        L = math.dist(a, c)
        pt = Point(a[0] + (c[0] - a[0]) * at / L, a[1] + (c[1] - a[1]) * at / L)
        best = None
        for i, (lv, _) in enumerate(vols):
            Rr = [tuple(q[:2]) for q in ps[lv]["ring"]]
            for j in range(len(Rr)):
                w = Wall(Rr[j], Rr[(j + 1) % len(Rr)], tops[lv] - 6, tops[lv])
                if w.L < .1:
                    continue
                from shapely.geometry import LineString
                if LineString([w.p, w.q]).distance(pt) < .3:
                    t = ((pt.x - w.p[0]) * (w.q[0] - w.p[0]) + (pt.y - w.p[1]) * (w.q[1] - w.p[1])) / (w.L * w.L)
                    best = (lv, max(0.0, min(1.0, t)) * w.L)
        return best

    entr = {}
    for e in b.entrances:
        g = locate(e["edge"], e["at"])
        if g:
            entr.setdefault(g[0], []).append(g[1])
    pois = {}
    for p in b.pois:
        if p["kind"] in ("amenity=toilets",):
            continue
        g = locate(p["edge"], p["at"])
        if g:
            nm = (p["name"] or "")
            words = nm.split()
            if words and words[0] == "The":
                nm = " ".join(words)
            else:
                nm = words[0] if words else ""
            pois.setdefault(g[0], []).append((nm.upper(), g[1]))

    for i, (lv, p) in enumerate(vols):
        ring = [tuple(q[:2]) for q in p["ring"]]
        top = tops[lv]
        par = PAR if lv != 1 else .45
        ws = _walls(ring, top, [(polys[j], tops[lv2]) for j, (lv2, _) in enumerate(vols)], i)
        for w, partial in ws:
            if w.L < .3:
                continue
            if not partial and lv != 1:
                m.wall("plastic", Wall(w.p, w.q, b.z0, zg + .35), color=PLINTH)
                gw = Wall(w.p, w.q, zg + .35, zg + GF)
                _ground(m, gw, lod, pois.get(lv, []), entr.get(lv, []), r)
                _curtain(m, Wall(w.p, w.q, zg + GF, top), grids[lv], glass, lod, r)
            else:
                if lv == 1:
                    m.wall("plastic", Wall(w.p, w.q, b.z0, zg + .3), color=PLINTH)
                    gw = Wall(w.p, w.q, zg + .3, top - par)
                    if gw.H > .3:
                        m.panel("glass_shop", gw, 0, 0, gw.L, gw.H, 0.0, GFGLASS)
                        nb = max(1, round(gw.L / POST))
                        for k in range(nb + 1):
                            m.block("metal", gw, min(max(k * gw.L / nb, .1), gw.L - .1) - .07, 0, .14, gw.H, .03, .15, MULL)
                    _parapet(m, Wall(w.p, w.q, top - par, top), par, lod)
                    continue
                _curtain(m, w, grids[lv], glass, lod, r)      # wall above the neighbour's roof
            _parapet(m, Wall(w.p, w.q, top, top + par), par, lod)
        # roof deck + plant
        m.polygon("roof_bitumen" if lod else "flat", ring, top, color=deck)
        if lod == 0:
            long_w = max([w for w, _ in ws if w.L > 12], key=lambda w: w.L)
            if lv == 17:
                c = long_w.at(long_w.L * .55, 0, -6.5)
                m.box("concrete", (c[0], c[1], top + 1.6), (8.0, 5.0, 3.2), long_w.angle, CONC)
                m.tube("metal_dark", [(c[0], c[1], top + 3.2), (c[0], c[1], top + 6.4)], .06, 6)
                m.box("light_red", (c[0], c[1], top + 6.55), (.3, .3, .35), 0)
                for f in (.22, .4, .78):
                    c = long_w.at(long_w.L * f, 0, -3.2)
                    m.box("concrete", (c[0], c[1], top + .12), (2.9, 2.1, .25), long_w.angle, CURB)
                    m.box("metal", (c[0], c[1], top + .55), (2.6, 1.8, 1.1), long_w.angle, PLANT)
                for f in (.62, .9):
                    c = long_w.at(long_w.L * f, 0, -2.2)
                    m.tube("metal", [(c[0], c[1], top), (c[0], c[1], top + 1.3)], .22, 8)
            elif lv == 10:
                for f in (.3, .65):
                    c = long_w.at(long_w.L * f, 0, -3.2)
                    m.box("concrete", (c[0], c[1], top + .12), (2.9, 2.1, .25), long_w.angle, CURB)
                    m.box("metal", (c[0], c[1], top + .55), (2.6, 1.8, 1.1), long_w.angle, PLANT)
                c = long_w.at(long_w.L * .85, 0, -2.2)
                m.tube("metal", [(c[0], c[1], top), (c[0], c[1], top + 1.2)], .22, 8)
                for f in (.15, .48):                      # roof lights, break up the empty deck
                    c = long_w.at(long_w.L * f, 0, -4.5)
                    m.box("glass_curtain", (c[0], c[1], top + .18), (7.0, 2.2, .36), long_w.angle, "#3c4a52")

    # ---- name signs on the parapets
    def sign(lv, want_n, s, h, board_h):
        best, bl = None, -2
        si = [lv2 for lv2, _ in vols].index(lv)
        for w, _ in _walls([tuple(q[:2]) for q in ps[lv]["ring"]], tops[lv], others, si):
            d = w.n[0] * want_n[0] + w.n[1] * want_n[1]
            if d > bl and w.L > 10:
                best, bl = w, d
        if best is None:
            return
        L = best.L
        twd = _tw(s, h)
        u0 = (L - twd - 1.6) / 2
        m.block("plastic", Wall(best.p, best.q, tops[lv], tops[lv] + PAR), u0, -.3,
                twd + 1.6, board_h + .3, -.02, .10, SIGNBOARD)
        _text(m, Wall(best.p, best.q, tops[lv], tops[lv] + PAR), (L - twd) / 2, .18, h, s, ink, n=.12)

    sign(17, (-.656, -.755), "SYNERGY TOWER", .95, 1.3)
    sign(10, (.689, .725), "SYNERGY TOWER", .6, .95)