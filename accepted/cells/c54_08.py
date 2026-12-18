"""c54_08 - the junction of бул. Брюксел (on its bridge) with the service yard behind the
shops of бул. Христофор Колумб 56 and the Interlogistica warehouse.

What belongs here and the generic modules leave empty: a gravel forecourt and a worn dirt
door-path in front of the two-storey shop row, a dirt footpath from the parking to the
shops, a gravel pad with the warehouse's waste-container row on its back side, and a bench
with a bin at the bus stop on the pavement east of the parking.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking", "pavement", "path_paved")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _edge_wall(b, e):
    i = e["i"]; return b.ring[i], b.ring[(i + 1) % len(b.ring)]


def _offset(p, n, d):
    return (p[0] + n[0] * d, p[1] + n[1] * d)


def _road_dir(cell, x, y):
    best, bd = None, 1e18
    for r in D.roads:
        if r["kind"] not in ("primary", "secondary", "tertiary", "service", "residential") or len(r["pts"]) < 2: continue
        g = LineString(r["pts"]); d = g.distance(Point(x, y))
        if d < bd: bd, best = d, g
    if best is None: return 0.0
    s = best.project(nearest_points(Point(x, y), best)[1])
    a, b2 = best.interpolate(max(0, s - .5)), best.interpolate(min(best.length, s + .5))
    return math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    allowed = shapely.union_all([sf[k] for k in _OPEN if k in sf]) if any(k in sf for k in _OPEN) else None
    if allowed is None: return
    r = rng(cell, "yard")
    # ---- shop row (Колумб 56): gravel forecourt on the service side, worn door path
    b = D.by_id["w364253005"]
    e = min([e for e in b.edges if e.get("road") and e["party"] < .5], key=lambda e: e.get("road_dist", 99))
    p, q = _edge_wall(b, e); n = e["normal"]
    fore = Polygon([_offset(p, n, .25), _offset(q, n, .25), _offset(q, n, 3.0), _offset(p, n, 3.0)])
    g = fore.intersection(allowed)
    if not g.is_empty and g.area > 2: m.drape("gravel", g, .02, step=2)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    door = _offset(mid, n, .9)
    m.drape("soil", Point(*door).buffer(1.6, 12).intersection(allowed), .02, step=2)
    m.drape("soil", LineString([(9105, 39), (9106.2, 41.2), door]).buffer(.8, cap_style=2).intersection(allowed), .02, step=2)
    # ---- warehouse (Interlogistica): gravel pad for the container row on its back side
    pad = Point(9193.0, 159.5).buffer(4.0, 16)
    m.drape("gravel", pad.intersection(allowed), .02, step=2)
    m.drape("soil", Point(9193.0, 159.5).buffer(1.5, 12).intersection(allowed), .02, step=2)
    # ---- worn footpath from the parking apron down to the shop door
    m.drape("soil", LineString([(9110, 120), (9111, 95), (9109, 70), (9107.6, 52), door]).buffer(.7, cap_style=2).intersection(allowed), .02, step=2)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in (
            # container row behind the warehouse
            ("furniture/container", 9192.0, 157.0, -101),
            ("furniture/container", 9193.4, 159.6, -101),
            ("furniture/container_green", 9194.6, 162.0, -104),
            # bus stop on the pavement east of the parking
            ("furniture/bench", 9111.5, 90.0, 0),
            ("furniture/bin_steel", 9112.6, 89.2, 0),
            # bin at the shop row
            ("furniture/bin_steel", 9107.3, 41.9, 0)):
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None:
            q = R.push_out(x, y, .55)
            if q is None: continue
            x, y = q; c = _cls(sf, x, y)
            if c in _BLOCK or c is None: continue
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        if name.endswith(("bench", "bin_steel")):
            rot = _road_dir(cell, x, y) + 90 + r.uniform(-6, 6)
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        yield name, x, y, z, rot, 1.0
