"""Cell c35_04 (Iztok out, north of бл.28 / school block): worn paved ribbons in
the diagonal court passage between the stepped slab and the school wing, the path
north of the wing, the little path to the kindergarten playground, plus the
playground set itself (mapped as a point, so the shared furniture module does not
see it) and a couple of benches and bins."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
OVER_Z = 0.15        # where a mapped path_paved already lies: 2 cm above it, no flicker

# ribbons: polyline, width, material, base tint, dz
PATHS = [
    # diagonal court passage between w885905525 and the school wing
    ([(5272, -694), (5278, -698), (5283, -702), (5288, -706)], 1.8, "paving_slab", "#c6c2b8", PAVE_Z),
    # path north of the wing, between it and w207957746
    ([(5312, -698), (5311, -686), (5310, -674), (5309, -665)], 1.6, "paving_slab", "#c4c0b6", PAVE_Z),
    # short spur to the kindergarten playground (crosses a mapped path near its end)
    ([(5265, -640), (5268, -648), (5269, -652)], 1.4, "paving_slab", "#c9c5bb", OVER_Z),
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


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
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, PATCH_DARK + PATCH_LIGHT)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    PLAY = ("furniture/swing", "furniture/slide", "furniture/spring_rider", "furniture/seesaw")
    for n, x, y, rot, k in (
        # kindergarten playground at the mapped point (5265,-637)
        ("furniture/swing", 5264.0, -637.8, 90, 1.0),
        ("furniture/slide", 5266.8, -635.6, -153, 1.0),      # chute lands inside the set
        ("furniture/spring_rider", 5265.0, -634.2, 20, 0.9),
        # benches and bins
        ("furniture/bench_iron", 5261.5, -644.8, 45, 1.0),   # by the playground path head
        ("furniture/bin_steel", 5268.5, -640.5, 0, 1.0),
        ("furniture/bin_steel", 5276.0, -699.5, 30, 1.0),    # court passage, slab side
        ("furniture/bin_steel", 5284.5, -703.0, 210, 1.0),   # court passage, school side
        ("furniture/bench_iron", 5281.0, -697.0, -53, 1.0),  # beside the passage, facing it
    ):
        z = ground(x, y) + (0.06 if n in PLAY else 0.0)
        yield n, x, y, z, rot + r.uniform(-6, 6), k * (0.95 + 0.1 * r.random())