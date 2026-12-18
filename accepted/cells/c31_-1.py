"""Krasno Selo, cells c31_-1 (bl. 5Б/5В/5Г, 10/11/12, ОУ "Св. Пимен Зографски"):
the worn gravel in front of the staircase entrances, the clothes lines strung across
the yard gaps between the five-blocks, and the school yard path.

Everything is placed from the real surfaces: yard details only inside yard/grass/bare
ground that is not building / carriageway / pavement / water, entrances from b.edges.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "playground": .06, "pitch": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]

# buildings whose stair entrances get a worn gravel strip in front
_ENT_PATH = ("w167169988", "w167169985", "w45194339", "w65136864", "w65136858", "w65136865")
# buildings with clothes lines in the yard (gap side of the staircase)
_CLOTHES = ("w65136864", "w65136858", "w65136865", "w167169988", "w167169985", "w45194339")
# school yard: worn walk from the west playground to the school door side
_SCHOOL_WALK = [(4462, -1688), (4488, -1696), (4512, -1698), (4538, -1696), (4560, -1686), (4572, -1678)]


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


def _ents(b):
    """world position + outward normal of every mapped staircase entrance"""
    out = []
    ring = b["ring"]; n = len(ring)
    for e in b.get("entrances") or []:
        i = e["edge"] % n
        p0, p1 = ring[i], ring[(i + 1) % n]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 1: continue
        t = min(1.0, (e.get("at") or 0) / L)
        nx, ny = (b["edges"][i] or {}).get("normal", (0, 0))
        out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, nx, ny))
    return out


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- worn gravel in front of the staircase entrances (the short-cut to the door)
    for bid in _ENT_PATH:
        b = D.by_id.get(bid)
        if not b: continue
        pts = [(x + nx * 2.6, y + ny * 2.6) for x, y, nx, ny in _ents(b)]
        if len(pts) < 2: continue
        line = shapely.LineString(pts).buffer(1.15, cap_style=2)
        for part in _polys(line.intersection(free)):
            if part.area > 4: m.drape("gravel", part, .09, 2.0)

    # ---- school yard: the walk the children wear into the ground
    line = shapely.LineString(_SCHOOL_WALK).buffer(1.3, cap_style=2)
    for part in _polys(line.intersection(free)):
        if part.area > 4: m.drape("gravel", part, .09, 2.0)

    # ---- clothes lines across the yard gap beside the staircase
    for bid in _CLOTHES:
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "clothes")
        ents = _ents(b)
        for (x, y, nx, ny) in ents[:2]:
            cx, cy = x + nx * 5.5, y + ny * 5.5                 # out in the yard, beside the door
            px, py = -ny, nx                                     # across the facade
            s = _seg(free, cx - px * 4, cy - py * 4, cx + px * 4, cy + py * 4)
            if s: _clothesline(m, *s, r)


def place(cell):
    sf, free = _site(cell)
    out = []
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want) and not roads.in_lane(x, y, .25)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    def bench(x, y, rot, name="furniture/bench"):
        if ok(x, y, ("yard", "grass", "pavement", "path_paved", "bare")):
            out.append((name, x, y, z(x, y), rot, 1.0))
    def bin_(x, y, rot=0):
        if ok(x, y, ("yard", "grass", "pavement", "path_paved")):
            out.append(("furniture/bin_steel", x, y, z(x, y), rot, 1.0))

    # ---- benches beside the staircase entrances, facing the wall
    CAP = {"w167169988": 2, "w167169985": 3, "w45194339": 2, "w65136864": 1, "w65136858": 1, "w65136865": 1}
    for bid, n in CAP.items():
        b = D.by_id.get(bid)
        if not b: continue
        ents = _ents(b)
        if not ents: continue
        step = max(1, len(ents) // n)
        for (x, y, nx, ny) in ents[::step][:n]:
            bx, by = x + nx * 3.2, y + ny * 3.2
            bench(bx, by, math.degrees(math.atan2(-ny, -nx)))
    # ---- school yard: two benches towards the walk, a bin by the door side
    bench(4484, -1686, 20, "furniture/bench_iron")
    bench(4540, -1692, 350, "furniture/bench_iron")
    bin_(4510, -1697, 40)
    # ---- a bin where the waste containers stand (next to the mapped ones)
    bin_(4479, -1765, 0)
    return out