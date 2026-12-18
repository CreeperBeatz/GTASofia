"""c34_21: the southern band - boulevards, fuel stations, the commercial block at
Iljo voyvoda / Cherkovna. Light by design: the ground modules and props already
cover most of it. This file only adds the shop-frontage walks, two concrete
planters and a handful of benches/bins/bike racks so the retail frontages do not
stand on bare grass.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10
EXCL = ("pavement", "path_paved", "path_unpaved", "carriageway", "parking",
        "building", "water", "cycleway", "steps", "tram_bed")


def _excl(cell):
    s = surfaces(cell)
    gs = [s[k] for k in EXCL if s.get(k) is not None]
    return shapely.union_all(gs) if gs else Polygon()


def _paths(m, cell, segs, width=2.0, step=4):
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style="round") for p in segs])
    g = g.intersection(cell_box(cell)).difference(_excl(cell))
    if not g.is_empty and g.area > 1:
        m.drape("paving_slab", g, PATH_DZ, step)


def _planter(m, x, y, w=1.2, d=1.2, h=.55):
    """Concrete box planter; shrub planted in place()."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + h / 2 - .05), (w, d, h), color="#b3aea2")
    m.drape("soil", Polygon([(x - w / 2 + .12, y - d / 2 + .12), (x + w / 2 - .12, y - d / 2 + .12),
                             (x + w / 2 - .12, y + d / 2 - .12), (x - w / 2 + .12, y + d / 2 - .12)]),
            h - .08, 2)


def build(cell, m, lod):
    if cell != "c34_21":
        return
    step = 4 if lod == 0 else 16
    # shop-frontage walks: south of the commercial block, front of Makgahan 49
    _paths(m, cell, [[(5146, 2612), (5197, 2612)]], width=2.4, step=step)
    _paths(m, cell, [[(5077.5, 2772), (5088.5, 2772)]], width=2.0, step=step)
    if lod == 0:
        _planter(m, 5188, 2611.6)
        _planter(m, 5192.2, 2612.2)


def place(cell):
    if cell != "c34_21":
        return

    def ok(x, y):
        return cell_box(cell).contains(Point(x, y)) and not R.in_lane(x, y, .4)

    for nm, x, y, rot, dz in (
            ("furniture/bench", 5160, 2612.6, 270, .10),
            ("furniture/bench_iron", 5172, 2612.6, 270, .10),
            ("furniture/bin_steel", 5165.5, 2612.9, 0, .10),
            ("furniture/bike_rack", 5178, 2612.6, 0, .10),
            ("furniture/bench", 5081, 2771.4, 90, .10),
            ("furniture/bike_rack", 5086.5, 2771.6, 90, .10)):
        if ok(x, y):
            yield nm, x, y, float(ground(x, y)) + dz, rot, 1.0
    # shrubs in the two planters
    for i, (x, y) in enumerate(((5188, 2611.6), (5192.2, 2612.2))):
        r = rng(x, y, "planter")
        for k in range(3):
            sx, sy = x + r.uniform(-.3, .3), y + r.uniform(-.3, .3)
            yield "trees/shrub", sx, sy, float(ground(sx, sy)) + .47, r.uniform(0, 360), .4 + .15 * r.random()