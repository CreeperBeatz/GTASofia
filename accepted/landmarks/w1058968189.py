"""Търговски център Софарма Бизнес Тауърс (Sopharma Business Towers), Лъчезар Станчев 5.

A 2000s office campus on one big outline: four glass curtain-wall towers (22 / 19 / 15
and the tallest 25-storey one with an antenna) standing on a two-storey stone-coloured
podium whose street walls carry the shop fronts (clinic, bank, pharmacy, Costa, ...) and
the main glazed vestibule entrance. Silver mullions on blue-grey glass, darker spandrel
bands, flat roofs with parapets and plant; the name in block Latin letters on the
parapet of the entrance facade, above the glazed vestibule.

Params: wall_color, glass_color, accent."""
import math
import numpy as np
import shapely
from ks import Wall, Opening, rng
from arch.utility import _ccw, _tint, walls
from parts.windows import window
from parts.shops import shopfront

PANEL = "#c9c3b4"          # podium: stone-coloured concrete panel
PANEL_D = "#b3ac9d"        # recessed ground storey
GLASS = "#5d7080"          # blue-grey curtain glass
GLASS_D = "#414f5b"        # spandrel band, lobby glass
MULL = "#9aa0a4"           # silver aluminium mullions
DECK = "#6b6862"           # flat roof bitumen / gravel
PAR_C = "#8d9296"          # parapet cap metal
INK = "#41618c"            # name letters, muted blue
WOOD = "#4b3a2c"
METAL = "#4a4d50"

TOWERS = {"w531609569": 22, "w531609567": 19, "w531609568": 15}   # id -> levels
ZT = "w1142100497"         # tallest, zigzag plan, + antenna
P1, P2 = "w494087722", "r15458303"
DRAW1 = {1, 2, 10, 11, 12, 13}    # podium walls that are on the outside (verified)
DRAW2 = {0, 4, 5, 6}
BAY, SPAND = 1.5, 0.85     # curtain-wall bay / spandrel height

# ---- block Latin letters (self-contained, 5x7 box)
GL = {
    "S": [(0, 6, 5, 7), (0, 3.5, 1, 7), (0, 3, 5, 4), (4, 0, 5, 4), (0, 0, 5, 1)],
    "O": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "P": [(0, 0, 1, 7), (0, 6, 5, 7), (4, 3.5, 5, 7), (0, 3, 5, 4)],
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "A": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 2.6, 4, 3.6)],
    "R": [(0, 0, 1, 7), (0, 6, 5, 7), (4, 3.5, 5, 7), (0, 3, 5, 4), (3.2, 0, 4.2, 3.5)],
    "M": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.8, 7), (1.7, 7), (2.7, 2.6), (2.2, 2.6)],
          [(3.3, 7), (4.2, 7), (2.8, 2.6), (2.3, 2.6)]],
    "B": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 5, 4), (0, 0, 5, 1), (4, 3.6, 5, 7), (4, 0, 5, 3.4)],
    "U": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 4, 1)],
    "I": [(2, 0, 3, 7)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (1.9, 7), (4, 2.0), (4, 0.6)]],
    "E": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3, 4.5, 4), (0, 0, 5, 1)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "W": [(0, 7), (0.7, 7), (1.35, 0), (0.75, 0)],
}
# W as four slanted strokes
GL["W"] = [[(0, 7), (.8, 7), (1.45, 0), (.75, 0)], [(.75, 0), (1.35, 0), (2.5, 4.6), (1.95, 4.6)],
           [(1.95, 4.6), (2.55, 4.6), (3.7, 0), (3.1, 0)], [(3.1, 0), (3.7, 0), (4.3, 7), (3.6, 7)]]
