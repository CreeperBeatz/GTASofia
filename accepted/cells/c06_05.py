"""Cell c06_05 (Krasno Selo, x -600..-400, y -600..-400): the tower cluster (blk 196/197,
Княгиня Клементина 34А, Пчела 15), the Завалска китка houses, the Ген. Стефан Тошев market
and the bench circle in the meadow.

What is added (the shared modules leave these empty):
  - worn dirt paths from every mapped doorstep to the nearest pavement
  - a row of market stalls along the south facade of the retail block
  - gravel pads: under the bench circle in the meadow, in front of the ТП and the КТП
  - two vans parked by the market stalls, a picnic table in the grass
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

# the market's long south facade: mapped ring edge (-521.1, -581.5) -> (-492.0, -613.1)
_MKT_A = (-521.1, -581.5)
_MKT_B = (-492.0, -613.1)
_MKT_D = None         # unit vector along the facade, south-west normal, filled lazily


def _mkt_frame():
    global _MKT_D
    if _MKT_D is None:
        L = math.dist(_MKT_A, _MKT_B)
        d = ((_MKT_B[0] - _MKT_A[0]) / L, (_MKT_B[1] - _MKT_A[1]) / L)
        _MKT_D = (d, (d[1], -d[0]))                # normal points south-west
    return _MKT_D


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
DOOR_IDS = ("w166214835", "w166215926", "w166218434", "w166218435", "w313091721",
            "w1218795219", "w1219372576", "w1572176181", "w1572176184")

# canvas colours for the stall canopies: dusty red, faded grey, blue-grey, sand
_STALL_COLS = ("#9a5548", "#c9c2b4", "#5b6d78", "#b0a487")


def _stall(m, x, y, rot, col):
    """One market stall: two front posts, a canopy and a low counter, ~3 x 2 m."""
    r = math.radians(rot)
    cr, sr = math.cos(r), math.sin(r)
    d, n = (cr, sr), (-sr, cr)                   # along facade, out from it
    zg = float(ground(x, y))
    for s in (-1.35, 1.35):                      # posts at the outer front corners
        px, py = x + d[0] * s + n[0] * 0.9, y + d[1] * s + n[1] * 0.9
        m.tube("metal_dark", [(px, py, zg), (px, py, zg + 2.35)], 0.04, 6)
    m.box("fabric", (x + n[0] * 0.15, y + n[1] * 0.15, zg + 2.42), (3.2, 2.3, 0.10), rot, color=col)
    m.box("fabric", (x + n[0] * 0.95, y + n[1] * 0.95, zg + 0.45), (2.9, 0.55, 0.90), rot, color="#8b8378")


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the blocks carry the view
    ctx = _ctx(cell)
    box = D.cells[cell]["bounds"]
    doorstep_paths(m, ctx, DOOR_IDS, box)
    # market stalls along the south facade of the retail block
    d, n = _mkt_frame()
    rot = math.degrees(math.atan2(d[1], d[0]))
    for i, t in enumerate((6.0, 10.0, 14.0, 18.0, 22.0)):
        x = _MKT_A[0] + d[0] * t + n[0] * 2.2
        y = _MKT_A[1] + d[1] * t + n[1] * 2.2
        if ctx["lane"].intersects(Point(x, y).buffer(1.4)) or ctx["hs"].intersects(Point(x, y)):
            continue
        _stall(m, x, y, rot, _STALL_COLS[i % len(_STALL_COLS)])
    # gravel pads: the bench circle in the meadow, the ТП and the КТП
    pad(m, ctx, -418.7, -557.4, 4.5)
    pad(m, ctx, -445.2, -424.0, 3.5)
    pad(m, ctx, -557.5, -525.9, 2.5)


def place(cell):
    # NOTE: no vans here — the shared vehicles module renders broken geometry
    # (missing roofs, floating fender arcs), so parking props would add junk.
    # a picnic table in the grass meadow north of the tower cluster
    yield "furniture/picnic_table", -424.0, -527.0, float(ground(-424.0, -527.0)) + 0.06, 20, 1.0