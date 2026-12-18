"""c54_-4 (Druzhba 1, bl.158/160 + retail box): worn desire lines from the stair doors
across the grass to the footway, a few benches under the trees, nothing else invented."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import ground, surfaces, rng
from ks import roads as R

_DZ = {"carriageway": 0.0, "parking": 0.0, "tram_bed": 0.0, "pavement": 0.13, "path_paved": 0.13,
       "cycleway": 0.13, "steps": 0.13, "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06,
       "wood": 0.06, "flowerbed": 0.06, "playground": 0.06, "pitch": 0.06, "bare": 0.06,
       "industrial": 0.06, "water": -0.6}


def _gz(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.covers(pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def _free(sf):
    g = None
    for k in ("grass", "yard", "bare", "wood", "flowerbed", "playground"):
        q = sf.get(k)
        if q is None or q.is_empty:
            continue
        g = q if g is None else g.union(q)
    return g


def _desire(m, sf, entrances, width=1.5, step=1.5):
    """Worn dirt paths: stair door -> nearest pavement, clipped to open ground, 2 cm above grass."""
    tgt = None
    for k in ("pavement", "path_paved"):
        q = sf.get(k)
        if q is None or q.is_empty:
            continue
        tgt = q if tgt is None else tgt.union(q)
    free = _free(sf)
    if tgt is None or free is None:
        return
    lines = []
    for x, y in entrances:
        q = nearest_points(tgt, Point(x, y))[1]
        if q.is_empty:
            continue
        if q.geom_type == "Point":
            lines.append(LineString([(x, y), (q.x, q.y)]))
        else:
            for p in q.geoms:
                lines.append(LineString([(x, y), (p.x, p.y)]))
    if not lines:
        return
    poly = shapely.MultiLineString([l.coords for l in lines]).buffer(width / 2, cap_style=1, join_style=2)
    poly = poly.intersection(free)
    if poly.is_empty or poly.area < 1.0:
        return
    m.drape("soil", poly, dz=0.08, step=step)


# stair doors of bl.160 and bl.158 (from the map data entrances)
_ENT = [(9139.7, -2243.8), (9150.3, -2229.0), (9159.2, -2213.1), (9169.3, -2198.9),
        (9065.2, -2215.1), (9050.9, -2205.3), (9036.8, -2195.7), (9022.2, -2185.6), (9008.5, -2176.3)]


def build(cell, m, lod):
    sf = surfaces(cell)
    _desire(m, sf, _ENT, width=1.6, step=1.5 if lod == 0 else 3.0)


def place(cell):
    sf = surfaces(cell)
    # benches under the trees beside the desire lines, facing the footway
    for x, y, rot in [(9127, -2218, 205), (9103, -2215, 205), (9072, -2232, 210), (9090, -2237, 210)]:
        if R.in_lane(x, y, .2):
            continue
        yield "furniture/bench", x, y, _gz(sf, x, y), rot, 1.0