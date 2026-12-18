"""Cell c49_14 (Христo Ботев – югозапад): a 1950–70s village quarter grown over with
80–90s extensions.  What the maps do not know, the front yards show: worn dirt and
gravel paths from the kerb to every front door, a few paved aprons where a path
crosses the pavement, gravel pads in front of the sheds and garages, small
flowerbeds by the doors, clothes lines in four backyards, and the street furniture
a Bulgarian quarter collects on its own: postboxes by the gates, a fire hydrant,
an electric cabinet, two groups of waste containers by the service road, and two
benches in the shade of the junction trees.  Nothing tall goes near a carriageway
or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import ground, rng, surfaces

PATH_Z = 0.09       # worn path above the yard patches (they end at 0.06), below the pavement
APRON_Z = 0.16      # worn paving where a path crosses the pavement (the pavement sits at 0.13)
PAD_Z = 0.08        # gravel apron in front of a shed or garage
BED_Z = 0.10        # flower-bed soil; the low planting sits 8 cm above it
PATH_W = 1.3

# front-door paths: (door point on the wall, kerb point on the road edge, 0 soil / 1 gravel)
PATHS = [
    ((8141.89, 1302.70), (8125.61, 1309.98), 0),   # w474697553, service road, long yard
    ((8057.00, 1339.43), (8075.89, 1336.73), 0),   # w474697566, 521-ва
    ((8137.45, 1311.59), (8126.22, 1313.39), 1),   # w474697609, service road
    ((8113.75, 1314.91), (8120.64, 1309.89), 0),   # w474697668, service road
    ((8047.94, 1209.51), (8040.18, 1215.43), 1),   # w474697670, 521-va south
    ((8068.60, 1350.08), (8077.62, 1348.79), 0),   # w474697663, 521-va
    ((8124.77, 1300.17), (8120.68, 1303.16), 1),   # w474697742, service road
    ((8070.50, 1342.80), (8076.63, 1341.92), 0),   # w474697657, 521-va
    ((8077.39, 1266.24), (8071.36, 1267.18), 1),   # w474697502, 521-va
    ((8115.99, 1262.78), (8112.32, 1263.46), 0),   # w474697441, service road
    ((8144.71, 1324.53), (8155.09, 1336.01), 0),   # w474697443, 510-та
    ((8088.00, 1348.16), (8083.68, 1348.78), 1),   # w474697704, 521-va
    ((8094.62, 1357.99), (8085.19, 1359.34), 0),   # w474697702, 521-va
    ((8087.26, 1289.34), (8075.13, 1291.24), 1),   # w474697674, 521-va
    ((8075.15, 1359.76), (8079.10, 1359.19), 0),   # w474697525, 521-va
    ((8125.49, 1330.82), (8122.31, 1326.44), 1),   # w474697772, service road
    ((8108.64, 1243.53), (8107.96, 1247.07), 0),   # w474697771, service road, short
    ((8078.81, 1248.05), (8069.01, 1253.26), 1),   # w474697747, 521-va, over the grass
    ((8058.35, 1282.51), (8067.47, 1281.09), 0),   # w474697526, 521-va
    ((8058.63, 1259.49), (8063.95, 1258.66), 1),   # m2805921262, 521-va
    ((8097.54, 1334.77), (8110.15, 1331.83), 0),   # w474697598, service road
    ((8112.25, 1362.10), (8121.02, 1356.81), 1),   # w474697616, service road, by 510-та
    ((8075.44, 1382.56), (8082.11, 1378.81), 0),   # w474697737, 521-va north
]

# gravel pads in front of the sheds / garages (their door wall faces the road)
PADS = [
    ((8116.27, 1282.31), (8116.67, 1286.29), (8119.51, 1285.76), (8119.12, 1281.77)),   # w474697695
    ((8077.96, 1305.63), (8078.94, 1309.51), (8081.90, 1309.04), (8081.41, 1307.11), (8080.92, 1305.17)),   # w474697581
    ((8152.09, 1218.68), (8154.67, 1221.73), (8157.21, 1220.14), (8155.92, 1218.61), (8154.63, 1217.08)),   # w474926356
]

# clothes lines in backyards (poles at each end)
CLOTHESLINES = [
    ((8040.40, 1330.67), (8041.02, 1335.02)),   # behind w474697476
    ((8062.93, 1341.23), (8063.56, 1345.59)),   # behind w474697657
    ((8096.56, 1360.49), (8095.94, 1356.13)),   # behind w474697702
    ((8051.75, 1288.80), (8052.44, 1293.15)),   # behind w474697509
]

# flowerbeds by some front doors: (centre x, centre y, along-path unit x, unit y)
BEDS = [
    (8058.43, 1340.24, 0.99, -0.14),
    (8070.03, 1350.89, 0.99, -0.14),
    (8069.75, 1348.91, 0.99, -0.14),
    (8075.95, 1265.45, -0.99, 0.15),
    (8076.26, 1267.43, -0.99, 0.15),
    (8144.84, 1326.16, 0.67, 0.74),
    (8146.32, 1324.82, 0.67, 0.74),
    (8046.30, 1209.50, -0.80, 0.61),
    (8085.82, 1288.55, -0.99, 0.16),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
SOIL_TINTS = ("#b09d7e", "#a89478", "#b5a284")
GRAVEL_TINTS = ("#c8bfa8", "#cfc7b2", "#bfb6a0")
SOIL_DARK = ("#a79679", "#9d8d72")   # worn pours, close to the path tint: dark mud read badly
SOIL_LIGHT = ("#c6b494", "#cebd9e")
GRAVEL_DARK = ("#b0a794", "#a89f8c")
GRAVEL_LIGHT = ("#d6d0c2", "#ddd7ca")
PAD_TINT = "#c9c0aa"
PAD_DARK = ("#a89f8a", "#b2a992")
SOIL_BED = "#6f6250"
PLANT = ("#7d8455", "#858a5c", "#727a4e")
FLOWERS = ("#a85a50", "#bf8c3c", "#8f7396", "#d9d3c3", "#b06a86")   # geranium, marigold, petunia, aubretia, white


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 9))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.7, 1.7)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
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
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _bed(m, cx, cy, tx, ty, r, fine):
    """A small flowerbed: soil, low dry planting, a few flowers."""
    nx, ny = -ty, tx
    q = [(cx + tx * a + nx * b, cy + ty * a + ny * b)
         for a, b in ((-0.75, -0.27), (0.75, -0.27), (0.75, 0.27), (-0.75, 0.27))]
    poly = Polygon(q)
    m.drape("soil", poly, BED_Z, 2, SOIL_BED)
    if not fine:
        return
    m.drape("grass_dry", poly, BED_Z + 0.08, 2, r.choice(PLANT))
    for _ in range(r.randint(3, 5)):
        a = r.uniform(-0.6, 0.6)
        b = r.uniform(-0.2, 0.2)
        x, y = cx + tx * a + nx * b, cy + ty * a + ny * b
        z = ground(x, y) + BED_Z + 0.08
        h = r.uniform(0.10, 0.22)
        m.box("flat", (x, y, z + h / 2), (0.11, 0.11, h), rot=r.uniform(0, 90), color=r.choice(FLOWERS), bottom=False)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "c49_14")
    fine = lod == 0
    step = 4 if fine else 16
    pave = surfaces(cell).get("pavement") if fine else None
    for door, kerb, kind in PATHS:
        mat, tint = ("soil", r.choice(SOIL_TINTS)) if kind == 0 else ("gravel", r.choice(GRAVEL_TINTS))
        dark, light = (SOIL_DARK, SOIL_LIGHT) if kind == 0 else (GRAVEL_DARK, GRAVEL_LIGHT)
        _ribbon(m, [door, kerb], PATH_W, mat, tint, PATH_Z, step, r, fine, dark + light)
        if pave is not None:                       # worn paving where the path crosses the pavement
            g = LineString([door, kerb]).buffer(PATH_W / 2, cap_style=1, join_style=1)
            piece = g.intersection(pave)
            parts = list(piece.geoms) if piece.geom_type.startswith("Multi") else [piece]
            for q in parts:
                if q.geom_type == "Polygon" and q.area > 0.25:
                    m.drape("paving_slab", q, APRON_Z, 2, "#c6c2b8")
    for pad in PADS:
        poly = Polygon(pad)
        m.drape("gravel", poly, PAD_Z, 6, PAD_TINT)
        if fine:
            for _ in range(2):
                cx, cy = poly.centroid.x, poly.centroid.y
                x = cx + r.uniform(-1.2, 1.2); y = cy + r.uniform(-1.2, 1.2)
                s = r.uniform(0.35, 0.8)
                q = shapely.box(x - s, y - s * 0.7, x + s, y + s * 0.7).intersection(poly)
                if not q.is_empty and q.area > 0.3:
                    m.drape("gravel", q, PAD_Z + 0.02, 2, r.choice(PAD_DARK))
    if fine:
        for cx, cy, tx, ty in BEDS:
            _bed(m, cx, cy, tx, ty, r, fine)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/postbox", 8041.42, 1215.74, 142.6),   # w474697670 gate, 521-va south
        ("furniture/postbox", 8072.30, 1268.04, 171.1),   # w474697502 gate
        ("furniture/postbox", 8076.08, 1292.10, 171.1),   # w474697674 gate
        ("furniture/postbox", 8076.69, 1347.91, -8.1),    # w474697663 gate
        ("furniture/postbox", 8155.30, 1334.75, 47.9),    # w474697443 gate, 510-та
        ("furniture/postbox", 8113.29, 1264.30, 169.4),   # w474697441 gate, service road
        ("furniture/postbox", 8127.17, 1314.25, 170.9),   # w474697609 gate, service road
        ("furniture/bench", 8107.36, 1372.77, 117.0),     # in the shade of the junction tree
        ("furniture/bench", 8100.15, 1361.29, 95.1),      # under the tree by 521-va
        ("furniture/hydrant", 8069.46, 1298.31, -8.9),    # by w474697524, faces 521-va
        ("furniture/cabinet", 8121.00, 1300.00, 166.1),   # electric cabinet by the service road
        ("furniture/container", 8105.27, 1253.53, 79.6),  # waste group by the service road
        ("furniture/container", 8105.58, 1255.20, 79.6),
        ("furniture/trashbag", 8106.32, 1254.37, 30.0),
        ("furniture/trashbag", 8104.21, 1252.84, 210.0),
        ("furniture/container_green", 8108.58, 1271.22, 79.6),   # second group, further up
        ("furniture/trashbag", 8109.59, 1272.21, 120.0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
