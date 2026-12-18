"""c18_37 — ж.к. Лев Толстой block rows: worn dirt paths between the blocks, gravel aprons at the
entrances and garage doors, clotheslines and small fenced garden plots by the houses,
one transformer hut in a courtyard gap, benches under the trees, bike racks at two entrances."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c18_37"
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
        + [S[k] for k in ("tram_bed", "parking", "playground", "pitch", "water") if k in S and not S[k].is_empty])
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
    return _cls(cell, x, y) in ("yard", "grass", "path_paved", "path_unpaved", "pavement")


def _dz(cell, x, y):
    return {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06,
            "yard": .05, "parking": .0, "playground": .06}.get(_cls(cell, x, y), .05)


def _paths(cell, m, lod, segs, width=3.4, mat="soil", color="#b3a48d"):
    """Worn dirt: corridors clipped to open ground, draped above the yard patches."""
    if not segs: return
    bx, keep, blocked = _site(cell)[1], _site(cell)[2], _site(cell)[4]
    g = shapely.union_all([LineString(s).buffer(width / 2, cap_style=2, join_style=2) for s in segs])
    g = g.intersection(keep).difference(blocked).intersection(bx)
    if g.is_empty or g.area < 4: return
    m.drape(mat, g, .09, 4 if lod == 0 else 8, color)


def _aprons(cell, m, lod, kinds):
    """Gravel strips hugging the road-facing walls: entrances, garage doors, shop fronts."""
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
    """Transformer hut: dusty concrete box, slab roof, dark door on the front."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.25), (2.3, 1.6, 2.5), rot=rot, color="#b0aca0")
    m.box("concrete", (x, y, z + 2.58), (2.6, 1.9, .16), rot=rot, color="#9d9a92")
    dx, dy = _lp(x, y, rot, 1.18, 0)
    m.box("metal_dark", (dx, dy, z + 1.0), (.06, 1.1, 2.0), rot=rot, color="#6a675f")
    m.tube("metal_dark", [(x, y, z + 2.66), (x, y, z + 3.5)], .03, sides=4, color="#7c797f")


def _clothesline(m, x0, y0, x1, y1, cloths=3):
    za, zb = ground(x0, y0), ground(x1, y1)
    for (px, py), pz in (((x0, y0), za), ((x1, y1), zb)):
        m.tube("metal", [(px, py, pz - .05), (px, py, pz + 2.25)], .045, sides=5, color="#8f8c84")
    r = rng(x0, y0, x1, y1)
    for k in range(2):
        h = 2.15 - .3 * k
        pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                za + (zb - za) * t + h - .22 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1.)]
        m.tube("metal_dark", pts, .012, sides=4, color="#7c797f")
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    if L < .5: return
    ux, uy = dx / L, dy / L
    for k in range(cloths):
        t = min(.92, max(.08, .2 + .6 * (k + .5) / cloths + r.uniform(-.06, .06)))
        cx, cy = x0 + dx * t, y0 + dy * t
        cz = za + (zb - za) * t + 2.15 - .22 * math.sin(math.pi * t)
        w, h = r.uniform(.7, 1.1), r.uniform(.8, 1.15)
        col = r.choice(("#c9c2b2", "#b7c3cc", "#c98f7c", "#a8b39a", "#d9cbb0", "#8fa2b0"))
        a = (cx - ux * w / 2, cy - uy * w / 2, cz - .04); b = (cx + ux * w / 2, cy + uy * w / 2, cz - .04)
        m.quad("fabric", a, b, (b[0], b[1], cz - h), (a[0], a[1], cz - h), color=col)


def _fence(m, pts, h=1.5):
    P = list(pts) + [pts[0]]
    for i in range(len(P) - 1):
        (x0, y0), (x1, y1) = P[i], P[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.4))
        for k in range(n + 1):
            t = k / n; px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = ground(px, py)
            m.tube("metal_dark", [(px, py, z - .05), (px, py, z + h)], .035, sides=4, color="#6f6c66")
        for hh in (h - .12, h * .55):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + hh), (x1, y1, ground(x1, y1) + hh)], .025, sides=4, color="#7c797f")


