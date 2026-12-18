"""c15_33 — Triagalnika / Nadezhda: the open-air stalls of Пазар Хан Кубрат on the paved plaza
between the two hall canopies, the worn soil paths the villa gardens walk into, clothes lines
over the back yards, and the furniture the canal green and the market plaza are missing.

Everything sits on places verified against the map: stalls inside the free plaza polygon
(marketplace area minus the four canopies), paths stopping at kerb or building, furniture
off the traffic lanes and out of the buildings.
"""
import math
import numpy as np
from ks import ground, rng, Wall
from signs import sign_uv

# ---------------------------------------------------------------- the market stalls
# centre x, y, rotation deg; checked to fit the free plaza (3.0 x 2.4 m footprint, 0.5 m clear of walls)
STALLS = [
    (1241.0, 5134.0, 6.6), (1244.4, 5134.4, 6.6), (1247.8, 5134.9, 6.6),
    (1251.2, 5135.5, 6.6), (1254.6, 5136.0, 6.6), (1258.0, 5136.3, 6.6),
    (1261.4, 5136.7, 6.6), (1264.8, 5137.3, 6.6), (1268.2, 5138.0, 6.6),
    (1233.1, 5154.1, 135.0), (1235.6, 5156.6, 135.0), (1238.1, 5159.1, 135.0),
]
TARP = ["#5e7355", "#4e6a80", "#96443a", "#c9bfa0", "#6b6f52"]          # faded tarpaulin
PRODUCE = ["#8a3b2e", "#5c7a3d", "#b8862f", "#6d4a63", "#a05248"]       # crates of what grew
WOOD = ["#8a6f4d", "#7c6244", "#96794f"]
LEG = "#6f6a60"

# ---------------------------------------------------------------- worn paths out of the villa gardens
# polyline from the main edge towards the street, stops at kerb, building or lane (0.9 m steps)
PATHS = {
    "w933295137": [(1234.8, 5004.14), (1233.9, 5005.42), (1233.0, 5006.7), (1232.1, 5007.98), (1231.2, 5009.26), (1230.3, 5010.54), (1229.4, 5011.82), (1228.5, 5013.1), (1227.6, 5014.38), (1226.7, 5015.66), (1226.04, 5015.57)],
    "w933366523": [(1329.16, 5013.62), (1330.04, 5014.28), (1330.92, 5014.94), (1331.8, 5015.6)],
    "w442960667": [(1250.01, 5017.88), (1249.14, 5018.88), (1248.27, 5019.88), (1247.4, 5020.88), (1246.53, 5021.88), (1246.49, 5021.97)],
    "w442960693": [(1292.54, 5012.63), (1291.43, 5011.74), (1290.32, 5010.85), (1289.21, 5009.96), (1288.1, 5009.07), (1286.99, 5008.18), (1285.88, 5007.29), (1284.77, 5006.4), (1283.66, 5005.51), (1282.55, 5004.62), (1282.01, 5004.18)],
    "w442960686": [(1313.03, 5014.73), (1311.91, 5013.84), (1310.79, 5012.95), (1309.67, 5012.06), (1308.55, 5011.17), (1307.43, 5010.28), (1306.31, 5009.39), (1305.19, 5008.5), (1304.07, 5007.61), (1302.95, 5006.72), (1301.83, 5005.83), (1301.81, 5005.7)],
    "w442960705": [(1283.68, 5021.97), (1282.78, 5023.09), (1281.88, 5024.21), (1280.98, 5025.33), (1280.08, 5026.45), (1279.18, 5027.57), (1278.28, 5028.69), (1277.38, 5029.81), (1276.48, 5030.93), (1275.58, 5032.05), (1274.68, 5033.17), (1274.7, 5033.23)],
    "w442960710": [(1311.07, 5024.26), (1312.03, 5025.02), (1312.99, 5025.78), (1313.95, 5026.54), (1314.91, 5027.3), (1315.87, 5028.06), (1316.83, 5028.82), (1317.79, 5029.58), (1318.75, 5030.34), (1319.49, 5031.01)],
    "w442960632": [(1339.69, 5023.79), (1338.83, 5023.06), (1337.97, 5022.33), (1337.11, 5021.6), (1336.26, 5020.87)],
    "w442960661": [(1279.22, 5031.91), (1278.1, 5031.02), (1276.98, 5030.13), (1275.86, 5029.24), (1274.74, 5028.35), (1273.62, 5027.46), (1272.5, 5026.57), (1271.38, 5025.68), (1270.26, 5024.79), (1269.14, 5023.9), (1268.02, 5023.01), (1268.0, 5022.89)],
    "w442960617": [(1327.47, 5039.88), (1326.61, 5039.15), (1325.75, 5038.42), (1324.89, 5037.69), (1324.05, 5036.96)],
    "w442960621": [(1284.76, 5047.94), (1283.85, 5049.1), (1282.94, 5050.26), (1282.03, 5051.42), (1281.12, 5052.58), (1280.21, 5053.74), (1279.3, 5054.9), (1278.39, 5056.06), (1277.48, 5057.22), (1276.91, 5057.79)],
    "w442960698": [(1363.21, 5045.86), (1362.09, 5044.97), (1360.97, 5044.08), (1359.85, 5043.19), (1358.73, 5042.3), (1357.61, 5041.41), (1356.49, 5040.52), (1355.37, 5039.63), (1354.25, 5038.74), (1353.13, 5037.85), (1352.23, 5036.55)],
    "w442960640": [(1284.56, 5060.76), (1284.0, 5061.44), (1283.44, 5062.12), (1282.88, 5062.8)],
    "w933376922": [(1320.95, 5056.74), (1320.02, 5055.94), (1319.09, 5055.14), (1318.16, 5054.34), (1317.23, 5053.54), (1316.3, 5052.74), (1315.37, 5051.94), (1314.44, 5051.14), (1313.51, 5050.34), (1313.45, 5050.27)],
    "w442960690": [(1389.68, 5059.88), (1390.5, 5059.01), (1391.32, 5058.14), (1392.14, 5057.27), (1392.76, 5056.59)],
    "w933376921": [(1309.67, 5063.85), (1308.76, 5063.02), (1307.85, 5062.19), (1306.94, 5061.36), (1306.03, 5060.53), (1305.12, 5059.7), (1305.08, 5059.54)],
    "w442960704": [(1307.56, 5075.6), (1306.69, 5076.6), (1305.82, 5077.6), (1304.95, 5078.6), (1304.08, 5079.6), (1304.04, 5079.7)],
    "w442960615": [(1330.53, 5080.74), (1330.5, 5081.74), (1330.47, 5082.74), (1330.44, 5083.74), (1330.41, 5084.74), (1330.38, 5085.74), (1330.35, 5086.74), (1330.32, 5087.74), (1330.3, 5088.74), (1330.3, 5088.83)],
    "w442960637": [(1357.46, 5081.69), (1357.44, 5082.69), (1357.42, 5083.69), (1357.4, 5084.69), (1357.38, 5085.69), (1357.36, 5086.69), (1357.34, 5087.69), (1357.32, 5088.69), (1357.3, 5089.69), (1357.21, 5090.69)],
    "w442960650": [(1376.55, 5085.02), (1376.53, 5086.02), (1376.51, 5087.02), (1376.49, 5088.02), (1376.47, 5089.02), (1376.37, 5090.32), (1376.37, 5091.32)],
}

