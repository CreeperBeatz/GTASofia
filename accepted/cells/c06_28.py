"""c06_28: the central entrance of Zapaden park and its flowerbeds.
Own geometry: paved plaza over the mapped pedestrian area (where nothing is
paved yet), concrete curbs round the flowerbeds, two gravel desire paths on
the grass, benches and bins at the entrance.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, Mesh


def _areas(cell, kind):
    return [a for a in D.in_cell("areas", cell) if a["kind"] == kind]


def _poly(a):
    return shapely.make_valid(Polygon(a["ring"]))


def _zrow(z0fn, pts):
    return lambda xs, ys: np.array([z0fn(x, y) for x, y in zip(xs, ys)])


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "park")

    # ---- the entrance plaza: pave the mapped pedestrian area where nothing is paved yet
    plaza = None
    for a in _areas(cell, "highway=pedestrian"):
        plaza = _poly(a)
    if plaza is not None:
        plaza = plaza.intersection(shapely.box(*D.cells[cell]["bounds"]))  # the ring runs into the next cell
        if plaza.is_empty: plaza = None
    if plaza is not None:
        # only hard surfaces block the paving: the grass and wood layers cover the
        # whole cell underneath everything, and the flowerbeds keep their own soil
        HARD = {"pavement", "path_paved", "carriageway", "parking", "building",
                "cycleway", "steps", "flowerbed", "wood"}
        taken = unary_union([g for k, g in _surfaces_of(cell).items()
                             if k in HARD and g.intersects(plaza)])
        free = plaza.difference(taken.buffer(0.15))
        if not free.is_empty and free.area > 20:
            m.drape("paving", free, dz=.135, step=2.0)
            # a darker band of setts along the middle of the alley, like real Sofia squares
            cx = plaza.centroid
            band = free.intersection(LineString([(plaza.bounds[0] - 1, cx.y + 3), (plaza.bounds[2] + 1, cx.y - 3)]).buffer(2.2))
            if not band.is_empty and band.area > 8:
                m.drape("paving_slab", band, dz=.16, step=2.0, color="#9d968a")

    # ---- curbs round every flowerbed: the generic ground module already sweeps
    #      one (gen/ground/areas.py build_flowerbed); a second curb here would
    #      stand 1 cm from it and flicker

    # ---- two worn gravel shortcuts across the grass (people always cut these corners)
    for path in ([(-455.0, 4160.0), (-462.0, 4156.0), (-470.0, 4152.0), (-476.0, 4146.0)],
                 [(-497.0, 4128.0), (-490.0, 4122.0), (-483.0, 4118.0)]):
        line = LineString(path)
        m.drape("gravel", line.buffer(1.0, cap_style=1), dz=.09, step=2.0, color="#9a8f7c")

    # ---- a low stone seat wall along the plaza's south edge, where people sit
    for (x, y, rot, w) in ((-452.0, 4145.5, 8.0, 3.0), (-444.0, 4148.5, 8.0, 2.2)):
        z = ground(x, y)
        m.box("stone", (x, y, z + .22), (w, .5, .44), rot, "#a29a8c")
        m.box("stone", (x, y, z + .47), (w + .08, .56, .07), rot, "#b0a897")


def _surfaces_of(cell):
    """Ground surfaces that already exist in this cell (from the generic modules)."""
    try:
        from ks import surfaces
        s = surfaces(cell)
        return {k: g for k, g in s.items() if g is not None and not g.is_empty}
    except Exception:
        return {}


def place(cell):
    r = rng(cell, "parkprops")
    # benches around the plaza facing the flowerbeds, bins at the crossing
    for (x, y, rot) in ((-456.0, 4158.0, 190.0), (-448.0, 4160.0, 195.0), (-441.0, 4162.0, 200.0),
                        (-462.0, 4168.0, 150.0), (-434.0, 4182.0, 265.0)):
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot + r.uniform(-3, 3), 1.0
    for (x, y, rot) in ((-436.0, 4183.5, 0.0), (-468.0, 4156.0, 90.0)):
        yield "furniture/bin_steel", x, y, ground(x, y) + .13, rot, 1.0
    yield "furniture/bike_rack", -466.0, 4157.0, ground(-466.0, 4157.0) + .13, 20.0, 1.0