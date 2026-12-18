"""c15_21 - the old centre of Krasno Selo (Vazrazhdane): church park by the Vladaya canal,
the big car park with its tree rows, the Pirotska house row and the Одрин panel blocks.

What the generic modules leave empty is filled here:
  - the church park: worn paved paths (main walk from the car park to the church, an east
    walk along the blocks, a north walk to the tram bridge), a small paved plaza in front
    of the church, flower beds, benches and bins, a hedge of shrubs along the car park;
  - the construction site north of the tram: a sheet-metal hoarding on the east and north sides;
  - the Pirotska row: clothes lines and small vegetable beds in the front yards;
  - shelters at the two Одрин tram stops (the tram module builds the platform, not the shelter).
Sizes in metres; everything stands on ground(x, y), nothing in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

CELL = "c15_21"

# ---- the park as mapped: [(1334,2731),(1268,2746),(1258,2701),(1298,2693),(1291,2658),(1318,2652)]
PARK = Polygon([(1334, 2731), (1268, 2746), (1258, 2701), (1298, 2693), (1291, 2658), (1318, 2652)])

# worn paved paths: (polyline, half width)
PATHS = [
    ([(1296, 2662), (1292, 2682), (1286, 2700), (1281, 2716), (1279, 2722)], 1.2),   # car park -> church
    ([(1296, 2662), (1310, 2668), (1320, 2690), (1327, 2712), (1330, 2726)], 1.0),   # east walk along the blocks
    ([(1279, 2722), (1272, 2736), (1268, 2744)], 1.0),                               # north walk to the tram bridge
]
PLAZA = (1279.0, 2721.0, 4.2)                       # x, y, radius of the church plaza
PATH_DZ = 0.10                                      # 4 cm over the grass (0.06), under the pavement (0.13)

# flower beds near the plaza and on the main walk: (centre x, centre y, len, wid, colour)
BEDS = [
    (1273.0, 2716.5, 3.2, 1.5, "#a8574a"),
    (1286.0, 2717.0, 3.2, 1.5, "#c9a227"),
    (1287.5, 2691.0, 2.4, 1.2, "#86ad86"),
    (1272.0, 2731.0, 2.6, 1.2, "#a8574a"),
]

# construction site [1272,2753,1318,2834]: hoarding on the east (with a gap where house w1186206712
# stands on the boundary) and on the north; open to the tram in the south and to the boulevard west,
# whose east alignment cuts through the site (verified against roads.in_lane).
HOARD = [
    ((1317.5, 2757.0), (1317.5, 2766.5)),
    ((1318.3, 2774.5), (1318.3, 2799.5)),
    ((1282.0, 2799.5), (1318.3, 2799.5)),
]
HOARD_COLS = ["#7d8fa0", "#8a9aa8", "#93a08c", "#a08f7d", "#7f949c"]

# front yards on Pirotska: clothes line (x0, x1, y) and vegetable bed (cx, cy, len, wid).
# Every point verified outside the house rings and out of the traffic lanes.
LINES = [
    (1304.0, 1312.0, 2750.2),
    (1320.0, 1326.0, 2765.0),
]
GARDENS = [
    (1316.0, 2760.5, 3.0, 1.2),
    (1325.5, 2762.0, 3.0, 1.2),
    (1300.5, 2763.0, 2.6, 1.2),
]

# shrub hedge between park and car park, 1.2 m inside the park: edge (p, q), inward normal
HEDGE = [
    ((1258.0, 2701.0), (1298.0, 2693.0), (0.196, 0.98)),
    ((1298.0, 2693.0), (1318.0, 2652.0), (-0.899, -0.438)),
]

# (tram shelters: the furniture module already yields one per tram_stop via its own
#  plat_spot() - the platform side is recomputed from the same rng, so adding one here
#  would put two shelters on top of each other.)


def _drape_path(m, pts, half, step):
    g = LineString(pts).buffer(half, cap_style=2, join_style=2)
    m.drape("paving", g, PATH_DZ, step)


def build(cell, m, lod):
    if cell != CELL:
        return
    step = 2.0 if lod == 0 else 6.0
    for pts, half in PATHS:
        _drape_path(m, pts, half, step)
    if lod == 0:
        m.drape("paving", Point(PLAZA[0], PLAZA[1]).buffer(PLAZA[2], 20), PATH_DZ, step)
        for cx, cy, ln, wd, col in BEDS:
            bed = Polygon([(cx - ln / 2, cy - wd / 2), (cx + ln / 2, cy - wd / 2), (cx + ln / 2, cy + wd / 2), (cx - ln / 2, cy + wd / 2)])
            m.drape("soil", bed, 0.12, step)
            inner = bed.buffer(-0.18)
            m.drape("flat", inner, 0.16, step, color=col)
        # clothes lines and vegetable beds in the Pirotska front yards
        for x0, x1, y in LINES:
            z = ground((x0 + x1) / 2, y)
            for x in (x0, x1):
                m.tube("wood", [(x, y, z), (x, y, z + 2.2)], 0.035, 5, "#6b4a33")
            for dz in (2.05, 1.85):
                m.tube("metal_dark", [(x0, y, z + dz), (x1, y, z + dz)], 0.008, 4, "#4a4d50")
        for cx, cy, ln, wd in GARDENS:
            bed = Polygon([(cx - ln / 2, cy - wd / 2), (cx + ln / 2, cy - wd / 2), (cx + ln / 2, cy + wd / 2), (cx - ln / 2, cy + wd / 2)])
            m.drape("soil", bed, 0.10, step)
        # sheet-metal hoarding around the construction site
        r = rng(CELL, "hoard")
        for (x0, y0), (x1, y1) in HOARD:
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            n = max(1, round(L / 2.5))
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                cx = x0 + (x1 - x0) * (t0 + t1) / 2
                cy = y0 + (y1 - y0) * (t0 + t1) / 2
                m.box("metal", (cx, cy, ground(cx, cy) + 0.9), (L / n - 0.06, 0.05, 1.8), ang,
                      color=HOARD_COLS[int(r.random() * len(HOARD_COLS))])
            for i in range(n + 1):
                px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                m.box("metal_dark", (px, py, ground(px, py) + 0.95), (0.09, 0.09, 1.9), 0)
    else:
        # lod 1: only the hoarding keeps its shape at a distance
        for (x0, y0), (x1, y1) in HOARD:
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            m.box("flat", ((x0 + x1) / 2, (y0 + y1) / 2, ground((x0 + x1) / 2, (y0 + y1) / 2) + 0.9),
                  (L, 0.05, 1.8), ang, color="#8495a4")


def place(cell):
    if cell != CELL:
        return
    g = ground
    # benches and bins in the park (on the grass beside the paths)
    for name, x, y, rot in [
        ("furniture/bench_iron", 1287.0, 2706.0, 180.0),
        ("furniture/bench_iron", 1289.8, 2684.0, 0.0),
        ("furniture/bench", 1274.5, 2723.5, 0.0),
        ("furniture/bench", 1284.0, 2724.5, 180.0),
        ("furniture/bench_iron", 1321.0, 2700.0, 0.0),
        ("furniture/bin_steel", 1285.5, 2712.0, 30.0),
        ("furniture/bin_stone", 1276.5, 2726.5, 200.0),
    ]:
        yield name, x, y, g(x, y), rot, 1.0
    # shrub hedge along the car park boundary
    for (x0, y0), (x1, y1), (nx, ny) in HEDGE:
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(2, round(L / 2.6))
        for i in range(n):
            t = (i + 0.5) / n
            x, y = x0 + (x1 - x0) * t + nx * 1.2, y0 + (y1 - y0) * t + ny * 1.2
            r = rng(round(x), round(y), "hedge")
            yield "trees/" + ("shrub" if r.random() < 0.6 else "shrub_b"), x, y, g(x, y), r.uniform(0, 360), r.uniform(0.85, 1.2)