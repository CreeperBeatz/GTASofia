"""Cell c39_11 (Geo Milev North, the "Berlin Wall" park): the park gets a worn
dirt pair of desire lines where people cut across the grass, a small concrete
apron in front of the park pavilion, benches under the existing trees, a couple
of steel bins (playground edge, by the recycling bells, one on the pavement)
and a bike rack in the yard.  Nothing tall goes near a carriageway."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

GRASS_Z = 0.06        # grass / yard drape above terrain
PAVE_Z = 0.13         # pavement / concrete apron
DIRT_Z = 0.08         # desire line: above the grass, below the pavement

# worn dirt desire lines across the park (verified on grass, outside lanes)
DESIRES = [
    # pavilion -> south, stopping at the pitch edge
    ([(6104.0, 698.0), (6105.5, 692.0), (6108.0, 684.0)], 1.5),
    # playground corner -> pitch north-east corner
    ([(6090.0, 660.0), (6094.5, 665.5), (6098.0, 670.0)], 1.7),
]

DIRT = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# park pavilion apron: strip along its south edge (p, q), pushed out by `depth`
_PAV_P = (6102.6, 699.1)
_PAV_Q = (6110.7, 696.1)
_PAV_N = (-0.347, -0.938)          # south, away from the building
_PAV_DEPTH = 2.2

# garage apron for the utility shed m2601220789: strip along its SW edge,
# stopped at t=0.55 so it does not run into the panel block w166203950
_GAR_P = (6001.1, 789.8)
_GAR_Q = (6011.4, 785.5)
_GAR_N = (-0.389, -0.921)          # out into the yard, away from both buildings
_GAR_DEPTH = 2.6


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _dzc(sf, x, y):
    """surface class at a point + its height offset above terrain"""
    pt = Point(x, y)
    for k, dz in (("pavement", PAVE_Z), ("path_paved", PAVE_Z), ("cycleway", PAVE_Z),
                  ("path_unpaved", 0.02), ("grass", GRASS_Z), ("yard", GRASS_Z),
                  ("wood", GRASS_Z), ("playground", GRASS_Z), ("pitch", GRASS_Z),
                  ("flowerbed", GRASS_Z)):
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return dz
    return 0.0


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in DESIRES:
        _ribbon(m, pts, w, "soil", "#b3a78f", DIRT_Z, step, r, fine, DIRT + DIRT_LIGHT)
    if fine:
        for (p, q, (nx, ny), d) in ((_PAV_P, _PAV_Q, _PAV_N, _PAV_DEPTH),
                                    (_GAR_P, _GAR_Q, _GAR_N, _GAR_DEPTH)):
            m.quad("concrete",
                   (p[0], p[1], ground(*p) + PAVE_Z),
                   (q[0], q[1], ground(*q) + PAVE_Z),
                   (q[0] + nx * d, q[1] + ny * d, ground(q[0] + nx * d, q[1] + ny * d) + PAVE_Z),
                   (p[0] + nx * d, p[1] + ny * d, ground(p[0] + nx * d, p[1] + ny * d) + PAVE_Z),
                   "#a9a59d")
            for _ in range(2):                        # a stained, patched pour or two
                t = r.uniform(0.2, 0.8)
                cx = p[0] + (q[0] - p[0]) * t + nx * r.uniform(0.4, d - 0.4)
                cy = p[1] + (q[1] - p[1]) * t + ny * r.uniform(0.4, d - 0.4)
                s = r.uniform(0.3, 0.7)
                m.quad("concrete",
                       (cx - s, cy - s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                       (cx + s, cy - s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                       (cx + s, cy + s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                       (cx - s, cy + s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                       r.choice(("#8f8b83", "#b6b2aa")))


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    items = (
        # benches under the existing park trees, facing the paths
        ("furniture/bench_iron", 6117.5, 714.0, -35),
        ("furniture/bench", 6115.0, 728.0, -20),
        ("furniture/bench_iron", 6091.0, 736.5, 25),
        ("furniture/bench", 6126.0, 751.0, -50),
        ("furniture/bench_iron", 6097.5, 763.0, 30),
        ("furniture/bench", 6147.0, 730.5, -65),   # by the recycling bells
        ("furniture/bench_iron", 6104.5, 750.0, 5),
        # bins: playground edge, by the recycling bells, on the pavement
        ("furniture/bin_steel", 6090.0, 666.0, 20),
        ("furniture/bin_steel", 6146.3, 721.6, 100),
        ("furniture/bin_steel", 6104.0, 642.0, 90),
        # bikes in the yard near the Georgy Minev houses
        ("furniture/bike_rack", 6112.0, 668.0, 0),
    )
    for n, x, y, rot in items:
        z = ground(x, y) + _dzc(sf, x, y)
        yield n, x, y, z, rot + r.uniform(-7, 7), 0.95 + 0.1 * r.random()