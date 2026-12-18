"""c25_18 - Tzar Osvoboditel / Rakovski / Oborishte, central Sofia.

The west half is Царска градина park with its paved path web, the National Academy of
Sciences museum (with two light-wells), the Grand Hotel corner and the small church of
St. Nikolai; the east edge is Дом на Москва with its restaurant terrace. This file adds
what the map data does not: cafe terraces, park benches under the old trees, flowerbeds,
bins, and the paved museum light-wells. Geometry stays inside the cell box; nothing
stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, roads, kit, cell_box, Mesh

BOX = cell_box("c25_18").bounds    # (3200, 2000, 3400, 2200)

# ---- muted palette ---------------------------------------------------------------
TABLE_TOP = "#8f897c"
TABLE_METAL = "#8d9296"
CHAIR = ["#5d666e", "#6e675c", "#59614f", "#6e463a"]
PARASOL = ["#6e4234", "#525a38", "#5f584e", "#42505a"]
PLANTER = "#8f8878"
SOIL = "#5d4f3e"
LEAF = "#5f7a45"
FLOWER = ["#9a5a44", "#a89050", "#7a5a6e", "#a9a294"]


def _cls(sf, x, y):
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
    ring, ed = b["ring"], b["edges"][e]
    p, q = ring[e], ring[(e + 1) % len(ring)]
    L = math.dist(p, q)
    t = min(max(at, 0.0), L) / L
    x = p[0] + (q[0] - p[0]) * t
    y = p[1] + (q[1] - p[1]) * t
    nx, ny = ed["normal"]
    return x, y, nx, ny, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), L


def _chair(m, x, y, z, rot, col):
    r = math.radians(rot)
    c, s = math.cos(r), math.sin(r)
    def pt(u, v):
        return (x + u * c - v * s, y + u * s + v * c, z + v)
    a, b2 = 0.19, 0.17
    m.box("plastic", pt(0, 0.44), (2 * a, 2 * b2, 0.045), rot, color=col, bottom=False)
    m.box("plastic", pt(-a + 0.03, 0.66), (0.05, 2 * b2, 0.40), rot, color=col, bottom=False)
    for sgn in (-1, 1):
        m.box("plastic", pt(0, 0.22 + sgn * (b2 - 0.03)), (2 * a - 0.06, 0.05, 0.42), rot, color=col, bottom=False)


def _table_set(m, x, y, z, rot, r, parasol=False):
    nch = 4 if r.random() < 0.6 else 3
    a0 = r.uniform(0, 360)
    for i in range(nch):
        ang = math.radians(a0 + i * 360.0 / nch)
        _chair(m, x + 0.62 * math.cos(ang), y + 0.62 * math.sin(ang), z,
               math.degrees(ang) + 180, r.choice(CHAIR))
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
            m.tri("fabric", [ring[(i + 1) % 8], ring[i], (ring[i][0], ring[i][1], z + 2.06)], color=pc)


def _terrace(m, sf, b, e, at, off, r, n_par=1):
    x, y, nx, ny, ang, L = _edge(b, e, at)
    X, Y = x + nx * off, y + ny * off
    if not _ok_pt(sf, X, Y, 1.6):
        return
    z = float(ground(X, Y)) + 0.13
    n = max(1, int((L - at) / 3.4)) if at + 3.4 < L else 1
    n = min(n, 2)
    for i in range(n):
        tx = x + nx * off + (i * 3.2) * math.cos(math.radians(ang))
        ty = y + ny * off + (i * 3.2) * math.sin(math.radians(ang))
        if not _ok_pt(sf, tx, ty, 1.6):
            break
        _table_set(m, tx, ty, z, r.uniform(0, 360), r, parasol=(i < n_par and r.random() < 0.8))


def _flowerbed(m, sf, cx, cy, rx, ry, r):
    """oval bed: soil drape + low hedge rim + a few flower dots"""
    if not _in_box(cx, cy, 2.0) or roads.in_lane(cx, cy, max(rx, ry) + 0.4):
        return
    if _cls(sf, cx, cy) in ("carriageway", "building", "cut", "water", "tram_bed"):
        return
    bed = Polygon([(cx + rx * math.cos(t * math.tau / 16), cy + ry * math.sin(t * math.tau / 16)) for t in range(16)])
    z = float(ground(cx, cy))
    m.drape("soil", bed, dz=0.10, step=2.0, color="#ded8cc")
    rim = [(cx + rx * math.cos(t * math.tau / 17), cy + ry * math.sin(t * math.tau / 17)) for t in range(17)]
    kit.hedge(m, rim, [z] * len(rim), 0.32, 0, r, half=0.16)
    for _ in range(int(rx * ry * 0.8)):
        a, b = r.uniform(0, math.tau), math.sqrt(r.random())
        fx, fy = cx + rx * 0.75 * b * math.cos(a), cy + ry * 0.75 * b * math.sin(a)
        m.box("leaf", (fx, fy, z + 0.16), (0.16, 0.16, 0.18), r.uniform(0, 90), color=r.choice(FLOWER), bottom=False)


def build(cell, m, lod):
    if lod > 0:
        return                                    # lod1: street detail is invisible from afar
    sf = surfaces(cell)
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}
    r = rng("c25_18", "cell")

    # ---- restaurant terraces -----------------------------------------------------
    for i, (bid, e, at, off) in enumerate([("w166213550", 0, 7.45, 2.3),    # Egur Egur, Дом на Москва
                                           ("w96958223", 1, 11.0, 2.6)]):    # restaurant on Moskovska
        b = bs.get(bid)
        if b is not None:
            _terrace(m, sf, b, e, at, off, rng(bid, "terrace%d" % i))

    # ---- museum light-wells: paved courtyards with a seat wall ----------------------
    mus = bs.get("r2109132")
    if mus is not None:
        for h in mus["holes"]:
            poly = Polygon(h)
            cx, cy = poly.centroid.x, poly.centroid.y
            if not _in_box(cx, cy, 1.0):
                continue
            m.drape("paving", poly, dz=0.12, step=2.0, color="#e6e4e0")
            bx, by = poly.bounds[2] - 1.4, cy                    # low seat wall by the east side
            z = float(ground(bx, by)) + 0.05
            m.box("concrete", (bx, by, z + 0.21), (1.8, 0.45, 0.42), 90, color=PLANTER)

    # ---- Царска градина: flowerbeds along the main paths ---------------------------
    beds = [(3300, 2030, 4.5, 1.6), (3312, 2044, 3.5, 1.4),      # museum entrance side
            (3288, 2098, 4.0, 1.5), (3268, 2088, 3.2, 1.3),      # park centre
            (3246, 2070, 3.0, 1.2), (3230, 2100, 3.4, 1.3)]      # west lawn
    for cx, cy, rx, ry in beds:
        _flowerbed(m, sf, cx, cy, rx, ry, rng(cx, cy, "bed"))

    # ---- worn dirt shortcuts across the lawns (people do this anyway) ---------------
    for x0, y0, x1, y1 in [(3252, 2062, 3284, 2086), (3300, 2040, 3322, 2062)]:
        line = LineString([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 1.5), (x1, y1)])
        if all(_in_box(*p, 1.0) for p in line.coords) and not roads.in_lane((x0 + x1) / 2, (y0 + y1) / 2, 1.2):
            m.drape("soil", line.buffer(0.9, cap_style=2), dz=0.10, step=2.0, color="#ded8cc")


def place(cell):
    """park benches, bins and a bike rack the map data does not carry"""
    sf = surfaces(cell)
    x0, y0, x1, y1 = BOX
    out = []

    def add(name, x, y, dz, rot):
        if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1):
            return
        if roads.in_lane(x, y, 0.6):
            return
        z = float(ground(x, y)) + dz
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), 1.0))

    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if x0 < p["x"] < x1 and y0 < p["y"] < y1]

    def bench_near_tree(x, y, dz=0.06):
        """bench 1.6 m from a tree, sitter looking away from the trunk"""
        t = min(trees, key=lambda t: math.dist((x, y), t))
        rot = math.degrees(math.atan2(y - t[1], x - t[0]))
        bx, by = t[0] + 1.6 * math.cos(math.radians(rot)), t[1] + 1.6 * math.sin(math.radians(rot))
        if _cls(sf, bx, by) in ("carriageway", "building", "cut", "water", "tram_bed"):
            return
        add("furniture/bench_iron", bx, by, dz, rot)

    # park benches under the old trees along the paths
    for tx, ty in ((3246, 2075), (3278, 2083), (3262, 2100), (3244, 2110),
                   (3259, 2124), (3276, 2064), (3308, 2106), (3234, 2101)):
        bench_near_tree(tx, ty)
    # museum entrance: bench + bin + bike rack on the paved path
    add("furniture/bench_iron", 3300, 2018, 0.13, 90)
    add("furniture/bin_steel", 3317, 2038, 0.13, 0)
    add("furniture/bike_rack", 3302, 2024, 0.13, 0)
    # Pushkin corner: bin near the bust (the bust itself is placed from the map data)
    add("furniture/bin_steel", 3350, 2054, 0.06, 0)
    return out