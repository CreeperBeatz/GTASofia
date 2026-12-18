"""c44_-22: hotel on бул. Александър Малинов, ММ Бизнес център, offices, garages
and surface parking. The bus stops ("Кино Арена II") and their shelters/signs come
from the map data. Here we add what an office park needs that nobody mapped:
waste-container pens on the service roads behind the ММ център and the hotel, and
bins/benches at the main entrances.

Positions kept off the traffic lanes (checked against the road network).
"""
from ks import ground

# container pens on the service strip between the hotel's south wall (y=-5830)
# and the service road (y=-5845), aligned east-west with the road
CONTAINERS = [
    (7140.0, -5838.5, 0.0), (7141.8, -5838.5, 0.0),
    (7128.0, -5838.0, 0.0), (7129.8, -5838.0, 0.0),
    (7160.0, -5838.0, 0.0), (7161.8, -5838.0, 0.0),
]

# bins near the entrances of the ММ център and the hotel
BINS = [
    (7021.0, -5857.0),   # MM Бизнес център, east entrance
    (7014.0, -5852.0),   # MM Бизнес център, south side
    (7120.0, -5832.5),   # hotel entrance, south side
    (7135.0, -5832.5),   # hotel back of house
]

# benches on the pavement by the hotel / MM forecourt
BENCHES = [
    (7119.0, -5833.0, 270.0),
    (7019.5, -5859.5, 0.0),
]


def build(cell, m, lod):
    """No cell-specific geometry: buildings and the ground modules cover the cell."""
    return


def place(cell):
    for x, y, rot in CONTAINERS:
        yield "furniture/container", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.12, rot, 1.0
