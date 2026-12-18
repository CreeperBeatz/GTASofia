"""Cell c14_12 (Lagera East, x 1000..1200, y 800..1000): the Крива река blocks 16/18,
the Захари Круша and Феликс Каниц rows, the two kindergartens, the little park with the
Стойко Стойков memorial and the two billboards on Гешов blvd.

What is added (the shared modules leave these empty):
  - worn dirt paths from every doorstep of the mapped entrances (бл.16, бл.18, Гешов 2Е)
  - worn paths from the two kindergarten doors to the pavement
  - the two billboards mapped as points at (1022, 910) and (1036, 818): steel post pairs
    with a framed panel, generic ad face from the sign atlas (no invented brands)
  - two benches in the little park (the mapped Стойко Стойков memorial point falls
    inside a house footprint, so no memorial structure can stand there)
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from signs import sign_uv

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


# ------------------------------------------------------------------ billboards
def _billboard(m, x, y, face_deg, r):
    """Steel post-pair billboard; the ad face looks along face_deg; generic atlas sign."""
    zg = float(ground(x, y))
    a = math.radians(face_deg)
    nx, ny = math.cos(a), math.sin(a)           # outward face normal
    ux, uy = -ny, nx                            # panel width direction
    W, H, Z0, Z1 = 6.0, 2.6, 3.4, 6.0           # panel size, bottom/top above ground
    for s in (-1, 1):                            # two posts, fully behind the frame box
        px, py = x + ux * s * (W / 2 - .8) - nx * .16, y + uy * s * (W / 2 - .8) - ny * .16
        m.tube("metal_dark", [(px, py, zg), (px, py, zg + Z1 - .3)], .09, 6)
    m.box("metal_dark", (x - nx * .12, y - ny * .12, zg + (Z0 + Z1) / 2), (W + .16, .16, H + .16),
          rot=math.degrees(math.atan2(uy, ux)), color="#43474b")
    fx, fy = x + nx * .02, y + ny * .02          # the ad face, 2 cm clear of the frame
    q = lambda u, v: (fx + ux * u, fy + uy * u, zg + v)
    m.quad("sign", q(-W / 2 + .08, Z0 + .08), q(W / 2 - .08, Z0 + .08),
           q(W / 2 - .08, Z1 - .08), q(-W / 2 + .08, Z1 - .08),
           uv=sign_uv(""))
    # the back: plain dark panel, clear of the posts
    bx, by = x - nx * .34, y - ny * .34
    q2 = lambda u, v: (bx + ux * u, by + uy * u, zg + v)
    m.quad("flat", q2(W / 2 - .05, Z0 + .05), q2(-W / 2 + .05, Z0 + .05),
           q2(-W / 2 + .05, Z1 - .05), q2(W / 2 - .05, Z1 - .05), color="#3d4145")


# ------------------------------------------------------------------ the cell itself
DOOR_IDS = ("w166218207", "w1295744993", "w303029903")   # бл.16 (5 doors), бл.18 (3), Гешов 2Е (1)
KINDERGARTENS = ("w166218039", "w166218040")             # no mapped doors: use the street-side edge


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the blocks carry the view
    ctx = _ctx(cell)
    box = D.cells[cell]["bounds"]
    doorstep_paths(m, ctx, DOOR_IDS, box)
    # kindergartens: a path from the middle of the street-facing wall to the pavement
    for bid in KINDERGARTENS:
        b = D.by_id.get(bid)
        if not b:
            continue
        e = b.main_edge()
        R = b["ring"]; i = e["i"]
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        mid = (p + q) / 2
        n = np.asarray(e["normal"], float)
        ln = to_pavement(ctx, tuple(mid + n * 1.2), limit=70)
        if ln:
            worn(m, ctx, ln, width=1.6)
    # the two billboards on Гешов blvd: faces to the road (west and south)
    _billboard(m, 1022.0, 910.0, 180, rng("c14_12", "bb1"))     # facing -x (toward Гешов)
    _billboard(m, 1036.0, 818.0, 270, rng("c14_12", "bb2"))     # facing -y (toward Св.Георги Софийски)


def place(cell):
    # benches in the little park slot between the Феликс Каниц rows, by the big tree
    # (the mapped Стойко Стойков memorial point falls inside a house footprint,
    # so no memorial structure can stand there)
    for (x, y, rot) in ((1090.0, 962.5, 170), (1093.5, 963.0, 185)):
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + 0.06, rot, 1.0