"""Cell c-5_28 (Lyulin SE, bul. Джавахарлал Неру): worn paved ribbons through the
north courtyard - the gap between the two old houses and the L7s, the path that
walks round the south of blk. w1225168510 through the tree group to the north
green, and a desire line to the corner of Христо Фотев - plus two transformer
boxes on concrete pads (one in the SE bare lot, one in the court).  The strip
along the boulevard is all shops, so no clothes lines here."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # gap between the old houses (w1317567355 / w1225168511) and w258244776
    ([(-2627, 4112), (-2628, 4124), (-2629, 4136), (-2630, 4141)], 1.8, "paving_slab", "#c6c2b8"),
    # from the boulevard pavement past the west of the old houses, round the
    # south of w1225168510, through the trees to the north green
    ([(-2660, 4112), (-2662, 4126), (-2664, 4140), (-2663, 4152), (-2658, 4157),
      (-2650, 4158), (-2645, 4162), (-2643, 4170), (-2644, 4180), (-2648, 4190), (-2650, 4196)], 1.8, "paving_slab", "#c9c5bb"),
    # desire line from the tree group to the corner of Христо Фотев
    ([(-2644, 4176), (-2638, 4172), (-2630, 4171), (-2622, 4174)], 1.6, "paving_slab", "#c4c0b6"),
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")

# transformer boxes: x, y, rotation deg (concrete pad 3.2 x 2.6, box 2.2 x 1.6 x 2.0)
TRANSFORMERS = [
    (-2622.0, 4028.0, 20.0),    # SE bare lot, by the trees
    (-2656.0, 4155.0, -30.0),   # north court, beside ribbon B
]
TR_GREEN = "#5d6e60"


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _transformer(m, x, y, rot, r):
    """Concrete pad + a muted-green box with a lid and two vent louvres."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def pt(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    gz = ground(x, y)
    pad = shapely.Polygon([pt(-1.6, -1.3), pt(1.6, -1.3), pt(1.6, 1.3), pt(-1.6, 1.3)])
    m.drape("concrete", pad, PAVE_Z, 2, "#a9a59d")
    m.box("concrete", (*pt(0, 0), gz + 0.13 + 1.0), (2.2, 1.6, 2.0), rot, TR_GREEN)
    m.box("metal_dark", (*pt(0, 0), gz + 0.13 + 2.06), (2.3, 1.7, 0.12), rot, "#4a564c")
    for s in (-0.55, 0.55):
        m.box("metal_dark", (*pt(s, 0.82), gz + 0.13 + 1.0), (0.7, 0.06, 0.9), rot, "#3f4a42")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for x, y, rot in TRANSFORMERS:
            _transformer(m, x, y, rot, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, sc in (
        ("furniture/bench_iron", -2626.0, 4137.0, 250, 1.0),   # in the gap, by the old house tree
        ("furniture/bench_iron", -2650.0, 4193.0, 140, 1.0),   # north green, under the tree group
        ("furniture/bin_steel", -2663.0, 4116.0, 0, 1.0),      # court entrance by the parking
        ("furniture/bin_steel", -2645.0, 4166.0, 90, 1.0),     # by the w1225168510 corner
        ("trees/maple", -2645.0, 4156.0, 0, 0.8),              # court pocket, by the transformer
        ("trees/lime", -2633.0, 4176.0, 0, 0.8),               # between the L7 and the low block
        ("trees/lime", -2618.0, 4030.0, 0, 1.0),               # SE bare lot
        ("trees/fruit", -2626.0, 4122.0, 0, 0.9),              # gap between old house and L7
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), sc * (0.95 + 0.1 * r.random())