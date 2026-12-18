"""c-10_01 (Knyazhevska / Sedyanka / Iva / Stefan Peshev: villa quarter of the Knyazhevo
edge): the yard life of the one- and two-storey houses (clothes lines, tilled beds, wood
piles, low fences), the fenced yard of DG #60 "Bor" kindergarten with a small play set,
and a worn footpath from the pavement to its gate. Everything stands on free ground from
the real surfaces; nothing in a traffic lane, nothing inside a building."""
import math
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded garden paint


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, minus roads and plots)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking", "pitch", "playground"))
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


def _long_edge(poly):
    """the longest side of the minimum rotated rectangle: (mx, my, angle_rad, length)"""
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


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
    """one tilled bed with a couple of bushes"""
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _fence(m, x0, y0, x1, y1, color, h=1.05, t=.09):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(2, round(L / 2.4))
    pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    for px, py in pts:
        _pole(m, px, py, h, "wood", t, color)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):          # rails follow the ground bay by bay
        za, zb = ground(ax, ay), ground(bx, by)
        bl = math.hypot(bx - ax, by - ay)
        for vv in (h - .12, h * .52):
            m.box("wood", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + vv), (bl, .05, .1), rot=a, color=color)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- yard life of the villa houses
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartments") or (b.get("levels") or 9) > 3: continue
        if (b.get("area") or 0) > 400: continue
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
        if r.random() < .4:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .35:                                          # wood pile by the house side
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

    # ---- the kindergarten yard: a low rail fence with a gate on the pavement side,
    #      a worn path up to it, and a few bushes inside
    kg = [a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=kindergarten"]
    if kg:
        a = kg[0]
        poly = Polygon(a["ring"], a.get("holes") or ())
        r = rng(a["id"], "kg")
        ring = list(poly.exterior.coords)
        gate = Point(-3654, -1261)                                   # towards Knyazhevska
        for i in range(len(ring) - 1):                                # the ring edge in ~2.4 m pieces,
            x0, y0 = ring[i]; x1, y1 = ring[i + 1]                    # so the gate only opens a gap,
            L = math.hypot(x1 - x0, y1 - y0)                          # not a whole side
            n = max(1, round(L / 2.4))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
                bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
                if gate.distance(Point((ax + bx) / 2, (ay + by) / 2)) < 1.6: continue
                _fence(m, ax, ay, bx, by, "#7a8a76", h=1.7, t=.12)
                _fence(m, ax, ay, bx, by, "#6f7c6c", h=1.25, t=.05)   # a wire rail, so it reads
        bed = poly.intersection(free)                                 # the yard only, not the house
        for _ in range(r.randint(3, 5)):                             # bushes along the inside
            if bed.is_empty: break
            p = bed.representative_point()
            q = bed.intersection(sbox(p.x - 8, p.y - 8, p.x + 8, p.y + 8))
            if q.is_empty: continue
            pt = q.representative_point()
            if not free.contains(pt) or not poly.contains(pt): continue
            kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .06), rot=r.uniform(0, 360), scale=r.uniform(.4, .6))
        walk = shapely.LineString([(-3650, -1261), (-3660, -1261), (-3670, -1262)]).buffer(1.1)
        gs = [sf[k] for k in ("yard", "grass") if sf.get(k) is not None and not sf[k].is_empty]
        g2 = walk.intersection(shapely.union_all(gs) if gs else shapely.Polygon()).intersection(box)
        if not g2.is_empty and g2.area > 10:
            m.drape("gravel", g2, .09, 2.0)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # ---- the kindergarten gets its play set and two benches by the gate
    kg = [a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=kindergarten"]
    if kg:
        poly = Polygon(kg[0]["ring"], kg[0].get("holes") or ())
        for nm, x, y, rot in [("furniture/slide", -3671, -1285, 90), ("furniture/swing", -3677, -1291, 0),
                              ("furniture/bench", -3663, -1258, 90), ("furniture/bench", -3668, -1266, 135)]:
            if poly.contains(Point(x, y)) and ok(x, y, ("grass", "yard")):
                out.append((nm, x, y, float(ground(x, y)) + .06, rot, .85))
        if ok(-3657, -1263, ("grass", "yard", "pavement")):
            out.append(("furniture/bin_steel", -3657, -1263, z(-3657, -1263), 0, 1.0))
    return out