"""Cell c-2_42 (Obelya South / Обеля-юг): the garage co-op lane of "28-ма" street
with its worn gravel track and concrete aprons between the houses and the garages,
the paved front strip and flower beds of the small school (w363233948) with its
dirt paths to the shed and across the pitch, and the concrete drive of the
semidetached houses of Ефрем Чучков 26А with a clothes line in the yard.
Nothing tall goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

PAVE_Z = 0.12        # school front strip: on the 0.06 yard, below the 0.13 pavement
CONC_Z = 0.13        # concrete aprons, like a pavement
DRIVE_Z = 0.15       # concrete drive: 2 cm above the pavement where it crosses
GRAVE_Z = 0.09       # worn gravel on grass / yard / pitch (grass is 0.06)
SOIL_Z = 0.10        # flower bed soil on the yard

# worn gravel track between the house row and the garage row of 28-ма:
# polyline, width, dz.  Three legs, dog-legging around garage w26670678.
TRACK = [
    ([(-2170.2, 6826.0), (-2170.2, 6853.5)], 2.2),
    ([(-2170.2, 6852.0), (-2166.0, 6851.5), (-2163.6, 6853.0), (-2163.6, 6859.5)], 2.2),
    ([(-2163.6, 6859.5), (-2166.0, 6861.0), (-2170.2, 6861.5), (-2170.2, 6876.0)], 2.2),
]
# school: paved strip 1.8 m off the south-west wall (w363233948, main edge)
STRIP = [(-2016.04, 6885.15), (-2009.64, 6909.95)]
# school: worn dirt path round the south-east corner of shed w363233947
SCHOOL_S = [(-2015.8, 6885.5), (-2021.0, 6878.0), (-2023.2, 6873.8), (-2023.2, 6870.0),
            (-2026.0, 6865.0), (-2033.0, 6864.0), (-2040.0, 6866.0)]
# school: worn dirt path north across the pitch towards Асенов мост
SCHOOL_N = [(-2012.5, 6912.0), (-2012.0, 6925.0), (-2015.0, 6950.0)]
# Ефрем Чучков 26А: concrete drive from the road, round the carport, to the door
DRIVE = [(-2021.8, 6964.9), (-2017.5, 6966.2), (-2015.8, 6970.0), (-2016.4, 6975.0),
         (-2019.8, 6979.2), (-2024.0, 6980.0)]
# concrete aprons in front of the garage / warehouse doors: (x0, y0, x1, y1)
APRONS = [
    (-2169.0, 6829.2, -2162.2, 6832.6),   # w26671433, east side
    (-2169.0, 6855.0, -2163.0, 6858.4),   # w26670678, east side
    (-2152.6, 6856.5, -2145.9, 6871.0),   # w26671232, west side
    (-2135.5, 6841.6, -2129.0, 6844.4),   # w26671416, south side
    (-2126.6, 6806.5, -2121.5, 6822.0),   # w26670889, east side
]
# flower beds flanking the school strip: centre x, centre y, half-length along the
# strip (u), half-width across it (n), angle of the strip
BEDS = [(-2016.86, 6882.78, 1.8, 0.8), (-2013.9, 6881.2, 1.2, 0.7)]
CLOTHESLINE = ((-2028.5, 6977.5), (-2024.5, 6976.2))

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#a89c86", "#b0a48e")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
# street lamps of 28-ма (the map has none) and of Асенов мост: x, y, rot
LAMPS = [
    (-2161.2, 6824.0, 0), (-2162.8, 6846.0, 0), (-2163.2, 6868.0, 0),
    (-2154.6, 6835.0, 180), (-2154.6, 6857.0, 180),
    (-2042.6, 6966.0, 105),
]
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "flowerbed": 0.06, "pitch": 0.06, "playground": 0.06}


def _surf_z(cell, x, y):
    """ground + the height of the surface class at x, y (props stand on it)."""
    for k, g in surfaces(cell).items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + _DZ.get(k, 0.0)
    return ground(x, y) + 0.06


def _ribbon(m, pts, w, mat, dz, step, r, patches, tint=None):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _bed(m, cx, cy, ul, uw, ang, r):
    """A soil flower bed: rotated rectangle, slightly irregular."""
    u = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    n = (-u[1], u[0])
    q = [(cx + ul * su * u[0] + uw * sn * n[0], cy + ul * su * u[1] + uw * sn * n[1])
         for su, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.drape("soil", shapely.Polygon(q), SOIL_Z, 2, "#6d5844")
    for _ in range(3):                                   # a few weeds / stones
        t = r.uniform(-0.7, 0.7)
        x = cx + t * ul * u[0] + r.uniform(-uw, uw) * n[0] * 0.5
        y = cy + t * ul * u[1] + r.uniform(-uw, uw) * n[1] * 0.5
        m.drape("soil", shapely.buffer(Point(x, y), r.uniform(0.15, 0.35)), SOIL_Z + 0.02, 1,
                r.choice(("#7a6a50", "#5f4c3a")))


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
        for off in (0.015, -0.015):                      # two faces 3 cm apart
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c-2_42")
    fine = lod == 0
    step = 2 if fine else 6
    for pts, w in TRACK:
        _ribbon(m, pts, w, "gravel", GRAVE_Z, step, r, fine, "#c3b9a3")
    _ribbon(m, SCHOOL_S, 1.6, "gravel", GRAVE_Z, step, r, fine, "#c0b6a0")
    _ribbon(m, SCHOOL_N, 1.4, "gravel", GRAVE_Z, step, r, fine, "#bfb59f")
    m.drape("paving", LineString(STRIP).buffer(1.1, cap_style=1, join_style=1), PAVE_Z, step, "#c8c4ba")
    if fine:
        for _ in range(4):                               # patched pours on the strip
            p = LineString(STRIP).interpolate(r.random())
            s = r.uniform(0.8, 1.6)
            m.drape("paving", shapely.buffer(Point(p.x, p.y), s, 8), PAVE_Z + 0.02, 2,
                    r.choice(("#b4b0a6", "#d4d0c6")))
    m.drape("concrete", LineString(DRIVE).buffer(1.3, cap_style=1, join_style=1), DRIVE_Z, step, "#a9a59d")
    if fine:
        for (x0, y0, x1, y1) in APRONS:
            m.drape("concrete", shapely.box(x0, y0, x1, y1), CONC_Z, 8, "#a9a59d")
            for _ in range(2):                           # oil stains
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.7)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        CONC_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        ang = math.degrees(math.atan2(24.8, 6.4))        # direction of the school wall
        for (cx, cy, ul, uw) in BEDS:
            _bed(m, cx, cy, ul, uw, ang, r)
        _clothesline(m, *CLOTHESLINE, r)


def place(cell):
    r = rng(cell, "c-2_42-place")
    strip = LineString(STRIP).buffer(1.1, cap_style=1, join_style=1)
    for n, x, y, rot in (
        # garage co-op: containers, trash, a bench under the trees
        ("furniture/container", -2166.8, 6840.0, 90),
        ("furniture/container_green", -2166.8, 6847.0, 90),
        ("furniture/trashbag", -2147.5, 6856.0, 20),
        ("furniture/trashbag", -2147.2, 6868.0, 140),
        ("furniture/trashbag", -2165.8, 6889.5, 60),
        ("furniture/bench", -2112.5, 6862.0, 95),
        ("furniture/bin_steel", -2114.0, 6863.5, 0),
        # school front: bench, bike rack, bin on the paved strip
        ("furniture/bench_iron", -2012.8, 6893.0, 115),
        ("furniture/bench_iron", -2011.5, 6902.0, 115),
        ("furniture/bike_rack", -2013.6, 6897.5, 25),
        ("furniture/bin_steel", -2014.9, 6888.2, 0),
        # shrubs in the flower beds and by the house drive
        ("trees/shrub", -2017.2, 6882.4, 0),
        ("trees/shrub_b", -2016.2, 6883.6, 0),
        ("trees/shrub", -2013.6, 6880.8, 0),
        ("trees/shrub", -2018.6, 6977.6, 0),
        ("trees/shrub_b", -2020.6, 6976.4, 0),
    ):
        z = _surf_z(cell, x, y)
        if strip.contains(Point(x, y)):                  # props standing on my own strip
            z += 0.06
        yield n, x, y, z, rot + r.uniform(-6, 6), 0.9 + 0.2 * r.random()
    for x, y, rot in LAMPS:
        yield "lights/lamp_steel", x, y, _surf_z(cell, x, y), rot, 1.0
