"""c30_15 — streets and courtyards: worn dirt paths through the block courts, the canal
quay promenade with benches, the south-east garden with a playground, clothes lines,
small fenced garden plots and the café terrace in front of the old cinema.
Everything stands on ground(x, y); paths are draped just above the yard/grass surface."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces

CELL = "c30_15"

PATH_W = 1.4            # worn courtyard path width
PATH_DZ = .09           # above the yard (0.06) / grass (0.06) surface
PAVE_DZ = .10           # paved loop and crosses in the garden, above the grass
BED_DZ = .15            # raised soil beds
SAND_DZ = .08           # playground sand pit
TERR_DZ = .16           # café terrace paving, above the pavement (0.13)
POLE_H = 2.0            # clothes line poles
FENCE_H = 1.1           # low garden plot fence
# worn paths: polyline per court, kept inside the block between the streets
PATHS = [
    [(4262, 1408), (4266, 1424), (4272, 1440), (4268, 1458)],          # SE court, north-south
    [(4300, 1406), (4304, 1424), (4310, 1442), (4306, 1462)],
    [(4332, 1408), (4336, 1428), (4342, 1448), (4338, 1466)],
    [(4272, 1440), (4300, 1444), (4330, 1448)],                        # SE court, across
    [(4240, 1478), (4262, 1492), (4288, 1502), (4316, 1508), (4344, 1504)],   # middle court
    [(4272, 1540), (4288, 1522), (4304, 1508)],
    [(4330, 1540), (4322, 1522), (4316, 1508)],
    [(4240, 1478), (4252, 1462), (4268, 1452)],
    [(4382, 1496), (4388, 1516), (4386, 1540), (4390, 1556)],          # east court
    [(4206, 1452), (4210, 1466), (4207, 1482)],                        # west courts
]
# clothes lines in the courts: (pole a, pole b)
LINES = [((4296, 1424), (4302, 1425)), ((4288, 1494), (4294, 1495)), ((4266, 1558), (4272, 1559))]
# fenced garden plots: (corner x, corner y, size x, size y)
PLOTS = [((4202.5, 1455.5), 3.2, 2.4), ((4278, 1520), 4.5, 3.0), ((4330, 1505), 4.5, 3.0)]
GARDEN = [(4360.6, 1437.9), (4366.3, 1411.7), (4383.5, 1415.4), (4377.8, 1441.5)]   # leisure=garden
PLAY = (4372.0, 1430.0)                                                             # mapped playground point
PLAY_R = 5.5
TERRACE = [(4256.4, 1416.6), (4270.7, 1412.9), (4269.9, 1409.6), (4255.6, 1413.3)]  # cafe terrace on the verge in front of the cinema
SOIL = "#7a6a52"
CLOTH = ["#d8d4c6", "#b7c3cc", "#c9a98c"]


def _drape(m, mat, g, dz, step, color=None):
    if g is None or g.is_empty: return
    for q in shapely.get_parts(g) if g.geom_type.startswith("Multi") else [g]:
        if getattr(q, "geom_type", "") != "Polygon" or q.area < .05: continue
        m.drape(mat, q, dz, step, color)


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard"); grass = sf.get("grass"); pave = sf.get("pavement")
    step = 3.0 if lod == 0 else 8.0
    # ---- worn dirt paths through the courts
    ground_area = shapely.union_all([g for g in (yard, grass, pave) if g is not None])
    for pts in PATHS:
        _drape(m, "soil", LineString(pts).buffer(PATH_W / 2, cap_style=2).intersection(ground_area), PATH_DZ, step)
    if lod: return                                              # lod 1: the paths are enough
    g = Polygon(GARDEN)
    # ---- south-east garden: paved loop, crosses, raised beds
    loop = Polygon(g.buffer(-2.0)).difference(Polygon(g.buffer(-3.2)))
    _drape(m, "paving_slab", loop, PAVE_DZ, 2.0)
    c = g.representative_point()
    for a, b in (((g.bounds[0] + 1, c.y), (g.bounds[2] - 1, c.y)), ((c.x, g.bounds[1] + 1), (c.x, g.bounds[3] - 1))):
        _drape(m, "paving_slab", LineString([a, b]).buffer(.6, cap_style=2).intersection(g), PAVE_DZ, 2.0)
    rr = rng(CELL, "beds")
    inner = Polygon(g.buffer(-4.2))
    for _ in range(5):
        p = inner.representative_point()
        bed = Point(p.x + rr.uniform(-4, 4), p.y + rr.uniform(-4, 4)).buffer(1.0).intersection(inner)
        if bed.is_empty or bed.area < 1: continue
        _drape(m, "soil", bed, BED_DZ, 1.5)
    # ---- playground sand pit
    m.polygon("sand", [(PLAY[0] + PLAY_R * math.cos(a), PLAY[1] + PLAY_R * math.sin(a))
                       for a in [i * math.pi / 14 for i in range(28)]], ground(*PLAY) + SAND_DZ)
    # ---- café terrace in front of the cinema
    _drape(m, "paving_slab", Polygon(TERRACE), TERR_DZ, 2.0)
    # ---- clothes lines: two poles, a wire and a couple of cloths
    for (a, b) in LINES:
        za, zb = ground(*a), ground(*b)
        m.tube("wood", [(a[0], a[1], za), (a[0], a[1], za + POLE_H)], .045, 6)
        m.tube("wood", [(b[0], b[1], zb), (b[0], b[1], zb + POLE_H)], .045, 6)
        m.tube("metal_dark", [(a[0], a[1], za + POLE_H - .05), (b[0], b[1], zb + POLE_H - .05)], .012, 4)
        rr = rng(CELL, "cloth", a[0], a[1])
        for t in (rr.uniform(.2, .4), rr.uniform(.55, .8)):
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t; z = za + (zb - za) * t + POLE_H - .08
            m.quad("fabric", (x, y, z), (x + .75 * (b[1] - a[1]) / 6, y - .75 * (b[0] - a[0]) / 6, z),
                   (x + .7 * (b[1] - a[1]) / 6, y - .7 * (b[0] - a[0]) / 6, z - 1.0), (x, y, z - 1.0),
                   color=rr.choice(CLOTH))
    # ---- small fenced garden plots: posts, two wires, soil inside
    for (o, sx, sy) in PLOTS:
        za = ground(*o)
        corners = [(o[0], o[1]), (o[0] + sx, o[1]), (o[0] + sx, o[1] + sy), (o[0], o[1] + sy)]
        for i in range(4):
            p, q = corners[i], corners[(i + 1) % 4]
            n = max(2, round(math.dist(p, q) / 1.5))
            for k in range(n):
                x = p[0] + (q[0] - p[0]) * k / n; y = p[1] + (q[1] - p[1]) * k / n
                m.tube("wood", [(x, y, za), (x, y, za + FENCE_H)], .04, 5)
            for h in (.45, .85):
                m.tube("metal_dark", [(p[0], p[1], za + h), (q[0], q[1], za + h)], .012, 4)
        _drape(m, "soil", Polygon(corners).buffer(-.15), .12, 1.5)


def place(cell):
    """Benches, bins and the playground set: standing spots chosen off the lanes."""
    sf = surfaces(cell); w = sf.get("water")
    z = lambda x, y, k=.07: ground(x, y) + k
    out = []
    # canal quay, south bank: benches look at the water, bins beside them
    for i, x in enumerate((4226, 4250, 4274, 4298, 4322, 4346, 4370)):
        ln = LineString([(x, 1400), (x, 1600)]).intersection(w)
        if ln.is_empty: continue
        ys = [c[1] for c in (ln.coords if ln.geom_type == "LineString" else sum([list(g.coords) for g in shapely.get_parts(ln)], []))]
        y = min(ys) - 2.3
        out.append(("furniture/bench_iron", x, y, z(x, y), 90.0, 1.0))
        if i % 3 == 1: out.append(("furniture/bin_steel", x + 1.6, y + .3, z(x + 1.6, y + .3), 0.0, 1.0))
    # courtyard benches and bins
    for x, y, rot in ((4299, 1429, 20), (4326, 1452, 160), (4296, 1530, 0), (4258, 1566, 10)):
        out.append(("furniture/bench", x, y, z(x, y), float(rot), 1.0))
    for x, y in ((4276, 1442), (4310, 1506), (4292, 1540)):
        out.append(("furniture/bin_steel", x, y, z(x, y), 0.0, 1.0))
    # south-east garden: shade benches, a fountain and a bin by the loop
    out.append(("furniture/bench_iron", 4368.5, 1424.0, z(4368.5, 1424.0), 65.0, 1.0))
    out.append(("furniture/bench_iron", 4377.0, 1434.0, z(4377.0, 1434.0), 245.0, 1.0))
    out.append(("furniture/drinking_fountain", 4366.0, 1432.0, z(4366.0, 1432.0), 90.0, 1.0))
    out.append(("furniture/bin_steel", 4370.5, 1421.5, z(4370.5, 1421.5), 0.0, 1.0))
    # playground set around the mapped point
    out.append(("furniture/swing", 4370.0, 1428.5, z(4370.0, 1428.5, .09), 10.0, 1.0))
    out.append(("furniture/slide", 4374.5, 1431.0, z(4374.5, 1431.0, .09), 190.0, 1.0))
    out.append(("furniture/climbing_frame", 4371.0, 1433.0, z(4371.0, 1433.0, .09), 90.0, 1.0))
    out.append(("furniture/seesaw", 4373.0, 1426.0, z(4373.0, 1426.0, .09), 20.0, 1.0))
    out.append(("furniture/bench", 4366.5, 1428.0, z(4366.5, 1428.0), 30.0, 1.0))
    # cinema terrace: tables, benches, bike rack
    out.append(("furniture/picnic_table", 4261.0, 1412.6, z(4261.0, 1412.6, .15), 15.0, 1.0))
    out.append(("furniture/picnic_table", 4266.5, 1412.8, z(4266.5, 1412.8, .15), 15.0, 1.0))
    out.append(("furniture/bench", 4259.0, 1414.6, z(4259.0, 1414.6, .15), 105.0, 1.0))
    out.append(("furniture/bench_iron", 4268.5, 1412.0, z(4268.5, 1412.0, .15), 285.0, 1.0))
    out.append(("furniture/bike_rack", 4269.0, 1411.0, z(4269.0, 1411.0, .15), 90.0, 1.0))
    # by the cinema door: a postbox where people wait
    out.append(("furniture/postbox", 4270.2, 1412.2, z(4270.2, 1412.2, .15), 180.0, 1.0))
    # boulevard pavement: a bench where people wait
    out.append(("furniture/bench_iron", 4300.0, 1497.5, z(4300.0, 1497.5, .13), 200.0, 1.0))
    return out