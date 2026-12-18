"""Cell c43_-22: the service yard south of the Околовръстен, where the offices, the small
house and the retail block meet the unclassified street.  The pavement along that street is
mapped and the Four Wind / 253 frontages already have it; what is missing is everything the
foot has to cross afterwards: no pad at 2939's south door, no court between Automax and the
house, no worn line from the pavement to any door, no bin, bench or rack anywhere in the
yard.  This file lays those; every pour stops off the asphalt and off the footprints."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

PAVE_Z = 0.13          # paved pads: same level as the mapped pavement
PATH_Z = 0.13          # worn desire-lines: the yard mottling reaches .115 and flips over lower drapes
GRASS_Z = 0.06
STRIP_Z = 0.08         # planted band in front of Four Wind, over the old-asphalt yard patches
COBBLE = ("#b6b2aa", "#aca8a0", "#bcb8b0", "#a4a098")
GRAVEL = ("#c9bea6", "#c0b59d", "#b6ab93")   # yard desire-lines are dirt, not white gravel

# paved pads: 2939's south pavement along the service road, the court between Automax's
# exposed shopfront and the house, and the apron along 2901's long south face
APRONS = [
    (6941.2, -5922.6, 6975.0, -5918.3),
    (6964.6, -5892.6, 6979.2, -5886.9),
    (6851.5, -5921.9, 6897.8, -5915.8),
]
# worn desire-lines: from the mapped pavement south into the yard, towards the doors
PATHS = [
    (((6916, -5942.5), (6913, -5930), (6911, -5916), (6910, -5893.5)), 1.4),
    (((6946, -5942.0), (6948, -5932), (6950, -5921.5)), 1.4),
    (((6930, -5942.0), (6928, -5932), (6927, -5925)), 1.2),
]
BENCHES = [                                   # x, y, facing deg (prop +x), ground dz
    (6908.0, -5942.2, 90, PAVE_Z),            # on the pavement pocket, looking at the street
    (6952.0, -5920.3, 270, PAVE_Z),           # at 2939's door, looking at the service road
]
BINS = [(6944.0, -5920.6, PAVE_Z), (6916.5, -5942.2, PAVE_Z), (6906.0, -5895.5, PATH_Z)]
CONTAINERS = [(6933.0, -5928.0, PATH_Z, 30), (6981.5, -5889.5, PATH_Z, 100)]
BOLLARDS = [(x, -5952.6, STRIP_Z) for x in range(6916, 6969, 4)]     # line in front of Four Wind
RACKS = [(6940.0, -5949.2, 0, PAVE_Z), (6948.5, -5920.8, 90, PAVE_Z)]


def _lane(cell, pad):
    """The check's traffic-lane union, widened by pad: my ground work stops off the asphalt."""
    near = SBox(*D.cells[cell]["bounds"]).buffer(30)
    G = [RO.line(r).buffer(r["width"] / 2 + pad, cap_style=2)
         for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(G) if G else Point(1e9, 1e9)


def _all_roads(cell, pad):
    """Every mapped line (also tracks and footways): furniture stays off all of them."""
    near = SBox(*D.cells[cell]["bounds"]).buffer(30)
    G = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + pad, cap_style=2)
         for r in D.roads if len(r["pts"]) > 1 and LineString([p[:2] for p in r["pts"]]).intersects(near)]
    return shapely.union_all(G) if G else Point(1e9, 1e9)


def _houses(cell, pad):
    near = SBox(*D.cells[cell]["bounds"]).buffer(30)
    G = [b.poly().buffer(pad) for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(G) if G else Point(1e9, 1e9)


def _patches(m, line, r, dz, tints, n):
    """A few darker / lighter pours so an apron is not one clean sheet."""
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s, a = r.uniform(1.2, 2.6), r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        m.drape("paving", shapely.Polygon(q), dz + 0.02, 2, r.choice(tints))


def build(cell, m, lod):
    lane = _lane(cell, 0.2)
    r = rng(cell, "apron")
    step = 4 if lod == 0 else 8
    for x0, y0, x1, y1 in APRONS:
        g = SBox(x0, y0, x1, y1).difference(lane)
        if g.is_empty or g.area < 2:
            continue
        for q in ([g] if g.geom_type == "Polygon" else g.geoms):
            if q.area < 2:
                continue
            m.drape("paving", q, PAVE_Z, step, r.choice(COBBLE))
            if lod == 0:
                _patches(m, LineString([(q.bounds[0], q.bounds[1]), (q.bounds[2], q.bounds[3])]), r, PAVE_Z, COBBLE, 3)
    # worn desire-lines across the yard
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1).difference(lane)
        if g.is_empty or g.area < 1:
            continue
        m.drape("gravel", g, PATH_Z, step, r.choice(GRAVEL))
        if lod == 0:
            m.drape("gravel", LineString(pts).buffer(w / 4, cap_style=1).difference(lane), PATH_Z + 0.02, 2, "#a3947a")
    # a planted band between the mapped pavement and the Four Wind wall: the yard there
    # carries old-asphalt patches that read as a dirty gutter in front of the shopfronts
    m.drape("grass", SBox(6913.5, -5953.6, 6972.5, -5952.05).difference(lane), STRIP_Z, step, "#93a06b")


def place(cell):
    lane = _all_roads(cell, 0.3)
    hs = _houses(cell, -0.3)
    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))
    for x, y, a, dz in BENCHES:
        if ok(x, y):
            yield "furniture/bench_iron", x, y, ground(x, y) + dz, a, 1.0
    for x, y, dz in BINS:
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + dz, 0, 1.0
    for x, y, dz, a in CONTAINERS:
        if ok(x, y):
            yield "furniture/container", x, y, ground(x, y) + dz, a, 1.0
    for x, y, dz in BOLLARDS:
        if ok(x, y):
            yield "furniture/bollard", x, y, ground(x, y) + dz, 0, 1.0
    for x, y, a, dz in RACKS:
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + dz, a, 1.0