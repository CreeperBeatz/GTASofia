"""c16_12 - the hospital campus ("Alexandrovska болница"): worn campus footpaths from
the bus stop to the courts, the paved plaza under the Стоян Киркович memorial, a low
fence around the two outdoor courts, the ATM kiosk, a ticket machine by the metro
entrance and bollards in front of the hospital door."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points

from ks import ground, rng, surfaces
from ks import roads as R
from ks.data import D

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "bare", "yard", "path_unpaved")
ANY = SOFT + ("pavement", "path_paved", "playground", "pitch", "parking",
              "flowerbed", "wood", "industrial", "cycleway")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}

_S = {}


def _site(cell):
    s = _S.get(cell)
    if s is None:
        sf = surfaces(cell)
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable()
                                  if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
        uni = lambda keys: shapely.union_all([sf[k] for k in keys
                                              if sf.get(k) is not None and not sf[k].is_empty]
                                             or [shapely.Point(1e7, 1e7)])
        s = _S[cell] = dict(sf=sf, lane=lane, hs=hs, soft=uni(SOFT), anyg=uni(ANY),
                            roads=[R.line(r) for r in R.drivable() if R.line(r).intersects(near)])
        for k in ("lane", "hs", "soft", "anyg"):
            shapely.prepare(s[k])
    return s


def _cls(s, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = s["sf"].get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in s["sf"].items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(s, x, y, allow=ANY):
    if s["lane"].contains(Point(x, y)) or s["hs"].contains(Point(x, y)):
        return False
    return _cls(s, x, y) in allow


def _z(s, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(s, x, y) or "", 0.0)


def _road_ang(s, x, y):
    best, bd = None, 1e18
    for g in s["roads"]:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, q
    if best is None:
        return 0.0
    return math.degrees(math.atan2(best.y - y, best.x - x))


def _face(s, x, y):
    best, bd = None, 1e18
    for g in (s["sf"].get("path_paved"), s["sf"].get("path_unpaved"), s["soft"]):
        if g is None or g.is_empty:
            continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, q
    if best is None or bd > 400:
        return 0.0
    return math.degrees(math.atan2(best.y - y, best.x - x))


def _worn(m, s, pts, width, mat="soil", dz=0.08, g=None):
    strip = shapely.intersection(LineString(pts).buffer(width / 2), s["soft"] if g is None else g)
    if strip.is_empty or strip.area < 0.5:
        return
    m.drape(mat, strip, dz=dz, step=2)


def _disc(m, g, x, y, r, mat, dz):
    d = shapely.intersection(shapely.Point(x, y).buffer(r, quad_segs=10), g)
    if not d.is_empty and d.area > 0.5:
        m.drape(mat, d, dz=dz, step=2)


def _fit(s, x, y, rad, allow=ANY):
    """True when a footprint of radius rad around (x, y) stands entirely on free ground"""
    if not _free(s, x, y, allow):
        return False
    return all(_free(s, x + rad * math.cos(a), y + rad * math.sin(a), allow)
               for a in np.linspace(0, 2 * math.pi, 8, endpoint=False))


def _spot(s, x, y, rmax=5.0, allow=("pavement", "path_paved", "yard", "grass"), rad=0.45):
    for r in np.arange(0.0, rmax + .1, 0.7):
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            xx, yy = x + r * math.cos(a), y + r * math.sin(a)
            if _fit(s, xx, yy, rad, allow):
                return float(xx), float(yy)
    return None


def _machine(m, x, y, ang):
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("metal", (x, y, z + .78), (.55, .45, 1.5), rot=ang)
    m.box("metal_dark", (x, y, z + 1.575), (.58, .48, .09), rot=ang)
    m.box("metal_dark", (x + .29 * ca, y + .29 * sa, z + 1.12), (.05, .34, .6), rot=ang)


def _fence(m, s, ring, gate):
    """Chain-link fence around one court: posts, top rail and an X lattice per
    sub-panel (as gen/ground/barriers.py draws mesh fences); nothing stands in a
    lane, inside a building or within 1.7 m of the gate point"""
    pts = list(ring)
    if math.dist(pts[0], pts[-1]) < 1e-6:
        pts = pts[:-1]
    zs = [float(ground(x, y)) for x, y in pts]
    H = 2.2
    keep = []
    for (x, y) in pts:
        p = Point(x, y)
        keep.append(not s["lane"].contains(p) and not s["hs"].contains(p)
                    and shapely.distance(p, gate) > 1.7 and _cls(s, x, y) not in BLOCK)
    for (x, y), gz, ok in zip(pts, zs, keep):
        if ok:
            m.tube("metal", [(x, y, gz - .05), (x, y, gz + H + .1)], .06, sides=6, color="#5a5f63")
    run, edges = [], []
    for i, ok in enumerate(keep + [False]):
        if ok:
            run.append(i)
        elif len(run) >= 2:
            edges.extend(zip(run[:-1], run[1:]))
            run = []
    for i, j in edges:
        (x0, y0), (x1, y1) = pts[i], pts[j]
        z0, z1 = zs[i], zs[j]
        m.tube("metal", [(x0, y0, z0 + H), (x1, y1, z1 + H)], .03, sides=4, color="#5a5f63")
        L = math.hypot(x1 - x0, y1 - y0)
        ns = max(1, int(round(L / 0.9)))
        for k in range(ns):
            ax = x0 + (x1 - x0) * k / ns; ay = y0 + (y1 - y0) * k / ns
            az = z0 + (z1 - z0) * k / ns
            bx = x0 + (x1 - x0) * (k + 1) / ns; by = y0 + (y1 - y0) * (k + 1) / ns
            bz = z0 + (z1 - z0) * (k + 1) / ns
            m.tube("metal_dark", [(ax, ay, az + .08), (bx, by, bz + H - .04)], .011, sides=4,
                   color="#82888e")
            m.tube("metal_dark", [(ax, ay, az + H - .04), (bx, by, bz + .08)], .011, sides=4,
                   color="#82888e")


def _courts(m, s):
    g = s["sf"].get("pitch")
    if g is None:
        return
    for part in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        if part.area < 100:                       # the small link court stays open
            continue
        ring = list(part.exterior.coords)
        # gate on the side facing the campus path: the vertex with the largest y
        gate = Point(max(ring[:-1], key=lambda p: p[1]))
        _fence(m, s, ring, gate)


def _atm(m, s, x, y):
    """the ATM kiosk: concrete box, steel front, dark canopy"""
    ang = _road_ang(s, x, y)
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("concrete", (x, y, z + 1.15), (1.5, 1.1, 2.3), rot=ang)
    m.box("metal_dark", (x, y, z + 2.36), (1.62, 1.22, .12), rot=ang)
    m.box("metal", (x + .76 * ca, y + .76 * sa, z + 1.05), (.06, .8, 1.9), rot=ang)


def build(cell, m, lod):
    s = _site(cell)
    # ---- worn campus footpaths from the bus stop towards the courts
    _worn(m, s, [(1466, 932.5), (1480, 933), (1495, 934.5), (1510, 936), (1526, 936.5)], 2.0)
    _worn(m, s, [(1526, 936), (1545, 938), (1562, 934)], 2.0)
    # ---- paved plaza under the memorial of Prof. Stoyan Kirkovich
    _disc(m, s["anyg"], 1594.8, 894.0, 3.0, "paving", 0.08)
    if lod == 0:
        _courts(m, s)
    # ---- ATM kiosk and a ticket machine by the metro entrance
    q = (1597.1, 929.1) if _fit(s, 1597.1, 929.1, 1.0) else _spot(s, 1597.1, 929.1, rad=1.0)
    if q:
        _atm(m, s, *q)
    q = _spot(s, 1583.8, 982.4)
    if q:
        _machine(m, *q, _road_ang(s, *q))


def place(cell):
    s = _site(cell)
    tr = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    def far(x, y, d):
        return all(math.hypot(x - a, y - b) > d for a, b in tr)

    r = rng(cell, "details")
    n = 0
    for x, y in ((1591.0, 890.5), (1599.0, 897.5), (1468.5, 935.5), (1580.5, 985.5), (1560.0, 930.0)):
        if n >= 4:
            break
        if not _free(s, x, y) or not far(x, y, 4.5):
            continue
        n += 1
        yield "furniture/bench", x, y, _z(s, x, y), _face(s, x, y) + r.uniform(-6, 6), 1.0
    # ---- bollards in front of the hospital's main (west) door
    door = np.array([1578.6, 884.1])
    nrm = np.array([0.949, 0.316])                 # outward from the facade
    tang = np.array([-0.316, 0.949])               # along the facade
    for k in range(5):
        p = door + 2.3 * nrm + (k - 2) * 1.15 * tang
        if _free(s, *p) and far(*p, 2.0):
            yield "furniture/bollard", float(p[0]), float(p[1]), _z(s, float(p[0]), float(p[1])), 0.0, 1.0
    # ---- a few more trees on the campus lawns, well away from the existing ones
    n = 0
    for box in ((1556, 845, 1600, 892), (1440, 938, 1524, 976), (1566, 898, 1600, 928)):
        if n >= 4:
            break
        for _ in range(60):
            x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
            if not _free(s, x, y, ("grass", "bare", "wood", "flowerbed")) or not far(x, y, 13):
                continue
            n += 1
            yield "trees/" + ("maple", "lime", "chestnut", "plane")[n % 4], x, y, \
                float(ground(x, y)), r.uniform(0, 360), r.uniform(.9, 1.1)
            break