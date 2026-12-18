"""c10_23 — the south part of Krasno Selo between bul. Тодор Александров and ул. Любен Весов.

Courtyards of the 127/128/119 panel blocks: worn dirt desire lines between entrances,
three small playgrounds (the map has the points but no areas), community garden plots
by the old sheds, container groups and bike racks. Muted, lived-in, a little tired.
"""
import math
from shapely.geometry import LineString, Point, box as Box
from ks import rng, ground, roads as R
from ks.data import D, surfaces

WORN = "#e6e4e0"          # pale trodden earth (tint may only darken soil)
SAND = "#e4e7e6"          # pale playground sand


# ---------------------------------------------------------------- helpers (self-contained)
def _sf(cell):
    d = _sf.__dict__
    if d.get("cell") != cell:
        d["sf"], d["cell"] = surfaces(cell), cell
    return d["sf"]


def _z(cell, x, y):
    """Standing height: ground, +0.13 where the ground is paved."""
    z = float(ground(x, y))
    sf = _sf(cell)
    for c in ("pavement", "path_paved", "steps"):
        g = sf.get(c)
        if g is not None and g.contains(Point(x, y)):
            return z + 0.13
    return z


def worn(m, pts, w=1.7, step=1.0):
    """A worn dirt desire line, draped on the terrain."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, 0.02, step=step, color=WORN)


def pad(m, cx, cy, r, box, lod=0):
    """Sand playground pad with a low kerb ring, clipped to the cell."""
    g = Point(cx, cy).buffer(r, 16).intersection(box)
    if g.is_empty or g.area < 4: return
    m.drape("sand", g, 0.06, step=2.0 if not lod else 4.0, color=SAND)
    if not lod and g.geom_type == "Polygon":
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .15), (-.06, .15)],
                list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)


def plot(m, x0, y0, w, h, line=False):
    """A community-garden plot: soil bed, low board edging, optional clothes line."""
    g = Box(x0, y0, x0 + w, y0 + h)
    m.drape("soil", g, 0.03, step=1.0, color="#ddd9d1")
    ring = list(g.exterior.coords)
    m.sweep("wood", [(-.04, 0), (.04, 0), (.04, .35), (-.04, .35)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False, color="#8a7256")
    if line:
        ax, ay = x0 + .3, y0 + .3; bx, by = x0 + w - .3, y0 + h - .3
        za, zb = float(ground(ax, ay)), float(ground(bx, by))
        for px, py, pz in ((ax, ay, za), (bx, by, zb)):
            m.tube("metal", [(px, py, pz), (px, py, pz + 1.8)], .03, sides=5)
        m.tube("metal", [(ax, ay, za + 1.72), (bx, by, zb + 1.72)], .008, sides=3)


# ---------------------------------------------------------------- ground details
def build(cell, m, lod):
    box = Box(200, 3000, 400, 3200)
    r = rng(cell, "courtyards")
    st = 4.0 if lod else 1.0

    # worn desire lines between the slab entrances and the playgrounds
    for pts in (
        [(313, 3044), (322, 3055), (330, 3062)],          # 127Б -> playground 2
        [(306, 3090), (304, 3106), (298, 3124)],          # 127 north face -> garage / 128
        [(316, 3089), (338, 3094), (354, 3100)],          # 127 -> brick house
        [(271, 3176), (271, 3192)],                       # up to playground 3
        [(348, 3040), (355, 3047)],                       # 127Б -> playground 1
        [(302, 3050), (308, 3058)],                       # west -> playground 2
    ):
        worn(m, pts, step=st)

    # the three mapped playgrounds (points only, no areas in the data)
    pad(m, 359.6, 3052.0, 6.0, box, lod)
    pad(m, 309.5, 3060.5, 5.0, box, lod)
    pad(m, 271.0, 3194.5, 5.5, box, lod)
    if lod: return

    # community garden plots beside the old sheds (x368-398, y3129-3141)
    for i, x0 in enumerate((369.0, 373.6, 378.2, 382.8, 387.4)):
        plot(m, x0, 3130.0, 3.4, 4.6, line=(i in (1, 3)))
    # a couple of worn gaps between the plots
    worn(m, [(366, 3136), (390, 3136)], 1.2)


# ---------------------------------------------------------------- props
def place(cell):
    box = Box(200, 3000, 400, 3200)
    polys = [b.poly() for b in D.in_cell("buildings", cell)]
    r = rng(cell, "props")
    items = [
        # playground 1 (359.6, 3052)
        ("furniture/swing", 356.0, 3050.0, 100, 1),
        ("furniture/slide", 362.5, 3054.0, 215, 1),
        ("furniture/bench", 353.5, 3048.5, 315, 1),
        ("furniture/bin_steel", 357.5, 3055.5, 0, 1),
        # playground 2 (311, 3063)
        ("furniture/swing", 307.5, 3060.5, 80, 1),
        ("furniture/spring_rider", 313.0, 3063.5, 30, 1),
        ("furniture/bench", 305.5, 3063.5, 95, 1),
        ("furniture/bin_steel", 310.0, 3065.5, 0, 1),
        # playground 3 (271, 3199) - cell edge, everything pulled inside
        ("furniture/climbing_frame", 268.5, 3193.5, 0, 1),
        ("furniture/slide", 273.5, 3195.5, 180, 1),
        ("furniture/bench", 265.5, 3196.5, 10, 1),
        ("furniture/bin_steel", 275.0, 3192.5, 0, 1),
        # bike racks: modern block (west face) and block 128
        ("furniture/bike_rack", 321.5, 3110.0, 0, 1),
        ("furniture/bike_rack", 321.5, 3112.2, 0, 1),
        ("furniture/bike_rack", 299.5, 3124.0, 90, 1),
        # container groups by the garages and the sheds
        ("furniture/container", 364.5, 3143.5, 8, 1),
        ("furniture/container_green", 364.8, 3147.5, -4, 1),
        ("furniture/container", 304.5, 3121.5, 92, 1),
        # benches along block 127 north face and the brick house
        ("furniture/bench", 334.0, 3091.0, 185, 1),
        ("furniture/bin_steel", 337.0, 3091.5, 0, 1),
        ("furniture/bench_iron", 352.0, 3092.5, 195, 1),
        ("furniture/info_board", 292.0, 3042.0, 90, 1),
        ("furniture/postbox", 296.0, 3043.5, 270, 1),
        # a few courtyard trees and shrubs the map data has none of
        ("trees/lime", 255.0, 3060.0, 0, 1),
        ("trees/maple", 243.0, 3080.0, 0, 1),
        ("trees/shrub", 322.0, 3116.0, 0, 1),
        ("trees/shrub", 322.6, 3118.5, 0, 1),
        ("trees/shrub_b", 322.2, 3121.5, 0, 1),
    ]
    for name, x, y, rot, sc in items:
        p = Point(x, y)
        if not box.buffer(1.0).contains(p): continue
        if R.in_lane(x, y, .3): continue
        if any(q.contains(p) for q in polys): continue
        yield name, x, y, _z(cell, x, y), rot, sc