"""Courtyard of the two old houses at the ring-road fringe (cell c48_-23).

The place: an industrial plot (the Frisomat lot, wire-fenced in the data) with two
pre-1975 village houses at its south-west corner, on the track side. The shared
ground modules give the plot plain old-asphalt/concrete slabs; what is missing is
everything a household leaves behind:
  - worn paths: the pushed-through gap in the south fence -> house 1's outside
    stair and door apron, and on around the east gable of house 1 to the door of
    little house 2;
  - a low wire garden on three sides against house 2's west wall (the house closes
    the fourth), two raised vegetable beds and a dirt cross-path inside it;
  - a clothes line with faded laundry in the sunny yard east of house 1, a bench
    under the old ash, a bin at the gate, two old cars parked in the yard;
  - broken concrete slabs lying in the paths, dry-grass weeds at the slab edges.
Heights from ground(); nothing in the fence line, nothing in a traffic lane.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import ground, rng

# ---- the plot and the two houses (from the map data, frozen)
GATE = (7824.5, -6174.9)                 # worn gap in the south fence, where the path starts
H1_APRON = (7823.0, -6167.3)             # door + outside stair of the 2-floor house
H2_APRON = (7817.4, -6147.4)             # door of the little house, east face
GARDEN = ((7808.3, -6141.9), (7810.9, -6141.9),   # wire garden strip west of house 2,
          (7810.9, -6150.2), (7808.3, -6150.2))   # east side left open against the house wall

PATH_W = 1.3
PATHS = [
    (GATE, (7823.2, -6167.9)),                                   # gate -> house 1
    (GATE, (7830.5, -6170.5), (7834.6, -6164.0), (7835.0, -6156.0),
     (7831.0, -6150.5), (7824.0, -6148.0), (7818.3, -6147.6)),   # gate -> house 2
]
SLABS = [(7826.9, -6170.8, 24), (7823.0, -6169.6, -12), (7833.6, -6161.5, 78),
         (7834.4, -6152.6, 8), (7827.6, -6149.2, -31), (7819.6, -6148.2, 5)]
WEEDS = [(7809.3, -6157.2, 1.3), (7819.6, -6156.6, 1.0), (7833.8, -6168.4, 1.5),
         (7843.6, -6160.2, 1.2), (7822.0, -6140.8, 1.2), (7836.4, -6144.8, 0.9),
         (7812.6, -6155.6, 0.8)]
BENCH = (7840.2, -6148.6, 220.0)
BIN = (7826.6, -6172.4)
CARS = [("vehicles/vaz", 7829.0, -6140.0, 100.0), ("vehicles/hatch5", 7838.5, -6143.5, 95.0)]
TREE = (7810.3, -6152.5)
LINE = ((7836.2, -6151.8), (7841.6, -6153.4))     # clothes line, yard east of house 1
CLOTH = ((.30, "#8a564c"), (.62, "#939aa0"))     # faded laundry on the line

POST, WIRE, FENCE_H = .06, .014, 1.05
METAL = "#6f7276"
RUST = "#7c6a55"


def _line(m, a, b, z, r, mat="metal_dark", col=METAL):
    """One taut wire between two points at height z above ground."""
    m.tube(mat, [[a[0], a[1], z], [b[0], b[1], z]], WIRE, 4, color=col)


def _post(m, x, y, h, mat="metal", col=RUST, w=POST):
    zg = ground(x, y)
    m.box(mat, (x, y, zg + h / 2 - .08), (w, w, h + .16), 0.0, col)


def _fence(m, runs, r, lod, h=FENCE_H):
    """Wire fence: posts along the runs, two taut wires. runs: list of point lists;
    a gap between two runs is left open."""
    for run in runs:
        L = sum(math.dist(run[i], run[i + 1]) for i in range(len(run) - 1))
        n = max(1, int(round(L / (2.2 if not lod else 3.4))))
        pts = []
        for i in range(len(run) - 1):
            a, b = np.asarray(run[i]), np.asarray(run[i + 1])
            k = n if i == len(run) - 2 else n - 1
            pts += [tuple(a + (b - a) * t / k) for t in range(k)]
        pts.append(tuple(run[-1]))
        for p in pts:
            _post(m, p[0], p[1], h + (0.1 if not lod else 0.0))
        for f in ((.42, .80) if not lod else (.70,)):
            for i in range(len(pts) - 1):
                _line(m, pts[i], pts[i + 1], ground(*pts[i]) + h * f + .08, r)


def _path(m, pts, r, lod):
    poly = LineString(pts).buffer(PATH_W / 2, cap_style=1, join_style=2)
    m.drape("soil", poly, .10, 1.6 if not lod else 4.0)
    if lod: return
    for x, y, rot in SLABS:                                  # broken slabs lying in the dirt
        zg = ground(x, y)
        m.box("concrete", (x, y, zg + .07), (.62, .44, .12), rot, "#a5a199")


def _beds(m, r, lod):
    for (cx, cy, lx, ly) in ((7809.7, -6144.0, 1.3, 3.4), (7809.7, -6148.2, 1.3, 2.8)):
        poly = Polygon([(cx - lx / 2, cy - ly / 2), (cx + lx / 2, cy - ly / 2),
                        (cx + lx / 2, cy + ly / 2), (cx - lx / 2, cy + ly / 2)])
        m.drape("soil", poly, .16, 2.0)
        if lod: continue
        for a, b in (((cx - lx / 2, cy - ly / 2), (cx + lx / 2, cy - ly / 2)),
                     ((cx + lx / 2, cy - ly / 2), (cx + lx / 2, cy + ly / 2)),
                     ((cx + lx / 2, cy + ly / 2), (cx - lx / 2, cy + ly / 2)),
                     ((cx - lx / 2, cy + ly / 2), (cx - lx / 2, cy - ly / 2))):
            w = LineString([a, b]).length / 2
            zg = ground(*((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zg + .05),
                  (LineString([a, b]).length, .09, .30),
                  math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), "#8a7a68")
        n = max(4, int(lx * ly * 2.4))                    # rows of low vegetables in the soil
        for i in range(n):
            px, py = cx + r.uniform(-.40, .40) * lx, cy + r.uniform(-.40, .40) * ly
            h = r.uniform(.22, .50)
            m.box("leaf", (px, py, ground(px, py) + .16 + h / 2), (.24, .24, h),
                  r.uniform(0, 60), r.choice(("#5d7a44", "#6d8a4c", "#7a8f52")))


def _line_and_cloth(m, r, lod):
    (x0, y0), (x1, y1) = LINE
    h = 1.5
    for x, y in LINE: _post(m, x, y, h, "wood", "#8a7a68", .07)
    za, zb = ground(x0, y0) + h, ground(x1, y1) + h
    mid = ((x0 + x1) / 2, (y0 + y1) / 2)
    zm = (za + zb) / 2 - .12
    m.tube("metal_dark", [[x0, y0, za], [mid[0], mid[1], zm], [x1, y1, zb]], .008, 4, color=METAL)
    if lod: return
    for t, col in CLOTH:
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        z = za + (zb - za) * t - .12 * math.sin(math.pi * t)
        m.quad("fabric", (x - .35, y, z), (x + .35, y, z), (x + .33, y, z - .85), (x - .33, y, z - .85), col)


def build(cell, m, lod):
    r = rng(cell, "yard")
    for pts in PATHS: _path(m, pts, r, lod)
    for x, y, rad in WEEDS:
        if lod: break
        blob = Point(x, y).buffer(rad, 7)
        m.drape("grass_dry", blob, .06, 2.0, "#8f9a6a")
    # low wire garden west of house 2: three runs, the house wall closes the fourth side
    _fence(m, [[GARDEN[0], GARDEN[3]], [GARDEN[0], GARDEN[1]], [GARDEN[3], GARDEN[2]]], r, lod)
    _beds(m, r, lod)
    _line_and_cloth(m, r, lod)
    if not lod:
        for x, y in ((H1_APRON), (H2_APRON)):
            zg = ground(x, y)
            m.box("concrete", (x, y, zg + .03), (1.7, 1.15, .16), 8.0, "#aaa69d")


def place(cell):
    for name, x, y, rot in CARS:
        yield name, x, y, ground(x, y), rot, 1.0
    yield "furniture/bench", BENCH[0], BENCH[1], ground(*BENCH[:2]) + .02, BENCH[2], 1.0
    yield "furniture/bin_steel", BIN[0], BIN[1], ground(*BIN), 0.0, 1.0
    yield "trees/ash", TREE[0], TREE[1], ground(*TREE), 0.0, 0.75