def _plot(m, x0, y0, x1, y1):
    """Small fenced garden plot: fence, fresh soil, three ridges."""
    _fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    m.drape("soil", shapely.box(x0 + .1, y0 + .1, x1 - .1, y1 - .1), .1, 4, "#a08a70")
    r = rng(x0, y0, "plot")
    L = x1 - x0
    for k in range(3):
        v = y0 + (y1 - y0) * (k + .5) / 3
        m.box("soil", ((x0 + x1) / 2, v, ground((x0 + x1) / 2, v) + .16), (L - .8, .55, .18), color="#8a7358")


def _corridor_segs(cell, maxd=85):
    bs = [b for b in D.buildings if b.cell == cell and b["kind"] in ("apartments", "house", "yes")]
    segs = []
    for i, a in enumerate(bs):
        ca = shapely.Polygon(a["ring"]).centroid
        for b in bs[i + 1:]:
            cb = shapely.Polygon(b["ring"]).centroid
            if 18 < ca.distance(cb) < maxd: segs.append(((ca.x, ca.y), (cb.x, cb.y)))
    return segs


def build(cell, m, lod):
    _paths(cell, m, lod, _corridor_segs(cell))
    _aprons(cell, m, lod, ("apartments", "house", "garage", "retail", "commercial", "yes", "transportation"))
    if lod: return                                     # near only: the small structures
    # clotheslines in the yard by the houses and the garage
    for s in ((1843.5, 5897.5, 1851.5, 5896.0), (1848.0, 5893.5, 1854.5, 5892.5), (1837.5, 5897.5, 1843.5, 5899.5)):
        if all(_ok(cell, x, y, .6) for x, y in ((s[0], s[1]), (s[2], s[3]))): _clothesline(m, *s)
    # fenced garden plots east of the garage
    for s in ((1861.5, 5901.0, 1868.5, 5908.0), (1861.5, 5893.0, 1868.5, 5899.5)):
        if all(_ok(cell, x, y, .6) for x, y in ((s[0], s[1]), (s[2], s[1]), (s[2], s[3]), (s[0], s[3]))): _plot(m, *s)
    # transformer hut in the gap between the block rows
    g = _spot(cell, 1880, 5945, 1902, 5968, "yard") or _spot(cell, 1880, 5945, 1902, 5968, "grass")
    if g is not None:
        x, y = g.centroid.x, g.centroid.y
        if _ok(cell, x, y, .8): _hut(m, x, y, 12)


def place(cell):
    n = 0
    for p in D.points.get("tree", []):                 # benches under the courtyard trees
        if p.get("cell") != cell or n >= 12: continue
        rr = rng(p["x"], p["y"], "bench")
        if rr.random() > .09: continue
        x, y = p["x"], p["y"]
        a, d = rr.uniform(0, 2 * math.pi), rr.uniform(1.8, 2.8)
        x2, y2 = x + d * math.cos(a), y + d * math.sin(a)
        if not _ok(cell, x2, y2): continue
        n += 1
        yield ("furniture/bench" if rr.random() < .55 else "furniture/bench_iron"), x2, y2, \
            ground(x2, y2) + _dz(cell, x2, y2), math.degrees(math.atan2(y - y2, x - x2)), .95 + .1 * rr.random()
    for b in D.buildings:                              # bike racks at two block entrances
        if b.cell != cell or b["kind"] not in ("apartments", "retail"): continue
        if b["id"] not in ("w70218702", "w70218700", "w70218698", "w362482624"): continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 2.6
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 2.6
        if _ok(cell, mx, my, .5): yield "furniture/bike_rack", mx, my, ground(mx, my) + _dz(cell, mx, my), math.degrees(math.atan2(-e["normal"][1], -e["normal"][0])), 1.0
    r = rng(cell, "bins")
    for b in D.buildings:                              # a bin or two by the shop fronts
        if b.cell != cell or b["kind"] not in ("retail", "commercial", "yes") or r.random() > .6: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; ring = b["ring"]
        mx = (ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2 + e["normal"][0] * 1.8
        my = (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2 + e["normal"][1] * 1.8
        if _ok(cell, mx, my, .5): yield "furniture/bin_steel", mx, my, ground(mx, my) + _dz(cell, mx, my), r.uniform(0, 360), 1.0