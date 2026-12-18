"""c46_00: kv. Poligona tower row (1982), the brick slab at the south-west corner and the
warehouse row on Petar Protich. Courtyard of worn paths between the towers, benches under
the tree belt, bins and bike racks by the service road; a worn strip in front of the brick
slab. All geometry lod 0 only."""
from shapely.geometry import LineString
from ks import ground

SOIL_TINT = "#9d8d78"          # worn compacted earth: reads on green grass and on the grey bare-ground patches


def _path(m, pts, w=1.4, dz=0.07):
    """worn footpath: a soil ribbon lying a few cm over the grass/bare ground"""
    g = LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1)
    m.drape("soil", g, dz=dz, step=1.0, color=SOIL_TINT)


def _z(x, y):
    return float(ground(x, y)) + 0.06


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- tower courtyard: spine on the south-east side of the service road, then south
    # into the tree belt; the road itself stays clear of the worn dirt
    _path(m, [(7567, -1535.5), (7556, -1526.5), (7545, -1517), (7534, -1507.5),
              (7526, -1500), (7521, -1492), (7519.9, -1485)])
    # branches to the tower entrances (south-west faces)
    _path(m, [(7521, -1492), (7518, -1482), (7515, -1470), (7512, -1458), (7511, -1453.5)], w=1.2)
    _path(m, [(7545, -1517), (7555, -1510), (7563, -1502), (7569, -1495), (7569.5, -1490.5)], w=1.2)
    _path(m, [(7511, -1453.5), (7506, -1446), (7502, -1438), (7499.5, -1432)], w=1.2)
    # a second worn line south through the tree belt
    _path(m, [(7534, -1507.5), (7537, -1525), (7543.6, -1542), (7550, -1552), (7559.9, -1552.3)], w=1.2)
    # ---- in front of the brick slab (w166109690): worn strip in the band between the
    # service road w672150284 (centre line ~4 m away) and the slab's north-west face
    _path(m, [(7421.2, -1597.8), (7431.8, -1587.2), (7442.4, -1576.5), (7453.0, -1566.0)], w=1.6)
    # ---- warehouse row: worn strip along the sheds' north-west face
    _path(m, [(7553.5, -1549.5), (7540, -1563.5), (7527, -1577), (7515, -1589.5), (7513, -1592)], w=1.4)


def place(cell):
    # benches under the tree belt, facing the courtyard paths
    yield "furniture/bench", 7566, -1497, _z(7566, -1497), 50, 1.0
    yield "furniture/bench", 7557, -1485, _z(7557, -1485), 45, 1.0
    yield "furniture/bench", 7513, -1458.5, _z(7513, -1458.5), 45, 1.0
    yield "furniture/bench_iron", 7571, -1517, _z(7571, -1517), 60, 1.0
    # waste: green steel containers at the ends of the row, one steel bin mid
    yield "furniture/container_green", 7577, -1513.5, _z(7577, -1513.5), 115, 1.0
    yield "furniture/container_green", 7522, -1494, _z(7522, -1494), 125, 1.0
    yield "furniture/bin_steel", 7561, -1484, _z(7561, -1484), 110, 1.0
    # bike racks near the spine start and in front of the brick slab
    yield "furniture/bike_rack", 7574, -1512, _z(7574, -1512), 25, 1.0
    yield "furniture/bike_rack", 7463, -1556, _z(7463, -1556), 40, 1.0
    # a bin and a bench in front of the brick slab (in the band road-slab, off the asphalt)
    yield "furniture/bin_steel", 7433.5, -1586, _z(7433.5, -1586), 315, 1.0
    yield "furniture/bench", 7445, -1574, _z(7445, -1574), 135, 1.0