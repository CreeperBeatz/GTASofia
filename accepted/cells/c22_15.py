"""c22_15 Centre/Triaditsa details.

Worn dirt paths across the real courtyards, cafe terraces on the pavements of
Гладстон / Парчевич /Angelanchev, iron benches along the boulevard, bike racks
and a drinking fountain at the school gate, a few extra chestnuts in the yards.
Everything stands on ground(x, y); nothing is invented: cafes are the ones the
map data names, trees avoid the ones already mapped.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, roads

CELL = "c22_15"

# ---- worn courtyard paths ----
YARD_MIN = 160.0            # m2, yards smaller than this stay clean
PATH_W = (1.3, 1.9)         # m, width across the dirt
PATH_DZ = 0.09              # 3 cm above the yard surface (0.06) - no flicker
# ---- cafe terraces ----
CAFE_KINDS = ("amenity=cafe", "amenity=restaurant", "amenity=bar", "amenity=fast_food", "shop=pastry")
CAFE_MAX = 16               # table sets per cell
TABLE_R, TABLE_H = 0.38, 0.74
TOP_COLS = ["#cfc8b8", "#b9c4ae", "#c9ccc6", "#d6cfc0", "#c4bfae"]
SEAT_COLS = ["#b9c4ae", "#c9ccc6", "#cfc8b8", "#aeb8ac"]
METAL = "#4a4d50"
# ---- benches, racks, extra trees ----
BENCH_STEP = 38.0           # m along a street, before jitter
BENCH_ROADS = ("Уилям Гладстон", "Петър Парчевич", "Ангел Кънчев")
YARD_TREE_MIN = 600.0       # m2, yards that get an extra tree
TREE_KEEP = 9.0             # m from an already mapped tree
NOMINAL = {"chestnut": 15.4, "lime": 16.2, "maple": 12.7}


def _near(cell, pad=30.0):
    bx = D.cells[cell]["bounds"]
    return shapely.box(*bx).buffer(pad)


def _lane_and_houses(cell):
    """The same lane / building areas the checker uses."""
    near = _near(cell)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _pole_pts(cell):
    out = []
    for kind in ("tree", "light_pole", "street_lamp", "bench"):
        out += [(p["x"], p["y"]) for p in D.points.get(kind, []) if p.get("cell") == cell]
    return out


def _yard_paths(cell, m, lod):
    """Worn dirt from the street side into each big yard, and across to the far corner."""
    S = surfaces(cell)
    g = S.get("yard")
    if g is None or g.is_empty:
        return
    step = 2.0 if lod == 0 else 8.0
    car = S.get("carriageway")
    for part in shapely.get_parts(g):
        if part.area < YARD_MIN:
            continue
        c = part.representative_point()               # inside the yard even when it is a ring
        r = rng(round(c.x), round(c.y), "yardpath")
        ring = list(part.exterior.coords)
        # the stretch of yard border that faces the street
        if car is not None and not car.is_empty:
            d = [car.distance(Point(p)) for p in ring]
            i0 = min(range(len(d)), key=d.__getitem__)
            front = Point(ring[i0])
        else:
            front = shapely.nearest_points(part, Point(c.x, c.y - 1))[0]
        w0, w1 = PATH_W
        legs = [LineString([front, (c.x, c.y)])]
        far = max(ring, key=lambda p: math.dist(p, (front.x, front.y)))
        mid = ((c.x + far[0]) / 2, (c.y + far[1]) / 2)
        if r.random() < 0.7:
            legs.append(LineString([(c.x, c.y), mid]))
        for k, ln in enumerate(legs):
            w = r.uniform(w0, w1) if k == 0 else r.uniform(w0, w0 + .3)
            sh = ln.buffer(w / 2, cap_style=2).intersection(part)
            if sh.is_empty or sh.area < 6:
                continue
            m.drape("soil", sh, dz=PATH_DZ, step=step)


def _table_set(m, x, y, z, rot, r):
    """One round table with chairs; low poly, muted plastic and dark metal."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    top = r.choice(TOP_COLS)
    n = 8
    ring = [(x + TABLE_R * math.cos(rot_r), y + TABLE_R * math.sin(rot_r))
            for rot_r in [rot + 2 * math.pi * i / n for i in range(n)]]
    m.polygon("plastic", ring, z + TABLE_H, color=top)
    m.polygon("plastic", ring, z + TABLE_H - .035, color=top, up=False)
    m.tube("metal_dark", [(x, y, z + .02), (x, y, z + TABLE_H - .03)], .035, sides=6, color=METAL)
    m.polygon("metal_dark", [(x + .22 * math.cos(2 * math.pi * i / 6), y + .22 * math.sin(2 * math.pi * i / 6)) for i in range(6)], z + .015, color=METAL)
    nch = r.choice((2, 3, 3, 4))
    seat = r.choice(SEAT_COLS)
    for i in range(nch):
        a = rot + 2 * math.pi * (i + .5) / nch + r.uniform(-.2, .2)
        cx, cy = x + .78 * math.cos(a), y + .78 * math.sin(a)
        cr = math.degrees(a) + 90                       # chair faces the table
        m.box("plastic", (cx, cy, z + .44), (.36, .36, .04), rot=cr, color=seat, bottom=False)
        m.box("plastic", (cx + .17 * math.cos(a), cy + .17 * math.sin(a), z + .62), (.36, .04, .36), rot=cr, color=seat)
        m.tube("metal_dark", [(cx, cy, z + .02), (cx, cy, z + .42)], .025, sides=5, color=METAL)


