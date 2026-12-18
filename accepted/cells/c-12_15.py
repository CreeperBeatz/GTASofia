"""c-12_15, Suhodol east: three long garage / warehouse sheds wrapped around the bend of the
service road in the forest edge. The generic module leaves plain lawn between wall and road:
this cell lays the gravel forecourts in front of each door row, the worn dirt spurs down to
the road, parked cars, containers, bins, street lamps and the concrete utility pole the map
puts in the trees to the south. Sizes in metres."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

PAD_Z, PATH_Z = .09, .12          # gravel forecourt / worn dirt track above the terrain
BASE = ("grass", "yard", "industrial", "bare")
BOX = box(-4200, 1400, -4000, 1600)                  # the cell: nothing of ours leaves it

# ---- footprints that are real and must stay clear -------------------------------
FOOT = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", "c-12_15")}
F307, F386, F000 = FOOT["w167324307"], FOOT["w167324386"], FOOT["w167324000"]
POLE = (-4097.56, 1530.44)                                       # D.points utility pole

# ---- gravel forecourts: strip along each door wall, 3.4 m out, 1 m past the ends
APRONS = [
    [(-4128.4, 1536.7), (-4176.3, 1561.0), (-4174.8, 1564.0), (-4126.9, 1539.7)],   # w167324307 NNE doors
    [(-4101.3, 1601.5), (-4134.4, 1561.0), (-4137.0, 1563.1), (-4103.9, 1603.6)],   # w167324386 WNW doors
    [(-4148.5, 1569.6), (-4119.5, 1605.2), (-4116.8, 1603.0), (-4145.9, 1567.4)],   # w167324000 ESE doors
]

# ---- worn dirt spurs: road edge to each door row --------------------------------
PATHS = [
    [(-4157.0, 1556.0), (-4153.5, 1552.0), (-4151.5, 1549.5)],       # road dip to the 307 doors
    [(-4166.0, 1553.5), (-4158.0, 1551.0), (-4150.0, 1550.0), (-4142.0, 1553.0)],   # along the 307 forecourt
    [(-4126.0, 1580.0), (-4121.5, 1582.5), (-4118.5, 1583.5)],       # road to the 386 doors
    [(-4141.0, 1583.0), (-4136.5, 1585.5), (-4133.0, 1587.0)],       # road to the 000 doors
]

# ---- parked cars: x, y, heading deg ---------------------------------------------
CARS = [
    (-4146.0, 1553.0, -38.0), (-4160.0, 1561.0, -38.0),              # south verge of the road dip
    (-4121.0, 1584.0, 50.0), (-4130.5, 1583.0, 50.0),                # between road and the two north sheds
]
CONTAINERS = [(-4184.5, 1551.5, -62.0, "container"), (-4124.5, 1539.5, -62.0, "container_green")]
BINS = [(-4155.5, 1551.5, 0.0), (-4123.5, 1582.0, 0.0)]
LAMPS = [(-4146.0, 1553.5, 232.0), (-4138.1, 1573.8, 50.0)]          # at the bend, by the 000 doors


def _base(cell):
    gs = [g for k, g in surfaces(cell).items() if k in BASE]
    return shapely.unary_union(gs) if gs else shapely.Polygon()


def _avoid(cell):
    """Rails, roads and building footprints: nothing of ours lies on them."""
    gs = []
    for r in D.roads:
        if len(r["pts"]) < 2 or r.get("bridge"):
            continue
        k = r["kind"]
        if k.startswith("rail"):
            gs.append(LineString(r["pts"]).buffer(2.6))
        elif k in ("footway", "steps", "cycleway"):
            gs.append(LineString(r["pts"]).buffer(.9))
        else:
            gs.append(LineString(r["pts"]).buffer((r.get("width") or 4.0) / 2 + .5))
    for g in FOOT.values():
        gs.append(g.buffer(.3))
    return shapely.unary_union(gs)


def _drape(cell, m, shapes, avoid, mat, dz, step=4.0):
    for g in shapes:
        if g.is_empty:
            continue
        g = g.difference(avoid)
        if g.area < 1.5:
            continue
        m.drape(mat, g, dz, step)


def _pole(m, x, y):
    """The map's concrete utility pole: shaft, cross-arm, two insulators, gravel collar."""
    g = float(ground(x, y))
    m.drape("concrete", Point(x, y).buffer(.7), .10, 2.0)
    m.tube("concrete", [(x, y, g - .4), (x, y, g + 8.4)], [.17, .10], 8, "#b0aca0")
    m.box("concrete", (x, y, g + 7.55), (1.7, .14, .14), 25, "#a8a49a")
    for s in (-.62, .62):
        m.tube("flat", [(x + s * .906, y + s * .423, g + 7.62), (x + s * .906, y + s * .423, g + 7.82)],
               [.05, .05], 6, "#6e7a72")
    m.tube("concrete", [(x, y, g + 8.4), (x, y, g + 8.75)], [.10, .02], 8, "#b0aca0")


def build(cell, m, lod):
    avoid = _avoid(cell)
    base = _base(cell)
    # gravel forecourts in front of the three door rows (the 386 and 000 strips cross the
    # cell line to the north: clip them, the neighbour cell draws its own half)
    _drape(cell, m, [Polygon(a).intersection(BOX) for a in APRONS], avoid, "gravel", PAD_Z)
    # worn dirt spurs on top of them and on the grass
    for line in PATHS:
        g = LineString(line).buffer(1.1, cap_style=2).intersection(base).difference(avoid)
        if not g.is_empty and g.area > 1.5:
            m.drape("soil", g, PATH_Z, 3.0)
    # the utility pole standing in the trees south of the sheds
    _pole(m, *POLE)
    m.cover("c-12_15")


def place(cell):
    avoid = _avoid(cell)
    base = _base(cell)
    yard = shapely.unary_union([Polygon(a) for a in APRONS] +
                               [g.difference(avoid) for g in (F307.buffer(4.5), F386.buffer(4.0), F000.buffer(4.0))])
    for x, y, rot in CARS:
        p = Point(x, y)
        if R.in_lane(x, y, .4) or avoid.contains(p) or not (base.buffer(.01).union(yard)).contains(p):
            continue
        yield "vehicles/" + rng(cell, "car", x, y).choice(["hatch", "logan", "wagon", "punto", "compact", "ducato"]), x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot, kind in CONTAINERS:
        yield "furniture/" + kind, x, y, float(ground(x, y)) + PAD_Z, rot, 1.0
    for x, y, rot in BINS:
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y, rot in LAMPS:
        yield "lights/lamp_conc", x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((-4156.5, 1552.5), (-4122.5, 1581.0), (-4183.0, 1549.0)):
        yield "furniture/trashbag", x, y, float(ground(x, y)) + PAD_Z, rng(cell, "bag", x, y).uniform(0, 180), 1.0