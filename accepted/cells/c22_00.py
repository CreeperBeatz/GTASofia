"""c22_00: the park between бул. Черни връх and the two four-storey government blocks
(w362859400/401). 219 trees, mown grass, one footway and two service roads - but nothing
for a person to do there. Adds the small park furniture the photo-real city needs:
benches and bins along the footway, park lamps on the walk, benches under the trees by
the government buildings, and worn dirt desire-lines where the grass is stepped over."""
from ks import ground
from shapely.geometry import Polygon

SOIL_DZ = 0.02           # worn dirt: a few cm above the terrain
SOIL_STEP = 3.0
BENCH_S = 5.5            # bench distance south of the footway centre line, m
LAMP_S = 1.5             # lamp distance from the footway centre line, m


def _soil(m, ring):
    m.drape("soil", Polygon(ring), SOIL_DZ, SOIL_STEP)


def build(cell, m, lod):
    """Desire-lines: footway -> park, footway -> government doors, and the bench grove."""
    # south from the footway into the open park
    _soil(m, [(2769.2, -1418), (2770.8, -1418), (2778.8, -1436), (2777.2, -1436)])
    # west towards the two government blocks
    _soil(m, [(2754, -1414), (2755, -1412), (2653, -1471), (2652, -1473)])
    # the bench grove south of the footway
    _soil(m, [(2776, -1421), (2784, -1421), (2784, -1427), (2776, -1427)])


def place(cell):
    g = ground
    # benches in the grove, facing back at the footway / park
    yield "furniture/bench", 2760.0, -1416.5, g(2760.0, -1416.5), 180.0, 1.0
    yield "furniture/bench", 2780.0, -1423.5, g(2780.0, -1423.5), 180.0, 1.0
    yield "furniture/bench", 2795.0, -1425.5, g(2795.0, -1425.5), 180.0, 1.0
    # bins at the footway ends and by the government door
    yield "furniture/bin_steel", 2762.0, -1417.5, g(2762.0, -1417.5), 0.0, 1.0
    yield "furniture/bin_steel", 2790.0, -1421.0, g(2790.0, -1421.0), 0.0, 1.0
    yield "furniture/bin_steel", 2648.0, -1490.0, g(2648.0, -1490.0), 0.0, 1.0
    # benches under the trees beside the government blocks, facing them
    yield "furniture/bench", 2650.0, -1500.0, g(2650.0, -1500.0), 180.0, 1.0
    yield "furniture/bench", 2650.0, -1478.0, g(2650.0, -1478.0), 180.0, 1.0
    yield "furniture/bench", 2630.0, -1560.0, g(2630.0, -1560.0), 180.0, 1.0
    # park lamps along the footway
    for x, yy in ((2756, -1412.5), (2776, -1418.5), (2794, -1421.5)):
        yield "lights/lamp_park", x, yy, g(x, yy), 0.0, 1.0