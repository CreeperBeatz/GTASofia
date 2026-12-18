"""c23_01 - Lozenets school and sports ground (OU "Hristo Botev" side, pitches,
grandstand with the Green Deli cafe): the worn paths between the school door,
the yards and the cages, benches for the teachers and the spectators, picnic
tables by the cafe, and the bins that collect after every lesson. Standalone.
"""
import math
import numpy as np
from ks import ground, rng, surfaces
from shapely.geometry import Point

# worn paths: gate gap -> school yard -> tennis cages (round the hall), the
# basketball court link, and the two tracks to the grandstand cafe terrace
PATHS = [
    [(2895.0, -1268.0), (2895.0, -1264.0), (2896.5, -1261.0), (2898.0, -1258.0),
     (2900.0, -1255.0), (2903.0, -1252.5)],                                    # gate gap -> yard
    [(2903.0, -1252.5), (2897.0, -1254.0), (2891.0, -1257.0), (2890.0, -1253.0),
     (2890.0, -1247.0), (2890.0, -1241.0), (2891.0, -1237.0), (2895.0, -1234.0),
     (2901.0, -1232.0), (2904.0, -1226.0)],                                    # yard -> tennis cages
    [(2903.0, -1288.0), (2900.0, -1278.0), (2897.0, -1266.0), (2902.0, -1256.0)],  # basketball -> yard
    [(2908.0, -1300.0), (2913.0, -1306.0), (2916.0, -1308.0)],                 # gate -> grandstand cafe
    [(2917.0, -1308.0), (2920.0, -1306.5), (2923.0, -1305.5), (2926.0, -1305.0)],  # cafe -> east terrace
    [(2840.0, -1260.0), (2848.0, -1262.0), (2852.0, -1264.0)],                 # pavement -> into the wood
]
SOIL = ("#8a7e6a", "#918572", "#857a66", "#988e7a")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06}


def _gz(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def build(cell, m, lod=0):
    if lod > 1:
        return
    for i, s in enumerate(PATHS):
        m.ribbon("soil", s, 1.1 if i < 4 else 0.9,
                 lambda xs, ys: ground(xs, ys) + (0.08, 0.10, 0.08, 0.10, 0.08, 0.10)[i],
                 color=SOIL[i % 4])
    if lod == 1:
        return
    r = rng("c23_01", "yard")
    # a low notice board / litter pair by the basketball court is enough here;
    # the cafes terrace gets a pair of planters (low soil boxes with dry grass)
    for (px, py), w in (((2926.0, -1310.0), 1.2), ((2930.0, -1307.0), 1.0)):
        pz = _gz(px, py)
        m.box("concrete", (px, py, pz + 0.18), (w, w, 0.36), rot=0.0, color="#9a948a")
        m.polygon("grass_dry", [(px - w / 2 + .08, py - w / 2 + .08), (px + w / 2 - .08, py - w / 2 + .08),
                                (px + w / 2 - .08, py + w / 2 - .08), (px - w / 2 + .08, py + w / 2 - .08)],
                  pz + 0.37, color="#9a9166")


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
    out = []
    for x, y, rot in [(2906.0, -1288.0, 0), (2899.0, -1252.0, 90), (2912.0, -1307.0, 300),
                      (2926.0, -1312.0, 120), (2902.0, -1224.0, 0)]:
        if z(x, y) is not None:
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y, rot in [(2927.0, -1307.5, 20), (2922.5, -1305.5, 110)]:
        if z(x, y) is not None:
            out.append(("furniture/picnic_table", x, y, z(x, y), rot, 1.0))
    for x, y in [(2905.0, -1250.0)]:
        if z(x, y) is not None:
            out.append(("furniture/bike_rack", x, y, z(x, y), 0.0, 1.0))
    for x, y in [(2908.0, -1290.0), (2928.0, -1310.0)]:
        if z(x, y) is not None:
            out.append(("furniture/bin_steel", x, y, z(x, y), 0.0, 1.0))
    return out