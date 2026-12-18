"""c32_-10: west edge of Studentski grad - eight-storey slab blocks, two small houses
in their own yards, two bus stops and the edge of the NSA athletics field.
The ground here is worn yard and grass: dirt paths connect the bus stops with the
houses, kerbed flower beds and wire fences give the house yards their shape."""
import math

import numpy as np
import shapely
from ks import D, ground, rng, surfaces

# --------------------------------------------------------------- helpers
# Cell files stand alone: these helpers are copied into each file, never imported.

def _rot_rect(cx, cy, w, d, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _rect_area(cx, cy, w, d, rot):
    return shapely.geometry.Polygon(_rot_rect(cx, cy, w, d, rot))


def _circle_area(cx, cy, r, n=24):
    return shapely.geometry.Polygon(
        [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _path(m, pts, width, dz=.08, mat="gravel", color="#c9baa0"):
    # dz .08: above the grass drape (+.06), below the pads (+.10 and up);
    # tan tint so the worn path reads as dirt, not concrete
    m.ribbon(mat, pts, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _pad(m, cx, cy, w, d, rot=0.0, dz=.13, mat="paving_slab", color=None):
    m.drape(mat, _rect_area(cx, cy, w, d, rot), dz, 2, color)


def _disc(m, mat, cx, cy, r, dz, color=None, n=24):
    ring = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.polygon(mat, ring, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _ring_wall(m, mat, cx, cy, r_out, r_in, z0, z1, color=None, n=26):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    outer = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a)) for a in t]
    inner = [(cx + r_in * math.cos(a), cy + r_in * math.sin(a)) for a in t]
    m.prism(mat, outer, z0, z1, holes=[inner], color=color)


def _bed(m, cx, cy, w, d, rot=0.0, h=.30, kw=.12):
    """Kerbed flower bed: concrete kerb ring, soil inside, kerb sunk into slopes."""
    outer = _rot_rect(cx, cy, w, d, rot)
    inner = _rot_rect(cx, cy, w - 2 * kw, d - 2 * kw, rot)
    z0 = min(ground(*p) for p in outer) - .06
    z1 = z0 + h
    m.prism("kerb", outer, z0, z1, holes=[inner], color="#c6c2b8")
    m.polygon("soil", inner, z1 - .07)


def _fence(m, runs, h=1.6, step=2.6, post_color="#8f7f68", wire_color="#55524c"):
    """Wire fence: wooden posts every ~step metres, three wire lines between them.
    runs: list of polylines; gate gaps are simply left out of the runs."""
    posts = []

    def add(x, y):
        if all((p[0] - x) ** 2 + (p[1] - y) ** 2 > .16 for p in posts):
            posts.append((x, y))

    for run in runs:
        pts = [run[0]]
        for a, b in zip(run, run[1:]):
            k = max(1, round(math.dist(a, b) / step))
            for j in range(1, k + 1):
                pts.append((a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k))
        for p in pts:
            add(*p)
        for a, b in zip(pts, pts[1:]):
            za, zb = ground(*a), ground(*b)
            for hv in (.5, .95, 1.35):
                m.tube("metal_dark", [(a[0], a[1], za + hv), (b[0], b[1], zb + hv)], .011,
                       sides=4, color=wire_color, caps=False)
    for x, y in posts:
        zg = ground(x, y)
        m.tube("wood", [(x, y, zg - .06), (x, y, zg + h)], .05, sides=5, color=post_color)


def _bush(m, x, y, r, tint="#cfe0bb"):
    """Three crossed leaf cards: a cheap bush."""
    zg = ground(x, y)
    h = r * 1.7
    for ang in (15, 75, 135):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.quad("leaf", (x - r * c, y - r * s, zg), (x + r * c, y + r * s, zg),
               (x + r * c, y + r * s, zg + h), (x - r * c, y - r * s, zg + h),
               tint, [(0, 0), (1, 0), (1, 1), (0, 1)])


# --------------------------------------------------------------- the cell
# House m2471516522 (two floors): ring (4710.9,-3483.7) (4720.2,-3483.4) (4719.9,-3473.2) (4710.7,-3473.4)
# House m2471416544 (one floor):  ring (4718.0,-3450.1) (4710.7,-3450.2) (4711.0,-3462.6) (4718.3,-3462.4)
# Bus stops "Studentski grad": (4722.3,-3431.6) and (4766.8,-3416.5)

def build(cell, m, lod):
    # worn paths: bus stop 1 -> house 2 door, bus stop 2 -> bus stop 1,
    # house 1 <-> house 2, house 1 -> south towards the athletics field
    _path(m, [(4722.3, -3431.6), (4721.0, -3442.0), (4720.0, -3450.0), (4719.2, -3457.0),
              (4718.0, -3461.5), (4716.0, -3463.4)], 2.2)
    _path(m, [(4766.8, -3416.5), (4750.0, -3420.0), (4735.0, -3425.0), (4722.3, -3431.6)], 2.4)
    _path(m, [(4715.5, -3472.8), (4715.0, -3468.0), (4715.3, -3464.6)], 1.8)
    _path(m, [(4715.5, -3484.4), (4716.0, -3492.0), (4719.0, -3502.0)], 2.0)
    # door and bus-stop pads
    _pad(m, 4715.6, -3463.6, 2.4, 1.6, rot=4, dz=.10)       # house 2, south door
    _pad(m, 4715.4, -3472.6, 2.2, 1.5, rot=-3, dz=.10)      # house 1, north door
    _pad(m, 4722.3, -3431.6, 4.5, 2.0, rot=14, dz=.10)      # bus stop 1
    _pad(m, 4766.8, -3416.5, 4.5, 2.0, rot=-8, dz=.10)      # bus stop 2

    if lod:
        return

    # wire fences around the two house yards, gates where the paths pass through
    _fence(m, [
        [(4708.7, -3485.9), (4715.0, -3485.85)], [(4716.5, -3485.85), (4722.4, -3485.6)],   # south, gate
        [(4722.4, -3485.6), (4722.1, -3471.0)],                                             # east
        [(4722.1, -3471.0), (4716.2, -3471.08)], [(4714.8, -3471.08), (4708.5, -3471.2)],   # north, gate
        [(4708.5, -3471.2), (4708.7, -3485.9)],                                             # west
    ])
    _fence(m, [
        [(4708.6, -3448.0), (4720.4, -3447.9)],                                             # north
        [(4720.4, -3447.9), (4720.5, -3464.7)],                                             # east
        [(4720.5, -3464.7), (4716.3, -3464.74)], [(4714.7, -3464.74), (4708.7, -3464.8)],   # south, gate
        [(4708.7, -3464.8), (4708.6, -3448.0)],                                             # west
    ])
    # flower beds: flanking the north door of house 1, east side of house 2, by bus stop 1
    _bed(m, 4713.4, -3472.2, 2.0, 1.2)
    _bed(m, 4717.8, -3472.2, 2.0, 1.2)
    _bed(m, 4719.35, -3458.5, 1.2, 2.6, rot=90)
    _bed(m, 4724.8, -3435.0, 3.0, 1.2, rot=14)


def place(cell):
    r = rng(cell, "place")

    def gz(x, y, dz=.06):
        return ground(x, y) + dz

    # bus stops: benches and bins (the shelter itself is placed by the furniture module)
    yield "furniture/bench", 4724.6, -3431.3, gz(4724.6, -3431.3, .10), 194, 1.0
    yield "furniture/bench", 4768.3, -3416.3, gz(4768.3, -3416.3, .10), 160, 1.0
    yield "furniture/bin_steel", 4720.2, -3430.9, gz(4720.2, -3430.9), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 4766.0, -3414.5, gz(4766.0, -3414.5), r.uniform(0, 360), 1.0
    # bike racks by the houses
    yield "furniture/bike_rack", 4707.2, -3476.0, gz(4707.2, -3476.0), 0, 1.0
    yield "furniture/bike_rack", 4707.3, -3454.5, gz(4707.3, -3454.5), 0, 1.0
    # shrubs in the flower beds
    for x, y, s in ((4713.0, -3472.2, .60), (4713.9, -3472.4, .55),
                    (4717.4, -3472.2, .60), (4718.2, -3472.3, .55),
                    (4719.35, -3458.0, .65), (4719.30, -3459.2, .60),
                    (4724.3, -3434.8, .60), (4725.3, -3435.2, .60)):
        yield "trees/shrub", x, y, ground(x, y) + .20, r.uniform(0, 360), s