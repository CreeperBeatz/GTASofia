"""Национален дворец на културата (NDK) - the 1957 palace of culture on the
central square. A huge concrete complex on a podium above the plaza: the south
front is a 30 m curtain wall of dark glass between white full-height fins, with
the big white emblem panel and the bronze sun-wheel over the entrance; behind
it the 30 m main hall block with the ribbed green-grey dome, 10 m exhibition
wings to east and west and 4 m corner blocks. Muted sun-faded concrete, dark
glass, green metal roof.

Wall-local v is measured from b.z0 (below ground); absolute z = z0 + v.
Params: wall_color, accent (emblem / letters), roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from ks import Wall, Opening, rng
from arch.utility import _ccw, _tint, walls

CONC = "#b3afa3"          # sun-faded concrete
CONC2 = "#a6a296"
FIN = "#cfccc0"           # white-painted fins, fascias, emblem panel
GLASS = "#2c3540"         # dark blue-grey curtain glass
MULL = "#454d55"          # mullions / transoms
DOME = "#6e7d72"          # green-grey metal dome
DOME_R = "#7e8d82"
DECK = "#8f8d84"          # grey roof decks
POD = "#9d998d"           # podium / stair concrete
PAVE = "#a8a498"          # plaza paving
BRONZE = "#3c332a"        # sun-wheel and letters
DOOR = "#3a332c"
BANNERS = ("#8a4f3d", "#5d6e5a", "#9a8a5a", "#5a6a7a", "#7a5a6a", "#6a6258")
NAME = "НАЦИОНАЛЕН ДВОРЕЦ НА КУЛТУРАТА"
BOW, MAIN = "w157725755", "w868081827"
WINGS = ("w157725747", "w157725749")
CORN = ("w157725750", "w157725751")


# ---------------------------------------------------------------- block letters
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Д": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7), (0, 0, 1.2, 1.4), (3.8, 0, 5, 1.4)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ц": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7), [(4, 1.8), (5, 1.8), (5.8, -.4), (4.8, -.4)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.12):
    """Block Cyrillic letters, flat, on a wall at offset n. u, v = lower-left."""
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
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                           w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)
    return x - u


# ---------------------------------------------------------------- helpers
def _exposed(w, covers, min_run=.45):
    """Sub-ranges (u0, u1) of a wall that are not swallowed by a taller neighbouring
    part. covers = [(polygon, absolute top z)] of the OTHER parts."""
    n = max(6, int(w.L * 1.5))
    wtop = w.z1
    hid = []
    for i in range(n):
        x, y, _ = w.at((i + .5) * w.L / n, 0, .35)
        pt = Point(x, y)
        hid.append(any(o.contains(pt) and t >= wtop - .01 for o, t in covers))
    runs, s0 = [], None
    for i, h in enumerate(hid + [True]):
        u = i * w.L / n
        if not h and s0 is None:
            s0 = u
        elif h and s0 is not None:
            if u - s0 >= min_run:
                runs.append((max(s0, 0.0), min(u, w.L)))
            s0 = None
    return runs


def _on_segment(p, a, b, tol=.06):
    return LineString([a, b]).distance(Point(p)) < tol


def _sunwheel(m, w, uc, vc, n, r_out, color, rr=None):
    """Bronze sun-wheel: 32 ray wedges + centre disc, flat on wall plane at n."""
    we = w.sub(0, w.L, n=n)
    for k in range(32):
        a0, a1 = 2 * math.pi * k / 32 + .03, 2 * math.pi * (k + 1) / 32 - .03
        m.quad("metal", we.at(uc + 1.5 * math.cos(a0), vc + 1.5 * math.sin(a0), .02),
               we.at(uc + r_out * math.cos(a0), vc + r_out * math.sin(a0), .02),
               we.at(uc + r_out * math.cos(a1), vc + r_out * math.sin(a1), .02),
               we.at(uc + 1.5 * math.cos(a1), vc + 1.5 * math.sin(a1), .02), color)
    for k in range(14):
        a0, a1 = 2 * math.pi * k / 14, 2 * math.pi * (k + 1) / 14
        m.tri("metal", [we.at(uc, vc, .02),
                        we.at(uc + 1.55 * math.cos(a0), vc + 1.55 * math.sin(a0), .02),
                        we.at(uc + 1.55 * math.cos(a1), vc + 1.55 * math.sin(a1), .02)], None, color)


def _dome(m, cx, cy, zg, lod=0):
    """Drum + cornice + ribbed green-grey cap over the main hall."""
    R, drum, rise = 22.0, 1.8, 10.0
    sides = 28 if lod == 0 else 14
    m.revolve("concrete", [(R, zg + 30), (R, zg + 30 + drum)], (cx, cy, 0), sides,
              _tint(CONC, 1.02), smooth=False)
    m.revolve("concrete", [(R, zg + 30 + drum), (R + .8, zg + 30 + drum + .15),
                           (R + .8, zg + 30 + drum + .35), (R, zg + 30 + drum + .5)],
              (cx, cy, 0), sides, _tint(CONC, 1.06), smooth=False)
    zc = zg + 30 + drum + .5
    prof = [(R * math.cos(math.pi / 2 * .96 * k / 8), zc + rise * math.sin(math.pi / 2 * .96 * k / 8))
            for k in range(9)]
    prof[0] = (R + .3, zc)
    m.revolve("roof_metal", prof, (cx, cy, 0), sides, DOME, smooth=False)
    if lod == 0:
        for k in range(24):
            a = 2 * math.pi * k / 24
            pts = [(cx + (r + .12) * math.cos(a), cy + (r + .12) * math.sin(a), z) for r, z in prof]
            m.tube("roof_metal", pts, .17, 5, DOME_R, caps=False)
        top = prof[-1][1]
        m.revolve("metal", [(0, top - .1), (.5, top + .1), (.28, top + .9), (.06, top + 1.5)],
                  (cx, cy, 0), 8, _tint(DOME_R, .8))


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    R = [tuple(q[:2]) for q in ring]
    z0, zg = b.z0, b.zg
    G = zg - z0
    wc = P.get("wall_color") or CONC
    rc = P.get("roof_color") or DOME
    acc = P.get("accent") or BRONZE
    parts = {p["id"]: [tuple(q[:2]) for q in p["ring"]] for p in (b.get("parts") or [])}
    polys = {k: Polygon(v) for k, v in parts.items()}
    TOP = {BOW: G + 30, MAIN: G + 30}
    TOP.update({w: G + 10 for w in WINGS})
    TOP.update({c: G + 4 for c in CORN})
    mc = np.mean(parts.get(MAIN, R), 0)
    DCX, DCY = float(mc[0]) + 3.0, float(mc[1]) - 8.0          # dome a bit south of centroid

    # ---------------------------------------------------------------- lod 2
    if lod == 2:
        m.prism("flat", R, z0, zg + 30, color=wc, top_mat="flat", top_color=rc)
        m.revolve("flat", [(22, zg + 30), (22, zg + 31.8), (22.8, zg + 31.8), (22.8, zg + 32.15),
                           (22, zg + 32.15), (19, zg + 38.5), (13, zg + 41.3), (5, zg + 42.1),
                           (0.1, zg + 42.2)], (DCX, DCY, 0), 8, rc, smooth=False)
        return

    # ---------------------------------------------------------------- lod 1
    if lod == 1:
        m.polygon("paving", R, zg + .15, color=PAVE)
        hall = unary_union([polys[BOW], polys[MAIN]])
        for g in getattr(hall, "geoms", [hall]):                     # one 30 m mass: bow + hall
            m.prism("concrete", [tuple(q)[:2] for q in g.exterior.coords][:-1], z0, z0 + G + 30,
                    top_mat="roof_metal", color=wc, top_color=DECK)
        for pid in (*WINGS, *CORN):                                  # lower wings / corners
            m.prism("concrete", parts[pid], z0, z0 + TOP.get(pid, G + 10), top_mat="roof_bitumen",
                    color=_tint(wc, .97 if pid in CORN else 1.0), top_color=DECK)
        # curtain signature (fins + dark band) on the front edges
        for i in range(len(parts[BOW])):
            pr = parts[BOW]
            w = Wall(pr[i], pr[(i + 1) % len(pr)], z0, z0 + G + 30)
            if not any(_on_segment(w.at(w.L / 2, 0, 0), R[j], R[(j + 1) % len(R)])
                       for j in range(7, 16)):
                continue
            L = w.L
            m.panel("glass_curtain", w, .3, G + .2, L - .6, 29.25, .06, GLASS)
            kk = 0
            while 1.6 + 3.1 * kk < L - 1.4:
                m.block("plaster", w, 1.6 + 3.1 * kk - .25, G + .4, .5, 29.0, 0, .45, FIN)
                kk += 1
            m.block("plaster", w, 0, G + 29.45, L, .55, 0, .2, "#4d564e")
        # emblem + entrance + stair, simplified, on the front edge
        e11 = next(w for w in [Wall(R[i], R[(i + 1) % len(R)], z0, zg + 30) for i in range(len(R))]
                   if _on_segment(w.at(w.L / 2, 0, 0), R[11], R[12]))
        uc = e11.L / 2
        m.block("plaster", e11, uc - 5.5, G + 18.3, 11, 11.2, .12, .30, FIN)
        _sunwheel(m, e11, uc, G + 23.9, .38, 4.7, acc)
        m.block("concrete", e11, uc - 6.5, G + 4.15, 13, .75, -.35, 2.75, FIN)
        m.panel("door", e11, uc - 3.7, G, 7.4, 4.15, .10, DOOR)
        for i in range(5):
            top = zg - 1.62 * (i + 1)
            m.block("concrete", e11, uc - 13.5, 0, 27, top - z0, 0, .9 + .9 * (i + 1), POD)
        _dome(m, DCX, DCY, zg, lod=1)
        return

    # ---------------------------------------------------------------- lod 0
    m.polygon("paving", R, zg + .15, color=PAVE)          # ground slab (caps part junctions)
    others_all = list(polys.values())

    def part_walls(pid):
        pr = parts[pid]
        covers = [(p, z0 + TOP[k]) for k, p in polys.items() if k != pid]
        return [w.sub(u0, u1) for i in range(len(pr))
                for w in [Wall(pr[i], pr[(i + 1) % len(pr)], z0, z0 + TOP[pid])]
                for (u0, u1) in _exposed(w, covers)]

    # ---- curtain-wall front: exposed bow runs on outline edges 7..15 get the glass
    e11 = None
    pm11 = (np.array(R[11]) + np.array(R[12])) / 2
    for w in part_walls(BOW):
        L = w.L
        if not any(_on_segment(w.at(L / 2, 0, 0), R[j], R[(j + 1) % len(R)]) for j in range(7, 16)):
            m.wall("concrete", w, color=_tint(wc, .98))              # west return above the wing
            m.block("concrete", w, 0, G + 29.45, L, .55, 0, .2, _tint(wc, 1.05))
            continue
        if _on_segment(w.at(0, 0, 0), R[11], R[12]) and _on_segment(w.at(L, 0, 0), R[11], R[12]):
            e11 = w
        m.wall("concrete", w, [Opening(.3, G + .2, L - .6, 29.25, .3)], _tint(wc, 1.0))
        m.panel("glass_curtain", w, .3, G + .2, L - .6, 29.25, -.42, GLASS)
        k = 0
        while .3 + 1.55 * (k + 1) < L - .4:                          # mullions
            m.panel("metal", w, .3 + 1.55 * (k + 1) - .07, G + .2, .14, 29.25, -.20, MULL)
            k += 1
        for t in range(1, 9):                                        # floor transoms
            m.panel("metal", w, .3, G + .2 + 3.4 * t, L - .6, .12, -.08, MULL)
        em_uc = float(np.dot(pm11 - w.p, w.d)) if _on_segment(pm11, w.p, w.q) else None
        skip = (em_uc - 6.3, em_uc + 6.3) if em_uc is not None else None
        kk = 0
        while 1.6 + 3.1 * kk < L - 1.4:                              # white fins
            uf = 1.6 + 3.1 * kk
            if not (skip and skip[0] < uf < skip[1]):
                m.block("plaster", w, uf - .325, G + .4, .65, 29.0, 0, .55, FIN)
            kk += 1
        m.block("plaster", w, 0, G + 29.45, L, .55, 0, .2, "#4d564e")   # dark top band
        for kb in range(int(L // 3.0)):                              # ground banners
            ub = 1.5 + 3.0 * kb
            if skip and ub + 2.8 > skip[0] - .4 and ub < skip[1] + .4:
                continue
            m.panel("fabric", w, ub, G + .6, 2.8, 2.4, -.30,
                    rng(b["id"], "ban%d" % kb).choice(BANNERS))
        if em_uc is not None:                                        # emblem panel + wheel
            m.block("plaster", w, em_uc - 5.5, G + 18.3, 11, 11.2, .04, .22, FIN)
            _sunwheel(m, w, em_uc, G + 23.9, .30, 4.7, acc)

    # ---- entrance + grand stair on edge 11
    if e11 is not None:
        uc = float(np.dot((np.array(R[11]) + np.array(R[12])) / 2 - e11.p, e11.d))
        for s in (-1, 1):                                            # portal piers
            m.block("plaster", e11, uc + s * 4.2 - (.55 if s < 0 else 0), G, 1.1, 4.9, 0, .7, FIN)
        m.panel("door", e11, uc - 3.65, G, 7.3, 4.1, -.5, DOOR)
        for s in (-1, 1):
            m.panel("metal", e11, uc + s * 1.2 - .05, G, .1, 3.4, -.48, _tint(DOOR, 1.5))
        m.block("concrete", e11, uc - 6.5, G + 4.15, 13, .75, -.35, 2.75, FIN)   # canopy
        lw = Wall(e11.at(uc - 6.5, G + 4.15, 2.85)[:2], e11.at(uc + 6.5, G + 4.15, 2.85)[:2], z0, z0 + G + 6)
        sign_text(m, lw, 6.5 - sign_width(NAME, .45) / 2, G + 4.3, .45, NAME, acc, n=.02)
        from parts.clutter import wall_lamp
        for s in (-1, 1):                                            # lamps on the portal piers
            lp = e11.sub(uc + s * 4.2 - .55, uc + s * 4.2 + .55, n=.7)
            wall_lamp(m, lp, .47, G + 3.3, rng(b["id"], "lamp", s), lod=0)
        # stair: landing + 15 steps + stepped cheek walls
        m.block("concrete", e11, uc - 13.7, 0, 27.4, G, 0, .92, POD)
        ws = Wall(e11.at(uc - 13.5, 0, .92)[:2], e11.at(uc + 13.5, 0, .92)[:2], z0, zg + 1.2)
        for i in range(15):
            top = zg - .54 * (i + 1)
            m.block("concrete", ws, .33 * i, 0, .33, top - z0, 0, .92 + .33 * (i + 1),
                    _tint(POD, 1.0 if i % 2 else .96))
        for s in (-1, 1):
            wcw = Wall(e11.at(uc + s * 13.6, 0, .92)[:2], e11.at(uc + s * 13.6, 0, 5.9)[:2], z0, zg + 1.05)
            for i in range(15):
                top = zg - .54 * (i + 1)
                m.block("concrete", wcw, .33 * i, 0, .33, top - z0 + 1.05, -.25, .25, _tint(POD, 1.03))

    # ---- other parts: main hall, wings, corners
    for pid in [MAIN, *WINGS, *CORN]:
        top = TOP[pid]
        m.polygon("roof_metal" if pid == MAIN else "roof_bitumen", parts[pid], z0 + top,
                  color=rc if pid == MAIN else DECK)
        for w in part_walls(pid):
            if w.L < 1.2:
                m.wall("concrete", w, color=_tint(wc, .97))
                continue
            col = _tint(wc, .97) if pid in CORN else wc
            if pid == MAIN:
                ops = [Opening(.8, G + .9, w.L - 1.6, 3.8, .15),
                       Opening(.8, G + 24.8, w.L - 1.6, 3.4, .15)] if w.L > 6 else []
                m.wall("concrete_panel", w, ops, col)
                for o in ops:
                    m.panel("glass", w, o.u, o.v, o.w, o.h, -.16, GLASS)
                    k = 0
                    while o.u + 3.2 * (k + 1) < o.u + o.w - .3:
                        m.panel("metal", w, o.u + 3.2 * (k + 1) - .06, o.v, .12, o.h, -.05, MULL)
                        k += 1
                k = 0                                                # vertical pilasters
                while 1.6 + 3.2 * k < w.L - 1.0:
                    m.block("plaster", w, 1.6 + 3.2 * k - .25, G + .9, .5, 27.3, 0, .16,
                            _tint(FIN, .97 if k % 2 else 1.0))
                    k += 1
                m.block("plaster", w, 0, G + 29.45, w.L, .55, 0, .18, FIN)
                m.block("concrete", w, 0, top, w.L, .8, 0, .22, _tint(wc, 1.05))   # parapet
            elif pid in WINGS:
                ops = [Opening(.6, G + 2.4, w.L - 1.2, 4.0, .15)] if w.L > 4 else []
                m.wall("concrete", w, ops, col)
                for o in ops:
                    m.panel("glass", w, o.u, o.v, o.w, o.h, -.16, GLASS)
                    k = 0
                    while o.u + 2.8 * (k + 1) < o.u + o.w - .3:
                        m.panel("metal", w, o.u + 2.8 * (k + 1) - .06, o.v, .12, o.h, -.05, MULL)
                        k += 1
                m.block("concrete", w, 0, G + 6.4, w.L, top - G - 6.4, 0, .18, _tint(wc, 1.02))
                m.block("concrete", w, 0, top, w.L, .7, 0, .2, _tint(wc, 1.05))
            else:
                m.wall("concrete", w, color=col)
                m.block("concrete", w, 0, top, w.L, .5, 0, .18, _tint(wc, 1.05))

    _dome(m, DCX, DCY, zg, lod=0)