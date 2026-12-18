"""Cell c35_-24 (Simeonovo East, villa lanes under Vitosha): concrete driveways
from the residential road to the two big villas and from the service track end
to the low one, a worn gravel branch between the two neighbours that almost
touch, a small paved court in the corner pocket of m2534013680, and bollards
keeping the driveway mouths clear."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # concrete drive / court, same as a pavement
UNPAVE_Z = 0.10      # worn branch: above the grass, below the pavement

# concrete driveways: polyline, width, material, tint
DRIVES = [
    ([(5305.0, -6312.3), (5306.6, -6310.0), (5308.0, -6307.8)], 3.4, "concrete", "#a9a59d"),   # w417969752, from the residential road
    ([(5268.7, -6265.8), (5276.0, -6266.4), (5284.0, -6267.6), (5292.5, -6268.7)], 3.5, "concrete", "#a9a59d"),   # service end -> w417969755
]

# worn gravel branch through the gap between w417969755 and w417969753
WORN = [([(5292.5, -6268.7), (5296.5, -6268.9), (5298.5, -6267.6), (5300.3, -6266.0),
         (5301.8, -6264.6), (5302.8, -6263.4)], 1.2, "gravel", "#c3b9a3")]

# paved court in the corner pocket of m2534013680, between the house wing and
# the residential road (computed clear of the wall and the lane)
COURT = [(5325.5, -6319.58), (5328.55, -6315.0), (5333.5, -6315.0), (5331.4, -6318.03),
         (5329.34, -6316.6), (5328.64, -6316.76), (5326.3, -6320.18), (5326.46, -6320.73),
         (5327.55, -6321.5), (5325.5, -6321.5)]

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
    r = rng(cell, "villas")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in DRIVES:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, mat, tint in WORN:
        _ribbon(m, pts, w, mat, tint, UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        m.drape("paving_slab", shapely.Polygon(COURT), PAVE_Z, 8, "#c6c2b8")
        for _ in range(2):                            # patched pours in the court
            cx = r.uniform(5326.5, 5332.5)
            cy = r.uniform(-6320.5, -6316.0)
            s = r.uniform(0.3, 0.7)
            m.drape("paving_slab", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    PAVE_Z + 0.02, 2, r.choice(("#b0aca2", "#d2cec4")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bollard", 5305.3, -6306.6, 55, 0.0),     # w417969752 drive mouth, left
        ("furniture/bollard", 5310.3, -6309.7, 55, 0.0),     # w417969752 drive mouth, right
        ("furniture/bollard", 5270.4, -6263.7, 0, 0.0),      # service-end drive mouth, north
        ("furniture/bollard", 5270.6, -6268.6, 0, 0.0),      # service-end drive mouth, south
        ("furniture/bin_steel", 5329.0, -6316.0, -15, 0.13),  # corner court of m2534013680
        ("furniture/bin_steel", 5290.0, -6266.0, 40, 0.0),    # by the low villa's drive
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()