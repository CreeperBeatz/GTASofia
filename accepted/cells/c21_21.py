"""c21_21 - Centre, Vazrazhdane East: the old town quarters around bul. Stefan Stambolov,
ul. Tsar Simeon, bratya Miladinovi, knyaz Boris I and the pedestrian Цар Самуил.

Dense 1900-1960 fabric: 3-5 floor brick and plaster blocks closing the street walls, narrow
courtyards behind them with worn gravel footpaths cut across the grass, clothes lines strung
between the back walls, bushes along the walls, one small pocket park by the Цар Самуил
pedestrian street, vending machines against the shop walls. Everything here is small stuff
at door height.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import ground, rng, surfaces
from signs import sign_uv

CELL = "c21_21"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "flowerbed": 0.06, "yard": 0.04, "bare": 0.04, "industrial": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _open_ground(sf):
    parts = [sf[k] for k in ("yard", "grass", "bare", "path_unpaved", "path_paved", "pavement") if sf.get(k) is not None]
    return shapely.union_all(parts) if parts else shapely.Point(0, 0)


def _buildings():
    from ks import D
    near = shapely.box(2395, 2595, 2605, 2805)
    polys = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(polys) if polys else shapely.Point(0, 0)


def _corridor(a, b, w):
    return LineString([a, b]).buffer(w / 2, cap_style=2)


def _long_axis(poly):
    """(centre, unit vector along the long side, long side length) of the min-rot rectangle."""
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, bl = (1.0, 0.0), 0.0
    for i in range(len(co) - 1):
        dx, dy = co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1]
        L = math.hypot(dx, dy)
        if L > bl: best, bl = (dx / L, dy / L), L
    c = poly.centroid
    return (c.x, c.y), best, bl


def _clothesline(m, a, b, z0, z1, r, cloth=True):
    """Two poles and a sagging wire between them, a couple of hung sheets. a, b: (x, y)."""
    for (x, y), z in ((a, z0), (b, z1)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.3)], .035, 5, "#4c4a45")
    n = 8
    pts = []
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = (z0 + 2.25) * (1 - t) + (z1 + 2.25) * t - .55 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .012, 4, "#57544e")
    if not cloth: return
    tones = ["#d8d4c8", "#b9c4cc", "#c9b8a4", "#8f9aa5", "#cfc4b0"]
    for i in (2, 4, 6):
        if r.random() < .3: continue
        x, y, z = pts[i]
        w = r.uniform(.7, 1.2); h = r.uniform(.9, 1.4)
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        ux, uy = dx / L * w / 2, dy / L * w / 2
        col = tones[r.randrange(len(tones))]
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z), (x + ux, y + uy, z - h), (x - ux, y - uy, z - h), col)


def build(cell, m, lod):
    from ks import D
    from ks import roads as R
    sf = surfaces(cell)
    open_g = _open_ground(sf)
    blds = _buildings()
    r = rng(cell, "details")

    # ---- worn footpaths straight across the big yards and grass plots
    for k in ("yard", "grass"):
        g = sf.get(k)
        if g is None: continue
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if getattr(q, "geom_type", "") != "Polygon" or q.area < 160: continue
            c, u, bl = _long_axis(q)
            L = min(bl * .75, 46)
            a = (c[0] - u[0] * L / 2, c[1] - u[1] * L / 2); b = (c[0] + u[0] * L / 2, c[1] + u[1] * L / 2)
            path = _corridor(a, b, r.uniform(1.1, 1.6)).intersection(open_g).difference(blds.buffer(.4))
            if getattr(path, "geom_type", "") in ("Polygon", "MultiPolygon") and path.area > 6:
                m.drape("gravel", path, .05, 2.0, "#b7ac97")
            if lod == 0:                                                    # trodden dry spots on the lawn
                for _ in range(r.randrange(1, 4)):
                    px = c[0] + r.uniform(-.3, .3) * bl * u[0]; py = c[1] + r.uniform(-.3, .3) * bl * u[1]
                    px += r.uniform(-6, 6); py += r.uniform(-6, 6)
                    rr = r.uniform(1.2, 3.0)
                    spot = shapely.Point(px, py).buffer(rr).intersection(q).difference(blds.buffer(.5))
                    if getattr(spot, "geom_type", "") in ("Polygon", "MultiPolygon") and spot.area > 2:
                        m.drape("grass_dry", spot, .065, 2.0, "#c9bd92")

    if lod >= 1: return

    # ---- clothes lines in the courtyards, poles clear of walls and lanes
    for cx, cy in ((2456, 2670), (2487, 2762), (2545, 2648), (2415, 2690), (2575, 2745)):
        q = shapely.union_all([sf[k] for k in ("yard", "grass") if sf.get(k) is not None])
        if not q.contains(Point(cx, cy)): continue
        placed = False
        for ang in (r.uniform(0, math.pi), r.uniform(0, math.pi), r.uniform(0, math.pi), r.uniform(0, math.pi)):
            L = r.uniform(8, 14)
            a = (cx - math.cos(ang) * L / 2, cy - math.sin(ang) * L / 2)
            b = (cx + math.cos(ang) * L / 2, cy + math.sin(ang) * L / 2)
            ok = lambda p: (q.buffer(-1.2).contains(Point(p)) and not blds.buffer(.7).covers(Point(p))
                            and not R.in_lane(p[0], p[1], 1.0) and not R.in_lane(p[0], p[1] + 2.2, 1.0))
            if not (ok(a) and ok(b)): continue
            _clothesline(m, a, b, _z(a[0], a[1], sf), _z(b[0], b[1], sf), r)
            placed = True
            break

    # ---- vending machines against the walls where they are mapped
    seen = set()
    for p in D.points.get("vending_machine", ()):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        if any(math.hypot(x - sx, y - sy) < 4 for sx, sy in seen): continue
        seen.add((x, y))
        if _cls(sf, x, y) in _BLOCK: continue
        # a machine mapped on the wall line stands half a step off it
        if blds.covers(Point(x, y)):
            px, py = shapely.ops.nearest_points(blds, Point(x, y))[1].coords[0]
            dx, dy = x - px, y - py; d = math.hypot(dx, dy) or 1
            x, y = px + dx / d * .8, py + dy / d * .8
            if _cls(sf, x, y) in _BLOCK or R.in_lane(x, y, .5): continue
        z = _z(x, y, sf)
        px, py = shapely.ops.nearest_points(blds, Point(x, y))[1].coords[0]
        rot = math.degrees(math.atan2(y - py, x - px))
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        body = ("#8d3f34", "#39566e", "#4c6647", "#6e6a5f")[r.randrange(4)]
        P = lambda u, v, w=0.0: (x + ca * (w + .375) - sa * u, y + sa * (w + .375) + ca * u, z + v)
        m.quad("metal_dark", P(-.5, .05), P(.5, .05), P(.5, 1.95), P(-.5, 1.95), body)            # front
        m.quad("metal_dark", P(.5, .05), P(.5, .05, -.75), P(.5, 1.95, -.75), P(.5, 1.95), body)   # side
        m.quad("metal_dark", P(-.5, .05, -.75), P(.5, .05, -.75), P(.5, 1.95, -.75), P(-.5, 1.95, -.75), body)
        m.quad("metal_dark", P(-.5, 1.95), P(.5, 1.95), P(.5, 1.95, -.75), P(-.5, 1.95, -.75), "#3c3a36")
        uv = sign_uv("amenity=vending_machine")
        m.quad("sign", P(-.42, 1.5), P(.42, 1.5), P(.42, 1.85), P(-.42, 1.85), uv=uv)              # light box
        m.quad("glass_shop", P(-.42, .35), P(.42, .35), P(.42, 1.4), P(-.42, 1.4), "#39424a")      # glass door
    # ---- worn concrete apron under the mapped bench group by the fountain
    bl = [p for p in D.points.get("bench", ()) if p.get("cell") == cell]
    if len(bl) > 1:
        hull = shapely.MultiPoint([(p["x"], p["y"]) for p in bl]).convex_hull
        apron = hull.buffer(1.6).intersection(open_g).difference(blds.buffer(.5))
        if getattr(apron, "geom_type", "") in ("Polygon", "MultiPolygon") and apron.area > 4:
            m.drape("paving_slab", apron, .145, 2.0, "#c0b9a8")


def place(cell):
    from ks import D
    from ks import roads as R
    sf = surfaces(cell)
    blds = _buildings()
    spots = [                                    # benches in the courtyards and the pocket park
        ("furniture/bench_iron", 2452.0, 2663.0, 200),
        ("furniture/bench", 2492.0, 2757.0, 300),
        ("furniture/bench_iron", 2560.0, 2624.0, 250),
        ("furniture/bench", 2565.0, 2609.0, 260),
        ("furniture/bench_iron", 2571.0, 2740.0, 40),
    ]
    for name, x, y, rot in spots:
        if blds.covers(Point(x, y)): continue
        if _cls(sf, x, y) in _BLOCK: continue
        if R.in_lane(x, y, .4):
            q = R.push_out(x, y, .6)
            if q is None: continue
            x, y = q
        yield name, x, y, _z(x, y, sf), rot, 1.0
    for name, x, y in (("furniture/bin_steel", 2547.5, 2618.5), ("furniture/bin_steel", 2484.0, 2766.0),
                       ("furniture/bin_steel", 2455.0, 2668.0)):
        if blds.covers(Point(x, y)) or _cls(sf, x, y) in _BLOCK: continue
        yield name, x, y, _z(x, y, sf), 0.0, 1.0
    r = rng(cell, "bush")
    for cx, cy in ((2455, 2660), (2462, 2680), (2480, 2760), (2495, 2770), (2540, 2645),
                   (2552, 2645), (2570, 2742), (2582, 2750), (2415, 2688), (2420, 2700)):
        for _ in range(r.randrange(1, 4)):
            x = cx + r.uniform(-4, 4); y = cy + r.uniform(-4, 4)
            if blds.covers(Point(x, y)) or _cls(sf, x, y) in _BLOCK: continue
            yield ("trees/shrub" if r.random() < .6 else "trees/shrub_b"), x, y, _z(x, y, sf), r.uniform(0, 360), r.uniform(.8, 1.3)