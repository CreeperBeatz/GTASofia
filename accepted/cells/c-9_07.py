"""Cell c-9_07 - the quiet north fringe of Gorna banya East: two 4-floor co-op
blocks, three houses and a shed around the end of the service road and the head
of residential street 649-та. There are no footpaths in the map data here.

What this adds: worn dirt tracks from the roads to every door (the main one
runs from the service-road end east to the isolated co-op block - a real
desire line), clothes lines in the three house yards, a plot divider between
the shed and its neighbour, gravel aprons at the shed and the block entrance,
and a little furniture. Nothing in the traffic lanes, nothing inside buildings.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, cell_box
from ks import roads as R

CB = cell_box("c-9_07")
CELL_ID = "c-9_07"
# every building footprint in this cell: nothing of ours may stand inside one
BPOLY = unary_union([Polygon(b["ring"]) for b in D.by_id.values()
                     if b.get("cell") == CELL_ID and b.get("ring")])
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#c8c3b3", "#a9b3ba", "#b0705f", "#8493a2", "#c9b98e")

# worn dirt tracks: polyline, width. They start a few metres off the road ends.
TRACKS = (
    # service-road end -> east past the shed/house cluster -> co-op block m1654319901
    ([(-3592.6, -42.5), (-3570.0, -29.0), (-3545.0, -45.0), (-3510.0, -75.0), (-3487.0, -98.0)], 3.0),
    # service road -> house w381374134 (hugging its south wall) + shed m1644319973
    ([(-3590.8, -29.0), (-3580.0, -27.5), (-3570.0, -27.2), (-3562.5, -26.8)], 2.2),
    # residential street 649-та head -> house w175053449
    ([(-3477.0, -27.5), (-3483.0, -25.0), (-3486.0, -24.0)], 1.6),
    # service-road end -> house w381374145 right beside it
    ([(-3595.0, -48.5), (-3594.0, -51.5)], 1.6),
    # co-op block m1659319942 west door (its road is in the next cell)
    ([(-3428.0, -49.0), (-3412.0, -49.5)], 1.6),
)
# clothes lines in the house yards: x, y, angle deg, length
LINES = ((-3584.5, -52.0, 0, 6.0),    # w381374145 yard, east of the house
         (-3477.5, -20.5, 0, 3.5),    # w175053449 yard, between house and street
         (-3562.5, -18.5, 90, 6.0),   # w381374134 yard, east of the house
         (-3490.0, -96.0, 0, 6.0))    # co-op block courtyard side
# low fences dividing plots: polylines
DIVIDERS = (
    [(-3563.0, -17.0), (-3563.0, -28.0)],    # between w381374134 and the shed
    [(-3586.0, -58.0), (-3577.0, -62.0)],    # south edge of the w381374145 yard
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


def track(m, pts, w=2.5, lod=0):
    """Worn dirt track: unpaved drape at dz .03 (paths .02, ground drapes 0)."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape("soil", g, .03, 2.0 if lod == 0 else 6.0)


def apron(m, bid, grow=2.5, mat="gravel"):
    g = Polygon(D.by_id[bid].ring).buffer(grow, join_style=2).difference(Polygon(D.by_id[bid].ring)).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape(mat, g, .02, 3.0)


# ------------------------------------------------- contract entry points
def build(cell, m, lod):
    r = rng(cell, "fringe")
    if lod >= 2: return
    for (pts, w) in TRACKS:
        track(m, pts, w=w, lod=lod)
    for (x, y, ang, length) in LINES:
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x2, y2 = x + dx * length, y + dy * length
        if _free(x, y) and _free(x2, y2) and not R.in_lane(x, y) and not R.in_lane(x2, y2):
            clothesline(m, x, y, ang, length, r)
    for pts in DIVIDERS:
        plank_fence(m, pts, lod=lod, r=r)
    apron(m, "m1644319973", grow=2.0)                 # the shed
    apron(m, "w381374145", grow=2.0)                  # house yard apron
    # gravel pad where the track meets the co-op block entrance
    pad = Polygon([(-3492.0, -95.0), (-3484.0, -93.5), (-3482.5, -99.5), (-3490.5, -101.0)]).intersection(CB).difference(BPOLY)
    if not pad.is_empty:
        m.drape("gravel", pad, .02, 3.0, color="#a79d89")


def place(cell):
    z = ground
    yield "furniture/bench", -3487.0, -94.5, z(-3487.0, -94.5), 180, 1.0
    yield "furniture/bin_steel", -3484.0, -96.0, z(-3484.0, -96.0), 0, 1.0
    yield "furniture/bin_steel", -3483.0, -99.0, z(-3483.0, -99.0), 90, 1.0
    yield "furniture/bin_steel", -3486.0, -14.0, z(-3486.0, -14.0), 0, 1.0
    yield "furniture/container", -3589.0, -41.0, z(-3589.0, -41.0), 12, 1.0
    yield "furniture/trashbag", -3592.0, -49.5, z(-3592.0, -49.5), 0, 1.0
    yield "furniture/trashbag", -3560.0, -27.5, z(-3560.0, -27.5), 45, 1.0
