"""c32_19 (Centre / Oborishte south-east): the yard life behind the old house rows of
Traкия and Polk. Boris Draganov, the worn paths and flower beds of the park south of
the blocks, the cafe terrace of the restaurant by the Sfumato theatre workshop, the
metro lift cabins at the park edge and the kindergarten sand box.

Everything is placed from the real surfaces: nothing inside buildings, carriageways
or pavements, heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon yard details may stand on (yards, grass, bare minus roads/paths)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking"))
    free = U(("yard", "grass", "bare", "wood")).difference(blocked).intersection(cell_box(cell))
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


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point is on free ground, else a shorter centred piece, else None"""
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


def _flowerbed(m, x, y, rx, ry, r):
    poly = shapely.affinity.scale(shapely.Point(x, y).buffer(rx, resolution=12), xfact=1.0, yfact=ry / rx, origin=(x, y))
    m.drape("soil", poly, .12, 1.5)
    m.drape("grass_dry", poly.buffer(-.35), .16, 1.5)
    for _ in range(r.randint(3, 5)):
        pt = poly.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .1), rot=r.uniform(0, 360), scale=r.uniform(.3, .45))


def _table(m, x, y, r):
    """one cafe table with two chairs"""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .03), (.5, .5, .06))
    m.tube("metal_dark", [(x, y, z), (x, y, z + .74)], .04, 8)
    m.box("wood", (x, y, z + .76), (.72, .72, .04), rot=r.uniform(-8, 8), color="#8a6a48")
    a = r.uniform(0, 360)
    for s in (-1, 1):
        cx, cy = x + math.cos(math.radians(a)) * s * .75, y + math.sin(math.radians(a)) * s * .75
        m.box("metal", (cx, cy, z + .44), (.4, .4, .05), rot=a)
        m.box("metal", (cx + math.cos(math.radians(a)) * s * .18, cy + math.sin(math.radians(a)) * s * .18, z + .68), (.05, .4, .45), rot=a)


