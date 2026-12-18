"""Cell c-10_07 - village edge of Gorna banya East: house yards along the two village
streets, the garage/shed court and the railway side.

What this adds on top of the map data: low plank fences across the front of the
street-facing house yards (with a gate gap), clothes lines in the yards, small
vegetable plots, gravel aprons in front of the garages and sheds, and the
drinking-water standpipe the OSM point marks. Nothing in the traffic lanes,
nothing inside the buildings.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, cell_box
from ks import roads as R

CB = cell_box("c-10_07")
CELL_ID = "c-10_07"
# every building footprint in this cell: nothing of ours may stand inside one
BPOLY = unary_union([Polygon(b["ring"]) for b in D.by_id.values()
                     if b.get("cell") == CELL_ID and b.get("ring")])
WOOD = ("#98826a", "#8b765e", "#a18d73")
METAL = "#7d8388"
CLOTH = ("#c8c3b3", "#a9b3ba", "#b0705f", "#8493a2", "#c9b98e")

STREET = LineString([(-3688.5, -105.5), (-3680.4, -63.4), (-3674.8, -6.9), (-3670.0, 41.8)])

# low plank fences across the gaps between the street-facing house yards
FENCES = (
    [(-3674.3, -41.8), (-3657.0, -41.8)],    # between w381374193 and w381374153
    [(-3674.7, -24.8), (-3660.5, -24.8)],    # between w381374153 and w381374182
    [(-3675.0, -9.6), (-3660.0, -9.6)],      # between w381374182 and w381374179
)
# vegetable plots in the open gaps: x, y, angle deg
PLOTS = ((-3651.0, -48.0, 0), (-3652.0, -29.0, 0), (-3770.0, -40.0, 0))
# clothes lines in the yards: x, y, angle deg, length
LINES = ((-3671.0, -40.6, 0, 6.5), (-3671.0, -23.4, 0, 6.5),
         (-3655.0, -30.0, 0, 6.5), (-3682.0, -101.0, 90, 4.5),
         (-3655.0, -36.0, 0, 6.5))
APRONS = ("w381374182", "w175053493", "w381374189", "m1624919994", "w175053374")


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


def apron(m, bid, mat="gravel", grow=3.0):
    g = Polygon(D.by_id[bid].ring).buffer(grow, join_style=2).difference(Polygon(D.by_id[bid].ring)).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape(mat, g, .02, 3.0)


def plot(m, x, y, ang, lod, r):
    """A small vegetable plot: tilled soil, three raised rows, two corner posts."""
    if lod >= 2: return
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = -dy, dx
    w, d = 8.0, 5.0
    ring = [(x - dx * w / 2 - nx * d / 2, y - dy * w / 2 - ny * d / 2),
            (x + dx * w / 2 - nx * d / 2, y + dy * w / 2 - ny * d / 2),
            (x + dx * w / 2 + nx * d / 2, y + dy * w / 2 + ny * d / 2),
            (x - dx * w / 2 + nx * d / 2, y - dy * w / 2 + ny * d / 2)]
    if not all(_free(px, py, .6) for (px, py) in ring): return
    g = Polygon(ring).intersection(CB).difference(BPOLY)
    if g.is_empty: return
    m.drape("soil", g, .03, 2.0)
    for k in (-1.5, 0, 1.5):
        a = (x + nx * k - dx * w / 2 * .8, y + ny * k - dy * w / 2 * .8)
        b = (x + nx * k + dx * w / 2 * .8, y + ny * k + dy * w / 2 * .8)
        za, zb = ground(*a), ground(*b)
        _ds(m, "wood", (a[0], a[1], za + .16), (b[0], b[1], zb + .16), (b[0], b[1], zb - .02), (a[0], a[1], za - .02), "#7c6a52")
    for (px, py) in (ring[0], ring[2]):
        _post(m, "wood", px, py, ground(px, py) - .05, 1.1, .07, r.choice(WOOD) if r else WOOD[0])


def standpipe(m, x, y):
    """The drinking-water point as a concrete standpipe with a trough."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .45), (.5, .4, .9), color="#b3aea2")
    m.tube("metal", [(x, y - .2, z + .8), (x, y - .5, z + .8), (x, y - .5, z + .6)], .03, 6)
    m.box("concrete", (x, y - .95, z + .18), (.9, .6, .36), color="#a8a49a", bottom=False)


# ------------------------------------------------- contract entry points
def build(cell, m, lod):
    r = rng(cell, "village")
    if lod >= 2: return
    for pts in FENCES:
        plank_fence(m, pts, lod=lod, r=r)
    for (x, y, ang, length) in LINES:
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x2, y2 = x + dx * length, y + dy * length
        if _free(x, y) and _free(x2, y2) and not R.in_lane(x, y) and not R.in_lane(x2, y2):
            clothesline(m, x, y, ang, length, r)
    for (x, y, ang) in PLOTS:
        plot(m, x, y, ang, lod, r)
    for bid in APRONS:
        apron(m, bid)
    path(m, [(-3686.3, -72.1), (-3689.6, -72.1)], w=1.6)      # worn track to the standpipe
    standpipe(m, -3689.6, -72.1)


def place(cell):
    z = ground
    yield "furniture/bench", -3677.0, -70.0, z(-3677.0, -70.0), 0, 1.0
    yield "furniture/bin_steel", -3755.0, -70.0, z(-3755.0, -70.0), 0, 1.0
    yield "furniture/bin_steel", -3752.0, -73.0, z(-3752.0, -73.0), 0, 1.0
    yield "furniture/bin_steel", -3681.5, -93.0, z(-3681.5, -93.0), 0, 1.0
    yield "furniture/container", -3742.0, -9.0, z(-3742.0, -9.0), 20, 1.0
    yield "furniture/trashbag", -3645.5, -5.5, z(-3645.5, -5.5), 0, 1.0
    yield "furniture/trashbag", -3757.0, -28.0, z(-3757.0, -28.0), 0, 1.0