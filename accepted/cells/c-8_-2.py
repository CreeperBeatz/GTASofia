"""c-8_-2 Gardova glava West: the Rayska gradina park, its playgrounds and tram stops,
the worn paths people cut through the gardens, clothes lines, fenced flower beds and
sand boxes. Everything is placed from the map data (park area, playground points,
building fronts) so it sits where the ground already is."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# --- heights above the terrain (grass/yard lie at +.06, pavement at +.13)
WORN_DZ = .08          # worn dirt path over grass / yard: 2 cm above, no flicker
FLOWER_DZ = .09
SAND_DZ = .09
SOIL_TINT = "#b09d7e"  # the warm dirt the paths module tints its gravel with
PAV_Z, YARD_Z = .13, .06


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "playground", "parking", "yard", "wood", "grass"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return k
    return None


def z_of(sf, x, y, extra=0.0):
    c = _cls(sf, x, y)
    z = ground(x, y)
    return z + (PAV_Z if c in ("pavement", "path_paved", "cycleway", "steps") else YARD_Z if c else 0.0) + extra


def _blob(cx, cy, rx, ry, r, n=10, wob=.22):
    """Wobbly ellipse: nobody mows a perfect circle."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return Polygon(pts)


def _worn(m, a, b, r, w=.85):
    """A footpath worn into the dirt between two points: jittered polyline, buffered."""
    ln = LineString([a, b])
    n = max(2, int(ln.length / 3))
    pts = []
    for i in range(n + 1):
        q = ln.interpolate(ln.length * i / n)
        j = r.uniform(-.5, .5) if 0 < i < n else 0
        nx, ny = -(b[1] - a[1]), (b[0] - a[0])
        nl = math.hypot(nx, ny) or 1
        pts.append((q.x + nx / nl * j, q.y + ny / nl * j))
    g = LineString(pts).buffer(w / 2 + r.uniform(-.1, .15), cap_style=2, join_style=2)
    if g.area > 1:
        m.drape("soil", g, WORN_DZ, 2, SOIL_TINT)


def _edge_pt(paths, x, y):
    """The closest point on the boundary of a (multi)polygon to (x, y)."""
    pt = Point(x, y)
    if paths.geom_type == "Polygon":
        return paths.exterior.interpolate(paths.exterior.project(pt))
    best = None
    for g in paths.geoms:
        if g.geom_type != "Polygon":
            continue
        q = g.exterior.interpolate(g.exterior.project(pt))
        if best is None or q.distance(pt) < best.distance(pt):
            best = q
    return best


def _front(b):
    """Point just in front of the door side of a building."""
    e = b.main_edge()
    R_ = b.ring
    p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    return (mx + nx * .7, my + ny * .7), (mx, my)


FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a flower clump (copy of ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _flowerbed(m, poly, r, lod):
    """Soil, a low kerb ring and clumps of flowers."""
    if lod:
        m.drape("soil", poly, FLOWER_DZ, 2, "#8a6a52")
        return
    m.drape("soil", poly, FLOWER_DZ, 2)
    ring = list(poly.exterior.coords)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False)
    inner = poly.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(8, min(46, int(inner.area / 1.6)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)):
                break
        else:
            continue
        _clump(m, cx, cy, ground(cx, cy) + FLOWER_DZ, r.uniform(.5, .9), r.uniform(.22, .4), r.choice(FLOWERS))


