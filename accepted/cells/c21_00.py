"""c21_00: the secure government compound off бул. Черни връх (ДАНС, w362850898) and the
two low government blocks east of it (w362859399/402). The compound has no street life:
a service road loop, footways with steps, permit parking, 71 trees. What is missing is
the human scale - a bollard line between cars and the facade, worn paving at the landings,
a bench and a bin where the footway lands, a few park lamps on the walk corridors."""
from ks import D, ground
from shapely.geometry import Polygon

# named sizes (metres)
PAV_DZ = 0.10            # worn paving sits a hair above the terrain
PAV_STEP = 3.0


def _patch(m, ring, dz=PAV_DZ, mat="paving"):
    m.drape(mat, Polygon(ring), dz, PAV_STEP)


def build(cell, m, lod):
    """Worn paving strips where people actually walk: between the facade and the
    footway at the north and east landings of the compound. Flat (dz < 0.2), so they
    never stand in a traffic lane."""
    # north landing: facade edge at y=-1458, footway w1249868252 just north of it
    _patch(m, [(2424, -1458), (2446, -1458), (2446, -1454), (2424, -1454)])
    # east landing: facade at x=2463, footway w1249868260 turns south of it
    _patch(m, [(2463, -1466), (2468, -1466), (2468, -1458), (2463, -1458)])
    # gravel apron around the little roof hut on the west walk
    _patch(m, [(2409, -1519), (2421, -1519), (2421, -1507), (2409, -1507)], dz=0.03, mat="gravel")


def place(cell):
    y = ground
    # bollard line: keeps service traffic off the facade strip (north side)
    for i, x in enumerate((2426, 2434, 2442, 2450)):
        yield "furniture/bollard", x, -1456.5, y(x, -1456.5), 0.0, 1.0
    # benches on the west walk corridor (footway w1249868253) and east walk (w1249868272)
    yield "furniture/bench", 2416.8, -1478.0, y(2416.8, -1478.0), 0.0, 1.0
    yield "furniture/bench", 2419.8, -1461.0, y(2419.8, -1461.0), 0.0, 1.0
    yield "furniture/bench", 2463.2, -1484.0, y(2463.2, -1484.0), 180.0, 1.0
    # bins where the footways land
    yield "furniture/bin_steel", 2424.5, -1453.0, y(2424.5, -1453.0), 0.0, 1.0
    yield "furniture/bin_steel", 2465.5, -1459.0, y(2465.5, -1459.0), 0.0, 1.0
    yield "furniture/bin_steel", 2461.0, -1506.0, y(2461.0, -1506.0), 0.0, 1.0
    # park lamps on the two walk corridors
    for x, yy in ((2415, -1490), (2421, -1465), (2464, -1470), (2461, -1500)):
        yield "lights/lamp_park", x, yy, y(x, yy), 0.0, 1.0
    # bike racks at the two landings
    yield "furniture/bike_rack", 2455.0, -1460.0, y(2455.0, -1460.0), 90.0, 1.0
    yield "furniture/bike_rack", 2470.0, -1464.0, y(2470.0, -1464.0), 90.0, 1.0