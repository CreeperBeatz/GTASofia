"""Cell c09_24 (zh. k. Ilinden blocks 123 / 124 / 125, tower 313 of Zh. k.
Sveta Troitsa, kindergarten DG 51 "Shturcheto" with its yard, the little
asphalt pitch "Zhaltoto"): worn ribbons from every staircase door to the
pavements, a yard path loop and playground in the kindergarten, benches and
bins at the tower and the Kam Market, cafe tables by the small office on
Tsar Simeon.  Geometry stays inside the cell; nothing in a traffic lane."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

PAVE_Z = 0.15        # path surface above terrain
DIRT_Z = 0.09        # worn dirt on grass
APRON_Z = 0.11

# worn paved ribbons: polyline, width, material, tint
PATHS = [
    # blk.125 SW face staircases
    ([(179, 3231), (187, 3243), (196, 3257), (199, 3262)], 2.0, "paving_slab", "#c7c3b9"),
    # blk.124 SW face (the slab is bent: two runs)
    ([(125, 3253), (135, 3269), (143, 3281)], 2.0, "paving_slab", "#c9c5bb"),
    ([(146, 3286), (155, 3301), (160, 3309)], 2.0, "paving_slab", "#c9c5bb"),
    # blk.123 SW face
    ([(75, 3287), (85, 3303), (93, 3319), (102, 3333)], 2.0, "paving_slab", "#c6c2b8"),
    # cross-court footpath between blk.123 and blk.124, through the trees
    ([(95, 3276), (104, 3266), (110, 3272), (116, 3276), (122, 3270)], 1.5, "paving_slab", "#c4c0b6"),
    # tower 313: stair stubs, connector to the Chavdaritsa pavement
    ([(174, 3376), (176, 3379), (178, 3382)], 2.0, "paving_slab", "#c7c3b9"),
    ([(197, 3361), (199, 3364)], 1.6, "paving_slab", "#c7c3b9"),
    ([(166, 3391), (170, 3385), (174, 3378)], 1.8, "paving_slab", "#c7c3b9"),
    # Kam Market: apron path along the south face
    ([(100, 3384), (108, 3378), (117, 3378)], 1.8, "paving_slab", "#cbc7bd"),
    # kindergarten: gate path from Chavdaritsa, then the yard loop by the L
    ([(29, 3295), (31, 3301), (33, 3306), (33, 3312), (32, 3318)], 2.0, "paving_slab", "#c9c5bb"),
    ([(32, 3318), (58, 3311), (66, 3318), (66, 3334), (78, 3342), (84, 3350), (90, 3358)], 1.8, "paving_slab", "#c6c2b8"),
    # the little pitch: gravel edge on the west side
    ([(66, 3252), (67, 3247), (68, 3242)], 1.5, "gravel", "#c3b9a3"),
]

# dirt wear across the grass court between 124 and 125
DIRT = [
    ([(160, 3310), (166, 3320)], 1.4),
]

# concrete aprons: x0, y0, x1, y1
APRONS = [
    (181.0, 3285.0, 192.0, 3297.0),    # the office with the cafe, west side
]

# playground: sand pads under the equipment (kindergarten yard, east of the L)
PLAY = [(85, 3345), (91, 3352), (84, 3357), (92, 3360)]

CLOTHESLINES = [
    ((155.0, 3308.0), (160.0, 3311.0)),    # blk.124 court corner
]

BEDS = [(30.5, 3308.5, 1.5), (36.0, 3313.0, 1.5)]   # kindergarten gate

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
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
            for _ in range(2):
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for (cx, cy) in PLAY:                         # sand pads under the playground
            m.drape("sand", Point(cx, cy).buffer(2.6), 0.09, 4, "#cfc09a")
        for (cx, cy, rad) in BEDS:
            ring = LineString([(cx + rad * math.cos(a), cy + rad * math.sin(a))
                               for a in [i * math.pi / 8 for i in range(17)]]).buffer(0.12)
            m.drape("concrete", ring, APRON_Z + 0.06, 2, "#b5b1a7")
            m.drape("soil", Point(cx, cy).buffer(rad - 0.15), APRON_Z + 0.03, 2, "#6d5138")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    pav = [g for g in (sf.get("pavement"), sf.get("path_paved")) if g is not None]
    pg = shapely.union_all(pav) if pav else None

    def z(x, y):
        dz = 0.13 if (pg is not None and shapely.covers(pg, Point(x, y))) else 0.06
        return ground(x, y) + dz
    for n, x, y, rot in (
        ("furniture/bench_iron", 60.0, 3247.5, 215),    # pitch / Chavdaritsa corner
        ("furniture/bench", 112.0, 3274.0, 235),             # cross-court path between 123/124
        ("furniture/bench", 172.0, 3381.0, 200),             # tower 313, by the pavement
        ("furniture/bench_iron", 70.0, 3330.0, 130),         # kindergarten yard
        ("furniture/bench", 84.0, 3372.0, 90),               # kindergarten yard, south
        ("furniture/bench_iron", 188.0, 3290.0, 270),        # cafe by the office
        ("furniture/picnic_table", 186.5, 3292.5, 20),       # cafe tables
        ("furniture/picnic_table", 189.5, 3288.0, 100),
        ("furniture/bin_steel", 128.0, 3258.0, 0),           # blk.124 staircases
        ("furniture/bin_steel", 90.0, 3308.0, 20),           # blk.123 staircases
        ("furniture/bin_steel", 176.0, 3380.0, 0),           # tower 313
        ("furniture/bin_steel", 108.0, 3380.0, 0),           # Kam Market
        ("furniture/bin_steel", 52.0, 3313.0, 0),            # kindergarten door
        ("furniture/bin_steel", 63.0, 3246.0, 45),           # pitch
        ("furniture/container_green", 94.0, 3322.0, 110),    # waste point, 123 court
        ("furniture/container", 158.0, 3319.0, 60),          # waste point, 124 court
        ("furniture/bike_rack", 110.0, 3382.0, 0),           # Kam Market
        ("furniture/bike_rack", 45.0, 3308.0, 90),           # kindergarten
        ("furniture/swing", 85.0, 3345.0, 115),              # kindergarten playground
        ("furniture/slide", 91.0, 3352.0, 205),
        ("furniture/climbing_frame", 84.0, 3357.0, 20),
        ("furniture/seesaw", 92.0, 3360.0, 65),
        ("furniture/bollard", 105.0, 3385.0, 0),             # Kam Market apron edge
        ("furniture/bollard", 122.5, 3387.0, 0),
    ):
        yield n, x, y, z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()