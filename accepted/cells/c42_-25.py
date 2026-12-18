"""c42_-25: Sofia Park, east end. The bus stop "ж.к. София парк" on Рачо Петков
Казанджията, the restaurant at Д-р Емил Илиев, garages and sheds behind the plots.
Hand details: the shelter and bins at the bus stop "ж.к. София парк"."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, roads


def _houses(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        p = shapely.Polygon(b["ring"])
        if not p.is_valid: p = p.buffer(0)
        out.append(p)
    return out


def _spot(hs, x, y, gap=.35):
    if roads.in_lane(x, y, .25):
        q = roads.push_out(x, y, .8)
        if q is None or math.dist(q, (x, y)) > 5: return None
        x, y = q
    pt = Point(x, y)
    for h in hs:
        if h.buffer(gap).contains(pt): return None
    return x, y


def build(cell, m, lod):
    return m


def place(cell):
    hs = _houses(cell)
    # The sheltered stop "ж.к. София парк" (ref 2653) is mapped in the carriageway of
    # this narrow street, so the furniture module drops its shelter (the footprint
    # sweeps a traffic lane). The cell puts it on the pavement to the west, open side
    # facing the road, and a bin at each end. The sign for the second stop comes
    # from the furniture module.
    for nm, x, y, rot in (("furniture/shelter", 6608.6, -6441.0, 5.0),
                          ("furniture/bin_steel", 6608.6, -6438.2, 0.0),
                          ("furniture/bin_steel", 6608.7, -6443.8, 0.0)):
        q = _spot(hs, x, y, .4)
        if q is None: continue
        yield nm, q[0], q[1], float(ground(*q)) + .13, rot, 1.0