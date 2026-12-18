"""c45_01: street Gen. Yordan Venedikov: DXC IT office (9 fl), new 4-fl "Tech Park Home",
old village houses, warehouses and the big field with the old tree grove to the south.
Worn dirt paths from the houses to the street and into the grove, a bench under the big
trees, bins by the office entrance, one small fenced yard with a clothes line."""
import math
from shapely.geometry import LineString
from ks import ground

SOIL_TINT = "#9d8d78"          # worn compacted earth: reads on green grass and on the grey bare-ground patches


def _path(m, pts, w=1.4, dz=0.07):
    """worn footpath: a soil ribbon lying a few cm over the grass/bare ground"""
    g = LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1)
    m.drape("soil", g, dz=dz, step=1.0, color=SOIL_TINT)


def _z(x, y):
    return float(ground(x, y)) + 0.06


def _fence(m, pts, h=1.05):
    """low wire fence: wooden posts ~2.4 m apart, three thin wires"""
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        n = max(1, int(L / 2.4))
        for i in range(n + 1):
            x = a[0] + dx * i / n
            y = a[1] + dy * i / n
            z = float(ground(x, y))
            m.box("wood", (x, y, z + h / 2), (0.08, 0.08, h), color="#8a7a5e")
        for hz in (0.45, 0.8, 1.05):
            m.tube("metal_dark", [(a[0], a[1], float(ground(*a)) + hz), (b[0], b[1], float(ground(*b)) + hz)], 0.008, 4)


def build(cell, m, lod):
    if lod > 0:
        return
    # house m2724718778: short link to the street, then around DXC's east side into the grove
    _path(m, [(7243.3, -1219.0), (7238.5, -1222.5)])
    _path(m, [(7247, -1230.5), (7251, -1236), (7252.5, -1248), (7253.5, -1262),
              (7255.5, -1278), (7257.6, -1290.3), (7250, -1300), (7240, -1310)])
    # the grove: a T under the big trees
    _path(m, [(7240, -1310), (7228, -1306), (7216, -1308), (7206.8, -1297.2)])
    _path(m, [(7240, -1310), (7233.2, -1318), (7225.3, -1323.1), (7216.1, -1331.3), (7216.5, -1350)])
    _path(m, [(7250, -1300), (7257.7, -1305.1), (7265.3, -1297.4)])
    # DXC office: worn stub from the street to the north-west face
    _path(m, [(7214.5, -1247), (7216.5, -1248.3)])
    # Tech Park Home: stub from the open ground to its west face
    _path(m, [(7256.5, -1217), (7263, -1214.5)])
    # the house's small yard between it, the DXC east face and the street: low wire fence
    _fence(m, [(7238, -1226), (7245, -1231), (7241.5, -1232.5), (7234, -1228), (7238, -1226)])
    # clothes line in the yard: two posts and a wire between them
    za, zb = float(ground(7237, -1229)), float(ground(7241, -1232))
    m.box("wood", (7237, -1229, za + 0.9), (0.07, 0.07, 1.8), color="#8a7a5e")
    m.box("wood", (7241, -1232, zb + 0.9), (0.07, 0.07, 1.8), color="#8a7a5e")
    m.tube("metal_dark", [(7237, -1229, za + 1.75), (7241, -1232, zb + 1.75)], 0.006, 4)


def place(cell):
    # bench at the grove edge under the big trees, bins by the entrances
    yield "furniture/bench", 7231, -1300.8, _z(7231, -1300.8), 130, 1.0
    yield "furniture/bin_steel", 7215.8, -1246.8, _z(7215.8, -1246.8), 60, 1.0
    yield "furniture/bin_steel", 7241, -1221.5, _z(7241, -1221.5), 90, 1.0
    yield "furniture/container_green", 7258, -1210, _z(7258, -1210), 20, 1.0