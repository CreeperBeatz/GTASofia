"""Cell details for c27_15: the Battenberg Mausoleum plaza and the park edge.

The mausoleum (w456857607) stands as a small cream stone box in the wedge of
roads where bul. Vasil Levski meets bul. Hristo Smirnenski / Hadji Dimitrov,
on the north-west corner of Knyazheva gradina.  In reality it sits on a small
paved plaza with a landing at its south-east entrance.  This cell adds:

  * a paved plaza (paving_slab draped on the terrain) around the tomb,
    clipped away from the carriageway and the building itself,
  * a concrete landing at the south-east entrance face (ring edge B->C),
  * two iron benches facing the tomb, a bin and two park lanterns,
  * a few shrubs where the plaza meets the grass.

The dome / crown lantern belong to the landmark module, not to this file.
"""
import math

import shapely
from shapely.geometry import Polygon, Point

from ks import D, ground, rng, surfaces, cell_box

TOMB = "w456857607"
PLAZA_DZ = 0.10         # paving above the terrain; paths module uses 0.13
PLAZA_W = 3.4           # how far the plaza runs beyond the tomb walls
LAND_W = 3.4            # width of the entrance landing
LAND_D = 1.5            # depth of the landing out from the wall


def _tomb_plaza(cell):
    b = D.by_id[TOMB]
    bp = Polygon(b["ring"])
    sf = surfaces(cell)
    plaza = bp.buffer(PLAZA_W)
    road = sf.get("carriageway")
    if road is not None:
        plaza = plaza.difference(road)
    plaza = plaza.difference(bp)
    # keep the geometry inside this cell (the west tip belongs to c26_15)
    return b, bp, plaza.intersection(cell_box(cell)).simplify(.05)


def build(cell, m, lod):
    b, bp, plaza = _tomb_plaza(cell)
    if not plaza.is_empty:
        m.drape("paving_slab", plaza, PLAZA_DZ, 2 if lod == 0 else 4)

    # ---- entrance landing on the south-east face (ring vertices B and C)
    B, C = bp.exterior.coords[1], bp.exterior.coords[2]      # (3603.19,1551.44) (3608.8,1557.81)
    mx, my = (B[0] + C[0]) / 2, (B[1] + C[1]) / 2
    dx, dy = C[0] - B[0], C[1] - B[1]
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L                                   # along the face
    nx, ny = dy, -dx                                          # outward normal (south-east)
    zg = b.zg                                                 # tomb floor level
    z0 = float(ground(mx + nx * LAND_D, my + ny * LAND_D)) - .25
    c = [(mx - dx * LAND_W / 2, my - dy * LAND_W / 2),
         (mx + dx * LAND_W / 2, my + dy * LAND_W / 2),
         (mx + dx * LAND_W / 2 + nx * LAND_D, my + dy * LAND_W / 2 + ny * LAND_D),
         (mx - dx * LAND_W / 2 + nx * LAND_D, my - dy * LAND_W / 2 + ny * LAND_D)]
    m.prism("concrete", c, z0, zg, color="#b1aca2")
    if lod == 0:
        # a shallow second step in front of the landing
        c2 = [(mx - dx * (LAND_W / 2 + .5) + nx * LAND_D, my - dy * (LAND_W / 2 + .5) + ny * LAND_D),
              (mx + dx * (LAND_W / 2 + .5) + nx * LAND_D, my + dy * (LAND_W / 2 + .5) + ny * LAND_D),
              (mx + dx * (LAND_W / 2 + .5) + nx * (LAND_D + .45), my + dy * (LAND_W / 2 + .5) + ny * (LAND_D + .45)),
              (mx - dx * (LAND_W / 2 + .5) + nx * (LAND_D + .45), my - dy * (LAND_W / 2 + .5) + ny * (LAND_D + .45))]
        m.prism("concrete", c2, z0, zg - .13, color="#a8a399")


def place(cell):
    """Benches, bin, lanterns and shrubs around the tomb plaza."""
    b, bp, plaza = _tomb_plaza(cell)
    cx, cy = bp.centroid.x, bp.centroid.y
    zpl = lambda x, y: float(ground(x, y)) + PLAZA_DZ
    sf = surfaces(cell)

    def free(x, y, on_plaza):
        p = Point(x, y)
        for k in ("building", "carriageway", "water", "cut"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return False
        from ks import roads as R
        return bool(plaza.contains(p)) if on_plaza else not R.in_lane(x, y, .4)

    # benches face the tomb (rotation points from the spot to the centre)
    for x, y in ((3607.2, 1560.1), (3598.2, 1554.9)):
        if free(x, y, True):
            rot = math.degrees(math.atan2(cy - y, cx - x))
            yield "furniture/bench_iron", x, y, zpl(x, y), rot, 1.0
    # bin at the south-east corner of the plaza, near the landing
    x, y = 3607.2, 1554.9
    if free(x, y, True):
        yield "furniture/bin_steel", x, y, zpl(x, y), 135.0, 1.0
    # two park lanterns on the plaza, north-west and south-east of the tomb
    for x, y in ((3600.1, 1562.0), (3605.3, 1553.0)):
        if free(x, y, True):
            yield "lights/lamp_park", x, y, zpl(x, y), 0.0, 1.0
    # shrubs where the plaza edge meets the grass
    r = rng("c27_15", "shrubs")
    for x, y in ((3609.3, 1561.6), (3596.3, 1553.4), (3604.6, 1563.4), (3597.4, 1561.0)):
        if free(x, y, False):
            yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), r.uniform(.7, 1.0)