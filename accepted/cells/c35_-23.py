"""Cell c35_-23 (Simeonovo East, workshop yard by the ring-road service road):
a paved courtyard in the L-notch of the workshop building, in front of the
stage on its west wall, a gravel branch from the north edge of the cell down
to it, and a bench and bin for whoever works there."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAD_Z = 0.12         # courtyard above the 0.035 industrial gravel
PATH_Z = 0.10        # gravel branch

# gravel branch from the cell's north edge down to the courtyard
GPATH = ([(5356.0, -5999.0), (5358.5, -6002.5), (5361.0, -6005.5), (5362.0, -6007.8)], 1.6)

# paved courtyard in the L-notch: wall at x 5358.6 to the west, the low arm at
# y -6015.4 to the south, open to the north and east
PAD = [(5359.0, -6015.2), (5364.8, -6015.2), (5364.8, -6008.2), (5359.0, -6008.2)]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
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
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, GPATH[0], GPATH[1], "gravel", "#c3b9a3", PATH_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        m.drape("paving_slab", shapely.Polygon(PAD), PAD_Z, 8, "#c6c2b8")
        for _ in range(3):                            # patched pours in the courtyard
            cx = r.uniform(5359.6, 5364.2)
            cy = r.uniform(-6014.6, -6008.8)
            s = r.uniform(0.3, 0.8)
            m.drape("paving_slab", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    PAD_Z + 0.02, 2, r.choice(("#b0aca2", "#d2cec4")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bench", 5362.5, -6010.0, 183, PAD_Z),   # facing the stage on the wall
        ("furniture/bin_steel", 5360.0, -6014.5, 0, PAD_Z), # courtyard corner
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()