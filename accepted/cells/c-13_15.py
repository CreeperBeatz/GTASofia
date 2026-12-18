"""c-13_15: shop row on the corner, one long warehouse and a couple of sheds.
Worn tracks from the doors, waste containers by the warehouse, cars parked along
the service roads, bins and a bike rack at the shop, benches under the trees."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, Mesh, Wall, cell_box
from ks import roads as R

CELL = "c-13_15"
CB = cell_box(CELL)


def _geoms(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _free_zones():
    zone = CB.buffer(-1.0)
    S = surfaces(CELL)
    for k in ("building", "carriageway", "water", "tram_bed"):
        for g in _geoms(S.get(k)):
            zone = zone.difference(g.buffer(.4))
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                               for r in R.drivable() if R.line(r).intersects(CB.buffer(40))]
                              or [SBox(1e7, 1e7, 1e7 + 1, 1e7 + 1)])
    return zone, lanes


def _roads_near():
    out = []
    for r in R.drivable():
        ln = R.line(r)
        if ln.intersects(CB.buffer(60)):
            out.append((ln, r))
    return out


def _door_point(b):
    """midpoint of the wall that faces the street (or the longest free wall)."""
    R_ = b.ring
    E = [e for e in (b.edges or []) if e.get("road_dist") is not None]
    cand = [e for e in E if e["road_dist"] < 80] or E
    if not cand:
        cx, cy = b.centre
        return Point(cx, cy)
    e = min(cand, key=lambda e: e["road_dist"])
    p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    return Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def _z(x, y, S):
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13)):
        for g in _geoms(S.get(k)):
            if g.contains(Point(x, y)):
                return ground(x, y) + dz
    return ground(x, y) + .07


def build(cell, m, lod):
    if cell != CELL:
        return
    r = rng(CELL, "yard")
    zone, lanes = _free_zones()

    if lod == 0:
        roads = _roads_near()
        # worn gravel tracks from every door towards the nearest street
        for b in D.in_cell("buildings", cell):
            if b.area < 60:
                continue
            d = _door_point(b)
            ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
            end = ln.interpolate(ln.project(d))
            track = LineString([d, end]).buffer(1.5, cap_style=2)
            g = track.intersection(zone)
            for part in _geoms(g):
                if part.area > 10:
                    m.drape("gravel", part, .075, 2.5, "#8f887a" if r.random() < .5 else "#9a9284")

        # kerbside gravel apron along the warehouse service road, wider than a footpath
        for ln, rec in roads:
            if rec["kind"] != "service":
                continue
            band = ln.buffer(4.6, cap_style=2).intersection(CB).difference(
                shapely.union_all([g for k in ("building", "carriageway", "water") for g in _geoms(surfaces(cell).get(k))]))
            for part in _geoms(band):
                if part.area > 25:
                    m.drape("gravel", part, .07, 3.0, "#97907f")
    # lod 1: nothing


def place(cell):
    if cell != CELL:
        return
    r = rng(CELL, "props")
    S = surfaces(cell)
    zone, lanes = _free_zones()
    roads = _roads_near()

    def ok(x, y):
        p = Point(x, y)
        return zone.contains(p) and not lanes.contains(p)

    # ---- waste containers and bins by the doors of the bigger sheds
    n = 0
    for b in D.in_cell("buildings", cell):
        if b.area < 120 or n >= 6:
            continue
        d = _door_point(b)
        ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
        u = LineString([d, ln.interpolate(ln.project(d))])
        for f in (.3, .65):
            p = u.interpolate(f, normalized=True)
            side = 2.4 if n % 2 else -2.4
            q = ln.interpolate(ln.project(p))
            nx, ny = q.x - p.x, q.y - p.y
            L = math.hypot(nx, ny) or 1
            x, y = p.x + (-ny / L) * side, p.y + (nx / L) * side
            if not ok(x, y):
                continue
            n += 1
            if r.random() < .6:
                yield "furniture/container_green", x, y, _z(x, y, S), r.uniform(0, 360), .95 + .1 * r.random()
                yield "furniture/trashbag", x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2), ground(x, y) + .06, r.uniform(0, 360), .9
            else:
                yield "furniture/bin_steel", x, y, _z(x, y, S), r.uniform(0, 360), 1.0

    # ---- cars parked along the service roads, nose to the kerb
    for ln, rec in roads:
        if rec["kind"] != "service":
            continue
        L = ln.length
        for f in (.15, .4, .65, .88):
            p = ln.interpolate(f * L)
            t = ln.interpolate(min(L, f * L + 1))
            ang = math.degrees(math.atan2(t.y - p.y, t.x - p.x))
            for side in (3.2, -3.2):
                t2 = ln.interpolate(min(L, f * L + .5))
                tx, ty = t2.x, t2.y
                dx, dy = tx - p.x, ty - p.y
                dd = math.hypot(dx, dy) or 1
                x, y = p.x + (-dy / dd) * side, p.y + (dx / dd) * side
                if not ok(x, y):
                    continue
                if r.random() < .55:
                    continue
                name = r.choice(["vehicles/punto", "vehicles/hatch", "vehicles/wagon", "vehicles/ducato", "vehicles/minivan"])
                yield name, x, y, ground(x, y), ang + (180 if side > 0 else 0) + r.uniform(-2, 2), 1.0

    # ---- the shop row: bollards at the kerb, bike rack and bins at the door
    shop = [b for b in D.in_cell("buildings", cell) if b.id == "w443473004"]
    if shop:
        b = shop[0]
        d = _door_point(b)
        ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
        q = ln.interpolate(ln.project(d))
        p = LineString([d, q]).interpolate(.35, normalized=True)
        if ok(p.x, p.y):
            yield "furniture/bike_rack", p.x, p.y, _z(p.x, p.y, S), r.uniform(0, 180), 1.0
        if ok(p.x + 1.8, p.y - 1.0):
            yield "furniture/bin_steel", p.x + 1.8, p.y - 1.0, _z(p.x + 1.8, p.y - 1.0, S), r.uniform(0, 360), 1.0
        # a bollard or two at the kerb in front of the row
        for f in (.3, .5):
            bp = ln.interpolate(ln.project(d) + (f - .4) * 8)
            if ok(bp.x, bp.y):
                yield "furniture/bollard", bp.x, bp.y, _z(bp.x, bp.y, S), 0, 1.0

    # ---- benches under the trees where the grass stays green
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
    placed = 0
    for p in r.sample(trees, min(len(trees), 60)) if trees else []:
        x, y = p["x"], p["y"]
        for dx, dy in ((2.2, 0), (-2.2, 0), (0, 2.2), (0, -2.2)):
            bx2, by2 = x + dx, y + dy
            if not ok(bx2, by2):
                continue
            if not any(g.contains(Point(bx2, by2)) for g in _geoms(S.get("grass")) + _geoms(S.get("wood"))):
                continue
            placed += 1
            yield "furniture/bench_iron", bx2, by2, _z(bx2, by2, S), math.degrees(math.atan2(-dy, -dx)), .95 + .1 * r.random()
            break
        if placed >= 4:
            break