def _cafe_sites(cell, lane, hs, poles, pav):
    """[(x, y, rot_deg, key)] of table sets that fit the pavement in front of a named cafe."""
    sites, seen = [], []
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        ring = b["ring"]
        for p in b.get("pois", []):
            if len(sites) >= CAFE_MAX:
                return sites
            if not str(p["kind"]).startswith(CAFE_KINDS):
                continue
            lv = p.get("level")
            try:
                if lv not in (None, "") and float(lv) != 0:
                    continue
            except (TypeError, ValueError):
                pass
            e = b["edges"][p["edge"]]
            if e.get("party", 0) > .5:
                continue
            i = p["edge"]
            a, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(a, q)
            if L < 3 or not (1.0 < p["at"] < L - 1.0):
                continue
            dx, dy = (q[0] - a[0]) / L, (q[1] - a[1]) / L
            nx, ny = e["normal"]
            # march out from the wall until the whole table set fits a pavement pocket
            for step in range(5, 31):
                off = step * .3
                x, y = a[0] + dx * p["at"] + nx * off, a[1] + dy * p["at"] + ny * off
                pt = Point(x, y)
                if not pav.contains(pt) or lane.contains(pt) or hs.contains(pt):
                    continue
                if any(math.dist((x, y), s) < 1.6 for s in seen):
                    continue
                bad = False
                for k in range(8):                          # the whole set must stay clear
                    aa = 2 * math.pi * k / 8
                    sx, sy = x + 1.0 * math.cos(aa), y + 1.0 * math.sin(aa)
                    if lane.contains(Point(sx, sy)) or hs.contains(Point(sx, sy)) or roads.in_lane(sx, sy, .35):
                        bad = True
                        break
                if bad:
                    continue
                if any(math.dist((x, y), s) < 2.4 for s in poles):
                    continue
                seen.append((x, y))
                sites.append((x, y, math.degrees(math.atan2(ny, nx)) + 90, (b["id"], str(p["kind"]))))
                break
    return sites


def build(cell, m, lod):
    if cell != CELL:
        return
    if lod > 1:
        return
    lane, hs = _lane_and_houses(cell)
    poles = _pole_pts(cell)
    S = surfaces(cell)
    pav = shapely.union_all([S[k] for k in ("pavement", "path_paved") if S.get(k) is not None and not S[k].is_empty])
    _yard_paths(cell, m, lod)
    if lod == 0:
        for x, y, rot, key in _cafe_sites(cell, lane, hs, poles, pav):
            r = rng(*key, "cafe")
            _table_set(m, x, y, ground(x, y) + .13, rot + r.uniform(-8, 8), r)


# ===============================================================================
#  props
# ===============================================================================

def _bench_ok(x, y, lane, hs, poles, pav, taken, min_gap=10.0, pav_req=True):
    pt = Point(x, y)
    if lane.contains(pt) or hs.contains(pt) or roads.in_lane(x, y, .5):
        return False
    if pav_req and not pav.contains(pt):
        return False
    if any(math.dist((x, y), s) < 4.5 for s in poles):
        return False
    return all(math.dist((x, y), s) > min_gap for s in taken)


