"""c02_08 - the Slavia sports base street frontage (Коломан / Славия): gravel yards
are already the carriageway module's, the pitch and the trees the shared ones. This
file adds the worn walking line from the service road to the two-storey house, a
bench and a bin by the office entrance and a bike rack - the everyday kit the map
does not carry as points."""
import math
from ks import D, ground, rng


def _path(m, pts, w=1.1, tint="#d8d2c6"):
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .02, color=tint)


def build(cell, m, lod):
    if lod:
        return
    # desire-line from the gravel service road to the house door at бл. "Коломан 1"
    _path(m, [(-1250, 129), (-1251, 131), (-1252, 132.5)], w=.9)
    # trodden line along the office front where the pavement is missing
    _path(m, [(-1300, 119), (-1308, 118), (-1316, 117)], w=.9, tint="#e2ddd2")


def place(cell):
    from ks import ground as g
    # bench + bin by the office entrance, on the grass verge
    yield "furniture/bench", -1310.0, 117.0, float(g(-1310.0, 117.0)) + .06, 260, .95
    yield "furniture/bin_steel", -1308.5, 116.0, float(g(-1308.5, 116.0)) + .02, 20, 1.0
    # bike rack near the office door
    yield "furniture/bike_rack", -1314.5, 117.0, float(g(-1314.5, 117.0)) + .06, 260, 1.0
    # a bench outside the restaurant, facing the yard
    yield "furniture/bench", -1347.5, 164.0, float(g(-1347.5, 164.0)) + .06, 200, .95