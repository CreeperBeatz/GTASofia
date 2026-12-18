"""Cell c08_16 (Стадион „Септември": sports hall, tennis courts and club house,
the two football pitches and the athletics track south of them).

Street-level detail on top of the ground modules:
  - worn dirt path from the access road (which ends by the hall) west to the
    sports hall entrance, with a worn apron at the door
  - worn shortcuts: road bend -> north pitch edge, tennis club -> along the
    west side of the courts
  - place(): benches + bins by the courts and the hall apron, a few street
    lamps along the access road (the cell has no mapped light poles; its trees
    and the waste-container point are placed by the props modules).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads

PATH_W = (1.8, 2.6)
PATH_DZ = 0.08

DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .03, "grass": .06, "yard": .06,
      "bare": .06, "wood": .06, "industrial": .0, "pitch": .0}

# access road inside the cell: from the north border down to its end by the hall
ROAD_PTS = ((-90.7, 1800.8), (-108.9, 1734.4))


def _ccw(ring):
    r = [tuple(p[:2]) for p in ring]
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _allowed(sf):
    gs = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved", "industrial") if k in sf]
    return unary_union(gs) if gs else Polygon()


def _obstacles(cell):
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in roads.drivable()
          if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    bs = [Polygon(b["ring"], b.get("holes") or ()) for b in D.buildings
          if b.get("ring") and Polygon(b["ring"], b.get("holes") or ()).intersects(near)]
    blds = unary_union(bs) if bs else Point(1e7, 1e7)
    return lane, blds


def _path(m, allowed, box, pts, w, r=None):
    """A worn dirt strip along a polyline, clipped to the soft ground classes."""
    g = LineString(pts).buffer(w / 2, cap_style=1).intersection(allowed).intersection(box)
    if g.is_empty or g.area < 2.0:
        return
    m.drape("soil", g, dz=PATH_DZ, step=1.5)


def _apron(m, allowed, box, x, y, rr=2.6):
    g = Point(x, y).buffer(rr, 12).intersection(allowed).intersection(box)
    if not g.is_empty and g.area > 0.5:
        m.drape("soil", g, dz=PATH_DZ, step=1.5)


def build(cell, m, lod):
    if lod >= 1:
        return
    sf = surfaces(cell)
    allowed = _allowed(sf)
    box = shapely.box(*D.cells[cell]["bounds"])

    # ---- worn path from the road end west to the sports hall (east side ~x -142)
    _path(m, allowed, box, [(-106.5, 1735.8), (-118.0, 1737.6), (-129.0, 1738.6), (-139.5, 1738.0)], 2.4)
    _apron(m, allowed, box, -139.0, 1737.5, 2.8)               # worn area at the door

    # ---- shortcut from the road bend south to the north pitch edge
    _path(m, allowed, box, [(-92.0, 1740.0), (-86.0, 1726.0), (-79.0, 1708.0), (-73.0, 1694.0)], 1.7)

    # ---- along the west side of the tennis courts, from the club house down
    _path(m, allowed, box, [(-157.0, 1780.0), (-163.5, 1772.0), (-163.0, 1760.0), (-157.0, 1751.0)], 1.6)

    # ---- apron at the tennis club door (south side, towards the courts)
    club = D.by_id["m1985821794"]
    ring = _ccw(club["ring"])
    cen = np.array(Polygon(ring).centroid.coords[0])
    best = None
    for p, q in zip(ring, ring[1:] + ring[:1]):
        p, q = np.asarray(p, float), np.asarray(q, float)
        mid = (p + q) / 2
        if mid[1] > cen[1]:
            continue                                          # south sides only
        d = -mid[1]
        if best is None or d < best[0]:
            best = (d, mid)
    if best:
        _apron(m, allowed, box, best[1][0], best[1][1] - 2.2, 2.2)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    lane, blds = _obstacles(cell)
    box = shapely.box(*D.cells[cell]["bounds"])

    def ok(x, y, classes=("grass", "yard", "bare", "pavement", "path_paved")):
        if not (box.bounds[0] <= x <= box.bounds[2] and box.bounds[1] <= y <= box.bounds[3]):
            return False
        if roads.in_lane(x, y, 0.1) or lane.contains(Point(x, y)) or blds.contains(Point(x, y)):
            return False
        return _cls(sf, x, y) in classes

    def z(x, y):
        return ground(x, y) + DZ.get(_cls(sf, x, y), .06)

    # ---- benches + bins: west of the courts, east of the courts, by the hall
    spots = ((-170.0, 1765.0, 20.0), (-116.0, 1771.0, 180.0), (-135.5, 1744.5, 250.0))
    for x, y, rot in spots:
        if not ok(x, y, ("grass", "yard", "bare", "pavement", "path_paved", "industrial")):
            continue
        yield "furniture/bench_iron", x, y, z(x, y), rot + r.uniform(-8, 8), 1.0
        for dx, dy in ((1.3, 0.5), (-1.3, 0.5), (0.4, 1.3), (0.4, -1.3)):
            tx, ty = x + dx, y + dy
            if ok(tx, ty, ("grass", "yard", "bare", "pavement", "path_paved", "industrial")):
                yield "furniture/bin_steel", tx, ty, z(tx, ty), r.uniform(0, 360), 1.0
                break

    # ---- drinking fountain by the courts
    x, y = -121.0, 1777.0
    if ok(x, y, ("grass", "yard", "bare", "pavement", "path_paved", "industrial")):
        yield "furniture/drinking_fountain", x, y, z(x, y), 90.0, 1.0

    # ---- street lamps along the access road, first free spot beside the lane
    a = np.asarray(ROAD_PTS[0], float)
    b = np.asarray(ROAD_PTS[1], float)
    d = b - a
    L = np.hypot(*d)
    u = d / L
    n = np.array([u[1], -u[0]])                              # west side of travel
    for t in (0.18, 0.52, 0.86):
        for off in (3.6, 4.2, 4.8, 5.4, 6.0):
            for sgn in (-1, 1):
                p = a + d * t + n * sgn * off
                x, y = float(p[0]), float(p[1])
                if not (box.bounds[0] + 1.5 <= x <= box.bounds[2] - 1.5 and box.bounds[1] + 1.5 <= y <= box.bounds[3] - 1.5):
                    continue
                if roads.in_lane(x, y, 0.2) or lane.contains(Point(x, y)) or blds.contains(Point(x, y)):
                    continue
                c = _cls(sf, x, y)
                if c not in ("grass", "yard", "bare", "pavement", "path_paved"):
                    continue
                rot = math.degrees(math.atan2((a + d * t)[1] - y, (a + d * t)[0] - x))
                yield "lights/lamp_steel", x, y, ground(x, y) + DZ.get(c, .06), rot, 1.0
                break
            else:
                continue
            break