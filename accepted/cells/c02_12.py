"""Cell c02_12 (Ovcha kupel NE fringe, x -1400..-1200, y 800..1000): village quarter of
small 1979-99 houses on the west, a warehouse/transport yard cluster in the middle,
the retail row on бул. Овча купел and the tram bed at the SE corner.

What is added (the shared modules leave these empty):
  - worn dirt paths from the houses of the village quarter to the nearest pavement
  - gravel aprons in front of the warehouse / garage / shed doors (they open onto bare yard)
  - a worn track through the warehouse yard where the machines have parked over the years
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces

PATH_W = 1.2          # m, worn path width
DZ = 0.09             # m above terrain: yard/grass sit at 0.06, +3 cm so it shows
SOIL = "#c6bba7"      # light tint: vertex colour can only darken the soil texture
GRAVEL = "#c9c4b8"


# ------------------------------------------------------------------ shared helpers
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
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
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
    """(midpoint, outward normal) of every ring edge; ring is counter-clockwise so outward = (dy, -dx)."""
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


def front_path(m, ctx, bid, off=1.1, limit=70, width=PATH_W):
    """Worn path from the house front (edge whose outside touches dirt) to the nearest pavement."""
    b = D.by_id.get(bid)
    if not b or ctx["paved"].is_empty:
        return
    best = None
    for mid, nrm in _edges(b):
        q = mid + nrm * off
        if ctx["paved"].contains(shapely.Point(q)) or ctx["lane"].contains(shapely.Point(q)):
            continue
        _, s = nearest_points(shapely.Point(q), ctx["paved"])
        dist = math.dist(q, (s.x, s.y))
        if dist > limit:
            continue
        if best is None or dist < best[0]:
            best = (dist, tuple(q), (s.x, s.y))
    if best:
        worn(m, ctx, [best[1], best[2]], width=width)


def door_aprons(m, ctx, bid, r=3.2, every_edge=False):
    """Gravel aprons outside every warehouse/garage edge that opens onto bare yard."""
    b = D.by_id.get(bid)
    if not b:
        return
    k = 0
    for mid, nrm in _edges(b):
        q = mid + nrm * (r * .6)
        pt = shapely.Point(q)
        if not (ctx["free"].contains(pt) and not ctx["lane"].contains(pt.buffer(1.0))):
            continue
        if not every_edge:
            k += 1
            if k > 2:
                continue
        pad(m, ctx, q[0], q[1], r)


# ------------------------------------------------------------------ the cell itself
VILLAGE = ("w174921754", "w447094512", "w174921769", "w174921787", "w447094542", "w175046010",
           "w175046048", "w381833601", "w447099742", "w447099756", "w447099757", "m52",
           "w175046029", "m202", "w175046018", "w381833607", "w447099738", "w447099746",
           "w447099730", "w447099718", "w447099732")
YARD_IDS = ("w175046067", "w175046059", "w447099753", "w381833596", "w167323644", "w447094504",
            "w447094562", "w381833618", "w167324015", "w447099749", "w447094522",
            "w447094523", "m1860020954", "w447094489", "w447099741", "w447099743", "w447099750", "m76")


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: the blocks and trees carry the view
    ctx = _ctx(cell)
    for bid in VILLAGE:
        front_path(m, ctx, bid)
    for bid in YARD_IDS:
        door_aprons(m, ctx, bid)
    # the track the loaders drove between the sheds: worn dirt through the yard
    worn(m, ctx, [(-1395.0, 946.0), (-1349.0, 947.0), (-1310.0, 940.0), (-1275.0, 930.0),
                  (-1252.0, 918.0), (-1240.0, 900.0)], width=2.6)
    worn(m, ctx, [(-1275.0, 930.0), (-1262.0, 895.0), (-1250.0, 872.0)], width=2.2)


def place(cell):
    # bins and a thuja hedge in front of the two dormitories (spots verified on yard/grass)
    yield "furniture/bin_steel", -1297.7, 902.2, float(ground(-1297.7, 902.2)) + 0.06, 20.0, 1.0
    yield "furniture/bin_steel", -1305.0, 912.0, float(ground(-1305.0, 912.0)) + 0.06, 200.0, 1.0
    for i, (x, y) in enumerate(((-1295.5, 900.6), (-1292.7, 900.7), (-1290.0, 901.8), (-1287.0, 902.5))):
        yield "trees/thuja", x, y, float(ground(x, y)) + 0.06, 37.0 * i, 0.8