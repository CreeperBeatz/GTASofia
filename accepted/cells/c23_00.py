"""c23_00: the hospital edge - "Аджибадем Сити Клиник УМБАЛ Токуда" (w256026256) with its
parking and the service road, Люба Величкова crossing the south, the two sheds and the
 Вапцаров 43 office. Within this cell only the south-east corner of the hospital stands:
the paved plaza along its facade, a bollard line between the hospital service road and
the plaza, benches and bins for the staff and visitors, park lamps at the plaza edge."""
from ks import ground
from shapely.geometry import Polygon

PLAZA_DZ = 0.12          # paved plaza a hand's breadth above the terrain
PLAZA_STEP = 3.0
FACADE = [(2960.2, -1405.2), (2973.4, -1458.0), (2978.4, -1477.6)]   # hospital SE facade in-cell
OUT = (-0.96, -0.27)     # outward normal of that facade (south-west)
PLAZA_W = 4.5
PLAZA_COL = "#a9a49a"    # dusty warm-grey paving, not the bright cream the raw tile gives


def build(cell, m, lod):
    """Paved plaza strip along the hospital facade, from the cell edge to the service road."""
    o = [(x + OUT[0] * PLAZA_W, y + OUT[1] * PLAZA_W) for x, y in FACADE]
    m.drape("paving", Polygon(FACADE + o[::-1]), PLAZA_DZ, PLAZA_STEP, color=PLAZA_COL)


def place(cell):
    g = ground
    # benches on the plaza, back to the wall, looking at the parking
    for x, yy in ((2957.8, -1405.9), (2965.2, -1435.5), (2971.0, -1458.7)):
        yield "furniture/bench", x, yy, g(x, yy) + PLAZA_DZ, 196.0, 1.0
    # bins beside the benches, on the plaza, clear of the entrance notches
    yield "furniture/bin_steel", 2956.2, -1409.0, g(2956.2, -1409.0) + PLAZA_DZ, 0.0, 1.0
    yield "furniture/bin_steel", 2965.5, -1460.5, g(2965.5, -1460.5) + PLAZA_DZ, 0.0, 1.0
    # bike rack at the north end of the plaza, by the cell edge
    yield "furniture/bike_rack", 2956.5, -1403.0, g(2956.5, -1403.0), 100.0, 1.0
    # bollard line: west edge of the plaza against the hospital service road
    for x, yy in ((2960.5, -1418.7), (2964.5, -1434.7), (2968.5, -1450.7), (2972.5, -1466.7)):
        yield "furniture/bollard", x, yy, g(x, yy), 0.0, 1.0
    # park lamps on the plaza, between the benches
    yield "lights/lamp_park", 2962.0, -1425.0, g(2962.0, -1425.0) + PLAZA_DZ, 0.0, 1.0
    yield "lights/lamp_park", 2972.0, -1470.0, g(2972.0, -1470.0) + PLAZA_DZ, 0.0, 1.0