"""c19_36 - the works yard north of the village: big warehouses (Технос, the 5840 m2
hall), the supermarket and the old houses along Елов дол, the tram running north on
the west edge.

place(): grey containers and bins by the warehouses and the gate, benches and bins on
the pavement of the small retail strip. build() is an empty stub (the scene builder
calls it): the mapped parking already fills with cars and the ground modules cover
the yards; there is nothing here that the generic modules get wrong from above.
Standalone: the site helpers below are copied, not imported (cell files stand alone).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, surfaces, rng
from ks import roads as RO

# ---------------------------------------------------------------- site helpers
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _site(cell):
    """surface lookup: cls(x,y), ok(x,y) (free spot, out of lanes and buildings), z(x,y)."""
    sf = surfaces(cell)
    hb = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b["cell"] == cell and b.poly().intersects(shapely.box(*D.cells[cell]["bounds"]))]
                           or [Point(1e7, 1e7)])
    shapely.prepare(hb)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def ok(x, y):
        pt = Point(x, y)
        if cls(x, y) in _BLOCK: return False
        if shapely.contains(hb, pt): return False
        return not RO.in_lane(x, y, .35)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)

    return cls, ok, z


def build(cell, m, lod):
    """Nothing to add: the ground modules cover the yards, the props come from place()."""


def place(cell):
    """Yard clutter and street furniture, all on free ground."""
    cls, ok, z = _site(cell)
    r = rng(cell, "place")
    for nm, x, y, rot, sc in ITEMS:
        if not ok(x, y): continue
        rot += r.uniform(-4, 4)
        if RO.prop_blocks_lane("furniture/" + nm, x, y, rot, sc): continue
        yield "furniture/" + nm, x, y, z(x, y), rot, sc


ITEMS = [
    # the gate and the parking by the lift_gate (2034,5703)
    ("bin_steel", 2020, 5700, 0, 1.0),
    # Технос (w166920134): waste containers by the yard, aligned with the service road
    ("container", 2150, 5758, 2, 1.0),
    ("container_green", 2162, 5759, -3, 1.0),
    ("bin_steel", 2141, 5756, 0, 1.0),
    # the 5840 m2 hall (w206387891) south side
    ("bin_steel", 2100, 5686, 0, 1.0),
    ("container", 2090, 5690, 88, 1.0),
    ("bin_stone", 2060, 5690, 0, 1.0),
    # retail strip on Елов дол: kiosk (2052,5640), pavilion shop (2079,5633)
    ("bench_iron", 2050, 5646, 270, 1.0),
    ("bench_iron", 2090, 5646, 270, 1.0),
    ("bin_steel", 2061, 5652, 0, 1.0),
    ("bin_steel", 2094, 5648, 0, 1.0),
]