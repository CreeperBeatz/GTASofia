"""c11_22 — bul. Тодор Александров: the grass square north of the boulevard gets its
missing bones (paved ring walk with four spokes, a planted middle with a fountain,
benches and bins round it), a gravel walk from the ГДПБЗН door to the pavement, and
the small stuff a supermarket entrance needs: bins, bike racks, bollards at the square
edge. The square is пл. Юрий Захарчук - bare lawn on the map, so nothing invented."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CIVIC = "w167325097"             # ГДПБЗН, 7 storeys south of the boulevard
LIDL = "w991560020"
SQUARE = (470.0, 2962.0)         # middle of the bare lawn north of the boulevard
FENCE = (470.0, 2948.8)          # the mapped barrier=fence line (420,2955)-(546,2928) crosses the
                                 # square here: the south walk ends at it, where the gate belongs
RING_R, RING_W = 10.5, 2.6       # paved ring walk
BED_R = 4.0                      # planted middle
DZ_PAVE = .15         # above the yard grass_dry patches (areas.py reaches .115), 2 cm clear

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


def _cut(sf, bx, g):
    g = g.intersection(bx)
    for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "water", "parking", "pitch"):
        s = sf.get(k)
        if s is not None and not s.is_empty: g = g.difference(s.buffer(.25))
    return g


def build(cell, m, lod):
    sf = surfaces(cell); bx = cell_box(cell)
    step = 2.0 if lod == 0 else 8.0
    cx, cy = SQUARE
    ring = Point(cx, cy).buffer(RING_R, resolution=32).difference(Point(cx, cy).buffer(RING_R - RING_W, resolution=32))
    parts = [ring]                                                 # ring + spokes in one union: no two sheets in the same plane
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        sx, sy = cx + math.cos(a) * (RING_R - .5), cy + math.sin(a) * (RING_R - .5)
        t = FENCE if ang == 270 else _nearest(sf, ("pavement", "path_paved"), cx + math.cos(a) * 24, cy + math.sin(a) * 24)
        if t: parts.append(LineString([(sx, sy), t]).buffer(1.3, cap_style=2))
    g = _cut(sf, bx, shapely.union_all(parts))
    if not g.is_empty: m.drape("paving", g, DZ_PAVE, step)
    if lod == 0:
        bed = Point(cx, cy).buffer(BED_R, resolution=24)
        g = _cut(sf, bx, bed)
        if not g.is_empty: m.drape("soil", g, .16, 2.0)
        rim = bed.difference(Point(cx, cy).buffer(BED_R - .6, resolution=24))
        g = _cut(sf, bx, rim)
        if not g.is_empty: m.drape("stone", g, .18, 2.0)
    b = D.by_id[CIVIC]; d = _door(b, 2.5)
    t = _nearest(sf, ("pavement", "path_paved"), *d)
    if t and math.dist(d, t) > 3:
        g = _cut(sf, bx, LineString([d, t]).buffer(1.1, cap_style=2))
        if not g.is_empty: m.drape("gravel", g, .16, 2.0)


def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if RO.in_lane(x, y, .25):
            q = RO.push_out(x, y, .8)
            if q is None: return None
            x, y = q
        if _cls(sf, x, y) in ("building", "carriageway", "tram_bed", "water", "cut"): return None
        return x, y
    cx, cy = SQUARE
    q = ok(cx, cy)
    if q: yield "furniture/fountain", q[0], q[1], float(ground(cx, cy)) + .17, 0.0, 1.0
    for i in range(8):                                          # benches round the bed, facing it
        a = math.radians(i * 45 + 22.5)
        x, y = cx + math.cos(a) * 12.5, cy + math.sin(a) * 12.5
        q = ok(x, y)
        if q: yield "furniture/bench_iron", q[0], q[1], _z(sf, *q), math.degrees(math.atan2(cy - y, cx - x)), 1.0
    for i in range(4):                                          # bins where the spokes meet the ring
        a = math.radians(i * 90)
        x, y = cx + math.cos(a) * 12.5, cy + math.sin(a) * 12.5
        x, y = x + math.cos(a + math.pi / 2) * 2.2, y + math.sin(a + math.pi / 2) * 2.2
        q = ok(x, y)
        if q: yield "furniture/bin_steel", q[0], q[1], _z(sf, *q), 0.0, 1.0
    x, y = cx - 2.0, cy - 11.5                                  # drinking fountain at the south spoke
    q = ok(x, y)
    if q: yield "furniture/drinking_fountain", q[0], q[1], _z(sf, *q), 180.0, 1.0
    for i in range(5):                                          # bollards along the square's south edge
        x, y = 432 + i * 19, 2926.0
        if _cls(sf, x, y) in ("grass", "yard"):
            q = ok(x, y)
            if q: yield "furniture/bollard", q[0], q[1], _z(sf, *q), 0.0, 1.0
    b = D.by_id[LIDL]; d = _door(b, 3.0)                        # supermarket entrance: bins, racks
    for s, n in ((-2.5, "furniture/bike_rack"), (2.5, "furniture/bike_rack")):
        q = ok(d[0] + s, d[1] - 1.5)
        if q: yield n, q[0], q[1], _z(sf, *q), 90.0, 1.0
    q = ok(d[0] + 5.0, d[1] - 1.5)
    if q: yield "furniture/bin_steel", q[0], q[1], _z(sf, *q), 0.0, 1.0
    b = D.by_id[CIVIC]; d = _door(b, 3.5)                       # civic entrance: bench + bin + rack
    t = _nearest(sf, ("pavement", "path_paved"), *d) or d
    rot = math.degrees(math.atan2(t[1] - d[1], t[0] - d[0]))
    q = ok(d[0] + 2.0, d[1] - 1.0)
    if q: yield "furniture/bench_iron", q[0], q[1], _z(sf, *q), rot, 1.0
    q = ok(d[0] - 2.0, d[1] + 1.0)
    if q: yield "furniture/bin_steel", q[0], q[1], _z(sf, *q), 0.0, 1.0
    q = ok(d[0] + 1.0, d[1] + 2.5)
    if q: yield "furniture/bike_rack", q[0], q[1], _z(sf, *q), rot + 90, 1.0