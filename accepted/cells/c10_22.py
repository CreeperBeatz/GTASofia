"""c10_22 — schools and Дом "Надежда" above the 1935-45 house row: worn gravel paths
from the mapped entrances (and the main edge of 113. СУ) out to the pavements, a
desire-line across the yard to the football pitch, and the footpath in front of the
gabled houses. Benches and bike racks only where the map gives a door."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

HOUSES = ["w167325673", "w167325720", "w167325744", "w167325767", "w167325792",
          "w167325823", "w167325834", "w167325840", "w167325848", "w167325863", "w167325883"]
SCHOOL_113 = "w167325202"        # 113. СУ „Сава Филаретов“, no mapped entrance
SCHOOL_HIS = "w167324962"        # Help school, mapped entrance
NADEZHDA = "w167324853"          # Дом „Надежда“, mapped entrance
PITCH = "pitch"
WALK_W = 2.2
DZ = .16              # above every ground module's sheet (areas.py yard patches reach .115)

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06,
       "flowerbed": .06, "parking": .0, "carriageway": .0}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), .06)


def _door(b, off=2.5):
    ring, holes = b["ring"], b.get("holes") or []
    ed = b.get("entrances") or []
    if ed:
        e = ed[0]; p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
        L = math.dist(p, q); t = min(1.0, (e.get("at") or L / 2) / L)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
        if Polygon(ring, holes).contains(Point(x + nx * .5, y + ny * .5)): nx, ny = -nx, -ny
        return x + nx * off, y + ny * off
    e = b.main_edge(); p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; n = e["normal"]
    return mx + n[0] * off, my + n[1] * off


def _nearest(sf, kinds, x, y):
    best, bd = None, 1e18
    for k in kinds:
        g = sf.get(k)
        if g is None or g.is_empty: continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def _walk(m, sf, bx, a, b, w=WALK_W, mat="gravel", dz=DZ, step=2.0):
    g = LineString([a, b]).buffer(w / 2, cap_style=2).intersection(bx)
    if g.is_empty: return
    for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "water", "parking"):
        s = sf.get(k)
        if s is not None and not s.is_empty: g = g.difference(s.buffer(.25))
    if not g.is_empty: m.drape(mat, g, dz, step)


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell); bx = cell_box(cell)
    for bid in (SCHOOL_113, SCHOOL_HIS, NADEZHDA):
        b = D.by_id[bid]; d = _door(b, 2.5)
        t = _nearest(sf, ("pavement", "path_paved"), *d)
        if t and math.dist(d, t) > 3: _walk(m, sf, bx, d, t)
    b = D.by_id[SCHOOL_113]                                   # desire-line to the pitch
    d = _door(b, 2.5); p = _nearest(sf, (PITCH,), *d)
    if p and math.dist(d, p) > 6: _walk(m, sf, bx, d, p, w=1.8)
    front = []
    for bid in HOUSES:
        b = D.by_id[bid]; f = _door(b, 3.0); front.append(f)
        _walk(m, sf, bx, _door(b, .8), f, w=1.6)
    front.sort()
    if len(front) > 1:
        g = LineString(front).buffer(1.1, cap_style=2).intersection(bx)
        for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "parking"):
            s = sf.get(k)
            if s is not None and not s.is_empty: g = g.difference(s.buffer(.25))
        if not g.is_empty: m.drape("gravel", g, DZ, 2.0)


def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if RO.in_lane(x, y, .25):
            q = RO.push_out(x, y, .8)
            if q is None: return None
            x, y = q
        if _cls(sf, x, y) in ("building", "carriageway", "tram_bed", "water", "cut"): return None
        return x, y
    def bench(x, y, rot):
        q = ok(x, y)
        if q: yield "furniture/bench_iron", q[0], q[1], _z(sf, *q), rot, 1.0
    def bin(x, y):
        q = ok(x, y)
        if q: yield "furniture/bin_steel", q[0], q[1], _z(sf, *q), 0.0, 1.0
    def rack(x, y, rot):
        q = ok(x, y)
        if q: yield "furniture/bike_rack", q[0], q[1], _z(sf, *q), rot, 1.0
    for bid, nbench in ((NADEZHDA, 2), (SCHOOL_113, 2), (SCHOOL_HIS, 1)):
        b = D.by_id[bid]; d = _door(b, 3.0)
        t = _nearest(sf, ("pavement", "path_paved"), *d) or d
        nx, ny = -(t[1] - d[1]), (t[0] - d[0]); L = math.hypot(nx, ny) or 1
        nx, ny = nx / L, ny / L
        rot = math.degrees(math.atan2(t[1] - d[1], t[0] - d[0]))
        for s in (1.6, -1.6)[:nbench]:
            yield from bench(d[0] + nx * s + (t[0] - d[0]) * .12, d[1] + ny * s + (t[1] - d[1]) * .12, rot)
        yield from bin(d[0] - nx * 2.4 + (t[0] - d[0]) * .1, d[1] - ny * 2.4 + (t[1] - d[1]) * .1)
        yield from rack(d[0] + nx * 3.2 + (t[0] - d[0]) * .3, d[1] + ny * 3.2 + (t[1] - d[1]) * .3, rot + 90)
    for bid in (HOUSES[3], HOUSES[8]):
        b = D.by_id[bid]; f = _door(b, 4.5)
        t = _nearest(sf, ("pavement", "path_paved"), *f) or f
        yield from bench((f[0] + t[0]) / 2 + 1.2, (f[1] + t[1]) / 2, math.degrees(math.atan2(b["centre"][1] - f[1], b["centre"][0] - f[0])))