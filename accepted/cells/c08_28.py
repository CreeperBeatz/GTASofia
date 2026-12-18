"""c08_28 - courtyards of the 1946-59 brick blocks (Zaharna fabrika bl. 1-8, 13, 14, 120).
Worn soil shortcuts across the lawns, benches under the old trees, container groups by the
service road, one clothesline in the yard between bl. 2 and bl. 7. Everything stays off the
carriageways and out of the buildings."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}


def _z(cell):
    """ground height + the surface offset, so props sit on the surface they stand on"""
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if k in _DZ and g is not None and shapely.covers(g, p): return float(ground(x, y)) + _DZ[k]
        return float(ground(x, y))
    return z


def worn(m, pts, width=2.4, dz=.10, step=2, seed="path"):
    """A worn dirt shortcut: a soil ribbon on the grass, jittered so it is not a straight line."""
    r = rng(pts[0][0], pts[0][1], seed)
    mid = [(x + r.uniform(-.7, .7), y + r.uniform(-.7, .7)) for x, y in pts[1:-1]]
    g = LineString([pts[0], *mid, pts[-1]]).buffer(width / 2, cap_style=1, join_style=1)
    m.drape("soil", g, dz, step=step)


def clothesline(m, a, b, lod=0):
    """Two steel poles, a sagging wire and a few sheets of laundry - a yard full of them."""
    (ax, ay), (bx, by) = a, b
    az, bz = ground(ax, ay), ground(bx, by)
    H, sides = 1.9, 6 if lod == 0 else 4
    for x, y, z in ((ax, ay, az), (bx, by, bz)):
        m.tube("metal_dark", [(x, y, z - .1), (x, y, z + H)], .045, sides, color="#54585b")
    n = 8
    pts = [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n,
            az + (bz - az) * i / n + H - .18 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    m.tube("metal_dark", pts, .008, 4, color="#3a3d40")
    if lod: return
    r = rng(ax, ay, "laundry")
    for _ in range(r.randint(3, 5)):
        t = r.uniform(.08, .85)
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        z = az + (bz - az) * t + H - .18 * math.sin(math.pi * t)
        w, h = r.uniform(.5, .95), r.uniform(.7, 1.25)
        L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
        m.quad("fabric", (x - ux * w / 2, y - uy * w / 2, z - .02), (x + ux * w / 2, y + uy * w / 2, z - .02),
               (x + ux * w / 2, y + uy * w / 2, z - .02 - h), (x - ux * w / 2, y - uy * w / 2, z - .02 - h),
               color=r.choice(["#c9c3b6", "#b8c4cc", "#c6b9a6", "#aab3a2", "#d2cbba"]))


# worn shortcuts: from one block door across the lawn to the next
PATHS = [
    ([(-160, 4141), (-150, 4126), (-138, 4119), (-127, 4125)], 2.6),   # bl. 5 -> bl. 1, south lawn
    ([(-163, 4152), (-168, 4163), (-171, 4175)], 2.2),                 # north up the west lawn
    ([(-114, 4138), (-108, 4148), (-99, 4156), (-90, 4160)], 2.2),     # middle yard, bl. 2 -> bl. 7
    ([(-40, 4100), (-35, 4098), (-30, 4096)], 2.0),                    # service road to the containers
]


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    for i, (pts, w) in enumerate(PATHS):
        worn(m, pts, w, step=step, seed=f"path{i}")
    clothesline(m, (-84, 4152), (-73, 4155), lod)


def place(cell):
    z = _z(cell)
    F = "furniture/"
    out = [
        # benches under the old trees, facing the paths they stand on
        ("bench_iron", -167, 4161, 170), ("bench", -124, 4123, 160), ("bench", -151, 4129, 250),
        ("bench_iron", -161, 4170, 180), ("bench", -79, 4158, 90),
        # bins by the paths and the entrances
        ("bin_steel", -144, 4122, 0), ("bin_steel", -117, 4152, 0), ("bin_steel", -95, 4158, 0),
        # container groups: by the service road, and at the bl. 1 / bl. 5 corner
        ("container", -30, 4094, 68), ("container", -29.3, 4095.9, 68), ("container_green", -30.8, 4092.6, 68),
        ("container", -142, 4130, 110), ("container", -140.4, 4130.2, 110),
        ("trashbag", -145.3, 4129.4, 0), ("trashbag", -31.6, 4093.8, 0),
        # bike racks and a postbox at the town-hall block
        ("bike_rack", -24, 4180, 0), ("postbox", -100, 4133, 190),
    ]
    for name, x, y, rot in out:
        yield F + name, x, y, z(x, y), rot, 1.0