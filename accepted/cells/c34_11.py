"""c34_11 - zh.k. Yavorov middle part: rows of 1960-70s blocks (bl. 29-48, 64, 65)
with paved walks already mapped, three playgrounds in the yards and the small
civic house of the Dimcho Debelyanov cultural centre at bl. 29.

Hand-made details (this file stands alone):
  build(): worn gravel spurs / spines in the big unpaved courtyards, sand
           playground pads, a paved forecourt in front of the civic house.
  place(): playground sets on the pads, benches facing each playground, two
           benches on the civic forecourt.
Heights come from ground(x, y); nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

# named sizes
PATH_W = 1.0            # half-width of a worn courtyard spur
APRON_W = 0.95          # half-width of the concrete slab in front of an entrance
APRON_OFF = 1.25        # centre of that slab, out from the wall
PAD_R = 6.0             # playground sand pad radius
FORE_R = 5.0            # paved forecourt around the civic house
DZ_PATH, DZ_APRON, DZ_PAD, DZ_PAVE = 0.09, 0.10, 0.09, 0.12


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
    shape = line.buffer(APRON_W, cap_style=1).intersection(clip)
    road, blg = S.get("carriageway"), S.get("building")
    if road is not None:
        shape = shape.difference(road)
    if blg is not None:
        shape = shape.difference(blg.buffer(0.05))
    if not shape.is_empty and shape.area > 2:
        m.drape("concrete", shape, DZ_APRON, step)


def _pads(m, S, clip, step):
    """sand pads under the mapped playgrounds; kept off asphalt and buildings"""
    road, blg = S.get("carriageway"), S.get("building")
    for p in D.points.get("playground", ()):
        if p["cell"] != CELL:
            continue
        pad = Point(p["x"], p["y"]).buffer(PAD_R, 20).intersection(clip)
        if road is not None:
            pad = pad.difference(road)
        if blg is not None:
            pad = pad.difference(blg)
        if pad.area > 25:
            m.drape("sand", pad, DZ_PAD, step)


def _civic(m, S, clip, step):
    """paved forecourt around the Dimcho Debelyanov civic house (bl. 29)"""
    f = D.by_id["w259048853"].poly()
    if not f.intersects(clip):
        return
    court = f.buffer(FORE_R, 12).difference(f).intersection(clip)
    road, blg = S.get("carriageway"), S.get("building")
    if road is not None:
        court = court.difference(road)
    if blg is not None:
        court = court.difference(blg.buffer(0.05))
    if not court.is_empty and court.area > 10:
        m.drape("paving_slab", court, DZ_PAVE, 2 if step < 4 else step)


CELL = "c34_11"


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

    # entrance aprons on every building that faces a street
    for b in D.in_cell("buildings", cell):
        _apron(m, b, S, clip, 2 if lod == 0 else 4)

    _pads(m, S, clip, step)
    _civic(m, S, clip, step)
    m.cover(*[b["id"] for b in D.in_cell("buildings", cell)])


def place(cell):
    from ks import roads
    S = surfaces(cell)
    walk = _walks(S)
    blg = [b.poly() for b in D.buildings if shapely.box(*D.cells[cell]["bounds"]).intersects(b.poly())]
    r = rng(cell, "a6p")
    F = "furniture/"
    sets = ((F + "swing", -2.3, 0.6), (F + "slide", 2.5, 1.1), (F + "climbing_frame", 0.3, -2.7),
            (F + "seesaw", 2.1, -2.2), (F + "spring_rider", -1.6, -2.6))
    for p in D.points.get("playground", ()):
        if p["cell"] != cell:
            continue
        x, y = p["x"], p["y"]
        z = ground(x, y) + DZ_PAD
        rot = r.uniform(0, 360)
        for name, dx, dy in r.sample(sets, 4):
            xx, yy = x + dx * math.cos(math.radians(rot)) - dy * math.sin(math.radians(rot)), \
                     y + dx * math.sin(math.radians(rot)) + dy * math.cos(math.radians(rot))
            if roads.in_lane(xx, yy, .4) or any(g.contains(Point(xx, yy)) for g in blg):
                continue
            yield name, xx, yy, z, (rot + r.uniform(-20, 20)) % 360, .9 + .15 * r.random()
        # a bench between playground and pavement, looking back at the playground
        b = nearest_points(Point(x, y), walk)[1]
        for t in (.62, .5, .75, .4):
            bx, by = x + (b.x - x) * t, y + (b.y - y) * t
            if roads.in_lane(bx, by, .4) or any(g.contains(Point(bx, by)) for g in blg):
                continue
            rot = math.degrees(math.atan2(y - by, x - bx))
            yield F + "bench_iron" if r.random() < .6 else F + "bench", bx, by, _z_on(S, bx, by), rot, .95 + .12 * r.random()
            break

    # two benches on the civic forecourt, facing the house from the south
    f = D.by_id["w259048853"].poly()
    cx, cy = f.centroid.x, f.centroid.y
    for dx in (-3.2, 3.2):
        bx, by = cx + dx, cy - FORE_R + 1.6
        if roads.in_lane(bx, by, .4) or any(g.contains(Point(bx, by)) for g in blg):
            continue
        rot = math.degrees(math.atan2(cy - by, cx - bx))
        yield F + "bench_iron", bx, by, _z_on(S, bx, by), rot, 1.0