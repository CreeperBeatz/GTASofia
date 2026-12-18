"""c11_21 — the Илинден workers' quarter (1939-45): worn gravel desire-lines from the
co-op block doors to the pavements, a footpath along the row of 1935-45 gabled houses,
and the three little playgrounds the map marks between blocks 15-19 (sand + equipment).
No mapped benches/bins here, so the few we place sit beside the block entrances."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

BLOCKS = ["w167325153", "w167325193", "w167325366", "w167325354", "w167325349", "w167325340", "w167325329"]
HOUSES = ["w167325519", "w167325543", "w167325554", "w167325564", "w167325578",
          "w167325580", "w167325592", "w167325599", "w167325604", "w167325631"]
PLAY_R = 7.0          # radius of the sand sheet under each playground
WALK_W = 2.2          # width of the worn gravel desire-lines
DZ = .16              # worn gravel above every ground module's sheet (areas.py yard patches reach .115)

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
    """Door point `off` metres out from the wall, at the mapped entrance or the main edge."""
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
    """A worn strip from a to b, cut off where the mapped ground (roads, pavements,
    buildings) takes over, so nothing ever lies in the same plane as it."""
    g = LineString([a, b]).buffer(w / 2, cap_style=2)
    g = g.intersection(bx)
    if g.is_empty: return
    for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "water", "parking"):
        s = sf.get(k)
        if s is not None and not s.is_empty: g = g.difference(s.buffer(.25))
    if not g.is_empty: m.drape(mat, g, dz, step)


def build(cell, m, lod):
    if lod > 1: return                       # far away: the worn paths are not worth triangles
    sf = surfaces(cell); bx = cell_box(cell)
    for bid in BLOCKS:
        b = D.by_id[bid]; d = _door(b, 2.0)
        t = _nearest(sf, ("pavement", "path_paved"), *d)
        if t and math.dist(d, t) > 3: _walk(m, sf, bx, d, t)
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
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        sand = Point(x, y).buffer(PLAY_R, resolution=24).intersection(bx)
        for k in ("building", "carriageway", "pavement", "path_paved", "parking"):
            s = sf.get(k)
            if s is not None and not s.is_empty: sand = sand.difference(s.buffer(.25))
        if not sand.is_empty: m.drape("sand", sand, DZ + .02, 2.0)
        t = _nearest(sf, ("pavement", "path_paved"), x, y)
        if t and math.dist((x, y), t) > 4: _walk(m, sf, bx, (x, y), t, w=1.8)


def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if RO.in_lane(x, y, .25): 
            q = RO.push_out(x, y, .8)
            if q is None: return None
            x, y = q
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", "tram_bed", "water", "cut"): return None
        return x, y
    def bench(x, y, rot):
        q = ok(x, y)
        if q: yield "furniture/bench_iron", q[0], q[1], _z(sf, *q), rot, 1.0
    def bin(x, y):
        q = ok(x, y)
        if q: yield "furniture/bin_steel", q[0], q[1], _z(sf, *q), 0.0, 1.0
    for bid in BLOCKS:
        b = D.by_id[bid]; d = _door(b, 2.0)
        t = _nearest(sf, ("pavement", "path_paved"), *d)
        if not t: continue
        px, py = d[0] + (t[0] - d[0]) * .55, d[1] + (t[1] - d[1]) * .55
        nx, ny = -(t[1] - d[1]), (t[0] - d[0]); L = math.hypot(nx, ny) or 1
        nx, ny = nx / L * 1.1, ny / L * 1.1
        rot = math.degrees(math.atan2(t[1] - py, t[0] - px))
        yield from bench(px + nx, py + ny, rot)
        yield from bin(px - nx * 2.2, py - ny * 2.2)
    names = ["swing", "slide", "climbing_frame", "seesaw", "spring_rider"]
    offs = [(3.0, 1.0), (-3.5, 2.0), (1.0, -4.0), (-2.0, -3.5), (4.0, -2.0)]
    for i, p in enumerate(D.points.get("playground", [])):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]; r = rng("c11_21", "play", i)
        for n, (dx, dy) in zip(names, offs):
            xx, yy = x + dx + r.uniform(-.6, .6), y + dy + r.uniform(-.6, .6)
            q = ok(xx, yy)
            if q: yield "furniture/" + n, q[0], q[1], _z(sf, *q), r.uniform(0, 360), 1.0
        for ang in (30, 150):
            a = math.radians(ang)
            yield from bench(x + math.cos(a) * 8.5, y + math.sin(a) * 8.5, math.degrees(math.atan2(y - (y + math.sin(a) * 8.5), x - (x + math.cos(a) * 8.5))))
    for bid in (HOUSES[2], HOUSES[7]):                       # one bench where two rows nearly meet
        b = D.by_id[bid]; f = _door(b, 4.5)
        t = _nearest(sf, ("pavement", "path_paved"), *f) or f
        yield from bench((f[0] + t[0]) / 2, (f[1] + t[1]) / 2, math.degrees(math.atan2(b["centre"][1] - f[1], b["centre"][0] - f[0])))