"""c14_35 - Nadezhna 2 West (r1_3).

The cell file adds only what the shared modules do not know about:
  * worn dirt paths across the four apartment yards (kindergarten, the two
    big yards east of bl.172, and the narrow strip west of bl.172),
  * clothes lines with a bit of laundry in the two big yards,
  * concrete planters with shrubs around the metro square "Zh.K. Nadezhda I",
  * place(): the ticket cabinet by the bus shelter, bins, two yard benches.

Everything is measured from the map data; nothing is invented.
"""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground

# ---- constants (m) ----------------------------------------------------------------
X0, Y0, X1, Y1 = 1000.0, 5400.0, 1200.0, 5600.0   # cell box
WORN_DZ = 0.075        # worn path sits just above the yard surface (yard dz = 0.06)
WORN_W = 2.0           # width of a worn yard path
LINE_H = 1.9           # clothes line post height
LINE_SAG = 0.16        # wire sag in the middle

# worn paths: list of polylines in cell coordinates (all on yard/grass, never on a lane)
PATHS = (
    # kindergarten yard, gate side to the building
    ((1008, 5404), (1016, 5416), (1027, 5428)),
    # big yard E of bl.172, between the 1940 brick and the 2000 houses
    ((1145, 5505), (1150, 5509), (1152, 5513)),
    # big yard NE (houses around 1160-1185, 5545-5570)
    ((1168, 5542), (1174, 5546)),
    ((1174, 5546), (1170, 5553)),
)
PATH_W = (2.0, 2.0, 2.0, 1.6)

# clothes lines: (post a, post b) - both verified outside buildings and lanes
LINES = (
    ((1150.0, 5503.0), (1156.0, 5508.0)),
    ((1170.0, 5542.0), (1175.0, 5545.0)),
)

# metro square planters (west and south of the entrance, clear of the boulevard)
PLANTERS = (
    (1004.0, 5557.0, 0.0), (1003.0, 5572.0, 12.0), (1004.0, 5587.0, -8.0), (1014.0, 5547.0, 20.0),
)


# ---- helpers (standalone, copied in - never import from other cell files) ----------
def _planter(m, x, y, rot):
    z = ground(x, y)
    m.box("concrete", (x, y, z + 0.24), (1.3, 1.3, 0.48), rot, "#b5b0a2")
    m.box("grass", (x, y, z + 0.60), (1.1, 1.1, 0.26), rot)


def _clothes_line(m, a, b, lod):
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + LINE_H)], 0.035, 5, "#4a4d50")
    n = 6
    pts = []
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + LINE_H - 0.05 - LINE_SAG * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.011, 4, "#3c3e40")
    if lod == 0:
        rot = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for t, col in ((0.30, "#8f8b80"), (0.52, "#6d7885"), (0.72, "#8a7d70")):
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + LINE_H - 0.05 - LINE_SAG * math.sin(math.pi * t)
            m.box("fabric", (x, y, z - 0.32), (0.52, 0.03, 0.60), rot, col)


# ---- entry points -------------------------------------------------------------------
def build(cell, m, lod):
    step = 2.0 if lod == 0 else 4.0
    for pts, w in zip(PATHS, PATH_W):
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
        g = g.intersection(shapely.box(X0 - 1, Y0 - 1, X1 + 1, Y1 + 1))
        m.drape("soil", g, WORN_DZ, step)
    if lod == 0:
        for a, b in LINES:
            _clothes_line(m, a, b, lod)
        for x, y, rot in PLANTERS:
            _planter(m, x, y, rot)


def place(cell):
    yield "furniture/cabinet_s", 1131.0, 5452.0, ground(1131.0, 5452.0), 30.0, 1.0
    for x, y in ((1025.0, 5571.0), (1048.0, 5435.0), (1147.0, 5507.0), (1174.0, 5546.0), (1030.0, 5497.0)):
        yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
    yield "furniture/bench", 1149.0, 5509.0, ground(1149.0, 5509.0), 90.0, 1.0
    yield "furniture/bench", 1172.0, 5545.0, ground(1172.0, 5545.0), 20.0, 1.0