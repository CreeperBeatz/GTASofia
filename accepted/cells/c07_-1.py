"""c07_-1: the dog-park / playground block at the west end.

The tram loop and the road wrap around this block, so the trails live
inside it: a worn gravel loop the dogs run around the big playground, a
spur to the two benches by the tram side, and a small loop around the
east playground where the other four benches stand. Every trail is cut
back off the tram bed, carriageway and buildings so nothing lands on
rails or asphalt.
Grass and playground rubber sit at 0.06, mapped paving at 0.13; the
gravel trails at 0.10 read on top of the grass and slide just under the
paving where they cross it - no coplanar surfaces anywhere.
"""
import math
from shapely.geometry import LineString, Point
import shapely
from ks import ground, rng, surfaces

TRAIL_DZ = 0.10          # 4 cm above grass, 3 cm under the mapped paving
GRAVEL = "#d9d5cd"       # same light tint family as ground/paths.py
SOIL = "#c9c2b6"         # the one dirtier spur


def _trail(pts, w):
    """A worn walking trail: line buffered to width w, round caps."""
    return LineString(pts).buffer(w / 2, cap_style=1, join_style=1, resolution=4)


def _ring(cx, cy, rx, ry, n, r, wob=0.12):
    """Irregular worn loop - a real park loop is never a circle."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * math.cos(a) * k, cy + ry * math.sin(a) * k))
    pts.append(pts[0])
    return pts


def build(cell, m, lod):
    if lod >= 1: return                       # far away: none of this reads
    r = rng(cell, "trails")
    sf = surfaces(cell)
    # nothing may stand on rails, asphalt or inside a building
    blocked = shapely.union_all([sf[k] for k in ("tram_bed", "carriageway", "building")
                                 if k in sf and sf[k] is not None])
    blocked = blocked.buffer(0.4)

    def lay(mat, g, dz=TRAIL_DZ, tint=GRAVEL):
        g = g.difference(blocked)
        if g.is_empty: return
        m.drape(mat, g, dz, 2, tint)

    # 1. the dog-park loop around the big playground (west), where the
    #    mapped benches (-366,-1735) (-367,-1731) (-397,-1735) stand
    lay("gravel", _trail(_ring(-385, -1726, 10, 10, 14, r), 1.8))

    # 2. spur from the loop's east side to the two benches by the tram
    lay("soil", _trail([(-376, -1731), (-371, -1733)], 1.3), tint=SOIL)

    # 3. small worn loop around the east playground (-344,-1726 ..
    #    -319,-1703), passing the benches at (-339,-1728) and (-339,-1707)
    lay("gravel", _trail(_ring(-331, -1716, 7, 7, 12, r), 1.5))


def place(cell):
    g = ground
    # benches and a picnic table where the trails pause; the seven benches
    # already mapped by furniture.place() are left to their module
    yield "furniture/bench", -352, -1722, g(-352, -1722), 185, 1.0
    yield "furniture/bench", -378, -1712, g(-378, -1712), 265, 1.0
    yield "furniture/bench", -360, -1758, g(-360, -1758), 45, 1.0
    yield "furniture/picnic_table", -380, -1728, g(-380, -1728), 30, 1.0
