"""c00_38: the warehouse yard behind the tree line - a big service hall, a shed and a hut.
What the generic modules leave empty here: worn gravel tracks from the gate to the shed and the
hut, a hard apron by the loading doors, delivery vans parked along the dock wall, a group of
skip containers and a few bollards. Everything is placed from the mapped ring, edges and gate.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "parking")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "industrial": .06, "flowerbed": .06}
PATH_DZ = .09          # worn track above the .06 yard / grass drapes
TRACK_W = 1.8          # width of a worn foot track
APRON = 2.6            # depth of the hard apron in front of the loading doors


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


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    wh = _bld(cell, "w166923192")
    shed = _bld(cell, "w26667230")
    if wh is None: return
    r = rng(wh["id"], "yard")
    # worn tracks: from the gate around the west end of the hall up to the hut
    gate = (-1762.8, 6150.7)
    _track(m, [gate, (-1769, 6151.5), (-1774, 6154), (-1776, 6162), (-1775, 6172), (-1771, 6182), (-1768.5, 6188)], free)
    # a short worn strip in front of the shed door
    if shed is not None:
        _track(m, [(-1693.5, 6176), (-1691, 6172), (-1694, 6167)], free)
    # hard apron in front of the loading doors (the wall closest to a street, party-free).
    # The dock wall of this hall lies just north of the cell line: the part inside this cell is
    # drawn here, c00_39.py draws the rest (clipped), so nothing leaves the cell.
    E = {e["i"]: e for e in wh.get("edges") or []}
    cand = [i for i in E if E[i].get("party", 0) < .5 and E[i].get("road_dist", 99) < 60]
    if cand:
        i = min(cand, key=lambda i: E[i].get("road_dist", 99))
        w = _wall(wh, i)
        if w:
            p, q, (nx, ny), ang, L = w
            if L > 4:
                g = shapely.buffer(shapely.LineString([p, q]), APRON, cap_style=2, join_style=2).intersection(cell_box(cell))
                if not g.is_empty:
                    m.drape("concrete", g, .07, 3.0, "#b6b2a8")
                # wheel stops at the door line, one per ~8 m like the doors themselves
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                bx = cell_box(cell)
                n = max(1, round(L / 8))
                for k in range(n):
                    u = (k + .5) * L / n
                    sx, sy = p[0] + ca * u + nx * 1.6, p[1] + sa * u + ny * 1.6
                    if not shapely.covers(bx, Point(sx, sy)): continue
                    m.box("concrete", (sx, sy, ground(sx, sy) + .17), (.25, 1.6, .14), rot=ang, color="#a09c92")


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    wh = _bld(cell, "w166923192")
    r = rng((wh or {}).get("id", cell), "park")
    # delivery vans along the dock wall, nose-in, 2.5 m out from the doors
    if wh is not None:
        E = {e["i"]: e for e in wh.get("edges") or []}
        cand = [i for i in E if E[i].get("party", 0) < .5 and E[i].get("road_dist", 99) < 60]
        if cand:
            i = min(cand, key=lambda i: E[i].get("road_dist", 99))
            w = _wall(wh, i)
            if w:
                p, q, (nx, ny), ang, L = w
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                vans = ["vehicles/ducato", "vehicles/minivan", "vehicles/ducato", "vehicles/saloon"]
                for k, vn in enumerate(vans):
                    u = (k + .5) * L / len(vans)
                    x, y = p[0] + ca * u + nx * 2.4, p[1] + sa * u + ny * 2.4
                    c = _cls(sf, x, y)
                    if c == "building": continue
                    out.append((vn, x, y, float(ground(x, y)) + _DZ.get(c or "", 0.0), ang + r.uniform(-4, 4), 1.0))
        # skip containers in the open yard at the west end of the hall
        for vn, x, y in (("furniture/container", -1772.5, 6162), ("furniture/container_green", -1777, 6168),
                         ("furniture/trashbag", -1769, 6166), ("furniture/cabinet", -1773.5, 6156.5)):
            if ok(x, y, ("yard", "industrial", "grass", "bare")):
                out.append((vn, x, y, z(x, y), r.uniform(0, 360), 1.0))
    # shed: a bag of waste and a steel bin by its door wall
    shed = _bld(cell, "w26667230")
    if shed is not None:
        w = _wall(shed, 2)                                  # the street side (road_dist 2.3)
        if w:
            p, q, (nx, ny), ang, L = w
            x, y = p[0] * .5 + q[0] * .5 + nx * 1.2, p[1] * .5 + q[1] * .5 + ny * 1.2
            if ok(x, y):
                out.append(("furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0))
                out.append(("furniture/trashbag", x - ny * 1.4, y + nx * 1.4, z(x - ny * 1.4, y + nx * 1.4), r.uniform(0, 360), 1.0))
    # the gate: bollards closing the track to cars, on the yard side
    for x, y in ((-1770, 6150), (-1768, 6152)):
        if ok(x, y, ("yard", "grass", "bare", "industrial")):
            out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
    return out