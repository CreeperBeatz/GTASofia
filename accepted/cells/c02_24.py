"""c02_24: Zapaden park forest - the central alea (gravel track), the paved footway from the
city, the kiosk and the picnic clearing. Nothing invented: a few benches and bins where
people actually sit, gravel under the kiosk door and around the picnic tables."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

GRAVEL = None

# benches: (x, y, x_of_what_they_face, y_of_what)
BENCHES = [
    (-1328.0, 3317.5, -1330.0, 3321.0),   # along the central alea
    (-1352.0, 3305.5, -1353.8, 3308.5),
    (-1372.0, 3296.0, -1375.0, 3299.0),
    (-1261.5, 3364.0, -1266.0, 3356.0),   # kiosk
    (-1272.5, 3366.5, -1276.0, 3367.0),   # picnic tables
    (-1266.0, 3377.5, -1268.0, 3375.0),
]
BINS = [(-1262.5, 3357.5), (-1271.0, 3372.0), (-1317.5, 3329.5), (-1241.5, 3317.0)]
LAMPS = [(-1305.0, 3333.5), (-1283.0, 3350.0), (-1256.0, 3379.0)]   # along the paved footway

# worn gravel: kiosk apron, picnic clearing, foot from the footway to the kiosk door
PATCH = [
    (sbox(-1270.5, 3350.5, -1262.0, 3359.0), 0.07),
    (Point(-1271.0, 3369.0).buffer(6.5, resolution=12), 0.07),
    (LineString([(-1264.3, 3372.9), (-1266.0, 3358.5)]).buffer(0.8, cap_style=1), 0.08),
    (LineString([(-1319.6, 3327.2), (-1330.0, 3321.0)]).buffer(1.0, cap_style=1), 0.06),
]


def build(cell, m, lod):
    sf = surfaces(cell)
    ok = unary_union([g for k in ("grass", "wood", "yard") for g in (sf.get(k),) if g is not None])
    step = 4 if lod == 0 else 8
    for g, dz in PATCH:
        q = g.intersection(ok)
        if q.is_empty or q.area < 0.5:
            continue
        for part in shapely.get_parts(q):
            if getattr(part, "geom_type", "") == "Polygon" and part.area > 0.5:
                m.drape("gravel", part, dz, step, GRAVEL)


def place(cell):
    g = lambda x, y: ground(x, y) + 0.06
    for x, y, fx, fy in BENCHES:
        rot = math.degrees(math.atan2(fy - y, fx - x))
        yield "furniture/bench", x, y, g(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, g(x, y), 0, 1.0
    for x, y in LAMPS:
        yield "lights/lamp_park", x, y, g(x, y), 0, 1.0
    yield "furniture/info_board", -1260.5, 3359.0, g(-1260.5, 3359.0), 200, 1.0