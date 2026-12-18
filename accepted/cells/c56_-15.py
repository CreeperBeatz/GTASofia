"""c56_-15 (Горубляне север, warehouse strip along Инж. Георги Белов): five big sheds and
warehouses behind a gate, three old village houses that stayed. The generic modules draw the
halls; what they leave empty is the yard: gravel aprons in front of the doors, truck ruts
worn between the halls and to the gate, a waste container group by the big warehouse.
Nothing in traffic lanes, nothing inside the buildings, heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_PAVE = ("pavement", "path_paved", "path_unpaved")
_SOFT = ("grass", "wood", "yard", "flowerbed", "bare", "industrial", "parking")
_cache = {}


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


def build(cell, m, lod):
    if lod > 0:
        return
    sf, free = _site(cell)
    halls = [b for b in D.in_cell("buildings", cell)
             if b.get("kind") in ("warehouse", "industrial", "utility", "service")]

    # ---- gravel aprons in front of the doors, ruts between the halls
    for b in halls:
        r = rng(b.id, "apron")
        g = b.poly().buffer(3.2).intersection(free).difference(b.poly().buffer(.15))
        parts = [p for p in _polys(g) if p.area > 10]
        if parts:
            m.drape("gravel", shapely.union_all(parts), .07, 2.0)
    for i, b in enumerate(halls):
        r = rng(b.id, "rut")
        for c in halls[i + 1:i + 4]:
            if math.dist(b.centre, c.centre) < 70 and r.random() < .6:
                s = _seg(free, *b.centre, *c.centre)
                if s:
                    m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(1.6), .07, 2.0)
    # worn track from the gate to the big warehouse and along the row
    gate = (9414, -4448)
    for tgt in [(9448, -4446), (9446, -4460), (9461, -4477)]:
        s = _seg(free, gate[0] + 2, gate[1] + 2, *tgt)
        if s:
            m.drape("gravel", shapely.LineString([(s[0], s[1]), (s[2], s[3])]).buffer(1.8), .07, 2.0)

    # ---- the three old houses keep a little yard: a bed and a wood pile
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes") or (b.get("levels") or 9) > 2:
            continue
        zone = b.poly().buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40]
        if not parts:
            continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        if r.random() < .6:
            bed = yard.buffer(-1.6).intersection(shapely.box(c.x - 2.5, c.y - 1.8, c.x + 2.5, c.y + 1.8))
            if not bed.is_empty and bed.area > 10:
                m.drape("soil", bed, .09, 2.0)
        if r.random() < .5:
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = math.atan2(c.y - ext[1], c.x - ext[0])
            wx, wy = ext[0] + (c.x - ext[0]) * .18, ext[1] + (c.y - ext[1]) * .18
            corners = [(wx + math.cos(fa) * u - math.sin(fa) * v, wy + math.sin(fa) * u + math.cos(fa) * v)
                       for u in (-.62, .62) for v in (-.4, .4)]
            if all(free.contains(Point(*q)) for q in corners):
                z = float(ground(wx, wy))
                m.box("wood", (wx, wy, z + .3), (1.15, .7, .6), rot=fa, color="#7d6046")


def place(cell):
    sf, free = _site(cell)
    out = []
    def ok(x, y):
        c = _cls(sf, x, y)
        return c is not None and c not in ("building", "water", "cut", "carriageway", "tram_bed", "parking") \
            and not R.in_lane(x, y, margin=.4)
    # container group by the big warehouse doors, one bin by the gate
    for x, y, rot in [(9444, -4463, 65), (9449, -4458, 65), (9438, -4460, 65)]:
        if ok(x, y):
            out.append(("furniture/container", x, y, _z(sf, x, y), rot, 1.0))
    if ok(9417, -4445):
        out.append(("furniture/bin_steel", 9417, -4445, _z(sf, 9417, -4445), 0, 1.0))
    return out