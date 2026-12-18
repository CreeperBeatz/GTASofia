"""c54_07 - the airport-side work yard off Поручик Неделчо Бончев (SPZ Slatina east).

What a person here knows: the service road between the old houses and the yard buildings
is unpaved at the edges; doors open onto worn gravel forecourts, not onto pavement; the
post office (IN TIME) and the 3-fl workshop keep their waste containers in a row by the
road; the bus stop on the boulevard gets a bench and a bin on the pavement.
This file lays those worn surfaces (gravel pads, dirt paths, door patches) on the terrain
and places the small yard furniture. Nothing in the traffic lanes, nothing floating.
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


def _apron(b, depth, outward=.25):
    """Rectangle just outside a road-facing wall, to be clipped to open ground."""
    es = [e for e in b.edges if e.get("road") and e["party"] < .5]
    if not es: return None, None
    e = min(es, key=lambda e: e.get("road_dist", 99))
    p, q = _edge_wall(b, e); n = e["normal"]
    poly = Polygon([_offset(p, n, outward), _offset(q, n, outward),
                    _offset(q, n, outward + depth), _offset(p, n, outward + depth)])
    return poly, e


def _road_dir(cell, x, y):
    """angle (deg) of the nearest drivable road line at (x, y)"""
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
    r = rng(cell, "yard")
    if allowed is None: return
    # ---- worn gravel forecourts at the doors of the yard buildings
    for bid, depth in (("w160217642", 3.0), ("m2913519881", 2.5), ("w221456322", 2.5),
                       ("m2907719891", 2.0), ("m2910419891", 2.0), ("m2908119907", 2.0)):
        b = D.by_id[bid]
        poly, e = _apron(b, depth)
        if poly is None: continue
        g = poly.intersection(allowed)
        if g.is_empty or g.area < 2: continue
        m.drape("gravel", g, .02, step=2)
        # worn dirt at the door itself and along the wall base
        p, q = _edge_wall(b, e); n = e["normal"]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        door = _offset(mid, n, .8)
        m.drape("soil", Point(*door).buffer(r.uniform(1.4, 2.2), 12), .02, step=2)
        m.drape("soil", LineString([p, q]).buffer(.45, cap_style=2).intersection(allowed), .02, step=2)
        # worn track from the door out to the service road
        rd = e.get("road_dist", 6)
        end = _offset(mid, n, max(rd - .5, depth + .5))
        m.drape("soil", LineString([door, end]).buffer(.8, cap_style=2).intersection(allowed), .02, step=2)
    # ---- a dirt track linking the old houses to the service road
    m.drape("soil", LineString([(9077, -106), (9079, -101), (9081, -97), (9080, -92)]).buffer(.9, cap_style=2).intersection(allowed), .02, step=2)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in (
            # waste-container row by the post office, along the service road
            ("furniture/container", 9078.8, -69.4, -78),
            ("furniture/container_green", 9080.2, -71.0, -76),
            ("furniture/container", 9079.4, -72.6, -80),
            # bus stop on the boulevard: bench and a bin on the pavement
            ("furniture/bench", 9074.0, -26.0, 0),
            ("furniture/bin_steel", 9075.5, -25.5, 0),
            # electric cabinet at the parking by the workshop
            ("furniture/cabinet", 9127.5, -141.5, 20)):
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
