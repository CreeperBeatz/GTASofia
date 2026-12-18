"""Cell c43_-21: the edge of the estate where the ring road bends past Mercury Plaza.
The map has the blocks, the two carriageways of the Околовръстен and a planted park, but
nothing a pedestrian touches: no paved band between the Mercury shopfronts and the
service road that runs parallel to them, no pad in front of 618's south door, no path
through the park, no bench, no bin, no lamp off the street.  This file lays those
surfaces and the furniture; everything is clipped off the asphalt and off the footprints."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

PAVE_Z = 0.13          # paved aprons: same level as the mapped pavement
PATH_Z = 0.13          # park paths: the wood-floor litter/mottling reaches .10 and flips over lower drapes
GRASS_Z = 0.06
COBBLE = ("#b6b2aa", "#aca8a0", "#bcb8b0", "#a4a098")
GRAVEL = ("#dcd8d0", "#d2cec6", "#c8c4bc")

# paved aprons: Mercury's shopfront band along the SE edge, and the pad at 618's south door
APRONS = [
    ("p", ((6850.0, -5779.9), (6888.0, -5710.5), (6891.5, -5712.4), (6853.5, -5781.8))),
    ("b", 6799.4, -5659.9, 6818.7, -5655.6),
]
# gravel paths through the park: the east-west spine, the run down to Mercury's north
# face, and the link from 618's pad south to the dirt track
PATHS = [
    (((6830, -5632), (6844, -5628), (6860, -5624), (6876, -5620), (6892, -5616), (6906, -5612)), 1.6),
    (((6860, -5624), (6858, -5640), (6856, -5656), (6854, -5676), (6852, -5696)), 1.5),
    (((6808, -5658), (6808, -5672), (6810, -5686)), 1.4),
]
BENCHES = [                                   # x, y, facing deg (prop +x), ground dz
    (6847.0, -5626.6, 90, GRASS_Z),           # beside the spine, looking at it
    (6872.0, -5618.2, 270, GRASS_Z),          # other side of the spine, looking back
    (6854.5, -5694.0, 180, GRASS_Z),          # end of the run down to Mercury
    (6879.5, -5729.3, 310, PAVE_Z),           # on the shopfront band, looking at the car park
]
BINS = [(6845.5, -5629.5, GRASS_Z), (6853.5, -5697.5, GRASS_Z), (6869.5, -5747.5, PAVE_Z)]
RACKS = [(6838.0, -5772.0, 90, PAVE_Z), (6848.0, -5698.5, 90, GRASS_Z)]
LAMPS = [(6844.0, -5629.5, GRASS_Z), (6876.0, -5621.5, GRASS_Z), (6857.0, -5645.0, GRASS_Z),
         (6856.0, -5688.0, GRASS_Z), (6809.0, -5674.0, GRASS_Z), (6810.0, -5657.5, PAVE_Z)]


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
    for a in APRONS:
        g = (shapely.Polygon(a[1]) if a[0] == "p" else SBox(*a[1:])).difference(lane)
        if g.is_empty or g.area < 2:
            continue
        for q in ([g] if g.geom_type == "Polygon" else g.geoms):
            if q.area < 2:
                continue
            m.drape("paving", q, PAVE_Z, step, r.choice(COBBLE))
            if lod == 0:
                _patches(m, LineString([(q.bounds[0], q.bounds[1]), (q.bounds[2], q.bounds[3])]), r, PAVE_Z, COBBLE, 3)
    # the park: gravel paths with a worn centre line, nothing else touches the wood floor
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1).difference(lane)
        if g.is_empty or g.area < 1:
            continue
        m.drape("gravel", g, PATH_Z, step, r.choice(GRAVEL))
        if lod == 0:
            m.drape("gravel", LineString(pts).buffer(w / 4, cap_style=1).difference(lane), PATH_Z + 0.02, 2, "#c2b69c")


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
    for x, y, a, dz in RACKS:
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + dz, a, 1.0
    for x, y, dz in LAMPS:
        if ok(x, y):
            yield "lights/lamp_park", x, y, ground(x, y) + dz, 0, 1.0