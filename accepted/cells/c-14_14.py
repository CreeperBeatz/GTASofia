"""c-14_14 - a fenced workshop plot on ул. Производствена at the north-west edge:
one 30 m hall behind a wall, a gate on the service road loop. Details: worn paths from
the gate and the yard to the doors, waste containers, parked cars on the shoulder,
rubble and crates where the plot has no use for a corner."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_DZ = .10


def _sf(cell):
    return surfaces(cell)


def _z(cell, x, y):
    z = float(ground(x, y))
    s = _sf(cell)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                    ("path_unpaved", .02), ("carriageway", .0), ("parking", .0),
                    ("yard", .06), ("grass", .06), ("wood", .06), ("industrial", .06),
                    ("bare", .02)):
        g = s.get(cls)
        if g is not None and g.contains(Point(x, y)):
            return z + dz
    return z + .06


def _clean(cell, g):
    s = _sf(cell)
    for cls in ("carriageway", "building", "water", "tram_bed"):
        o = s.get(cls)
        if o is not None:
            g = g.difference(o.buffer(.6 if cls == "carriageway" else .25))
    return g


def _worn(m, cell, lines, w=1.2):
    """Worn dirt strips; drape step 6 m so a narrow diagonal strip does not get
    cut into slivers with zigzag holes on the 2 m terrain grid."""
    cb = cell_box(cell)
    for seg in lines:
        g = _clean(cell, LineString(seg).buffer(w / 2, cap_style=2)).intersection(cb)
        if not g.is_empty and g.area > .4:
            m.drape("soil", g, SOIL_DZ, 6.0)


def _crate(m, x, y, rot, r):
    z = float(ground(x, y)) + .06
    h = .55 + r.random() * .35
    m.box("wood", (x, y, z + h / 2), (1.0, .7, h), rot, "#8d7a5c" if r.random() < .5 else "#7c6a4e", bottom=False)


def _rubble(m, x, y, r):
    """A small pile of broken brick and concrete - every half-used plot has one."""
    z = float(ground(x, y)) + .06
    for k in range(r.randint(4, 7)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0, 1.1)
        px, py = x + math.cos(a) * d, y + math.sin(a) * d
        s = r.uniform(.25, .6)
        m.box("brick" if r.random() < .5 else "concrete",
              (px, py, z + r.uniform(.08, .2)), (s, s * .7, r.uniform(.12, .25)),
              r.uniform(0, 180), "#a8604a" if r.random() < .4 else "#9b978d")


def build(cell, m, lod):
    r = rng(cell, "detail")
    # worn paths: gate -> hall door, yard -> the north road, west side -> loop road
    _worn(m, cell, [((-4485.7, 1331.4), (-4488.5, 1337.5), (-4490.5, 1341.0)),
                    ((-4472.0, 1365.0), (-4476.0, 1385.0), (-4479.0, 1395.0)),
                    ((-4494.0, 1341.0), (-4508.0, 1348.0), (-4520.0, 1356.0))], w=1.3)
    if lod >= 1: return
    _crate(m, -4476.5, 1368.5, 40, r)
    _crate(m, -4475.0, 1369.6, 105, r)
    _crate(m, -4492, 1349, 65, r)
    _rubble(m, -4489, 1352, r)
    _rubble(m, -4502, 1362, r)
    _rubble(m, -4466, 1344, r)


def place(cell):
    r = rng(cell, "place")
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    bld = surfaces(cell).get("building")

    def ok(x, y):
        if R.in_lane(x, y, margin=.4): return False
        if bld is not None and bld.contains(Point(x, y)): return False
        return not any((x - tx) ** 2 + (y - ty) ** 2 < 6 for tx, ty in trees)

    cars = [(-4496, 1340, 152), (-4493.5, 1332, 152), (-4500, 1345, 152), (-4521, 1356, 152)]
    names = ["compact", "saloon", "hatch", "wagon"]
    for (x, y, rot), nm in zip(cars, names):
        x, y = R.push_out(x, y, gap=.8)
        if ok(x, y):
            yield f"vehicles/{nm}", x, y, _z(cell, x, y), rot, 1.0
    if ok(-4481, 1369):
        yield "vehicles/ducato", -4481, 1369, _z(cell, -4481, 1369), 40, 1.0
    for x, y, rot in [(-4478.5, 1367.5, 40)]:
        if ok(x, y):
            yield "furniture/container", x, y, _z(cell, x, y), rot, 1.0
    for x, y in [(-4477, 1366), (-4500, 1360), (-4472, 1352)]:
        if ok(x, y):
            yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    for x, y in [(-4474, 1371), (-4504, 1364)]:
        if ok(x, y):
            yield "furniture/block", x, y, _z(cell, x, y), r.uniform(0, 90), 1.0