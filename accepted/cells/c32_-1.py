"""Krasno Selo, cell c32_-1 (bl. 15, 24-28, ДГ №30 Радецки, the school, BMB and the
little shops along Никола Габровски): the worn ring of gravel around the kindergarten
and the school, the gravel in front of blk 28's staircases, clothes lines in the yard
gaps and the one-house garden at the north end.

Everything is placed from the real surfaces: yard details only inside yard/grass/bare
ground that is not building / carriageway / pavement / water, entrances from b.edges.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, roads, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "playground": .06, "pitch": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]

# buildings whose stair entrances get a worn gravel strip in front
_ENT_PATH = ("w45194358",)
# buildings with clothes lines in the yard gap beside the staircase
_CLOTHES = ("w45194358", "w45194335")
# the kindergarten and the school wear a ring of gravel around the building
_RING = ("w1306501746", "w226058934")
# school yard walk (south side, between the building and the street)
_SCHOOL_WALK = [(4620, -1782), (4642, -1785), (4664, -1781)]
# the one house at the north end keeps a tilled bed, a line and a low fence
_house = "m2467918370"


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

    # ---- worn gravel in front of the staircase entrances
    for bid in _ENT_PATH:
        b = D.by_id.get(bid)
        if not b: continue
        pts = [(x + nx * 2.6, y + ny * 2.6) for x, y, nx, ny in _ents(b)]
        if len(pts) < 2: continue
        line = shapely.LineString(pts).buffer(1.15, cap_style=2)
        for part in _polys(line.intersection(free)):
            if part.area > 4: m.drape("gravel", part, .09, 2.0)

    # ---- gravel ring worn around the kindergarten and the school
    for bid in _RING:
        b = D.by_id.get(bid)
        if not b: continue
        p = b.poly()
        ring = p.buffer(4.5).difference(p.buffer(2.2)).intersection(free)
        for part in _polys(ring):
            if part.area > 6: m.drape("gravel", part, .09, 2.0)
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
            cx, cy = x + nx * 5.5, y + ny * 5.5
            px, py = -ny, nx
            s = _seg(free, cx - px * 4, cy - py * 4, cx + px * 4, cy + py * 4)
            if s: _clothesline(m, *s, r)

    # ---- the house at the north end: bed, line, low fence
    b = D.by_id.get(_house)
    if b:
        r = rng(_house, "yard")
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 30]
        if parts:
            yard = max(parts, key=lambda p: p.area)
            c = yard.representative_point()
            mx, my, ang, L = _long_edge(yard)
            if L > 6:
                hx, hy = math.cos(ang) * min(L * .3, 3.0), math.sin(ang) * min(L * .3, 3.0)
                s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
                if s: _clothesline(m, *s, r)
            bed = yard.buffer(-1.5).intersection(sbox(c.x - 2.6, c.y - 2.0, c.x + 2.6, c.y + 2.0))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed, r)
            ex, ey = math.cos(ang) * L * .40, math.sin(ang) * L * .40
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _fence(m, *s, r.choice(_FENCE))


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
    def bike(x, y, rot=90):
        if ok(x, y, ("yard", "grass", "pavement", "path_paved")):
            out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))

    # ---- benches beside blk 28's staircase entrances, facing the wall
    b = D.by_id.get("w45194358")
    if b:
        ents = _ents(b)
        step = max(1, len(ents) // 3)
        for (x, y, nx, ny) in ents[::step][:3]:
            bench(x + nx * 3.2, y + ny * 3.2, math.degrees(math.atan2(-ny, -nx)))
    # ---- kindergarten yard: benches on the south and east side, bin by the door
    bench(4680, -1780, 90, "furniture/bench_iron")
    bench(4708, -1760, 180, "furniture/bench_iron")
    bin_(4690, -1778, 30)
    # ---- school yard: a bench and a bin on the south walk
    bench(4640, -1780, 90)
    bin_(4646, -1783, 0)
    # ---- BMB shop front on Никола Габровски: bench, bin, bike rack on the pavement
    bench(4742.6, -1763.6, 28)
    bin_(4744.3, -1762.6, 110)
    bike(4741.0, -1765.5, 28)
    # ---- the little shops west of the boulevard: bin and bench on the pavement
    bin_(4665.0, -1657.0, 90)
    bench(4664.0, -1655.5, 0, "furniture/bench_iron")
    bin_(4674.0, -1670.0, 90)
    return out