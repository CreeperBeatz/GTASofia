"""c35_14 - the Podouye edge: two 9-storey towers, the ARMENIAN embassy + National
Municipal Association yard, 4-storey co-op blocks on the west strip and small houses.

What the map data leaves empty, filled here:
  - worn dirt footpaths from every tower / block door to the open yards and the
    pavements (verified against the yard polygons, clipped to open ground);
  - the mapped playground POINT at (5249, 1313): sand pad, sets, two benches, bin;
  - bin / waste-container groups by the tower entrances;
  - clothes lines in the co-op courtyards (N row and behind the west strip);
  - benches by the tower yards and the embassy courtyard.
Everything stands on ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces

CLOTH = ["#dcd8ce", "#93a7bb", "#b0563f", "#7d8a6a", "#c9b8a0", "#5b6d8c", "#c9c2b2", "#8c5f4a", "#a8b0bc"]
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "yard": .06, "grass": .06,
      "wood": .06, "playground": .06, "path_unpaved": .02}
PATH_C = "#d9d2c2"          # light warm tint over the soil texture: worn, dry earth


def _allowed(sf, box):
    """where a footpath may lie: open ground of this cell only"""
    g = [sf[k] for k in ("yard", "grass", "wood", "bare") if sf.get(k) is not None and not sf[k].is_empty]
    u = shapely.union_all(g) if g else shapely.Polygon()
    return u.intersection(box)


def _wpath(m, ok, pts, w=1.15, mat="soil", dz=.075, step=2.0):
    q = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(ok)
    if q.is_empty or q.area < 3: return
    m.drape(mat, q, dz, step, PATH_C)


def _pad(m, ok, x, y, r, mat="sand", dz=.075, step=2.0, n=16):
    ring = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    q = shapely.Polygon(ring).intersection(ok)
    if q.is_empty or q.area < 3: return
    m.drape(mat, q, dz, step)


def _clothes(m, a, b, r):
    """two wooden posts, a sagging wire, a few pieces of laundry"""
    L = math.dist(a, b)
    if not 4 <= L <= 16: return
    za, zb = ground(*a) + .06, ground(*b) + .06
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("wood", [(x, y, z), (x, y, z + 1.9)], .04, 5)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    zm = (za + zb) / 2 + 1.78                       # sag in the middle
    m.tube("metal_dark", [(a[0], a[1], za + 1.85), (mx, my, zm), (b[0], b[1], zb + 1.85)], .016, 5)
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for i in range(max(2, int(L / 1.4))):
        if r.random() < .42: continue
        t = (i + .5) / max(2, int(L / 1.4))
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        zt = za + 1.84 + (zb - za) * t - .12 * math.sin(math.pi * t)
        w, h = r.uniform(.55, .95), r.uniform(.7, 1.15)
        m.quad("fabric", (x - dx * w / 2, y - dy * w / 2, zt), (x + dx * w / 2, y + dy * w / 2, zt),
               (x + dx * w / 2, y + dy * w / 2, zt - h), (x - dx * w / 2, y - dy * w / 2, zt - h),
               color=r.choice(CLOTH))


def build(cell, m, lod):
    sf = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    ok = _allowed(sf, box)
    step = 2.0 if lod == 0 else 4.0

    # ---- worn paths, all endpoints verified on open yard/grass next to a door
    if lod < 2:
        for pts in (
            # tower w166204023 (5326,1229): south yard, and east into the big yard
            [(5326, 1220), (5324, 1212), (5318, 1206), (5312, 1210)],
            [(5338, 1229), (5346, 1228), (5352, 1232)],
            # embassy / Municipal-Association yard
            [(5352, 1232), (5356, 1242), (5359, 1252)],
            [(5359, 1252), (5366, 1252), (5371, 1248)],
            [(5359, 1256), (5363, 1262), (5367, 1266)],
            [(5352, 1232), (5348, 1240), (5345, 1245)],
            [(5384, 1277), (5382, 1268), (5380, 1258)],
            # Golash 4fl block (5343,1285) west door
            [(5334, 1285), (5340, 1290), (5348, 1294)],
            # tower w246140886 (5368,1333): its south-west yard
            [(5368, 1324), (5360, 1318), (5352, 1314), (5346, 1308)],
            [(5368, 1324), (5374, 1330), (5380, 1336)],
            # west strip: doors of the four 4-fl blocks to the yard band
            [(5246, 1226), (5248, 1234)],
            [(5257, 1250), (5259, 1258)],
            [(5268, 1275), (5264, 1284), (5258, 1292), (5252, 1303)],
            [(5281, 1303), (5283, 1311)],
            # playground approach from the east block
            [(5253, 1319), (5262, 1325), (5272, 1328), (5281, 1322)],
            # N row of blocks
            [(5225, 1338), (5228, 1344), (5227, 1350)],
            [(5237, 1375), (5243, 1380), (5248, 1384)],
            [(5276, 1368), (5279, 1373)],
            [(5304, 1360), (5300, 1368), (5299, 1374)],
            [(5319, 1354), (5324, 1362), (5330, 1372), (5334, 1380)],
            [(5380, 1378), (5385, 1383)],
            [(5400, 1389), (5394, 1384), (5388, 1380)],
        ):
            _wpath(m, ok, pts, step=step)

    if lod == 0:
        r = rng(cell, "pg")
        _pad(m, ok, 5249.4, 1312.9, 5.2)                           # playground sand
        # clothes lines: endpoints verified on open ground, clear of lanes and walls
        _clothes(m, (5340, 1305), (5350, 1305), r)                # tower 246140886 yard
        _clothes(m, (5371, 1340), (5376, 1344), r)
        _clothes(m, (5279, 1326), (5285, 1329), r)                 # block 166216556 N
        _clothes(m, (5279, 1372), (5285, 1375), r)                 # block 166214664 N
        _clothes(m, (5234, 1378), (5239, 1386), r)                 # block 219826155 NW
        _clothes(m, (5304, 1382), (5310, 1385), r)                 # yard by the bus stop
        _clothes(m, (5383, 1386), (5389, 1389), r)                 # block 166204312 N


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, v in DZ.items():
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return float(ground(x, y)) + v
        return float(ground(x, y)) + .06

    # benches by the yards, bins and container groups by the entrances
    for x, y, rot, name in (
        (5322, 1216, 200, "bench"),                                # tower 166204023 S yard
        (5364, 1246, 90, "bench_iron"),                            # embassy court
        (5358, 1328, 160, "bench"),                                # tower 246140886 yard
        (5300, 1372, 250, "bench"),                                # N yard by bus stop
        (5325, 1213, 0, "bin_steel"),
        (5360, 1322, 0, "bin_steel"),
        (5231, 1346, 0, "bin_steel"),                              # by the recycling point
        (5320, 1208, 20, "container"),
        (5321, 1209, 0, "trashbag"),
        (5350, 1332, 60, "container"),
        (5351, 1333, 0, "trashbag"),
        (5304, 1344, 30, "container"),
    ):
        yield "furniture/" + name, x, y, z(x, y), rot, 1.0

    # ---- the mapped playground at (5249.4, 1312.9): sets on the sand
    r = rng(cell, "pgset")
    for name, x, y, rot in (
        ("swing", 5246.5, 1311, 25 + r.uniform(-15, 15)),
        ("slide", 5252, 1315.5, 200 + r.uniform(-15, 15)),
        ("climbing_frame", 5249, 1317, 90 + r.uniform(-15, 15)),
        ("seesaw", 5252.5, 1310, 115 + r.uniform(-15, 15)),
        ("spring_rider", 5245.5, 1316, 300 + r.uniform(-15, 15)),
    ):
        yield "furniture/" + name, x, y, float(ground(x, y)) + .08, rot, 1.0
    yield "furniture/bench", 5244, 1307, z(5244, 1307), 310, 1.0
    yield "furniture/bench", 5254, 1319, z(5254, 1319), 130, 1.0
    yield "furniture/bin_steel", 5250, 1306, z(5250, 1306), 0, 1.0