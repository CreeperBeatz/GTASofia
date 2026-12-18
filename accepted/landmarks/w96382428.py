"""Факултет по химия и фармация, София университет (бул. Джеймс Баучер 1).

The 1940s faculty block: mustard-ochre plaster with cream trim, a grey plinth,
arched ground-floor windows, one facade pierced by a giant white-framed arched
glazing band with a curved cream pediment, a dentil cornice, a roof-top drum
with a lead dome, tile-hipped and gabled wings, a free-standing arcade of dark
granite piers with cream arch rings in front of the west wing, and the
university name board on the lawn.

Data parts: central 8-floor block (r15932103, 23.7 m, flat roof) with drum
(r19135554), dome (w1178297058) and stair box (w1387088077); two 5-floor
gabled wings (15 m); two 6-floor hipped wings (17.9 m); two 2-floor wings.

Params: wall_color, accent (trim), roof_color."""
import math
import numpy as np
from ks import Wall, ground
from parts.windows import facade
from parts.roofs import pitched_roof, flat_roof

WALL = "#c1913e"          # mustard-ochre plaster, sun-faded
TRIM = "#eae3d1"          # cream trim: surrounds, cornices, arch bands
COURSE = "#d3c5a2"        # floor string course, a shade below the trim
PLINTH = "#7b766c"        # grey-brown plinth
ROOF = "#9a5640"          # muted terracotta tile
DOME = "#82898e"          # lead-grey cupola
GRANE = "#59554d"         # dark granite piers and portal
DECK = "#6b6862"          # flat-roof bitumen
GLASS = "#5d6f7e"
GLASS2 = "#6a7d8c"
DARK = "#33302c"
DOOR = "#4a3a2c"
BOARD = "#d6d3c9"         # name board face (light panel, dark text, as in the photo)
BOARDF = "#ece9df"        # name board frame
STEP = "#b0aa9d"
INK = "#3a3733"

# ------------------------------------------------------------- stroke font (5 x 7 cell)
SEG = {
    "А": [((0.5, 0), (0.5, 7)), ((4.5, 0), (4.5, 7)), ((0.5, 6.4), (4.5, 6.4)), ((0.5, 3.1), (4.5, 3.1))],
    "В": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.5), (4.3, 3.5)), ((0.6, 0.6), (4.3, 0.6)),
          ((4.3, 3.6), (4.3, 6.3)), ((4.3, 0.7), (4.3, 3.4))],
    "Е": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.5, 6.4)), ((0.6, 3.3), (4.0, 3.3)), ((0.6, 0.6), (4.5, 0.6))],
    "З": [((0.7, 6.4), (4.4, 6.4)), ((4.4, 3.6), (4.4, 6.3)), ((1.3, 3.4), (4.4, 3.4)),
          ((4.4, 0.7), (4.4, 3.3)), ((0.7, 0.6), (4.4, 0.6))],
    "И": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.2), (4.4, 0.8))],
    "Й": [((0.6, 0), (0.6, 5.3)), ((4.4, 0), (4.4, 5.3)), ((0.6, 4.7), (4.4, 0.7)), ((1.5, 6.3), (3.5, 6.3))],
    "К": [((0.6, 0), (0.6, 7)), ((0.6, 3.4), (4.4, 7)), ((0.6, 3.4), (4.4, 0))],
    "Л": [((1.5, 7), (0.4, 0)), ((4.2, 0), (4.2, 7)), ((1.5, 6.4), (4.2, 6.4))],
    "М": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.3), (2.5, 2.6)), ((2.5, 2.6), (4.4, 6.3))],
    "Н": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 3.2), (4.4, 3.2))],
    "О": [((0.6, 0.6), (4.4, 0.6)), ((0.6, 6.4), (4.4, 6.4)), ((0.6, 0.7), (0.6, 6.3)), ((4.4, 0.7), (4.4, 6.3))],
    "П": [((0.6, 0), (0.6, 7)), ((4.4, 0), (4.4, 7)), ((0.6, 6.4), (4.4, 6.4))],
    "Р": [((0.6, 0), (0.6, 7)), ((0.6, 6.4), (4.3, 6.4)), ((0.6, 3.4), (4.3, 3.4)), ((4.3, 3.5), (4.3, 6.3))],
    "С": [((0.7, 6.4), (4.5, 6.4)), ((0.7, 0.6), (4.5, 0.6)), ((0.7, 0.7), (0.7, 6.3))],
    "Т": [((0.4, 6.4), (4.6, 6.4)), ((2.5, 0), (2.5, 6.3))],
    "У": [((0.7, 7), (2.5, 3.1)), ((4.3, 7), (2.3, 0))],
    "Ф": [((2.5, 0), (2.5, 7)), ((0.5, 1.8), (4.5, 1.8)), ((0.5, 5.2), (4.5, 5.2)),
          ((0.5, 1.9), (0.5, 5.1)), ((4.5, 1.9), (4.5, 5.1))],
    "Х": [((0.4, 0), (4.6, 7)), ((0.4, 7), (4.6, 0))],
    "Ц": [((0.6, 0.9), (0.6, 7)), ((0.6, 0.9), (4.1, 0.9)), ((4.1, 0.9), (4.1, 7)), ((4.1, 0.9), (5.1, 0.1))],
    "Ч": [((0.6, 3.6), (0.6, 7)), ((0.6, 6.4), (4.4, 6.4)), ((4.4, 0), (4.4, 7))],
    "Я": [((4.3, 0), (4.3, 7)), ((1.3, 6.4), (4.2, 6.4)), ((1.3, 4.1), (1.3, 6.3)),
          ((1.3, 3.7), (4.2, 3.7)), ((1.7, 3.6), (0.5, 0))],
    ".": [((2.2, 0.2), (2.9, 0.9))],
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


