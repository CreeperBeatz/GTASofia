"""c53_13 - the walled complex of eight round boutique flats SW of the airport.

The four plot fences and the three dividing fences are already built by
ground.barriers from the map lines, and they run unbroken across the yard, so
no through-path can be laid here without crossing a fence. What the yard misses
is anything worn in front of the doors: eight small patches of settlement
paving, one per entrance, plus a few young trees, bins, a bike rack and two
park lamps so the yard reads lived-in from the service road.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import ground, rng

AX = -19.5                       # complex axis: parallel to the south fence and the road

# south tangent point of each round block, from the map rings (x, y)
DOORS = (
    (8878.9, 1148.8), (8905.4, 1140.5), (8934.7, 1131.3), (8962.7, 1122.3),   # 4-fl row, S
    (8974.7, 1164.0), (8946.6, 1172.6), (8916.8, 1181.5), (8891.4, 1189.2),   # N row
)
PAD_W, PAD_D = 4.2, 2.8          # entrance pad: along the axis, out from the wall
PAD_TINTS = ("#c8c4ba", "#bfbab0", "#d0ccc2", "#b6b2a8")     # worn slabs, never new


def _pad(cx, cy):
    c, s = math.cos(math.radians(AX)), math.sin(math.radians(AX))
    a, b = PAD_W / 2, PAD_D / 2
    return [(cx + u * c - v * s, cy + u * s + v * c)
            for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]


def build(cell, m, lod):
    r = rng(cell, "paving")
    for x, y in DOORS:
        cx, cy = x, y - PAD_D / 2                                 # centre sits half a pad south of the wall
        g = Polygon(_pad(cx, cy))
        m.drape("paving_slab", g, 0.13, 2, r.choice(PAD_TINTS))


def place(cell):
    z = lambda x, y: ground(x, y) - 0.02
    r = rng(cell, "yard")
    # young landscaping inside the plots (nothing mapped stands in the yard)
    yield ("trees/lime", 8901.0, 1166.0, z(8901, 1166), r.uniform(0, 360), 0.75)
    yield ("trees/maple", 8921.0, 1160.0, z(8921, 1160), r.uniform(0, 360), 0.80)
    yield ("trees/fruit", 8949.0, 1148.0, z(8949, 1148), r.uniform(0, 360), 1.00)
    # bins by the entrance pads
    yield ("furniture/bin_steel", 8884.2, 1146.0, z(8884.2, 1146.0), r.uniform(0, 360), 1.0)
    yield ("furniture/bin_steel", 8908.6, 1137.6, z(8908.6, 1137.6), r.uniform(0, 360), 1.0)
    yield ("furniture/bin_steel", 8966.5, 1119.5, z(8966.5, 1119.5), r.uniform(0, 360), 1.0)
    yield ("furniture/bike_rack", 8882.5, 1145.0, z(8882.5, 1145.0), 90 + r.uniform(-8, 8), 1.0)
    # two low park lamps between the pads and the fences
    yield ("lights/lamp_park", 8893.0, 1141.0, z(8893, 1141), 0.0, 1.0)
    yield ("lights/lamp_park", 8941.0, 1124.0, z(8941, 1124), 180.0, 1.0)