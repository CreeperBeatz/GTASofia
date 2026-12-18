"""c58_-18 - Gorublyane centre, the old village core around the school.

What the ground modules leave out and this file adds (all heights from ground()):
  - worn dirt footpaths: school entrance from the street gate across the yard,
    a lane along the yard's west edge, two short village lanes and one path
    through the north green belt (path_unpaved, dz 0.02);
  - the school fence along Освобождение (concrete posts, pipe rails, vertical
    bars) with a 6 m gate gap and gate posts;
  - clothes lines with a few garments in the garden strips;
  - a basketball hoop in the school yard;
  - place(): benches, bins, waste containers, playground kit, bike rack.

Nothing stands in a traffic lane or inside a building (checked by ks check).
"""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

# ---- sizes (m)
FENCE_H = 1.80            # top rail
FENCE_BAY = 2.6           # post spacing
POST_W = 0.13             # square concrete post
RAIL_R = 0.026
BAR_R = 0.011
BAR_STEP = 0.34           # vertical bar spacing
GATE_W = 6.0
CLOTH_H = 1.90            # pole height
WIRE_R = 0.008
WIRE_Z = (1.80, 1.52)     # the two wires
WIRE_SAG = 0.14
HOOP_H = 3.05             # ring height
HOOP_R = 0.225

CONC = "#b6b1a6"          # fence posts, gate posts
PIPE = "#8d8a84"          # rails and bars (dusty steel)
WOOD = "#8a6f52"          # clothes poles
GARMENT = ("#a8574b", "#7d8ca0", "#d8d2c2", "#5f6d55", "#b09a72", "#8f8878")


def _gz(x, y, dz=0.06):
    return ground(x, y) + dz


def _path(m, pts, w=1.5, step=2.0):
    """Worn dirt footpath: a buffered line draped 2 cm over the terrain (as the
    ground paths module drapes path_unpaved: gravel, slightly worn tint)."""
    m.drape("gravel", LineString(pts).buffer(w / 2, resolution=4), dz=0.02, step=step,
            color="#c6c1b8")


def _fence_run(m, p0, p1, bars=True):
    """One straight pipe-fence run: concrete posts, two rails, vertical bars."""
    p0, p1 = tuple(p0), tuple(p1)
    L = math.dist(p0, p1)
    n = max(1, round(L / FENCE_BAY))
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    z0 = ground(*p0)
    for i in range(n + 1):
        x, y = p0[0] + d[0] * L * i / n, p0[1] + d[1] * L * i / n
        zg = ground(x, y)
        m.box("concrete", (x, y, zg + 0.95), (POST_W, POST_W, 1.9), color=CONC)
    for z in (0.45, FENCE_H):
        pts = [(p0[0], p0[1], z0 + z), (p1[0], p1[1], ground(*p1) + z)]
        m.tube("metal_dark", pts, RAIL_R, 5, color=PIPE)
    if not bars:
        return
    nb = int(L / BAR_STEP)
    for i in range(1, nb):
        t = i / nb
        x, y = p0[0] + d[0] * L * t, p0[1] + d[1] * L * t
        zg = ground(x, y)
        m.tube("metal", [(x, y, zg + 0.30), (x, y, zg + FENCE_H - 0.06)], BAR_R, 4, color=PIPE, caps=False)


def _gate_post(m, x, y):
    zg = ground(x, y)
    m.box("concrete", (x, y, zg + 1.05), (0.18, 0.18, 2.1), color=CONC)
    m.box("concrete", (x, y, zg + 2.14), (0.26, 0.26, 0.08), color="#9b968c")


def _clothesline(m, p0, p1):
    """Two wooden poles, two sagging wires, a handful of garments."""
    r = rng(p0[0], p0[1], "clothes")
    for (x, y) in (p0, p1):
        zg = ground(x, y)
        m.tube("wood", [(x, y, zg), (x, y, zg + CLOTH_H)], 0.05, 6, color=WOOD)
    L = math.dist(p0, p1)
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    n = max(4, int(L / 1.5))
    for zw in WIRE_Z:
        pts = []
        for i in range(n + 1):
            t = i / n
            x, y = p0[0] + d[0] * L * t, p0[1] + d[1] * L * t
            sag = WIRE_SAG * math.sin(math.pi * t)
            pts.append((x, y, ground(x, y) + zw - sag))
        m.tube("metal_dark", pts, WIRE_R, 4, color="#6e6a64", caps=False)
    k = r.randint(3, 5)
    for i in range(k):
        t = 0.12 + 0.76 * (i + r.uniform(-0.06, 0.06)) / max(k - 1, 1)
        t = min(max(t, 0.08), 0.92)
        x, y = p0[0] + d[0] * L * t, p0[1] + d[1] * L * t
        sag = WIRE_SAG * math.sin(math.pi * t)
        zw = ground(x, y) + WIRE_Z[0] - sag
        w = r.uniform(0.38, 0.55)
        h = r.uniform(0.5, 0.72)
        yaw = math.atan2(d[1], d[0]) + math.pi / 2 + r.uniform(-0.35, 0.35)
        ca, sa = math.cos(yaw), math.sin(yaw)
        col = r.choice(GARMENT)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, zw - 0.03),
               (x + ca * w / 2, y + sa * w / 2, zw - 0.03),
               (x + ca * w / 2, y + sa * w / 2, zw - h),
               (x - ca * w / 2, y - sa * w / 2, zw - h),
               color=col)


