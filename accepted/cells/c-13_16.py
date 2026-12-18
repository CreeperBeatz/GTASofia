"""c-13_16: the warehouse yard on Proizvodstvena street (Suhodol east).
Worn gravel tracks between the sheds, waste containers by the doors, a few vans
parked along the track, benches where the grass stays green, one transformer hut."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, Mesh, Wall, cell_box
from ks import roads as R

CELL = "c-13_16"
CB = cell_box(CELL)


def _geoms(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _free_zones():
    """cell box minus buildings, carriageway+kerb and water: where details may stand."""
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
    E = b.edges or []
    cand = [e for e in E if e.get("road_dist", 99) < 80] or E
    if not cand:
        cx, cy = b.centre
        return Point(cx, cy)
    e = min(cand, key=lambda e: e.get("road_dist", 99))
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
    S = surfaces(cell)
    zone, lanes = _free_zones()

    # ---- worn gravel tracks: from every door towards the nearest street
    if lod == 0:
        roads = _roads_near()
        for b in D.in_cell("buildings", cell):
            if b.area < 60:
                continue
            d = _door_point(b)
            ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
            end = ln.interpolate(ln.project(d))
            track = LineString([d, end]).buffer(1.5, cap_style=2)
            g = track.intersection(zone)
            for part in _geoms(g):
                if part.area > 12:
                    m.drape("gravel", part, .075, 2.5, "#8f887a" if r.random() < .5 else "#9a9284")

        # a few wooden pallets and stray trashbags by the big sheds' doors:
        # the yard should not read as an empty parking lot
        roads0 = _roads_near()
        for b in D.in_cell("buildings", cell):
            if b.area < 250:
                continue
            d = _door_point(b)
            ln, rec = min(((R.line(rr), rr) for _, rr in roads0), key=lambda t: t[0].distance(d))
            u = LineString([d, ln.interpolate(ln.project(d))])
            if u.length < 6:
                continue
            for f in (.2, .45, .75):
                if r.random() < .4:
                    continue
                p = u.interpolate(f, normalized=True)
                q = ln.interpolate(ln.project(p))
                nx, ny = q.x - p.x, q.y - p.y
                L = math.hypot(nx, ny) or 1
                side = r.choice((-2.8, 2.8))
                x, y = p.x + (-ny / L) * side, p.y + (nx / L) * side
                if not zone.contains(Point(x, y)) or not lanes.buffer(-.3).disjoint(Point(x, y)):
                    continue
                a = r.uniform(0, 180)
                z = ground(x, y) + .06
                n_p = r.choice((1, 2, 2, 3))
                for k in range(n_p):
                    m.box("wood", (x, y, z + .06 + k * .14), (1.2, .8, .1), rot=a + r.uniform(-8, 8),
                          color=("#8a6f4d", "#93785a", "#7d6547")[k % 3])
                if r.random() < .5:
                    m.box("plastic", (x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5), z + .25),
                          (.8, .6, .5), rot=r.uniform(0, 360), color="#2e2c2a")
        # kerbside gravel band along the track so doors do not open onto plain grass
        for ln, rec in roads:
            if rec["kind"] != "track":
                continue
            band = ln.buffer(3.8, cap_style=2).intersection(CB).difference(
                shapely.union_all([g for k in ("building", "carriageway", "water") for g in _geoms(surfaces(cell).get(k))]))
            for part in _geoms(band):
                if part.area > 25:
                    m.drape("gravel", part, .07, 3.0, "#97907f")

        # ---- transformer hut: one, in a green corner far from doors and lanes
        spot = None
        for _ in range(220):
            x = r.uniform(CB.bounds[0] + 8, CB.bounds[2] - 8)
            y = r.uniform(CB.bounds[1] + 8, CB.bounds[3] - 8)
            p = Point(x, y)
            if not zone.contains(p):
                continue
            ok = True
            for b in D.in_cell("buildings", cell):
                if b.poly().distance(p) < 7:
                    ok = False
                    break
            if not ok:
                continue
            near_road = min(ln.distance(p) for ln, _ in _roads_near())
            if near_road < 6 or near_road > 45:
                continue
            if not any(g.contains(p) for g in _geoms(S.get("grass")) + _geoms(S.get("wood"))):
                continue
            spot = (x, y)
            break
        if spot:
            x, y = spot
            z = ground(x, y)
            a = r.uniform(0, 180)
            m.box("concrete", (x, y, z), (2.3, 1.7, 2.3), rot=a, color="#a9a79c")
            m.box("concrete_panel", (x, y, z + 2.3), (2.5, 1.9, .12), rot=a, color="#8f9494")
            m.box("metal_dark", (x + .9 * math.cos(math.radians(a + 90)), y + .9 * math.sin(math.radians(a + 90)), z + 1.1), (.5, .06, .8), rot=a, color="#5d6a63")
    # lod 1: nothing (the yard reads from far as flat ground)


def place(cell):
    if cell != CELL:
        return
    r = rng(CELL, "props")
    S = surfaces(cell)
    zone, lanes = _free_zones()
    roads = _roads_near()

    def ok(x, y, gap=1.2):
        p = Point(x, y)
        return zone.contains(p) and not lanes.contains(p)

    # ---- waste containers and a few bins by the doors of the big sheds
    n = 0
    for b in D.in_cell("buildings", cell):
        if b.area < 150 or n >= 7:
            continue
        d = _door_point(b)
        ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
        u = shapely.geometry.LineString([d, ln.interpolate(ln.project(d))])
        for f in (.25, .55):
            p = u.interpolate(f, normalized=True)
            q = ln.interpolate(ln.project(p))
            side = 2.6 if n % 2 else -2.6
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

    # ---- vans and cars parked along the track, nose to the kerb
    for ln, rec in roads:
        if rec["kind"] == "track" or rec.get("tags", {}).get("name"):
            L = ln.length
            for f in (.2, .45, .7, .9):
                p = ln.interpolate(f * L)
                t = ln.interpolate(min(L, f * L + 1), normalized=False)
                ang = math.degrees(math.atan2(t.y - p.y, t.x - p.x))
                for side in (3.4, -3.4):
                    t2 = ln.interpolate(min(L, f * L + .5), normalized=False)
                    tx, ty = t2.x, t2.y
                    dx, dy = tx - p.x, ty - p.y
                    dd = math.hypot(dx, dy) or 1
                    x, y = p.x + (-dy / dd) * side, p.y + (dx / dd) * side
                    if not ok(x, y, .8):
                        continue
                    if r.random() < .45:
                        continue
                    name = r.choice(["vehicles/ducato", "vehicles/minivan", "vehicles/punto", "vehicles/wagon", "vehicles/hatch"])
                    yield name, x, y, ground(x, y), ang + (180 if side > 0 else 0) + r.uniform(-2, 2), 1.0

    # ---- benches where trees keep the grass green, and a bike rack by the shop
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
    placed = 0
    for p in r.sample(trees, min(len(trees), 40)) if trees else []:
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

    for b in D.in_cell("buildings", cell):
        if b.id == "w443475829":                       # the shop pavilion: bike rack + bin at its door
            d = _door_point(b)
            ln, rec = min(((R.line(rr), rr) for _, rr in roads), key=lambda t: t[0].distance(d))
            p = shapely.geometry.LineString([d, ln.interpolate(ln.project(d))]).interpolate(.3, normalized=True)
            if ok(p.x, p.y):
                yield "furniture/bike_rack", p.x, p.y, _z(p.x, p.y, S), r.uniform(0, 180), 1.0
                yield "furniture/bin_steel", p.x + 2, p.y + 1, _z(p.x + 2, p.y + 1, S), r.uniform(0, 360), 1.0
            break
