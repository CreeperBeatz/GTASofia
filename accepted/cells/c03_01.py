"""c03_01 — Бъкстон север, park side: a gravel loop and flower beds in the park by бл.18,
paved cafe terraces with tables in front of the restaurants on Братя Бъкстон, small goals
on the kids' pitch, and bins/container/bike racks along the Интрансмаш hall's yard side."""
import functools
import shapely
from ks.data import D, ground, rng
from ks import roads

# ---- named sizes (metres)
PATH_W = 2.0                                     # park gravel loop
PATH_DZ = 0.09                                   # above the park grass (0.06), never flush
TERRACE_DZ = 0.13                                # paving lands at pavement height
GOAL_W, GOAL_H, GOAL_D = 4.0, 1.5, 0.8           # kids' pitch goals

PARK_LOOP = [(-1079.0, -1228.0), (-1047.0, -1228.0), (-1047.0, -1203.0), (-1079.0, -1203.0), (-1079.0, -1228.0)]
PARK_SPUR = [(-1079.0, -1213.0), (-1098.0, -1213.0), (-1108.0, -1213.0)]     # to the бл.18 entrances
BEDS = [(-1074.0, -1226.5, -1062.0, -1224.3), (-1058.0, -1226.5, -1049.0, -1224.3)]

# cafe terraces: south of Бъкстон 39, south of Pita Gyros, east of Анимо
TERRACES = [(-1066.0, -1381.5, -1050.0, -1375.5), (-1073.0, -1271.5, -1066.0, -1268.5),
            (-1057.5, -1249.0, -1053.5, -1236.0)]
TABLES = [(-1062.0, -1378.0, 20.0), (-1056.0, -1378.5, -15.0), (-1070.5, -1270.0, 10.0),
          (-1068.0, -1270.0, -10.0), (-1055.5, -1246.0, 80.0), (-1055.5, -1241.0, 100.0)]
PLANTERS = [(-1050.6, -1378.0), (-1066.8, -1270.0), (-1055.5, -1248.0)]

PITCH_ENDS = ((-1255.5, 1.0), (-1227.5, -1.0))   # north / south ends of the kids' pitch, x centre -1006

# Интрансмаш hall yard along its south wall (bounds -1195..-1090, -1350..-1236)
YARD = [("furniture/bin_steel", -1160.0, -1353.0, 0.0), ("furniture/bin_steel", -1158.2, -1353.0, 0.0),
        ("furniture/container_green", -1145.0, -1354.0, 0.0), ("furniture/bike_rack", -1130.0, -1353.0, 0.0),
        ("furniture/bike_rack", -1127.6, -1353.0, 0.0)]


def _z(x, y):
    return float(ground(x, y))


@functools.lru_cache(None)
def _buildings_near():
    bx = D.cells["c03_01"]["bounds"]
    return shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                              if b.poly().intersects(shapely.box(*bx).buffer(30))])


def _ok(x, y):
    """True where an object may stand: out of every traffic lane and out of every building."""
    if roads.in_lane(x, y, .25) or _buildings_near().contains(shapely.Point(x, y)):
        return False
    return True


def _goal(m, x, y, facing, r):
    z = _z(x, y)
    x0, x1 = x - GOAL_W / 2, x + GOAL_W / 2
    for px in (x0, x1):
        m.tube("metal", [(px, y, z - .05), (px, y, z + GOAL_H)], .05, 6, color="#d9d9d6")
        m.tube("metal", [(px, y, z + GOAL_H), (px, y + GOAL_D * facing, z + .05)], .03, 5, color="#c9c9c6")
    m.tube("metal", [(x0, y, z + GOAL_H), (x1, y, z + GOAL_H)], .05, 6, color="#d9d9d6")


def build(cell, m, lod):
    r = rng(cell, "cell")
    if lod > 1:
        return
    m.ribbon("gravel", PARK_LOOP, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ)
    if not roads.in_lane(-1098.0, -1213.0, 1.0):                      # spur only if the Бъкстон road is not in between
        m.ribbon("gravel", PARK_SPUR, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ)
    for b in BEDS:
        m.drape("soil", shapely.box(*b), .10, 2.0)
    for t in TERRACES:
        m.drape("paving", shapely.box(*t), TERRACE_DZ, 2.0)
    if lod == 0:
        for x, facing in PITCH_ENDS:
            _goal(m, -1006.0, x, facing, r)


def place(cell):
    r = rng(cell, "place")
    for b in BEDS:                                                    # shrubs in the park flower beds
        n = int((b[2] - b[0]) / 1.6)
        for i in range(n):
            x = b[0] + .8 + i * 1.6 + r.uniform(-.2, .2)
            y = (b[1] + b[3]) / 2 + r.uniform(-.3, .3)
            yield "trees/shrub" if r.random() < .6 else "trees/shrub_b", x, y, _z(x, y) + .10, r.uniform(0, 360), r.uniform(.30, .45)
    for n, x, y, rot in (("furniture/bench_iron", -1076.0, -1213.0, 90.0), ("furniture/bench_iron", -1049.0, -1213.0, -90.0),
                         ("furniture/bench", -1063.0, -1205.5, 0.0), ("furniture/bin_steel", -1045.5, -1226.0, 0.0)):
        q = roads.push_out(x, y, .5)
        if q is not None and _ok(*q):
            yield n, q[0], q[1], _z(*q), rot, 1.0
    for x, y, rot in TABLES:
        if _ok(x, y):
            yield "furniture/picnic_table", x, y, _z(x, y) + TERRACE_DZ, rot, 1.0
    for x, y in PLANTERS:
        if _ok(x, y):
            yield "furniture/block", x, y, _z(x, y) + TERRACE_DZ, 0.0, 1.0
    for n, x, y, rot in YARD:
        q = roads.push_out(x, y, .6)
        if q is not None and _ok(*q):
            yield n, q[0], q[1], _z(*q), rot, 1.0