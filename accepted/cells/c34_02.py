"""c34_02 - streets and courtyards, south end of the belt (Тинтява / Самоков).

The south end is industrial: single-storey warehouses behind Самоков, a row of
car-repair shops on the service road, two newer apartment slabs at the
Тинтява / Валери Петров corner and a construction site. The ground modules
already lay the yard / industrial mottle and a concrete apron ring around every
building, so what is added here is only what they cannot know from the map:

  * worn gravel where cars have pulled off the service road in front of the
    car-repair row and along the warehouse belt,
  * a concrete loading pad against the south wall of the big warehouse,
  * worn footpaths across the two courtyards at the Тинтява corner.

All of it is lod 0 only: from 140 m the wear is a few shades of dust and the
terrain colours already say that.
"""
import numpy as np
from shapely.geometry import LineString, Polygon

from ks import D, cell_box, rng

GRAV_DZ = .07          # worn gravel above the terrain yard / industrial patches
CONC_DZ = .08          # loading pad, a touch higher than the door aprons


def _track(pts, w):
    """A worn track: a polyline buffered to a half width w, square ends."""
    return LineString(pts).buffer(w, cap_style=2, join_style=2)


def _clipped(m, cell, g, mat, dz, tint=None, step=4.):
    g = g.intersection(cell_box(cell))
    if g.is_empty or g.area < 3: return
    m.drape(mat, g, dz, step, tint)


def build(cell, m, lod):
    if lod: return                        # lod 1+: the wear reads as plain ground
    r = rng(cell, "wear")

    # ---- cars pulled off the service road (w1046630355, centreline y -1088.6)
    #      onto the grass strip in front of the repair / shop row (r17405581,
    #      north wall y -1096): dust and oil stains along its front
    for pts, w, tint in (
            ([(5140, -1092.8), (5162, -1092.2), (5184, -1093.2)], 2.0, "#c9c6c0"),
            ([(5148, -1093.4), (5153, -1092.6)], 1.4, "#bdbab2")):
        _clipped(m, cell, _track(pts, w), "gravel", GRAV_DZ, tint, 3.)
        _clipped(m, cell, _track(pts, w * .55), "soil", GRAV_DZ + .012, "#a8b4c0", 3.)

    # ---- wear along the warehouse belt on Самоков: cars pull into the open
    #      strip between the warehouse wall (edge 4, y -1054..-1048) and the
    #      road in front of it - the ground north of the wall is the building itself
    _clipped(m, cell, _track([(5062, -1056.0), (5088, -1057.5), (5096, -1055.5)], 2.4),
             "gravel", GRAV_DZ, "#cfccc6", 3.)

    # ---- concrete loading pad against the south wall of the big warehouse:
    #      the wall edge whose 6 m deep pad stays OUTSIDE the building
    b = D.by_id.get("w166204764")
    if b:
        poly = Polygon(b["ring"])
        ring = list(b["ring"])
        n = len(ring)
        best = None
        for i in range(n):
            p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % n], float)
            L = float(np.hypot(*(q - p)))
            if L < 20: continue
            ny = (p[0] - q[0]) / L                               # outward for a CCW ring
            if ny > -.8: continue
            g = Polygon([(p[0], p[1] - .3), (q[0], q[1] - .3),
                         (q[0], q[1] - .3 - 6.0), (p[0], p[1] - .3 - 6.0)])
            out = g.difference(poly).area
            if out < 40: continue
            if best is None or out > best[0]: best = (out, p, q)
        if best:
            out, p, q = best
            g = Polygon([(p[0], p[1] - .3), (q[0], q[1] - .3),
                         (q[0], q[1] - .3 - 6.0), (p[0], p[1] - .3 - 6.0)]).difference(poly)
            _clipped(m, cell, g, "concrete", CONC_DZ, "#b9b6ae", 4.)
            # a couple of worn paint patches so the pad is not one flat slab
            for k in range(3):
                u = r.uniform(.15, .75)
                x = p[0] + (q[0] - p[0]) * u
                y = p[1] + (q[1] - p[1]) * u - .3 - r.uniform(1., 5.)
                _clipped(m, cell, LineString([(x, y), (x + r.uniform(2., 5.), y - r.uniform(-1., 1.))]).buffer(.5, cap_style=2),
                         "concrete", CONC_DZ + .012, "#8f8c84", 3.)

    # ---- worn footpath across the courtyard of Тинтява 17А (w225249184 spans
    #      y -1199..-1177) from its north corner to the дюнер shed (m2500118841,
    #      y -1162..-1156): the courtyard itself is y -1177..-1162
    _clipped(m, cell, _track([(5001.5, -1176.5), (5000.8, -1170.), (5001.0, -1163.)], 1.1),
             "gravel", GRAV_DZ, "#d0cdc6", 3.)
    _clipped(m, cell, _track([(5001.5, -1176.5), (5004.5, -1173.5)], .8), "soil", GRAV_DZ + .01, "#aeb9c4", 3.)

    # ---- a worn shortcut between the service road and the Тинтява restaurant
    #      (w166204700, centre 5036,-1136) where everyone walks instead of
    #      going round
    _clipped(m, cell, _track([(5030, -1140.), (5026, -1146.), (5022, -1152.)], .9),
             "gravel", GRAV_DZ, "#cdcac2", 3.)