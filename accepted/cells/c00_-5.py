"""Cell c00_-5 hand details: Резиденция Бояна grounds. The cell has no mapped
paths at all - only the service roads - so the worn dirt routes across the lawns
(desire lines from the road stub and round the north-west corner of the west wing,
plus the strip between the loop road and the residence) are drawn here, clipped
to the grass surface so they never run through a building or the asphalt.

Three benches stand on the lawns facing the building (iron by the parking stub,
wood by the loop road). Nothing is placed south of y=-2598: the hall
w332205230 continues into cell c00_-6, another agent's work.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces

BENCH = ((-1762.0, -2497.0), (-1765.0, -2481.0), (-1720.0, -2458.0))
PATHS = (
    ((-1761, -2505), (-1763.5, -2496), (-1765.5, -2486), (-1766, -2472), (-1763, -2458), (-1757, -2449), (-1749, -2444)),
    ((-1724, -2489), (-1723, -2480), (-1721.5, -2470), (-1720, -2459)),
)


def build(cell, m, lod):
    grass = surfaces(cell).get("grass")
    if grass is None:
        return
    step = 2 if lod == 0 else 8
    for pts in PATHS:
        g = LineString(pts).buffer(.55, quad_segs=6).intersection(grass)
        if g.is_empty:
            continue
        m.drape("soil", g, dz=.09, step=step)


def _face(cell, x, y):
    """Bearing (deg, 0=+x, CCW) from (x, y) to the nearest point of the residence."""
    res = D.by_id["w287999033"]
    ring = Polygon(res["ring"])
    p = Point(x, y)
    q = ring.exterior.interpolate(ring.exterior.project(p))
    return math.degrees(math.atan2(q.y - y, q.x - x))


def place(cell):
    r = rng(-1740, -2480, "res5")
    for i, (x, y) in enumerate(BENCH):
        name = "furniture/bench" if i == 2 else "furniture/bench_iron"
        yield name, x, y, ground(x, y) + .06, _face(cell, x, y) + r.uniform(-4, 4), .92 + .16 * r.random()