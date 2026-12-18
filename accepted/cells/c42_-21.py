"""Cell c42_-21: the 1970-80s panel estate between the two service streets.
The map data gives the blocks, the roads and a big bare lot to the south, but nothing
between kerb and wall: no pavement in front of 614/616/617, no yard surface in the
U-court of 616, no bench, no bin, no lamp.  This file lays the paved aprons the blocks
were built with, a gravel yard + playground in the 616 court, worn desire-lines from the
court and the block doors down to the dirt track, and the street furniture that makes an
estate feel lived in.  Nothing stands in a traffic lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

PAVE_Z = 0.13          # paved aprons: same level as the mapped pavement
GRAV_Z = 0.13          # court gravel: the grass mottling reaches .115 and flips over lower drapes
SAND_Z = 0.15          # playground sand: a step over the court gravel
GRASS_Z = 0.06
COBBLE = ("#b6b2aa", "#aca8a0", "#bcb8b0", "#a4a098")
GRAVEL = ("#dcd8d0", "#d2cec6", "#c8c4bc")

# paved aprons (x0, y0, x1, y1), clipped against the carriageway afterwards
APRONS = [
    (6602.5, -5611.5, 6662.0, -5605.5),    # P0: front of 614, north road side
    (6662.5, -5612.0, 6774.5, -5605.8),    # P1: front of 616 and 617 (road B cuts it in two)
    (6737.9, -5652.0, 6752.5, -5607.0),    # P2: yard strip east of road B, west of 617
    (6727.6, -5655.0, 6732.8, -5612.0),    # P3: strip west of road B, east of 616
    (6752.0, -5660.0, 6775.0, -5655.6),    # P4: 617 south apron
    (6638.6, -5737.0, 6643.9, -5646.0),    # PS: service strip east of 613 / 646
    (6654.5, -5643.0, 6662.0, -5611.8),    # P7: west side frontage of 616
]
COURT = (6680.0, -5656.0, 6708.0, -5629.0)     # gravel yard inside the U of 616
SAND = (6686.0, -5650.0, 6702.0, -5636.0)      # playground sand on the gravel
# worn desire-lines: court mouth / block doors -> dirt track to the south
PATHS = [
    (((6694, -5657), (6690, -5668), (6682, -5677), (6675, -5683)), 1.5),
    (((6760, -5657), (6758, -5670), (6755, -5684), (6752, -5698)), 1.4),
    (((6700, -5657), (6706, -5666), (6712, -5674)), 1.4),
    (((6656, -5644), (6657, -5660), (6658, -5674)), 1.2),
]
BENCHES = [                                   # x, y, facing deg, ground dz
    (6681.5, -5634, 0, GRAV_Z),
    (6706, -5636, 180, GRAV_Z),
    (6690, -5608.8, 90, PAVE_Z),
    (6745, -5608.8, 90, PAVE_Z),
    (6763, -5658, 270, PAVE_Z),
    (6620, -5608.5, 90, PAVE_Z),
]
BINS = [(6686, -5630, GRAV_Z), (6750, -5654, GRASS_Z), (6651, -5733, GRASS_Z), (6624, -5610.5, PAVE_Z)]
CONTAINERS = [(6704, -5652, GRAV_Z, 15), (6730, -5660, GRASS_Z, 70), (6650, -5732, GRASS_Z, 105)]
LAMPS = [(6664, -5609, PAVE_Z), (6745, -5609, PAVE_Z), (6748, -5640, PAVE_Z), (6730, -5630, PAVE_Z),
         (6760, -5658, PAVE_Z), (6640.5, -5668, PAVE_Z), (6606, -5608.5, PAVE_Z), (6658, -5630, PAVE_Z)]
PLAY = [("slide", 6690, -5642, 90), ("swing", 6697, -5642, 90), ("climbing_frame", 6693, -5647, 0),
        ("spring_rider", 6688, -5648, 45)]
RACKS = [(6684, -5652, 0, GRAV_Z), (6704, -5631, 90, GRAV_Z)]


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
    # the U-court of 616: gravel yard and a playground on sand
    g = SBox(*COURT).difference(lane)
    if not g.is_empty:
        m.drape("gravel", g, GRAV_Z, step, r.choice(GRAVEL))
        s = SBox(*SAND)
        m.drape("sand", s, SAND_Z, step, "#d8d2c6")
        if lod == 0:
            for _ in range(6):                       # worn patches on the yard gravel
                p = g.representative_point()
                q = Point(r.uniform(COURT[0], COURT[2]), r.uniform(COURT[1], COURT[3])).buffer(r.uniform(1.5, 3.0))
                m.drape("gravel", q.intersection(g), GRAV_Z + 0.02, 2, r.choice(GRAVEL))
    # worn desire-lines down to the dirt track
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1).difference(lane)
        if g.is_empty or g.area < 1:
            continue
        m.drape("gravel", g, GRAV_Z, step, r.choice(GRAVEL))
        if lod == 0:
            m.drape("gravel", LineString(pts).buffer(w / 4, cap_style=1).difference(lane), GRAV_Z + 0.02, 2,
                    "#c2b69c")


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
    for x, y, dz in LAMPS:
        if ok(x, y):
            yield "lights/lamp_park", x, y, ground(x, y) + dz, 0, 1.0
    for n, x, y, a in PLAY:
        if ok(x, y):
            yield "furniture/" + n, x, y, ground(x, y) + SAND_Z, a, 1.0
    for x, y, a, dz in RACKS:
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + dz, a, 1.0