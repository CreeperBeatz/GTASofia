"""c33_19 (Centre / Oborishte south-east): the canal south of the Kaufland block gets
its rail and the worn footpath people actually walk along it; the yards behind the
small-house rows of Aleko Konstantinov, Maritsa and Murphy get clothes lines,
tilled beds, low fences and worn paths; the garage fronts get a gravel apron; the
mapped playground between the new flats gets its equipment and a couple of benches.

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
       "flowerbed": .06, "industrial": .06, "parking": .0, "playground": .02}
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


def _bank(cell, sf):
    """[(x, y)] of a railing line 0.55 m outside the water where there is ground to
    stand on (that ends up being the south / house side), and a footpath line 1.9 m
    further out.  The real water polygon is traced, not a hand-typed centreline."""
    water = sf.get("water")
    if water is None or water.is_empty: return [], []
    geoms = list(water.geoms) if water.geom_type.startswith("Multi") else [water]
    houses = [b.poly().buffer(-.3) for b in D.buildings if b["cell"] == cell]
    rail, path = [], []
    for g in geoms:
        if g.area < 40: continue                                  # skip the little ponds
        ring = list(g.exterior.coords)
        L = g.exterior.length
        n = max(8, round(L / 2.0))
        for i in range(n):
            p = g.exterior.interpolate(i / n, normalized=True)
            q = g.exterior.interpolate((i + .5) / n, normalized=True)
            tx, ty = q.x - p.x, q.y - p.y
            tl = math.hypot(tx, ty) or 1.0
            tx, ty = tx / tl, ty / tl
            nx, ny = ty, -tx
            if water.contains(Point(p.x + nx * .4, p.y + ny * .4)): nx, ny = -nx, -ny   # outward
            if nx - ny < .2: continue          # keep only the south-east (house) bank
            bx, by = p.x + nx * .55, p.y + ny * .55
            c = _cls(sf, bx, by)
            if c not in ("grass", "yard", "wood", "bare") or R.in_lane(bx, by, .5): continue
            if any(h.contains(Point(bx, by)) for h in houses): continue
            rail.append((bx, by))
            px, py = p.x + nx * 1.9, p.y + ny * 1.9
            path.append((px, py) if (_cls(sf, px, py) in ("grass", "yard", "wood", "bare")
                                     and not any(h.contains(Point(px, py)) for h in houses)) else None)
    return rail, path


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    rail, path = _bank(cell, sf)

    # ---- rail and worn footpath along the south bank of the canal
    for i in range(len(rail) - 1):
        x0, y0 = rail[i]; x1, y1 = rail[i + 1]
        if math.hypot(x1 - x0, y1 - y0) > 3.0: continue
        z0, z1 = ground(x0, y0), ground(x1, y1)
        m.box("metal_dark", (x0, y0, z0 + .5), (.07, .07, 1.0), color="#494d52")
        for dz in (.95, .55):
            m.tube("metal_dark", [(x0, y0, z0 + dz), (x1, y1, z1 + dz)], .03, 4, color="#494d52")
    pts = [p for p in path if p]
    if len(pts) > 2:
        g = shapely.LineString(pts).buffer(.9)
        g2 = g.intersection(shapely.union_all([sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty])).intersection(box)
        if not g2.is_empty and g2.area > 10:
            m.drape("gravel", g2, .04, 1.5)

    # ---- yard life behind the small houses of the south rows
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
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .5:
            s = _seg(free, c.x - hx * 1.6, c.y - hy * 1.6, c.x + hx * 1.6, c.y + hy * 1.6)
            if s: m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(.7), .04, 1.5)
        if r.random() < .3 and L > 9:                                  # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * min(L * .42, 6.0), math.sin(ang) * min(L * .42, 6.0)
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)

    # ---- gravel apron in front of the garage rows
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages"): continue
        apron = b.poly().buffer(3.0).intersection(free)
        if not apron.is_empty and apron.area > 12:
            m.drape("gravel", apron, .03, 1.5)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # the mapped playground between the new flats: equipment, benches, a bin
    pg = sf.get("playground")
    if pg is not None and not pg.is_empty:
        c = pg.representative_point()
        for n, dx, dy, rot in [("furniture/swing", -4.0, 2.0, 90), ("furniture/slide", 3.5, -1.5, 200),
                               ("furniture/climbing_frame", 1.0, 4.0, 0), ("furniture/seesaw", -1.0, -4.0, 90)]:
            x, y = c.x + dx, c.y + dy
            if pg.contains(Point(x, y)): out.append((n, x, y, z(x, y), rot, 1.0))
        for x, y, rot in [(c.x - 6.5, c.y - 6.5, 45), (c.x + 6.5, c.y + 6.0, 225)]:
            if ok(x, y, ("playground", "grass", "yard")): out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
        if ok(c.x - 6.0, c.y + 1.0, ("playground", "grass")): out.append(("furniture/bin_steel", c.x - 6.0, c.y + 1.0, z(c.x - 6.0, c.y + 1.0), 0, 1.0))
    # benches and bins on the canal footpath
    rail, path = _bank(cell, sf)
    pts = [p for p in path if p]
    for i in (max(1, len(pts) // 5), len(pts) // 2, (2 * len(pts)) // 5, (4 * len(pts)) // 5):
        if i < len(pts):
            x, y = pts[i]
            if ok(x, y - 1.4, ("grass", "yard", "wood")): out.append(("furniture/bench", x, y - 1.4, z(x, y - 1.4), 250, 1.0))
    for i in (len(pts) // 4, (3 * len(pts)) // 4):
        if i < len(pts):
            x, y = pts[i]
            if ok(x + 1.2, y, ("grass", "yard")): out.append(("furniture/bin_steel", x + 1.2, y, z(x + 1.2, y), 0, 1.0))
    # bike racks at the metro entrance and at the supermarket
    for x, y, rot in [(4824.5, 2224.5, 90), (4826.0, 2224.0, 90), (4832.0, 2344.0, 90), (4833.5, 2345.5, 90)]:
        if ok(x, y, ("pavement", "path_paved", "yard")): out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    # lighting masts for the big supermarket car park
    for x, y in [(4868, 2338), (4898, 2344), (4862, 2352), (4920, 2350)]:
        if ok(x, y, ("grass", "yard", "parking", "path_paved", "pavement")): out.append(("lights/lamp_park", x, y, z(x, y), 0, 1.0))
    return out