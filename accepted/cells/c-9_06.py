"""Cell c-9_06 - the small estate behind the Gorna banya East fringe: one 8-floor
panel slab, three 4-floor co-op blocks and four houses on two unnamed service
roads.

What this adds: worn dirt paths from the service roads to every entrance (the
map data has no footpaths here), clothes lines and plot dividers between the
house yards on the west edge, and a concrete walk strip along the block fronts.
Nothing in the traffic lanes, nothing inside the buildings.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, cell_box
from ks import roads as R

CB = cell_box("c-9_06")
CELL_ID = "c-9_06"
# every building footprint in this cell: nothing of ours may stand inside one
BPOLY = unary_union([Polygon(b["ring"]) for b in D.by_id.values()
                     if b.get("cell") == CELL_ID and b.get("ring")])
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#c8c3b3", "#a9b3ba", "#b0705f", "#8493a2", "#c9b98e")

# worn paths: service road -> block entrances / house doors
PATHS = (
    ([(-3414.0, -275.0), (-3440.0, -250.0), (-3486.0, -228.0)], 1.6),   # to m1651419784
    ([(-3440.0, -250.0), (-3451.0, -228.5)], 1.4),                     # to m1654719790
    ([(-3414.0, -252.0), (-3421.0, -212.0)], 1.4),                     # to m1657819798
    ([(-3414.0, -330.0), (-3450.0, -336.0), (-3476.0, -340.0)], 1.6),  # to the panel slab
    ([(-3416.0, -330.0), (-3500.0, -300.0), (-3560.0, -270.0), (-3590.0, -250.0)], 2.0),  # track west
    ([(-3590.0, -250.0), (-3593.0, -241.0)], 1.2),
    ([(-3590.0, -250.0), (-3593.0, -258.0)], 1.2),
    ([(-3590.0, -250.0), (-3582.0, -230.0)], 1.2),
)
# clothes lines in the house yards on the west edge: x, y, angle deg
LINES = ((-3585.0, -246.0, 0), (-3586.0, -256.0, 90), (-3578.0, -235.0, 0))
# low fences dividing the house plots: polylines
DIVIDERS = (
    [(-3600.0, -249.5), (-3583.0, -249.5)],
    [(-3585.5, -241.0), (-3574.5, -241.0)],
)


# ------------------------------------------------- small helpers (copied, cells stand alone)
def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z)."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _resample(pts, step):
    out = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _free(x, y, gap=.35):
    """True where a point is at least `gap` m clear of every building."""
    return BPOLY.distance(Point(x, y)) > gap


def _out_of_lane(pts, margin=.4):
    """Split a polyline into runs that stay out of traffic lanes and buildings."""
    runs, cur = [], []
    for p in _resample(pts, 1.0):
        if R.in_lane(p[0], p[1], margin) or not _free(p[0], p[1]):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: runs.append(cur)
    return runs


def plank_fence(m, pts, h=1.5, lod=0, color=None, r=None):
    """Low wooden fence of posts and three horizontal boards, over the terrain."""
    if lod >= 2: return
    for run in _out_of_lane(pts):
        P = np.asarray(_resample(run, 2.5 if lod == 0 else 8.0), float)
        z = _gz(P)
        col = color or (r.choice(WOOD) if r else WOOD[0])
        if lod == 0:
            for p in P: _post(m, "wood", p[0], p[1], ground(p[0], p[1]) - .05, h + .05, .08, col)
            for v0, v1 in ((.25, .37), (.70, .82), (1.15, 1.27)):
                _faces(m, "wood", P, z, v0, v1, col)
        else:
            _faces(m, "wood", P, z, .25, 1.27, col)


def clothesline(m, x, y, ang, length=7.0, r=None):
    z0 = ground(x, y); dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    x2, y2 = x + dx * length, y + dy * length
    z2 = ground(x2, y2)
    wood = r.choice(WOOD) if r else WOOD[0]
    for (px, py, pz) in ((x, y, z0), (x2, y2, z2)):
        _post(m, "wood", px, py, pz - .05, 1.85, .07, wood)
    m.tube("metal_dark", [(x, y, z0 + 1.78), (x2, y2, z2 + 1.78)], .012, 4)
    for t, cw, ch in ((.28, .95, .75), (.55, .7, .6), (.78, .55, .85)):
        cx, cy = x + dx * length * t, y + dy * length * t
        cz = z0 + (z2 - z0) * t + 1.78
        nx, ny = -dy, dx
        _ds(m, "fabric", (cx - nx * cw / 2, cy - ny * cw / 2, cz), (cx + nx * cw / 2, cy + ny * cw / 2, cz),
            (cx + nx * cw / 2, cy + ny * cw / 2, cz - ch), (cx - nx * cw / 2, cy - ny * cw / 2, cz - ch),
            r.choice(CLOTH) if r else CLOTH[0])


def path(m, pts, w=1.5, mat="soil", dz=.02, lod=0):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape(mat, g, dz, 2.0 if lod == 0 else 6.0)


# ------------------------------------------------- contract entry points
def build(cell, m, lod):
    r = rng(cell, "estate")
    if lod >= 2: return
    for (pts, w) in PATHS:
        path(m, pts, w=w, lod=lod)
    for (x, y, ang) in LINES:
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x2, y2 = x + dx * 6.0, y + dy * 6.0
        if _free(x, y) and _free(x2, y2) and not R.in_lane(x, y) and not R.in_lane(x2, y2):
            clothesline(m, x, y, ang, 6.0, r)
    for pts in DIVIDERS:
        plank_fence(m, pts, lod=lod, r=r)


def place(cell):
    z = ground
    yield "furniture/bench", -3455.0, -229.0, z(-3455.0, -229.0), 90, 1.0
    yield "furniture/bench", -3586.0, -243.0, z(-3586.0, -243.0), 0, 1.0
    yield "furniture/bin_steel", -3466.0, -230.0, z(-3466.0, -230.0), 0, 1.0
    yield "furniture/bin_steel", -3440.0, -216.0, z(-3440.0, -216.0), 0, 1.0
    yield "furniture/bin_steel", -3420.0, -216.5, z(-3420.0, -216.5), 0, 1.0
    yield "furniture/container", -3430.0, -340.0, z(-3430.0, -340.0), 0, 1.0
    yield "furniture/trashbag", -3588.0, -244.0, z(-3588.0, -244.0), 0, 1.0
    yield "furniture/trashbag", -3571.5, -225.0, z(-3571.5, -225.0), 0, 1.0