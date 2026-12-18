"""c57_-15 (Горубляне север, the Самоковско шосе side): the Melexis works behind their fence,
a row of low shops on the highway, small 1990s-2010s houses on Роса / Пролет and a garage
or two. Filled here: worn truck tracks and a container group at the works, benches, bins and
bike racks at the shop row, yard life (beds, clothes lines, fences) behind the houses, and a
fenced sand box in the yard of the small school on Самоковско шосе 17.
Nothing in traffic lanes, nothing inside the buildings, heights from ground(x, y)."""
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
    sf = _sf(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(_SOFT).difference(U(_BLOCK + _PAVE)).intersection(cell_box(cell))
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
    return float(ground(x, y)) + (.13 if c in _PAVE else .06 if c in _SOFT else .02)


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _seg(free, x0, y0, x1, y1):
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


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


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
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, cz - ln / 2 - .05),
              (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _wire_fence(m, x0, y0, x1, y1, color, r):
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
    if r.random() < .5:
        t = r.uniform(.25, .75)
        m.box("wood", (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, ground(x0, y0) + h * .55),
              (min(L * .3, 2.4), .04, .5), rot=a, color=color)


def build(cell, m, lod):
    if lod > 0:
        return
    sf, free = _site(cell)

    # ---- the Melexis works: worn truck tracks from the gate to the doors, gravel apron
    works = D.by_id["w167326636"]
    g = works.poly().buffer(3.0).intersection(free).difference(works.poly().buffer(.15))
    parts = [p for p in _polys(g) if p.area > 10]
    if parts:
        m.drape("gravel", shapely.union_all(parts), .07, 2.0)
    for tgt in [(9680, -4520), (9672, -4540), (9662, -4560)]:
        s = _seg(free, 9680, -4500, *tgt)
        if s:
            m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(1.8), .07, 2.0)

    # ---- worn gravel around the garage / shed on Пролет, where everybody drives
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages", "shed", "warehouse", "utility", "service"):
            continue
        r = rng(b.id, "apron")
        g = b.poly().buffer(2.6).intersection(free).difference(b.poly().buffer(.15))
        parts = [p for p in _polys(g) if p.area > 8]
        if parts:
            m.drape("gravel", shapely.union_all(parts), .07, 2.0)
            if r.random() < .6:                                        # a tyre offcut or a crate by the door
                p = min(parts, key=lambda p: b.poly().distance(p.representative_point())).representative_point()
                z = float(ground(p.x, p.y))
                if r.random() < .5:
                    m.tube("rubber", [(p.x, p.y, z + .02), (p.x, p.y, z + .30)], .34, 8, "#26282a")
                else:
                    m.box("wood", (p.x, p.y, z + .25), (.9, .5, .5), rot=r.uniform(0, 180), color="#7d6046")

    # ---- shop row on the highway: a worn apron where people park and wait
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "retail":
            continue
        r = rng(b.id, "apron")
        g = b.poly().buffer(2.8).intersection(free.union(sf.get("pavement") or shapely.Polygon()))
        parts = [p for p in _polys(g) if p.area > 8]
        if parts:
            m.drape("gravel", shapely.union_all(parts), .08, 2.0)

    # ---- yard life behind the houses on Роса / Пролет
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "apartment") or (b.get("levels") or 9) > 3:
            continue
        if b["id"] == "w175961459":
            continue                                                 # the school gets its own yard below
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts:
            continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        bx0, by0, bx1, by1 = yard.bounds
        c = yard.representative_point()
        if r.random() < .5:
            s = _seg(free, bx0 + (bx1 - bx0) * .1, by0 + (by1 - by0) * .3,
                     bx0 + (bx1 - bx0) * .9, by0 + (by1 - by0) * .7)
            if s:
                _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                m.drape("soil", bed, .09, 2.0)
                for _ in range(r.randint(1, 2)):
                    pt = bed.representative_point()
                    kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08),
                            rot=r.uniform(0, 360), scale=r.uniform(.35, .5))
        if r.random() < .3:
            s = _seg(free, (bx0 + bx1) / 2 - (bx1 - bx0) * .4, (by0 + by1) / 2 - (by1 - by0) * .4,
                     (bx0 + bx1) / 2 + (bx1 - bx0) * .4, (by0 + by1) / 2 + (by1 - by0) * .4)
            if s:
                _wire_fence(m, *s, r.choice(_FENCE), r)

    # ---- the small school on Самоковско шосе 17: fenced sand box in its yard
    sch = D.by_id["w175961459"]
    zone = sch.poly().buffer(9).intersection(free)
    parts = [p for p in _polys(zone) if p.area > 60]
    if parts:
        yard = max(parts, key=lambda p: p.area)
        c = yard.representative_point()
        sand = yard.buffer(-2.0).intersection(sbox(c.x - 3.5, c.y - 2.5, c.x + 3.5, c.y + 2.5))
        if not sand.is_empty and sand.area > 20:
            m.drape("sand", sand, .10, 2.0)
            r = rng("w175961459", "play")
            x0, y0, x1, y1 = sand.bounds
            for (a0, a1) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
                _wire_fence(m, *a0, *a1, "#c8b48a", r)


def place(cell):
    sf, free = _site(cell)
    out = []
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "water", "cut", "carriageway", "tram_bed", "parking") or R.in_lane(x, y, margin=.4):
            return False
        return want is None or c in want
    # bins and a bike rack at the shop row on the highway
    for x, y, rot in [(9749, -4467, 55), (9790, -4554, 55)]:
        if ok(x, y, ("pavement", "path_paved", "grass", "yard")):
            out.append(("furniture/bin_steel", x, y, _z(sf, x, y), rot, 1.0))
    for x, y, rot in [(9755, -4466, 55), (9784, -4559, 55)]:
        if ok(x, y, ("pavement", "path_paved", "grass", "yard")):
            out.append(("furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0))
    # benches by the shops and in the school yard
    for x, y, rot in [(9744, -4471, 235), (9793, -4553, 235)]:
        if ok(x, y, ("pavement", "path_paved", "grass", "yard")):
            out.append(("furniture/bench", x, y, _z(sf, x, y), rot, 1.0))
    # container group at the works gate
    for x, y, rot in [(9671, -4458, 215), (9675, -4465, 215)]:
        if ok(x, y, ("yard", "industrial", "grass", "bare")):
            out.append(("furniture/container", x, y, _z(sf, x, y), rot, 1.0))
    return out