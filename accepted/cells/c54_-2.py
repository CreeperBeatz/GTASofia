"""c54_-2 (Druzhba 1, bl.72/73 + towers 121/122 + school and kindergarten):
desire lines from the stair doors, school-yard seats and bike racks, kindergarten yard bench."""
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
        pts = [q] if q.geom_type == "Point" else list(q.geoms)
        for p in pts:
            lines.append(LineString([(x, y), (p.x, p.y)]))
    if not lines:
        return
    poly = shapely.MultiLineString([l.coords for l in lines]).buffer(width / 2, cap_style=1, join_style=2)
    poly = poly.intersection(free)
    if poly.is_empty or poly.area < 1.0:
        return
    m.drape("soil", poly, dz=0.08, step=step)


# stair doors of bl.72, bl.73 and towers 121/122
_ENT = [(9061.3, -2032.0), (9071.4, -2017.3), (9081.6, -2002.5), (9092.4, -1987.0), (9102.1, -1972.9), (9112.7, -1957.6),
        (9219.1, -1975.7), (9204.2, -1965.9), (9189.6, -1956.2), (9173.8, -1945.8), (9158.8, -1935.8), (9144.2, -1926.1),
        (9133.5, -1859.3), (9148.3, -1836.5),
        (9063.9, -1813.8), (9079.0, -1791.1)]


def build(cell, m, lod):
    sf = surfaces(cell)
    _desire(m, sf, _ENT, width=1.6, step=1.5 if lod == 0 else 3.0)


def place(cell):
    sf = surfaces(cell)
    # school yard: benches and bike racks by the trees on the east side of the school
    for x, y, rot in [(9104, -1899, 270), (9110, -1903, 270), (9099, -1893, 270)]:
        if not R.in_lane(x, y, .2):
            yield "furniture/bench", x, y, _gz(sf, x, y), rot, 1.0
    for x, y, rot in [(9095, -1902, 0), (9103, -1897, 0)]:
        if not R.in_lane(x, y, .3):
            yield "furniture/bike_rack", x, y, _gz(sf, x, y), rot, 1.0
    # kindergarten yard
    for x, y, rot in [(9086, -1972, 0), (9084, -1986, 30)]:
        if not R.in_lane(x, y, .2):
            yield "furniture/bench", x, y, _gz(sf, x, y), rot, 1.0
    # between the two long slabs, under the big trees
    for x, y, rot in [(9128, -1938, 300), (9112, -1948, 300), (9138, -1948, 300)]:
        if not R.in_lane(x, y, .2):
            yield "furniture/bench", x, y, _gz(sf, x, y), rot, 1.0