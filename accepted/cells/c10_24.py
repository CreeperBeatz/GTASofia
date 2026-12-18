"""c10_24 — north of the tram line: the kiosk row along ул. Зографски манастир,
blocks 315/316/317 with their courtyards, 315В, the small pitch and the car park
south of block 126.

Worn paths through the 315/316/317 courtyards, a mapped-but-unmodelled playground
at the east edge, benches and bins along the kiosk frontage, bollards by the car park.
"""
import math
from shapely.geometry import LineString, Point, box as Box
from ks import rng, ground, roads as R
from ks.data import D, surfaces

WORN = "#e6e4e0"
SAND = "#e4e7e6"


# ---------------------------------------------------------------- helpers (self-contained)
def _sf(cell):
    d = _sf.__dict__
    if d.get("cell") != cell:
        d["sf"], d["cell"] = surfaces(cell), cell
    return d["sf"]


def _z(cell, x, y):
    z = float(ground(x, y))
    sf = _sf(cell)
    for c in ("pavement", "path_paved", "steps"):
        g = sf.get(c)
        if g is not None and g.contains(Point(x, y)):
            return z + 0.13
    return z


def worn(m, pts, w=1.6, step=1.0):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, 0.02, step=step, color=WORN)


def pad(m, cx, cy, r, box, lod=0):
    g = Point(cx, cy).buffer(r, 16).intersection(box)
    if g.is_empty or g.area < 4: return
    m.drape("sand", g, 0.06, step=2.0 if not lod else 4.0, color=SAND)
    if not lod and g.geom_type == "Polygon":
        m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .15), (-.06, .15)],
                list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)


# ---------------------------------------------------------------- ground details
def build(cell, m, lod):
    box = Box(200, 3200, 400, 3400)
    st = 4.0 if lod else 1.0

    # worn paths through the courtyards of 315А / 316 / 316А / 317 / 315В
    worn(m, [(270, 3320), (283, 3332), (296, 3343), (308, 3354)], step=st)
    worn(m, [(296, 3318), (312, 3324), (322, 3330)], step=st)
    worn(m, [(250, 3302), (262, 3313), (270, 3321)], step=st)
    worn(m, [(315, 3258), (326, 3252), (336, 3248)], step=st)   # toward the modern block / kiosk row
    worn(m, [(236, 3383), (240, 3378)], step=st)                # pitch entrance
    if lod: return

    # the mapped playground point at the east edge (395.5, 3340.4), pad clipped to the cell
    pad(m, 393.5, 3339.0, 5.5, box)
    # worn crossroads where the courtyard paths meet
    worn(m, [(290, 3337), (302, 3349)], 1.2)


# ---------------------------------------------------------------- props
def place(cell):
    box = Box(200, 3200, 400, 3400)
    polys = [b.poly() for b in D.in_cell("buildings", cell)]
    items = [
        # kiosk frontage: benches and bins facing the row (apron between kiosk and road)
        ("furniture/bench", 277.0, 3251.5, 35, 1),
        ("furniture/bin_steel", 280.5, 3250.0, 0, 1),
        ("furniture/bench", 288.5, 3245.5, 35, 1),
        ("furniture/bike_rack", 300.0, 3238.5, 125, 1),
        ("furniture/bin_steel", 311.5, 3231.5, 0, 1),
        ("furniture/info_board", 275.5, 3253.0, 215, 1),
        # courtyard of 315А / 316 / 317
        ("furniture/bench", 281.5, 3328.5, 215, 1),
        ("furniture/bin_steel", 284.0, 3329.5, 0, 1),
        ("furniture/bench_iron", 305.0, 3350.0, 300, 1),
        # the east-edge playground
        ("furniture/swing", 390.5, 3337.5, 100, 1),
        ("furniture/slide", 395.0, 3341.0, 225, 1),
        ("furniture/bench", 387.5, 3342.0, 340, 1),
        ("furniture/bin_steel", 391.0, 3343.5, 0, 1),
        # pitch: bench and bin by the east side
        ("furniture/bench", 236.5, 3385.5, 270, 1),
        ("furniture/bin_steel", 238.5, 3388.0, 0, 1),
        # car park south of 126: bollards along the north edge, service cabinet
        ("furniture/bollard", 222.0, 3248.3, 90, 1),
        ("furniture/bollard", 229.0, 3248.3, 90, 1),
        ("furniture/bollard", 236.0, 3248.3, 90, 1),
        ("furniture/cabinet", 246.0, 3225.0, 90, 1),
        # a little greenery in the courtyards
        ("trees/fruit", 262.0, 3352.0, 0, 1),
        ("trees/shrub_b", 288.0, 3325.0, 0, 1),
        ("trees/shrub", 316.0, 3256.5, 0, 1),
    ]
    for name, x, y, rot, sc in items:
        p = Point(x, y)
        if not box.buffer(1.0).contains(p): continue
        if R.in_lane(x, y, .3): continue
        if any(q.contains(p) for q in polys): continue
        yield name, x, y, _z(cell, x, y), rot, sc