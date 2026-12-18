"""c36_-9 - Darvenitsa South: the school block (Zlatarski International School),
the two 2-storey dormitories behind it and the 16-storey tower to the west.

What the cell adds: worn paths through the school yard and between the dorms,
concrete pads at the two gates and at the lift_gate, benches and bins at the
school gate and the kiosk, bike racks for the pupils, bollards along the school
forecourt and the recycling corner pad under the containers.
Standalone file: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- small site helper (standalone copy of the furniture.py _Site idea) --------
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "bare": 0.0}


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self._lane = None

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return k
        return None

    def open(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def lane(self):
        if self._lane is None:
            bx = shapely.box(*cell_box(self.cell).bounds).buffer(30)
            self._lane = shapely.union_all(
                [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                 for r in roads.drivable()
                 if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(bx)]
                or [shapely.Point(1e7, 1e7)])
        return self._lane

    def free(self, x, y):
        return self.open(x, y) and not shapely.contains(self.lane(), Point(x, y))

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def _rectpoly(x, y, w, d, rot=0.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(x + ca * u - sa * v, y + sa * u + ca * v)
                    for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def worn_path(m, S, pts, width=2.2, dz=0.09):
    poly = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    poly = poly.difference(S.lane().buffer(0.3))
    for k in ("building", "carriageway", "water", "cut", "tram_bed", "pitch",
              "playground", "parking", "pavement", "path_paved"):
        g = S.sf.get(k)
        if g is not None:
            poly = poly.difference(g)
    poly = poly.intersection(shapely.box(*cell_box(S.cell).bounds))
    for g in shapely.get_parts(poly):
        if g.geom_type == "Polygon" and g.area > 3:
            m.drape("soil", g, dz, 4.0)


def pad(m, S, x, y, w, d, rot=0.0, mat="concrete", dz=0.15, color="#a49f94"):
    if not S.free(x, y):
        return
    poly = _rectpoly(x, y, w, d, rot)
    for k in ("carriageway", "water", "cut", "tram_bed", "building", "pavement", "path_paved"):
        g = S.sf.get(k)
        if g is not None:
            poly = poly.difference(g)
    for g in shapely.get_parts(poly):
        if g.geom_type == "Polygon" and g.area > 1.5:
            m.drape(mat, g, dz, 3.0, color=color)


PATHS = [
    [(5540, -3290), (5530, -3294), (5518, -3298), (5508, -3302)],   # school yard south
    [(5505, -3310), (5504, -3325), (5503, -3340)],                  # school west side
    [(5486, -3378), (5490, -3368), (5492, -3356)],                  # dorm courtyard
    [(5437, -3377), (5444, -3368), (5450, -3360)],                  # gate to the dorms
    [(5432, -3276), (5438, -3281), (5444, -3284)],                  # tower frontage
]
PADS = [
    (5437, -3378, 3.0, 2.0, 0.0),      # west gate
    (5425, -3392, 3.0, 2.0, 0.0),      # second gate
    (5485, -3312, 2.5, 2.0, 0.0),      # lift_gate
    (5540, -3292, 5.0, 2.5, 0.0),      # school forecourt
    (5489, -3304, 4.0, 2.5, 0.0),      # recycling corner (under the containers)
]
RECYCLE = (5489, -3304, 4.0, 2.5, 0.0)

BENCH = [(5536, -3291, 270), (5544, -3291, 270),      # school forecourt
         (5486, -3366, 0),                            # dorm courtyard, off the worn path
         (5440, -3375, 90),                           # by the gate
         (5434, -3279, 0),                            # tower frontage
         (5525, -3282, 0), (5536, -3282, 0)]          # kiosk
IRON = [(5524, -3296, 90), (5516, -3300, 0)]
BIN = [(5530, -3277), (5508, -3304), (5487, -3310), (5439, -3376), (5542, -3294)]
STONE = [(5540, -3294)]
RACK = [(5512, -3299, 0), (5548, -3296, 0), (5484, -3372, 90)]
BOLL = [(5532, -3295, 0), (5536, -3295, 0), (5540, -3295, 0), (5544, -3295, 0),
        (5548, -3295, 0)]


def build(cell, m, lod):
    if lod:
        return
    S = _Site(cell)
    for pts in PATHS:
        worn_path(m, S, pts)
    for x, y, w, d, rot in PADS:
        pad(m, S, x, y, w, d, rot)
    x, y, w, d, rot = RECYCLE
    pad(m, S, x, y, w, d, rot, mat="gravel", dz=0.10, color="#b5ac9c")


def place(cell):
    S = _Site(cell)
    for x, y, rot in BENCH:
        if S.free(x, y):
            yield "furniture/bench", x, y, S.z(x, y), rot, 1.0
    for x, y, rot in IRON:
        if S.free(x, y):
            yield "furniture/bench_iron", x, y, S.z(x, y), rot, 1.0
    for x, y in BIN:
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), 0.0, 1.0
    for x, y in STONE:
        if S.free(x, y):
            yield "furniture/bin_stone", x, y, S.z(x, y), 0.0, 1.0
    for x, y, rot in RACK:
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    for x, y, rot in BOLL:
        if S.free(x, y):
            yield "furniture/bollard", x, y, S.z(x, y), rot, 1.0