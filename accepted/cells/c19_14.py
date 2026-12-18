"""Cell c19_14 (Krasno Selo South, around the Praha/Skobelev junction).

What the generic modules leave empty here is filled: worn gravel/soil paths through the
courtyards, a small paved plaza with a plinth for the Aleksandar Malinov memorial
(D.points memorial, which had no monument), street trees on the boulevard pavements,
courtyard trees, benches, bins, a small playground in the big south yard and a thuja
hedge in front of the clinic. Sizes in metres, every z from ground()."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c19_14"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]

MALINOV = (2074.0, 1299.7)              # D.points memorial at (2075.5,1299.2); plinth stands 1.6 m off on the pavement so it clears the corner of Скобелев 39
PLAZA_R = 3.4                           # paved plaza radius
PLAZA_DZ = 0.16                         # raised slab above yard (0.06) and pavement (0.13)

# worn paths through the yards: (points, width, material, tint)
PATHS = [
    ([(2096, 1262), (2099, 1252), (2102, 1243)], 1.8, "gravel", "#c9c4ba"),
    ([(2155, 1364), (2158, 1372), (2161, 1379)], 1.6, "gravel", "#c9c4ba"),
    ([(2021, 1325), (2024, 1331), (2027, 1337)], 1.5, "soil", None),
    ([(2035, 1212), (2038, 1218), (2041, 1224)], 1.5, "gravel", "#c9c4ba"),
    ([(2160, 1206), (2163, 1211), (2166, 1215)], 1.4, "soil", None),
]

# nominal heights of the tree models used (props/trees NOMINAL)
H = {"lime": 16.2, "lime_b": 14.4, "chestnut": 15.4, "maple": 12.7, "ash_b": 13.0, "fruit": 5.5}
W = {"lime": 9.6, "lime_b": 9.0, "chestnut": 11.0, "maple": 8.6, "ash_b": 9.0, "fruit": 4.6}
STREET_MIX = ("lime", "lime_b", "chestnut", "maple", "ash_b")


def build(cell, m, lod):
    if cell != CELL:
        return
    step = 4 if lod == 0 else 8
    for pts, w, mat, tint in PATHS:
        m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), 0.03, step, tint)
    # Malinov memorial: raised paved plaza, stone plinth, stele
    x, y = MALINOV
    z = ground(x, y)
    m.drape("paving_slab", Point(x, y).buffer(PLAZA_R, 16), PLAZA_DZ, step, "#b6b1a6")
    zz = z + PLAZA_DZ - 0.05                                                   # start 5 cm inside the plaza
    m.box("stone", (x, y, zz + 0.40), (1.7, 1.1, 0.7), 24, "#a5a199")          # plinth
    m.box("stone", (x, y, zz + 1.40), (0.72, 0.42, 1.3), 24, "#b3aea3")        # stele
    m.box("stone", (x, y, zz + 0.77), (1.9, 1.3, 0.06), 24, "#9b968c")         # plinth cap


def _site():
    """surfaces, building buffer and keep-out points for place()."""
    sf = surfaces(CELL)
    hs = shapely.union_all([b.poly().buffer(-0.4) for b in D.in_cell("buildings", CELL)])
    shapely.prepare(hs)
    keep = [(p["x"], p["y"]) for k in ("tram_stop", "bus_stop", "crossing") for p in D.points.get(k, []) if p["cell"] == CELL]
    lamps = [(p["x"], p["y"]) for p in D.points["light_pole"] if p["cell"] == CELL]

    def cls(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return k
        return None

    def ok(x, y, margin=0.0, kinds=("pavement", "grass", "yard", "path_paved", "path_unpaved"), plaza=False):
        if not (X0 + 1.5 < x < X1 - 1.5 and Y0 + 1.5 < y < Y1 - 1.5):
            return None
        if not plaza and math.hypot(x - MALINOV[0], y - MALINOV[1]) < 7.0:
            return None                                                   # keep the memorial plaza and its view open
        if R.in_lane(x, y, margin):
            return None
        if hs.contains(Point(x, y)):
            return None
        if any(math.hypot(x - a, y - b) < 3.0 for a, b in keep):
            return None
        if any(math.hypot(x - a, y - b) < 2.0 for a, b in lamps):
            return None
        k = cls(x, y)
        return k if k in kinds else None

    return cls, ok


def _tree(name, x, y, k, r):
    h = H[name] * r.uniform(0.75, 1.05)
    return "trees/" + name, x, y, ground(x, y) + (0.13 if k == "pavement" else 0.0), r.uniform(0, 360), h / H[name]


def _dz(k):
    """surface height of the class an object stands on (pavement/path 0.13, yard/grass 0.06)."""
    return 0.13 if k in ("pavement", "path_paved") else 0.06


def place(cell):
    if cell != CELL:
        return
    cls, ok = _site()
    r = rng(CELL, "cell")
    kept = []

    def spaced(x, y, d):
        return all(math.hypot(x - a, y - b) >= d for a, b in kept)

    # ---- street trees: thinned 6 m grid over the pavements, 9-12 m apart
    for gx in range(int(X0) + 3, int(X1) - 2, 6):
        for gy in range(int(Y0) + 3, int(Y1) - 2, 6):
            x, y = gx + r.uniform(-1.6, 1.6), gy + r.uniform(-1.6, 1.6)
            k = ok(x, y, 0.0)
            if k != "pavement" or not spaced(x, y, 9.5) or r.random() > 0.55:
                continue
            kept.append((x, y))
            yield _tree(r.choice(STREET_MIX), x, y, k, r)
    # ---- courtyard trees, fewer and further apart, incl. small fruit trees by the walls
    n = 0
    for gx in range(int(X0) + 5, int(X1) - 4, 7):
        for gy in range(int(Y0) + 5, int(Y1) - 4, 7):
            if n >= 18:
                break
            x, y = gx + r.uniform(-2, 2), gy + r.uniform(-2, 2)
            k = ok(x, y, 0.0, kinds=("yard", "grass"))
            if k is None or not spaced(x, y, 13) or r.random() > 0.5:
                continue
            kept.append((x, y)); n += 1
            yield _tree(r.choice(("chestnut", "lime_b", "maple", "fruit", "fruit")), x, y, k, r)
    # ---- benches + bins: by the two tram stops, around the memorial plaza, in the yards
    for (bx, by, rot) in [(2098.6, 1304.6, 100), (2101.2, 1308.0, 280), (2120.6, 1277.6, 100), (2123.2, 1281.0, 280),
                          (2072.6, 1297.4, 40), (2078.4, 1301.0, 220), (2097.0, 1250.5, 90), (2156.5, 1370.5, 20),
                          (2159.5, 1375.5, 200), (2038.5, 1216.5, 300)]:
        k = ok(bx, by, 0.0)
        if k is None:
            continue
        z = ground(bx, by) + _dz(k)
        yield "furniture/bench_iron", bx, by, z, rot, r.uniform(0.95, 1.05)
        yield "furniture/bin_steel", bx + 1.1, by + 0.5, ground(bx, by) + _dz(k), r.uniform(0, 360), 1.0
    # ---- playground in the big south yard
    for name, px, py, rot in [("slide", 2097.5, 1252.5, 0), ("swing", 2100.5, 1253.5, 90),
                              ("climbing_frame", 2101.5, 1249.5, 0), ("spring_rider", 2098.5, 1248.5, 180)]:
        k = ok(px, py, 0.0, kinds=("yard", "grass"))
        if k:
            yield "furniture/" + name, px, py, ground(px, py) + _dz(k), rot, 1.0
    # ---- picnic tables in two yards
    for px, py, rot in [(2156.0, 1370.0, 30), (2159.5, 1376.0, 210), (2037.5, 1219.0, 300)]:
        k = ok(px, py, 0.0, kinds=("yard", "grass"))
        if k:
            yield "furniture/picnic_table", px, py, ground(px, py) + _dz(k), rot, 1.0
    # ---- bollard ring around the memorial plaza
    for i in range(8):
        a = math.radians(i * 45 + 22)
        bx, by = MALINOV[0] + PLAZA_R * math.cos(a), MALINOV[1] + PLAZA_R * math.sin(a)
        if ok(bx, by, -0.2, plaza=True):
            yield "furniture/bollard_stone", bx, by, ground(bx, by) + 0.04, r.uniform(0, 360), 1.0
    # ---- thuja hedge in front of the clinic, shrubs in yard corners
    for i in range(6):
        bx, by = 2061.0 + i * 2.2, 1394.6
        if ok(bx, by, -0.2):
            yield "trees/thuja", bx, by, ground(bx, by) + 0.06, 0.0, r.uniform(0.8, 1.0)
    for px, py in [(2104.5, 1240.5), (2094.0, 1241.0), (2162.0, 1382.0), (2152.0, 1366.0), (2033.0, 1213.0), (2043.0, 1226.0)]:
        k = ok(px, py, -0.2, kinds=("yard", "grass"))
        if k:
            yield "trees/shrub_b", px, py, ground(px, py) + 0.06, r.uniform(0, 360), r.uniform(0.85, 1.1)