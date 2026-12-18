"""c44_-21: Бизнес Парк София 7/8/9, the lake "Езеро Бизнес Парк" and the parking
building. The map data already places the mapped benches, statues, fountains and
two lamps; here we finish the promenade: a ring of park lanterns around the water,
benches and bins on the south and east shore (the mapped ones are all on the north
side), and bike racks by the BP entrances.

All positions are hand-checked against the path layout; nothing stands in a lane
or inside a building. Deterministic, no randomness needed.
"""
from ks import ground

# lake shoreline + 8 m promenade ring, sampled every ~30 deg, east part beyond
# the cell edge dropped
LAMP_RING = [
    (7194.0, -5682.0),   # NE, pulled back from the cell edge
    (7178.0, -5681.0),   # N
    (7160.0, -5670.0),   # N plaza between lake and parking building
    (7130.0, -5669.0),   # N shore
    (7097.0, -5689.5),   # NW, by the "Хоризонт на Събитията" statue
    (7140.0, -5717.0),   # W shore
    (7156.0, -5723.0),   # SW shore
    (7159.0, -5753.0),   # S shore
    (7182.0, -5754.0),   # SE shore
]

# benches on the shore the map data does not cover: face the water
BENCHES = [
    (7162.0, -5751.5, 90.0),    # south shore, looking north over the water
    (7176.0, -5752.5, 90.0),
    (7190.0, -5744.0, 160.0),   # SE corner
    (7194.0, -5728.0, 180.0),   # east shore, looking west
    (7193.0, -5712.0, 180.0),
]

BINS = [
    (7161.0, -5750.0),
    (7177.5, -5751.0),
    (7192.0, -5742.0),
    (7192.5, -5714.0),
]

BIKE = [
    (7043.0, -5650.5, 0.0),     # BP8 entrance, by the mapped ATM
    (7184.5, -5650.5, 90.0),    # BP9 / parking building entrance, by the ATM
]


def build(cell, m, lod):
    """No cell-specific geometry: buildings and the ground modules cover the cell."""
    return


def place(cell):
    for x, y in LAMP_RING:
        yield "lights/lamp_park", x, y, ground(x, y) + 0.06, 0.0, 1.0
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.12, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0
    for x, y, rot in BIKE:
        yield "furniture/bike_rack", x, y, ground(x, y) + 0.12, rot, 1.0
