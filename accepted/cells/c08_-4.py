"""c08_-4 business edge on bul. Bulgaria: the service yard behind Vertigo business center.
A paved walk along the south face of the tower, bike racks and bins by the entrance side,
bollards where the walk meets the yard road. The big carport and the parking lot keep
their own geometry (building module / areas module); this cell only stitches the yard."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13


def _free(cell):
    bu = [shapely.Polygon(b["ring"], b["holes"] or None) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(60))]
    bu = shapely.union_all(bu)
    sf = surfaces(cell)
    keep = [sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "steps")
            if sf.get(k) is not None and not sf[k].is_empty]
    return bu, (shapely.union_all(keep) if keep else shapely.Polygon())


def build(cell, m, lod):
    bu, busy = _free(cell)
    step = 4.0 if lod == 0 else 16.0
    # paved walk along the south face of Vertigo, from the cell edge to its east corner
    g = LineString([(-199, -2314), (-175, -2318), (-152, -2319)]).buffer(1.3, cap_style=2, join_style=2)
    g = g.difference(bu).difference(busy)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("paving", q, PAVE_Z, step, "#b8b4ac")
    # gravel apron in front of the small industrial shed
    g = LineString([(-124, -2296), (-110, -2296), (-108, -2286)]).buffer(2.0, cap_style=2, join_style=2)
    g = g.difference(bu).difference(busy)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("gravel", q, 0.07, step, "#c9c2b2")


def place(cell):
    g = ground
    ok = lambda x, y: not R.in_lane(x, y, 0.4)
    # bike racks and a bin by the tower's south-east corner (the mapped entrance side)
    if ok(-153, -2317): yield "furniture/bike_rack", -153, -2317, g(-153, -2317) + PAVE_Z, 90, 1.0
    if ok(-156, -2317): yield "furniture/bike_rack", -156, -2317, g(-156, -2317) + PAVE_Z, 90, 1.0
    if ok(-150.5, -2316.5): yield "furniture/bin_steel", -150.5, -2316.5, g(-150.5, -2316.5) + PAVE_Z, 0, 1.0
    # bollards where the walk meets the yard road at the cell edge
    for x in (-198, -195, -192):
        if ok(x, -2313.5): yield "furniture/bollard", x, -2313.5, g(x, -2313.5) + PAVE_Z, 0, 1.0
    # a car waiting by the parking-lot entrance (mapped parking_entrance area)
    if ok(-96, -2354): yield "vehicles/punto", -96, -2354, g(-96, -2354), 120, 1.0