def place(cell):
    if cell != CELL:
        return
    lane, hs = _lane_and_houses(cell)
    poles = _pole_pts(cell)
    S = surfaces(cell)
    pav = shapely.union_all([S[k] for k in ("pavement", "path_paved") if S.get(k) is not None and not S[k].is_empty])
    taken = []
    poles += [(x, y) for x, y, _, _ in _cafe_sites(cell, lane, hs, poles, pav)]   # benches keep off the terraces

    # ---- iron benches along the three named streets ----
    for name in BENCH_ROADS:
        segs = [r for r in roads.drivable() if (r.get("tags") or {}).get("name") == name and roads.line(r).intersects(_near(cell, 5))]
        if not segs:
            continue
        for r in segs:
            ln = roads.line(r)
            L = ln.length
            for s in range(14, int(L) - 8, int(BENCH_STEP)):
                rr = rng(r["id"], s, "bench")
                p = ln.interpolate(s + rr.uniform(-5, 5))
                q = ln.interpolate(min(L, s + rr.uniform(-5, 5)) + .1)
                dx, dy = q.x - p.x, q.y - p.y
                n = math.hypot(dx, dy) or 1
                nx, ny = -dy / n, dx / n
                for side in (1, -1):
                    off = r["width"] / 2 + 1.35
                    x, y = p.x + nx * off * side, p.y + ny * off * side
                    if not _bench_ok(x, y, lane, hs, poles, pav, taken):
                        continue
                    taken.append((x, y))
                    rot = math.degrees(math.atan2(p.y - y, p.x - x))       # faces the road
                    nm = "furniture/bench_iron" if rr.random() < .7 else "furniture/bench"
                    yield nm, x, y, ground(x, y) + .13, rot + rr.uniform(-5, 5), .95 + .1 * rr.random()

    # ---- bike racks and a drinking fountain at the school gate ----
    sch = D.by_id.get("w166218045")
    if sch is not None:
        e = sch.main_edge()
        ring = sch["ring"]
        i = e["i"]
        a, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(a, q)
        dx, dy = (q[0] - a[0]) / L, (q[1] - a[1]) / L
        nx, ny = e["normal"]
        mx, my = (a[0] + q[0]) / 2, (a[1] + q[1]) / 2
        rr = rng("w166218045", "gate")
        rot = math.degrees(math.atan2(dy, dx))
        clear = lambda x, y: not any(b.poly().buffer(-1.2).contains(Point(x, y)) for b in D.buildings if b.poly().intersects(Point(x, y).buffer(2)))
        for along, out in ((-3.0, 2.2), (-1.9, 2.2), (3.4, 2.4)):
            x, y = mx + dx * along + nx * out, my + dy * along + ny * out
            if not _bench_ok(x, y, lane, hs, poles, pav, taken, min_gap=2.0, pav_req=False) or not clear(x, y):
                continue
            taken.append((x, y))
            yield "furniture/bike_rack", x, y, ground(x, y) + .07, rot, 1.0
        x, y = mx + dx * 6.0 + nx * 2.6, my + dy * 6.0 + ny * 2.6
        if _bench_ok(x, y, lane, hs, poles, pav, taken, min_gap=2.0, pav_req=False) and clear(x, y):
            taken.append((x, y))
            yield "furniture/drinking_fountain", x, y, ground(x, y) + .07, rot + 90, 1.0

    # ---- a few extra trees in the big yards, away from the mapped ones ----
    g = S.get("yard")
    if g is None or g.is_empty:
        return
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    for part in sorted(shapely.get_parts(g), key=lambda p: -p.area)[:5]:
        if part.area < YARD_TREE_MIN:
            continue
        rr = rng(round(part.centroid.x), round(part.centroid.y), "yardtree")
        c = part.representative_point()
        ring = list(part.exterior.coords)
        placed = 0
        for _ in range(14):
            if placed >= 2:
                break
            v = ring[rr.randrange(len(ring))]
            t = rr.uniform(.35, .75)
            x, y = v[0] + (c.x - v[0]) * t, v[1] + (c.y - v[1]) * t
            pt = Point(x, y)
            if not part.contains(pt) or lane.contains(pt) or roads.in_lane(x, y, .6):
                continue
            if any(b.poly().buffer(-1.5).contains(pt) for b in D.buildings if b.poly().intersects(pt.buffer(2))):
                continue
            if any(math.dist((x, y), s) < TREE_KEEP for s in trees) or any(math.dist((x, y), s) < 6 for s in taken):
                continue
            taken.append((x, y))
            trees.append((x, y))
            placed += 1
            sp = rr.choice(("chestnut", "chestnut", "lime", "maple"))
            h = rr.uniform(11, 15)
            yield "trees/" + sp, x, y, ground(x, y), rr.uniform(0, 360), h / NOMINAL[sp]