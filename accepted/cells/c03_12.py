"""Cell c03_12 (Ovcha kupel NE fringe, x -1200..-1000, y 800..1000): the big
бул. Овча купел / Житница / Никкола Мушанов intersection with its tram line, the
"Balkancar AD" park on the east and a small parking at the NE corner.

What is added (the shared modules leave these empty):
  - worn dirt paths across the park: from the tram stops and the bus stops into the trees
  - a dirt pad under the mapped waste container at the parking
  - benches and bins at the two tram stops and the bus stop (the data maps the stops, not the furniture)
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces

PATH_W = 1.3
DZ = 0.09
SOIL = "#c6bba7"


def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    from ks import roads as RO
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                        and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(free=pick(("grass", "yard", "bare", "wood")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "playground", "pitch")))


def worn(m, ctx, pts, width=PATH_W, mat="soil", dz=DZ, color=SOIL):
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 3:
        return
    m.drape(mat, piece, dz, 2.0, color)


def pad(m, ctx, x, y, r, mat="gravel", dz=0.10, color=None):
    piece = shapely.Point(x, y).buffer(r, 16).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


PARK_PATHS = (
    # tram stop (-1154.1, 896.8) west platform, into the park and on to the belt
    [(-1152.0, 896.0), (-1146.0, 890.0), (-1138.0, 884.0), (-1128.0, 880.0), (-1118.0, 878.0)],
    # tram stop (-1136.3, 918.6): from the platform across the grass to the footbridge side
    [(-1134.5, 917.0), (-1128.0, 910.0), (-1122.0, 902.0)],
    # bus stop "Balkancar AD" (-1118.4, 967.3): into the park along the fence
    [(-1120.5, 966.0), (-1128.0, 960.0), (-1136.0, 952.0), (-1142.0, 942.0)],
    # the parking at the NE corner down into the park
    [(-1147.0, 968.0), (-1144.0, 958.0), (-1140.0, 946.0), (-1136.0, 934.0)],
)


def build(cell, m, lod):
    if lod:
        return
    ctx = _ctx(cell)
    for pts in PARK_PATHS:
        worn(m, ctx, pts)
    # bare dirt under the mapped waste container at the parking (-1133.2, 988.8)
    pad(m, ctx, -1133.2, 988.8, 3.0, mat="gravel", color="#b9b2a4")


def place(cell):
    # benches and bins at the two tram stops and the bus stop (spots verified on pavement/yard)
    yield "furniture/bench_iron", -1156.5, 896.8, float(ground(-1156.5, 896.8)) + 0.13, 0.0, 1.0
    yield "furniture/bin_steel", -1158.1, 894.8, float(ground(-1158.1, 894.8)) + 0.13, 0.0, 1.0
    yield "furniture/bench_iron", -1133.5, 920.5, float(ground(-1133.5, 920.5)) + 0.06, 135.0, 1.0
    yield "furniture/bench_iron", -1116.4, 967.3, float(ground(-1116.4, 967.3)) + 0.13, 180.0, 1.0
    # a bin by the mapped bench in the park, so it is not alone
    yield "furniture/bin_steel", -1158.8, 846.8, float(ground(-1158.8, 846.8)) + 0.06, 0.0, 1.0