def _hoop(m, x, y, deg):
    """Basketball hoop: pole, strut, weathered backboard, rusty ring."""
    zg = ground(x, y)
    a = math.radians(deg)
    fx, fy = math.cos(a), math.sin(a)          # facing (player shoots from -facing)
    m.tube("metal_dark", [(x, y, zg), (x, y, zg + 3.15)], 0.075, 8, color="#7c7e81")
    bx, by = x + fx * 0.30, y + fy * 0.30
    m.tube("metal_dark", [(x, y, zg + 2.30), (bx, by, zg + 2.85)], 0.03, 5, color="#7c7e81")
    m.box("metal", (bx, by, zg + 3.30), (0.06, 1.40, 1.00), rot=deg, color="#e4e1d8")
    m.box("metal", (bx + fx * 0.035, by + fy * 0.035, zg + 3.10), (0.02, 0.59, 0.45), rot=deg, color="#b3502e")
    rx, ry = x + fx * (0.30 + 0.03 + HOOP_R), y + fy * (0.30 + 0.03 + HOOP_R)
    ring = []
    for i in range(13):
        t = 2 * math.pi * i / 12
        ring.append((rx + HOOP_R * math.cos(t), ry + HOOP_R * math.sin(t), zg + HOOP_H))
    m.tube("metal", ring, 0.016, 5, color="#a8562e", caps=False)


def build(cell, m, lod):
    if lod > 1:
        return
    # ---- worn dirt footpaths
    step = 2.0 if lod == 0 else 6.0
    _path(m, [(9899, -5141), (9899, -5146), (9893, -5152), (9891, -5160), (9900, -5165),
              (9914, -5168), (9928, -5171), (9942, -5176), (9955, -5181), (9962, -5183)], 1.6, step)
    _path(m, [(9891, -5160), (9886, -5166), (9880, -5172), (9874, -5176)], 1.3, step)
    _path(m, [(9840, -5160), (9842, -5152), (9844, -5148)], 1.2, step)
    _path(m, [(9856, -5166), (9850, -5160), (9848, -5150), (9852, -5138), (9855, -5128)], 1.2, step)
    _path(m, [(9890, -5072), (9898, -5064), (9908, -5058), (9916, -5052), (9924, -5046),
              (9932, -5043), (9940, -5042), (9948, -5044)], 1.3, step)
    if lod == 1:
        return
    # ---- school fence along Освобождение, gate gap in the middle-west
    _fence_run(m, (9875.5, -5140.2), (9896.0, -5140.9))
    _fence_run(m, (9902.0, -5141.1), (9921.0, -5141.6))
    _gate_post(m, 9896.0, -5140.9)
    _gate_post(m, 9902.0, -5141.1)
    # ---- clothes lines in the garden strips
    _clothesline(m, (9905, -5062), (9918, -5058))
    _clothesline(m, (9935, -5052), (9947, -5047))
    _clothesline(m, (9828, -5122), (9840, -5126))
    _clothesline(m, (9900, -5072), (9906, -5069))
    # ---- basketball hoop in the yard
    _hoop(m, 9930, -5165, 200)


def place(cell):
    z = lambda x, y: ground(x, y) + 0.06
    # benches: two in the school yard, three on the green-belt path
    yield "furniture/bench", 9908, -5160, z(9908, -5160), -25, 1.0
    yield "furniture/bench_iron", 9920, -5152, z(9920, -5152), 180, 1.0
    yield "furniture/bench", 9936, -5049, z(9936, -5049), -90, 1.0
    yield "furniture/bench_iron", 9946, -5044, z(9946, -5044), -90, 1.0
    yield "furniture/bench", 9906, -5064, z(9906, -5064), 90, 1.0
    # bins by the gate and along the lanes
    yield "furniture/bin_steel", 9906, -5143.5, z(9906, -5143.5), 30, 1.0
    yield "furniture/bin_stone", 9833, -5148, z(9833, -5148), 0, 1.0
    yield "furniture/bin_steel", 9856, -5118, z(9856, -5118), 90, 1.0
    yield "furniture/bin_steel", 9925, -5040, z(9925, -5040), 0, 1.0
    yield "furniture/bin_stone", 9950, -5052, z(9950, -5052), 45, 1.0
    # grey 1.1 m3 containers by the sheds
    yield "furniture/container", 9815, -5115, z(9815, -5115), 100, 1.0
    yield "furniture/container", 9825, -5042, z(9825, -5042), 160, 1.0
    yield "furniture/container_green", 9975, -5135, z(9975, -5135), 20, 1.0
    yield "furniture/container", 9820, -5148, z(9820, -5148), 80, 1.0
    yield "furniture/trashbag", 9816.6, -5116.4, z(9816.6, -5116.4), 40, 1.0
    # school playground
    yield "furniture/swing", 9897, -5172, z(9897, -5172), 15, 1.0
    yield "furniture/slide", 9903, -5177, z(9903, -5177), 100, 1.0
    yield "furniture/climbing_frame", 9890, -5178, z(9890, -5178), 60, 1.0
    # bike rack inside the gate
    yield "furniture/bike_rack", 9907, -5145.5, z(9907, -5145.5), 90, 1.0