"""c12_07 (Belite brezi / Strelbishte): the café terrace by бл.3, worn desire lines
from the tower doors to the stops and parks, and the benches + bins the east park
and the бл.1-3 strip are missing (the map furniture all sits west and north)."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

WORN = "#c2bcae"          # worn gravel-dirt, a tone above the grass
WORN_DZ = 0.10            # above grass (0.06) and yard, below the 0.13 pavement: never coplanar

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .0}


def _z(cell, x, y):
    """ground + the surface lift, like props.furniture does"""
    pt = Point(x, y)
    for k, g in surfaces(cell).items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + DZ.get(k, 0.0)
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _worn(m, pts, width=2.0):
    m.drape("gravel", LineString(pts).buffer(width / 2, cap_style="flat", join_style=1), WORN_DZ, 2.0, WORN)


def _table(m, x, y, z, rot):
    """one round cafe table with 3 chairs, on the terrace paving"""
    a = math.radians(rot)
    r12 = [(x + .38 * math.cos(a + i * math.pi / 6), y + .38 * math.sin(a + i * math.pi / 6)) for i in range(12)]
    m.prism("metal", r12, z + .72, z + .75, color="#9a9c9e")           # top
    m.tube("metal_dark", [(x, y, z), (x, y, z + .72)], .04, 6, "#54565a")   # post
    m.prism("metal_dark", [(x + .22 * math.cos(a + i * math.pi / 6), y + .22 * math.sin(a + i * math.pi / 6)) for i in range(8)], z, z + .03, color="#4c4e52")
    for k in range(3):                                                   # chairs, one pulled out
        ca = a + k * 2 * math.pi / 3 + .5
        rr = .75 if k else .62
        cx, cy = x + rr * math.cos(ca), y + rr * math.sin(ca)
        s = .17
        m.box("plastic", (cx, cy, z + .44), (.36, .36, .05), math.degrees(ca), "#7d8288", bottom=False)
        m.box("plastic", (cx + .17 * math.cos(ca), cy + .17 * math.sin(ca), z + .62), (.05, .36, .36), math.degrees(ca), "#7d8288", bottom=False)
        for dx, dy in ((-.14, -.14), (-.14, .14), (.14, -.14), (.14, .14)):
            m.tube("metal_dark", [(cx + dx, cy + dy, z), (cx + dx, cy + dy, z + .42)], .015, 4, "#54565a")


def build(cell, m, lod):
    if lod:                       # far away: nothing here reads
        return
    r = rng(cell, "details")
    # ---- cafe terrace (leisure=outdoor_seating at 678,-55): tables on the paving
    for x, y, rot in ((673, -53, 20), (679, -57, 130), (675, -56, 250)):
        _table(m, x, y, _z(cell, x, y), rot + r.uniform(-14, 14))
    # ---- worn desire lines: бл.1 door to the stop, бл.20 door into the east park
    _worn(m, [(699, -82), (703, -88), (707.5, -94)])
    _worn(m, [(757, -194), (762, -188), (765.5, -182)], 1.8)


def place(cell):
    G = _z
    # east park + бл.18/19/20: no bench stands here on the map
    yield "furniture/bench", 781, -140, G(cell, 781, -140), _rot(781, -140, 770, -147), 1.0
    yield "furniture/bench", 775, -142, G(cell, 775, -142), _rot(775, -142, 762, -149), 0.96
    yield "furniture/bin_steel", 782.5, -137.5, G(cell, 782.5, -137.5), 0, 1.0
    yield "furniture/bench", 797, -87, G(cell, 797, -87), _rot(797, -87, 797, -95), 1.0
    yield "furniture/bin_steel", 798.5, -88.5, G(cell, 798.5, -88.5), 40, 1.0
    yield "furniture/bench", 760, -197, G(cell, 760, -197), _rot(760, -197, 769, -193), 1.0
    yield "furniture/bench", 762.5, -195, G(cell, 762.5, -195), _rot(762.5, -195, 771, -190), .94
    # the бл.1-3 strip: benches at the doors
    yield "furniture/bench", 697, -84, G(cell, 697, -84), _rot(697, -84, 699, -81), 1.0
    yield "furniture/bench", 658, -58, G(cell, 658, -58), _rot(658, -58, 663, -60), .97
    yield "furniture/bench", 673, -42, G(cell, 673, -42), _rot(673, -42, 670, -46), 1.0
    # east playground edge
    yield "furniture/bench", 757, -143, G(cell, 757, -143), _rot(757, -143, 750, -150), .95