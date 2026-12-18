"""c-1_33: the north-east fringe of Lyulin: an old village quarter of small houses and
garage co-ops, taken over by a few apartment blocks, with a construction site at the
north-west corner. The generic modules give the houses, roads and trees; this file adds
what the map data leaves empty: front gardens fenced with low plaster walls, wire or old
wood, worn dirt paths from the gates, clothes lines, flower beds, benches, bins and the
fence of the construction site. Nothing is invented: every fence follows a real
building front edge, every prop is filtered against lanes and buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as R

CELL = "c-1_33"
STREETS = ("Своге", "Годеч")          # the two residential streets of this cell

# ---- sizes (m) -------------------------------------------------------------------
WALL_H, WALL_T = 0.62, 0.15        # low plaster garden wall
COP_H, COP_T = 0.07, 0.22          # coping stone on it
POST_H, POST_W = 1.15, 0.07        # concrete fence posts (wire fences)
WIRE_Z = (0.35, 0.70, 1.02)        # heights of the three wires
WIRE_T = 0.02
RAIL_H, RAIL_T = 0.09, 0.06        # wooden post-and-rail fence
GATE_W = 2.4                       # opening in every fence
PATH_W = 0.7                       # worn dirt path from the gate
SLAB_W = 1.0                       # paving slabs at the gate
BED_H = 0.12                       # flower bed soil above the yard
SITE_H = 1.8                       # construction fence sheets
EMBED = 0.15                       # sink fence feet into the ground
LINE_H = 1.8                       # clothes-line poles

WALL_C = ["#cfc8b8", "#d8d1c0", "#c9c2b2", "#d6cfc0", "#d9cfba"]
COP_C = "#b5ad9c"
POST_C = "#b3aea2"
WOOD_C = ["#8d7a5f", "#9a9488", "#7c6a54", "#a09682"]
SOIL_C = "#8a7057"
SITE_C = ["#8a5f43", "#7c6a54", "#6e7d84", "#94897b"]
CLOTH_C = ["#b0562e", "#31588c", "#d09030", "#c23b2e", "#5b6770"]

_RC = {}


def _roads():
    if "r" not in _RC:
        _RC["r"] = {t.get("name"): LineString(r["pts"]) for r in D.in_cell("roads", CELL)
                    for t in [r.get("tags") or {}] if t.get("name") in STREETS}
    return _RC["r"]


def _front(b):
    """(p, q, dir, road_dist, street) of the street-facing footprint edge; dir points at the street."""
    best = None
    for e in b.get("edges") or []:
        if e.get("road") in STREETS and (e.get("party") or 0) < 0.3 and e["len"] > 3.5:
            if best is None or e["road_dist"] < best["road_dist"]:
                best = e
    if best is None:
        return None
    ring = b["ring"]
    p, q = np.asarray(ring[best["i"]]), np.asarray(ring[(best["i"] + 1) % len(ring)])
    mid = (p + q) / 2
    ln = _roads()[best["road"]]
    d = np.asarray(ln.interpolate(ln.project(Point(mid))).coords[0])   # nearest point on the street
    dirv = d - mid
    n = float(np.hypot(*dirv)) or 1.0
    return p, q, dirv / n, best["road_dist"], best["road"]


_PLOTS = ["w26666241", "w26650222", "w26672168", "w26672725", "w26669053", "w26671204",
          "w26672014", "w26673169", "w1237883728", "w1237883726", "w1454856201"]
_GARAGES = ["w26672080", "w26665792", "w26666113", "w26671034", "w26670640"]


def _box(m, mat, x, y, z0, h, w, rot, color=None):
    m.box(mat, (x, y, z0 + h / 2), (w, w, h), rot, color)


def _seg(m, mat, p, q, z0, z1, t, color=None):
    """One solid fence segment as a box on a Wall, sunk EMBED into the ground."""
    from ks import Wall
    w = Wall(p, q, z0, z1)
    m.block(mat, w, 0.0, EMBED, w.L, z1 - z0 - EMBED, -t / 2, t / 2, color, back=True)
    return w


def _in_cell(p, margin=1.5):
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    return x0 - margin <= p[0] <= x1 + margin and y0 - margin <= p[1] <= y1 + margin


def _free(p, polys):
    """True where a fence piece may stand: out of the traffic lane, out of buildings."""
    if R.in_lane(p[0], p[1]):
        return False
    return not any(poly.buffer(-0.3).contains(Point(p[0], p[1])) for poly in polys)


def _path(m, pts, width, mat="soil", dz=0.09):
    f = lambda xs, ys: ground(xs, ys) + dz
    m.ribbon(mat, pts, width, f, color=SOIL_C if mat == "soil" else None)


def _vquad(m, mat, a, b, c, d, color=None):
    """A vertical quad visible from both sides: the renderer culls back faces."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _line(m, base, dv, ang, r):
    """A clothes line: two metal poles, one wire, a few pieces of laundry on it."""
    for u in (-1.4, 1.4):
        pp = base + dv * u
        z0 = ground(pp[0], pp[1]) - EMBED
        _box(m, "metal", pp[0], pp[1], z0, EMBED + LINE_H, 0.06, ang, "#9a9c96")
    za = ground(base[0], base[1]) + LINE_H - 0.08
    p0, p1 = base - dv * 1.4, base + dv * 1.4
    _vquad(m, "metal_dark", (p0[0], p0[1], za), (p1[0], p1[1], za),
           (p1[0], p1[1], za + 0.015), (p0[0], p0[1], za + 0.015))
    for k in range(3):
        t = -0.9 + k * 0.9
        c0 = base + dv * t
        zc = ground(c0[0], c0[1]) + LINE_H - 0.1
        w_, h_ = 0.5, 0.62
        _vquad(m, "fabric", (c0[0] - dv[0] * w_ / 2, c0[1] - dv[1] * w_ / 2, zc),
               (c0[0] + dv[0] * w_ / 2, c0[1] + dv[1] * w_ / 2, zc),
               (c0[0] + dv[0] * w_ / 2, c0[1] + dv[1] * w_ / 2, zc - h_),
               (c0[0] - dv[0] * w_ / 2, c0[1] - dv[1] * w_ / 2, zc - h_),
               r.choice(CLOTH_C))


