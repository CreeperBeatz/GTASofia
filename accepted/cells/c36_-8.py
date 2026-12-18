"""c36_-8 - Darvenitsa South: the 1980s tower yard around "13-ти блок".

What the cell needs from us: the towers have no frontage life - worn dirt paths
where residents cut corners between the blocks, concrete entrance pads, benches
and bins at the tower doors, bike racks at the university forecourt and a line of
bollards keeping cars off the grass in front of 13-ти блок.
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
        """standing spot: not on a sealed surface, not in a traffic lane"""
        return self.open(x, y) and not shapely.contains(self.lane(), Point(x, y))

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def _rectpoly(x, y, w, d, rot=0.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(x + ca * u - sa * v, y + sa * u + ca * v)
                    for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def worn_path(m, S, pts, width=2.4, dz=0.09):
    """a dirt footpath worn into the grass: draped a few cm above the grass sheet"""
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


def pad(m, S, x, y, w, d, rot=0.0):
    """concrete entrance pad, 2 cm above the pavement sheet it may touch"""
    if not S.free(x, y):
        return
    poly = _rectpoly(x, y, w, d, rot)
    for k in ("carriageway", "water", "cut", "tram_bed", "building", "pavement", "path_paved"):
        g = S.sf.get(k)
        if g is not None:
            poly = poly.difference(g)
    for g in shapely.get_parts(poly):
        if g.geom_type == "Polygon" and g.area > 1.5:
            m.drape("concrete", g, 0.15, 3.0, color="#a49f94")


# the corner-cut paths of the tower yard, and the pads at the doors
PATHS = [
    [(5484, -3070), (5482, -3092), (5480, -3116), (5479, -3140)],   # 13-ти блок -> tower 1
    [(5479, -3146), (5492, -3149), (5504, -3151), (5512, -3152)],   # along tower 1 north
    [(5548, -3086), (5553, -3092), (5556, -3100)],                  # tower 3 west side
    [(5424, -3128), (5430, -3116), (5436, -3104)],                  # shops west
]
PADS = [
    (5484, -3072, 6.0, 3.0, 0.0),      # 13-ти блок forecourt (the tower doors already get steps)
]


def build(cell, m, lod):
    if lod:
        return                       # lod 1: the paths are invisible from 700 m, save the budget
    S = _Site(cell)
    for pts in PATHS:
        worn_path(m, S, pts)
    for x, y, w, d, rot in PADS:
        pad(m, S, x, y, w, d, rot)


# benches and bins at the doors, racks at the university, bollards on the forecourt
BENCH = [
    (5481, -3143, 270), (5488, -3143, 270),   # tower 1 north side, looking at the path
    (5503, -3149, 90),                        # between the towers
    (5520, -3117, 180),                       # tower 2
    (5569, -3047, 180),                       # tower 3
    (5484, -3101, 180), (5483, -3124, 180),   # beside the long path
]
IRON = [(5483, -3075, 270), (5490, -3075, 270)]          # 13-ти блок forecourt
BIN = [(5484, -3145), (5524, -3116), (5573, -3046), (5489, -3071), (5478, -3110)]
RACK = [(5495, -3072, 0), (5517, -3114, 90)]
BOLL = [(5482, -3077, 0), (5486, -3077, 0), (5490, -3077, 0), (5494, -3077, 0)]


def place(cell):
    S = _Site(cell)
    for x, y, rot in BENCH + IRON:
        if S.free(x, y):
            yield "furniture/bench" if (x, y, rot) in BENCH else "furniture/bench_iron", \
                x, y, S.z(x, y), rot, 1.0
    for x, y in BIN:
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), 0.0, 1.0
    for x, y, rot in RACK:
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    for x, y, rot in BOLL:
        if S.free(x, y):
            yield "furniture/bollard", x, y, S.z(x, y), rot, 1.0