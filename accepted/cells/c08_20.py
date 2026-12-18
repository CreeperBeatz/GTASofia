"""Cell c08_20 (ЖК Заден парк / Запад, blk.20 - blk.62 and tower 14А): worn paved
footpaths along the panel blocks, a concrete forecourt west of the city hospital,
small entrance pads and a handful of benches, bins and bike racks.  Nothing tall
goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement

# courtyard footpaths: polyline, width, material, base tint
PATHS = [
    # blk.20 east side, from the south cell edge up towards blk.20Б
    ([(-131, 2401), (-133.7, 2414.3), (-136.9, 2432.6), (-139.9, 2449.8), (-141, 2458)], 2.0, "paving_slab", "#c6c2b8"),
    # blk.20А north side, from the Рибен буквар pavement east along the entrances
    ([(-99, 2401.5), (-95.7, 2404.4), (-82.1, 2414.9), (-68.5, 2425.4), (-58, 2433)], 2.0, "paving_slab", "#c9c5bb"),
    # blk.20Б south side by the corner shops (Лазарин and co.)
    ([(-149, 2487), (-147.8, 2489), (-132.9, 2500.1), (-128, 2504)], 2.0, "paving_slab", "#c4c0b6"),
    # blk.61 north-west side between the block and the hospital sheds
    ([(-49, 2451), (-44.8, 2456), (-28.2, 2468.9), (-22, 2474)], 2.0, "paving_slab", "#c8c4ba"),
    # blk.62 east side, the long slab along бул. Вардар
    ([(-157.5, 2515), (-157.9, 2519), (-160.9, 2536.5), (-163.8, 2554), (-166.7, 2571.6), (-169.2, 2586.2), (-171, 2596)], 2.0, "paving_slab", "#c7c3b9"),
    # tower 14А: the entrance walk through the notch of the L
    ([(-123.4, 2559), (-105.7, 2573), (-84.3, 2589.9)], 2.2, "paving_slab", "#cbc7bd"),
]

# small concrete pads at single entrances (blk.21А north door)
PADS = [
    (-10.5, 2558.6, 2.2),
]

# hospital forecourt: a concrete square west of w312350780, clear of Св. Тома
YARD = (-113, 2464, -102, 2488)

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
    if fine:
        for x, y, rad in PADS:
            m.drape("concrete", Point(x, y).buffer(rad, resolution=10), PAVE_Z, 4, "#b3aea2")
            m.drape("concrete", Point(x + 0.5, y - 0.4).buffer(rad * 0.45, resolution=8),
                    PAVE_Z + 0.02, 2, "#9d998f")
        x0, y0, x1, y1 = YARD
        m.drape("concrete", shapely.box(x0, y0, x1, y1), PAVE_Z, 6, "#ada9a0")
        for _ in range(5):                        # expansion joints and patched pours
            cx = r.uniform(x0 + 0.8, x1 - 0.8)
            cy = r.uniform(y0 + 0.8, y1 - 0.8)
            s = r.uniform(0.5, 1.4)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -108.0, 2478.0, 90),      # hospital forecourt, facing the gate
        ("furniture/bench", -104.0, 2469.0, 120),
        ("furniture/bin_steel", -106.0, 2472.0, 0),
        ("furniture/bin_steel", -96.0, 2465.0, 30),   # by the hospital south-west corner
        ("furniture/bike_rack", -104.0, 2483.0, 90),
        ("furniture/bike_rack", -113.0, 2480.0, 90),
        ("furniture/bollard", -72.0, 2455.0, 0),      # row protecting the hospital apron
        ("furniture/bollard", -60.0, 2455.0, 0),
        ("furniture/bollard", -50.0, 2455.0, 0),
        ("furniture/bin_steel", -137.0, 2433.0, 0),   # blk.20 path corner
        ("furniture/bench", -132.0, 2404.0, 20),      # blk.20 path head
        ("furniture/bin_steel", -90.0, 2406.0, 0),    # blk.20А south corner
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()