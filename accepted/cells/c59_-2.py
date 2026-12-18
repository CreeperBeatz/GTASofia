"""c59_-2: the school yard off Мюнхен street. The map leaves the yard empty:
a post-and-rail fence around the lawn strip between the street and the two
school wings, gates where the paths cross, worn paths from the street pavement
to the school doors, a playground of sand and steel on the lawn in front of
the low wing, benches and bins along the paths, trees along the west edge."""
import math
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.06, "bare": 0.06}

SAND = sbox(10051.0, -1926.5, 10064.0, -1919.5)   # playground sand in front of the low wing


def z_at(x, y, sf):
    if SAND.contains(Point(x, y)):
        return float(ground(x, y)) + 0.075
    for c, d in _DZ.items():
        g = sf.get(c)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + d
    return float(ground(x, y)) + 0.06


def worn(m, pts, w, mat="soil", dz=0.085):
    """A dirt footpath people actually take: a soft-edged strip draped on the terrain."""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, line, dz, 3.0, color="#a89a86")


def fence_run(m, a, b):
    """Post-and-rail school fence: concrete posts every 2.5 m, three steel rails."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    if L < 1.2:
        return
    n = max(1, int(L // 2.5))
    for i in range(n + 1):
        x, y = a[0] + dx * i / n, a[1] + dy * i / n
        m.box("concrete", (x, y, float(ground(x, y)) + 0.6), (0.1, 0.1, 1.3), color="#b2aea5")
    for hgt in (0.4, 0.85, 1.3):
        m.tube("metal", [(a[0], a[1], float(ground(*a)) + hgt), (b[0], b[1], float(ground(*b)) + hgt)], 0.022, sides=4, color="#666c72")


def fence(m, pts):
    for a, b in zip(pts, pts[1:]):
        fence_run(m, a, b)


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- the fence: street side, west edge, the two wings, the school front ----
    # gates left open: main gate at x 10020..10026, passage between the wings
    # at x 10042..10044, school-door gap at x 10024.5..10027.5
    fence(m, [(10001, -1897.3), (10013.5, -1901.2)])                       # street side, west end
    fence(m, [(10013.5, -1901.2), (10013.5, -1930.0)])                     # west edge
    fence(m, [(10013.5, -1901.2), (10020.0, -1904.2)])                     # street side, to the gate
    fence(m, [(10026.0, -1906.2), (10050.0, -1914.6), (10074.0, -1922.9),
              (10077.0, -1926.5), (10077.0, -1928.5)])                     # street side, past the gate
    fence(m, [(10077.0, -1928.5), (10076.5, -1928.3), (10044.5, -1928.3)]) # along the low wing
    fence(m, [(10042.5, -1928.8), (10042.0, -1931.2)])                     # wing-west return
    fence(m, [(10042.0, -1931.4), (10027.5, -1931.5)])                     # school front, east of the door
    fence(m, [(10024.5, -1931.5), (10016.5, -1931.5)])                     # school front, west of the door
    fence(m, [(10016.5, -1931.5), (10013.5, -1930.0)])                     # corner to the west edge
    # ---- worn paths: street pavement -> main gate -> school door ----
    worn(m, [(10024.0, -1903.8), (10024.5, -1908.0), (10026.0, -1916.0), (10026.0, -1931.0)], 2.0)
    # branch to the playground and on to the low-wing door
    worn(m, [(10026.0, -1916.0), (10038.0, -1921.0), (10050.5, -1923.5)], 1.6)
    worn(m, [(10050.5, -1924.5), (10056.0, -1926.5), (10060.0, -1928.2)], 1.4)
    # path along the fence to the east corner
    worn(m, [(10038.0, -1921.0), (10052.0, -1920.5), (10066.0, -1923.0), (10074.0, -1927.0)], 1.4)
    # ---- playground sand with a low concrete kerb ----
    m.drape("sand", SAND, 0.075, 3.0, color="#ddd8cf")
    for (a, b) in (((10051, -1926.5), (10064, -1926.5)), ((10051, -1919.5), (10064, -1919.5)),
                   ((10051, -1926.5), (10051, -1919.5)), ((10064, -1926.5), (10064, -1919.5))):
        m.tube("concrete", [(a[0], a[1], float(ground(*a)) + 0.10), (b[0], b[1], float(ground(*b)) + 0.10)], 0.08, sides=4, color="#b5b1a8")


def place(cell):
    sf = surfaces(cell)

    def free(x, y):
        return R.push_out(x, y) or (x, y)
    # playground steel standing on the sand
    for nm, x, y, rot in (("swing", 10055.0, -1923.5, 90), ("slide", 10061.0, -1924.0, 180),
                          ("climbing_frame", 10058.0, -1925.5, 0), ("spring_rider", 10062.5, -1921.5, 90)):
        x, y = free(x, y)
        yield "furniture/" + nm, x, y, z_at(x, y, sf), rot, 1.0
    # benches facing the playground and along the main path
    for nm, x, y, rot in (("bench_iron", 10048.0, -1927.0, 60), ("bench", 10046.0, -1928.0, 60),
                          ("bench", 10024.0, -1922.0, 170), ("bench_iron", 10030.0, -1931.3, 180)):
        x, y = free(x, y)
        yield "furniture/" + nm, x, y, z_at(x, y, sf), rot, 1.0
    # bins at the gates, by the school door and by the wing door
    for x, y in ((10022.5, -1908.5), (10029.5, -1930.9), (10066.0, -1927.0), (10074.5, -1925.5)):
        x, y = free(x, y)
        yield "furniture/bin_steel", x, y, z_at(x, y, sf), 0.0, 1.0
    # trees along the west edge, outside the fence, where the map left grass
    for nm, x, y, sc, rot in (("thuja", 10006.0, -1927.0, 0.9, 0), ("shrub", 10007.0, -1919.0, 0.8, 40),
                              ("thuja", 10006.0, -1911.0, 0.9, 0), ("shrub_b", 10008.0, -1903.5, 0.8, 0),
                              ("shrub", 10018.0, -1907.5, 0.7, 90), ("shrub", 10011.0, -1922.0, 0.8, 0)):
        x, y = free(x, y)
        yield "trees/" + nm, x, y, float(ground(x, y)) + 0.06, rot, sc