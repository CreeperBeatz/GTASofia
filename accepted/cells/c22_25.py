"""Cell c22_25 (west of bul. Княгиня Мария Луиза): the hospital / government
cluster off ул. Княз Борис I, the Ramada hotel, the tram stop "Централна
автогара" and the metro entrance on ул. Струга.  Worn paving ribbons thread the
service courts between the 1970s blocks, a concrete apron in front of the old
garage and a gravel patch around the parking entrance; on the pavements a
bench, bins and a bike rack by the tram stop and the metro."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.145        # worn ribbon just above the 0.13 pavement / 0.06 yard
DIRT_Z = 0.10         # gravel on the yard
APRON_Z = 0.13        # concrete apron, same as a pavement

# courtyard ribbons: polyline, width, material, base tint, dz
PATHS = [
    # from the Княз Борис I pavement west through the court between the blocks
    ([(2716, 3444), (2707, 3447), (2698, 3451), (2689, 3457), (2681, 3466), (2675, 3476), (2671, 3486)],
     1.8, "paving_slab", "#c6c2b8", PAVE_Z),
    # branch down to the garage apron
    ([(2675, 3476), (2669, 3469), (2663, 3462)], 1.5, "paving_slab", "#c9c5bb", PAVE_Z),
    # along the north side of the parking, between bays and the low block
    ([(2630, 3586), (2646, 3584), (2662, 3581), (2676, 3578)], 1.6, "paving_slab", "#c4c0b6", PAVE_Z),
]

# concrete apron in front of the old garage (w389790014) and gravel at the
# parking entrance (2725, 3410)
APRONS = [
    ((2655.0, 3455.0), (2680.0, 3463.0), "concrete", "#a9a59d"),
    ((2710.0, 3412.0), (2723.0, 3421.0), "gravel", "#bdb39d"),
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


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
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for (x0, y0), (x1, y1), mat, tint in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape(mat, g, APRON_Z, 8, tint)
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        # tram stop "Централна автогара": bench and bin on the north pavement
        ("furniture/bench_iron", 2751.5, 3560.5, 0.13, 262),
        ("furniture/bin_steel", 2757.5, 3588.5, 0.13, 0),      # by the metro entrance
        # Княз Борис I crossing: bench and bike rack on the pavement
        ("furniture/bench", 2718.0, 3446.0, 0.00, 175),
        ("furniture/bike_rack", 2716.0, 3444.0, 0.13, 90),
        # hospital court, on the ribbon
        ("furniture/bin_steel", 2698.5, 3459.5, 0.00, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