# ---------------------------------------------------------------- clothes lines over the back yards
LINES = [
    ((1234.12, 5009.29), (1229.99, 5006.13)),
    ((1249.05, 5022.99), (1245.11, 5019.59)),
    ((1307.89, 5013.93), (1311.15, 5009.88)),
    ((1282.90, 5027.11), (1278.84, 5023.86)),
    ((1274.09, 5031.12), (1277.35, 5027.07)),
    ((1315.85, 5055.77), (1319.24, 5051.83)),
]
CLOTH = ["#a05248", "#5b7794", "#d9d4c8", "#c9b08a", "#7d8d7a"]         # sun-faded sheets and towels

POLE_H = 2.05                                                           # clothes poles


def _stall(m, x, y, rot, lod, r):
    """One market stall: four legs, a board table, a tilted tarp and crates of produce.
    Local frame: u along the row, v into the depth; the open side faces -v."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    gz = float(ground(x, y))
    P = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, gz + z)
    XY = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    tarp = TARP[r.randrange(len(TARP))]
    if lod == 1:                                                        # far: table box and tarp only
        m.box("wood", P(0, -0.15, 0.85), (2.9, 1.0, 0.08), rot, WOOD[r.randrange(len(WOOD))])
        m.quad("fabric", P(-1.55, -1.40, 2.02), P(1.55, -1.40, 2.02), P(1.55, 1.15, 2.30), P(-1.55, 1.15, 2.30), color=tarp)
        return
    for u in (-1.42, 1.42):                                             # legs: high at the back, low at the front
        for v, h in ((1.08, 2.30), (-1.08, 2.02)):
            m.box("metal_dark", P(u, v, h / 2), (0.07, 0.07, h), rot, LEG)
    m.box("wood", P(0, -0.15, 0.85), (2.9, 1.0, 0.06), rot, WOOD[r.randrange(len(WOOD))])   # table top
    for u in (-1.40, 1.40):
        m.box("wood", P(u, -0.15, 0.41), (0.06, 0.92, 0.82), rot, WOOD[r.randrange(len(WOOD))])
    m.quad("fabric", P(-1.55, -1.40, 2.02), P(1.55, -1.40, 2.02), P(1.55, 1.15, 2.30), P(-1.55, 1.15, 2.30), color=tarp)
    m.wall("fabric", Wall(XY(-1.55, -1.40), XY(1.55, -1.40), gz + 1.76, gz + 2.02), color=tarp)   # valance
    for u in (-0.95, 0.0, 0.95):                                        # open crates of produce on the table
        m.box("plastic", P(u, -0.15, 1.01), (0.62, 0.46, 0.26), rot, PRODUCE[r.randrange(len(PRODUCE))])
        m.box("plastic", P(u, -0.15, 1.15), (0.56, 0.40, 0.04), rot, PRODUCE[r.randrange(len(PRODUCE))])
    for u in (-1.15, 1.15):                                             # empty crates and a barrel at the back corners
        m.box("wood", P(u, 0.78, 0.16), (0.44, 0.34, 0.32), rot, WOOD[r.randrange(len(WOOD))])
    if r.random() < .6:
        m.revolve("metal", [(0.0, 0.0), (0.27, 0.02), (0.30, 0.2), (0.30, 0.62), (0.26, 0.8)], P(-1.15, -0.55, 0.0), 8, "#7c6a54")
    if r.random() < .3:                                                 # a chalked price board on a few
        m.box("wood", P(0.4, -1.30, 1.30), (0.7, 0.04, 0.5), rot, "#3a3d35")
    if r.random() < .25:                                                # the fruit-and-veg fascia on a few
        uv = sign_uv("amenity=marketplace")
        m.quad("sign", P(-1.2, -1.42, 1.60), P(1.2, -1.42, 1.60), P(1.2, -1.42, 1.96), P(-1.2, -1.42, 1.96), uv=uv)


def _paths(m, lod):
    """Worn soil where the garden doors and the kitchen steps wore it: 10 cm above the ground,
    so it shows on the yard and slips under the pavement at the kerb."""
    z = lambda xs, ys: ground(xs, ys) + 0.10
    for i, (bid, pts) in enumerate(sorted(PATHS.items())):
        r = rng(bid, "path")
        m.ribbon("soil", pts, 1.0 + 0.35 * r.random(), z)


def _clothes(m):
    for i, (p, q) in enumerate(LINES):
        r = rng("line", i)
        g1, g2 = float(ground(*p)), float(ground(*q))
        for (px, py), gz in ((p, g1), (q, g2)):
            m.tube("wood", [(px, py, gz - 0.1), (px, py, gz + POLE_H)], 0.05, 6, "#8a6f4d")
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        m.tube("pvc", [(p[0], p[1], g1 + POLE_H), (mx, my, (g1 + g2) / 2 + POLE_H - 0.14), (q[0], q[1], g2 + POLE_H)], 0.012, 4, "#cfc8b8")
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for t in (0.25, 0.5, 0.75):
            if r.random() < .25: continue
            cx, cy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            h = 0.8 + 0.5 * r.random()
            gz = float(ground(cx, cy)) + POLE_H - 0.14 - 0.10
            m.box("fabric", (cx, cy, gz - h / 2), (0.55 + 0.3 * r.random(), 0.03, h), ang, CLOTH[r.randrange(len(CLOTH))])


def build(cell, m, lod):
    if lod > 1: return
    for i, (x, y, rot) in enumerate(STALLS):
        _stall(m, x, y, rot, lod, rng("stall", i))
    _paths(m, lod)
    if lod == 0: _clothes(m)


def place(cell):
    """The furniture the map has no points for: benches on the canal green, bins and bikes
    where people actually leave them, containers at the market service corner, shrubs by the shops."""
    for i, (x, y, rot) in enumerate([(1240.0, 5111.0, -90), (1250.0, 5110.8, -90), (1260.0, 5111.0, -90), (1275.0, 5110.5, -90)]):
        yield "furniture/bench_iron", x, y, ground(x, y), rot + rng("bench", i).uniform(-5, 5), 1.0
    for i, (x, y) in enumerate([(1252.5, 5131.5), (1270.5, 5130.5), (1285.0, 5131.0)]):
        yield "furniture/bin_steel", x, y, ground(x, y), rng("bin", i).uniform(0, 360), 1.0
    yield "furniture/container", 1221.5, 5125.0, ground(1221.5, 5125.0), 2.0, 1.0
    yield "furniture/container_green", 1223.3, 5125.1, ground(1223.3, 5125.1), -3.0, 1.0
    for i, (x, y) in enumerate([(1220.9, 5126.3), (1222.8, 5126.4)]):
        yield "furniture/trashbag", x, y, ground(x, y), rng("bag", i).uniform(0, 360), 0.9 + 0.2 * rng("bag", i).random()
    yield "furniture/bike_rack", 1279.0, 5130.5, ground(1279.0, 5130.5), 4.0, 1.0
    yield "furniture/bike_rack", 1247.0, 5130.8, ground(1247.0, 5130.8), 96.0, 1.0
    for i, (x, y, name, s) in enumerate([(1337.0, 5158.6, "shrub", 0.9), (1341.5, 5158.8, "shrub_b", 0.8),
                                          (1345.5, 5159.5, "shrub", 0.8), (1321.0, 5157.0, "shrub_b", 0.75),
                                          (1276.0, 5131.5, "shrub", 0.85), (1338.5, 5156.0, "shrub", 0.7)]):
        yield "trees/" + name, x, y, ground(x, y), rng("shrub", i).uniform(0, 360), s