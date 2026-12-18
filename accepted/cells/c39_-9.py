"""c39_-9: the wooded south-east shoulder of Darvenitsa - weekend houses on the slope
above the gravel lane of Овчаренски водопад, and the three blocks at the north edge
where the quarter meets Проф. Стоян Киркович.

Yard life on the hill: worn dirt paths linking the houses to the lane, clothes lines,
tilled beds, wood piles and low plank fences. At the blocks: a paved entrance strip,
flower beds and a bench at each stair. All details are clipped to the real surfaces and
never enter roads or buildings.
"""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]
_BLOCKS = ("w674921970", "w226071406", "w603080780", "w1185556239")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "industrial"))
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
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))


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


def _dirt_path(m, s, r):
    """a worn dirt strip along a free segment s=(x0,y0,x1,y1), clipped by the caller"""
    x0, y0, x1, y1 = s
    L = math.hypot(x1 - x0, y1 - y0)
    w = r.uniform(1.2, 1.7)
    strip = sbox(-L / 2 - .2, -w / 2, L / 2 + .2, w / 2)
    return affinity.translate(affinity.rotate(strip,
                           math.degrees(math.atan2(y1 - y0, x1 - x0)), origin=(0, 0)),
                           (x0 + x1) / 2, (y0 + y1) / 2)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- weekend houses on the slope: yards, paths, beds, wood, fences
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "detached", "garage") or (b.get("levels") or 9) > 3: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 30]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        if r.random() < .55:                                        # worn dirt path down the yard
            s = _seg(free, mx - math.cos(ang) * L * .45, my - math.sin(ang) * L * .45,
                     mx + math.cos(ang) * L * .45, my + math.sin(ang) * L * .45)
            if s:
                strip = _dirt_path(m, s, r).intersection(free)
                if not strip.is_empty and strip.area > 6:
                    m.drape("soil", strip, .085, 2.0)
        hx, hy = math.cos(ang) * min(L * .28, 3.2), math.sin(ang) * min(L * .28, 3.2)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .55:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.8, c.y - 2.2, c.x + 2.8, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
        if r.random() < .6:                                         # firewood is common on the hill
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .45 and L > 9:
            s = _seg(free, mx - math.cos(ang) * L * .4, my - math.sin(ang) * L * .4,
                     mx + math.cos(ang) * L * .4, my + math.sin(ang) * L * .4)
            if s: _fence(m, *s, r.choice(_FENCE))

    # ---- the blocks at the north edge: paved entrance strip + flower beds + bench spot
    for b in D.in_cell("buildings", cell):
        if b["id"] not in _BLOCKS: continue
        ring = b["ring"]
        e = min(b["edges"], key=lambda e: e.get("road_dist", 99))
        if e.get("road_dist", 99) > 30: continue
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
        mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        if nx * (mx_ - cx) + ny * (my_ - cy) < 0: nx, ny = -nx, -ny
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        r = rng(b.id, "entry")
        # paved strip from the wall out towards the road, on free ground
        s = _seg(free, mx_ + nx * .3, my_ + ny * .3, mx_ + nx * 9.0, my_ + ny * 9.0)
        if s:
            w = 1.3
            strip = sbox(-math.hypot(s[2] - s[0], s[3] - s[1]) / 2 - .2, -w / 2,
                         math.hypot(s[2] - s[0], s[3] - s[1]) / 2 + .2, w / 2)
            strip = affinity.translate(affinity.rotate(strip,
                                    math.degrees(math.atan2(s[3] - s[1], s[2] - s[0])), origin=(0, 0)),
                                    (s[0] + s[2]) / 2, (s[1] + s[3]) / 2)
            strip = strip.intersection(free)
            if not strip.is_empty and strip.area > 8:
                m.drape("paving_slab", strip, .13, 2.0)
        # two flower beds flanking the strip
        for sgn in (-1, 1):
            if r.random() < .35: continue
            px, py = mx_ + nx * 2.6 + dx * sgn * 2.4, my_ + ny * 2.6 + dy * sgn * 2.4
            bed = free.intersection(sbox(px - 1.1, py - .8, px + 1.1, py + .8))
            if not bed.is_empty and bed.area > 3:
                m.drape("soil", bed, .09, 2.0)
                pt = bed.representative_point()
                kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=.42)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        if R.in_lane(x, y, .3): return False
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)
    out = []
    # bench + bin beside the entrance strip of each north-edge block
    for b in D.in_cell("buildings", cell):
        if b["id"] not in _BLOCKS: continue
        ring = b["ring"]
        e = min(b["edges"], key=lambda e: e.get("road_dist", 99))
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        px, py = mx_ + nx * 3.2 + (q[0] - p[0]) * .18, my_ + ny * 3.2 + (q[1] - p[1]) * .18
        a = math.degrees(math.atan2(ny, nx))
        if ok(px, py, ("pavement", "path_paved", "yard", "grass", "bare")):
            out.append(("furniture/bench", px, py, z(px, py), a + 180, 1.0))
        bx, by = mx_ + nx * 2.0 - (q[0] - p[0]) * .22, my_ + ny * 2.0 - (q[1] - p[1]) * .22
        if ok(bx, by):
            out.append(("furniture/bin_steel", bx, by, z(bx, by), 0, 1.0))
    # a bin where the lane bends by the lowest house
    b = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w259043298"), None)
    if b:
        ring = b["ring"]
        cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
        e = min(b["edges"], key=lambda e: e.get("road_dist", 99))
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mx_, my_ = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        if nx * (mx_ - cx) + ny * (my_ - cy) < 0: nx, ny = -nx, -ny
        px, py = mx_ + nx * 1.8, my_ + ny * 1.8
        if ok(px, py):
            out.append(("furniture/bin_steel", px, py, z(px, py), 0, 1.0))
    return out