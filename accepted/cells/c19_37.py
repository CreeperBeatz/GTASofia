"""c19_37 — бул. Рожен east side: worn paths from the shop row to the boulevard and to the market,
a row of market stalls in front of the big commercial block, a parking booth with a barrier arm
at the north-east parking, a transformer hut among the warehouses, benches and bike racks."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c19_37"
_CACHE = {}


def _site(cell):
    if cell in _CACHE: return _CACHE[cell]
    S = surfaces(cell)
    bx = cell_box(cell)
    def u(keys):
        gs = [S[k] for k in keys if k in S and not S[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)
    keep = u(("yard", "grass", "path_paved", "path_unpaved"))
    solid = u(("yard", "grass", "path_paved", "path_unpaved", "pavement", "parking", "playground"))
    blocked = shapely.union_all(
        [b.poly().buffer(.3) for b in D.buildings if b.cell == cell]
        + [R.line(r).buffer(r["width"] / 2 + .25, cap_style=2) for r in R.drivable() if not r["bridge"] and R.line(r).intersects(bx.buffer(15))]
        + [S[k] for k in ("tram_bed", "playground", "pitch", "water") if k in S and not S[k].is_empty])
    houses = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell])
    for g in (keep, solid, blocked, houses): shapely.prepare(g)
    _CACHE[cell] = (S, bx, keep, solid, blocked, houses)
    return _CACHE[cell]


def _cls(cell, x, y):
    S = _site(cell)[0]
    for k in ("pavement", "path_paved", "yard", "grass", "parking", "playground", "path_unpaved"):
        g = S.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)): return k
    return None


def _ok(cell, x, y, margin=.35):
    bx = _site(cell)[1]
    if not (bx.bounds[0] + 1 < x < bx.bounds[2] - 1 and bx.bounds[1] + 1 < y < bx.bounds[3] - 1): return False
    if R.in_lane(x, y, margin): return False
    if shapely.contains(_site(cell)[5], Point(x, y)): return False
    return _cls(cell, x, y) in ("yard", "grass", "path_paved", "path_unpaved", "pavement", "parking")


def _dz(cell, x, y):
    return {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06,
            "yard": .05, "parking": .0, "playground": .06}.get(_cls(cell, x, y), .05)


def _paths(cell, m, lod, segs, width=3.4, mat="soil", color="#b3a48d"):
    if not segs: return
    bx, keep, blocked = _site(cell)[1], _site(cell)[2], _site(cell)[4]
    g = shapely.union_all([LineString(s).buffer(width / 2, cap_style=2, join_style=2) for s in segs])
    g = g.intersection(keep).difference(blocked).intersection(bx)
    if g.is_empty or g.area < 4: return
    m.drape(mat, g, .09, 4 if lod == 0 else 8, color)


def _aprons(cell, m, lod, kinds):
    bx, keep, blocked = _site(cell)[1], _site(cell)[2], _site(cell)[4]
    parts = []
    for b in D.buildings:
        if b.cell != cell or b["kind"] not in kinds: continue
        ring = b["ring"]
        for i, e in enumerate(b["edges"]):
            if e.get("party", 0) > .5 or (e.get("road_dist") or 99) > 7: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            nx, ny = e["normal"]
            parts.append(LineString([p, (p[0] + nx * 2.4, p[1] + ny * 2.4),
                                     (q[0] + nx * 2.4, q[1] + ny * 2.4), q]).buffer(1.3, cap_style=2, join_style=2))
    if not parts: return
    g = shapely.union_all(parts).intersection(keep).difference(blocked).intersection(bx)
    if g.is_empty or g.area < 4: return
    m.drape("gravel", g, .085, 4 if lod == 0 else 8, "#b2ada2")


def _spot(cell, x0, y0, x1, y1, cls, min_area=8):
    S, blocked = _site(cell)[0], _site(cell)[4]
    g = S.get(cls)
    if g is None or g.is_empty: return None
    g = g.intersection(shapely.box(x0, y0, x1, y1)).difference(blocked)
    if g.is_empty: return None
    ps = [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g]) if p.area > min_area]
    return max(ps, key=lambda p: p.area) if ps else None


def _lp(x, y, rot, u, v):
    r = math.radians(rot); return (x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r))


def _hut(m, x, y, rot=0.0):
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.25), (2.3, 1.6, 2.5), rot=rot, color="#b0aca0")
    m.box("concrete", (x, y, z + 2.58), (2.6, 1.9, .16), rot=rot, color="#9d9a92")
    dx, dy = _lp(x, y, rot, 1.18, 0)
    m.box("metal_dark", (dx, dy, z + 1.0), (.06, 1.1, 2.0), rot=rot, color="#6a675f")
    m.tube("metal_dark", [(x, y, z + 2.66), (x, y, z + 3.5)], .03, sides=4, color="#7c797f")


def _stall(m, x, y, rot):
    """Market stall: four posts, a sloped rusty sheet roof, a table with crates."""
    z = ground(x, y)
    r = rng(x, y, "stall")
    w, d = 3.2, 2.4
    for u, v in ((-w / 2 + .1, -d / 2 + .1), (w / 2 - .1, -d / 2 + .1), (-w / 2 + .1, d / 2 - .1), (w / 2 - .1, d / 2 - .1)):
        px, py = _lp(x, y, rot, u, v)
        pz = ground(px, py)
        m.tube("metal", [(px, py, pz - .05), (px, py, pz + (2.15 if v < 0 else 2.5))], .05, sides=5, color="#8a8578")
    col = r.choice(("#a8794f", "#8f9aa2", "#9a8f6a", "#7e8890"))
    c = [_lp(x, y, rot, u, v) for u, v in ((-w / 2 - .2, -d / 2 - .2), (w / 2 + .2, -d / 2 - .2), (w / 2 + .2, d / 2 + .2), (-w / 2 - .2, d / 2 + .2))]
    zf, zb = z + 2.15, z + 2.5
    q = [(c[0][0], c[0][1], zf), (c[1][0], c[1][1], zf), (c[2][0], c[2][1], zb), (c[3][0], c[3][1], zb)]
    m.quad("roof_metal", q[0], q[1], q[2], q[3], color=col)
    m.quad("roof_metal", q[3], q[2], q[1], q[0], color=col)
    tx, ty = _lp(x, y, rot, 0, -d / 4)
    m.box("wood", (tx, ty, z + .82), (w - .6, .75, .1), rot=rot, color="#86643f")
    m.box("wood", (tx, ty, z + .45), (w - .8, .08, .75), rot=rot, color="#6b4a33")
    for k in range(3):
        cx, cy = _lp(x, y, rot, r.uniform(-w / 2 + .6, w / 2 - .6), -d / 4 + r.uniform(-.2, .2))
        m.box("wood", (cx, cy, z + 1.02), (.45, .45, .3), rot=rot + r.uniform(-20, 20), color=r.choice(("#86643f", "#6b4a33", "#9a7a52")))


def _booth(m, x, y, rot):
    """Parking booth with a barrier arm towards +x."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.3), (2.0, 2.0, 2.6), rot=rot, color="#b8b4a8")
    m.box("concrete", (x, y, z + 2.68), (2.35, 2.35, .16), rot=rot, color="#9d9a92")
    wx, wy = _lp(x, y, rot, 1.02, 0)
    m.box("glass", (wx, wy, z + 1.7), (.06, 1.2, .9), rot=rot, color="#5f6f7c")
    bx, by = _lp(x, y, rot, 1.2, .7)
    m.box("metal", (bx, by, z + .5), (.4, .4, 1.0), rot=rot, color="#8a8578")
    ex, ey = _lp(x, y, rot, 5.2, .7)
    ze = ground(ex, ey)
    m.tube("marking", [(bx, by, z + .95), (ex, ey, ze + 1.0)], .05, sides=6, color="#c8c2b4")
    m.box("metal_dark", (ex, ey, ze + 1.0), (.25, .25, .3), rot=rot, color="#6f6c66")


