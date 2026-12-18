"""c22_02 - Lozenets SW panel estate (blk. 1..36): the lived-in half of a Sofia
panel estate. What the maps do not carry: worn dirt paths from every stairwell
door across the grass to the footway, clotheslines in the courtyards, small
wire-fenced garden plots at the foot of the blocks, and the benches / bike
racks / bins that belong at the entrances. Colours are sun-faded; every path
and post follows the terrain. Standalone: no imports from other cell files.
"""
import math
import numpy as np
from ks import ground, rng, surfaces
from shapely.geometry import Point

# stairwell doors as (x, y, outward normal x, y), measured off the map rings
DOORS = [
    (2638.7, -1174.0, 1.0, -0.07), (2630.4, -1167.1, 1.0, -0.06),
    (2617.8, -1155.0, 1.0, -0.06), (2599.4, -1139.1, 1.0, -0.06),
    (2674.8, -1140.0, -1.0, 0.08), (2676.2, -1121.1, -1.0, 0.08),
    (2673.3, -1160.2, -1.0, 0.08),
    (2726.8, -1094.9, 0.08, 1.0), (2708.1, -1093.5, 0.08, 1.0),
    (2745.0, -1096.3, 0.08, 1.0),
    (2684.1, -1053.0, -1.0, 0.05),
    (2738.0, -1030.7, 0.06, 1.0), (2716.6, -1029.4, 0.06, 1.0),
    (2757.3, -1031.9, 0.06, 1.0),
    (2786.5, -1038.9, -1.0, 0.07), (2787.9, -1018.6, -1.0, 0.07),
    (2763.3, -1160.4, 0.01, 1.0), (2763.5, -1181.7, -0.01, -1.0),
    (2722.2, -1175.6, -0.39, 0.92),
]
# worn paths that tie several doors into one strip along a block face
STRIPS = [
    [(2673.3, -1160.2), (2670.5, -1150.0), (2672.0, -1140.0), (2673.0, -1130.0), (2676.2, -1121.1)],
    [(2708.1, -1090.0), (2726.8, -1091.5), (2745.0, -1093.0)],
    [(2716.6, -1026.0), (2738.0, -1027.5), (2757.3, -1028.5)],
    [(2783.0, -1038.9), (2784.0, -1028.0), (2784.5, -1018.6)],
]
SOIL = ("#8a7e6a", "#918572", "#857a66", "#988e7a")     # sun-faded trodden earth, grey-tan
POST = "#8a8d90"                                       # galvanised clothesline post
WIRE = "#565a5d"
WOOD = "#8b765e"
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06}


def _gz(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _stubs(m, r):
    """one trodden strip per stairwell door, bent a little towards the footway"""
    for i, (x, y, nx, ny) in enumerate(DOORS):
        tx, ty = -ny, nx                       # tangent along the facade
        L = r.uniform(4.0, 7.5)
        bend = r.uniform(-0.5, 0.5)
        p1 = (x + nx * 1.6, y + ny * 1.6)
        p2 = (x + nx * (1.6 + L * .55) + tx * bend, y + ny * (1.6 + L * .55) + ty * bend)
        p3 = (x + nx * (1.6 + L) + tx * (bend + r.uniform(-.8, .8)), y + ny * (1.6 + L) + ty * (bend + r.uniform(-.8, .8)))
        m.ribbon("soil", [p1, p2, p3], r.uniform(0.9, 1.2),
                 lambda xs, ys: ground(xs, ys) + 0.08, color=SOIL[i % 4])


def _clothesline(m, r, a, b):
    """two steel posts, three sagging wires, a couple of hung cloths"""
    za, zb = _gz(*a), _gz(*b)
    for (px, py), pz in ((a, za), (b, zb)):
        m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + 1.9)], 0.04, 6, POST)
    for k, h in enumerate((1.75, 1.45, 1.15)):
        pts = []
        for t in np.linspace(0, 1, 9):
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + h - math.sin(math.pi * t) * r.uniform(.10, .16)
            pts.append((x, y, z))
        m.tube("metal", pts, 0.008, 4, WIRE)
    if r.random() < .8:                                   # one or two cloths
        for t in (r.uniform(.25, .4), r.uniform(.6, .75)):
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + 1.45 - math.sin(math.pi * t) * .13
            w, h = r.uniform(.45, .65), r.uniform(.6, .9)
            col = r.choice(("#a8b0b2", "#b5ad9e", "#9ba3a7", "#b0a494"))
            m.quad("fabric", (x - w / 2, y, z), (x - w / 2, y, z - h), (x + w / 2, y, z - h), (x + w / 2, y, z), col)
            m.quad("fabric", (x + w / 2, y + .004, z), (x + w / 2, y + .004, z - h), (x - w / 2, y + .004, z - h), (x - w / 2, y + .004, z), col)


