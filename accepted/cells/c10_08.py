"""c10_08 cell details: the two OSM playground points get their equipment and a sand mat,
the pond embankment (north of the Нишава/Звъника rows) gets benches and bins by the path."""
import math
from ks import Mesh, ground, rng
from shapely.geometry import Point

# OSM playground points inside this cell (amenity=playground nodes; no area, so the
# furniture module does not equip them)
PLAYS = [(302.2, 193.53, ["swing", "slide", "climbing_frame", "seesaw"]),
         (354.89, 162.87, ["swing", "slide", "spring_rider"])]
PLAY_R = 5.5          # radius of the sand mat under a set
MAT_DZ = 0.03

# benches on the paved path along the pond, facing the water (+y ~ rot 90)
POND_BENCHES = [(262.0, 170.0), (280.0, 164.0), (298.0, 158.0), (316.0, 152.0), (346.0, 170.0)]
POND_BINS = [(283.0, 165.5), (319.0, 153.5)]


def _ring(cx, cy, r, n=10, rot=0.0):
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def build(cell, m, lod):
    if cell != "c10_08":
        return
    from shapely.geometry import Polygon
    for x, y, _ in PLAYS:
        r = rng(x, y, "playmat")
        ring = _ring(x, y, PLAY_R * (0.9 + 0.2 * r.random()), 12, r.uniform(0, 3))
        m.drape("sand", Polygon(ring), dz=MAT_DZ, step=1.5)      # worn sand under the swings


def place(cell):
    if cell != "c10_08":
        return
    for (x, y, items) in PLAYS:
        r = rng(x, y, "play")
        ang = r.uniform(0, 360)
        offs = [(-3.5, 1.5), (3.5, -1.0), (0.5, -3.5), (2.5, 3.0), (-2.0, -3.0)]
        for k, name in enumerate(items):
            ox, oy = offs[k % len(offs)]
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            px, py = x + ca * ox - sa * oy, y + sa * ox + ca * oy
            yield "furniture/" + name, px, py, float(ground(px, py)) + 0.06, ang + r.uniform(-15, 15), 1.0
    for x, y in POND_BENCHES:
        r = rng(x, y, "pbench")
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.13, 90.0 + r.uniform(-8, 8), 0.95
    for x, y in POND_BINS:
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.13, rng(x, y, "pbin").uniform(0, 360), 1.0