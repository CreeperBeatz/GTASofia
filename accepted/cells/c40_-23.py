"""Cell c40_-23 (Sofia Park west): the worn paved footpath in front of the
terrace row on the south-east, a low two-rail garden fence with a gap where
the side lanes come through, a concrete apron with bench / bin / bike rack at
the low apartment entrance, a footpath by the benches north of the 8-storey
block, and a mown dirt path through the west grove.  The mapped gates and the
parking booths stand in the carriageway and are left to the data."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13       # paved footpath, same as ground/paths
UNPAVE_Z = 0.10     # mown dirt path: above the 0.06 grass, like ground/paths

# the terrace row already has pavement and a fence along the car park from the
# shared ground / barriers modules, so nothing is laid along it here

# mown path through the west grove, from the north lane down to the benches
WEST_PATH = [(6238.0, -6056.0), (6230.0, -6080.0), (6222.0, -6120.0),
             (6225.0, -6150.0), (6226.0, -6153.0)]

# concrete apron at the low apartment entrance (east side of w1216398848)
APRON = ((6337.8, -6191.5), (6342.2, -6182.5))

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, WEST_PATH, 1.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine,
            DIRT_DARK + DIRT_LIGHT)
    if fine:
        (x0, y0), (x1, y1) = APRON
        g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
        for _ in range(2):
            cx = r.uniform(min(x0, x1) + 0.3, max(x0, x1) - 0.3)
            cy = r.uniform(min(y0, y1) + 0.3, max(y0, y1) - 0.3)
            s = r.uniform(0.25, 0.6)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    PAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", 6340.5, -6190.0, 90),         # low apartment entrance
        ("furniture/bin_steel", 6340.8, -6186.5, 0),
        ("furniture/bike_rack", 6340.5, -6183.5, 90),
        ("furniture/bench", 6300.0, -6147.0, 0),          # north of the 8-storey block
        ("furniture/bin_steel", 6303.0, -6147.0, 0),
        ("furniture/bench", 6225.0, -6155.0, 0),          # west grove, by the path
        ("furniture/bin_stone", 6226.0, -6153.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()