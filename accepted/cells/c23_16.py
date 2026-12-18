"""Cell c23_16 (Centre / Triaditsa, Sofia): details the generic modules cannot know.

- The four public-transport stops here are mapped as kind "stop", which no props
  module reads (furniture only reads bus_stop / tram_stop), so each one gets a
  stop-sign pole pushed out of the traffic lane onto the pavement.
- The playground at пл. Райко Даскалов (2812, 1637) has no mapped area, so the
  areas module builds nothing: the equipment goes on the paved pad by hand, with
  benches and a drinking fountain around it.
- пл. Петко Р. Славейков is cut in two by the Граф Игнатиев tram corridor; its
  open north-west half gets benches, picnic tables, planters and two cafe parasol
  sets (w289941701 / w289941703 face it with fast-food and bar POIs).

Nothing stands in a traffic lane or inside a building; heights come from ground().
"""
import math
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R
from shapely.geometry import Point

CELL = "c23_16"
DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "grass": .06, "yard": .06, "wood": .06}
BLOCKED = ("building", "carriageway", "tram_bed", "rail_tram", "water")


def _surf(cell):
    return surfaces(cell)


def _z(x, y, S):
    """ground + the drape height of whatever surface we stand on"""
    for k, dz in DZ.items():
        g = S.get(k)
        if g is not None and g.covers(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def _free(x, y, S):
    """False where the spot is inside a building or on a tram/road bed"""
    for k in BLOCKED:
        g = S.get(k)
        if g is not None and g.covers(Point(x, y)):
            return False
    return True


def _cafe_set(col):
    """One cafe table with parasol and two chairs, built around the origin facing +x."""
    o = Mesh()
    o.tube("metal_dark", [(0, 0, 0), (0, 0, 2.5)], .035, 6)
    o.revolve("fabric", [(0, 2.68), (.06, 2.62), (1.5, 2.16)], (0, 0, 0), sides=8, color=col)
    ring = [(.45 * math.cos(a), .45 * math.sin(a)) for a in [i * math.tau / 12 for i in range(12)]]
    o.prism("plastic", ring, .70, .745, color="#cfc9ba")
    o.tube("metal_dark", [(0, 0, 0), (0, 0, .72)], .05, 6)
    chair = Mesh()
    chair.box("plastic", (0, 0, .425), (.40, .40, .05), color="#c8c2b2")
    chair.box("plastic", (-.185, 0, .66), (.05, .40, .42), color="#c8c2b2")
    chair.box("plastic", (0, .16, .20), (.36, .05, .40), color="#b9b3a3")
    chair.box("plastic", (0, -.16, .20), (.36, .05, .40), color="#b9b3a3")
    for sx in (1, -1):                                     # chairs face the table
        o.add(chair, (sx * .85, 0, 0), rot=0 if sx > 0 else 180)
    return o


def _planter():
    """Low concrete planter, 1.2 x .5 x .55, soil recessed 6 cm under the rim."""
    o = Mesh()
    outer = [(-.6, -.25), (.6, -.25), (.6, .25), (-.6, .25)]
    inner = [(-.5, -.15), (.5, -.15), (.5, .15), (-.5, .15)]
    o.prism("concrete", outer, 0, .55, holes=[inner], color="#b3aea2")
    o.polygon("soil", inner, .49)
    return o


def build(cell, m, lod):
    S = _surf(cell)
    set_a, set_b = _cafe_set("#a06a52"), _cafe_set("#8a7f6a")
    plant = _planter()
    for x, y, rot, o in (                            # пл. П. Славейков, open half
        (2921, 1626, 20, set_a),
        (2914, 1636, 110, set_b),
        (2914, 1618, 0, plant),
        (2918, 1618, 90, plant),
        (2908, 1644, 0, plant),                      # keeps the picnic tables company
    ):
        if _free(x, y, S):
            m.add(o, (x, y, _z(x, y, S)), rot=rot)


def place(cell):
    S = _surf(cell)

    # ---- stop-sign poles for the "stop" points (no props module reads them)
    for p in D.points.get("stop", ()):
        if p.get("cell") != CELL:
            continue
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            x, y = q
        if not _free(x, y, S) or R.in_lane(x, y, .25):
            continue
        rot = math.degrees(math.atan2(p["y"] - y, p["x"] - x))   # sign faces the stop
        yield "furniture/bus_sign", x, y, _z(x, y, S), rot, 1.0

    # ---- playground on the paved pad at пл. Райко Даскалов
    for name, x, y, rot in (
        ("furniture/swing", 2807, 1641, 20),
        ("furniture/slide", 2812.5, 1644, 200),
        ("furniture/spring_rider", 2809, 1650, 90),
        ("furniture/bench", 2816, 1652, 210),
        ("furniture/bench_iron", 2822, 1643, 180),
        ("furniture/drinking_fountain", 2804, 1655, 0),
    ):
        if _free(x, y, S):
            r = rng(x, y, "play")
            yield name, x, y, _z(x, y, S), rot + r.uniform(-5, 5), 1.0

    # ---- пл. П. Славейков: benches towards the open middle (2913, 1636)
    for name, x, y in (
        ("furniture/bench", 2913, 1621),
        ("furniture/bench_iron", 2926, 1620),
        ("furniture/bench", 2904, 1642),
        ("furniture/bench_iron", 2912, 1648),
    ):
        if not _free(x, y, S):
            continue
        cx, cy = 2913, 1636
        rot = math.degrees(math.atan2(cy - y, cx - x))
        r = rng(x, y, "seat")
        yield name, x, y, _z(x, y, S), rot + r.uniform(-4, 4), .92 + .16 * r.random()
    for x, y, rot in ((2906, 1631, 120), (2908, 1639, 30)):     # two spare picnic tables
        if _free(x, y, S):
            yield "furniture/picnic_table", x, y, _z(x, y, S), rot, 1.0
    if _free(2940, 1626, S):
        yield "furniture/bike_rack", 2940, 1626, _z(2940, 1626, S), 12, 1.0