# ------------------------------------------------------------- small helpers
class Mass:
    """Stands in for a building where parts.roofs wants ring/holes/box/area."""

    def __init__(self, ring, holes=None):
        self.ring = [tuple(p[:2]) for p in ring]
        self.holes = holes or []
        xs = [p[0] for p in self.ring]
        ys = [p[1] for p in self.ring]
        self.box = [max(xs) - min(xs), max(ys) - min(ys)]
        from shapely.geometry import Polygon
        self.area = float(Polygon(self.ring, self.holes).area)


def _disc(m, mat, w, cu, cv, rad, n, color, segs=10, a0=0.0, a1=2 * math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=6):
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def circle(cx, cy, r, n=16):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def arched_win(m, w, cu, vb, ww, wh, lod, glass=GLASS, tr=TRIM):
    """Arched window: rect + semicircular fan, cream jambs, arch band, sill."""
    if lod >= 2:
        return
    rh = wh - ww / 2
    if lod == 1:
        m.panel("glass", w, cu - ww / 2, vb, ww, rh, .02, glass)
        _disc(m, "glass", w, cu, vb + rh, ww / 2, .02, glass, segs=6, a0=0, a1=math.pi)
        return
    m.panel("glass", w, cu - ww / 2, vb, ww, rh, .03, glass)
    _disc(m, "glass", w, cu, vb + rh, ww / 2, .03, glass, segs=8, a0=0, a1=math.pi)
    _arcband(m, "plaster", w, cu, vb + rh, ww / 2, ww / 2 + .17, 0, math.pi, .02, .12, tr, segs=6)
    m.block("plaster", w, cu - ww / 2 - .17, vb, .17, rh, .02, .12, tr)
    m.block("plaster", w, cu + ww / 2, vb, .17, rh, .02, .12, tr)
    m.block("plaster", w, cu - ww / 2 - .24, vb - .14, ww + .48, .14, .02, .14, tr)   # sill


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    wc = P.get("wall_color") or WALL
    tr = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    m.cover(b.id)
    parts = {p["id"]: p for p in (b.parts or []) if p.get("ring")}
    CUSTOM = ("w1178297058", "r19135554", "w1387088077")      # drum, dome, stair box: built below
    cen = parts.get("r15932103")

    # party walls from the building edge list (no windows where party > .5)
    party = []
    for e in (b.get("edges") or []):
        if (e.get("party") or 0) > .5:
            a = np.array(b["ring"][e["i"]][:2])
            q = np.array(b["ring"][(e["i"] + 1) % len(b["ring"])][:2])
            party.append(((a + q) / 2, np.array(e["normal"], float)))
    from shapely.geometry import Point, Polygon, LineString
    from shapely.ops import unary_union
    part_polys = {pid: Polygon([tuple(q[:2]) for q in p["ring"]]) for pid, p in parts.items()}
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

    def shared(mid, pid):
        """True where a wall runs along another part's boundary (interparty wall)."""
        for oid, poly in part_polys.items():
            if oid != pid and poly.boundary.distance(Point(mid)) < .3:
                return True
        return False

    def party_wall(mid, nrm):
        for pm, pn in party:
            if math.dist(pm, mid) < 1.5 and abs(float(pn @ nrm)) > .98:
                return True
        return False

    # ------------------------------------------------------------ lod 2: massing only
    if lod == 2:
        for pid, p in parts.items():
            if pid in CUSTOM:
                continue
            ring = [tuple(q[:2]) for q in p["ring"]]
            if len(ring) > 8:
                ring = list(Polygon(ring).simplify(.7).exterior.coords)[:-1]
            zt = zg + (p.get("min_height") or 0) + (p.get("height") or 3.4)
            topc = rc if p.get("roof") in ("gabled", "hipped") else "#8b8a86"
            m.prism("flat", ring, z0, zt, p.get("holes") or [], top_mat="flat", top_color=topc, color=wc)
        if cen:
            cx, cy = _centroid([tuple(q[:2]) for q in cen["ring"]])
            m.prism("flat", circle(cx, cy, 2.3, 8), zg + 23.2, zg + 26.4, color=wc)
            m.revolve("flat", [(1.9, 0), (1.7, 1.4), (1.0, 2.4), (.05, 3.1)], (cx, cy, zg + 26.3),
                      sides=8, color=DOME)
        return

    # ------------------------------------------------------------ generic wings
    def wing(p, pid):
        ring = [tuple(q[:2]) for q in p["ring"]]
        ph = p.get("height") or 3.4 * (p.get("levels") or 1)
        lv = max(1, int(p.get("levels") or 1))
        zg_p = zg + (p.get("min_height") or 0)
        top = zg_p + ph
        st = ph / lv
        mass = Mass(ring, p.get("holes"))
        for i in range(len(ring)):
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            d = p1 - p0
            L = float(np.hypot(*d))
            if L < 1.2:
                continue
            mid = (p0 + p1) / 2
            nrm = np.array([d[1], -d[0]]) / L
            if party_wall(mid, nrm):
                continue
            for run in free_runs(LineString([ring[i], ring[(i + 1) % len(ring)]]), pid):
                ra, rb = run.coords[0], run.coords[-1]
                w = Wall(ra, rb, z0, top)
                vz = ground(*mid) - z0
                v0 = zg_p - z0
                LL = run.length
                if LL < 2.5:                                       # corner return: plain wall
                    m.wall("plaster", w, color=wc)
                    if lod == 0:
                        m.block("stone", w, 0, vz + .02, w.L, .95, .02, .08, PLINTH)
                        m.block("plaster", w, -.06, top - z0 - .5, w.L + .12, .5, .02, .18, tr)
                    continue
                bays = max(1, round(LL / 3.5))
                facade(m, w, lod, r, "plaster", wc, lv, bays, st, v0,
                       ww=min(1.55, LL / bays - .8), wh=min(1.85, st - 1.15), sillh=1.0, style="white")
                if lod == 0:
                    m.block("stone", w, 0, vz, w.L, .95, .02, .08, PLINTH)                       # plinth
                    for f in range(1, lv):                                                      # string courses
                        m.block("plaster", w, -.04, v0 + f * st - .06, w.L + .08, .12, .02, .07, COURSE)
                    m.block("plaster", w, -.06, top - z0 - .5, w.L + .12, .5, .02, .18, tr)      # cornice
                    m.block("plaster", w, 0, top - z0 - .86, w.L, .14, .02, .11, tr)
        shape = p.get("roof")
        if shape in ("gabled", "hipped"):
            pitched_roof(m, mass, top, lod, r, shape, 28, .4, rc, 0, 0)
        else:
            flat_roof(m, mass, top, lod, r, .45, details=False)

    for pid, p in parts.items():
        if pid in CUSTOM or pid == "r15932103":
            continue
        wing(p, pid)

    # ------------------------------------------------------------ central block
    best_sse = None
    if cen:
        ring = [tuple(q[:2]) for q in cen["ring"]]
        ph, lv = 23.7, 8
        top = zg + ph
        st = ph / lv
        for i in range(len(ring)):
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            d = p1 - p0
            L = float(np.hypot(*d))
            if L < 6:
                continue
            n = np.array([d[1], -d[0]]) / L
            if float(n @ np.array([0.44, -0.9])) > .8:
                best_sse = (i, d / L, L, n)
        mass = Mass(ring)
        for i in range(len(ring)):
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            d = p1 - p0
            L = float(np.hypot(*d))
            if L < 1.2:
                continue
            mid = (p0 + p1) / 2
            nrm = np.array([d[1], -d[0]]) / L
            if shared(mid, "r15932103") or party_wall(mid, nrm):
                continue
            w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, top)
            vz = ground(*mid) - z0
            v0 = zg - z0
            sse = best_sse and i == best_sse[0]
            bays = max(1, round(L / 3.4))
            s = L / bays
            uc = 10.5
            ue = L - 1.8
            if sse:
                skip = (lambda f, k: f == 0 or (abs((k + .5) * s - uc) < 4.3 and f > 0)
                        or (abs((k + .5) * s - ue) < 1.6 and f < 3))
            else:
                skip = (lambda f, k: f == 0)
            facade(m, w, lod, r, "plaster", wc, lv, bays, st, v0,
                   ww=min(1.5, s - .8), wh=min(1.8, st - 1.2), sillh=1.05, style="white", skip=skip)
            if lod == 0:
                for k in range(bays):                       # arched ground-floor windows
                    cu = (k + .5) * s
                    if sse and abs(cu - ue) < 1.6:
                        continue
                    arched_win(m, w, cu, vz + 2.35, 1.15, 1.65, 0,
                               glass=GLASS2 if sse and abs(cu - uc) < 3.9 else GLASS)
                m.block("stone", w, 0, vz, w.L, 2.2, .02, .08, PLINTH)   # rusticated base
                ng = max(2, int(w.L / 1.15))
                for k in range(ng):                                          # vertical grooves
                    m.block("stone", w, (k + .5) * w.L / ng - .035, vz + .05, .07, 2.0,
                            .08, .11, "#6d6961")
                m.block("plaster", w, -.02, vz + 2.2, w.L + .04, .15, .02, .10, COURSE)   # coping
                for f in range(1, lv):
                    m.block("plaster", w, -.04, v0 + f * st - .06, w.L + .08, .12, .02, .07, COURSE)
                m.block("plaster", w, -.08, top - z0 - .62, w.L + .16, .62, .02, .24, tr)     # main cornice
                nd = max(2, int(w.L / 1.1))                                             # dentils
                for k in range(nd):
                    m.block("plaster", w, (k + .5) * w.L / nd - .16, top - z0 - .84, .32, .22, .02, .17, tr)
                m.block("plaster", w, 0, top - z0 - 1.16, w.L, .16, .02, .12, tr)
                if sse:
                    _glazing_band(m, w, uc, v0, st, top - z0, tr)
                    _entrance(m, w, ue, vz, tr)
        # flat roof deck (the drum and stair box stand on it)
        m.polygon("roof_bitumen", ring, top, (), DECK)
        # ------------------------------------------------------------ drum, dome, stair box
        cx, cy = _centroid(ring)
        m.prism("plaster", circle(cx, cy, 2.3), zg + 23.2, zg + 26.45, color=wc)
        if lod < 2:
            m.prism("plaster", circle(cx, cy, 2.45), zg + 26.45, zg + 26.8, color=tr)     # drum cornice
            for k in range(8):                                                             # drum windows
                a = 2 * math.pi * k / 8 + .3
                w = Wall((cx + 2.3 * math.cos(a), cy + 2.3 * math.sin(a)),
                         (cx + 2.3 * math.cos(a + .35), cy + 2.3 * math.sin(a + .35)), zg + 23.9, zg + 26.3)
                m.panel("glass", w, w.L * .25, .55, w.L * .5, 1.5, .03, DARK)
        m.revolve("roof_metal", [(1.9, 0), (1.95, .5), (1.72, 1.3), (1.25, 2.2), (.55, 2.9), (.05, 3.2)],
                  (cx, cy, zg + 26.6), sides=14 if lod == 0 else 8, color=DOME)
        if lod == 0:
            m.tube("metal", [[cx, cy, zg + 29.7], [cx, cy, zg + 30.6]], .05, 6, DARK)
        sb = parts.get("w1387088077")
        if sb:
            sbr = [tuple(q[:2]) for q in sb["ring"]]
            m.prism("plaster", sbr, zg + 23.2, zg + 26.6, color=wc)
            if lod < 2:
                m.prism("plaster", sbr, zg + 26.6, zg + 26.85, color=tr)
        # ------------------------------------------------------------ name board on the lawn
        if best_sse and lod < 2:
            i, dvec, L, n = best_sse
            _board(m, np.array(ring[i]) + dvec * (L * .38) + n * 4.5, dvec, lod)
            # ------------------------------------------------------------ flags on the west wing roof
            if lod == 0:
                wp = parts.get("w1101319318")
                if wp:
                    wr = [tuple(q[:2]) for q in wp["ring"]]
                    for k in range(len(wr)):
                        a, bq = np.array(wr[k]), np.array(wr[(k + 1) % len(wr)])
                        dd = bq - a
                        LL = float(np.hypot(*dd))
                        nn = np.array([dd[1], -dd[0]]) / LL
                        if LL > 30 and float(nn @ np.array([0.444, -0.896])) > .97:
                            for j, s in enumerate((0, 1)):
                                fp = a + dd / LL * (LL - 3.0 - s * 2.6) - nn * 2.5
                                _flag(m, fp, dd / LL, zg + 15.8, j)
                            break

    # ------------------------------------------------------------ entrance arcade in front of the west wing
    if lod < 2:
        wp = parts.get("w1101319318")
        if wp:
            wr = [tuple(q[:2]) for q in wp["ring"]]
            for k in range(len(wr)):
                a, bq = np.array(wr[k]), np.array(wr[(k + 1) % len(wr)])
                dd = bq - a
                LL = float(np.hypot(*dd))
                nn = np.array([dd[1], -dd[0]]) / LL
                if LL > 30 and float(nn @ np.array([0.444, -0.896])) > .97:
                    _arcade(m, z0, a + dd / LL * (LL - .6 - 27.3) + nn * 3.0, dd / LL, 27.3, wc, tr, lod)
                    break


