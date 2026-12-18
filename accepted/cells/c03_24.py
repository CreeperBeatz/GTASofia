"""Cell c03_24 (Западен парк, south-west corner): worn paving-slab ribbons through the
courts of бл.85 / бл.86 / бл.87 and towards the restaurant and бл.92, a gravel walk
from бл.85 out into the park scrub to the west, and a concrete apron by the little
shed. Benches under the court trees, bins at the corners. Nothing tall near a
carriageway, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt / gravel: above the grass
APRON_Z = 0.13       # concrete apron

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # blk.86 east court -> between 86 and 85 -> east
    ([(-1058, 3320), (-1050, 3326), (-1040, 3328), (-1032, 3329)], 2.0, "paving_slab", "#c6c2b8"),
    # down the court east of blk.87, past the trees
    ([(-1050, 3326), (-1049, 3310), (-1047, 3292), (-1045, 3272), (-1044, 3262), (-1046, 3248), (-1049, 3238)], 1.8, "paving_slab", "#c9c5bb"),
    # across to the restaurant front door
    ([(-1044, 3262), (-1034, 3260), (-1024, 3266), (-1018, 3272)], 1.6, "paving_slab", "#c4c0b6"),
]

# gravel walk from the west end of blk.85 out into the park scrub
PARKWALK = [(-1085, 3325), (-1092, 3312), (-1098, 3298), (-1101, 3284), (-1100, 3270)]

# concrete apron on the open (north) side of the little shed m1890223213
APRONS = [((-1105.0, 3207.0), (-1091.0, 3211.0))]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, PARKWALK, 2.0, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -1046.0, 3328.0, 90),    # blk.86/85 court, by tree (-1047,3329)
        ("furniture/bin_steel", -1053.0, 3321.0, 0),      # path corner, blk.86 entrance side
        ("furniture/bench", -1043.0, 3291.0, 160),        # court tree (-1045,3295)
        ("furniture/bin_steel", -1040.0, 3287.0, 40),
        ("furniture/bench", -1045.0, 3241.0, 90),         # south end of the blk.87 court path
        ("furniture/bin_steel", -1048.0, 3243.0, 0),
        ("furniture/bench_iron", -1021.0, 3271.0, 135),   # restaurant front
        ("furniture/bin_steel", -1019.0, 3273.0, 0),
        ("furniture/bench", -1103.0, 3294.0, 0),          # park edge, by tree (-1106,3295)
        ("furniture/picnic_table", -1096.0, 3222.0, 30),  # green by the shed
        ("furniture/bike_rack", -1053.0, 3214.0, 90),     # blk.87 east entrance
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()