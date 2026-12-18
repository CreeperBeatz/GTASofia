"""c36_14 - Geo Milev north / Podouye: the 11-storey tower by the shop, two 9/10-fl
towers on the east, rows of 4-7 fl blocks on the west, the quiet house quarter in the
north and the wood strip along the top edge.

What the map data leaves empty, filled here:
  - worn dirt footpaths between the tower / block doors, the yards and the pavements
    (endpoints verified on open ground, paths clipped to yard/grass/wood);
  - a gravel path through the north-east wood strip;
  - benches, bins and waste-container groups by the tower yards;
  - clothes lines in the house quarter and the co-op courts.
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

    # ---- worn paths, endpoints verified on open yard/grass next to a door
    if lod < 2:
        for pts in (
            # north house quarter yard
            [(5434, 1220), (5446, 1224), (5458, 1222), (5470, 1224), (5482, 1220)],
            [(5450, 1258), (5452, 1248), (5454, 1238), (5456, 1226)],
            # 11-fl tower w246140134 (5442,1309) -> west blocks
            [(5451, 1301), (5446, 1310), (5438, 1318), (5430, 1326), (5426, 1334), (5426, 1341)],
            # -> the mapped picnic table (5467,1284)
            [(5451, 1301), (5460, 1296), (5468, 1290)],
            # west column of blocks
            [(5415, 1321), (5420, 1328), (5424, 1334)],
            [(5412, 1348), (5414, 1354), (5416, 1360)],
            [(5416, 1369), (5418, 1375)],
            # 6-fl tower w166204831 (5502,1353): four doors
            [(5511, 1353), (5520, 1352), (5530, 1356), (5540, 1360)],
            [(5502, 1341), (5498, 1332), (5494, 1322), (5490, 1312)],
            [(5493, 1353), (5484, 1356), (5474, 1360)],
            # 7-fl w166205064 (5519,1372) and 10-fl w166205257 (5538,1392)
            [(5519, 1384), (5512, 1388), (5504, 1390)],
            [(5531, 1372), (5536, 1378), (5538, 1380)],
            [(5547, 1392), (5556, 1386), (5564, 1380)],
            # 9-fl tower w166204865 (5560,1278)
            [(5567, 1284), (5578, 1288), (5588, 1294), (5596, 1300)],
            [(5560, 1269), (5552, 1262), (5542, 1262), (5532, 1264)],
            [(5554, 1272), (5546, 1276), (5536, 1274), (5524, 1272), (5512, 1268)],
            # 5-fl w249915872 (5497,1267) down to the house quarter
            [(5497, 1255), (5490, 1248), (5484, 1240)],
            [(5485, 1267), (5476, 1264), (5466, 1260)],
            # houses of the east yard
            [(5556, 1332), (5566, 1338), (5574, 1344)],
        ):
            _wpath(m, ok, pts, step=step)

        # gravel path through the wood strip (kept clear of the road along y=1236)
        _wpath(m, ok, [(5524, 1228), (5536, 1224), (5548, 1226), (5560, 1222), (5572, 1226), (5584, 1222)],
               mat="gravel", step=step)

    if lod == 0:
        r = rng(cell, "cl")
        # clothes lines: endpoints verified on open ground, clear of lanes and walls
        _clothes(m, (5435, 1327), (5444, 1327), r)                 # tower 134 yard
        _clothes(m, (5444, 1228), (5450, 1231), r)                 # house quarter
        _clothes(m, (5510, 1344), (5516, 1347), r)                 # tower 166204831
        _clothes(m, (5505, 1364), (5508, 1375), r)                 # tower 166205064 N
        _clothes(m, (5405, 1345), (5413, 1355), r)                 # west yard


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, v in DZ.items():
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return float(ground(x, y)) + v
        return float(ground(x, y)) + .06

    # benches by the tower yards and the house quarter; bins; container groups
    for x, y, rot, name in (
        (5452, 1297, 300, "bench"),                                # tower 134 SE
        (5458, 1230, 90, "bench"),                                 # house quarter
        (5528, 1366, 45, "bench"),                                 # tower 166205064 SE
        (5500, 1388, 0, "bench"),                                  # W yard of 166205064
        (5429, 1340, 90, "bench_iron"),                            # by block 166205764
        (5453, 1301, 0, "bin_steel"),
        (5498, 1330, 0, "bin_steel"),
        (5425, 1331, 0, "bin_steel"),
        (5486, 1386, 0, "bin_steel"),
        (5520, 1356, 0, "bin_steel"),
        (5445, 1323, 30, "container"),
        (5446, 1322, 0, "trashbag"),
        (5508, 1390, 60, "container"),
        (5509, 1391, 0, "trashbag"),
        (5556, 1335, 90, "container"),
    ):
        yield "furniture/" + name, x, y, z(x, y), rot, 1.0