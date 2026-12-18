"""c08_31: the western fringe - a few workshops and sheds along the service road,
a small yard of old houses by the lane of m198... and the wooded green
wedge that belongs to nobody. Yard life for the houses (clothes lines, tilled beds,
wood piles, low fences), worn tracks to the shed doors, a bench and a bin by the
civic house. Everything from the mapped surfaces; nothing in a traffic lane."""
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


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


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
    box = cell_box(cell)

    # ---- worn tracks from the shed / workshop doors to the service road
    roads = [LineString([(p[0], p[1]) for p in r["pts"]]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    rt = rng(cell, "tracks")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("warehouse", "industrial", "transportation"): continue
        ring = b["ring"]; E = b.get("edges") or []
        cand = [e for e in E if e.get("road_dist")]
        if not cand or not roads: continue
        e = min(cand, key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2 + e["normal"][0] * .6, (p[1] + q[1]) / 2 + e["normal"][1] * .6)
        best = min(roads, key=lambda L: L.distance(Point(mid)))
        end = best.interpolate(best.project(Point(mid)))
        d = math.dist(mid, (end.x, end.y))
        if d < 3 or d > 55: continue
        g = LineString([mid, (end.x, end.y)]).buffer(rt.uniform(.9, 1.5), cap_style=2).intersection(free)
        if not g.is_empty and g.area > 6:
            m.drape("soil", g, .075, 1.6)

    # ---- yard life of the houses at the homestead corner (-195..-135, 4685..4705)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .55 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .5:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .45:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .4 and L > 9:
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

    def ok(x, y, want=("yard", "grass", "bare", "industrial", "pavement", "path_paved")):
        c = _cls(sf, x, y)
        return c is not None and c in want and not R.in_lane(x, y)

    # bench and bin by the civic house (its front is the 21 m edge on the service road)
    b = D.by_id.get("w166927217")
    if b:
        ring = b["ring"]; e = min((e for e in b["edges"] if e.get("road_dist")), key=lambda t: t["road_dist"])
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        x = (p[0] + q[0]) / 2 + e["normal"][0] * 3.2; y = (p[1] + q[1]) / 2 + e["normal"][1] * 3.2
        if ok(x, y):
            out.append(("furniture/bench", x, y, z(x, y), round(math.degrees(math.atan2(-e["normal"][1], -e["normal"][0]))), 1.0))
        x2, y2 = x + 2.6 * e["normal"][0] - 1.0 * e["normal"][1], y + 2.6 * e["normal"][1] + 1.0 * e["normal"][0]
        if ok(x2, y2): out.append(("furniture/bin_steel", x2, y2, z(x2, y2), 0, 1.0))
    # waste container by the long workshop on the service road
    b = D.by_id.get("w109209185")
    if b:
        cx, cy = b["centre"]
        x, y = cx + 12.0, cy - 5.5
        if ok(x, y) and not R.in_lane(x, y):
            out.append(("furniture/container", x, y, z(x, y), 20, 1.0))
    # a bench where the unpaved path meets the houses' corner
    for x, y, rot in [(-158.5, 4686.5, 200), (-186.0, 4694.0, 20)]:
        if ok(x, y): out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # small yard clutter against the sheds' walls (the plaza in front read dead empty)
    for bid, t, prop in (("w363233631", .3, "furniture/trashbag"),
                         ("w363233659", .6, "furniture/trashbag"),
                         ("w363233652", .4, "furniture/block"),
                         ("w363233660", .5, "furniture/cabinet")):
        b = D.by_id.get(bid)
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