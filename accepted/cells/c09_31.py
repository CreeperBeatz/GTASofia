"""c09_31: the south side of Проф. Янаки Моллов - a row of small 1970s warehouse
sheds, the МВР depot, big modern halls, a retail pavilion row and a couple of old
houses. The file adds the worn dirt tracks the sheds' doors have worn into the plot
for decades, yard life by the houses, and the street furniture the data leaves out
(bins by the shops, a bench under the planes by the office)."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    foot = shapely.union_all([Polygon(b["ring"], b.get("holes") or []) for b in D.in_cell("buildings", cell)])
    free = U(("yard", "grass", "bare", "industrial")).difference(blocked).difference(foot).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in list(_BLOCK) + ["pavement", "path_paved", "path_unpaved"]:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _fence(m, x0, y0, x1, y1, color):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _seg(free, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    def okk(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if okk(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if okk(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- worn dirt tracks: every shed / warehouse door wall straight to the nearest road
    roads = [LineString([(p[0], p[1]) for p in r["pts"]]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    rt = rng(cell, "tracks")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("warehouse", "industrial", "garages", "transportation"): continue
        ring = b["ring"]; E = b.get("edges") or []
        cand = [e for e in E if e.get("road_dist")]
        if not cand or not roads: continue
        e = min(cand, key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2 + e["normal"][0] * .6, (p[1] + q[1]) / 2 + e["normal"][1] * .6)
        best = min(roads, key=lambda L: L.distance(Point(mid)))
        end = best.interpolate(best.project(Point(mid)))
        d = math.dist(mid, (end.x, end.y))
        if d < 3 or d > 60: continue
        g = LineString([mid, (end.x, end.y)]).buffer(rt.uniform(.9, 1.5), cap_style=2).intersection(free)
        if not g.is_empty and g.area > 6:
            m.drape("soil", g, .075, 1.6)

    # ---- yard life by the houses (w166921621 and its neighbours on the street side)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 2 or b["area"] > 300: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 35]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .5:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .35 and L > 9:
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    sf, free = _site(cell)
    out = []

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    def ok(x, y, want=("yard", "grass", "bare", "industrial", "pavement", "path_paved", "path_unpaved")):
        c = _cls(sf, x, y)
        return c is not None and c in want and not R.in_lane(x, y)

    by = D.by_id
    # bins and a bike rack at the retail pavilion row (its long face is on the street side)
    b = by.get("w166921177")
    if b:
        ring = b["ring"]; e = max(b["edges"], key=lambda t: t["len"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        for t in (.25, .55):
            x = p[0] + (q[0] - p[0]) * t + e["normal"][0] * 1.2
            y = p[1] + (q[1] - p[1]) * t + e["normal"][1] * 1.2
            if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), round(math.degrees(math.atan2(e["normal"][1], e["normal"][0]))), 1.0))
        x = p[0] + (q[0] - p[0]) * .8 + e["normal"][0] * 1.2; y = p[1] + (q[1] - p[1]) * .8 + e["normal"][1] * 1.2
        if ok(x, y): out.append(("furniture/bike_rack", x, y, z(x, y), 90, 1.0))
    # bin + bench by the office entrance (street side, pavement)
    b = by.get("w166920109")
    if b:
        ring = b["ring"]; e = min((e for e in b["edges"] if e.get("road_dist")), key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        x = (p[0] + q[0]) / 2 + e["normal"][0] * 2.0; y = (p[1] + q[1]) / 2 + e["normal"][1] * 2.0
        if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
        x2 = x + e["normal"][0] * .8 + (q[1] - p[1]) / e["len"] * 2.2
        y2 = y + e["normal"][1] * .8 - (q[0] - p[0]) / e["len"] * 2.2
        if ok(x2, y2, ("pavement", "path_paved", "grass", "yard")):
            out.append(("furniture/bench", x2, y2, z(x2, y2), round(math.degrees(math.atan2(-e["normal"][1], -e["normal"][0]))), 1.0))
    # trash bags and a stray container by the little sheds (workers' tea breaks)
    for bid, dx, dy in (("w109209414", 0, -5.0), ("w109209417", 3.0, 5.0), ("w109209183", -2.0, -5.0), ("w109209420", 6.0, -4.5)):
        b = by.get(bid)
        if b is None: continue
        cx, cy = b["centre"]
        x, y = cx + dx, cy + dy
        if ok(x, y): out.append(("furniture/trashbag", x, y, z(x, y), 0, 1.0))
    b = by.get("w109209416")
    if b:
        cx, cy = b["centre"]
        x, y = cx + 6.0, cy + 5.2
        if ok(x, y): out.append(("furniture/container", x, y, z(x, y), 15, 1.0))
    # bench where the old house sits by the street
    b = by.get("w166921621")
    if b:
        cx, cy = b["centre"]
        x, y = cx - 6.0, cy - 6.5
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bench", x, y, z(x, y), 150, 1.0))
    # small yard clutter against shed / garage / carport walls (the forecourts read dead empty)
    for bid, t, prop in (("w166922415", .35, "furniture/trashbag"),
                         ("w166922415", .7, "furniture/block"),
                         ("w363233879", .5, "furniture/bin_steel"),
                         ("w166923393", .4, "furniture/trashbag"),
                         ("w166922192", .6, "furniture/cabinet")):
        b = by.get(bid)
        if b is None: continue
        ring = b["ring"]
        cand = [e for e in (b.get("edges") or []) if e.get("len", 0) > 4]
        if not cand: continue
        e = cand[0]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        x = p[0] + (q[0] - p[0]) * t + e["normal"][0] * 1.6
        y = p[1] + (q[1] - p[1]) * t + e["normal"][1] * 1.6
        if ok(x, y):
            out.append((prop, x, y, z(x, y), round(math.degrees(math.atan2(e["normal"][1], e["normal"][0]))), 1.0))
    return out