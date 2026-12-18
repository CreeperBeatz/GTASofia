"""c25_19 - Rakovski / benkovski / Budapest block, north of bul. Dondukov, central Sofia.

Old pre-war mixed-use blocks with shops on the ground floor: the street life is the
cafe terraces on the pavements (Bitter Sweet, Скара Бар, Baron, Костис, La Bicicletta,
Senor Taco...), the worn courtyards behind them with clothes lines, and the hotel
outdoor-seating terrace west of the cell. Geometry stays inside the cell box;
nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, roads, cell_box, Mesh

BOX = cell_box("c25_19").bounds    # (3200, 2200, 3400, 2400)

# ---- muted street-cafe palette --------------------------------------------------
TABLE_TOP = "#8f897c"             # sun-faded plastic / melamine
TABLE_METAL = "#8d9296"
CHAIR = ["#5d666e", "#6e675c", "#59614f", "#6e463a"]   # dusty blue, taupe, sage, faded brick
PARASOL = ["#6e4234", "#525a38", "#5f584e", "#42505a"]
PLANTER = "#8f8878"
SOIL = "#5d4f3e"
LEAF = "#5f7a45"
LINE_MAT = "#b9b4a6"
POLE_M = "#7c8286"


def _cls(sf, x, y):
    """surface class covering the point, else None"""
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _in_box(x, y, pad=0.0):
    x0, y0, x1, y1 = BOX
    return x0 + pad <= x <= x1 - pad and y0 + pad <= y <= y1 - pad


def _ok_pt(sf, x, y, margin):
    """point for street furniture: inside the cell, clear of lanes by `margin`
    metres, and not on a road, tram bed or building"""
    if not _in_box(x, y, 0.8):
        return False
    if roads.in_lane(x, y, margin):
        return False
    return _cls(sf, x, y) not in ("carriageway", "tram_bed", "building", "cut", "water", "parking")


def _edge(b, e, at):
    """point `at` metres along edge e of building b + outward normal + angle (deg)"""
    ring, ed = b["ring"], b["edges"][e]
    p, q = ring[e], ring[(e + 1) % len(ring)]
    L = math.dist(p, q)
    t = min(max(at, 0.0), L) / L
    x = p[0] + (q[0] - p[0]) * t
    y = p[1] + (q[1] - p[1]) * t
    nx, ny = ed["normal"]
    return x, y, nx, ny, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), L


def _chair(m, x, y, z, rot, col):
    """cheap cafe chair: seat + back + two side panels, facing +x after rot"""
    r = math.radians(rot)
    c, s = math.cos(r), math.sin(r)
    def pt(u, v):
        return (x + u * c - v * s, y + u * s + v * c, z + v)
    a, b2 = 0.19, 0.17          # half depth (u), half width (v)
    m.box("plastic", pt(0, 0.44), (2 * a, 2 * b2, 0.045), rot, color=col, bottom=False)   # seat
    m.box("plastic", pt(-a + 0.03, 0.66), (0.05, 2 * b2, 0.40), rot, color=col, bottom=False)  # back
    for sgn in (-1, 1):
        m.box("plastic", pt(0, 0.22 + sgn * (b2 - 0.03)), (2 * a - 0.06, 0.05, 0.42), rot, color=col, bottom=False)


def _table_set(m, x, y, z, rot, r, parasol=False):
    """round table with 3-4 chairs; optional parasol. ~150 tris."""
    col = r.choice(CHAIR)
    nch = 4 if r.random() < 0.6 else 3
    a0 = r.uniform(0, 360)
    for i in range(nch):
        ang = math.radians(a0 + i * 360.0 / nch)
        cx, cy = x + 0.62 * math.cos(ang), y + 0.62 * math.sin(ang)
        _chair(m, cx, cy, z, math.degrees(ang) + 180, r.choice(CHAIR))
    m.prism("metal", [(x + 0.37 * math.cos(t * math.tau / 10), y + 0.37 * math.sin(t * math.tau / 10)) for t in range(10)],
            z + 0.71, z + 0.75, color=TABLE_TOP)
    m.tube("metal", [(x, y, z + 0.02), (x, y, z + 0.71)], 0.035, 6, color=TABLE_METAL)
    m.prism("metal", [(x + 0.22 * math.cos(t * math.tau / 8), y + 0.22 * math.sin(t * math.tau / 8)) for t in range(8)],
            z, z + 0.025, color=TABLE_METAL)
    if parasol:
        pc = r.choice(PARASOL)
        m.tube("metal", [(x, y, z), (x, y, z + 2.35)], 0.028, 6, color=TABLE_METAL)
        top = (x, y, z + 2.42)
        ring = [(x + 1.35 * math.cos(t * math.tau / 8), y + 1.35 * math.sin(t * math.tau / 8), z + 2.12) for t in range(8)]
        for i in range(8):
            m.tri("fabric", [ring[i], ring[(i + 1) % 8], top], color=pc)
            m.tri("fabric", [ring[(i + 1) % 8], ring[i], (ring[i][0], ring[i][1], z + 2.06)], color=pc)  # scalloped skirt


def _planter(m, x, y, z, rot, r):
    m.box("concrete", (x, y, z + 0.26), (0.7, 0.5, 0.52), rot, color=PLANTER)
    m.box("soil", (x, y, z + 0.50), (0.6, 0.4, 0.06), rot, color=SOIL, bottom=False)
    for i in range(3):
        ox, oy = r.uniform(-0.2, 0.2), r.uniform(-0.14, 0.14)
        m.box("leaf", (x + ox, y + oy, z + 0.62), (0.26, 0.26, 0.22), r.uniform(0, 90), color=LEAF, bottom=False)


def _terrace(m, sf, b, e, at, off, r, n_par=2):
    """cafe terrace on the pavement outside a POI edge; every element must stand
    clear of traffic lanes and inside the cell box, else it is dropped"""
    x, y, nx, ny, ang, L = _edge(b, e, at)
    X, Y = x + nx * off, y + ny * off
    if not _ok_pt(sf, X, Y, 1.0):
        return
    z = float(ground(X, Y)) + 0.13
    n = max(1, int((L - at) / 3.4)) if at + 3.4 < L else 1
    n = min(n, 3)
    for i in range(n):
        tx = x + nx * off + (i * 3.2) * math.cos(math.radians(ang))
        ty = y + ny * off + (i * 3.2) * math.sin(math.radians(ang))
        if not _ok_pt(sf, tx, ty, 1.6):
            break
        _table_set(m, tx, ty, z, r.uniform(0, 360), r, parasol=(i < n_par and r.random() < 0.75))
    # a planter closing the terrace towards the street
    px, py = x + nx * (off + 1.1), y + ny * (off + 1.1)
    if _ok_pt(sf, px, py, 0.9):
        _planter(m, px, py, z, ang, r)


def _clothesline(m, x0, y0, x1, y1, z0, r):
    """two poles + a sagging line with a few hung cloths, between courtyard points"""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 4:
        return
    za, zb = float(ground(x0, y0)), float(ground(x1, y1))
    m.tube("metal", [(x0, y0, za), (x0, y0, za + 2.1)], 0.03, 6, color=POLE_M)
    m.tube("metal", [(x1, y1, zb), (x1, y1, zb + 2.1)], 0.03, 6, color=POLE_M)
    m.tube("metal", [(x0, y0, za + 2.02), ((x0 + x1) / 2, (y0 + y1) / 2, min(za, zb) + 1.86), (x1, y1, zb + 2.02)], 0.008, 4, color=LINE_MAT)
    for t in (0.2, 0.45, 0.72):
        cx, cy = x0 + dx * t, y0 + dy * t
        cz = min(za, zb) + 1.90 - 0.16 * math.sin(math.pi * t)
        w = r.uniform(0.5, 0.8)
        col = r.choice(["#b9b4a6", "#7d8a92", "#a0846a", "#6f7d68", "#c2b8a4"])
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        m.quad("fabric", (cx - nx, cy - ny, cz), (cx + nx, cy + ny, cz),
               (cx + nx * 0.8, cy + ny * 0.8, cz - 0.75), (cx - nx * 0.8, cy - ny * 0.8, cz - 0.75), color=col)


def build(cell, m, lod):
    if lod > 0:
        return                                    # lod1: terraces are too small to matter from afar
    sf = surfaces(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- cafe terraces on the pavements (real POI edges) ------------------------
    terr = [("w96958226", 0, 6.6, 2.6), ("w96958226", 0, 23.0, 2.6),      # Скара Бар 2 / Bitter Sweet, Benkovski
            ("w303865237", 0, 6.7, 2.6),                                   # Baron Craft Beer Bar, courtyard
            ("w303864738", 2, 7.1, 2.2),                                   # Костис, toward bul. Dondukov
            ("w96958236", 0, 5.8, 2.2),                                    # La Bicicletta, Dondukov side
            ("w96958235", 0, 14.2, 2.6), ("w96958221", 0, 2.4, 2.6)]       # Senor Taco / Chopstick, east end
    for i, (bid, e, at, off) in enumerate(terr):
        b = bs.get(bid)
        if b is not None:
            _terrace(m, sf, b, e, at, off, rng(bid, "terrace%d" % i))

    # ---- hotel outdoor seating west of the cell (mapped area at 3208,2242) ------
    g = sf.get("path_paved")
    if g is not None:
        r = rng("c25_19", "oseating")
        for q in ([g] if g.geom_type == "Polygon" else g.geoms):
            if q.area < 60 or abs(q.centroid.x - 3208) > 25:
                continue
            x0, y0, x1, y1 = q.bounds
            for tx in (x0 + 3, (x0 + x1) / 2, x1 - 3):
                for ty in (y0 + 3, y1 - 3):
                    X, Y = tx + r.uniform(-0.6, 0.6), ty + r.uniform(-0.6, 0.6)
                    if _ok_pt(sf, X, Y, 1.6):
                        _table_set(m, X, Y, float(ground(X, Y)) + 0.13, r.uniform(0, 360), r, parasol=r.random() < 0.5)

    # ---- worn paths + clothes lines in the big back yards ------------------------
    r = rng("c25_19", "yard")

    def _yard_of(cx, cy):
        gg = sf.get("yard")
        if gg is None:
            return None
        for q in ([gg] if gg.geom_type == "Polygon" else gg.geoms):
            if abs(q.centroid.x - cx) < 12 and abs(q.centroid.y - cy) < 12 and q.area > 400:
                return q
        return None

    def _clear(pts, margin=0.8):
        """every sampled point inside the cell and out of the lanes"""
        for x, y in pts:
            if not _in_box(x, y, 0.8) or roads.in_lane(x, y, margin):
                return False
        return True

    for cx, cy in ((3358, 2237), (3258, 2358), (3338, 2359)):
        g = _yard_of(cx, cy)
        if g is None:
            continue
        x0, y0, x1, y1 = g.bounds
        # a trodden dirt path across the yard, clipped to the yard itself
        line = LineString([(x0 + 2, y0 + (y1 - y0) * r.uniform(0.3, 0.7)),
                           ((x0 + x1) / 2, y0 + (y1 - y0) * r.uniform(0.35, 0.65)),
                           (x1 - 2, y0 + (y1 - y0) * r.uniform(0.3, 0.7))])
        path = line.buffer(1.1, cap_style=2).intersection(g)
        if path.is_empty:
            continue
        xs = list(path.bounds[i] for i in (0, 2))
        if _clear([(xs[0], (y0 + y1) / 2), ((x0 + x1) / 2, (y0 + y1) / 2), (xs[1], (y0 + y1) / 2)], 1.4):
            m.drape("soil", path, dz=0.12, step=2.0, color="#ded8cc")
        # clothes line between two far-apart corners of the yard
        ca = list(g.exterior.coords)
        best = None
        for i in range(0, len(ca) - 1, 2):
            for j in range(i + 3, min(i + 16, len(ca) - 1), 2):
                d = math.dist(ca[i], ca[j])
                if 6 < d < 16 and (best is None or d > best[0]):
                    best = (d, ca[i], ca[j])
        if best:
            p0, p1 = best[1], best[2]
            samples = [(p0[0] + (p1[0] - p0[0]) * t / 8, p0[1] + (p1[1] - p0[1]) * t / 8) for t in range(9)]
            if _clear(samples, 0.8) and _cls(sf, *p0) not in ("carriageway", "building") and _cls(sf, *p1) not in ("carriageway", "building"):
                _clothesline(m, p0[0], p0[1], p1[0], p1[1], 0, r)

    # ---- service yard east: oil-stained asphalt patches (garages area) -----------
    gi = sf.get("industrial")
    if gi is not None:
        r2 = rng("c25_19", "ind")
        for q in ([gi] if gi.geom_type == "Polygon" else gi.geoms):
            if q.area < 300 or not (3260 < q.centroid.x < 3300 and 2225 < q.centroid.y < 2260):
                continue
            for _ in range(4):
                cx, cy = q.centroid.x + r2.uniform(-25, 25), q.centroid.y + r2.uniform(-25, 25)
                rr = r2.uniform(1.2, 3.0)
                blob = Point(cx, cy).buffer(rr, 8).intersection(q)
                if not blob.is_empty and blob.area > 2:
                    m.drape("asphalt_old", blob, dz=0.10, step=2.0, color="#c9c7c2")


def place(cell):
    """benches and racks the map data does not carry"""
    sf = surfaces(cell)
    x0, y0, x1, y1 = BOX
    out = []

    def add(name, x, y, dz=0.13, rot=None):
        if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1):
            return
        if roads.in_lane(x, y, 0.6):
            return
        z = float(ground(x, y)) + dz
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot if rot is not None else 0, 1), 1.0))

    # benches under the plane trees of the Dondukov median, sitters facing the street
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if x0 < p["x"] < x1 and y0 < p["y"] < y1]
    for bx, by in ((3210, 2286), (3242, 2290), (3262, 2294), (3290, 2298),
                   (3326, 2302), (3346, 2306), (3374, 2310)):
        t = min(trees, key=lambda t: math.dist((bx, by), t)) if trees else (bx, by - 2)
        rot = math.degrees(math.atan2(by - t[1], bx - t[0]))   # away from the trunk
        add("furniture/bench_iron", bx, by, 0.13, rot)
    # courtyard benches behind the Rakovski row
    add("furniture/bench_iron", 3352, 2231, 0.05, 30)
    # bike rack at La Bicicletta
    add("furniture/bike_rack", 3281, 2271.5, 0.13, 90)
    # bin by the terrace cluster on Benkovski
    add("furniture/bin_steel", 3323, 2221, 0.13, 0)
    return out