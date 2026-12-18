"""c13_37 - the old village edge by бул. Ломско шосе (Надежда 2 west).

Lod 0/1: nothing to build - the houses, the tube fences of the boulevards and
the ground already read correctly from every distance. Everything worth adding
is props (see place()): a bench and a bin at the bus stop on Проф. Петър Ников,
the kindergarten's own playground in the tree strip between Exar Stefan and
Митрополит Авксентий Велешки ( benches in the shade, swing, slide, spring
rider), and a bike rack and post box by the little shops."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .0, "yard": .06, "bare": .02}


def build(cell, m, lod):
    """Nothing: see the module docstring."""


def _cls(cell):
    sf = surfaces(cell)

    def f(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and g.covers(pt):
                return k
        return None
    return f


def place(cell):
    cls = _cls(cell)

    def put(name, x, y, rot, scale=1.0):
        c = cls(x, y)
        if c in ("building", "carriageway", "cut", "water", "tram_bed") or RO.in_lane(x, y):
            return
        yield name, x, y, ground(x, y) + _DZ.get(c, .02), rot, scale

    # ---- bus stop on Проф. Петър Ников: a bench and a bin off the shelter
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        rd = p.get("road_dir", 0.0)
        nx, ny = -math.sin(math.radians(rd)), math.cos(math.radians(rd))
        # the stop sits on Сава Филаретов with houses right behind it: the bench
        # goes in the yard strip 3 m off, facing the road (rot 0 = +x)
        yield from put("furniture/bench", x + nx * 3.0 - math.cos(math.radians(rd)) * 2.0,
                       y + ny * 3.0 - math.sin(math.radians(rd)) * 2.0, rd - 90)
        yield from put("furniture/bin_steel", x + nx * 3.4 + 1.8, y + ny * 3.4, 0)
    # ---- kindergarten playground in the tree strip (ДГ №115 area, between the
    # two roads): gear on the grass, benches under the trees facing it
    # the strip runs SE of the diagonal (912.3,5943.6)-(877.5,5996.3); the
    # points below are 6 m out from it along its SE normal (0.83, 0.55)
    yield from put("furniture/swing", 905.4, 5959.5, 125)
    yield from put("furniture/slide", 910.5, 5953.0, 300)
    yield from put("furniture/spring_rider", 887.9, 5987.7, 120)
    yield from put("furniture/bench", 895.2, 5973.9, 305)          # shade, facing the gear
    yield from put("furniture/bench", 917.3, 5946.9, 305)
    yield from put("furniture/bin_steel", 908.5, 5962.5, 0)
    # ---- little shops by the boulevard: bike rack and a post box
    yield from put("furniture/bike_rack", 838.5, 5857.0, 15)
    yield from put("furniture/postbox", 845.5, 5857.5, 200)