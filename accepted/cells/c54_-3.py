"""c54_-3 (Druzhba 1, bl.156/157/159/75/77 + tower 74): desire lines from the stair doors
to the footways, benches under the trees, the empty playground gets its equipment."""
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


# stair doors of bl.157, 75, 77 and tower 74
_ENT = [(9105.1, -2117.0), (9088.2, -2109.0), (9067.4, -2094.7),
        (9117.4, -2061.7), (9102.4, -2051.4),
        (9145.3, -2069.5), (9157.4, -2051.6), (9169.9, -2033.1), (9182.3, -2014.9),
        (9173.2, -2142.0), (9188.9, -2119.9)]


def build(cell, m, lod):
    sf = surfaces(cell)
    _desire(m, sf, _ENT, width=1.6, step=1.5 if lod == 0 else 3.0)


def place(cell):
    sf = surfaces(cell)
    # the mapped playground (9137..9160, -2022..-2000) has no equipment yet
    for name, x, y, rot in [("swing", 9143, -2008, 20), ("slide", 9151, -2007, 190),
                            ("climbing_frame", 9147, -2016, 105)]:
        if not R.in_lane(x, y, .3):
            yield "furniture/" + name, x, y, _gz(sf, x, y), rot, 1.0
    # benches under the trees, near the doors and the playground
    for x, y, rot in [(9165, -2127, 130), (9156, -2123, 130), (9084, -2046, 210),
                      (9136, -2010, 90), (9103, -2006, 90), (9152, -2036, 200)]:
        if R.in_lane(x, y, .2):
            continue
        yield "furniture/bench", x, y, _gz(sf, x, y), rot, 1.0