"""c28_-4 (Vitosha North, west of buil. Симеоновско шосе): the shop row on the boulevard
with its pavement life, the fenced construction site in the middle, and the yard life of
the four old houses on the west side. Heights from ground(); everything stays on yard /
grass / bare ground and on the pavement, never in a traffic lane."""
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
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads)."""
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
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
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
    for i in range(r.randint(1, 3)):                                  # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):                                                # log ends on the front
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    """one tilled bed with a bush"""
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
    """the longest side of the minimum rotated rectangle: (mx, my, angle_rad, length)"""
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _planter(m, x, y, r):
    """a concrete planter with a shrub, for the pavement by the shops"""
    for dx, dy in ((.9, .9), (-.9, .9), (.9, -.9), (-.9, -.9)):
        if roads.in_lane(x + dx, y + dy, .3): return
    z = ground(x, y)
    m.box("concrete", (x, y, z + .26), (1.15, 1.15, .52), rot=r.uniform(0, 90), color="#b6b2a8")
    m.drape("soil", sbox(x - .48, y - .48, x + .48, y + .48), z + .5, 1.0)
    kit.add(m, "tree/shrub", 0, pos=(x, y, z + .5), rot=r.uniform(0, 360), scale=r.uniform(.5, .7))


def _near_buildings(near):
    """everything whose footprint (plus a margin) touches the box: details must keep clear"""
    gs = [b.poly().buffer(.8) for b in D.buildings if b.poly().intersects(near)]
    g = shapely.union_all(gs) if gs else shapely.Polygon()
    shapely.prepare(g)
    return g


def _pavement_spots(sf, want, near, n, step=2.0, min_gap=6.0):
    """deterministic scan: standing spots on `want` surfaces close to `near`, at least min_gap
    apart, out of the traffic lanes and clear of every building footprint"""
    out = []
    hs = _near_buildings(near)
    x0, y0, x1, y1 = near.bounds
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            if _cls(sf, x, y) in want and not roads.in_lane(x, y, .3) and not hs.contains(Point(x, y)):
                if all(math.hypot(x - px, y - py) >= min_gap for px, py in out):
                    out.append((x, y))
                    if len(out) >= n: return out
            x += step
        y += step
    return out


def build(cell, m, lod):
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- yard life of the four old houses on the west side
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("detached", "yes") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if lod == 0 and r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if lod == 0 and r.random() < .4:                                          # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:                                # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    if lod > 0: return                                               # the rest is lod0 only

    # ---- the fenced construction site in the middle of the cell
    site = None
    for a in D.areas:
        if a["id"] == "w1375488021":
            site = shapely.geometry.Polygon(a["ring"], a.get("holes") or [])
    if site is not None and not site.is_empty:
        site = site.intersection(box)
        r = rng("w1375488021", "site")
        cols = r.choice([("#7d94a8", "#6f8799"), ("#8fa08e", "#82937f"), ("#a8a294", "#9b9587")])
        ring = list(site.exterior.coords)
        for i in range(len(ring) - 1):
            x0, y0 = ring[i]; x1, y1 = ring[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 2: continue
            a = math.degrees(math.atan2(y1 - y0, x1 - x0))
            n = max(1, round(L / 2.5))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                mx, my = x0 + (x1 - x0) * (t0 + t1) / 2, y0 + (y1 - y0) * (t0 + t1) / 2
                if roads.in_lane(mx, my, .3): continue
                if any(b.poly().covers(Point(mx, my)) for b in D.in_cell("buildings", cell)): continue
                if r.random() < .12: continue                        # a missing panel now and then
                m.box("metal", (mx, my, ground(mx, my) + 1.0), (L / n * .96, .04, 2.0), rot=a, color=cols[0])
                for t in (t0, t1):
                    px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    if not roads.in_lane(px, py, .3):
                        _pole(m, px, py, 2.1, "metal_dark", .07)

    # ---- paved frontage in front of the shop row and over the customer parking
    front = sbox(3941.0, -2400, 3946.5, -2309.5).intersection(sf.get("yard") or shapely.Polygon()).intersection(box)
    if not front.is_empty and front.area > 20:
        m.drape("paving_slab", front, .08, 2.0)
    plaza = sbox(3931, -2400, 3976, -2364).intersection(
        shapely.union_all([sf[k] for k in ("yard", "parking", "bare") if sf.get(k) is not None and not sf[k].is_empty])).intersection(box)
    if not plaza.is_empty and plaza.area > 20:
        m.drape("paving_slab", plaza, .07, 2.0)
        band = shapely.LineString([(3942.5, -2398.0), (3942.5, -2312.0)]).buffer(1.2).intersection(plaza)
        if not band.is_empty and band.area > 10:
            m.drape("cobble", band, .095, 2.0)          # 2.5 cm above the slabs: a cobbled edging strip
    for a in D.areas:
        if a["id"] == "w1071277123":
            pk = shapely.geometry.Polygon(a["ring"], a.get("holes") or []).intersection(box)
            if not pk.is_empty:
                m.drape("paving_slab", pk, .07, 2.0)
    # ---- gravel walk through the tree strip east of the shops
    walk = shapely.LineString([(3967.0, -2396.0), (3966.5, -2378.0), (3967.0, -2362.0)]).buffer(1.0)
    walk = walk.intersection(free).intersection(sf.get("grass") or shapely.Polygon()).intersection(box)
    if not walk.is_empty and walk.area > 10:
        m.drape("gravel", walk, .07, 2.0)
    # ---- planters lining the new frontage
    hs = _near_buildings(sbox(3940, -2400, 3950, -2308))
    r = rng("c28_-4", "planter")
    for y in (-2390, -2378, -2366, -2354, -2342, -2330, -2318):
        x = 3943.6
        if hs.contains(Point(x, y)): continue
        if _cls(sf, x, y) not in ("yard", "pavement"): continue
        _planter(m, x, y, r)


def place(cell):
    sf, free = _site(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    hs = _near_buildings(sbox(3940, -2368, 3950, -2306))
    def ok(x, y):
        return not hs.contains(Point(x, y)) and not roads.in_lane(x, y, .3)
    for (x, y, rot) in [(3944.0, -2322.0, 90), (3944.0, -2346.0, 90), (3937.5, -2378.0, 90), (3937.5, -2392.0, 90)]:
        if ok(x, y):
            out.append(("furniture/bench_iron", x, y, float(ground(x, y)) + .08, rot, 1.0))
    for (x, y) in [(3944.9, -2330.0), (3944.9, -2354.0)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, float(ground(x, y)) + .08, 0, 1.0))
    for (x, y) in [(3852.0, -2300.0), (3856.0, -2300.0)]:            # site containers
        if not roads.in_lane(x, y, .3) and free.contains(Point(x, y)):
            out.append(("furniture/container", x, y, z(x, y), 90, 1.0))
    return out