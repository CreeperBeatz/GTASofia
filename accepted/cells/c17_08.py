"""c17_08: the bouл. Витоша row and the west end of ж.к. Иван Вазов.
Cafe terraces with planters in front of the low restaurants on the boulevard,
worn gravel desire lines through the brick-row courtyards, bins / benches /
bike racks on the pavement. Everything hand-placed is filtered out of traffic
lanes and building footprints."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV = ("pavement", "path_paved")
GRASS = ("grass", "yard", "wood", "playground", "pitch", "flowerbed")

# buildings that get a worn gravel footpath to the nearest pavement
DESIRES = ["w166219023", "w166219025", "w166219034", "w166219047", "w166219110",
           "w166219111", "w166218698", "w166215214", "w166219105", "w166219112",
           "w166218699", "w166219054", "w303552964", "w303552970", "w303552707",
           "w166216959", "w681488116", "w681488118"]
# low restaurants on the boulevard that get a cafe terrace
TERRACES = ["w303553453", "w303553459"]

# module/name, x, y, rot
PLACES = [
    ("furniture/bench", 1777.5, 151.0, -50), ("furniture/bench", 1785.0, 172.5, -50),
    ("furniture/bin_steel", 1770.0, 122.0, 0), ("furniture/bin_steel", 1766.0, 106.0, 0),
    ("furniture/bin_steel", 1759.0, 82.0, 0), ("furniture/bin_steel", 1773.0, 138.0, 0),
    ("furniture/bike_rack", 1762.0, 66.0, 90), ("furniture/bike_rack", 1763.0, 64.0, 90),
    ("trees/shrub", 1655.0, 166.0, 0), ("trees/shrub", 1652.0, 169.0, 0),
    ("trees/shrub", 1661.0, 181.0, 0), ("furniture/bench", 1657.0, 163.0, 20),
    ("furniture/bench", 1645.0, 130.0, 0), ("furniture/bench", 1725.0, 115.0, 0),
    ("furniture/bin_steel", 1648.0, 128.0, 0), ("furniture/bin_steel", 1727.0, 113.0, 0),
    ("furniture/bin_steel", 1666.0, 70.0, 0), ("furniture/bin_steel", 1668.0, 72.0, 0),
]


def _sf(cell):
    return {k: g for k, g in surfaces(cell).items() if g is not None and not g.is_empty}


def _z(sf, x, y):
    pt = Point(x, y)
    for k in PAV:
        if k in sf and sf[k].contains(pt):
            return ground(x, y) + .13
    for k in GRASS:
        if k in sf and sf[k].contains(pt):
            return ground(x, y) + .06
    if "path_unpaved" in sf and sf["path_unpaved"].contains(pt):
        return ground(x, y) + .02
    return ground(x, y)


def _desire(m, sf, poly, w, r):
    """A worn gravel footpath from the wall of a building to the nearest pavement."""
    keys = [k for k in PAV if k in sf]
    if not keys:
        return
    pu = shapely.union_all([sf[k] for k in keys])
    pts = np.asarray(poly.exterior.coords)
    d = shapely.distance(shapely.points(pts), pu)
    i = int(d.argmin())
    if d[i] > 30 or d[i] < 1:
        return
    a = Point(pts[i])
    pb = pu.boundary
    b = pb.interpolate(pb.project(a))
    if a.distance(b) > 30:
        return
    m.drape("gravel", LineString([a, b]).buffer(w / 2, cap_style=2), .08, 2.0)


def _terrace(m, sf, b):
    """Cafe terrace: a paving pad 2 cm over the pavement, two planter boxes
    with a shrub mass, on the facade that faces a carriageway."""
    car = sf.get("carriageway")
    if car is None:
        return
    poly = b.poly()
    coords = list(poly.exterior.coords)
    best = None
    for i in range(len(coords) - 1):
        a, c = np.array(coords[i][:2]), np.array(coords[i + 1][:2])
        L = math.hypot(*(c - a))
        if L < 3:
            continue
        mid = (a + c) / 2
        d = car.distance(Point(mid))
        if best is None or d < best[0]:
            best = (d, mid, (c - a) / L)
    if best is None:
        return
    _, mid, tdir = best
    n = np.array([tdir[1], -tdir[0]])
    if car.distance(Point(mid + n * 2)) > car.distance(Point(mid - n * 2)):
        n = -n
    ctr = mid + n * 2.3                       # pad centre, clear of the facade
    gz = float(ground(*ctr))
    ang = math.degrees(math.atan2(tdir[1], tdir[0]))
    m.box("paving_slab", (ctr[0], ctr[1], gz + .085), (7.0, 2.6, .15), rot=ang)
    for s in (-1, 1):
        p = ctr + n * .8 + tdir * (s * 2.7)
        pz = float(ground(*p))
        m.box("concrete", (p[0], p[1], pz + .15 + .27), (1.3, .45, .54), rot=ang)
        m.box("grass", (p[0], p[1], pz + .15 + .66), (1.15, .32, .28), rot=ang)


def build(cell, m, lod):
    if lod:
        return
    sf = _sf(cell)
    r = rng(cell, "desire")
    for bid in DESIRES:
        b = D.by_id.get(bid)
        if b is not None:
            _desire(m, sf, b.poly(), 1.2 + .4 * r.random(), r)
    for bid in TERRACES:
        b = D.by_id.get(bid)
        if b is not None:
            _terrace(m, sf, b)


def place(cell):
    sf = _sf(cell)
    near = cell_box(cell).buffer(10)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(hs)
    for n, x, y, rot in PLACES:
        if roads.in_lane(x, y, .35) or hs.contains(Point(x, y)):
            continue
        yield n, x, y, _z(sf, x, y), rot, 1.0