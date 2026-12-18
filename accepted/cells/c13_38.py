"""Nadezhda 2 West, cell c13_38: the courtyards of blk.261 and blk.262, the old village
rows west and south of them (gardens, clothes lines, wood piles, low fences), the small
football pitch and the playground by the service shed, and the shop frontage on Chudomir.

Everything is placed from the real surfaces: yard life only inside yard/grass polygons
that touch a house, never in traffic lanes, pavements or buildings.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as RO

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "pitch": .06, "playground": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint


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
    """one tilled bed with a few bushes"""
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


def _worn_path(m, pts, w=1.1):
    """the dirt shortcut people really take across the grass: a strip of trodden earth"""
    line = shapely.LineString(pts)
    if line.length < 3: return
    g = line.buffer(w / 2, cap_style=2)
    m.drape("gravel", g, .05, 2.0)


def _bpolys(cell):
    """every building footprint in the cell, as polygons (place items keep clear of them)"""
    out = []
    for b in D.in_cell("buildings", cell):
        try: out.append(shapely.Polygon(b["ring"]))
        except Exception: pass
    return out


def _find(sf, free, bps, x, y, rmax, want, clear=1.0):
    """the target point if it is standable open ground clear of buildings and roads,
    else the first spot on rings walking outward around it, else None"""
    def good(px, py):
        c = _cls(sf, px, py)
        if c is None or c in _BLOCK or (want is not None and c not in want): return False
        if not free.contains(Point(px, py)): return False
        return all(bp.distance(Point(px, py)) >= clear for bp in bps)
    if good(x, y): return (x, y)
    step = .75
    for i in range(1, int(rmax / step) + 1):
        rr = i * step
        k = max(8, int(2 * math.pi * rr / step))
        for j in range(k):
            a = 2 * math.pi * j / k
            if good(x + rr * math.cos(a), y + rr * math.sin(a)):
                return (x + rr * math.cos(a), y + rr * math.sin(a))
    return None


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- yard life of the village houses (west rows and the south lane)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3: continue
        if b["centre"][0] > 890: continue                       # only the old village rows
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
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                          # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2                                   # pile standing along the yard edge
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):                               # deep enough that all its corners stay off the house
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

    # ---- worn shortcuts of the block courtyards: entrances to the shop street and the pitch
    for pts in ([(912, 6108), (905, 6113), (899, 6117)],               # blk261 west entrance to the pitch corner
                [(930, 6060), (921, 6072), (913, 6082)]):              # blk262 court north to the unpaved path
        s = _seg(free, *pts[0], *pts[-1])
        if s: _worn_path(m, [s[0:2], s[2:4]])


def place(cell):
    sf, free = _site(cell)
    bps = _bpolys(cell)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    def spot(x, y, want, clear=1.0, rmax=8):
        s = _find(sf, free, bps, x, y, rmax, want, clear)
        return (s[0], s[1], z(s[0], s[1])) if s else None
    out = []
    OPEN = ("grass", "yard", "pavement", "path_paved", "path_unpaved")

    # ---- benches and bins at the two panel blocks (the block entrances on Chudomir side)
    for x, y, rot in [(901, 6116, 225), (946, 6157, 45), (936, 6120, 300)]:
        s = spot(x, y, OPEN, .8)
        if s: out.append(("furniture/bench", s[0], s[1], s[2], rot, 1.0))
    for x, y in [(903, 6114), (948, 6155), (930, 6058)]:
        s = spot(x, y, OPEN, 1.6)
        if s: out.append(("furniture/container", s[0], s[1], s[2], 0, 1.0))

    # ---- the small pitch: benches on two sides, a bin at each corner of the main stand side
    for x, y, rot in [(885, 6090, 90), (897, 6124, 270)]:
        s = spot(x, y, ("grass", "yard", "path_unpaved"), .8)
        if s: out.append(("furniture/bench", s[0], s[1], s[2], rot, 1.0))
    for x, y in [(872, 6093), (898, 6093)]:
        s = spot(x, y, ("grass", "yard"), .8)
        if s: out.append(("furniture/bin_steel", s[0], s[1], s[2], 0, 1.0))

    # ---- the playground point by the service shed: the mapped point sits inside a house
    # footprint, so the swing and slide go on the open ground just south and east of it
    s = spot(957, 6088, ("grass", "yard"), 2.4, 12)
    if s: out.append(("furniture/swing", s[0], s[1], s[2], 90, .9))
    s = spot(966, 6098, ("grass", "yard"), 2.2, 12)
    if s: out.append(("furniture/slide", s[0], s[1], s[2], 270, .9))
    s = spot(960, 6084, ("grass", "yard"), .8)
    if s: out.append(("furniture/bench", s[0], s[1], s[2], 0, 1.0))

    # ---- shop frontage on Chudomir: bins, bike racks (in front of the doors, on the paving)
    for x, y, rot in [(908, 6101, 90), (930, 6159, 45)]:
        s = spot(x, y, ("pavement", "path_paved", "grass", "yard"), .8)
        if s: out.append(("furniture/bin_steel", s[0], s[1], s[2], rot, 1.0))
    for x, y in [(899, 6167), (943, 6178)]:
        s = spot(x, y, ("pavement", "path_paved", "grass"), .8)
        if s: out.append(("furniture/bike_rack", s[0], s[1], s[2], 90, 1.0))

    # ---- waste collection corner for the village rows (one container, one bench by the lane)
    s = spot(846, 6040, ("grass", "yard"), 1.6)
    if s: out.append(("furniture/container_green", s[0], s[1], s[2], 90, 1.0))
    for x, y, rot in [(834, 6155, 0), (868, 6176, 180)]:
        s = spot(x, y, ("grass", "yard", "pavement"), .8)
        if s: out.append(("furniture/bench", s[0], s[1], s[2], rot, 1.0))
    return out