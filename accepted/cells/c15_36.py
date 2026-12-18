"""c15_36 — Nadezhda 2 East, north part: бл.257 tower, бл.254/255 panels, ДГ 115
kindergarten, district administration (town hall), Верона restaurant, brownfield.
Hand-made details: worn dirt and small paved approaches, benches on the plaza and at the
town hall, a playground set in the kindergarten yard, a terrace for the restaurant,
waste-container groups at the panel staircase doors, litter on the brownfield."""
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

    # worn dirt aprons at the staircase doors of бл.254 and бл.255
    doors = {"w166929677": [(1356.3, 5670.5), (1368.7, 5657.9)],
             "w166929679": [(1363.8, 5776.1), (1375.1, 5788.2)]}
    b36 = {b.id: b for b in D.in_cell("buildings", cell)}
    for bid, pts in doors.items():
        b = b36.get(bid)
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

    # kindergarten: paved path from the gate to the yard, worn dirt to the equipment
    g = LineString([(1296, 5706), (1315, 5706), (1330, 5700), (1336, 5694)]).buffer(0.9, resolution=6)
    _lay(m, sf, "paving", g, 0.145)

    # Верона: terrace pad on the street side of the corner facade
    g = box(1205.5, 5769.5, 1212.5, 5776.5)
    _lay(m, sf, "paving", g, 0.145)

    # brownfield: truck ruts across the bare lot
    g = LineString([(1256, 5660), (1270, 5668), (1284, 5676)]).buffer(1.2, resolution=6)
    _lay(m, sf, "soil", g, 0.08)
    g = LineString([(1262, 5682), (1276, 5672)]).buffer(0.9, resolution=6)
    _lay(m, sf, "soil", g, 0.08)

# ---- props ------------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)

    # waste-container groups at the staircase doors
    groups = [(1356.3, 5670.5, 315.0), (1368.7, 5657.9, 315.0),
              (1363.8, 5776.1, 47.0), (1375.1, 5788.2, 47.0)]
    for x, y, rot in groups:
        t = math.radians(rot)
        tx, ty = math.cos(t), math.sin(t)
        for name, off in (("furniture/container", -1.1), ("furniture/container_green", 1.1),
                          ("furniture/bin_steel", 2.6)):
            px, py = x + tx * off, y + ty * off
            if _ok(cell, name, px, py, rot, 1.0):
                yield name, px, py, z_at(sf, px, py), rot + rng(px, py, "cont").uniform(-3, 3), 1.0

    # benches: plaza under the tower, along the north courtyard path, town hall, ДГ gate
    spots = [("furniture/bench", 1272.0, 5762.0, 180.0),
             ("furniture/bench_iron", 1300.0, 5750.0, 270.0),
             ("furniture/bench_iron", 1314.0, 5646.0, 135.0),
             ("furniture/bench", 1298.0, 5706.0, 0.0),
             ("furniture/bin_steel", 1274.0, 5761.0, 0.0)]
    for name, x, y, rot in spots:
        if _ok(cell, name, x, y, rot, 1.0):
            yield name, x, y, z_at(sf, x, y), rot + rng(x, y, "seat").uniform(-4, 4), 1.0

    # kindergarten yard: slide, swing and a spring rider (the point is inside the fence)
    for name, x, y, rot, sc in (("furniture/slide", 1334.0, 5691.0, 90.0, 0.85),
                                ("furniture/swing", 1338.0, 5688.0, 0.0, 0.85),
                                ("furniture/spring_rider", 1330.0, 5687.0, 180.0, 0.9)):
        if _ok(cell, name, x, y, rot, sc):
            yield name, x, y, z_at(sf, x, y), rot, sc

    # Верона terrace: two picnic tables and a bin on the pad
    for name, x, y, rot in (("furniture/picnic_table", 1208.0, 5772.0, 30.0),
                            ("furniture/picnic_table", 1210.5, 5774.0, 300.0),
                            ("furniture/bin_steel", 1206.5, 5770.0, 0.0)):
        if _ok(cell, name, x, y, rot, 1.0):
            yield name, x, y, z_at(sf, x, y), rot, 1.0

    # brownfield: a few bags of builder's waste and a concrete block
    for x, y, sc in ((1268.0, 5668.0, 1.1), (1272.0, 5671.0, 0.9), (1266.0, 5673.0, 1.0)):
        if _ok(cell, "furniture/trashbag", x, y, 0, sc):
            yield "furniture/trashbag", x, y, z_at(sf, x, y), rng(x, y, "bag").uniform(0, 360), sc
    if _ok(cell, "furniture/block", 1276.0, 5665.0, 20, 1.2):
        yield "furniture/block", 1276.0, 5665.0, z_at(sf, 1276.0, 5665.0), 20.0, 1.2

    # shrub clusters: town hall corner, ДГ fence, tower plaza, panel corners
    beds = [(1316.0, 5642.0), (1294.0, 5700.0), (1249.0, 5758.0), (1354.5, 5673.0), (1365.5, 5779.0)]
    for bx, by in beds:
        for i in range(3):
            a = rng(bx, by, "bed").uniform(0, 6.28)
            rr = rng(bx, by, "bedr").uniform(0.4, 1.6)
            px, py = bx + math.cos(a) * rr, by + math.sin(a) * rr
            sc = rng(px, py, "shrub").uniform(0.8, 1.25)
            name = "trees/shrub" if rng(px, py, "which").random() < .6 else "trees/shrub_b"
            if _ok(cell, name, px, py, 0, sc):
                yield name, px, py, z_at(sf, px, py), rng(px, py, "shrubrot").uniform(0, 360), sc