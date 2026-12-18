"""c48_-5: the Adzhibadem clinic corner — a paved forecourt laid over the old yard, a
planter by the entrance, worn institute paths through the grass, ballast yards behind
the warehouses. Benches, bins and gates are already mapped in the data."""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PLAZA = Polygon([(7954, -2474), (7992, -2474), (7992, -2436), (7954, -2436)])
PLANTER = (7973.7, -2459.8)                                  # right of the clinic main entrance
PATHS = [                                                    # worn strips, clipped off buildings and roads
    [(7828, -2440), (7850, -2440), (7850, -2435), (7828, -2435)],
    [(7898, -2442), (7920, -2442), (7920, -2437), (7898, -2437)],
    [(7858, -2526), (7882, -2526), (7882, -2520), (7858, -2520)],
]
YARDS = [                                                    # gravel between the warehouse sheds
    [(7799, -2562), (7850, -2562), (7850, -2525), (7799, -2525)],
    [(7940, -2601), (7982, -2601), (7982, -2570), (7940, -2570)],
]


def _free(cell, poly, road_w=3.6, foot_w=1.8):
    """poly minus every building footprint (even a neighbour's that leans in) and road corridor."""
    g = poly
    for b in D.buildings:
        p = b.poly()
        if p.intersects(poly):
            g = g.difference(p)
    for r in D.in_cell("roads", cell):
        ln = LineString([p[:2] for p in r["pts"]])
        w = foot_w if r.get("kind") in ("footway", "steps", "cycleway") else road_w
        g = g.difference(ln.buffer(w))
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "det")

    # ---- clinic forecourt: new slabs over the bare yard, roads and footways kept open
    g = _free(cell, PLAZA)
    sf = surfaces(cell)
    if sf.get("parking") is not None:
        g = g.difference(sf["parking"].buffer(.3))
    if not g.is_empty:
        m.drape("paving_slab", g, .13, step=4)

    # ---- one concrete planter beside the entrance, shrubs planted in place()
    x, y = PLANTER
    z = ground(x, y)
    m.box("concrete", (x, y, z + .26), (1.15, 1.15, .52), color="#b3aea1")
    m.box("soil", (x, y, z + .50), (.95, .95, .06))

    # ---- worn institute paths: gravel where feet have cut through the grass
    for strip in PATHS:
        s = _free(cell, Polygon(strip), road_w=3.0, foot_w=1.4)
        if not s.is_empty:
            m.drape("gravel", s, .02, step=4)

    # ---- warehouse yards: ballast under the doors and between the sheds
    for yard in YARDS:
        v = _free(cell, Polygon(yard), road_w=3.2, foot_w=1.6)
        if not v.is_empty:
            m.drape("gravel", v, .04, step=8)


def place(cell):
    r = rng(cell, "pl")
    x, y = PLANTER
    for dx, dy in [(-.25, .18), (.28, -.22)]:
        yield "trees/shrub", x + dx, y + dy, ground(x + dx, y + dy) + .5, r.uniform(0, 360), r.uniform(.85, 1.05)