def _clothes_line(m, x, y, rot, r):
    """Two wooden posts and two sagging wires, one sheet hanging."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    L = 4.6
    z = ground(x, y)
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.box("wood", (px, py, z + 1.1), (.09, .09, 2.2), rot, "#9c8a6e")
    for h, sag in ((2.05, .12), (1.6, .18)):
        pts = [(x - ca * L / 2, y - sa * L / 2, z + h),
               (x - ca * L / 6, y - sa * L / 6, z + h - sag),
               (x + ca * L / 6, y + sa * L / 6, z + h - sag),
               (x + ca * L / 2, y + sa * L / 2, z + h)]
        m.tube("rail", pts, .006, 4, "#6d7073")
    if r.random() < .8:                                   # one sheet of laundry, sun-faded
        u = r.uniform(-.2, .2)
        bx, by = x + ca * u, y + sa * u
        wdt = r.uniform(.7, 1.1)
        m.quad("fabric", (bx - sa * wdt / 2, by + ca * wdt / 2, z + 1.95), (bx + sa * wdt / 2, by - ca * wdt / 2, z + 1.95),
               (bx + sa * wdt / 2, by - ca * wdt / 2, z + 1.0), (bx - sa * wdt / 2, by + ca * wdt / 2, z + 1.0),
               r.choice(["#c8c2b4", "#a8b0b4", "#c4b49a"]))


def _low_fence(m, poly, r):
    """A garden bed fenced with thin posts and two wire strands."""
    ring = list(poly.exterior.coords)
    if len(ring) < 4:
        return
    ln = LineString(ring + [ring[0]])
    n = max(4, int(ln.length / 1.6))
    z = ground(*poly.representative_point().coords[0])
    for i in range(n):
        q = ln.interpolate(ln.length * i / n)
        m.box("wood", (q.x, q.y, z + .45), (.06, .06, .9), 0, "#8d7a5e")
    for h in (.35, .7):
        m.tube("rail", [[q.x, q.y, z + h] for q in (ln.interpolate(ln.length * i / n) for i in range(n + 1))], .008, 4, "#77797a")


def _sandbox(m, cx, cy, r, z):
    """Timber frame box with sand in it."""
    s = 2.0
    corners = ((cx - s / 2, cy - s / 2), (cx + s / 2, cy - s / 2), (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2))
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + .16), (math.dist(p, q) + .08, .08, .32),
              math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#9c8a6e")
    m.polygon("sand", [(cx - s / 2 + .05, cy - s / 2 + .05), (cx + s / 2 - .05, cy - s / 2 + .05),
                       (cx + s / 2 - .05, cy + s / 2 - .05), (cx - s / 2 + .05, cy + s / 2 - .05)], z + .26, color="#cbb489")


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "cells")
    box = cell_box(cell)
    park = [Polygon(a["ring"], a.get("holes") or ()) for a in D.in_cell("areas", cell)
            if a["kind"] == "leisure=park" and not shapely.Polygon(a["ring"]).is_empty]
    paths = shapely.union_all([g for g in (sf.get("path_paved"),) if g is not None and not g.is_empty]) if sf.get("path_paved") is not None else None
    grass = sf.get("grass")

    # ---- the park: worn shortcuts from the paved paths to the playgrounds and benches
    plays = [p for p in D.points.get("playground", []) if p.get("cell") == cell]
    if paths is not None:
        for p in plays:
            q = _edge_pt(paths, p["x"], p["y"])
            _worn(m, (q.x, q.y), (p["x"], p["y"]), r, .9)
        for p in D.points.get("bench", []):
            if p.get("cell") != cell:
                continue
            q = _edge_pt(paths, p["x"], p["y"])
            _worn(m, (q.x, q.y), (p["x"], p["y"]), r, .8)

    # ---- flower beds at the park paths (only where the ground is still grass)
    if grass is not None and paths is not None:
        for cx, cy, rx, ry in ((-3256.5, -1895.5, 3.2, 2.0), (-3246.0, -1910.0, 2.6, 1.7), (-3272.0, -1892.0, 2.8, 1.8), (-3266.0, -1878.0, 2.4, 1.6)):
            g = _blob(cx, cy, rx, ry, r).intersection(grass).difference(paths.buffer(.5))
            if g.is_empty or g.area < 6 or not box.buffer(-2).contains(g.representative_point()):
                continue
            _flowerbed(m, g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area), r, lod)

    # ---- playgrounds: sand under the sets, a sandbox beside the second one
    for p in plays:
        g = _blob(p["x"], p["y"], 3.4, 3.0, r, wob=.15)
        if grass is not None:
            g = g.intersection(grass)
        if g.is_empty or g.area < 8:
            continue
        m.drape("sand", g, SAND_DZ, 2, "#c9b287")
    sandbox = [p for p in plays]
    if sandbox:
        p = sandbox[1] if len(sandbox) > 1 else sandbox[0]
        bx, by = p["x"] + 3.4, p["y"] + 2.2
        if not R.in_lane(bx, by, .3) and _cls(sf, bx, by) in ("yard", "grass"):
            _sandbox(m, bx, by, r, ground(bx, by))

    # ---- worn paths from the pavements to the house doors and garages
    pav = sf.get("pavement")
    if pav is not None and not pav.is_empty:
        for b in D.in_cell("buildings", cell):
            if b["kind"] not in ("house", "detached", "garage", "yes") or b["area"] > 400:
                continue
            if r.random() > .55:
                continue
            (fx, fy), _ = _front(b)
            if shapely.contains(pav, Point(fx, fy)):
                continue
            q = _edge_pt(pav, fx, fy)
            if math.dist((q.x, q.y), (fx, fy)) > 22 or R.in_lane((q.x + fx) / 2, (q.y + fy) / 2, .2):
                continue
            _worn(m, (fx, fy), (q.x, q.y), r, .8)

    # ---- clothes lines and fenced beds in the gardens between the houses
    for cx, cy, rot in ((-3336.0, -1906.0, 20), (-3326.0, -1961.0, -65), (-3352.0, -1946.0, 80)):
        if _cls(sf, cx, cy) not in ("yard", "grass") or R.in_lane(cx, cy, .4):
            continue
        if any(shapely.contains(b.poly(), Point(cx, cy)) for b in D.in_cell("buildings", cell)):
            continue
        _clothes_line(m, cx, cy, rot, r)
    for cx, cy, rx, ry in ((-3344.0, -1934.0, 2.2, 1.5), (-3318.0, -1968.0, 2.0, 1.4)):
        g = _blob(cx, cy, rx, ry, r, wob=.18)
        c = _cls(sf, cx, cy)
        if c not in ("yard", "grass") or R.in_lane(cx, cy, .4):
            continue
        if any(shapely.contains(b.poly(), Point(cx, cy)) for b in D.in_cell("buildings", cell)):
            continue
        _low_fence(m, g, r)
        _flowerbed(m, g.buffer(-.25), r, lod)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "cells2")
    plays = [p for p in D.points.get("playground", []) if p.get("cell") == cell]
    stops = [p for p in D.points.get("tram_stop", []) if p.get("cell") == cell]

    def ok(x, y):
        return not R.in_lane(x, y, .25) and not any(shapely.contains(b.poly().buffer(-.3), Point(x, y)) for b in D.buildings if b["cell"] == cell)

    def z(x, y):
        return z_of(sf, x, y)

    # benches beside the park paths, iron ones at the tram stops
    for x, y, rot in ((-3262.0, -1886.5, 115), (-3251.0, -1903.5, 65), (-3272.5, -1897.0, 150), (-3258.0, -1917.0, 30)):
        if ok(x, y):
            yield "furniture/bench", x, y, z(x, y), rot, r.uniform(.95, 1.05)
    for p in stops:
        x, y = p["x"] + 1.2, p["y"] + 1.0
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z(x, y), r.uniform(0, 360), 1.0
    # picnic tables where people stand around
    for x, y in ((-3276.0, -1884.0), (-3249.0, -1916.5)):
        if ok(x, y):
            yield "furniture/picnic_table", x, y, z(x, y), r.uniform(0, 180), 1.0
    # litter bins near the stops and the park entrance
    for p in stops:
        x, y = p["x"] - 1.6, p["y"] + .6
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # playground sets on the two play points
    if plays:
        p = plays[0]
        for n, dx, dy, rot in (("swing", -1.6, 0.4, 20), ("slide", 1.8, -1.2, 200)):
            if ok(p["x"] + dx, p["y"] + dy):
                yield f"furniture/{n}", p["x"] + dx, p["y"] + dy, z(p["x"] + dx, p["y"] + dy), rot, 1.0
    if len(plays) > 1:
        p = plays[1]
        for n, dx, dy, rot in (("climbing_frame", 0, 0, 0), ("seesaw", 2.6, 1.4, 40), ("spring_rider", -2.4, 1.6, 120)):
            if ok(p["x"] + dx, p["y"] + dy):
                yield f"furniture/{n}", p["x"] + dx, p["y"] + dy, z(p["x"] + dx, p["y"] + dy), rot, 1.0