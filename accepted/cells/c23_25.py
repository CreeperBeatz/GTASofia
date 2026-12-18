"""Cell c23_25: the old town of Клокотница between the Central Railway and Bus
stations.  Three Bulgarian flags hang from poles in front of the government
office on Клокотница; worn paving and gravel thread the house courts behind the
north pavement of Клокотница, with a few shrubs in the gaps; a bench and a bin
by the metro entrance on бул. Ген. Д. Николаев."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.145        # worn ribbon just above the 0.13 pavement
DIRT_Z = 0.10         # gravel across the unmapped courts

# The three mapped flagpoles in front of w166924807 (centre 2853, 3454).
# The banner flies away from the building, towards the street.
FLAGPOLES = [(2846.2, 3436.4), (2846.9, 3433.3), (2847.5, 3431.0)]
FLAG_H = 8.5          # pole height, m
BANNER_L = 1.7        # horizontal reach of the hanging banner
STRIPE = 0.36         # height of one tricolour stripe
TRICOLOR = ("#e8e6df", "#2a7f62", "#b53233")     # white, green, red

# worn paths: polyline, width, material, tint, dz
PATHS = [
    # along the north pavement of Клокотница
    ([(2846, 3424), (2858, 3421), (2870, 3423), (2880, 3426)], 2.0, "paving_slab", "#c8c4ba", PAVE_Z),
    # gravel where the pavement gives way to the house courts
    ([(2880, 3426), (2892, 3430), (2902, 3433)], 2.0, "gravel", "#c3b9a3", DIRT_Z),
    # through the courts between the 1930s houses
    ([(2892, 3430), (2893, 3443), (2891, 3450), (2890, 3455)], 1.6, "gravel", "#c6bca6", DIRT_Z),
]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
PAVE_DARK = ("#b2aea4", "#a8a49a")
PAVE_LIGHT = ("#d6d2c8",)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _flagpole(m, x, y, z, ex, ey, r):
    """Pole with the Bulgarian tricolour as a hanging banner; both faces drawn."""
    m.tube("metal", [(x, y, z), (x, y, z + FLAG_H)], 0.06, 6, "#9aa0a4")
    m.revolve("metal", [(0.10, 0), (0.10, 0.18), (0.02, 0.30)], (x, y, z + FLAG_H), sides=6, color="#8f959a")
    L = math.hypot(ex, ey) or 1.0
    Ex, Ey = ex / L, ey / L
    Nx, Ny = -Ey, Ex                                  # banner normal (horizontal)
    zt = z + FLAG_H - 0.12
    sway = r.uniform(-0.05, 0.05)
    for k, c in enumerate(TRICOLOR):
        za, zb = zt - STRIPE * k, zt - STRIPE * (k + 1)
        for s in (1, -1):                             # front and back of the cloth
            ox, oy = Nx * 0.02 * s, Ny * 0.02 * s
            p0 = (x + ox, y + oy, za)
            p1 = (x + Ex * BANNER_L + ox + sway, y + Ey * BANNER_L + oy, za - 0.06)
            p2 = (x + Ex * BANNER_L + ox + sway, y + Ey * BANNER_L + oy, zb - 0.06)
            p3 = (x + ox, y + oy, zb)
            if s > 0:
                m.quad("fabric", p0, p1, p2, p3, color=c)
            else:
                m.quad("fabric", p3, p2, p1, p0, color=c)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "klokotnica")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint, dz in PATHS:
        cols = DIRT_DARK + DIRT_LIGHT if mat == "gravel" else PAVE_DARK + PAVE_LIGHT
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, cols)
    if lod == 0:
        for (x, y) in FLAGPOLES:
            # banner points away from the government office (2853, 3454)
            _flagpole(m, x, y, ground(x, y), x - 2853.0, y - 3454.0, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        # metro entrance on бул. Ген. Д. Николаев
        ("furniture/bench", 2808.5, 3573.5, 0.13, 90),
        # bin at the head of the Клокотница pavement, by the flags
        ("furniture/bin_steel", 2847.0, 3425.5, 0.13, 0),
        # shrubs in the court gaps between the old houses
        ("trees/shrub", 2893.5, 3444.5, 0.0, 0),
        ("trees/shrub_b", 2890.5, 3454.5, 0.0, 0),
        ("trees/shrub", 2848.5, 3428.5, 0.0, 0),
        ("trees/shrub_b", 2899.0, 3430.5, 0.0, 0),
        ("trees/shrub", 2909.0, 3432.5, 0.0, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-8, 8), 0.9 + 0.2 * r.random()
