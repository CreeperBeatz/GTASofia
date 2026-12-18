"""c29_02 (the retail and warehouse strip on buil. Simeonovsko shose by "гара Пионер"):
the service yard keeps its worn dirt routes, the little surface car park gets its
booth with the barrier up, the shop frontage gets bins and a bench by the bus stop.
Placed from the real surfaces only."""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare", "industrial", "parking")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _seg(free, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .5: return None
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _dirt(m, s, w=1.2):
    x0, y0, x1, y1 = s
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(1, round(L / 2.5))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        sx, sy = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        ex, ey = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        seg = _seg(free_ref[0], sx, sy, ex, ey)
        if not seg: continue
        mx, my = (seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2
        m.box("soil", (mx, my, float(ground(mx, my)) + .08), (math.hypot(seg[2] - seg[0], seg[3] - seg[1]) + .3, w, .02), rot=a, color="#a89878")


free_ref = [None]


def _booth(m, x, y, a):
    """a 2 x 2 m concrete booth at the car park entrance, barrier arm up"""
    z = ground(x, y)
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    m.box("concrete", (x, y, z + 1.3), (2.0, 2.0, 2.6), rot=a, color="#b6b1a4")
    m.box("flat", (x, y, z + 2.66), (2.5, 2.5, .12), rot=a, color="#8f8b82")
    m.box("glass", (x + ca * 1.01, y + sa * 1.01, z + 1.55), (.06, 1.2, .8), rot=a, color="#3a4a52")
    m.box("glass", (x - ca * 1.01, y - sa * 1.01, z + 1.55), (.06, 1.2, .8), rot=a, color="#3a4a52")
    bx, by = x - ca * 2.2, y - sa * 2.2                               # barrier post behind the booth, out of the lane
    m.box("metal_dark", (bx, by, z + .5), (.14, .14, 1.0))
    m.tube("metal_dark", [(bx, by, z + .95), (bx - sa * .12, by + ca * .12, z + 3.9)], .05, 6, "#c8c4ba")   # arm up
    m.box("marking", (bx + sa * .02, by - ca * .02, z + 2.6), (.055, .055, 2.4), rot=a, color="#b84a36")   # red stripes on the arm


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    free_ref[0] = free
    pk, car = sf.get("parking"), sf.get("carriageway")

    # ---- booth at the car park entrance: the parking edge point closest to a lane
    if pk is not None and not pk.is_empty and car is not None and not car.is_empty:
        best = None
        for part in _polys(pk):
            for x, y in part.exterior.coords:
                d = car.distance(Point(x, y))
                if best is None or d < best[0]: best = (d, x, y)
        if best and best[0] < 25:
            d, qx, qy = best
            c0 = pk.representative_point()
            nx, ny = c0.x - qx, c0.y - qy
            L = math.hypot(nx, ny) or 1.0
            bx, by = qx + nx / L * 4.0, qy + ny / L * 4.0
            a = math.degrees(math.atan2(qy - by, qx - bx))            # booth window to the lane
            if _cls(sf, bx, by) in ("parking", "industrial", "yard"):
                _booth(m, bx, by, a)

    # ---- worn dirt routes: shop doors across the service yard to the car park and the stops
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("retail", "yes", "apartments"): continue
        e = b.main_edge()
        ring = b["ring"]
        p0, p1 = e["i"], (e["i"] + 1) % len(ring)
        n = e["normal"]
        mx = (ring[p0][0] + ring[p1][0]) / 2 + n[0] * 1.5
        my = (ring[p0][1] + ring[p1][1]) / 2 + n[1] * 1.5
        c = b.poly().representative_point()
        targets = []
        if pk is not None and not pk.is_empty:
            t = pk.representative_point(); targets.append((t.x, t.y))
        for p in D.points.get("bus_stop", ()):
            if p["cell"] == cell: targets.append((p["x"], p["y"]))
        for tx, ty in targets:
            s = _seg(free, mx, my, tx, ty)
            if s: _dirt(m, s)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # bench and bin on the pavement by the mapped bus stop (no shelter there)
    for p in D.points.get("bus_stop", ()):
        if p["cell"] != cell: continue
        for off in (3.0, 4.0, 5.0, 6.0):
            for da in (0, 45, -45, 90, -90, 135, -135, 180):
                x = p["x"] + math.cos(math.radians(da)) * off
                y = p["y"] + math.sin(math.radians(da)) * off
                if ok(x, y, ("pavement", "path_paved")):
                    out.append(("furniture/bench_iron", x, y, z(x, y), math.degrees(math.atan2(p["y"] - y, p["x"] - x)), 1.0))
                    out.append(("furniture/bin_steel", x + 1.2, y + .4, z(x + 1.2, y + .4), 0, 1.0))
                    break
            else:
                continue
            break
    # bins by the shop entrances on the pavement
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "retail": continue
        e = b.main_edge()
        ring = b["ring"]
        p0, p1 = e["i"], (e["i"] + 1) % len(ring)
        n = e["normal"]
        mx = (ring[p0][0] + ring[p1][0]) / 2 + n[0] * 1.6
        my = (ring[p0][1] + ring[p1][1]) / 2 + n[1] * 1.6
        if ok(mx, my, ("pavement", "path_paved")):
            out.append(("furniture/bin_steel", mx, my, z(mx, my), math.degrees(math.atan2(-n[1], -n[0])), 1.0))
    return _out_lane(out)


def _out_lane(out):
    """no prop in a traffic lane: push it out of the carriageway like the furniture module"""
    from ks import roads as R
    res = []
    for n, x, y, zz, rot, k in out:
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            zz += ground(*q) - ground(x, y) + .13; x, y = q
        res.append((n, x, y, zz, rot, k))
    return res