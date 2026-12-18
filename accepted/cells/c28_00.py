"""c28_00 (the wood strip on buil. Simeonovsko shose, Dragalevtska river under it):
two house plots in the trees keep their clothes lines and beds, the mapped footpaths
get a bench and a bin where they cross, and the little clearing south of the houses
gets a picnic table. Nothing goes into the wood floor or the lanes."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48"]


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


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 2)):
        t = (i + 1) / 3 + r.uniform(-.06, .06)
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


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    for b in D.in_cell("buildings", cell):
        zone = b.poly().buffer(6).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 35]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.0), math.sin(ang) * min(L * .3, 3.0)
        if r.random() < .7 and L > 6:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .6:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 2.6, c.y - 2.0, c.x + 2.6, c.y + 2.0))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .5 and L > 8:
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .4, math.sin(ang) * L * .4
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)
        # worn step route from the door to the footpath through the wood
        e = b.main_edge()
        ring = b["ring"]
        p0, p1 = e["i"], (e["i"] + 1) % len(ring)
        n = e["normal"]
        dx = (ring[p0][0] + ring[p1][0]) / 2 + n[0] * 1.0
        dy = (ring[p0][1] + ring[p1][1]) / 2 + n[1] * 1.0
        for g in _polys(sf.get("path_paved")) + _polys(sf.get("path_unpaved")):
            q = nearest_points(Point(dx, dy), g)[1]
            s = _seg(free, dx, dy, q.x, q.y)
            if s:
                m.box("soil", ((s[0] + s[2]) / 2, (s[1] + s[3]) / 2, float(ground(dx, dy)) + .08),
                      (math.hypot(s[2] - s[0], s[3] - s[1]) + .3, 1.0, .02),
                      rot=math.degrees(math.atan2(s[3] - s[1], s[2] - s[0])), color="#a89878")
            break


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches where the footpaths cross, bins at one crossing
    paths = _polys(sf.get("path_paved")) + _polys(sf.get("path_unpaved"))
    spots = []
    for g in paths:
        for x, y in g.exterior.coords[::7]:
            if not ok(x, y, ("pavement", "path_paved", "path_unpaved", "grass", "yard")): continue
            if all(math.dist((x, y), q) > 45 for q in spots): spots.append((x, y))
            if len(spots) >= 3: break
        if len(spots) >= 3: break
    r = rng(cell, "park")
    for i, (x, y) in enumerate(spots):
        rot = math.degrees(math.atan2(-y, x)) + 90
        out.append(("furniture/bench_iron", x, y, z(x, y), rot, 1.0))
    if spots:
        x, y = spots[0]
        out.append(("furniture/bin_steel", x + 1.0, y + .3, z(x + 1.0, y + .3), 0, 1.0))
    # picnic table in the clearing south of the houses
    gr = sf.get("grass")
    if gr is not None and not gr.is_empty:
        for part in _polys(gr):
            if part.area > 40:
                p = part.representative_point()
                if ok(p.x, p.y, ("grass", "bare")):
                    out.append(("furniture/picnic_table", p.x, p.y, z(p.x, p.y), r.uniform(0, 180), 1.0))
                break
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