def _centroid(ring):
    n = len(ring)
    return sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n


def _glazing_band(m, w, uc, v0g, st, topH, tr):
    """Giant white-framed arched glazing over the upper floors, at wall-local u = uc."""
    hw = 3.5                            # half width: the whole bay pierce, as in the photo
    vb = v0g + 3.3                      # band starts above the first floor
    vs = topH - 3.4                     # arch springing
    R = hw
    g = .03
    m.panel("glass", w, uc - hw + .28, vb, 2 * hw - .56, vs - vb, g, GLASS)
    _disc(m, "glass", w, uc, vs, R - .28, g, GLASS, segs=10, a0=0, a1=math.pi)
    for uu in (uc - hw, uc + hw - .28):                    # white jambs
        m.block("plaster", w, uu, vb - .3, .28, vs - vb + .3, g, .15, tr)
    for f in range(1, 9):                                 # transom per floor
        v = v0g + f * st
        if vb < v < vs - .2:
            m.block("plaster", w, uc - hw, v - .09, 2 * hw, .18, g, .13, tr)
    for fr in (-1.75, 0, 1.75):                           # mullions: four lights
        m.block("plaster", w, uc + fr - .07, vb, .14, vs - vb, g, .11, tr)
    _arcband(m, "plaster", w, uc, vs, R - .28, R - .02, 0, math.pi, g, .15, tr, segs=10)     # arch frame
    _arcband(m, "plaster", w, uc, vs, R + .55, R + 1.05, .12, math.pi - .12, g, .14, tr, segs=10)  # curved pediment
    m.block("plaster", w, uc - .3, vs + R - .12, .6, .5, g, .17, tr)                         # keystone
    m.block("plaster", w, uc - hw - .22, vb - .3, 2 * hw + .44, .3, .02, .18, tr)             # sill under band


