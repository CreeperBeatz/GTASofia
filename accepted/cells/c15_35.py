"""c15_35 — Nadezhda 2 East, villa streets + бл.270/270А + church of the Holy Spirit.
Hand-made details: worn dirt at the panel staircase doors, footpaths (church -> playground,
through the west park), benches and a picnic spot in the parks, waste-container groups at
the stair entrances, shrub clusters at the block corners. Everything is kept out of the
traffic lanes; nothing is moved that the map already has."""
import math
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces, roads

# ---- surface helper: props stand on the surface they are on ----------------------
_PAVED = ("pavement", "path_paved", "steps")

def _cls(sf, x, y):
    for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "playground",
              "pitch", "flowerbed", "wood", "water", "tram_bed", "cycleway", "bare", "industrial",
              "yard", "grass", "building", "cut"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return "yard"

def z_at(sf, x, y):
    return ground(x, y) + (0.13 if _cls(sf, x, y) in _PAVED else 0.0)

_B = {}
def _in_building(cell, x, y):
    if cell not in _B:
        _B[cell] = [b.poly() for b in D.in_cell("buildings", cell)]
    p = Point(x, y)
    return any(b.bounds[0] - 3 <= x <= b.bounds[2] + 3 and b.bounds[1] - 3 <= y <= b.bounds[3] + 3 and b.contains(p) for b in _B[cell])

def _ok(cell, name, x, y, rot, sc):
    """name = "module/prop": not in a lane, not inside a building, and does not block a lane"""
    if roads.in_lane(x, y, .25) or _in_building(cell, x, y):
        return False
    return not roads.prop_blocks_lane(name, x, y, rot, sc)


def _lay(m, sf, mat, g, dz):
    """drape a ground detail, cutting away anything that would cover the carriageway"""
    car = sf.get("carriageway")
    if car is not None and not car.is_empty:
        g = g.difference(car)
    if not g.is_empty:
        m.drape(mat, g, dz, step=2.5)

# ---- ground details ---------------------------------------------------------------
def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "paths")
    b35 = {b.id: b for b in D.in_cell("buildings", cell)}

    # worn dirt aprons at the staircase doors of the two panel blocks: a small pad
    # plus a stub towards the street side (away from the block centre)
    doors = {"w166929785": [(1333.8, 5495.6), (1348.2, 5507.0), (1362.0, 5517.9), (1376.4, 5529.3), (1393.3, 5542.6)],
             "w166929798": [(1388.9, 5431.0), (1373.3, 5451.9)]}
    for bid, pts in doors.items():
        b = b35.get(bid)
        if b is None:
            continue
        cx, cy = b.poly().centroid.coords[0]
        for x, y in pts:
            dx, dy = x - cx, y - cy
            L = math.hypot(dx, dy) or 1.0
            dx, dy = dx / L, dy / L
            seg = LineString([(x - dx * 1.5, y - dy * 1.5), (x + dx * 3.5, y + dy * 3.5)])
            g = seg.buffer(1.6, resolution=6).union(Point(x, y).buffer(2.0, resolution=8))
            _lay(m, sf, "soil", g, 0.14)

    # church square -> playground: the trodden line between the two
    g = LineString([(1348, 5542), (1356, 5552), (1362, 5560)]).buffer(1.0, resolution=6)
    _lay(m, sf, "soil", g, 0.14)

    # west park: one diagonal footpath from the street into the grove
    g = LineString([(1218, 5538), (1245, 5565), (1268, 5592)]).buffer(0.9, resolution=6)
    _lay(m, sf, "soil", g, 0.14)

    # a few worn patches where the grass between the villas is walked on
    for x, y, rr in ((1300, 5470, 2.2), (1315, 5530, 1.8), (1287, 5548, 2.0)):
        _lay(m, sf, "soil", Point(x, y).buffer(rr, resolution=8), 0.13)

# ---- props ------------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)

    # waste-container groups at two staircase entrances + a steel bin each
    groups = [(1348.2, 5507.0, 40.0), (1373.3, 5451.9, 125.0)]
    for x, y, rot in groups:
        t = math.radians(rot)
        tx, ty = math.cos(t), math.sin(t)
        for i, (name, off, sc) in enumerate((("furniture/container", -1.1, 1.0),
                                             ("furniture/container_green", 1.1, 1.0),
                                             ("furniture/bin_steel", 2.6, 1.0))):
            px, py = x + tx * off, y + ty * off
            if _ok(cell, name, px, py, rot, sc):
                yield name, px, py, z_at(sf, px, py), rot + rng(px, py, "cont").uniform(-3, 3), sc

    # benches on the church square, looking at the church
    for x, y, rot in ((1338.0, 5543.5, 90.0), (1331.5, 5540.0, 90.0)):
        if _ok(cell, "furniture/bench", x, y, rot, 1.0):
            yield "furniture/bench_iron", x, y, z_at(sf, x, y), rot, 1.0
    # a bench at the west edge of the playground, facing the children
    x, y, rot = 1350.0, 5556.0, 90.0
    if _ok(cell, "furniture/bench", x, y, rot, 1.0):
        yield "furniture/bench", x, y, z_at(sf, x, y), rot, 1.0
    if _ok(cell, "furniture/bin_steel", 1352.5, 5554.5, 0, 1.0):
        yield "furniture/bin_steel", 1352.5, 5554.5, z_at(sf, 1352.5, 5554.5), 0, 1.0

    # west park: picnic table by the footpath + two benches under the trees
    spots = [("furniture/picnic_table", 1256.0, 5562.0, 15.0, 1.0),
             ("furniture/bench", 1262.0, 5585.0, 200.0, 1.0),
             ("furniture/bench_iron", 1240.0, 5560.0, 20.0, 1.0),
             ("furniture/bin_steel", 1258.5, 5560.0, 0.0, 1.0)]
    for name, x, y, rot, sc in spots:
        if _ok(cell, name, x, y, rot, sc):
            yield name, x, y, z_at(sf, x, y), rot + rng(x, y, "seat").uniform(-4, 4), sc

    # shrub clusters at the block corners and by the church path
    beds = [(1332.0, 5493.0), (1350.0, 5510.0), (1385.0, 5436.0), (1362.0, 5543.0), (1216.0, 5540.0)]
    for bx, by in beds:
        for i in range(3):
            a = rng(bx, by, "bed").uniform(0, 6.28)
            rr = rng(bx, by, "bedr").uniform(0.4, 1.6)
            px, py = bx + math.cos(a) * rr, by + math.sin(a) * rr
            sc = rng(px, py, "shrub").uniform(0.8, 1.25)
            name = "trees/shrub" if rng(px, py, "which").random() < .6 else "trees/shrub_b"
            if _ok(cell, name, px, py, 0, sc):
                yield name, px, py, z_at(sf, px, py), rng(px, py, "shrubrot").uniform(0, 360), sc