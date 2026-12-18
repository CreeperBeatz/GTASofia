"""Cell c05_05 (Krasno Selo, x -800..-600, y -600..-400): the blk 202/203 slabs,
the school by Lelinska chuka, the Лелинска чука row and the two garage colonies.

What is added (the shared modules leave these empty):
  - worn dirt paths from every doorstep of the mapped entrances to the nearest pavement
  - gravel aprons in front of both garage colonies (the doors open onto bare dirt)
  - sand under the little playground mapped as a point at (-770.1, -405.2)
  - the school flag pole on the yard in front of the main entrance
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces

PATH_W = 1.3          # m, worn path width
DZ = 0.09             # m above terrain: yard/grass surfaces sit at 0.06, +3 cm so it shows
SOIL = "#c6bba7"      # light tint: vertex colour can only darken the soil texture


# ------------------------------------------------------------------ shared helpers
def _doors(b, box=None):
    """Entrance positions in world coordinates, optionally kept to one cell (+2 m)."""
    R = b["ring"]; out = []
    for e in b.get("entrances") or []:
        i = e["edge"]
        if i >= len(R):
            continue
        p = np.asarray(R[i], float); q = np.asarray(R[(i + 1) % len(R)], float)
        L = float(np.hypot(*(q - p))) or 1.0
        t = min(max(float(e.get("at", L / 2)), 0.0), L)
        d = p + (q - p) * (t / L)
        if box and not (box[0] - 2 <= d[0] <= box[2] + 2 and box[1] - 2 <= d[1] <= box[3] + 2):
            continue
        out.append(tuple(d))
    return out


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


def to_pavement(ctx, p, limit=90):
    """Straight line from p to the nearest paved surface, if there is one close by."""
    if ctx["paved"].is_empty:
        return None
    _, q = nearest_points(Point(p), ctx["paved"])
    if math.dist(p, (q.x, q.y)) > limit:
        return None
    return [p, (q.x, q.y)]


def doorstep_paths(m, ctx, ids, box, every=1):
    for bid in ids:
        b = D.by_id.get(bid)
        if not b:
            continue
        for k, d in enumerate(_doors(b, box)):
            if k % every:
                continue
            ln = to_pavement(ctx, d)
            if ln:
                worn(m, ctx, ln)


def pad(m, ctx, x, y, r, mat="gravel", dz=0.10, color=None):
    piece = shapely.Point(x, y).buffer(r, 16).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


# ------------------------------------------------------------------ the cell itself
DOOR_IDS = ("w166216402", "w313091699", "w313091723", "w1218795217", "w1489982635")
SLAB_IDS = ("w166218498", "w166218499")     # blk 202 / 203: wider paths, every stair


def _flag_pole(m, x, y):
    """Steel pole with the small national flag on top (white / green / red)."""
    zg = float(ground(x, y))
    m.tube("metal", [(x, y, zg), (x, y, zg + 8.5)], 0.05, 6)
    for (c, z0) in (("#e9e7e2", 8.30), ("#3c6b45", 8.00), ("#b3403a", 7.70)):
        m.quad("fabric", (x + 0.06, y, zg + z0), (x + 1.45, y, zg + z0 - 0.06),
               (x + 1.45, y, zg + z0 - 0.36), (x + 0.06, y, zg + z0 - 0.30), color=c)


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the blocks carry the view
    ctx = _ctx(cell)
    box = D.cells[cell]["bounds"]
    doorstep_paths(m, ctx, DOOR_IDS, box)
    # blk 202 / 203: 6-floor slabs, one worn path per stair entrance, a little wider
    for bid in SLAB_IDS:
        b = D.by_id.get(bid)
        if not b:
            continue
        for d in _doors(b, box):
            ln = to_pavement(ctx, d)
            if ln:
                worn(m, ctx, ln, width=1.6)
    # the garage colonies open onto bare dirt: a gravel apron in front of the doors
    pad(m, ctx, -643.0, -445.3, 4.0)
    pad(m, ctx, -674.3, -449.7, 4.0)
    # sand under the mapped playground point at the north edge
    pad(m, ctx, -770.1, -405.2, 5.0, mat="sand", color="#d8c9a8")
    # the school flag pole on the yard in front of the main entrance
    if _clear(ctx, (-606.0, -540.0), 0.6):
        _flag_pole(m, -606.0, -540.0)


def _clear(ctx, p, rad=1.0):
    """A spot on open dirt ground: out of the lane, out of the buildings, on a free surface."""
    pt = Point(p)
    return (not ctx["lane"].intersects(pt.buffer(rad))) \
        and (not ctx["hs"].buffer(.5).intersects(pt)) and ctx["free"].contains(pt)


def place(cell):
    # bike racks by the school entrance (mapped door at -607.4, -531.6)
    z1 = float(ground(-609.5, -532.0)) + 0.06
    z2 = float(ground(-612.0, -538.0)) + 0.06
    yield "furniture/bike_rack", -609.5, -532.0, z1, 90, 1.0
    yield "furniture/bike_rack", -612.0, -538.0, z2, 90, 1.0
    # a row of shrubs along the school's north boundary, softening the bare dirt
    for i, (x, y) in enumerate(((-660.0, -455.0), (-650.0, -455.0), (-640.0, -456.0))):
        yield "trees/shrub", x, y, float(ground(x, y)) + 0.06, 40 * i, 1.0