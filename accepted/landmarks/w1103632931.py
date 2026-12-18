"""Физически факултет, София университет (бул. Джеймс Баучер 5).

Functionalist 1960s faculty block: light warm-grey plaster, a regular grid of
white-framed windows, expressed floor bands, a dark plinth, flat roofs with
parapets, and a concrete entrance portal with a canopy, steps down the slope
and dark Cyrillic lettering on the portal. Side doors get small canopies.

Data parts: 5-floor serpentine main block (w96382423, 15 m), two 6-floor bars
(17.9 m), a 2-floor link (6.3 m), two 3-floor bars (9.2 m) and four 1-floor
annexes (3.4 m); the main entrance is on edge 38, in the 1-floor porch strip.

Params: wall_color, accent (trim)."""
import math
import numpy as np
from ks import Wall, ground, rng
from parts.windows import facade

WALL = "#c9c4b6"          # light warm-grey plaster, sun-faded
TRIM = "#e8e4d8"          # off-white bands and surrounds
PLINTH = "#6f6b63"        # dark grey plinth
DECK = "#6b6862"          # flat-roof bitumen
CAP = "#8f8b83"           # parapet coping
GLASS = "#5d6f7e"
DOOR = "#4a3a2c"
CONCRETE = "#a9a49a"      # portal, canopies
STEP = "#b0aa9d"
INK = "#3a3733"

# (edge index, distance along edge, is_main) from the cadastre entrance list
ENTS = ((38, 4.88, True), (5, 8.03, False), (18, 6.29, False),
        (10, 19.53, False), (32, 11.26, False))

# ------------------------------------------------------------- stroke font (5 x 7 cell)
SEG = {
    "А": [((0.5, 0), (0.5, 7)), ((4.5, 0), (4.5, 7)), ((0.5, 6.4), (4.5, 6.4)), ((0.5, 3.1), (4.5, 3.1))],
    "В": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.5), (4.3, 3.5)), ((0.6, 0.6), (4.3, 0.6)),
          ((4.3, 3.6), (4.3, 6.3)), ((4.3, 0.7), (4.3, 3.4))],
    "Е": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.5, 6.4)), ((0.6, 3.3), (4.0, 3.3)), ((0.6, 0.6), (4.5, 0.6))],
    "И": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.2), (4.4, 0.8))],
    "Й": [((0.6, 0), (0.6, 5.3)), ((4.4, 0), (4.4, 5.3)), ((0.6, 4.7), (4.4, 0.7)), ((1.5, 6.3), (3.5, 6.3))],
    "К": [((0.6, 0), (0.6, 7)), ((0.6, 3.4), (4.4, 7)), ((0.6, 3.4), (4.4, 0))],
    "Л": [((1.5, 7), (0.4, 0)), ((4.2, 0), (4.2, 7)), ((1.5, 6.4), (4.2, 6.4))],
    "М": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.3), (2.5, 2.6)), ((2.5, 2.6), (4.4, 6.3))],
    "Н": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 3.2), (4.4, 3.2))],
    "О": [((0.6, 0.6), (4.4, 0.6)), ((0.6, 6.4), (4.4, 6.4)), ((0.6, 0.7), (0.6, 6.3)), ((4.4, 0.7), (4.4, 6.3))],
    "Р": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.4), (4.3, 3.4)), ((4.3, 3.5), (4.3, 6.3))],
    "С": [((0.7, 6.4), (4.5, 6.4)), ((0.7, 0.6), (4.5, 0.6)), ((0.7, 0.7), (0.7, 6.3))],
    "Т": [((0.4, 6.4), (4.6, 6.4)), ((2.5, 0), (2.5, 6.3))],
    "У": [((0.7, 7), (2.5, 3.1)), ((4.3, 7), (2.3, 0))],
    "Ф": [((2.5, 0), (2.5, 7)), ((0.5, 1.8), (4.5, 1.8)), ((0.5, 5.2), (4.5, 5.2)),
          ((0.5, 1.9), (0.5, 5.1)), ((4.5, 1.9), (4.5, 5.1))],
    "Х": [((0.4, 0), (4.6, 7)), ((0.4, 7), (4.6, 0))],
    "Ч": [((0.6, 3.6), (0.6, 7)), ((0.6, 6.4), (4.4, 6.4)), ((4.4, 0), (4.4, 7))],
    "Ц": [((0.6, 0.9), (0.6, 7)), ((0.6, 0.9), (4.1, 0.9)), ((4.1, 0.9), (4.1, 7)), ((4.1, 0.9), (5.1, 0.1))],
    "З": [((0.7, 6.4), (4.4, 6.4)), ((4.4, 3.6), (4.4, 6.3)), ((1.3, 3.4), (4.4, 3.4)),
          ((4.4, 0.7), (4.4, 3.3)), ((0.7, 0.6), (4.4, 0.6))],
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


