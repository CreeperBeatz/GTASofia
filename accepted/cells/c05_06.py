"""Cell c05_06 (Krasno Selo, x -800..-600, y -400..-200): courtyard life between the
blk 1/2/200 panel slabs and the Ivan Yonchev row, the churchyard by Tsaritsa Eleonora,
the little playground south of blk 200 and the statue pad by Bratya Bakston.

What is added (the shared modules leave these empty):
  - worn dirt paths from every doorstep to the nearest pavement (clipped off lanes,
    buildings and paved ground, draped on the terrain)
  - sand under the playground equipment (the point is mapped, the area is not)
  - a gravel pad under the mapped statue
  - two clothes lines in the blk 1 / blk 2 courtyard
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


def disc(x, y, r, n=14):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def pad(m, ctx, x, y, r, mat="gravel", dz=0.10, color=None):
    piece = shapely.Point(x, y).buffer(r, 16).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def clothes_line(m, a, b, z=2.15):
    """Two steel poles and one wire between them (a yard, not a traffic lane)."""
    for p in (a, b):
        zg = float(ground(p[0], p[1]))
        m.tube("metal_dark", [(p[0], p[1], zg), (p[0], p[1], zg + 2.3)], 0.035, 6)
    za, zb = float(ground(*a)), float(ground(*b))
    m.tube("metal", [(a[0], a[1], za + z), (b[0], b[1], zb + z)], 0.008, 4)


def _clear(ctx, p, rad=1.0):
    """A spot on open dirt ground: out of the lane, out of the buildings, on a free surface."""
    pt = Point(p)
    return (not ctx["lane"].intersects(pt.buffer(rad))) \
        and (not ctx["hs"].buffer(.5).intersects(pt)) and ctx["free"].contains(pt)


# ------------------------------------------------------------------ the cell itself
DOOR_IDS = ("w166217866", "w166217004", "w166217522", "w313091723", "w1392292004",
            "w117688327", "w117688324", "w313319073", "w313319105", "w313319112",
            "w313319121", "w313319090", "w313319106", "w313319078", "m249",
            "w445794128", "w445794144")


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the blocks carry the view
    ctx = _ctx(cell)
    box = D.cells[cell]["bounds"]
    # worn paths from the doorsteps of the visible blocks and the Eleonora street houses
    doorstep_paths(m, ctx, DOOR_IDS, box)
    # blk 200 is a 112 m slab: only its three main-door paths, not every stair
    b = D.by_id.get("w166218491")
    if b:
        doors = _doors(b, box)
        for d in doors[::2]:
            ln = to_pavement(ctx, d)
            if ln:
                worn(m, ctx, ln, width=1.6)
    # the mapped statue gets a gravel pad and a path to it
    pad(m, ctx, -787.7, -367.4, 3.2)
    ln = to_pavement(ctx, (-787.7, -367.4), 60)
    if ln:
        worn(m, ctx, ln, width=1.2)
    # sand under the playground equipment mapped as a point at (-779, -393.7)
    pad(m, ctx, -779.0, -393.7, 5.5, mat="sand", dz=0.10, color="#d8c9a8")
    # two clothes lines in the courtyard between blk 1 and blk 2
    for a, bpt in (((-628.5, -344.0), (-628.5, -332.0)), ((-625.0, -343.0), (-625.0, -331.0))):
        if _clear(ctx, a) and _clear(ctx, bpt) and _clear(ctx, ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2), 6):
            clothes_line(m, a, bpt)


def place(cell):
    # playground equipment for the mapped point (the furniture module only fills areas)
    z = float(ground(-779.0, -393.7)) + 0.10
    yield "furniture/slide", -777.2, -392.3, z, 205, 1.0
    yield "furniture/swing", -781.3, -395.6, z, 25, 1.0
    yield "furniture/climbing_frame", -778.4, -396.8, z, 115, 1.0
    yield "furniture/spring_rider", -775.9, -394.6, z, 300, 1.0
    # a bench or two by the sand, facing the equipment
    zb = float(ground(-774.5, -391.5)) + 0.06
    yield "furniture/bench", -774.5, -391.5, zb, 215, 1.0