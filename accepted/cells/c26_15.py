"""Cell details for c26_15 (Center / Sredets north, around bul. Vasil Levski 75).

The big office block at the Gurko / Ivan Vazov / VL junction leaves a wide
grass yard on its south-east side, down to the Stoychev memorial at the head
of the mapped steps.  Real Sofia yards are never bare lawns: this cell adds

  * a planted border (soil strip + shrubs) hugging the office facade,
  * a small seating corner (two iron benches, a bin, two park lanterns)
    looking down the boulevard,
  * two young limes to give the yard some shade.

The north-west tip of the Battenberg Mausoleum plaza (the tomb itself stands
in c27_15) gets its paving here too, so the plaza reads as one surface.

The memorial statue itself is placed by props/furniture from the map point.
Nothing here touches the carriageway, the steps or the building footprints.
"""
import math

import shapely
from shapely.geometry import Polygon, Point

from ks import D, ground, rng, surfaces, cell_box

SOIL_DZ = 0.10          # planted border stands a little above the yard grass
YARD_DZ = 0.06          # yard grass level (matches ground modules)
BORDER_W = 1.25         # width of the soil strip along the facade
TOMB = "w456857607"     # its plaza reaches a few metres into this cell
VL75 = "w297639526"     # the ribbon office block at Gurko / VL / Ivan Vazov
PLAZA_DZ = 0.10
PLAZA_W = 3.4


def _safe(cell, x, y, r=.5):
    """True when (x, y) is free ground: no building, no road, no traffic lane."""
    from ks import roads as R
    sf = surfaces(cell)
    p = Point(x, y)
    for k in ("building", "carriageway", "steps", "water", "cut"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return False
    return not R.in_lane(x, y, r)


def _tomb_plaza_sliver(cell):
    """The part of the mausoleum plaza that lies inside this cell box."""
    b = D.by_id[TOMB]
    bp = Polygon(b["ring"])
    plaza = bp.buffer(PLAZA_W)
    road = surfaces(cell).get("carriageway")
    if road is not None:
        plaza = plaza.difference(road)
    plaza = plaza.difference(bp)
    return plaza.intersection(cell_box(cell)).simplify(.05)


def build(cell, m, lod):
    sf = surfaces(cell)
    bld, yard = sf.get("building"), sf.get("yard")

    # ---- planted border along the office facade in the south-east yard
    if bld is not None and yard is not None:
        road = sf.get("carriageway")
        vl = Polygon(D.by_id[VL75]["ring"])
        strip = vl.buffer(BORDER_W).difference(vl).intersection(yard)
        if road is not None:
            strip = strip.difference(road)
        strip = strip.simplify(.05)
        if not strip.is_empty:
            m.drape("soil", strip, SOIL_DZ, 2 if lod == 0 else 8)
            if lod == 0:
                # a low concrete edging ribbon along the outer edge of the strip
                for g in (strip.geoms if strip.geom_type == "MultiPolygon" else [strip]):
                    if g.area < 2:
                        continue
                    ring = list(g.exterior.coords)[:-1]
                    m.ribbon("concrete", ring, .12, lambda xs, ys: ground(xs, ys) + SOIL_DZ + .02,
                             color="#a9a49a")

    # ---- the west tip of the mausoleum plaza (tomb proper is in c27_15)
    plaza = _tomb_plaza_sliver(cell)
    if not plaza.is_empty:
        m.drape("paving_slab", plaza, PLAZA_DZ, 2 if lod == 0 else 8)


def place(cell):
    """Seating corner, lanterns, shrubs, limes - and the plaza's west bench."""
    # seating corner (verified free yard, out of the lanes)
    yield "furniture/bench_iron", 3517.0, 1444.5, float(ground(3517.0, 1444.5)) + YARD_DZ, 315.0, 1.0
    yield "furniture/bench_iron", 3523.4, 1449.3, float(ground(3523.4, 1449.3)) + YARD_DZ, 315.0, 1.0
    yield "furniture/bin_steel", 3520.5, 1441.5, float(ground(3520.5, 1441.5)) + YARD_DZ, 45.0, 1.0
    yield "lights/lamp_park", 3514.0, 1437.5, float(ground(3514.0, 1437.5)) + YARD_DZ, 0.0, 1.0
    yield "lights/lamp_park", 3528.9, 1448.1, float(ground(3528.9, 1448.1)) + YARD_DZ, 0.0, 1.0
    # shrubs: some in the planted border, a few free-standing
    r = rng("c26_15", "shrubs")
    for x, y in ((3508.5, 1434.5), (3514.6, 1445.6), (3520.5, 1451.0), (3533.0, 1455.5),
                 (3511.5, 1442.5), (3527.0, 1452.5), (3519.0, 1436.0), (3531.0, 1443.0)):
        if _safe(cell, x, y):
            yield "trees/shrub", x, y, float(ground(x, y)) + YARD_DZ, r.uniform(0, 360), r.uniform(.75, 1.1)
    # two young limes for shade over the seating corner
    for x, y, s in ((3529.5, 1447.0, .72), (3516.5, 1431.5, .68)):
        if _safe(cell, x, y):
            yield "trees/lime", x, y, float(ground(x, y)) + YARD_DZ, r.uniform(0, 360), s
    # one bench on the west tip of the mausoleum plaza, facing the tomb
    b = D.by_id[TOMB]
    cx, cy = Polygon(b["ring"]).centroid.x, Polygon(b["ring"]).centroid.y
    x, y = 3598.2, 1554.9
    if _safe(cell, x, y, .4):
        rot = math.degrees(math.atan2(cy - y, cx - x))
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + PLAZA_DZ, rot, 1.0
    # and shrubs on the grass beside that plaza tip
    for x, y in ((3596.3, 1553.4), (3597.4, 1561.0)):
        if _safe(cell, x, y, .4):
            yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), r.uniform(.7, 1.0)