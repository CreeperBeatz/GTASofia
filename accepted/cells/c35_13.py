"""c35_13 - Geo Milev towers, Sitnyakovo corner and the Golash/Kochani small streets.

What the map data leaves empty, filled here:
  - worn dirt footpaths through the tower yards (bl. 1-3), to the entrances, the car
    park and the pavement of Novoootkrита / Kochani;
  - the mapped playground at (5309, 1195): sand pad, sets, bench, bin;
  - bench / bin / waste-container groups by the tower entrances;
  - clothes lines in the co-op courtyards behind Golash 13-17 and Kochani;
  - a short path and a bench in the park strip by the boulevard.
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

    # ---- tower yards: worn paths between the three entrances, the car park, the streets
    if lod < 2:
        for pts in (
            [(5348, 1006), (5340, 1020), (5332, 1035)],            # bl.3 -> middle of the yard
            [(5332, 1035), (5328, 1046), (5326, 1055)],            # -> bl.1 north side
            [(5326, 1055), (5332, 1063), (5345, 1070), (5350, 1074)],   # -> bl.2 south-west
            [(5326, 1055), (5318, 1062), (5312, 1070)],            # -> pavement / car park
            [(5332, 1063), (5330, 1075), (5328, 1085)],            # -> car park north
            [(5372, 1088), (5382, 1092), (5390, 1096)],            # bl.2 east -> Kochani 9
            [(5309, 1191), (5307, 1181), (5301, 1173)],            # playground -> street
            [(5337, 1157), (5333, 1163), (5331, 1170)],            # Golash 13 door -> path
            [(5210, 1122), (5214, 1130), (5216, 1138)],            # park strip cross path
        ):
            _wpath(m, ok, pts, step=step)

    if lod == 0:
        r = rng(cell, "pg")
        _pad(m, ok, 5309, 1195, 5.2)                              # playground sand
        # clothes lines: endpoints verified on open ground, clear of lanes and walls
        _clothes(m, (5345, 1152), (5347.4, 1157.5), r)            # Golash co-op court
        _clothes(m, (5350, 1177), (5354, 1187), r)
        _clothes(m, (5338, 1130), (5344.1, 1132.5), r)
        _clothes(m, (5360, 1100), (5369, 1101), r)                # Kochani court


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, v in DZ.items():
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return float(ground(x, y)) + v
        return float(ground(x, y)) + .06

    # tower yards: benches by the paths, bins and container groups by the entrances
    for x, y, rot, name in (
        (5331, 1044, 160, "bench_iron"), (5337, 1066, 70, "bench"),
        (5329, 1059, 0, "bin_steel"), (5349, 1071, 0, "bin_steel"),
        (5323, 1061, 25, "container"), (5353, 1067, 110, "container"),
        (5324, 1062, 25, "trashbag"),
        # Golash court
        (5336, 1158, 200, "bench"), (5340, 1157, 0, "bin_steel"), (5339, 1156, 0, "trashbag"),
        # park strip by the boulevard
        (5212, 1131, 90, "bench_iron"), (5211, 1128, 0, "bin_steel"),
    ):
        yield "furniture/" + name, x, y, z(x, y), rot, 1.0

    # ---- the mapped playground: sets on the sand, bench and bin at its edge
    r = rng(cell, "pgset")
    for name, x, y, rot in (
        ("swing", 5306.5, 1193.5, 20 + r.uniform(-15, 15)),
        ("slide", 5312, 1197, 200 + r.uniform(-15, 15)),
        ("climbing_frame", 5309.5, 1198.5, 90 + r.uniform(-15, 15)),
        ("seesaw", 5312.5, 1192, 120 + r.uniform(-15, 15)),
    ):
        yield "furniture/" + name, x, y, float(ground(x, y)) + .08, rot, 1.0
    yield "furniture/bench", 5304.5, 1190, z(5304.5, 1190), 300, 1.0
    yield "furniture/bin_steel", 5305.5, 1191.5, z(5305.5, 1191.5), 0, 1.0