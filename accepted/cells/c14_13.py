"""Cell c14_13 (Lagera East, x 1000..1200, y 1000..1200): the Ами Буе blocks of 1995-2008,
the Тотлебен blvd row (1959-2005) and the old Богдановец village houses of 1950-1983.

What is added (the shared modules leave these empty):
  - worn dirt paths from the mapped doors of the Тотлебен row and Богдановец 2
  - a few shrubs in the front yards of the old village houses (between fence and house),
    deterministic per building, never in a lane or on the pavement
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces

PATH_W = 1.3          # m, worn path width
DZ = 0.09             # m above terrain
SOIL = "#c6bba7"      # light tint: vertex colour can only darken the soil texture


# ------------------------------------------------------------------ shared helpers
def _doors(b, box=None):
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
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 3:
        return
    m.drape(mat, piece, dz, 2.0, color)


def to_pavement(ctx, p, limit=90):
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


# ------------------------------------------------------------------ the cell itself
DOOR_IDS = ("w303029907", "w166215875", "w1050455089", "w1320780891", "w166215784", "w166214744")
OLD_HOUSES = ("w303029888", "w303029868", "w303029898", "w303029857", "w303029913",
              "w303029856", "w303029886", "w303029847", "w303029917")


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the blocks carry the view
    ctx = _ctx(cell)
    box = D.cells[cell]["bounds"]
    doorstep_paths(m, ctx, DOOR_IDS, box)


def place(cell):
    """Shrubs in the front yards of the old village houses: street edge, 2-3 m out,
    only where the ground is free (not lane, not building, not pavement)."""
    from ks import roads as RO
    box = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    pav = sf.get("pavement")
    houses = [h for h in (D.by_id.get(i) for i in OLD_HOUSES) if h]
    blocked = unary_union([shapely.geometry.Polygon(h["ring"]).buffer(.6) for h in houses])
    for h in houses:
        r = rng(h["id"], "yard")
        e = h.main_edge()
        R = h["ring"]; i = e["i"]
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        L = float(np.hypot(*(q - p))) or 1.0
        n = np.asarray(e["normal"], float)
        tdir = (q - p) / L
        for s in np.arange(-L / 2 + 2.0, L / 2 - 1.5, 3.5):
            if r.random() < .45:
                continue
            d = (p + q) / 2 + tdir * (s + r.uniform(-.6, .6)) + n * r.uniform(2.0, 3.2)
            x, y = float(d[0]), float(d[1])
            if not (box[0] + 1 < x < box[2] - 1 and box[1] + 1 < y < box[3] - 1):
                continue
            if RO.in_lane(x, y, .5) or blocked.buffer(.5).intersects(Point(x, y)):
                continue
            if pav is not None and not pav.is_empty and pav.distance(Point(x, y)) < 1.0:
                continue
            yield "trees/shrub", x, y, float(ground(x, y)) + 0.06, r.uniform(0, 360), r.uniform(.8, 1.25)