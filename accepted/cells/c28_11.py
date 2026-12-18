"""c28_11: the entrance plaza of the sports base - the circular paved square with
its radial bands, the two low government houses on Dragan Tsankov and the four-storey
institutional block at the south-east corner.

Hand-made here: nothing structural - the plaza, the lamps, the benches, the shelter
and the lift gate all come from the shared ground/props modules. Only a few litter
bags by the plaza benches, because a square with eight bins and no litter reads as
a render, not as a park.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, cell_box, surfaces


def build(cell, m, lod):
    pass                                                # the plaza is drawn by ground/paths


def place(cell):
    cb = cell_box(cell)
    sf = surfaces(cell)
    paved = [k for k in ("pavement", "path_paved", "paving") if sf.get(k) is not None]
    rr = rng(cell, "litter")
    bins = [p for p in D.points.get("waste_basket", []) if p.get("cell") == cell and cb.contains(Point(p["x"], p["y"]))]
    for p in rr.sample(bins, min(3, len(bins))):
        a = rr.uniform(0, 2 * math.pi)
        x = p["x"] + math.cos(a) * rr.uniform(0.7, 1.4)
        y = p["y"] + math.sin(a) * rr.uniform(0.7, 1.4)
        if not cb.contains(Point(x, y)):
            continue
        z = ground(x, y) + (0.13 if any(sf[k].contains(Point(x, y)) for k in paved) else 0.06)
        yield "furniture/trashbag", x, y, z, rr.uniform(0, 360), rr.uniform(0.8, 1.1)