def _entrance(m, w, ue, vb, tr):
    """Granite portal, door, canopy and landing at the east end of the SSE facade."""
    m.block("stone", w, ue - 1.6, vb, 3.2, 3.2, .02, .12, GRANE)
    m.panel("door", w, ue - 1.0, vb + .02, 2.0, 2.6, .14, DOOR)
    m.panel("glass", w, ue - .88, vb + 1.5, .8, .95, .16, GLASS)
    m.panel("glass", w, ue + .08, vb + 1.5, .8, .95, .16, GLASS)
    m.block("concrete", w, ue - 1.9, vb + 3.2, 3.8, .2, .02, 1.6, STEP)                       # canopy
    m.block("concrete", w, ue - 1.8, vb - .12, 3.6, .14, .02, 1.7, STEP)                      # landing


def _board(m, c0, dvec, lod):
    """University name board on the lawn: low light panel, dark Cyrillic text, two posts."""
    bw, bh = 3.0, 1.0
    rot = math.degrees(math.atan2(dvec[1], dvec[0]))
    zb = ground(*c0)
    m.box("concrete", (c0[0], c0[1], zb + .55 + bh / 2), (bw + .12, .14, bh + .12), rot, BOARDF)
    for s in (-1, 1):
        px = c0 + dvec * s * (bw / 2 - .35)
        m.tube("metal_dark", [[px[0], px[1], zb - .15], [px[0], px[1], zb + .75]], .045, 6, DARK)
    if lod == 0:
        wv = Wall(c0 - dvec * bw / 2, c0 + dvec * bw / 2, zb + .55, zb + .55 + bh)
        m.panel("concrete", wv, .06, .06, bw - .12, bh - .12, .10, BOARD)
        lines = [("СОФИЙСКИ УНИВЕРСИТЕТ", .20), ("СВ. КЛИМЕНТ ОХРИДСКИ", .16), ("ФАКУЛТЕТ ПО ХИМИЯ", .20)]
        for j, (ln, hh) in enumerate(lines):
            tw = sign_width(ln, hh)
            text(m, wv, (wv.L - tw) / 2, bh - .10 - (j + 1) * .29, hh, ln, INK, n=.12)