def _corridor_segs(cell, maxd=70):
    bs = [b for b in D.buildings if b.cell == cell and b["kind"] in ("house", "yes")]
    segs = []
    for i, a in enumerate(bs):
        ca = shapely.Polygon(a["ring"]).centroid
        for b in bs[i + 1:]:
            cb = shapely.Polygon(b["ring"]).centroid
            if 15 < ca.distance(cb) < maxd: segs.append(((ca.x, ca.y), (cb.x, cb.y)))
    return segs


MANUAL = [((2041, 5813), (2068, 5815)), ((2046, 5820), (2044, 5840)), ((2043, 5851), (2044, 5840)),
          ((2060, 5862), (2110, 5862)), ((2093, 5938), (2108, 5957)), ((2050, 5900), (2050, 5870))]


def build(cell, m, lod):
    _paths(cell, m, lod, MANUAL + _corridor_segs(cell))
    _aprons(cell, m, lod, ("retail", "commercial", "restaurant", "warehouse", "industrial", "yes", "house", "office"))
    if lod: return                                     # near only: the small structures
    r = rng(cell, "stalls")
    for x in (2062, 2072, 2082, 2092):                 # market stalls south of the commercial block
        if _ok(cell, x, 5860.5, .8): _stall(m, x, 5860.5, 180 + r.uniform(-6, 6))
    for x in (2062, 2072, 2082):
        if _ok(cell, x, 5852.0, .8): _stall(m, x, 5852.0, 180 + r.uniform(-6, 6))
    if _ok(cell, 2112.5, 5962.0, .8): _booth(m, 2112.5, 5962.0, 0)
    g = _spot(cell, 2092, 5826, 2106, 5844, "yard") or _spot(cell, 2092, 5826, 2106, 5844, "industrial")
    if g is not None:
        x, y = g.centroid.x, g.centroid.y
        if _ok(cell, x, y, .8): _hut(m, x, y, -80)


