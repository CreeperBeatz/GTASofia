"""c-12_-3 hand-placed street details: the village side of бул. Цар Борис III.

Benches and bins along the boulevard pavement, a waste container at the yard
edge, bollards guarding the garage court, a couple of garden shrubs.
Standalone file: helpers are copied in, nothing imported from other cells."""
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVED = ("pavement", "path_paved", "parking", "industrial", "steps")
SOFT = ("grass", "yard", "wood", "bare", "playground", "flowerbed")


def _height_at(cell, x, y):
    """Standing height: terrain plus the surface the prop should sit on."""
    try:
        sf = surfaces(cell)
    except Exception:
        return ground(x, y)
    p = Point(x, y)
    for k in PAVED:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return ground(x, y) + .13
    for k in SOFT:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return ground(x, y) + .06
    return ground(x, y)


def _free(cell, x, y):
    """Not in a traffic lane and not inside a building footprint."""
    if R.in_lane(x, y):
        return False
    for b in D.in_cell("buildings", cell):
        if shapely.geometry.Polygon(b["ring"]).buffer(.4).contains(Point(x, y)):
            return False
    return True


def build(cell, m, lod):
    """No hand-made ground geometry: the shared modules already pave this cell.
    The village details live in place() below."""


def place(cell):
    r = rng(cell, "streetlife")
    # boulevard benches + bins, spaced along the pavement, backs to the houses
    for x, y, rot in [(-4146.5, -2180.1, 25), (-4108, -2165, 25), (-4046, -2137, 25)]:
        if _free(cell, x, y):
            yield "furniture/bench", x, y, _height_at(cell, x, y), rot, 1.0
    for x, y in [(-4143, -2178), (-4105, -2163), (-4024.5, -2126.1)]:
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, _height_at(cell, x, y), r.uniform(0, 360), 1.0
    # waste container + a couple of bags at the service-yard edge (not on the road)
    if _free(cell, -4148, -2142):
        yield "furniture/container_green", -4148, -2142, _height_at(cell, -4148, -2142), 200, 1.0
    if _free(cell, -4148, -2141):
        yield "furniture/trashbag", -4148, -2141, _height_at(cell, -4148, -2141), r.uniform(0, 360), 1.0
    # bollards guarding the garage court in front of m1592417903
    for x, y in [(-4071, -2094), (-4070, -2096), (-4069, -2098)]:
        if _free(cell, x, y):
            yield "furniture/bollard", x, y, _height_at(cell, x, y), 0, 1.0
    # garden shrubs and a fruit tree at the village houses by the boulevard
    for x, y, kind in [(-4030, -2135, "trees/shrub"), (-4028, -2134, "trees/shrub_b"),
                       (-4120, -2164.8, "trees/fruit"), (-4192.5, -2142.7, "trees/shrub")]:
        if _free(cell, x, y):
            yield kind, x, y, _height_at(cell, x, y), r.uniform(0, 360), r.uniform(.8, 1.2)