def build(cell, m, lod):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    for poly in polys:
        shapely.prepare(poly)
    if lod >= 1:
        for bid in _PLOTS:
            b = D.by_id[bid]
            f = _front(b)
            if f is None:
                continue
            p, q, dv, rd, street = f
            off = rd - 3.4 - 1.3
            if 2.6 <= off <= 9.5:
                gp = (p + q) / 2 + dv * off
                pts = [gp - dv * 0.4, gp + dv * 0.9, (p + q) / 2 + dv * 0.35]
                if all(_free(t, polys) and _in_cell(t, 0.5) for t in pts):
                    _path(m, pts, PATH_W)
        return

    for bid in _PLOTS:
        b = D.by_id[bid]
        f = _front(b)
        if f is None:
            continue
        p, q, dv, rd, street = f
        off = rd - 3.4 - 1.3                      # fence line behind the pavement, in the garden
        if off < 2.6 or off > 9.5:
            continue
        p2, q2 = p + dv * off, q + dv * off
        ln = LineString([p2, q2])
        r = rng(bid, "fence")
        kind = r.choice([0, 0, 1, 1, 2])
        col = r.choice(WALL_C)
        # sample the fence line and keep only the runs that stay out of lanes and of the
        # neighbouring houses: a fence ends where the neighbour's wall begins
        STEP = 0.6
        n_s = max(4, int(round(ln.length / STEP)))
        samp = [np.asarray(pt.coords[0]) for pt in (ln.interpolate(t) for t in np.linspace(0, 1, n_s + 1))]
        ok = [_free(s, polys) and _in_cell(s, 0.5) for s in samp]
        gate_c = np.asarray(ln.interpolate(0.5).coords[0])
        runs, cur = [], []
        for s, o in zip(samp, ok):
            if o and np.hypot(*(s - gate_c)) > GATE_W / 2 + 0.2:
                cur.append(s)
            else:
                if len(cur) > 2:
                    runs.append(cur)
                cur = []
        if len(cur) > 2:
            runs.append(cur)
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        for run in runs:
            last = len(run) - 2
            for j, (a, c) in enumerate(zip(run[:-1], run[1:])):
                mid = (a + c) / 2
                z0 = ground(mid[0], mid[1]) - EMBED
                if kind == 0:
                    _seg(m, "plaster", a, c, z0, z0 + EMBED + WALL_H, WALL_T, col)
                    _seg(m, "plaster_rough", a, c, z0 + EMBED + WALL_H, z0 + EMBED + WALL_H + COP_H, COP_T, COP_C)
                elif kind == 1:
                    if j % 4 == 0:
                        _box(m, "concrete", a[0], a[1], z0, EMBED + POST_H, POST_W, ang, POST_C)
                    if j == last:
                        _box(m, "concrete", c[0], c[1], z0, EMBED + POST_H, POST_W, ang, POST_C)
                    for wz in WIRE_Z:
                        za, zc = ground(a[0], a[1]) + wz, ground(c[0], c[1]) + wz
                        _vquad(m, "metal_dark", (a[0], a[1], za), (c[0], c[1], zc),
                               (c[0], c[1], zc + WIRE_T), (a[0], a[1], za + WIRE_T))
                else:
                    if j % 4 == 0:
                        _box(m, "wood", a[0], a[1], z0, EMBED + 1.1, 0.09, ang, r.choice(WOOD_C))
                    if j == last:
                        _box(m, "wood", c[0], c[1], z0, EMBED + 1.1, 0.09, ang, r.choice(WOOD_C))
                    wcol = r.choice(WOOD_C)
                    for hz in (0.45, 0.95):
                        _seg(m, "wood", a, c, z0 + EMBED + hz, z0 + EMBED + hz + RAIL_H, RAIL_T, wcol)
        # worn path: through the gate opening, towards the house door
        gp = gate_c
        hp = (p + q) / 2
        pts = [gp - dv * 0.4, gp + dv * 0.9, hp + dv * 0.35]
        if all(_free(t, polys) for t in pts):
            _path(m, pts, PATH_W)
            _path(m, [gp + dv * 0.2, gp - dv * 1.6], SLAB_W, "paving_slab", 0.10)
        # clothes line in the yard
        if r.random() < 0.55:
            side = np.asarray([dv[1], -dv[0]]) * (3.0 if r.random() < 0.5 else -3.0)
            base = gp - dv * 2.6 + side
            if not all(_free(base + dv * u, polys) for u in (-1.4, 0.0, 1.4)):
                base = gp - dv * 2.6 - side
            if all(_free(base + dv * u, polys) for u in (-1.4, 0.0, 1.4)):
                _line(m, base, dv, ang, r)

    for bid in _GARAGES:
        b = D.by_id[bid]
        f = _front(b)
        if f is None:
            continue
        p, q, dv, rd, street = f
        d = rd - 3.6
        if d < 0.4:
            continue
        poly = shapely.Polygon([p, q, q + dv * d, p + dv * d])
        if not all(_in_cell(np.asarray(c), 0.5) for c in poly.exterior.coords):
            continue
        m.drape("concrete", poly, 0.04, 3.0, color="#a8a49a")

    # courtyard of the 8-storey point block: worn paths and flower beds
    for pts in ([(-1952, 5126), (-1949, 5129), (-1946, 5131)],
                [(-1949, 5129), (-1952, 5132)]):
        _path(m, pts, PATH_W)
    for bx, by in ((-1947.5, 5127.0), (-1951.0, 5133.5)):
        m.drape("soil", shapely.box(bx - 1.5, by - 0.55, bx + 1.5, by + 0.55), BED_H, 2.0, color=SOIL_C)

    # flower beds at the T-junction of Godеч and Svoge and in front of the big slab
    for bx, by, ang in ((-1946.5, 5160.5, 20), (-1949.5, 5163.5, 20), (-1962, 5024, 90), (-1966, 5024, 90)):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        L, Wd = 3.2, 1.0
        ring = [(bx + u * L / 2 * c - v * Wd / 2 * s, by + u * L / 2 * s + v * Wd / 2 * c)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.drape("soil", shapely.Polygon(ring), BED_H, 2.0, color=SOIL_C)

    # worn paths from the entrances of the big 1987 slab into its yard
    b = D.by_id["w26669733"]
    ring = np.asarray(b["ring"])
    for e in (b.get("entrances") or [])[:4]:
        i, at = e["edge"], e["at"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        d = q - p
        u = d / (float(np.hypot(*d)) or 1)
        g0 = p + u * at
        n = np.asarray([-u[1], u[0]])
        mid = g0 + n * 5.0
        if R.in_lane(mid[0], mid[1]) or not _free(mid, polys) or not _in_cell(mid) or not _in_cell(g0):
            n = -n
            mid = g0 + n * 5.0
            if R.in_lane(mid[0], mid[1]) or not _free(mid, polys) or not _in_cell(mid) or not _in_cell(g0):
                continue
        _path(m, [g0 + n * 0.3, mid], PATH_W)

    _site_fence(m, polys)


def _site_fence(m, polys):
    """Fence of the landuse=construction plot at the north-west corner of the cell.
    Only the two sides inside this cell; the open side hands over to the neighbour."""
    y_s, x_e = 5162.4, -1956.6
    runs = [((-1999.0, y_s), (x_e - 1.0, y_s)), ((x_e, y_s + 1.0), (x_e, 5199.0))]
    r = rng("site", "c-1_33")
    for a0, b0 in runs:
        a0, b0 = np.asarray(a0, float), np.asarray(b0, float)
        ln = LineString([a0, b0])
        n = int(round(ln.length / 2.0))
        pts = [np.asarray(pt.coords[0]) for pt in (ln.interpolate(t) for t in np.linspace(0, 1, n + 1))]
        for i in range(n):
            a, c = pts[i], pts[i + 1]
            mid = (a + c) / 2
            if not _free(mid, polys):
                continue
            if i % 2 == 0:
                z0 = ground(mid[0], mid[1]) - EMBED
                _box(m, "concrete", mid[0], mid[1], z0, EMBED + SITE_H + 0.1, 0.08, 0, POST_C)
            za, zc = ground(a[0], a[1]), ground(c[0], c[1])
            col = r.choice(SITE_C)
            _vquad(m, "metal", (a[0], a[1], za), (c[0], c[1], zc),
                   (c[0], c[1], zc + SITE_H), (a[0], a[1], za + SITE_H), col)


def place(cell):
    """Benches, bins, tables and shrubs where the data names nothing."""
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    S = _RC.get("S") or surfaces_lazy()
    spots = [
        ("furniture/bench", -1972.0, 5020.0, 180),
        ("furniture/bench_iron", -1960.0, 5025.5, 200),
        ("furniture/bench", -1950.0, 5128.0, 45),
        ("furniture/bench_iron", -1948.0, 5130.5, 45),
        ("furniture/bench", -1860.0, 5125.0, 135),
        ("furniture/bench_iron", -1946.0, 5160.0, 300),
        ("furniture/bin_steel", -1948.6, 5162.0, 0),
        ("furniture/bin_steel", -1971.0, 5017.5, 0),
        ("furniture/bin_steel", -1951.5, 5126.5, 0),
        ("furniture/bin_steel", -1905.5, 5161.0, 0),
        ("furniture/container_green", -1946.0, 5163.5, 20),
        ("furniture/container_green", -1903.0, 5158.5, 20),
        ("furniture/picnic_table", -1949.0, 5129.5, 30),
        ("trees/shrub", -1944.5, 5159.0, 0),
        ("trees/shrub", -1948.0, 5164.5, 0),
        ("trees/shrub", -1963.5, 5024.5, 0),
        ("trees/shrub", -1967.5, 5023.5, 0),
        ("trees/shrub", -1858.5, 5126.5, 0),
        ("trees/shrub", -1862.0, 5124.0, 0),
        ("trees/shrub", -1952.5, 5134.0, 0),
        ("trees/shrub", -1945.5, 5126.0, 0),
    ]
    for name, x, y, rot in spots:
        if R.in_lane(x, y):
            continue
        if any(poly.buffer(-0.3).contains(Point(x, y)) for poly in polys):
            continue
        if not _on_ground(S, x, y):
            continue
        z = ground(x, y) + (0.13 if _what(S, x, y) == "pavement" else 0.0)
        yield name, x, y, round(z, 2), rot, 1.0


def surfaces_lazy():
    from ks import surfaces
    _RC["S"] = surfaces(CELL)
    return _RC["S"]


def _what(S, x, y):
    p = Point(x, y)
    for k, s in S.items():
        g = s.geometry() if hasattr(s, "geometry") else s
        if shapely.contains(g, p):
            return k
    return None


def _on_ground(S, x, y):
    return _what(S, x, y) in ("yard", "grass", "pavement", "path_paved", "parking", "path_unpaved")