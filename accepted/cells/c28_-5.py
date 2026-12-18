"""c28_-5 (old Vitosha village south of бул. Симеоновско шосе): yard life of the 1951-1980
houses - fences, clothes lines, tilled beds, wood piles - worn gravel paths from every door
to the road, and bins by the shop row. Heights from ground(); nothing in a traffic lane."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads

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


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _seg(free, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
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
    p = poly.representative_point()
    kit.add(m, "tree/shrub", 0, pos=(p.x, p.y, ground(p.x, p.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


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


def _road_edge(b):
    """the point on the nearest drivable road kerb in the direction of b's centre"""
    c = b.poly().representative_point()
    best = None
    for r in roads.drivable():
        ln = roads.line(r)
        q = ln.interpolate(ln.project(Point(c.x, c.y)))
        d = math.hypot(q.x - c.x, q.y - c.y)
        if d < 60 and (best is None or d < best[0]):
            best = (d, q, r.get("width") or 6.0)
    if best is None: return None
    d, q, w = best
    vx, vy = c.x - q.x, c.y - q.y
    vl = math.hypot(vx, vy) or 1
    return (q.x + vx / vl * (w / 2 + .4), q.y + vy / vl * (w / 2 + .4))


def build(cell, m, lod):
    sf, free = _site(cell)

    # ---- worn gravel walk through the open grass south of the shop row
    if lod == 0:
        walk = shapely.LineString([(3852.0, -2560.0), (3870.0, -2559.0), (3896.0, -2560.0)]).buffer(.8)
        walk = walk.intersection(free).intersection(sf.get("grass") or shapely.Polygon()).intersection(cell_box(cell))
        if not walk.is_empty and walk.area > 10:
            m.drape("gravel", walk, .07, 2.0)

    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("detached", "yes") or (b.get("levels") or 9) > 3: continue
        c = b.poly().representative_point()
        # ---- worn gravel path from the door to the kerb
        e = _road_edge(b)
        if e is not None:
            s = _seg(free, c.x, c.y, e[0], e[1])
            if s and math.hypot(s[2] - s[0], s[3] - s[1]) > 3:
                m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(.65, cap_style=2), .07, 2.0)
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        yc = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, yc.x - hx, yc.y - hy, yc.x + hx, yc.y + hy)
            if s: _clothesline(m, *s, r)
        if lod == 0 and r.random() < .5:
            bed = yard.buffer(-1.8).intersection(sbox(yc.x - 3, yc.y - 2.2, yc.x + 3, yc.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if lod == 0 and r.random() < .4:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - yc.x) ** 2 + (p[1] - yc.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (yc.x - ext[0]) * pull, ext[1] + (yc.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .35 and L > 9:
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    for (x, y) in [(3846.0, -2478.0), (3852.0, -2478.0), (3862.0, -2448.0), (3888.0, -2420.0)]:
        if _cls(sf, x, y) in ("pavement", "path_paved", "yard", "grass") and not roads.in_lane(x, y, .3):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    for (x, y, rot) in [(3849.0, -2472.0, 180), (3886.0, -2424.0, 90), (3876.0, -2557.5, 0)]:
        if _cls(sf, x, y) in ("pavement", "path_paved", "yard", "grass") and not roads.in_lane(x, y, .3):
            out.append(("furniture/bench_iron", x, y, z(x, y), rot, 1.0))
    if _cls(sf, 3884.0, -2557.5) in ("pavement", "path_paved", "yard", "grass") and not roads.in_lane(3884.0, -2557.5, .3):
        out.append(("furniture/bin_steel", 3884.0, -2557.5, z(3884.0, -2557.5), 0, 1.0))
    return out