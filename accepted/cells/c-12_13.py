"""c-12_13 — the quiet north-east edge of Ovcha Kopel 2: eatery row on the old
boulevard service road, the Александрия hotel, two warehouses and the trailheads of
Юбилейна гора. Mostly wood and scrub; the built part is low and dusty.

What this file adds: dirt paths worn to the eatery doors and to the two forest
trailheads, and the few pieces of furniture a real trailhead collects — an info
board, a bench, a steel bin — plus a bike rack at the hotel.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, cells stand alone)
_KEYS = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement",
         "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed", "wood",
         "grass", "bare", "industrial", "yard")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
       "wood": .06, "parking": .0, "carriageway": .0, "industrial": .0, "bare": .0, "playground": .06}

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _KEYS:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None

def _worn(m, pts, width=1.4, dz=.09, color="#e2d8c4"):
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    m.ribbon("gravel", out, width, lambda xs, ys: ground(xs, ys) + dz, color)

def _apron(m, x, y, r=1.3, dz=.09, color="#e2d8c4"):
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in
            [2 * math.pi * k / 10 for k in range(10)]]
    m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + dz, color=color)

def _trailpost(m, x, y, r):
    """wooden trail marker: a post with a small faded board, like the forest edge ones"""
    z = ground(x, y)
    m.tube("wood", [(x, y, z), (x, y, z + 1.5)], .06, 6, "#6d5a41")
    m.box("wood", (x, y, z + 1.35), (.06, .8, .3), color=r.choice(("#7c6a54", "#6d5a41")))

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(cell, "c12_13")
    fine = (lod == 0)
    # eatery row: short spur to each door
    _worn(m, [(-4086.0, 1060.0), (-4083, 1056), (-4076, 1051), (-4069, 1047), (-4065, 1046)], 1.3)
    _worn(m, [(-4069, 1047), (-4066, 1043), (-4063, 1040)], 1.0)             # spur to the parking
    _worn(m, [(-4106.0, 1066.0), (-4110, 1070), (-4113, 1072)], 1.2)          # hotel door
    _worn(m, [(-4004.0, 1066.0), (-4007, 1064), (-4009, 1063)], 1.2)          # eastern eatery
    # trailheads of Юбилейна гора: the mapped points lie north of this cell's
    # border, so the dirt and the furniture stop at the edge and the paths
    # module carries the trails on into the next cell
    _worn(m, [(-4074.0, 1196.0), (-4077, 1200), (-4080, 1201)], 1.2)
    _worn(m, [(-4110.0, 1196.0), (-4114, 1200), (-4117, 1201)], 1.2)
    if fine:
        for (x, y) in ((-4083, 1056), (-4113, 1072), (-4009, 1063), (-4074, 1196), (-4110, 1196),
                       (-4082.6, 1054.5), (-4064.3, 1047.6)):
            _apron(m, x, y, 1.1)
        _trailpost(m, -4075.5, 1195.0, r)
        _trailpost(m, -4111.5, 1195.0, r)

# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if R.in_lane(x, y, .3):
            return False
        return _cls(sf, x, y) != "building"
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), .06)
    items = [
        # trailhead 1, at the cell edge where the forest path enters
        ("furniture/info_board", -4076.0, 1196.0, 280, 1.0),
        ("furniture/bench", -4074.0, 1196.0, 90, 1.0),
        ("furniture/bin_steel", -4075.0, 1194.0, 0, 1.0),
        # trailhead 2
        ("furniture/info_board", -4112.0, 1196.0, 280, 1.0),
        ("furniture/bench", -4110.0, 1196.0, 90, 1.0),
        ("furniture/bin_steel", -4111.0, 1194.0, 0, 1.0),
        # eatery row: bench and bin by the middle restaurant
        ("furniture/bench", -4064.0, 1049.0, 65, 1.0),
        ("furniture/bin_steel", -4062.0, 1049.0, 0, 1.0),
        # hotel: bikes against the wall side, bench turned to the door
        ("furniture/bike_rack", -4108.0, 1068.0, 30, 1.0),
    ]
    for nm, x, y, rot, k in items:
        if ok(x, y):
            yield nm, x, y, z(x, y), rot, k