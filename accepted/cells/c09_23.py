"""c09_23 - the north end of ж.к. Илинден: the 10-fl slab bl.118 (1976), the
office block by the crossing, the small shop pavilion, the eatery at the corner,
Zapaden park (forest) on the west, the old billboard by the forest and the
playground behind the slab. The cell adds: the worn gravel walk into the park,
desire lines across the yard, the billboard itself (plain, faded - no invented
advertising), and the furniture.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "parking": .0, "bare": .02}


def _z(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "grass", "yard", "wood", "playground", "parking", "bare"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return float(ground(x, y)) + _DZ[k]
    return float(ground(x, y)) + .02


def _path(m, pts, w, mat, step=3.0, dz=.02):
    ls = LineString(pts)
    n = max(1, int(ls.length / step))
    q = [ls.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
    m.ribbon(mat, q, w, lambda xs, ys, d=dz: ground(xs, ys) + d)


PATHS = [
    # gravel walk through Zapaden park, in at the billboard, out at the north
    ([(36.9, 3057.6), (45.0, 3054.0), (60.0, 3051.0), (75.0, 3052.0), (84.0, 3080.0),
      (87.0, 3110.0), (88.0, 3122.0), (70.0, 3128.0), (45.0, 3122.0), (30.0, 3100.0),
      (33.0, 3075.0), (36.9, 3057.6)], 1.5, "gravel"),
    ([(89.0, 3186.0), (80.0, 3168.0), (72.0, 3152.0)], 1.8, "soil"),   # playground -> yard
    ([(89.0, 3186.0), (90.0, 3193.0)], 1.6, "soil"),                   # playground -> slab door
    ([(115.0, 3120.0), (105.0, 3140.0), (95.0, 3160.0), (89.5, 3180.0)], 1.6, "soil"),  # tower -> playground desire line
    ([(166.0, 3170.0), (178.0, 3175.0), (188.0, 3179.0)], 1.8, "soil"),  # slab end -> eatery
    ([(95.0, 3035.0), (110.0, 3039.0), (125.0, 3044.0)], 1.8, "soil"),  # crossing -> office door
]

BENCHES = [(100, 3191, 20), (130, 3182, 20), (128, 3048, 90), (55, 3053, 340), (170, 3172, 200)]
BINS = [(97, 3190), (127, 3047), (92, 3184), (184, 3177)]
CONTAINERS = [(63.0, 3197.0, 20)]
BIKE = [(95, 3189, 90), (132, 3047, 90), (105, 3190, 90)]

PLAY = {  # the OSM playground point behind the slab
    (88.96, 3186.02): [("swing", 90), ("slide", 0), ("spring_rider", 180)],
}

BILLBOARD = (36.89, 3057.62)   # plain faded panel, faces the boulevard traffic


def _billboard(m, x, y, rot_deg):
    """Two posts, crossbeam and a blank weathered panel. No text: the real
    ads come and go; a bare faded board is what is left between them."""
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v, z):                        # local (along, across) -> world
        return (x + u * ca - v * sa, y + u * sa + v * ca, z)

    zg = float(ground(x, y))
    for u in (-2.4, 2.4):
        m.box("metal_dark", P(u, 0, zg + 1.6), (.16, .16, 3.2), rot=rot_deg, color="#4b4e52")
    W, H, T = 6.0, 2.5, .12
    zc = zg + 3.2 + H / 2
    # panel: front and back faces + thin edge, faded board grey
    m.box("plaster", P(0, 0, zc), (W, T, H), rot=rot_deg, color="#b6b1a3")
    m.box("metal_dark", P(0, 0, zg + 3.2 + H + .06), (W + .1, .18, .12), rot=rot_deg, color="#54575b")
    m.box("metal_dark", P(0, 0, zg + 3.2 - .06), (W + .1, .18, .12), rot=rot_deg, color="#54575b")


def build(cell, m, lod):
    step = 3.0 if lod == 0 else 8.0
    for i, (pts, w, mat) in enumerate(PATHS):
        _path(m, pts, w, mat, step, .02 + .004 * (i % 6))
    _billboard(m, *BILLBOARD, rot_deg=160.0)


def place(cell):
    sf = surfaces(cell)
    out = []
    for (px, py), items in PLAY.items():
        for name, rot in items:
            out.append((f"furniture/{name}", px, py, _z(sf, px, py), rot, 1.0))
    for x, y, rot in BENCHES:
        out.append(("furniture/bench", x, y, _z(sf, x, y), rot, .95 + .1 * ((x * 7 + y * 13) % 3) / 2))
    for x, y in BINS:
        out.append(("furniture/bin_steel", x, y, _z(sf, x, y), (x * 31 + y * 17) % 360, 1.0))
    for x, y, rot in CONTAINERS:
        out.append(("furniture/container", x, y, _z(sf, x, y), rot, 1.0))
        out.append(("furniture/trashbag", x + 1.6, y - .8, _z(sf, x + 1.6, y - .8), 40, 1.0))
    for x, y, rot in BIKE:
        out.append(("furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0))
    for n, x, y, z, rot, k in out:
        if RO.in_lane(x, y, .3):
            continue
        yield n, x, y, z, rot, k