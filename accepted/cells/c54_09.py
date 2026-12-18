"""c54_09 - the office street on бул. Христофор Колумб / бул. Брюксел by the airport:
office 41, the car-sales block 43, office 46 (Eurohold/Euroins) and the 15-floor hotel.

What belongs here: gravel forecourts and worn door paths where the offices and the car
hall meet the service roads, a worn track from the pavement crossing to the office 46
door, a bench and a bin by the bus stop, a bike rack at the office 41 entrance.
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


def _forecourt(m, bid, roads_names, depth, r, allowed):
    """Gravel forecourt on the longest street-facing wall of a building."""
    b = D.by_id[bid]
    es = [e for e in b.edges if e.get("road") and e["party"] < .5 and (not roads_names or e["road"] in roads_names)]
    if not es: return None
    e = max(es, key=lambda e: e["len"])
    p, q = _edge_wall(b, e); n = e["normal"]
    poly = Polygon([_offset(p, n, .25), _offset(q, n, .25), _offset(q, n, depth), _offset(p, n, depth)])
    g = poly.intersection(allowed)
    if g.is_empty or g.area < 2: return None
    m.drape("gravel", g, .02, step=2)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    door = _offset(mid, n, .9)
    m.drape("soil", Point(*door).buffer(r.uniform(1.3, 2.0), 12).intersection(allowed), .02, step=2)
    return door


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    allowed = shapely.union_all([sf[k] for k in _OPEN if k in sf]) if any(k in sf for k in _OPEN) else None
    if allowed is None: return
    r = rng(cell, "yard")
    # car-sales hall 43: forecourt and worn door path along the service front
    _forecourt(m, "w364253427", None, 3.5, r, allowed)
    b = D.by_id["w364253427"]
    e = max([e for e in b.edges if e.get("road") and e["party"] < .5 and e["road"] == "service"], key=lambda e: e["len"])
    p, q = _edge_wall(b, e); n = e["normal"]
    a1 = _offset(p, n, 1.6); a2 = _offset(q, n, 1.6)
    m.drape("soil", LineString([a1, a2]).buffer(.6, cap_style=2).intersection(allowed), .02, step=2)
    # office 41 (Колумб 41): forecourt on the boulevard side
    _forecourt(m, "w364253426", ("бул. Христофор Колумб",), 3.0, r, allowed)
    # office 46 (Eurohold): forecourt and worn track to its door on the service side
    d = _forecourt(m, "w364253428", ("service",), 3.0, r, allowed)
    if d:
        m.drape("soil", LineString([d, (9143.0, 390.5)]).buffer(.7, cap_style=2).intersection(allowed), .02, step=2)
    # worn track from the pavement crossing (9146,226) to the office 41 forecourt
    m.drape("soil", LineString([(9146, 226), (9140, 224), (9133, 222.5)]).buffer(.7, cap_style=2).intersection(allowed), .02, step=2)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in (
            # bus stop on the pavement by the crossing
            ("furniture/bench", 9141.8, 232.5, 0),
            ("furniture/bin_steel", 9142.8, 231.6, 0),
            # bench and bin by the hotel entrance strip
            ("furniture/bench", 9032.0, 356.0, 0),
            ("furniture/bin_steel", 9033.0, 355.2, 0),
            # bike rack at the office 41 entrance
            ("furniture/bike_rack", 9131.0, 223.0, 35)):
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
