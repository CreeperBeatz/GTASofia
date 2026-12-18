"""c-11_-3 hand-placed street details: park edge, tram stop, school and shop fronts.

Picnic tables and bins by the park, bike racks and an info board at the tram
stop and the school, bollards protecting the shop forecourt, hydrants, shrubs.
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
    The park and shop-front details live in place() below."""


def place(cell):
    r = rng(cell, "streetlife")
    # park edge: picnic tables and bins where the mapped benches already are
    for x, y in [(-3907, -2131), (-3911, -2129)]:
        if _free(cell, x, y):
            yield "furniture/picnic_table", x, y, _height_at(cell, x, y), r.uniform(0, 360), 1.0
    for x, y in [(-3904, -2133), (-3914, -2132), (-3922, -2141)]:
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, _height_at(cell, x, y), r.uniform(0, 360), 1.0
    if _free(cell, -3927, -2140):
        yield "furniture/bench", -3927, -2140, _height_at(cell, -3927, -2140), 115, 1.0
    # tram stop (-3866,-2103): bike rack, info board; chitalishte forecourt: board
    if _free(cell, -3862, -2101):
        yield "furniture/bike_rack", -3862, -2101, _height_at(cell, -3862, -2101), 90, 1.0
    if _free(cell, -3864, -2099):
        yield "furniture/info_board", -3864, -2099, _height_at(cell, -3864, -2099), -70, 1.0
    if _free(cell, -3969, -2099):
        yield "furniture/info_board", -3969, -2099, _height_at(cell, -3969, -2099), 20, 1.0
    # school yard gate: bike rack
    if _free(cell, -3809.7, -2175):
        yield "furniture/bike_rack", -3809.7, -2175, _height_at(cell, -3809.7, -2175), 0, 1.0
    # bollards along the shop forecourt on the boulevard side
    for x, y in [(-3899, -2099), (-3895, -2097), (-3891, -2095)]:
        if _free(cell, x, y):
            yield "furniture/bollard", x, y, _height_at(cell, x, y), 0, 1.0
    # hydrants on the pavements
    for x, y in [(-3940, -2089), (-3831, -2061)]:
        if _free(cell, x, y):
            yield "furniture/hydrant", x, y, _height_at(cell, x, y), r.uniform(0, 360), 1.0
    # shrubs: school + chitalishte forecourts, tram stop corner
    for x, y in [(-3801, -2174), (-3972, -2100), (-3861, -2104), (-3868, -2106)]:
        if _free(cell, x, y):
            yield "trees/thuja", x, y, _height_at(cell, x, y), r.uniform(0, 360), r.uniform(.7, 1.0)