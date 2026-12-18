"""c14_24 - the school yard of ОУ „Христо Смирненски" (Slivnica 45) and the north park corner.

The shared ground modules pave the main walks and lay the yards; this file adds what the
data does not carry: worn dirt paths across the school yard where children actually walk
(gate to the main entrance, along the soccer pitch, between the two pitches), benches and
bike racks by the school gate, a bin at the bus shelter, two benches by the north
playground, and the builders' leftovers in the last free strip of the Kenar Residence
construction corner (the site itself is already built up).
"""
from shapely.geometry import LineString, Point
from ks import ground, surfaces

PATH_DZ = 0.10            # worn earth sits just above the yard patches (0.035-0.06)
PATH_W = 2.6

# worn paths across the school yard: (points, width); every one lies on the yard surface
PATHS = [
    ([(1032.5, 3231.2), (1033.5, 3233.8)], PATH_W),                    # fence gate to the main door
    ([(1043.0, 3247.0), (1046.0, 3253.0), (1049.0, 3257.0)], PATH_W),  # along the soccer pitch, west
    ([(1082.0, 3242.0), (1088.0, 3245.0)], 2.4),                       # between the two pitches
]

# props: (module/name, x, y, rot) - all checked off-lane and off-building
PROPS = [
    ("furniture/bike_rack", 1029.0, 3231.0, 90),
    ("furniture/bike_rack", 1036.0, 3231.0, 90),
    ("furniture/bin_steel", 1031.0, 3230.0, 0),
    ("furniture/bin_steel", 1035.5, 3230.0, 180),
    ("furniture/info_board", 1028.0, 3232.5, 270),
    ("furniture/bench", 1046.0, 3266.0, 0),
    ("furniture/bin_steel", 1148.5, 3352.5, 0),          # by the bus shelter
    ("furniture/bench", 1122.0, 3383.0, 135),            # north playground
    ("furniture/bench", 1117.0, 3386.0, 90),
    ("furniture/trashbag", 1190.0, 3253.0, 0),           # Kenar Residence corner
    ("furniture/block", 1185.0, 3253.5, 20),
]

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06,
       "parking": .02, "industrial": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def build(cell, m, lod):
    if lod > 1: return
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
        m.drape("soil", g, PATH_DZ, step=2.0)


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if k in _BLOCK or g is None or g.is_empty: continue
            if g.contains(p): return round(ground(x, y) + _DZ.get(k, .06), 2)
        return round(ground(x, y) + .06, 2)

    for name, x, y, rot in PROPS:
        yield name, x, y, z(x, y), rot, 1.0