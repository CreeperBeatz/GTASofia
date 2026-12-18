"""Cell c-1_24 (Fakulteta NW edge, east half) - street and courtyard details.

North: the tail of the big warehouse and a line of small plots - a workshop with
shutter doors, a green shed, and one village house with a fenced garden.
South: the forest and the paved "Крайречна" footpath crossing the ravine slope;
a fingerpost at the bend and a bench where the path widens.
"""
import math
from shapely.geometry import box as sbox
from ks import ground, rng

# ---- named sizes (m) ----
POST_H = 2.4               # trail fingerpost
FENCE_H = 1.05             # garden post and wire fence
PAD_DZ = .065              # work apron in front of the workshop
WOOD = "#7a6a52"
TRAIL_GREEN = "#4e7a5c"


def _fingerpost(m, x, y, dirs, z0):
    """Wooden trail fingerpost: square post with painted blades. dirs = [(angle_deg, z)]"""
    m.box("wood", (x, y, z0 + POST_H / 2), (.14, .14, POST_H), color=WOOD)
    for ang, z in dirs:
        a = math.radians(ang)
        dx, dy = math.cos(a), math.sin(a)
        m.box("wood", (x + dx * .40, y + dy * .40, z0 + z), (.70, .05, .28), rot=ang, color="#8a795e")
        m.box("flat", (x + dx * .86, y + dy * .86, z0 + z), (.26, .05, .28), rot=ang, color=TRAIL_GREEN)


def _fence_run(m, pts, z_of):
    """Post-and-wire fence through pts (xy): concrete posts every ~2.6 m, two thin wire bands."""
    acc = 0.0; prev = None
    tops = []
    for i, (x, y) in enumerate(pts):
        if prev is not None:
            acc += math.hypot(x - prev[0], y - prev[1])
        if prev is None or acc >= 2.0 or i == len(pts) - 1:
            z = z_of(x, y)
            m.box("concrete", (x, y, z + FENCE_H / 2), (.08, .08, FENCE_H), color="#7d7870")
            tops.append((x, y, z))
            acc = 0.0
        prev = (x, y)
    for h in (.48, .78, 1.0):
        for (x0, y0, z0), (x1, y1, z1) in zip(tops, tops[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            m.box("flat", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + h), (L, .02, .05),
                  rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), color="#4a463f")


def build(cell, m, lod):
    if cell != "c-1_24":
        return
    r = rng("c-1_24", "yard")

    # ---- Крайречна footpath: fingerpost at the bend, bench at the widening --
    zt = ground(-1939.0, 3258.6) + .02
    _fingerpost(m, -1939.0, 3258.6, [(215, 2.05), (20, 1.72)], zt)

    # ---- workshop (w26666534): work apron, pallets, drums -------------------
    if lod == 0:
        m.drape("concrete", sbox(-1969.5, 3380.5, -1952.5, 3383.6), PAD_DZ, 3.0, "#a09c92")
        for i, (px, py, rot) in enumerate([(-1966.5, 3382.0, 12), (-1965.2, 3382.3, -20), (-1957.0, 3382.2, 75)]):
            n = 2 if i != 1 else 3
            for k in range(n):
                m.box("wood", (px, py, ground(px, py) + PAD_DZ + .09 + k * .16), (1.2, .8, .14),
                      rot=rot + k * 6, color="#8a795e" if k % 2 else "#7d6c52")
        for (dx, dy) in [(-1954.6, 3384.6), (-1954.0, 3385.3)]:
            m.tube("metal_dark", [(dx, dy, ground(dx, dy) + .02), (dx, dy, ground(dx, dy) + .92)], .3, 10, "#5f6560")
        # rubble bricks by the shed
        for _ in range(4):
            x = -1906.0 + r.uniform(-.8, .8); y = 3384.6 + r.uniform(-.5, .5)
            m.box("brick", (x, y, ground(x, y) + .08), (r.uniform(.2, .45), r.uniform(.15, .3), .09),
                  rot=r.uniform(0, 180), color="#9c5f4c")

    # ---- village house (m1812223380): fenced garden on the east side --------
    z_of = lambda x, y: ground(x, y) + .06
    if lod == 0:
        _fence_run(m, [(-1884.6, 3367.8), (-1876, 3367.4), (-1868, 3367.6), (-1861.8, 3368.2)], z_of)
        _fence_run(m, [(-1861.8, 3368.2), (-1861.4, 3376), (-1861.6, 3384), (-1861.9, 3392)], z_of)
        for (bx, by, bw, bh) in [(-1876.0, 3371.0, 2.4, 1.3), (-1872.5, 3371.0, 2.4, 1.3),
                                 (-1865.5, 3374.0, 1.4, 2.6)]:
            m.drape("soil", sbox(bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2), .09, 2.0, "#7f6a52")
        # woodpile under the house's east wall
        for k in range(3):
            m.box("wood", (-1871.0 + k * .55, 3386.0, z_of(-1871, 3386) + .25), (.5, 1.6, .5),
                  color="#7d6c52" if k % 2 else "#8a795e")


def place(cell):
    if cell != "c-1_24":
        return
    zg = lambda x, y, dz=.06: ground(x, y) + dz
    # workshop van and cars along the service road
    yield ("vehicles/ducato", -1957.5, 3381.6, zg(-1957.5, 3381.6, PAD_DZ), 178, 1.0)
    yield ("vehicles/punto", -1985.0, 3361.0, zg(-1985.0, 3361.0, 0), 95, 1.0)
    yield ("vehicles/compact", -1979.0, 3360.0, zg(-1979.0, 3360.0, 0), 92, 1.0)
    # trail side: bin and bench at the bend, bag by the widening
    yield ("furniture/bin_steel", -1942.5, 3255.0, zg(-1942.5, 3255.0), 0, 1.0)
    yield ("furniture/bench", -1914.6, 3266.0, zg(-1914.6, 3266.0, .13), -35, 1.0)
    yield ("furniture/trashbag", -1912.2, 3264.2, zg(-1912.2, 3264.2, .13), 30, .9)
    # garden: fruit tree, shrubs along the fence
    yield ("trees/fruit", -1866.0, 3378.0, zg(-1866.0, 3378.0), 0, 1.0)
    yield ("trees/shrub", -1874.0, 3369.6, zg(-1874.0, 3369.6), 0, 1.0)
    yield ("trees/shrub", -1870.0, 3369.0, zg(-1870.0, 3369.0), 0, .9)
    yield ("trees/shrub", -1863.5, 3388.0, zg(-1863.5, 3388.0), 0, 1.1)
    # shrubs softening the shed and workshop corners
    yield ("trees/shrub", -1911.8, 3385.0, zg(-1911.8, 3385.0), 0, .9)
    yield ("trees/shrub", -1967.5, 3384.5, zg(-1967.5, 3384.5), 0, 1.0)