def place(cell):
    n = 0
    for p in D.points.get("tree", []):                 # benches under the trees
        if p.get("cell") != cell or n >= 7: continue
        rr = rng(p["x"], p["y"], "bench")
        if rr.random() > .12: continue
        x, y = p["x"], p["y"]
        a, d = rr.uniform(0, 2 * math.pi), rr.uniform(1.8, 2.8)
        x2, y2 = x + d * math.cos(a), y + d * math.sin(a)
        if not _ok(cell, x2, y2): continue
        n += 1
        yield ("furniture/bench" if rr.random() < .55 else "furniture/bench_iron"), x2, y2, \
            ground(x2, y2) + _dz(cell, x2, y2), math.degrees(math.atan2(y - y2, x - x2)), .95 + .1 * rr.random()
    for bid in ("w166927157", "w438211137", "w438211135"):   # bike racks at the market and the office
        b = D.by_id.get(bid)
        if b is None or b.cell != cell: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 2.6
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 2.6
        if _ok(cell, mx, my, .5): yield "furniture/bike_rack", mx, my, ground(mx, my) + _dz(cell, mx, my), math.degrees(math.atan2(-e["normal"][1], -e["normal"][0])), 1.0
    r = rng(cell, "bins")
    for b in D.buildings:                              # bins by the shop fronts
        if b.cell != cell or b["kind"] not in ("retail", "commercial", "restaurant", "yes") or r.random() > .5: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 1.8
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 1.8
        if _ok(cell, mx, my, .5): yield "furniture/bin_steel", mx, my, ground(mx, my) + _dz(cell, mx, my), r.uniform(0, 360), 1.0