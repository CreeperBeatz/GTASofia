"""c57_-14 (Горубляне север: Пролет / Обреща / Роса + corners of Самоковско шосе and
Инж. Георги Белов). An old village half-swallowed by the road: 1-3 floor houses with
yards and garage sheds behind them, small 1960-70s co-op blocks on Пролет, and a dusty
industrial fringe (warehouses, car repair, a restaurant) around the Белов / шосе junction.

What the generic modules leave empty, filled here (lod 0 only):
- worn gravel aprons and ruts around the garages and sheds, where everybody drives;
- yard life of the village houses: clothes lines, tilled beds, wood piles, low fences;
- a couple of benches and bins by the junction and the bus stop, waste containers
  by the warehouse cluster.
Nothing in traffic lanes (R.in_lane) or inside buildings; heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
import ks.roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_PAVE = ("pavement", "path_paved", "path_unpaved")
_SOFT = ("grass", "wood", "yard", "flowerbed", "bare", "industrial", "parking")
_cache = {}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]


def _sf(cell):
    if cell not in _cache:
        sf = surfaces(cell)
        for g in sf.values():
            shapely.prepare(g)
        _cache[cell] = sf
    return _cache[cell]


def _site(cell):
    """free = ground everything may stand on: yard / grass / bare / industrial, minus roads,
    pavements and buildings, clipped to the cell."""
    sf = _sf(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + _PAVE)
    free = U(_SOFT).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    for k in _BLOCK + _PAVE + _SOFT:
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    dz = .13 if c in _PAVE else .06 if c in _SOFT else .02
    return float(ground(x, y)) + dz


def _free(sf, x, y, margin=.5):
    c = _cls(sf, x, y)
    if c in ("building", "water", "cut", "carriageway", "tram_bed", "parking"):
        return False
    return not R.in_lane(x, y, margin=margin)


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _seg(free, x0, y0, x1, y1):
    """the segment if every sampled point stands on free ground, else a shorter centred piece."""
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.7, .45):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04),
          (math.hypot(x1 - x0, y1 - y0), .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35),
                       y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3),
              (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty:
            continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08),
                rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _wire_fence(m, x0, y0, x1, y1, color, r):
    """low garden fence: steel posts every 2.4 m, two strands of wire, a plank or two"""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2.0:
        return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "metal_dark", .06)
    for vv in (h - .08, h * .55):
        m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, ground((x0 + x1) / 2, (y0 + y1) / 2) + vv),
              (L, .02, .02), rot=a)
    if r.random() < .5:                                                # a sheet of old plank here and there
        t = r.uniform(.25, .75)
        m.box("wood", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, ground(x0, y0) + h * .55),
              (min(L * .3, 2.4), .04, .5), rot=a, color=color)


def _apron(m, b, free, r):
    """worn gravel apron on the free side(s) of a garage / shed / warehouse: everybody
    drives up to the door, so the ground there is dust and gravel, not grass"""
    g = b.poly().buffer(2.6).intersection(free)
    g = g.difference(b.poly().buffer(.15))
    parts = [p for p in _polys(g) if p.area > 8]
    if not parts:
        return
    apron = shapely.union_all(parts)
    m.drape("gravel", apron, .07, 2.0)
    if r.random() < .6:                                                # a tyre offcut or a crate by the door
        ext = min(_polys(apron), key=lambda p: b.poly().distance(p.representative_point()))
        p = ext.representative_point()
        z = float(ground(p.x, p.y))
        if r.random() < .5:
            m.tube("rubber", [(p.x, p.y, z + .02), (p.x, p.y, z + .30)], .34, 8, "#26282a")
        else:
            m.box("wood", (p.x, p.y, z + .25), (.9, .5, .5), rot=r.uniform(0, 180), color="#7d6046")


def build(cell, m, lod):
    if lod > 0:
        return
    sf, free = _site(cell)

    # ---- worn gravel around every garage / shed / warehouse, ruts between the rows
    gar = [b for b in D.in_cell("buildings", cell)
           if b.get("kind") in ("garage", "garages", "shed", "warehouse", "utility", "service", "industrial")]
    for b in gar:
        r = rng(b.id, "apron")
        _apron(m, b, free, r)
    # worn paths linking neighbouring garages / sheds to each other
    for i, b in enumerate(gar):
        r = rng(b.id, "rut")
        for c in gar[i + 1:i + 4]:
            if math.dist(b.centre, c.centre) < 45 and r.random() < .5:
                s = _seg(free, *b.centre, *c.centre)
                if s:
                    m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(1.1), .07, 2.0)

    # ---- yard life behind and beside the village houses
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3:
            continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts:
            continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        if r.random() < .5:                                            # clothes line along the yard
            bx0, by0, bx1, by1 = yard.bounds
            s = _seg(free, bx0 + (bx1 - bx0) * .1, by0 + (by1 - by0) * .3,
                     bx0 + (bx1 - bx0) * .9, by0 + (by1 - by0) * .7)
            if s:
                _clothesline(m, *s, r)
        if r.random() < .45:                                           # one tilled bed
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                            # wood pile at the yard edge
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = math.atan2(c.y - ext[1], c.x - ext[0])
            wx, wy = ext[0] + (c.x - ext[0]) * .18, ext[1] + (c.y - ext[1]) * .18
            corners = [(wx + math.cos(fa) * u - math.sin(fa) * v, wy + math.sin(fa) * u + math.cos(fa) * v)
                       for u in (-.62, .62) for v in (-.4, .4)]
            if all(free.contains(Point(*q)) for q in corners):
                _woodpile(m, wx, wy, fa, r)
        if r.random() < .3:                                            # low wire fence along one yard side
            x0, y0, x1, y1 = yard.bounds
            s = _seg(free, (x0 + x1) / 2 - (x1 - x0) * .4, (y0 + y1) / 2 - (y1 - y0) * .4,
                     (x0 + x1) / 2 + (x1 - x0) * .4, (y0 + y1) / 2 + (y1 - y0) * .4)
            if s:
                _wire_fence(m, *s, r.choice(_FENCE), r)


def place(cell):
    sf, free = _site(cell)
    out = []
    def ok(x, y):
        return _free(sf, x, y, margin=.4)
    # benches and a bin at the Инж. Белов / Самоковско шосе corner and by the bus stop
    for x, y, rot in [(9637, -4309, 115), (9644, -4315, 295)]:
        if ok(x, y):
            out.append(("furniture/bench", x, y, _z(sf, x, y), rot, 1.0))
    for x, y in [(9636, -4297), (9662, -4363)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, _z(sf, x, y), 0, 1.0))
    # waste containers by the warehouse cluster on Обреща / шосе 1
    for x, y, rot in [(9688, -4248.5, 30), (9692, -4256, 30)]:
        if ok(x, y):
            out.append(("furniture/container", x, y, _z(sf, x, y), rot, 1.0))
    return out