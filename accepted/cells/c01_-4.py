"""Cell c01_-4 hand details: the residence checkpoint. The gate leaf, fence and
guard house come from the map data (ground/barriers, buildings); what the data
does not carry is the pair of steel bollards flanking the driveway and the
gravel apron worn into the verge where cars turn in.

Bus stop "НИМ" and its bin are placed automatically from the point data.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces


def build(cell, m, lod):
    # gravel apron on both sides of the gate driveway (never on the carriageway)
    sf = surfaces(cell)
    yard, car = sf.get("yard"), sf.get("carriageway")
    if yard is None:
        return
    g = Point(-1499.7, -2274.9).buffer(4.2, quad_segs=12).intersection(yard)
    if car is not None:
        g = g.difference(car)
    if g.is_empty:
        return
    m.drape("gravel", g, dz=.08, step=2 if lod == 0 else 8)


def place(cell):
    # four steel bollards, two each side of the driveway, 2.3 m off the centre line
    r = rng(-1499, -2274, "gate14")
    for x, y in ((-1501.8, -2273.6), (-1501.4, -2271.9), (-1497.3, -2274.5), (-1496.9, -2272.9)):
        yield "furniture/bollard", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0