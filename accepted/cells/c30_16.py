"""Street life of cell c30_16 (Krasno Selo, Sofia), 2024 data.

What this cell lacks and gets here:
  * a paved path along the north fence of the school yard, from the service
    road to the memorial corner (the yard is bare dirt in the base model);
  * terrace tables for the two eatings on Sheinovo / north of Burrata;
  * benches at the school memorial, at the Murgash corner and at the
    Vasil Aprilov x Shipka corner, bins and bike racks beside them;
  * the avenue trees and street lamps the OSM data does not have: planes and
    limes along Shipka and Sheinovo, maples and ash in the side streets,
    park lamps in the school yard.

Stands alone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "pitch": .06, "path_unpaved": .02, "bare": .02, "parking": 0.0,
      "carriageway": 0.0, "water": -.6}
BLOCK = {"building", "water", "carriageway", "tram_bed", "pitch", "playground"}

YARD_PATH = [(4345, 1712), (4348, 1711.2), (4360, 1710), (4372, 1709), (4378, 1707)]

_TABLE = [(4237, 1659, 16), (4241, 1660, 16), (4245, 1661, 16),          # Bistro Sheinovo, grass verge
          (4251.5, 1711.5, 0)]                                           # Burrata, north courtyard
_BENCH = [(4377, 1710, 180), (4230, 1646, 106), (4341, 1741, 90), (4253.5, 1710.8, 270)]
_RACK = [(4350, 1662, 0), (4356, 1664.5, 90), (4342.5, 1742, 90)]
_BIN = [(4378.5, 1709, "bin_steel"), (4231, 1645, "bin_steel"),
        (4342, 1740.5, "bin_stone"), (4352, 1658, "bin_steel")]
# avenue trees: (x, y, preferred species) - filtered at runtime against lanes and buildings
_TREE = [(4230, 1774, "plane"), (4260, 1782, "plane"), (4275, 1785, "plane"),
         (4245, 1768, "plane"), (4215, 1760, "plane"),
         (4230, 1790, "plane"), (4250, 1794, "plane"), (4270, 1796, "plane"),
         (4290, 1792, "plane"), (4310, 1786, "plane"), (4330, 1780, "plane"), (4370, 1764, "plane"),
         (4235, 1644, "lime"), (4250, 1648, "lime"), (4265, 1652, "lime"),
         (4280, 1656, "lime"), (4295, 1660, "lime"), (4265, 1670, "lime"), (4280, 1674, "lime"),
         (4356, 1632, "maple"), (4326, 1712, "maple"), (4330, 1724, "ash"),
         (4372, 1680, "ash"), (4372, 1700, "ash")]
_LAMP = [(4230, 1645, "lamp_steel"), (4260, 1653, "lamp_steel"), (4290, 1661, "lamp_steel"),
         (4345, 1700, "lamp_steel"), (4372, 1757, "lamp_steel"), (4300, 1780, "lamp_steel"),
         (4270, 1786, "lamp_steel"), (4240, 1776, "lamp_steel"),
         (4356, 1664, "lamp_park"), (4370, 1705, "lamp_park")]

_SF, _H, _RD = {}, {}, {}


def _sf(cell):
    if cell not in _SF:
        try: s = surfaces(cell)
        except Exception: s = {}
        for g in s.values(): shapely.prepare(g)
        _SF[cell] = s
    return _SF[cell]


def _holes(cell):
    """All building footprints of this cell as one prepared polygon - props must not stand inside."""
    if cell not in _H:
        g = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
        shapely.prepare(g); _H[cell] = g
    return _H[cell]


def _cls(cell, x, y):
    pt = Point(x, y)
    for k, g in _sf(cell).items():
        if g.covers(pt): return k
    return None


def _ok(cell, x, y):
    """True where a prop may stand: off the traffic lanes, out of the buildings, on solid ground."""
    if RO.in_lane(x, y, .25): return False
    if _holes(cell).covers(Point(x, y)): return False
    return _cls(cell, x, y) not in BLOCK


def _z(cell, x, y):
    return float(ground(x, y)) + DZ.get(_cls(cell, x, y) or "yard", .06)


def _road_dir(cell, x, y):
    """Direction (deg) from (x,y) to the nearest vehicle road - lamp arms point at the street."""
    if cell not in _RD:
        _RD[cell] = [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", cell)
                     if r["kind"] in ("carriageway", "cycleway", "path") and len(r["pts"]) > 1]
    pt, best = Point(x, y), None
    for g, r in _RD[cell]:
        d = g.distance(pt)
        if best is None or d < best[0]: best = (d, g)
    if best is None: return 0.0
    q = best[1].interpolate(best[1].project(pt))
    return math.degrees(math.atan2(q.y - y, q.x - x))


def build(cell, m, lod):
    # ---- paved path along the north fence of the school yard
    m.ribbon("paving", YARD_PATH, 2.0, .13)


def place(cell):
    for i, (x, y, rot) in enumerate(_TABLE):
        if not _ok(cell, x, y): continue
        r = rng(cell, "table", i)
        yield "furniture/picnic_table", x, y, _z(cell, x, y), rot + r.uniform(-6, 6), 1.0
    for i, (x, y, rot) in enumerate(_BENCH):
        if not _ok(cell, x, y): continue
        r = rng(cell, "bench", i)
        yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, \
            _z(cell, x, y), rot + r.uniform(-4, 4), .95 + .1 * r.random()
    for i, (x, y, rot) in enumerate(_RACK):
        if not _ok(cell, x, y): continue
        yield "furniture/bike_rack", x, y, _z(cell, x, y), rot, 1.0
    for i, (x, y, nm) in enumerate(_BIN):
        if not _ok(cell, x, y): continue
        r = rng(cell, "bin", i)
        yield "furniture/" + nm, x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    for i, (x, y, sp) in enumerate(_TREE):
        if not _ok(cell, x, y): continue
        r = rng(cell, "tree", i)
        if r.random() < .25: sp = {"plane": "lime", "lime": "ash", "maple": "ash", "ash": "maple"}[sp]
        yield "trees/" + sp, x, y, _z(cell, x, y), r.uniform(0, 360), .9 + .25 * r.random()
    for i, (x, y, nm) in enumerate(_LAMP):
        if not _ok(cell, x, y): continue
        r = rng(cell, "lamp", i)
        yield "lights/" + nm, x, y, _z(cell, x, y), _road_dir(cell, x, y) + r.uniform(-15, 15), 1.0