def _lift(m, x, y, a):
    """metro lift cabin: concrete plinth, steel corner posts and frame rails,
    recessed glass panels, a door and a slightly overhanging flat cap"""
    z = ground(x, y)
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    def P(u, v):                                            # rotate (u, v) by a, shift to (x, y)
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    m.box("concrete", (x, y, z + .12), (2.5, 2.5, .24), rot=a, color="#a9a49a")
    for u in (-1.1, 1.1):
        for v in (-1.1, 1.1):
            px, py = P(u, v)
            m.box("metal_dark", (px, py, z + 1.35), (.13, .13, 2.7), rot=a)
    for vv, h_, t_ in ((.35, .1, .06), (2.55, .16, .1), (1.35, .06, .05)):   # frame rails low / top / mid
        for u, v, w_, d_ in ((0, -1.1, 2.2, t_), (0, 1.1, 2.2, t_), (-1.1, 0, t_, 2.2), (1.1, 0, t_, 2.2)):
            px, py = P(u, v)
            m.box("metal_dark", (px, py, z + vv), (w_, d_, h_), rot=a)
    for u, v, w_, d_ in ((0, -1.02, 2.05, .03), (0, 1.02, 2.05, .03), (-1.02, 0, .03, 2.05)):
        px, py = P(u, v)
        m.box("glass", (px, py, z + 1.35), (w_, d_, 2.3), rot=a)
    px, py = P(1.06, 0)                                    # door on the +u face
    m.box("door", (px, py, z + 1.05), (.05, .95, 2.0), rot=a, color="#5d6b62")
    px, py = P(1.12, .3)                                   # door handle
    m.box("metal", (px, py, z + 1.05), (.04, .04, .5), rot=a)
    m.box("metal_dark", (x, y, z + 2.72), (2.7, 2.7, .14), rot=a, color="#4c4f52")


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    green = shapely.union_all([g for g in (sf.get("grass"), sf.get("wood"), sf.get("yard")) if g is not None and not g.is_empty])
    BLD = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell] or [shapely.Polygon()])
    def clear(g, margin=.15):
        """True when a footprint g stands on no building of the cell."""
        return g.intersection(BLD.buffer(-margin)).is_empty

    # ---- yard life behind the old house rows (north-west)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment", "apartments", "semidetached_house", "detached") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .32, 4.0), math.sin(ang) * min(L * .32, 4.0)
        if r.random() < .55 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .5:                                            # worn path across the yard
            s = _seg(free.union(green), c.x - hx * 1.6, c.y - hy * 1.6, c.x + hx * 1.6, c.y + hy * 1.6)
            if s: m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(.7), .04, 1.5)
        if r.random() < .3 and L > 9:                                  # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * min(L * .42, 6.0), math.sin(ang) * min(L * .42, 6.0)
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    # ---- the park south of the blocks: worn shortcuts across the grass, flower beds
    for pts, w in [([(4652, 2246), (4676, 2256), (4700, 2262), (4714, 2262)], 1.1),
                   ([(4662, 2298), (4688, 2284), (4708, 2272), (4716, 2266)], 1.0),
                   ([(4700, 2232), (4716, 2244), (4732, 2246), (4744, 2238)], .9),
                   ([(4740, 2226), (4726, 2236), (4712, 2244)], .9)]:
        g = shapely.LineString(pts).buffer(w)
        g2 = g.intersection(green.union(sf.get("path_paved") or shapely.Polygon())).intersection(cell_box(cell))
        if not g2.is_empty and g2.area > 15:
            m.drape("gravel", g2, .04, 2.0)
    for x, y, rx, ry in [(4718, 2258, 3.2, 1.6), (4664, 2243, 2.6, 1.4), (4744, 2232, 2.2, 1.3), (4706, 2252, 2.0, 1.2)]:
        p = Point(x, y)
        if not clear(p.buffer(rx + .2)): continue
        if green.contains(p) or free.contains(p):
            _flowerbed(m, x, y, rx, ry, rng(x, y, "bed"))

    # ---- cafe terrace of the restaurant by the theatre workshop (edge 6, facing east)
    r = rng("scarabar", "terrace")
    for x, y in [(4729.8, 2261.8), (4731.2, 2262.6), (4730.0, 2263.8)]:
        p = Point(x, y)
        if (sf.get("path_paved") or shapely.Polygon()).contains(p) and clear(sbox(x - .9, y - .9, x + .9, y + .9)):
            _table(m, x, y, r)

    # ---- metro lift cabins at the park edge (a point in the lane is pushed out or skipped)
    for p in D.points.get("elevator", []):
        if p.get("cell") != cell: continue
        q = None
        for gap in (.8, 1.6, 2.6):
            q = R.push_out(p["x"], p["y"], gap)
            if q and not R.in_lane(q[0], q[1], .6): break
            q = None
        if q is None: continue
        corners = [(q[0] + u * math.cos(math.radians(90)) - v * math.sin(math.radians(90)),
                    q[1] + u * math.sin(math.radians(90)) + v * math.cos(math.radians(90)))
                   for u in (-1.3, 1.3) for v in (-1.3, 1.3)]
        if any(R.in_lane(cx, cy, .5) for cx, cy in corners): continue
        _lift(m, q[0], q[1], 90.0)

    # ---- kindergarten sand box south of the building
    p = Point(4603.5, 2366.5)
    if free.contains(p):
        z = ground(4603.5, 2366.5)
        for u, v, w_, h_ in [(-1.6, 0, .12, 3.3), (1.6, 0, .12, 3.3), (0, -1.6, 3.3, .12), (0, 1.6, 3.3, .12)]:
            m.box("wood", (4603.5 + u, 2366.5 + v, z + .14), (w_, h_, .28), color="#8a6a48")
        m.drape("sand", shapely.Point(4603.5, 2366.5).buffer(1.5, resolution=10), .1, 1.5)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # kindergarten yard: a slide and a swing on the grass
    for n, x, y, rot in [("furniture/slide", 4606.0, 2366.0, 180), ("furniture/swing", 4600.5, 2364.5, 0)]:
        if ok(x, y, ("grass", "yard")): out.append((n, x, y, z(x, y), rot, 1.0))
    # park: benches towards the walks, bins at the entrances, a picnic table in the wood
    for x, y, rot in [(4712, 2264, 180), (4676, 2246, 250), (4744, 2240, 90), (4662, 2296, 40), (4702, 2234, 120)]:
        if ok(x, y, ("grass", "wood", "path_paved", "pavement", "yard")): out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(4714, 2260), (4666, 2250), (4742, 2236), (4700, 2246)]:
        if ok(x, y, ("grass", "path_paved", "pavement", "yard")): out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    for x, y, rot in [(4690, 2236, 20), (4726, 2224, 70)]:
        if ok(x, y, ("grass", "wood")): out.append(("furniture/picnic_table", x, y, z(x, y), rot, 1.0))
    for x, y, rot in [(4725.5, 2259.5, 90), (4726.5, 2261.5, 90)]:
        if ok(x, y, ("path_paved", "pavement")): out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    if ok(4712.5, 2259.0, ("path_paved", "pavement")): out.append(("furniture/postbox", 4712.5, 2259.0, z(4712.5, 2259.0), 180, 1.0))
    return out