def _plot(m, r, x0, y0, x1, y1):
    """small wire-fenced garden plot: wood posts, three wire runs, gate gap north"""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    zm = [ _gz(px, py) for px, py in c ]
    gate = (x0 + x1) / 2
    runs = [((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
            ((x1, y1), (gate + .6, y1)), ((gate - .6, y1), (x0, y1))]
    for (p, q), (zp, zq) in zip(runs, [(zm[0], zm[3]), (zm[3], zm[2]), (zm[2], zm[1]), (zm[3], zm[3]), (zm[3], zm[0])]):
        for h in (0.25, 0.55, 0.85):
            n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 2.0))
            pts = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, zp + (zq - zp) * t + h) for t in np.linspace(0, 1, n + 1)]
            m.tube("metal", pts, 0.012, 4, WIRE)
    posts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (gate - .6, y1), (gate + .6, y1), ((x0 + x1) / 2, y0)]
    for px, py in posts:
        pz = _gz(px, py)
        m.tube("wood", [(px, py, pz - 0.05), (px, py, pz + 1.0)], 0.05, 5, WOOD)
    m.polygon("soil", [(x0 + .12, y0 + .12), (x1 - .12, y0 + .12), (x1 - .12, y1 - .12), (x0 + .12, y1 - .12)],
              lambda xs, ys: ground(xs, ys) + 0.09, color="#6a5c46")


def build(cell, m, lod=0):
    if lod > 1:
        return
    r = rng("c22_02", "paths")
    _stubs(m, r)
    for i, s in enumerate(STRIPS):
        m.ribbon("soil", s, 1.15, lambda xs, ys: ground(xs, ys) + 0.105, color=SOIL[(i + 2) % 4])
    if lod == 1:
        return
    r = rng("c22_02", "yard")
    _clothesline(m, r, (2694.0, -1121.0), (2702.0, -1121.0))
    _clothesline(m, r, (2745.0, -1115.0), (2753.0, -1115.0))
    _plot(m, r, 2747.5, -1193.5, 2752.5, -1190.0)
    _plot(m, r, 2754.5, -1194.5, 2759.5, -1191.0)
    _plot(m, r, 2648.0, -1145.5, 2653.0, -1142.0)


def place(cell):
    sf = surfaces(cell)
    def z(x, y):
        for k in ("building", "carriageway", "water", "cut", "tram_bed"):
            g = sf.get(k)
            if g is not None and g.covers(Point(x, y)):
                return None
        for k, g in sf.items():
            if g is not None and g.covers(Point(x, y)):
                return _gz(x, y, DZ.get(k, 0.0))
        return _gz(x, y, 0.06)
    def ok(x, y):
        return z(x, y) is not None
    out = []
    # benches face away from the block they serve
    for x, y, rot in [(2670.5, -1141.5, 175), (2672.0, -1123.0, 175), (2669.0, -1159.0, 175),
                      (2727.5, -1091.0, 85), (2737.5, -1027.0, 86), (2783.0, -1028.0, 176),
                      (2760.0, -1185.5, 270), (2719.5, -1172.5, 113)]:
        if ok(x, y):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(2723.0, -1173.0), (2710.0, -1090.5), (2668.5, -1119.5)]:
        if ok(x, y):
            out.append(("furniture/bike_rack", x, y, z(x, y), 0.0, 1.0))
    for x, y in [(2669.0, -1143.0), (2669.5, -1124.0), (2728.5, -1093.0), (2762.0, -1184.0), (2718.0, -1177.5)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0.0, 1.0))
    if ok(2698.0, -1112.0):
        out.append(("furniture/picnic_table", 2698.0, -1112.0, z(2698.0, -1112.0), 20.0, 1.0))
    return out