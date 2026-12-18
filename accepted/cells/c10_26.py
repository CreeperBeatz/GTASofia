"""c10_26 (Slivnitsa south side: the market row, Глобус, the garage co-op on Бабина поляна,
towers 298А and 356, the parking): gravel lanes between the garages, worn paths from the
towers and the market back-of-house, bins and racks on the market and bus-stop frontage.

Everything is placed from the real surfaces and never in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit
from ks.roads import in_lane

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "playground": .06, "pitch": .06, "industrial": .06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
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


def _edges(b, want):
    """edges of b passing a predicate; -> [(x0, y0, x1, y1, nx, ny)]"""
    ring, E = b["ring"], {e["i"]: e for e in b.get("edges") or []}
    out = []
    for i, e in E.items():
        if not want(e): continue
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        n = e.get("normal") or (0.0, 0.0)
        out.append((p0[0], p0[1], p1[0], p1[1], n[0], n[1]))
    return out


def _front_pts(sf, b, off=2.6):
    """points in front of street-facing edges on a walkable surface: (x, y, angle_deg)"""
    ring, E = b["ring"], {e["i"]: e for e in b.get("edges") or []}
    out = []
    for i, e in E.items():
        if e.get("party", 0) > .5 or e.get("road") is None: continue
        rd = e.get("road_dist")
        if rd is not None and rd > 16: continue
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        nx, ny = e.get("normal") or (0.0, 0.0)
        n = max(1, int(e["len"] // 8))
        for k in range(n + 1):
            t = k / n
            bx, by = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            # probe outward until the point stands on pavement / yard, not the carriageway
            for d in (off, off + 1.2, off + 2.4, off + 3.6, off + 4.8):
                x, y = bx + nx * d, by + ny * d
                c = _cls(sf, x, y)
                if c in ("pavement", "path_paved", "yard", "grass", "playground", "pitch", "parking"):
                    out.append((x, y, math.degrees(math.atan2(ny, nx))))
                    break
    return out


def _walk(free, x0, y0, nx, ny, max_len=30.0):
    pts = [(x0, y0)]
    for _ in range(int(max_len)):
        x, y = x0 + nx * len(pts), y0 + ny * len(pts)
        if not free.contains(Point(x, y)): break
        pts.append((x, y))
    return pts


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    worn, gravel = [], []
    for b in D.in_cell("buildings", cell):
        kind, bid = b.get("kind"), b["id"]
        r = rng(bid, "paths")
        if kind in ("apartments", "commercial"):
            # worn path from the middle of the longest non-party wall towards the open ground
            es = _edges(b, lambda e: e.get("party", 0) < .3)
            if not es: continue
            x0, y0, x1, y1, nx, ny = max(es, key=lambda t: math.hypot(t[2] - t[0], t[3] - t[1]))
            mx, my = (x0 + x1) / 2 + nx * .9, (y0 + y1) / 2 + ny * .9
            pts = _walk(free, mx, my, nx, ny, 18 + r.random() * 14)
            if len(pts) >= 4: worn.append(LineString(pts).buffer(r.uniform(.75, 1.1), cap_style=2))
        elif bid.startswith("w11195292") and kind == "roof":
            # the garage co-op yard: gravel in front of every door-side wall
            for (x0, y0, x1, y1, nx, ny) in _edges(b, lambda e: e.get("party", 0) < .3):
                L = math.hypot(x1 - x0, y1 - y0)
                if L < 3: continue
                ux, uy = (x1 - x0) / L, (y1 - y0) / L
                p0 = (x0 + ux * .5 + nx * .6, y0 + uy * .5 + ny * .6)
                p1 = (x1 - ux * .5 + nx * .6, y1 - uy * .5 + ny * .6)
                line = LineString([p0, p1])
                if line.intersection(LineString([p0, (p0[0] + nx * 6, p0[1] + ny * 6)])).is_empty: pass
                mid = ((p0[0] + p1[0]) / 2 + nx * 3, (p0[1] + p1[1]) / 2 + ny * 3)
                if free.contains(Point(mid)):
                    gravel.append(line.buffer(r.uniform(1.2, 1.9), cap_style=2))

    g1 = shapely.union_all(worn).intersection(free).intersection(box) if worn else shapely.Polygon()
    if not g1.is_empty and g1.area > 6:
        m.drape("soil", g1, .09, 2.0)
    g2 = shapely.union_all(gravel).intersection(free).intersection(box) if gravel else shapely.Polygon()
    if not g2.is_empty and g2.area > 6:
        m.drape("gravel", g2, .09, 2.0)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and c != "parking" and not in_lane(x, y, .6) \
            and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def add(name, x, y, rot=0, want=None, scale=1.0):
        if ok(x, y, want): out.append((name, x, y, z(x, y), rot, scale))

    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    # the market row frontage on Чавдарица / the service road: bins, racks, a bench
    mkt = by.get("w1563611750")
    if mkt is not None:
        fp = _front_pts(sf, mkt, 3.0)
        seen = []
        for p in fp:
            if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 7 for q in seen): continue
            seen.append(p)
        for k, p in enumerate(seen[:6]):
            if k % 2 == 0: add("furniture/bin_steel", p[0], p[1], p[2], ("pavement", "path_paved", "yard"))
        if seen:
            add("furniture/bike_rack", seen[-1][0], seen[-1][1], 0, ("pavement", "path_paved", "yard"))
            add("furniture/bench", seen[0][0], seen[0][1], seen[0][2], ("pavement", "path_paved", "yard"))
    # Глобус and the kiosk: bins on the pavement
    for bid in ("w315991825", "w1459176737", "w1563611746"):
        b = by.get(bid)
        if b is None: continue
        fp = _front_pts(sf, b, 2.6)
        if fp:
            add("furniture/bin_steel", fp[0][0], fp[0][1], fp[0][2], ("pavement", "path_paved", "yard"))
        if len(fp) > 2:
            add("furniture/bike_rack", fp[len(fp) // 2][0], fp[len(fp) // 2][1], 0, ("pavement", "path_paved"))
    # bins and benches at the parking edge below tower 356 (the strip of grass beside the lot)
    add("furniture/bin_steel", 290.5, 3717.5, 0, ("pavement", "path_paved", "yard"))
    for x, y, rot in [(300, 3725, 160), (305, 3721.5, 200), (297, 3722, 140)]:
        add("furniture/bench", x, y, rot, ("grass", "yard", "pavement", "path_paved"))
    # containers at the garage yard corner
    gars = [b for bid, b in by.items() if bid.startswith("w11195292") and b.get("kind") == "roof"]
    if gars:
        cx = sum(sum(p[0] for p in b["ring"]) / len(b["ring"]) for b in gars) / len(gars)
        cy = sum(sum(p[1] for p in b["ring"]) / len(b["ring"]) for b in gars) / len(gars)
        add("furniture/container_green", cx - 7, cy - 3.5, 35, ("yard", "grass", "industrial"))
        add("furniture/trashbag", cx - 5.6, cy - 4.5, 0, ("yard", "grass", "industrial"))
    # benches at the parking edge below tower 356
    for x, y, rot in [(312, 3735, 200), (322, 3745, 20), (300, 3725, 160)]:
        add("furniture/bench", x, y, rot, ("grass", "yard", "pavement", "path_paved"))
    return out