ADV = 6.2


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_text(m, w, u, v, h, s, color, n=.06):
    """Block Latin letters flat on wall w at offset n; u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.2 if ch == " " else ADV)
    return x - u


def sign_width(s, h):
    return sum(3.2 if c == " " else ADV for c in s) * h / 7.0


def curtain(m, ring, holes, z0, top, levels, r, gc, lod):
    """Blue-grey curtain wall: spandrel + vision band per floor, silver mullions."""
    fh = (top - z0) / levels
    ws = walls(ring, holes, z0, top)
    for i, (e, w) in enumerate(ws):
        if w.L < .5:
            continue
        nb = max(1, round(w.L / BAY))
        for f in range(levels):
            v0 = f * fh
            v1 = min(v0 + fh, top - z0)
            jit = r.uniform(.96, 1.04)
            m.panel("glass_curtain", w, 0, v0 + (0 if f else SPAND), w.L,
                    (fh - SPAND) if f else (v1 - v0), .02,
                    _tint(GLASS_D, jit) if f == 0 else _tint(gc, jit))
            if f:
                m.panel("glass_curtain", w, 0, v0, w.L, SPAND, .035, _tint(GLASS_D, jit))
            if lod:
                continue
            nb = max(1, round(w.L / BAY))
            Q = []
            for k in range(nb + 1):
                u = min(max(k * w.L / nb, 0), w.L)
                a, bq = u - .05, u + .05
                p0, p1, p2, p3 = (w.at(a, v0, .07), w.at(bq, v0, .07), w.at(bq, v1, .07), w.at(a, v1, .07))
                Q.extend(((p0, p1, p2), (p0, p2, p3)))
            m.tri("metal", Q, color=MULL)


def roof_kit(m, ring, zt, r, lod):
    """Flat deck, parapet with cap, two neat plant boxes, aligned to the long edge."""
    m.polygon("roof_bitumen", ring, zt + .02, [], DECK)
    ws = walls(ring, [], zt, zt + 1.0)
    for i, (e, w) in enumerate(ws):
        m.block("concrete_panel", w, 0, 0, w.L, 1.0, -.30, .06, _tint(PANEL_D, .95))
        m.block("metal", w, 0, 1.0, w.L, .12, -.34, .10, PAR_C)
    if lod:
        return
    long_w = max(ws, key=lambda t: t[1].L)[1]
    for k, (du, dw, dh) in enumerate(((.30, 6.0, 2.0), (.62, 4.0, 1.5))):
        uc = long_w.L * du
        x, y, _ = long_w.at(uc, 0, -1.6)
        m.box("metal", (x, y, zt + dh / 2 + .02), (dw, 3.0, dh), long_w.angle, "#8f9498")


def build(b, m, lod, r, P):
    m.cover(b["id"])
    z0, zg, z1 = b.z0, b.zg, b.z1
    VG = zg - z0
    parts = {p["id"]: p for p in b["parts"]}
    gc = P.get("glass_color") or GLASS

    # ------------------------------------------------------------ lod 2: flat prisms
    if lod == 2:
        for pid, col in ((P1, PANEL), (P2, PANEL)):
            p = parts[pid]
            ring = _ccw(p["ring"])
            m.prism("flat", ring, z0, zg + p["height"], [list(h) for h in (p["holes"] or [])],
                    color=col, top_mat="flat", top_color=DECK)
        for pid, lv in list(TOWERS.items()) + [(ZT, 25)]:
            p = parts[pid]
            ring = _ccw(p["ring"])
            m.prism("flat", ring, z0, zg + p["height"], [], color=_tint(gc, .9),
                    top_mat="flat", top_color=DECK)
        p = parts[ZT]
        cx = np.mean(p["ring"], 0)
        m.box("flat", (cx[0], cx[1], zg + p["height"] + 4.5), (.14, .14, 9), 0, METAL)
        return

    # ------------------------------------------------------------ towers: curtain walls
    for pid, lv in TOWERS.items():
        p = parts[pid]
        ring = _ccw(p["ring"])
        curtain(m, ring, [], z0, zg + p["height"], lv, rng(b.id, "cw", pid), gc, lod)
        roof_kit(m, ring, zg + p["height"], rng(b.id, "rk", pid), lod)
    p = parts[ZT]
    ring = _ccw(p["ring"])
    curtain(m, ring, [], z0, zg + p["height"], 25, rng(b.id, "cw", ZT), _tint(gc, 1.06), lod)
    roof_kit(m, ring, zg + p["height"], rng(b.id, "rk", ZT), lod)
    cx = np.mean(ring, 0)
    m.box("metal", (cx[0], cx[1], zg + p["height"] + 4.6), (.14, .14, 9.0), 0, METAL)   # antenna
    m.box("metal", (cx[0], cx[1], zg + p["height"] + 7.6), (.06, 1.6, .06), 0, METAL)

    # ------------------------------------------------------------ podiums
    # POI / entrance edges are given on the MAIN ring; map main edge -> podium wall
    MAIN = _ccw(b["ring"])
    key = lambda pt: (round(pt[0], 1), round(pt[1], 1))
    seg2main = {}
    for i in range(len(MAIN)):
        a, bq = key(MAIN[i]), key(MAIN[(i + 1) % len(MAIN)])
        seg2main[(a, bq)] = seg2main[(bq, a)] = i
    pois = b.get("pois") or []
    vest = next((e for e in (b.get("entrances") or []) if e["kind"] == "main"), None)
    for pid, drawset in ((P1, DRAW1), (P2, DRAW2)):
        p = parts[pid]
        ring = _ccw(p["ring"])
        top = zg + p["height"]
        ws = walls(ring, p["holes"], z0, top)
        # which main-ring edge does each drawn wall coincide with (and in which direction)?
        on_main = {}
        for i in drawset:
            k = seg2main.get((key(ring[i]), key(ring[(i + 1) % len(ring)])))
            if k is None:
                continue
            d1 = (np.asarray(ring[(i + 1) % len(ring)]) - np.asarray(ring[i]))
            d2 = (np.asarray(MAIN[(k + 1) % len(MAIN)]) - np.asarray(MAIN[k]))
            on_main[i] = k if d1 @ d2 > 0 else (k, True)
        for i in sorted(drawset):
            _, w = ws[i]
            if w.L < 1.2 or i not in on_main:
                continue
            k, rev = (on_main[i] if isinstance(on_main[i], tuple) else (on_main[i], False))
            # upper-storey punched windows (skip the vestibule zone), cut into the panel
            n = max(1, round(w.L / 3.6))
            ops = []
            for j in range(n):
                uc = (j + .5) * w.L / n
                if vest and k == vest["edge"] and abs(uc - (w.L - vest["at"] if rev else vest["at"])) < 3.6:
                    continue
                tall = bool(vest) and k == vest["edge"]
                ops.append(Opening(uc - .8, VG + (3.60 if tall else 3.85), 1.6,
                                   2.10 if tall else 1.75, .16))
            m.wall("concrete_panel", w, ops, color=_tint(PANEL, r.uniform(.96, 1.03)))
            m.panel("concrete_panel", w, 0, max(0.0, VG - .9), w.L, VG - max(0.0, VG - .9),
                    .04, _tint(PANEL_D, .95))                       # darker ground recess
            for o in ops:
                window(m, w, o.u, o.v, o.w, o.h, lod, "strip",
                       rng(b.id, "pw", pid, i, int(o.u * 10)), sill=False)
            # shop fronts from the POIs that sit on this main-ring edge
            for poi in pois:
                if poi["edge"] != k:
                    continue
                at = w.L - poi["at"] if rev else poi["at"]
                wd = {"amenity=bank": 7.0, "amenity=clinic": 5.0, "amenity=pharmacy": 6.0,
                      "amenity=cafe": 6.0, "amenity=events_venue": 9.0}.get(poi["kind"], 6.5)
                if vest and k == vest["edge"] and abs(at - vest["at"]) < 3.2 + wd / 2:
                    continue
                u0 = max(.3, min(at - wd / 2, w.L - wd - .3))
                if vest and k == vest["edge"]:
                    v_at = w.L - vest["at"] if rev else vest["at"]
                    if u0 < v_at + 3.8 and u0 + wd > v_at - 3.8:      # keep clear of the vestibule
                        left = v_at - 3.8 - wd
                        u0 = left if (left >= .3 and at < v_at) else v_at + 3.8
                        u0 = max(.3, min(u0, w.L - wd - .3))
                shopfront(m, w, u0, u0 + wd, VG + .02, 3.35, lod,
                          rng(b.id, "sh", pid, i, poi["name"][:6]), name=poi["name"], kind=poi["kind"])
            # cornice + parapet on the drawn outer wall
            m.block("concrete_panel", w, 0, (top - z0) - .45, w.L, .45, .02, .10, _tint(PANEL_D, 1.0))
            pw = Wall(tuple(w.p), tuple(w.q), top, top + .9)
            m.block("concrete_panel", pw, 0, 0, w.L, .9, -.30, .06, _tint("#8b8f92", .96))
            m.block("metal", pw, 0, .9, w.L, .10, -.34, .10, PAR_C)
            # the name on the parapet of the entrance facade, where it is seen from the street
            if pid == P2 and vest and k == vest["edge"]:
                s = "SOPHARMA BUSINESS TOWERS"
                if sign_width(s, .7) < w.L - 2.0:
                    sign_text(m, pw, (w.L - sign_width(s, .7)) / 2, .12, .7, s, INK, n=.08)
        # main entrance: glazed vestibule projecting from its facade
        if vest:
            for i in sorted(drawset):
                if on_main.get(i) and (on_main[i] if not isinstance(on_main[i], tuple) else on_main[i][0]) == vest["edge"]:
                    _, w = ws[i]
                    rev = isinstance(on_main[i], tuple)
                    _vestibule(m, w, w.L - vest["at"] if rev else vest["at"], lod, r)

    # ------------------------------------------------------------ podium roofs
    for pid in (P1, P2):
        p = parts[pid]
        ring = _ccw(p["ring"])
        m.polygon("roof_bitumen", ring, zg + p["height"] + .02,
                  [list(h) for h in (p["holes"] or [])], "#77736c")
        if lod:
            continue
        dw = DRAW1 if pid == P1 else DRAW2
        ws2 = walls(ring, [], z0, zg + p["height"])
        lw = max((ws2[i] for i in dw if i < len(ws2)), key=lambda t: t[1].L)[1]
        zt = zg + p["height"]
        deck = shapely.geometry.Polygon(ring)
        twr = [shapely.geometry.Polygon(_ccw(parts[t]["ring"])) for t in list(TOWERS) + [ZT]]

        def place(w2, fr, nd, wd, dp, ht, col, mat="metal", sk=False):
            """Roof kit item at fraction fr of wall w2, depth nd behind it; only on open
            deck (not over a tower or a parapet), so nothing floats or intersects."""
            x, y, _ = w2.at(w2.L * fr, 0, nd)
            pt = shapely.geometry.Point(x, y)
            if not (deck.contains(pt) and deck.boundary.distance(pt) > wd / 2 + 1.0
                    and all(not t.buffer(1.0).contains(pt) for t in twr)):
                return
            m.box(mat, (x, y, zt + ht / 2 + .02), (wd, dp, ht), w2.angle, col)
            if sk:
                m.box("glass_curtain", (x, y, zt + ht + .04), (wd - .2, dp - .2, .06), w2.angle, GLASS_D)

        for i in sorted(dw):                        # kit spread over every long outer wall
            if i < len(ws2) and ws2[i][1].L > 15:
                w2 = ws2[i][1]
                place(w2, .28, -4.0, 4.0, 2.2, 1.4, "#7f8488")
                place(w2, .66, -4.0, 4.0, 2.2, 1.4, "#7f8488")
                place(w2, .47, -8.5, 2.6, 1.7, .7, "#8f9498", sk=True)
        for fr in (.16, .86):                       # AC units along the longest wall
            place(lw, fr, -6.5, 1.6, 1.1, .9, "#8f9498")


def _vestibule(m, w, at, lod, r):
    """Glazed entrance vestibule: glass front + returns on posts, flat canopy."""
    u0, u1 = max(.3, at - 3.6), min(w.L - .3, at + 3.6)
    fa, fb = w.at(u0, 0, 2.2), w.at(u1, 0, 2.2)
    fw = Wall(fa[:2], fb[:2], w.z0, w.z0 + 4.1)
    m.panel("glass", fw, 0, 0, fw.L, 3.6, .0, "#46525c")
    for k in range(1, 4):
        m.block("metal", fw, fw.L * k / 4 - .05, 0, .10, 3.6, .0, .08, METAL)
    m.block("metal", fw, 0, 3.6, fw.L, .5, .0, .08, METAL)
    for s, uu in ((-1, u0), (1, u1)):
        # outward normal of the return must face away from the vestibule
        a0, a1 = ((w.at(uu, 0, 0), w.at(uu, 0, 2.2)) if s < 0 else (w.at(uu, 0, 2.2), w.at(uu, 0, 0)))
        sw = Wall(a0[:2], a1[:2], w.z0, w.z0 + 4.1)
        m.panel("glass", sw, 0, 0, sw.L, 3.6, .0, "#46525c")
        x, y, _ = w.at(uu, 0, 2.2)
        m.box("metal", (x, y, w.z0 + 2.05), (.12, .12, 4.1), sw.angle, METAL)
    m.block("metal", fw, -.15, 3.6, fw.L + .3, .22, -2.25, .25, "#7d8286")   # canopy slab
    m.block("door", fw, fw.L / 2 - .9, 0, 1.8, 2.6, .03, .06, WOOD)          # door band