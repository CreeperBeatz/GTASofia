"""Cell c35_03 (Iztok out, west of бул. Драган Цанков): worn paved ribbons through
the court between the two 1980s slabs (бл.28 cluster), the frontage walk along the
shop row on Самоков street, a few benches and bins.  The rail cutting and the bus
stop belong to the shared modules; nothing tall goes near a carriageway."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths

# courtyard / frontage ribbons: polyline, width, material, base tint
PATHS = [
    # court between w876283086 and w876283089, west -> east
    ([(5327, -897), (5335, -893), (5345, -889), (5352, -886)], 2.0, "paving_slab", "#c6c2b8"),
    # frontage walk SE of the shop row on Самоков street
    ([(5357, -947), (5342, -954.5), (5332, -959.5), (5322, -964.5), (5312, -969.5)], 2.0, "paving_slab", "#c9c5bb"),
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
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 5338.0, -889.8, -90),    # north side of the court path, facing it
        ("furniture/bin_steel", 5346.5, -887.3, 30),      # east end of the court path
        ("furniture/bin_steel", 5330.0, -896.2, 210),     # west entrance of the court path
        ("furniture/bench_iron", 5256.0, -924.0, 180),    # by the Автогара Юг stop sign, facing the road
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()