"""c44_-23: Garitage Park (Building 4 + the planned tower on Donka Ushlinova),
Спортна зала "Левски София", the football and basketball courts and the bus stop
"Местност Камбаните". The bus stop sign, crossing and buildings come from the map
data; here we add the sports-area furniture the map does not carry: benches and
bins by the courts and the sports hall, and a bin by the bus stop.
"""
from ks import ground

# benches around the courts (the mapped one stands at 7028.6,-6183.6)
BENCHES = [
    (7016.0, -6186.0, 0.0),     # basketball court, west side looking east
    (7020.5, -6177.0, 250.0),   # between the two pitches
    (7007.0, -6092.0, 90.0),    #Спортна зала Левски, by the entrance
    (7000.0, -6086.0, 0.0),
]

BINS = [
    (7014.0, -6188.5),
    (7018.5, -6178.5),
    (7009.5, -6090.5),
    (7095.5, -6055.5),          # bus stop "Местност Камбаните"
]


def build(cell, m, lod):
    """No cell-specific geometry: buildings and the ground modules cover the cell."""
    return


def place(cell):
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.12, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0
