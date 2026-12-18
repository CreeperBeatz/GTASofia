"""Cell c08_24 (zh. k. Ilinden, blocks 117 / 120 / 131A / 131B, the polyclinic
arm of the cardiology hospital in the SW corner): worn paved ribbons from every
staircase door to the pavements, a dirt desire line across the two park wedges,
concrete aprons at the garage row and the polyclinic, the campus footpath that
comes through the fence opening to the DKC 6 entrance, a couple of clothes
lines and the little things (benches, bins, bike racks, bollards) that make the
courts feel lived-in.  Nothing tall near a carriageway, nothing in a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng, surfaces

PAVE_Z = 0.15        # path surface above terrain (pavement is 0.13, yard 0.08)
DIRT_Z = 0.09        # worn dirt on grass (grass is 0.06)
APRON_Z = 0.11       # concrete apron on the yard

# worn paved ribbons: polyline, width, material, tint
PATHS = [
    # blk.117 north face: the three staircase doors, stubs onto the yard / pavement
    ([(-12, 3285), (-11, 3292)], 1.6, "paving_slab", "#c7c3b9"),
    ([(-30, 3289), (-28, 3296)], 1.6, "paving_slab", "#c7c3b9"),
    ([(-48, 3293), (-46, 3300)], 1.6, "paving_slab", "#c7c3b9"),
    # blk.120 NW face along Georgi Petrov, through all four staircase doors
    ([(-38, 3334), (-28, 3350), (-18, 3366), (-9, 3381), (-2, 3392)], 2.0, "paving_slab", "#c9c5bb"),
    # blk.131A: two staircase doors, short stubs (the road pavement is right behind)
    ([(-115.6, 3309.3), (-114.3, 3310.0)], 1.2, "paving_slab", "#c6c2b8"),
    ([(-124.8, 3325.6), (-123.5, 3326.3)], 1.2, "paving_slab", "#c6c2b8"),
    # blk.131B: the two staircase doors open straight onto the access road;
    # short paved entrance aprons from the wall only
    ([(-110.56, 3363.11), (-107.92, 3364.52)], 1.2, "paving_slab", "#c7c3b9"),
    ([(-119.65, 3379.06), (-116.85, 3380.60)], 1.2, "paving_slab", "#c7c3b9"),
    # polyclinic arm: footpath from the Krushevo square pavement to the DKC 6 doors
    ([(-70, 3244), (-70, 3237)], 2.4, "paving_slab", "#cbc7bd"),
    # the old polyclinic (w296940089): apron to Viktor Pavlov
    ([(-128, 3244), (-120, 3247), (-112, 3249)], 2.0, "paving_slab", "#c6c2b8"),
    # around the west pitch: a gravel edge path
    ([(-161, 3386), (-163, 3392), (-166, 3398)], 1.5, "gravel", "#c3b9a3"),
]

# dirt desire lines across the park wedges
DIRT = [
    # park wedge between Georgi Petrov and Ruzha (big trees, benches under them)
    ([(-62, 3372), (-56, 3366), (-53, 3358), (-50, 3352)], 1.6),
    # across the west wedge, from the 131A path north
    ([(-96, 3301), (-102, 3315), (-108, 3330)], 1.4),
]

# concrete aprons: x0, y0, x1, y1 (garage row, polyclinic arms)
APRONS = [
    (-163.5, 3289.0, -156.5, 3299.5),   # w539309005 east side
    (-165.5, 3319.0, -158.0, 3336.0),   # w539309006 east side
]

CLOTHESLINES = [
    ((-60.0, 3306.0), (-57.0, 3304.0)),   # court between 131A and blk.120
    ((-57.0, 3345.0), (-52.0, 3343.0)),   # blk.120 court
]

# flower beds by the campus path head: (x, y, radius)
BEDS = [(-75.5, 3244.5, 1.4)]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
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
    for _ in range(max(2, int(line.length / 16))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w in DIRT:
        _ribbon(m, pts, w, "gravel", "#c3b9a3", DIRT_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x0, y0, x1, y1 in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains, patched pours
                cx = r.uniform(x0 + 0.5, x1 - 0.5)
                cy = r.uniform(y0 + 0.5, y1 - 0.5)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for (cx, cy, rad) in BEDS:                    # flower beds: soil + a kerb ring
            ring = LineString([(cx + rad * math.cos(a), cy + rad * math.sin(a))
                               for a in [i * math.pi / 8 for i in range(17)]]).buffer(0.12)
            m.drape("concrete", ring, APRON_Z + 0.06, 2, "#b5b1a7")
            m.drape("soil", shapely.Point(cx, cy).buffer(rad - 0.15), APRON_Z + 0.03, 2, "#6d5138")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    pav = [g for g in (sf.get("pavement"), sf.get("path_paved")) if g is not None]
    from shapely.geometry import Point
    pg = shapely.union_all(pav) if pav else None

    def z(x, y):
        dz = 0.13 if (pg is not None and shapely.covers(pg, Point(x, y))) else 0.06
        return ground(x, y) + dz
    for n, x, y, rot in (
        ("furniture/bench_iron", -58.0, 3372.0, 130),      # park wedge, under the trees
        ("furniture/bench", -50.0, 3352.0, 150),           # park wedge, south end
        ("furniture/bench", -161.0, 3387.0, 250),          # west pitch, sideline
        ("furniture/bench_iron", -78.0, 3243.0, 20),       # polyclinic door, facing the path
        ("furniture/bin_steel", -30.0, 3292.0, 0),         # blk.117 staircases
        ("furniture/bin_steel", -25.0, 3352.0, 30),        # blk.120 staircases
        ("furniture/bin_steel", -64.0, 3243.0, 0),         # polyclinic
        ("furniture/bin_steel", -96.5, 3302.0, 60),        # 131A path corner
        ("furniture/container_green", -99.0, 3305.5, 115), # waste point, 131A court
        ("furniture/container", -26.0, 3297.0, 55),        # waste point, blk.120 court
        ("furniture/bike_rack", -71.0, 3241.0, 90),        # polyclinic
        ("furniture/bike_rack", -20.0, 3288.0, 0),         # blk.117
        ("furniture/bollard", -71.8, 3245.0, 0),           # campus path head
        ("furniture/bollard", -68.2, 3244.2, 0),
        ("furniture/postbox", -67.0, 3244.5, 180),         # by the campus gate
    ):
        yield n, x, y, z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()