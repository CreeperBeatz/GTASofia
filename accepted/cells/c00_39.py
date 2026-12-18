"""c00_39: the north end of the strip - a long 3-floor brick institutional building, two service
halls and a scatter of sheds among the trees. What the generic modules leave empty here: worn
gravel tracks from the gate to the brick building and on to the sheds, street furniture along its
entrance side (bins, a bench, a bike rack, bollards), parked cars by the facade and a group of
containers between the sheds. Placed from the mapped ring, edges, gate and tree points.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "parking")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "industrial": .06, "flowerbed": .06}
PATH_DZ = .09          # worn track above the .06 yard / grass drapes
TRACK_W = 1.8


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare", "industrial")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _bld(cell, bid):
    b = D.by_id.get(bid)
    return b if b is not None and b.get("cell") == cell else None


def _wall(b, i):
    """(p, q, outward normal, angle_deg, length) of ring edge i"""
    R = b["ring"]; p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 1: return None
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return p, q, (dy, -dx), math.degrees(math.atan2(dy, dx)), L      # CCW ring -> (dy,-dx) faces out


def _track(m, pts, free):
    """a worn dirt foot track, draped over the open ground only (clipped off roads and buildings)"""
    g = shapely.union_all([shapely.LineString([a, b]).buffer(TRACK_W / 2, cap_style=2) for a, b in zip(pts, pts[1:])])
    g = g.intersection(free)
    if g.is_empty: return
    for q in _polys(g):
        m.drape("soil", q, PATH_DZ, 2.0, "#a3947a")


def _dock(cell, m):
    """The loading apron of the c00_38 warehouse: its dock wall falls inside this cell, so the
    part of the hard apron and the wheel stops that c00_38 may not draw are drawn here, clipped."""
    wh = D.by_id.get("w166923192")
    if wh is None: return
    E = {e["i"]: e for e in wh.get("edges") or []}
    cand = [i for i in E if E[i].get("party", 0) < .5 and E[i].get("road_dist", 99) < 60]
    if not cand: return
    i = min(cand, key=lambda i: E[i].get("road_dist", 99))
    R = wh["ring"]; p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 4: return
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx
    g = shapely.buffer(shapely.LineString([p, q]), 2.6, cap_style=2, join_style=2).intersection(cell_box(cell))
    if not g.is_empty:
        m.drape("concrete", g, .07, 3.0, "#b6b2a8")
    bx = cell_box(cell)
    ca, sa = dx, dy
    for k in range(max(1, round(L / 8))):
        u = (k + .5) * L / max(1, round(L / 8))
        sx, sy = p[0] + ca * u + nx * 1.6, p[1] + sa * u + ny * 1.6
        if not shapely.covers(bx, Point(sx, sy)): continue
        m.box("concrete", (sx, sy, ground(sx, sy) + .17), (.25, 1.6, .14), rot=math.degrees(math.atan2(dy, dx)), color="#a09c92")


def build(cell, m, lod):
    if lod > 0: return
    _dock(cell, m)
    sf, free = _site(cell)
    brick = _bld(cell, "w166923451")
    if brick is None: return
    r = rng(brick["id"], "tracks")
    gate = (-1728.9, 6297.6)
    w = _wall(brick, 2)                                        # the street side (road_dist 8.4)
    if w is None: return
    p, q, (nx, ny), ang, L = w
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    door = (p[0] * .45 + q[0] * .55 + nx * 1.5, p[1] * .45 + q[1] * .55 + ny * 1.5)   # main door, toward the gate
    # track from the gate to the door, then round the corner and on south to the sheds
    _track(m, [gate, (-1733, 6293), (-1739, 6289), door], free)
    _track(m, [door, (-1726.1, 6273.2), (-1722.5, 6268.7), (-1719, 6263), (-1715, 6257)], free)
    _track(m, [(-1719, 6263), (-1710, 6252), (-1706, 6245)], free)
    # worn dirt pad in front of the door, wider than the track
    m.drape("soil", shapely.Point(door[0], door[1]).buffer(2.2), .07, 2.0, "#9c8e74")


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    brick = _bld(cell, "w166923451")
    if brick is None: return out
    r = rng(brick["id"], "front")
    w = _wall(brick, 2)
    p, q, (nx, ny), ang, L = w
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    # street furniture along the entrance side, on the pavement strip where there is one
    for u, kind in ((.30, "furniture/bin_steel"), (.38, "furniture/bin_steel"), (.55, "furniture/bench_iron"),
                    (.62, "furniture/bin_steel"), (.72, "furniture/bike_rack")):
        x, y = p[0] + ca * L * u + nx * 1.6, p[1] + sa * L * u + ny * 1.6
        if ok(x, y, ("pavement", "path_paved", "grass", "yard", "bare")):
            out.append((kind, x, y, z(x, y), ang, 1.0))
    # bollards separating the pavement from the door pad
    for u in (.42, .48, .54):
        x, y = p[0] + ca * L * u + nx * .8, p[1] + sa * L * u + ny * .8
        if ok(x, y, ("pavement", "path_paved", "yard", "bare", "grass")):
            out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
    # cars parked nose-in by the facade (the street is ~8 m off, they use the verge)
    for k, vn in enumerate(("vehicles/saloon", "vehicles/hatch", "vehicles/logan")):
        u = .25 + k * .12
        x, y = p[0] + ca * L * u + nx * 4.0, p[1] + sa * L * u + ny * 4.0
        c = _cls(sf, x, y)
        if c is not None and c != "building":
            out.append((vn, x, y, float(ground(x, y)) + _DZ.get(c, 0.0), ang + r.uniform(-3, 3), 1.0))
    # containers and waste between the sheds, on the industrial ground east of the brick building
    for vn, x, y in (("furniture/container", -1676, 6222), ("furniture/container_green", -1673, 6228),
                     ("furniture/trashbag", -1678.5, 6225), ("furniture/bin_steel", -1697, 6241),
                     ("furniture/trashbag", -1695.5, 6239.5)):
        if ok(x, y, ("yard", "industrial", "grass", "bare")):
            out.append((vn, x, y, z(x, y), r.uniform(0, 360), 1.0))
    # a van at the small hall's door wall (road side)
    hall = _bld(cell, "w26668165")
    if hall is not None:
        w = _wall(hall, 3)
        if w:
            p, q, (nx, ny), hang, hl = w
            x, y = (p[0] + q[0]) / 2 + nx * 2.2, (p[1] + q[1]) / 2 + ny * 2.2
            c = _cls(sf, x, y)
            if c is not None and c != "building":
                out.append(("vehicles/ducato", x, y, float(ground(x, y)) + _DZ.get(c or "", 0.0), hang + r.uniform(-4, 4), 1.0))
    return out