# ------------------------------------------------------------- entrance
def _entry(m, p0, p1, at, main, zg, z0):
    """Portal or plain door with canopy, steps down the slope and lettering."""
    d = p1 - p0
    L = float(np.hypot(*d))
    if L < 1.2:
        return
    dv = d / L
    g = ground(*((p0 + p1) / 2))
    zlo = min(z0, g - .6)
    w = Wall(p0, p1, zlo, zg + 4.0)
    vb = zg - zlo
    ue = min(max(at, 1.4), L - 1.4)
    wd = 3.0 if main else 1.9
    ns = max(2, min(12, int(round((zg - g) / .16)) + 2))
    for i in range(ns):                                    # steps, widest at the bottom
        top = zg - .02 - i * .16
        m.block("concrete", w, ue - wd / 2, 0, wd, top - zlo, .34 * i + .01, .34 * (i + 1), STEP)
    zb = zg - .02 - (ns - 1) * .16
    m.block("concrete", w, ue - wd / 2 - .5, 0, wd + 1.0, zb - zlo,
            .34 * ns, .34 * ns + .7, STEP)                 # apron, buried in the slope
    if main:
        m.block("concrete", w, ue - 1.5, vb, .35, 3.4, .02, .35, CONCRETE)      # portal jambs
        m.block("concrete", w, ue + 1.15, vb, .35, 3.4, .02, .35, CONCRETE)
        m.block("concrete", w, ue - 1.5, vb + 2.75, 3.0, .65, .02, .35, CONCRETE)  # lintel
        m.panel("door", w, ue - 1.0, vb + .02, 2.0, 2.5, .06, DOOR)
        m.panel("glass", w, ue - .92, vb + 1.3, .84, 1.0, .08, GLASS)
        m.panel("glass", w, ue + .08, vb + 1.3, .84, 1.0, .08, GLASS)
        m.block("concrete", w, ue - 1.8, vb + 2.53, 3.6, .18, .02, 1.6, STEP)   # canopy
        l1 = "ФИЗИЧЕСКИ ФАКУЛТЕТ"
        h1 = .40
        tw = sign_width(l1, h1)
        text(m, w, (w.L - tw) / 2, vb + 2.84, h1, l1, INK, n=.37)
    else:
        m.panel("door", w, ue - .8, vb + .02, 1.6, 2.4, .06, DOOR)
        m.block("concrete", w, ue - 1.1, vb + 2.5, 2.2, .16, .02, 1.2, STEP)    # small canopy


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    wc = P.get("wall_color") or WALL
    tr = P.get("accent") or TRIM
    m.cover(b.id)
    ring = [tuple(q[:2]) for q in b["ring"]]
    parts = {p["id"]: p for p in (b.parts or []) if p.get("ring")}
    from shapely.geometry import Point, Polygon, LineString
    from shapely.ops import unary_union
    part_polys = {pid: Polygon([tuple(q[:2]) for q in p["ring"]]) for pid, p in parts.items()}
    ptops = {pid: zg + (p.get("min_height") or 0) + (p.get("height") or 3.4) for pid, p in parts.items()}
    union_others = {pid: unary_union([q for oid, q in part_polys.items() if oid != pid])
                    for pid in part_polys}

    def free_runs(seg, pid):
        """The parts of a wall that are not along another part: a long facade may be
        only partly shared, and skipping the whole wall would leave the roof floating."""
        u = union_others[pid]
        free = seg.difference(seg.intersection(u)) if not u.is_empty else seg
        if free.is_empty:
            return []
        geoms = free.geoms if free.geom_type.startswith("Multi") else [free]
        return [g for g in geoms if g.length >= 1.2]

    def taller_neighbour(mid, pid, top):
        for oid, poly in part_polys.items():
            if oid != pid and ptops[oid] > top + .5 and poly.boundary.distance(Point(mid)) < .3:
                return True
        return False

    # entrances -> hosting part and wall index
    ent_by_part = {}
    for ei, at, main in ENTS:
        p0, p1 = np.array(ring[ei]), np.array(ring[(ei + 1) % len(ring)])
        for pid, p in parts.items():
            pr = [tuple(q[:2]) for q in p["ring"]]
            for j in range(len(pr)):
                if pr[j] == tuple(p0) and pr[(j + 1) % len(pr)] == tuple(p1):
                    ent_by_part.setdefault(pid, []).append((j, at, main, p0, p1))
                    break

    # ------------------------------------------------------------ lod 2: massing only
    if lod == 2:
        for pid, p in parts.items():
            rg = [tuple(q[:2]) for q in p["ring"]]
            if len(rg) > 8:
                rg = list(Polygon(rg).simplify(.8).exterior.coords)[:-1]
            m.prism("flat", rg, z0, ptops[pid], p.get("holes") or [],
                    top_mat="flat", top_color="#8b8a86", color=wc)
        return

    # ------------------------------------------------------------ parts
    for pid, p in parts.items():
        rg = [tuple(q[:2]) for q in p["ring"]]
        ph = p.get("height") or 3.4 * (p.get("levels") or 1)
        lv = max(1, int(p.get("levels") or 1))
        zg_p = zg + (p.get("min_height") or 0)
        top = zg_p + ph
        st = ph / lv
        rr = rng(b.id, "tint", pid)
        wcol = wc if rr.random() < .7 else "#c2bcae"      # a few parts a shade darker
        for i in range(len(rg)):
            p0, p1 = np.array(rg[i]), np.array(rg[(i + 1) % len(rg)])
            d = p1 - p0
            L = float(np.hypot(*d))
            if L < 1.2:
                continue
            mid = (p0 + p1) / 2
            for run in free_runs(LineString([rg[i], rg[(i + 1) % len(rg)]]), pid):
                ra, rb = run.coords[0], run.coords[-1]
                w = Wall(ra, rb, z0, top)
                vz = ground(*mid) - z0
                v0 = zg_p - z0
                LL = run.length
                if LL < 2.5:                               # corner return: plain wall
                    m.wall("plaster", w, color=wcol)
                    if lod == 0:
                        m.block("stone", w, 0, vz + .02, w.L, .95, .02, .08, PLINTH)
                    continue
                bays = max(1, round(LL / 3.3))
                s = LL / bays
                ww_ = min(1.6, s - 1.0)
                db = ()
                for (j, at, main, e0, e1) in ent_by_part.get(pid, []):
                    if j == i:
                        ee = np.array(e0) + (np.array(e1) - np.array(e0)) / L * at
                        uu = run.project(Point(float(ee[0]), float(ee[1])))
                        k = int(uu / s)
                        half = 1.6 if main else 1.0
                        db = tuple(bb for bb in (k - 1, k, k + 1) if 0 <= bb < bays
                                   and bb * s + (s - ww_) / 2 < uu + half
                                   and bb * s + (s - ww_) / 2 + ww_ > uu - half)
                facade(m, w, lod, r, "plaster", wcol, lv, bays, st, v0,
                       ww=ww_, wh=min(1.9, st - 1.2), sillh=1.0, style="white", door_bays=db)
                if lod == 0:
                    m.block("stone", w, 0, vz, w.L, .95, .02, .08, PLINTH)       # plinth
                    for f in range(1, lv):                                      # floor bands
                        m.block("plaster", w, -.03, v0 + f * st - .08, w.L + .06, .16, .02, .07, tr)
                    m.block("plaster", w, -.05, top - z0 - .5, w.L + .1, .5, .02, .14, tr)   # cornice
        # ------------------------------------------------------------ flat roof
        m.polygon("roof_bitumen", rg, top, (), DECK)
        for i in range(len(rg)):
            p0, p1 = np.array(rg[i]), np.array(rg[(i + 1) % len(rg)])
            d = p1 - p0
            L = float(np.hypot(*d))
            if L < 1.2:
                continue
            mid = (p0 + p1) / 2
            if taller_neighbour(mid, pid, top):
                continue
            w = Wall(rg[i], rg[(i + 1) % len(rg)], top - 1.0, top + .8)
            m.block("plaster", w, 0, 1.0, L, .8, -.3, 0, wcol)                  # parapet
            if lod == 0:
                m.block("concrete", w, -.03, 1.8, L + .06, .06, -.36, .06, CAP)  # coping
        if lod == 0 and ph > 6:                                                 # roof kit
            rr2 = rng(b.id, "roofkit", pid)
            cx = sum(q[0] for q in rg) / len(rg)
            cy = sum(q[1] for q in rg) / len(rg)
            from shapely.geometry import Point as _Pt
            for _ in range(3):
                x = cx + rr2.uniform(-.3, .3) * max(q[0] for q in rg)
                y = cy + rr2.uniform(-.3, .3) * max(q[1] for q in rg)
                if not Polygon(rg).contains(_Pt(x, y)):
                    continue
                m.tube("metal", [[x, y, top], [x, y, top + .9]], .16, 6, "#9aa0a4")
        # ------------------------------------------------------------ entrances
        for (j, at, main, e0, e1) in ent_by_part.get(pid, []):
            _entry(m, e0, e1, at, main, zg_p, z0)