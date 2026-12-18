"""c18_07 - buil.petko Karavelov by the church at 1A (1932,-79), the tennis pitch and
playground in the south-west, the wood edge in the east and the small houses of
Burel / Yanko Zabunov.

build(): flower beds and shrubs on the church lawn, yard life (clothes lines, beds,
fences) of the few small houses; nothing on the roads.
place(): benches on the church lawn towards the church, a bench and a bin where the
wood path starts.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .0, "playground": .06, "pitch": .02}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#b8b2a4"]
_FLOWER = ["#b0563f", "#c9a03c", "#a86a8e", "#c96a4a", "#d9b23c"]     # muted geranium tones
_ROWS = ("house", "semidetached", "detached", "yes", "residential", "apartments")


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


def _bed(m, x, y, rad, r, flowers=True):
    """a round planted bed: soil, shrubs, a few flowers"""
    poly = Point(x, y).buffer(rad, 16)
    m.drape("soil", poly, .09, 1.2)
    for _ in range(r.randint(2, 3)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0, rad * .55)
        px, py = x + math.cos(a) * d, y + math.sin(a) * d
        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))
    if flowers:
        for _ in range(r.randint(6, 10)):
            a = r.uniform(0, 2 * math.pi); d = r.uniform(rad * .3, rad * .85)
            px, py = x + math.cos(a) * d, y + math.sin(a) * d
            m.box("flat", (px, py, ground(px, py) + .14), (.14, .14, .12), rot=r.uniform(0, 360), color=r.choice(_FLOWER))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    r = rng(cell, "church")

    # ---- the church lawn: two planted beds north-east of the church, towards the park
    for x, y, rad in [(1950.0, -78.5, 1.7), (1955.5, -84.0, 1.4)]:
        if all(free.contains(Point(x + math.cos(a) * rad, y + math.sin(a) * rad)) for a in [i * math.pi / 4 for i in range(8)]):
            _bed(m, x, y, rad, r)

    # ---- yard life of the small houses (Yanko Zabunov 5, the Burel corners)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in _ROWS or (b.get("levels") or 9) > 4: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        rr = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if rr.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, rr)
        if rr.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, rr)
        if rr.random() < .3 and L > 9:                                # low fence along one yard side
            col = rr.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, col)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # ---- the church lawn: benches looking back at the church
    for x, y, rot in [(1947.0, -83.0, 165), (1949.0, -86.0, 158), (1951.5, -88.5, 152)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # ---- where the wood path starts: a bench under the trees and a bin
    if ok(1977.0, -95.0, ("wood", "grass", "path_unpaved")):
        out.append(("furniture/bench_iron", 1977.0, -95.0, z(1977.0, -95.0), -60, 1.0))
    if ok(1979.5, -97.5, ("wood", "grass", "path_unpaved")):
        out.append(("furniture/bin_steel", 1979.5, -97.5, z(1979.5, -97.5), 0, 1.0))
    return out
