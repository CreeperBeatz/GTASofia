"""Cell c02_13 (Ovcha kupel NE fringe, x -1400..-1200, y 1000..1200): the КООП Житница
supermarket with its customer parking and gates, the regional plant-protection office
behind it, industrial sheds to the west and north, small houses on the margins.

What is added (the shared modules leave these empty):
  - a worn walk from the customer parking across the dirt strip to the КООП entrance and ATM
  - worn paths from the two west gates towards the store
  - gravel aprons in front of the shed and warehouse doors
  - a line of bollards where the parking meets the grass, and a bike rack + bins at the entrance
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
    return dict(free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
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


def _edges(b):
    R = np.asarray(b["ring"], float)
    n = len(R)
    out = []
    for i in range(n):
        p, q = R[i], R[(i + 1) % n]
        L = float(np.hypot(*(q - p)))
        if L < 1.2:
            continue
        d = (q - p) / L
        out.append(((p + q) / 2, np.array([d[1], -d[0]])))
    return out


SHEDS = ("w167324709", "w447094543", "w167324140", "w447094532", "w447099721", "w447099726",
         "w167324359", "m1863921071", "w447099734")


def build(cell, m, lod):
    if lod:
        return
    ctx = _ctx(cell)
    # КООП entrance (-1282.1, 1107.3) and ATM (-1284.1, 1105.1): walk across the dirt strip
    worn(m, ctx, [(-1286.0, 1112.0), (-1283.0, 1108.0), (-1281.8, 1106.0)], width=2.0)
    worn(m, ctx, [(-1283.0, 1108.0), (-1284.2, 1104.6)], width=1.4)
    # the two west gates (-1326.5, 1118.8) and (-1319.2, 1112.0): worn ways towards the store
    worn(m, ctx, [(-1326.0, 1118.5), (-1318.0, 1116.0), (-1310.0, 1112.0), (-1300.0, 1108.0)], width=1.6)
    worn(m, ctx, [(-1319.0, 1112.0), (-1310.0, 1108.0), (-1300.0, 1106.0)], width=1.4)
    # office walkway: entrance side to the pavement along Житница
    b = D.by_id.get("w167324662")
    if b and not ctx["paved"].is_empty:
        best = None
        for mid, nrm in _edges(b):
            q = mid + nrm * 1.2
            if ctx["paved"].contains(shapely.Point(q)) or ctx["lane"].contains(shapely.Point(q)):
                continue
            _, s = nearest_points(shapely.Point(q), ctx["paved"])
            dist = math.dist(q, (s.x, s.y))
            if dist < 60 and (best is None or dist < best[0]):
                best = (dist, tuple(q), (s.x, s.y))
        if best:
            worn(m, ctx, [best[1], best[2]], width=1.6)
    # gravel aprons at the shed and warehouse doors
    for bid in SHEDS:
        b = D.by_id.get(bid)
        if not b:
            continue
        k = 0
        for mid, nrm in _edges(b):
            q = mid + nrm * 2.0
            pt = shapely.Point(q)
            if ctx["free"].contains(pt) and not ctx["lane"].contains(pt.buffer(1.0)):
                k += 1
                if k > 2:
                    continue
                pad(m, ctx, q[0], q[1], 3.2)
    # worn track between the northern sheds
    worn(m, ctx, [(-1362.0, 1170.0), (-1345.0, 1168.0), (-1325.0, 1165.0), (-1305.0, 1160.0)], width=2.4)


def place(cell):
    # bollards where the parking strip is clear of the road (spots verified)
    for x in (-1308.0, -1301.5, -1295.0):
        yield "furniture/bollard", x, 1093.5, float(ground(x, 1093.5)) + 0.06, 0.0, 1.0
    # bike rack and a bin by the КООП entrance (west side, on the dirt strip)
    yield "furniture/bike_rack", -1279.5, 1112.0, float(ground(-1279.5, 1112.0)) + 0.06, 90.0, 1.0
    yield "furniture/bin_steel", -1285.0, 1109.2, float(ground(-1285.0, 1109.2)) + 0.06, 0.0, 1.0