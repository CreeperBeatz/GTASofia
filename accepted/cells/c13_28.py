"""c13_28 – the school and kindergarten corner, the Смолита and Симпатико terraces,
the worn courtyard paths, and the small private plots between the garage rows.

Standalone: helpers copied here, no imports from other cell files.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import rng, ground, surfaces
from ks import roads as RO

WOOD = "#8a6a42"
SOIL_DZ = 0.08
POLE_H = 1.9
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "playground": .06, "pitch": .04}
_OK = ("grass", "yard", "pavement", "path_paved", "path_unpaved", "playground", "pitch")


def _spot(cell, x, y):
    if RO.in_lane(x, y):
        return None
    for c in _OK:
        g = surfaces(cell).get(c)
        if g is not None and g.contains(Point(x, y)):
            return x, y, float(ground(x, y)) + _DZ.get(c, .05)
    return None


def _path(m, pts, w=0.9):
    m.drape("soil", LineString(pts).buffer(w, resolution=6), SOIL_DZ, step=2.0)


def _blob(m, x, y, r=1.1):
    m.drape("soil", Point(x, y).buffer(r, resolution=8), SOIL_DZ, step=2.0)


def _clothesline(m, x0, y0, x1, y1, z, n=2):
    """two wooden poles with a sagging wire between them and a couple of cloths"""
    for x, y in ((x0, y0), (x1, y1)):
        m.tube("wood", [(x, y, z), (x, y, z + POLE_H)], 0.045, 6, WOOD)
    for k in range(n):
        h = z + POLE_H - 0.12 - 0.10 * k
        sag = 0.12
        mid = ((x0 + x1) / 2, (y0 + y1) / 2, h - sag)
        m.tube("metal_dark", [(x0, y0, h), mid, (x1, y1, h)], 0.010, 4)
        # a sheet hanging on the wire
        r = rng(x0 + k, y0, "cloth")
        t = 0.3 + 0.4 * r.random()
        px = x0 + (x1 - x0) * (0.25 + 0.5 * r.random())
        py = y0 + (y1 - y0) * (0.25 + 0.5 * r.random())
        w = 0.7
        m.box("fabric", (px, py, h - 0.45 - 0.10 * k), (w, 0.03, 0.9),
              rot=math.degrees(math.atan2(y1 - y0, x1 - x0)),
              color=r.choice(["#c9c4bb", "#8f9aa5", "#b06a52", "#d8d2c4"]), bottom=False)
    return m


def _tyre_planter(m, x, y, z, stacked=1):
    for k in range(stacked):
        zz = z + 0.25 * k
        m.revolve("rubber", [(0.34, 0), (0.34, 0.24), (0.19, 0.24), (0.19, 0), (0.34, 0)],
                  (x, y, zz), 10, smooth=False)
    m.polygon("soil", [(x + 0.19 * math.cos(a), y + 0.19 * math.sin(a))
                       for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], z + 0.25 * stacked - 0.06)
    return m


def _garden_plot(m, x, y, z, rot, w=3.0, d=2.0):
    """a low wooden frame with dark soil inside - the private vegetable patch"""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.14), (math.dist(p, q), 0.06, 0.28), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    m.polygon("soil", P, z + 0.10)
    return m


def build(cell, m, lod):
    if lod >= 2:
        return m
    # ---- worn paths in the courtyard between бл. 208 and the school
    _path(m, [(862.0, 4090.0), (868.0, 4095.0), (872.0, 4100.0)])
    # ---- around the schoolyard benches and the kindergarten doors
    for x, y in ((940.0, 4118.0), (946.0, 4118.3), (960.0, 4120.0), (975.0, 4056.5), (950.0, 4095.5)):
        _blob(m, x, y)
    # ---- worn ground along the garage lanes
    if lod < 1:
        _path(m, [(836.0, 4171.5), (842.0, 4172.5), (848.0, 4173.0)], w=0.8)
    for x, y in ((838.0, 4170.0), (848.0, 4174.0), (852.0, 4170.0)):
        _blob(m, x, y, 1.4)
    if lod < 1:
        # private plots and washing between the garage rows
        _garden_plot(m, 838.0, 4169.6, ground(838.0, 4169.6) + 0.06, 8.0)
        _clothesline(m, 846.5, 4173.6, 852.0, 4171.6, ground(849.0, 4172.6) + 0.06)
        _tyre_planter(m, 835.5, 4171.0, ground(835.5, 4171.0) + 0.06)
        _tyre_planter(m, 850.8, 4174.6, ground(850.8, 4174.6) + 0.06, stacked=2)
    return m


def place(cell):
    r = rng(cell, "c13_28furniture")
    # Смолита terrace: picnic tables in the yard south of the restaurant
    for x, y in ((827.0, 4051.5), (833.0, 4052.3)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/picnic_table", s[0], s[1], s[2], r.uniform(0, 180), 1.0
    s = _spot(cell, 830.0, 4050.6)
    if s:
        yield "furniture/bench", s[0], s[1], s[2], 190.0 + r.uniform(-6, 6), 1.0
    # Симпатико cafe terrace in the yard behind бл. 203
    for x, y in ((820.0, 4126.3), (818.8, 4128.4)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/picnic_table", s[0], s[1], s[2], r.uniform(0, 180), 1.0
    # kindergarten playground: a swing and a slide on the grass
    s = _spot(cell, 975.0, 4055.5)
    if s:
        yield "furniture/swing", s[0], s[1], s[2], 20.0 + r.uniform(-10, 10), 0.82
    s = _spot(cell, 970.5, 4090.0)
    if s:
        yield "furniture/slide", s[0], s[1], s[2], 200.0 + r.uniform(-15, 15), 0.82
    # schoolyard benches and bike racks
    for x, y, rot in ((940.0, 4118.0, 205.0), (946.0, 4118.3, 205.0)):
        s = _spot(cell, x, y)
        if s:
            yield "furniture/bench", s[0], s[1], s[2], rot + r.uniform(-6, 6), 1.0
    s = _spot(cell, 958.5, 4120.5)
    if s:
        yield "furniture/bike_rack", s[0], s[1], s[2], 15.0, 1.0
    # one car parked on the grass before the garages
    s = _spot(cell, 836.0, 4172.6)
    if s:
        yield "vehicles/logan", s[0], s[1], s[2] - 0.06, 100.0 + r.uniform(-6, 6), 1.0