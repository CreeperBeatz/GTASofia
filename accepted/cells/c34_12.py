"""c34_12 - the north end: the park with the Vyznesenie Gospodne church, the
Romanian embassy along bul. Mihai Eminescu, the Eminescu bust plaza, and the
1920s-30s streets Tsar Ivan Asen II / Boycho voyvoda.

Hand-made details (this file stands alone):
  build(): gravel loop and two cross walks through the park, a paved forecourt
           around the church, the paved plaza round the Eminescu bust, worn
           spurs in the courtyards, entrance aprons.
  place(): benches on the plaza facing the bust, two more on the park loop.
Heights come from ground(x, y); nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

# named sizes
PATH_W = 1.0            # half-width of a worn courtyard spur
PARK_W = 1.3            # half-width of the park walks
APRON_W = 0.95          # half-width of the concrete slab in front of an entrance
APRON_OFF = 1.25        # centre of that slab, out from the wall
PLAZA_R = 5.5           # paved plaza round the bust
CHURCH_R = 4.0          # paved forecourt around the church
DZ_PATH, DZ_APRON, DZ_PAVE = 0.09, 0.10, 0.12
MEMORIAL = (5127.22, 934.97)


def _parts(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]


def _walks(S):
    gs = [S[c] for c in ("pavement", "path_paved", "cycleway", "steps") if S.get(c) is not None and not S[c].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _z_on(S, x, y):
    """ground + the dz of the surface the point stands on (pavement 0.13, soft 0.06)."""
    for c, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("yard", .06), ("grass", .06), ("wood", .06), ("path_unpaved", .02)):
        g = S.get(c)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


def _clean(shape, S, clip):
    """off the asphalt, off the buildings, inside the cell"""
    shape = shape.intersection(clip)
    road, blg = S.get("carriageway"), S.get("building")
    if road is not None:
        shape = shape.difference(road)
    if blg is not None:
        shape = shape.difference(blg.buffer(0.05))
    return shape


def _spur(m, yd, walk, road, clip, r, step):
    """one worn gravel path from a courtyard to the nearest pavement, never across asphalt"""
    a, b = nearest_points(yd, walk)
    ln = LineString([a, b])
    if ln.length < 2.5 or ln.length > 60 or ln.intersects(road):
        return
    p0, p1 = ln.interpolate(1.5), ln.interpolate(max(1.6, ln.length - 0.6))
    shape = LineString([p0, p1]).buffer(PATH_W * (0.8 + 0.4 * r.random()), cap_style=1).intersection(clip)
    shape = shape.difference(road.buffer(0.25)) if not shape.is_empty else shape
    if shape.area > 4:
        m.drape("gravel", shape, DZ_PATH, step)


def _apron(m, b, S, clip, step):
    """concrete slab along the middle of the edge that faces the street / its courtyard"""
    e = b.main_edge()
    if e.get("road_dist", 99) > 30:
        return
    R = b.ring
    p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
    n = e["normal"]
    mid = lambda t: (p[0] + (q[0] - p[0]) * t + n[0] * APRON_OFF, p[1] + (q[1] - p[1]) * t + n[1] * APRON_OFF)
    line = LineString([mid(.18), mid(.5), mid(.82)])
    shape = _clean(line.buffer(APRON_W, cap_style=1), S, clip)
    if not shape.is_empty and shape.area > 2:
        m.drape("concrete", shape, DZ_APRON, step)


def _park(m, S, clip, step):
    """gravel loop inside the park edge plus one walk each way through it"""
    park = None
    for a in D.in_cell("areas", CELL):
        if a["kind"] == "leisure=park":
            park = shapely.Polygon(a["ring"])
    if park is None:
        return
    blg = S.get("building")
    loop = park.buffer(-3.0).difference(park.buffer(-3.0 - 2.6))
    if blg is not None:
        loop = loop.difference(blg)
    cross = shapely.union_all([
        LineString([(park.bounds[0] + 1, park.centroid.y + 8), (park.bounds[2] - 1, park.centroid.y + 8)]).buffer(PARK_W),
        LineString([(park.bounds[0] + 20, park.bounds[1] + 1), (park.bounds[0] + 20, park.bounds[3] - 1)]).buffer(PARK_W)])
    walks = _clean(shapely.union_all([loop, cross]), S, clip)
    if not walks.is_empty:
        m.drape("gravel", walks, DZ_PATH, step)


def _church(m, S, clip, step):
    """paved forecourt around the church in the park"""
    f = D.by_id["w259047586"].poly()
    court = _clean(f.buffer(CHURCH_R, 12).difference(f), S, clip)
    if not court.is_empty and court.area > 10:
        m.drape("paving_slab", court, DZ_PAVE, 2 if step < 4 else step)


def _plaza(m, S, clip, step):
    """the paved plaza round the Mihai Eminescu bust"""
    plaza = _clean(Point(*MEMORIAL).buffer(PLAZA_R, 24), S, clip)
    if not plaza.is_empty and plaza.area > 10:
        m.drape("paving_slab", plaza, DZ_PAVE, 2 if step < 4 else step)


CELL = "c34_12"


def build(cell, m, lod):
    global CELL
    CELL = cell
    S = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = box(x0 + .5, y0 + .5, x1 - .5, y1 - .5)
    r = rng(cell, "a6")
    step = 4 if lod == 0 else 8
    road = S.get("carriageway")
    walk = _walks(S)

    # worn spurs: courtyards more than 2 m from any pavement and not across the road;
    # big courtyards also get a spine from that junction to their middle
    for yd in _parts(S.get("yard")):
        if yd.area < 60:
            continue
        a, b = nearest_points(yd, walk)
        ln = LineString([a, b])
        if ln.length > 2.0:
            _spur(m, yd, walk, road, clip, r, step)
        if yd.area > 400:
            mid = yd.representative_point()
            shape = LineString([a, mid]).buffer(PATH_W * .85, cap_style=1).intersection(clip)
            if not shape.is_empty and shape.area > 4:
                m.drape("gravel", shape, DZ_PATH, step)

    # entrance aprons on every building that faces a street (near view only)
    if lod == 0:
        for b in D.in_cell("buildings", cell):
            _apron(m, b, S, clip, 2)

    _park(m, S, clip, step)
    _church(m, S, clip, step)
    _plaza(m, S, clip, step)
    m.cover(*[b["id"] for b in D.in_cell("buildings", cell)])


def place(cell):
    from ks import roads
    S = surfaces(cell)
    blg = [b.poly() for b in D.buildings if shapely.box(*D.cells[cell]["bounds"]).intersects(b.poly())]
    r = rng(cell, "a6p")
    F = "furniture/"

    def ok(x, y):
        return not roads.in_lane(x, y, .4) and not any(g.contains(Point(x, y)) for g in blg)

    # benches on the plaza, facing the bust from south-east and north-west
    mx, my = MEMORIAL
    for dx, dy in ((-3.4, -2.6), (2.8, 3.4)):
        bx, by = mx + dx, my + dy
        if not ok(bx, by):
            continue
        rot = math.degrees(math.atan2(my - by, mx - bx))
        yield F + "bench_iron", bx, by, _z_on(S, bx, by), rot, 1.0

    # two more benches on the park loop, looking at the church and into the park
    park = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=park":
            park = shapely.Polygon(a["ring"])
    if park is not None:
        cx, cy = park.centroid.x, park.centroid.y
        for dx, dy in ((-14.0, -10.0), (16.0, 12.0)):
            bx, by = cx + dx, cy + dy
            if not ok(bx, by) or not park.contains(Point(bx, by)):
                continue
            tx, ty = cx, cy
            rot = math.degrees(math.atan2(ty - by, tx - bx))
            yield F + "bench", bx, by, _z_on(S, bx, by), rot, 1.0