def _flag(m, fp, dvec, zr, kind):
    m.tube("metal", [[fp[0], fp[1], zr], [fp[0], fp[1], zr + 6.5]], .06, 6, "#9aa0a4")
    fw = 2.1
    if kind == 0:                                    # Bulgarian tricolour
        for j, fc in enumerate(("#e8e6e0", "#1f7a4d", "#d62612")):
            z1 = zr + 6.4 - j * .3
            m.quad("fabric", [fp[0], fp[1], z1], [fp[0] + dvec[0] * fw, fp[1] + dvec[1] * fw, z1],
                   [fp[0] + dvec[0] * fw + .1, fp[1] + dvec[1] * fw + .1, z1 - .3],
                   [fp[0] + .1, fp[1] + .1, z1 - .3], fc)
    else:                                            # university blue
        z1 = zr + 6.4
        m.quad("fabric", [fp[0], fp[1], z1], [fp[0] + dvec[0] * 1.8, fp[1] + dvec[1] * 1.8, z1],
               [fp[0] + dvec[0] * 1.8 + .1, fp[1] + dvec[1] * 1.8 + .1, z1 - 1.15],
               [fp[0] + .1, fp[1] + .1, z1 - 1.15], "#2b4d8e")


def _arcade(m, z0, a0, dvec, run, wc, tr, lod):
    """Free-standing screen arcade: granite piers, cream arch rings, open bays,
    following the slope on a stepped platform. a0 = first pier on the line."""
    n = np.array([dvec[1], -dvec[0]])               # outward (towards the street)
    U, NP = 3.9, 7                                  # bay unit, number of bays
    R, VS = 1.4, 2.6                                # arch radius, springing
    CW = 4.0                                        # spandrel top / pier top
    z_a, z_b = ground(*(a0)), ground(*(a0 + dvec * run))

    def zl(t):
        return z_a + (z_b - z_a) * t

    def P(t, off=0.0):
        return a0 + dvec * (run * t) + n * off

    for k in range(NP):                             # stepped platform per bay
        t0, t1 = k / NP, (k + 1) / NP
        p0, p1 = P(t0, 0), P(t1, 0)
        zz = zl((t0 + t1) / 2)
        q = [p0 + n * .55, p1 + n * .55, p1 - n * .55, p0 - n * .55]
        m.prism("concrete", q, z0, zz + .3, top_mat="concrete", top_color=STEP, color=PLINTH)
    for k in range(NP + 1):                         # piers
        t = k / NP
        c = P(t)
        zc = zl(t)
        w = Wall(c - dvec * .575, c + dvec * .575, zc - .6, zc + CW)
        m.block("concrete", w, 0, 0, 1.15, CW, -.3, .3, GRANE)
        m.block("concrete", w, -.06, -.5, 1.27, .75, -.36, .36, PLINTH)     # pier foot, hides the slope break
    for k in range(NP):                             # bays: dark loggia, spandrel, arch ring, shoulders
        t = (k + .5) / NP
        c = P(t)
        zc = zl(t)
        wD = Wall(c - dvec * (U / 2 - .62), c + dvec * (U / 2 - .62), zc - .6, zc + CW + .5)
        m.panel("flat", wD, 0, .3, U - 1.24, CW + .2, .10, "#262421")       # open corridor in shadow
        w = Wall(c - dvec * U / 2, c + dvec * U / 2, zc - .6, zc + CW + .35)
        m.block("plaster", w, 0, CW, U, .35, -.3, .3, wc)                    # spandrel band
        cc = U / 2                                                        # arch centre in wall coords
        _arcband(m, "plaster", w, cc, VS, R, R + .22, 0, math.pi, -.32, .32, tr, segs=7)
        if lod == 0:
            for side in (-1, 1):                                          # shoulder fill (fan from corner)
                cx = cc + side * R
                tp = (cx, VS + R)
                for j in range(4):
                    a1_ = math.pi / 2 * j / 4 + (0 if side > 0 else math.pi / 2)
                    a2_ = math.pi / 2 * (j + 1) / 4 + (0 if side > 0 else math.pi / 2)
                    pa = (cc + R * math.cos(a1_), VS + R * math.sin(a1_))
                    pb = (cc + R * math.cos(a2_), VS + R * math.sin(a2_))
                    for nn_ in (-.3, .3):
                        m.tri("plaster", [w.at(*tp, nn_), w.at(*pa, nn_), w.at(*pb, nn_)], color=wc)
        m.block("plaster", w, -.03, CW + .35, U + .06, .3, -.4, .4, tr)    # cornice
    # (the last pier of the loop above already closes the arcade)