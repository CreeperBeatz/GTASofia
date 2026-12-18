"""c02_27 (Lyulin 10, towers 143-146 and the Orion/Peugeot row): the courtyards between
the towers get small paved seats with benches and bike racks on concrete pads, the way
the yards between the Lyulin blocks actually look. The service spine, the parking and
the shelters are already drawn by the ground and props modules."""
from shapely.geometry import Polygon
from ks import D, ground

# bench / bike-rack clusters: [centre x, centre y, pad size x, pad size y, rot]
CLUSTERS = [
    (-1254.5, 3954.0, 6.0, 5.5),      # south-east corner of bl.143
    (-1269.0, 3929.7, 5.0, 3.5),      # between bl.144 and bl.143
    (-1326.7, 3903.6, 6.0, 5.0),      # south-west of bl.145
    (-1362.6, 3868.4, 6.0, 5.0),      # south-east of bl.146
]
# (prop, x, y, rot) standing on the pads above
ITEMS = [
    ("furniture/bench", -1254.2, 3955.4, 130.0),
    ("furniture/bench", -1252.6, 3952.0, 180.0),
    ("furniture/bike_rack", -1256.0, 3951.5, 0.0),
    ("furniture/bench", -1271.0, 3929.7, 90.0),
    ("furniture/bench", -1324.7, 3905.6, 45.0),
    ("furniture/bike_rack", -1328.7, 3901.6, 90.0),
    ("furniture/bench", -1364.6, 3866.4, 90.0),
    ("furniture/bench", -1360.6, 3870.4, 135.0),
]


def build(cell, m, lod):
    # concrete seat pads under every cluster, draped on the sloping ground
    for cx, cy, sx, sy in CLUSTERS:
        ring = [(cx - sx / 2, cy - sy / 2), (cx + sx / 2, cy - sy / 2),
                (cx + sx / 2, cy + sy / 2), (cx - sx / 2, cy + sy / 2)]
        m.drape("paving", Polygon(ring), 0.13, 4)      # paving texture as-is; a tint multiplies it brown


def place(cell):
    for name, x, y, rot in ITEMS:
        yield name, x, y, float(ground(x, y)) + 0.13, rot, 1.0