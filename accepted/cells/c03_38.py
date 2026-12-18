"""c03_38: the cemetery park by the Bakena fabrika memorial.
The church (w45744730) stands at the north-east end; service roads and a paved path
grid run through grass and old wood. This cell adds the small things a working
Sofia cemetery has: a couple of flowerbeds by the church, iron benches along the
paved paths, park lamps along the service roads, steel bins by the parking and the
church door, an information board, and thuja between the beds and the church wall.
Standalone file: helpers are copied, not imported from other gen/cells."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, Mesh, ground, rng, surfaces, cell_box
from ks import roads as RO

SOIL_DZ = .09           # above the grass drape (.06) so worn soil shows
KERB_H = .18
FLOWERS = ["#a8524a", "#b8923f", "#cfc9ba", "#6f568e", "#8e5a3b", "#96455e", "#a89848"]
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06}
CHURCH = "w45744730"


def _dbl(m, mat, A, B, C, Dp, color=None):
    m.tri(mat, [A, B, C, A, C, Dp, C, B, A, Dp, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _bxy(cell):
    return D.cells[cell]["bounds"]


def _sur(cell):
    bx = cell_box(cell)
    return {k: g.intersection(bx) if g is not None else None for k, g in surfaces(cell).items()}


def _cls_at(sf, x, y):
    pt = Point(x, y)
    for k in ("path_paved", "pavement", "grass", "yard", "wood"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _church_poly():
    b = D.by_id[CHURCH]
    return shapely.Polygon(b["ring"], b.get("holes") or [])


def build(cell, m, lod):
    """Flowerbeds in front of the church. lod 1: soil only, no kerbs or flowers."""
    if cell != "c03_38":
        return
    sf = _sur(cell)
    grass = sf.get("grass")
    if grass is None or grass.is_empty:
        return
    r = rng("c03_38", "beds")
    church = _church_poly()
    lane = _lane(cell)
    shapely.prepare(lane)
    # candidate bed centres: on a ring 4..7 m out from the church wall, on grass, out of the lanes
    cands = []
    ring = church.exterior
    n = max(6, int(ring.length / 6))
    for i in range(n):
        p = ring.interpolate(i * ring.length / n)
        nx, ny = p.x - church.centroid.x, p.y - church.centroid.y
        d = math.hypot(nx, ny) or 1.0
        for dist in (4.5, 6.0):
            q = (p.x + nx / d * dist, p.y + ny / d * dist)
            if grass.contains(Point(*q)) and not lane.contains(Point(*q)):
                cands.append(q)
    made = 0
    for q in cands:
        if made >= 3:
            break
        if any(math.dist(q, w) < 9 for w in cands[:made]):
            continue
        g = Point(*q).buffer(r.uniform(2.0, 2.6), 16).intersection(grass)
        if g.is_empty or g.area < 8:
            continue
        made += 1
        if g.geom_type != "Polygon":
            g = max(g.geoms, key=lambda x: x.area)
        m.drape("soil", g, SOIL_DZ, 3)
        if lod:
            continue
        ring2 = list(g.simplify(.35).exterior.coords)
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring2,
                closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
        inner = g.buffer(-.4)
        x0, y0, x1, y1 = inner.bounds
        for _ in range(max(6, min(16, int(g.area / 2.5)))):
            for _ in range(6):
                cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                if inner.contains(Point(cx, cy)):
                    break
            else:
                continue
            _clump(m, cx, cy, ground(cx, cy) + SOIL_DZ,
                   r.uniform(.3, .55), r.uniform(.14, .26), r.choice(FLOWERS))


def _lane(cell):
    """Traffic lanes near this cell, exactly the way the checker builds them."""
    near = shapely.box(*_bxy(cell)).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
          and RO.line(r).intersects(near)]
    return unary_union(gs) if gs else shapely.Point(1e7, 1e7)


def place(cell):
    """Benches along the paved paths, park lamps along the service roads,
    bins and a board by the parking, thuja by the church. Nothing in a lane."""
    if cell != "c03_38":
        return
    sf = _sur(cell)
    grass = sf.get("grass")
    if grass is None:
        return
    shapely.prepare(grass)
    lane = _lane(cell)
    blds = unary_union([b.poly() for b in D.buildings
                        if b.poly().intersects(shapely.box(*_bxy(cell)).buffer(30))])
    shapely.prepare(blds)
    ok = lambda x, y: (grass.contains(Point(x, y)) and not lane.contains(Point(x, y))
                       and not blds.contains(Point(x, y)))
    z = lambda x, y: ground(x, y) + DZ.get(_cls_at(sf, x, y) or "grass", .06)
    r = rng("c03_38", "props")

    # ---- iron benches every ~20 m along the paved path edges, turned to the path
    paths = sf.get("path_paved")
    if paths is not None and not paths.is_empty:
        polys = [paths] if paths.geom_type == "Polygon" else list(paths.geoms)
        for g in polys:
            ln = g.exterior
            step = 20.0
            for i in range(max(1, int(ln.length / step))):
                p = ln.interpolate((i + .5) * step)
                for side in (1, -1):
                    t = shapely.line_locate_point(ln, p)
                    a = shapely.line_interpolate_point(ln, max(0, t - .5))
                    b2 = shapely.line_interpolate_point(ln, min(ln.length, t + .5))
                    ang = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x)) + 90 * side
                    q = (p.x + math.cos(math.radians(ang)) * 1.7,
                         p.y + math.sin(math.radians(ang)) * 1.7)
                    if not ok(*q):
                        continue
                    if any(math.dist(q, s) < 6 for s in _used):
                        continue
                    _used.append(q)
                    rot = math.degrees(math.atan2(p.y - q[1], p.x - q[0]))
                    yield "furniture/bench_iron", q[0], q[1], z(*q), rot + r.uniform(-4, 4), .95 + .1 * r.random()

    # ---- park lamps every ~45 m beside the service roads (no light_pole data here)
    for rd in D.roads:
        if rd.get("kind") != "service" or rd.get("width", 0) > 5.5:
            continue
        ln = RO.line(rd)
        if not ln.intersects(shapely.box(*_bxy(cell))):
            continue
        step = 70.0
        for i in range(max(1, int(ln.length / step))):
            p = ln.interpolate((i + .5) * step)
            t = shapely.line_locate_point(ln, p)
            a = shapely.line_interpolate_point(ln, max(0, t - .5))
            b2 = shapely.line_interpolate_point(ln, min(ln.length, t + .5))
            ang = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x)) + 90
            for side in (1, -1):
                aa = ang + 180 * (side < 0)
                q = (p.x + math.cos(math.radians(aa)) * 2.7,
                     p.y + math.sin(math.radians(aa)) * 2.7)
                if ok(*q):
                    _used.append(q)
                    yield "lights/lamp_park", q[0], q[1], z(*q), aa, 1.0
                    break

    # ---- steel bins: one by the church door side, one by the parking
    church = _church_poly()
    cp = church.centroid
    for q in ((-1041.5, 6038.5),):                       # parking corner (parking surface is right here)
        if ok(*q):
            yield "furniture/bin_steel", q[0], q[1], ground(*q) + .06, r.uniform(0, 360), 1.0
    for dist in (3.0,):                                   # church door: on the path side, out of the lane
        p = church.exterior.interpolate(church.exterior.length * .45)
        nx, ny = p.x - cp.x, p.y - cp.y
        d = math.hypot(nx, ny) or 1
        q = (p.x + nx / d * dist, p.y + ny / d * dist)
        if ok(*q):
            yield "furniture/bin_steel", q[0], q[1], z(*q), r.uniform(0, 360), 1.0

    # ---- information board where the path meets the parking
    pk = sf.get("parking")
    if pk is not None and not pk.is_empty:
        pp = pk.centroid
        d = math.dist((pp.x, pp.y), (cp.x, cp.y)) or 1
        q = (pp.x + (cp.x - pp.x) / d * 3.5, pp.y + (cp.y - pp.y) / d * 3.5)
        if ok(*q):
            yield "furniture/info_board", q[0], q[1], z(*q), math.degrees(math.atan2(cp.y - q[1], cp.x - q[0])), 1.0

    # ---- thuja between the church wall and the flowerbeds, never near the door
    cb = D.by_id[CHURCH]
    door = None
    for en in cb.get("pois") or []:
        ei = en.get("edge")
        if ei is not None and 0 <= ei < len(cb["edges"]):
            n = len(cb["ring"])
            p0 = cb["ring"][(ei - 1) % n]
            p1 = cb["ring"][ei]
            t = min(1.0, (en.get("at") or 0) / (math.dist(p0, p1) or 1))
            door = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
    for i in range(8):
        p = church.exterior.interpolate((i + .5) * church.exterior.length / 8)
        nx, ny = p.x - cp.x, p.y - cp.y
        d = math.hypot(nx, ny) or 1
        q = (p.x + nx / d * 2.6, p.y + ny / d * 2.6)
        if door and math.dist(q, door) < 7:
            continue
        if ok(*q):
            yield "trees/thuja", q[0], q[1], ground(*q) + .06, r.uniform(0, 360), .8 + .3 * r.random()


_used = []