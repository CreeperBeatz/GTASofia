"""c02_01 — Бъкстон север, village side: worn dirt paths through the бл.225/39А car park
and from бл.21 to the shops, the Базар Вихрен market square with its stalls, clotheslines
in the village yards, and the two little sandbox playgrounds the map marks."""
import math
import functools
import shapely
from ks.data import D, ground, rng
from ks import roads

# ---- named sizes (metres)
STALL_W, STALL_D, STALL_H = 2.6, 3.2, 2.30     # market stall canopy
SANDBOX = 3.0                                  # sandbox side
EDGE_H, EDGE_T = 0.30, 0.12                    # sandbox timber edge: height, thickness
LINE_H = 1.95                                  # clothesline height
PATH_DZ = 0.09                                 # worn paths sit just above grass (0.06), never flush

# market square east of бл.225's north end, in front of Базар Вихрен (south face y=-1315)
STALL_X = (-1358.0, -1351.5, -1345.0, -1338.5)
STALL_Y = -1318.5
CANOPY = ["#8a4a3a", "#5f6e56", "#7c6a48", "#94897b", "#7f5638"]     # faded sheet: sun-bleached reds/greens, same family as utility arch
CLOTH = ["#b0413e", "#3c6e8c", "#c8b795", "#5b6e52", "#8a4a62"]     # muted, sun-faded
WOOD, WOOD2 = "#7b5b3e", "#8a6a48"                                 # weathered planks (textures are neutral grey)

# worn paths: between бл.225 and бл.39А, бл.21 entrance to the shops, market square front
PATHS = [
    [(-1354.0, -1388.0), (-1353.0, -1370.0), (-1352.0, -1352.0), (-1349.0, -1338.0)],
    [(-1310.0, -1276.0), (-1311.0, -1283.0), (-1317.0, -1290.0)],
    [(-1360.0, -1317.0), (-1352.0, -1319.0), (-1340.0, -1318.0)],
]

# clotheslines in village backyards (checked clear before building)
LINES = [((-1362.0, -1287.0), (-1352.0, -1286.0)),
         ((-1332.0, -1296.5), (-1322.0, -1295.5)),
         ((-1305.0, -1278.0), (-1296.0, -1277.0))]

SANDBOXES = [(-1288.0, -1226.5), (-1300.0, -1339.0)]   # the two mapped playground points, kept off бл.21


def _z(x, y):
    return float(ground(x, y))


@functools.lru_cache(None)
def _buildings_near():
    bx = D.cells["c02_01"]["bounds"]
    return shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                              if b.poly().intersects(shapely.box(*bx).buffer(30))])


def _clear(x, y, half=.3):
    """True where a footprint of this half-size stands in no traffic lane and in no building."""
    if roads.in_lane(x, y, .25):
        return False
    for dx, dy in ((-half, -half), (half, -half), (-half, half), (half, half)):
        if roads.in_lane(x + dx, y + dy, .2) or _buildings_near().contains(shapely.Point(x + dx, y + dy)):
            return False
    return True


def _stall(m, x, y, rot, r):
    z = _z(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    W, D, H = STALL_W / 2, STALL_D / 2, STALL_H
    for u, v in ((-W + .12, -D + .12), (W - .12, -D + .12), (-W + .12, D - .12), (W - .12, D - .12)):
        px, py = x + u * c - v * s, y + u * s + v * c
        m.tube("wood", [(px, py, z - .05), (px, py, z + H)], .05, 5, color=WOOD)
    m.box("fabric", (x, y, z + H + .07), (STALL_W + .4, STALL_D + .4, .10), rot,
          color=r.choice(CANOPY))
    fx, fy = x + .9 * s, y - .9 * c                                  # table at the open front
    m.box("wood", (fx, fy, z + .42), (2.2, .7, .84), rot, color=WOOD2)
    m.box("fabric", (fx, fy, z + .87), (2.3, .8, .06), rot, color=r.choice(CLOTH))
    for i in range(r.randint(1, 2)):                                 # a couple of crates
        u, v = r.uniform(-1.0, 1.0), r.uniform(.6, 1.1)
        m.box("wood", (x + u * c - v * s, y + u * s + v * c, z + .18), (.5, .4, .36), rot + r.uniform(-25, 25),
              color=WOOD)


def _clothesline(m, a, b, r):
    za, zb = _z(*a), _z(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(p[0], p[1], z - .05), (p[0], p[1], z + LINE_H)], .04, 5, color="#8f8b84")
    for h in (LINE_H, LINE_H - .45):
        m.tube("rail", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .012, 4, color="#6a6763")
    n = r.randint(2, 3)                                              # a few pieces of laundry, spread out
    for i in range(n):
        t = .18 + .64 * (i + r.uniform(-.12, .12)) / max(1, n - 1) if n > 1 else .5
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + LINE_H - .04
        w, h = r.uniform(.38, .55), r.uniform(.45, .7)
        m.quad("fabric", (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z - h),
               (x - w / 2, y, z - h), color=r.choice(CLOTH))


def build(cell, m, lod):
    r = rng(cell, "cell")
    if lod > 1:
        return
    for p in PATHS:
        m.ribbon("gravel", p, 2.2, lambda xs, ys: ground(xs, ys) + PATH_DZ)
    if lod == 0:
        for x in STALL_X:
            if _clear(x, STALL_Y, 1.8):
                _stall(m, x, STALL_Y, 180.0, r)                      # open front to the street
        for a, b in LINES:
            if _clear(*a, .4) and _clear(*b, .4) and _clear((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .4):
                _clothesline(m, a, b, r)
    for px, py in SANDBOXES:
        if not _clear(px, py, SANDBOX / 2 + EDGE_T):
            continue
        z = _z(px, py)
        m.drape("sand", shapely.box(px - SANDBOX / 2, py - SANDBOX / 2, px + SANDBOX / 2, py + SANDBOX / 2), .10, 2.0)
        h = SANDBOX / 2 + EDGE_T / 2
        for dx, dy, sx, sy in ((0, -h, SANDBOX + 2 * EDGE_T, EDGE_T), (0, h, SANDBOX + 2 * EDGE_T, EDGE_T),
                               (-h, 0, EDGE_T, SANDBOX + 2 * EDGE_T), (h, 0, EDGE_T, SANDBOX + 2 * EDGE_T)):
            m.box("wood", (px + dx, py + dy, z + EDGE_H / 2), (sx, sy, EDGE_H), color=WOOD2)


def place(cell):
    for px, py in SANDBOXES:                                          # bench and bin at each sandbox
        for n, dx, dy, rot in (("furniture/bench", 0, -3.4, 0.0), ("furniture/bin_steel", 2.8, -2.6, 0.0)):
            q = roads.push_out(px + dx, py + dy, .6)
            if q is not None and _clear(*q, .5):
                yield n, q[0], q[1], _z(*q), rot, 1.0
    for x in (-1360.0, -1337.0):                                      # bins at the two ends of the market square
        q = roads.push_out(x, -1317.0, .6)
        if q is not None and _clear(*q, .5):
            yield "furniture/bin_steel", q[0], q[1], _z(*q), 0.0, 1.0