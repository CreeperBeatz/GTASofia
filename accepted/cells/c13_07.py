"""c13_07 (Strilishte south / Dedagach): the old-house quarter between Traianova
vrata and Borovets gets its worn yard paths, vegetable patches and clotheslines;
the tower court (bl.15-17) and the slab at the south end get the benches and bins
the map lacks outside the park."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import ground, rng, surfaces

WORN = "#c2bcae"
WORN_DZ = 0.10
SOIL_DZ = 0.09

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .0}


def _z(cell, x, y):
    pt = Point(x, y)
    for k, g in surfaces(cell).items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + DZ.get(k, 0.0)
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _worn(m, pts, width=1.8):
    m.drape("gravel", LineString(pts).buffer(width / 2, cap_style="flat", join_style=1), WORN_DZ, 2.0, WORN)


def _clothesline(m, x0, y0, x1, y1, r):
    """two poles, a sagging line and a couple of cloths"""
    z0 = float(ground(x0, y0))
    z1 = float(ground(x1, y1))
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + 2.1)], .035, 5, "#8a7355")
    mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + 1.95)
    m.tube("wood", [(x0, y0, z0 + 2.05), mid, (x1, y1, z1 + 2.05)], .008, 4, "#6d6a63")
    ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(ang), math.sin(ang)
    for t, col in ((.3, "#c9c4b8"), (.55, "#a8b4bd"), (.78, "#c4b3a4")):
        if r.random() < .25:
            continue
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t + 2.02 - .12 * math.sin(math.pi * t)
        w, h = .55, .8
        m.quad("fabric", (cx - w / 2 * ca, cy - w / 2 * sa, cz), (cx + w / 2 * ca, cy + w / 2 * sa, cz),
               (cx + w / 2 * ca, cy + w / 2 * sa, cz - h), (cx - w / 2 * ca, cy - w / 2 * sa, cz - h), col)


def _patch(m, x, y, w, h, rot):
    """a small dug vegetable patch"""
    a = math.radians(rot)
    ring = [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape("soil", shapely.Polygon(ring), SOIL_DZ, 2.0, "#8a7355")


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "details")
    # ---- worn yard paths through the old-house quarter
    _worn(m, [(850, -60), (848, -66), (848.5, -72), (852, -78), (856, -82), (858, -88), (860.5, -92), (863, -92)])
    _worn(m, [(863, -92), (866, -96), (871, -96), (874, -90), (872, -85), (869, -82)], 1.6)
    # ---- a vegetable patch and a clothesline in the open side yard
    _patch(m, 864.5, -88.5, 4.5, 2.2, -8)
    _clothesline(m, 868, -90, 871, -88.5, r)


def place(cell):
    G = _z
    yield "furniture/bench", 907, -47, G(cell, 907, -47), _rot(907, -47, 899, -42), 1.0
    yield "furniture/bin_steel", 909, -49, G(cell, 909, -49), 20, 1.0
    yield "furniture/bench", 947, -72, G(cell, 947, -72), _rot(947, -72, 944, -70), .96
    yield "furniture/bench", 981, -147, G(cell, 981, -147), _rot(981, -147, 980, -150), 1.0
    yield "furniture/bench", 906, -60, G(cell, 906, -60), _rot(906, -60, 903, -64), .97
    yield "furniture/bin_steel", 908.5, -62.5, G(cell, 908.5, -62.5), 0, 1.0