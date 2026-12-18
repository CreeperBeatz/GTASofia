"""c46_-7: the commercial corner - City Point mall, the Ford hall on Aleksandar
Malinov 27, the OMV forecourt and the shop rows on Кр. Раковски.

What this cell adds: steel bins beside the mapped shop entrances, a bench by the
bus stop on Aleksandar Malinov, and faint worn desire-lines across the dirt
corners. The parking lot and the fuel canopy are already drawn; the checker
keeps cell geometry out of the forecourt lanes, so nothing stands under the
canopy here.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "parking": .0, "bare": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return None
    for k in _DZ:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    return None if c is None else float(ground(x, y)) + _DZ.get(c, 0.)


def _ents(b):
    ring = [tuple(p[:2]) for p in b["ring"]]
    out = []
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not (0 <= i < len(ring)): continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .5: continue
        t = min(max((e.get("at") or L / 2) / L, 0.), 1.)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, ang - 90.))
    return out


def build(cell, m, lod):
    """Faint worn desire-lines across the dirt corners: from the crossings towards
    the mall door and the shop rows. Only where the ground is bare / yard / grass,
    so nothing is laid over the pavements."""
    if lod > 1: return
    sf = surfaces(cell)
    cb = cell_box(cell)
    keep = unary_union([g for k in ("bare", "yard", "grass") if (g := sf.get(k)) is not None])
    segs = [[(7466., -2820.), (7485., -2812.), (7502., -2808.)],     # crossing -> City Point door
            [(7462., -2855.), (7490., -2858.), (7512., -2862.)],     # crossing -> shop rows
            [(7518., -2836.), (7550., -2828.), (7585., -2818.)]]     # across the north-east dirt corner
    g = unary_union([LineString(s).buffer(.8, cap_style=1, join_style=1) for s in segs])
    g = g.intersection(keep).intersection(cb)
    if g.is_empty: return
    m.drape("soil", g, .02, 2.0, "#9c8f76")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a9shop")
    cb = cell_box(cell)
    # bins beside every mapped shop / mall entrance
    for b in D.in_cell("buildings", cell):
        kind = b.get("kind") or ""
        if kind not in ("retail", "commercial", "service", "office"): continue
        for (x, y, ang) in _ents(b):
            a = math.radians(ang)
            ca, sa = math.cos(a), math.sin(a)
            for s in (-1, 1):
                if r.random() < .45: continue
                px, py = x + ca * 1.1 - sa * s * 1.5, y + sa * 1.1 + ca * s * 1.5
                if _cls(sf, px, py) in ("pavement", "path_paved", "parking", "yard", "bare") \
                        and not R.in_lane(px, py, .3):
                    yield "furniture/bin_steel", px, py, _z(sf, px, py), r.uniform(0, 360), 1.0
            # (no bench here: the mall front is open lawn with no path to stand on)
    # a bench by the bus stop, facing the road
    for p in D.points.get("bus_stop", []):
        x, y = p["x"], p["y"]
        if not (cb.bounds[0] <= x <= cb.bounds[2] and cb.bounds[1] <= y <= cb.bounds[3]): continue
        best, bd = None, 1e18
        for rd in D.roads:
            if len(rd["pts"]) < 2: continue
            g = LineString([q[:2] for q in rd["pts"]])
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None or bd > 900.: continue
        ang = math.degrees(math.atan2(best[1] - y, best[0] - x))
        bx, by = x - math.cos(math.radians(ang)) * 2.6, y - math.sin(math.radians(ang)) * 2.6
        if _cls(sf, bx, by) in ("pavement", "path_paved") and not R.in_lane(bx, by, .4):
            yield "furniture/bench_iron", bx, by, _z(sf, bx, by), ang, 1.0