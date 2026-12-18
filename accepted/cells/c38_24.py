"""c38_24 - Suhata reka NW: the villa streets east of the school. Densely built - the houses
stand on the pavement, so there are no front-garden walks; what this cell adds is the school
yard's worn path through the grass, benches and bins in the tree groves by Angel voyvoda,
a bin at the bus stop on Prof. Ivan Shishmanov and bike racks by the school and the 8-storey
point block. All sizes in metres; heights from ground(x, y)."""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

PATH_DZ = .18          # worn paving sits clearly above the yard patches (grass .06, apron .08)

# the worn path through the school yard: from the east facade of the school, past the
# courts, into the tree grove on the Angel voyvoda footway
YARD_PATH = ((5857.5, 3292.0), (5866.0, 3298.0), (5874.0, 3304.0), (5879.0, 3311.0), (5880.5, 3315.5))


def _cls(sf, x, y):
    for c, g in sf.items():
        if g.contains(Point(x, y)):
            return c
    return None


def _free(sf, x, y):
    """Where a person or a bench may stand: out of the traffic lanes and off built ground."""
    if R.in_lane(x, y, .5):
        return False
    return _cls(sf, x, y) not in ("building", "carriageway", "tram_bed", "water", "cut",
                                  "pitch", "playground", "steps")


def _spot(sf, x, y, want=5.0):
    """Nearest standable spot within `want` m of (x, y)."""
    if _free(sf, x, y):
        return (x, y)
    for r in np.arange(1.0, want, .75):
        for a in range(0, 360, 30):
            xx, yy = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            if _free(sf, xx, yy):
                return (xx, yy)
    return None


def build(cell, m, lod):
    if lod:
        return                                        # nothing but near detail here
    cb = cell_box(cell)
    sf = surfaces(cell)
    r = rng(cell, "c38_24")
    line = LineString(YARD_PATH)
    g = line.buffer(.8, cap_style=2, join_style=1).intersection(cb)
    for bad in ("carriageway", "building", "pitch", "water"):     # keep off lanes and the courts
        b = sf.get(bad)
        if b is not None and not b.is_empty:
            g = g.difference(b)
    if not g.is_empty and g.area > 1:
        # worn slabs with a couple of cracked, discoloured patches
        m.drape("paving_slab", g, PATH_DZ, 2, "#d2cec5")
        for _ in range(4):
            p = line.interpolate(r.random(), normalized=True)
            px, py = p.x + r.uniform(-.5, .5), p.y + r.uniform(-.5, .5)
            q = Point(px, py).buffer(r.uniform(.35, .7), resolution=6).intersection(g)
            if not q.is_empty and q.area > .1:
                m.drape("paving", q, PATH_DZ + .005, 2, r.choice(("#b9b3a6", "#c4bcb0")))


def place(cell):
    sf = surfaces(cell)
    line = LineString(YARD_PATH)

    def z_at(x, y):
        """Prop base height: on the worn path .18, on pavement .13, on grass/yard .06."""
        if line.distance(Point(x, y)) < 1.1:
            return float(ground(x, y)) + PATH_DZ
        c = _cls(sf, x, y)
        return float(ground(x, y)) + (.13 if c in ("pavement", "path_paved") else .06)

    rot_to = lambda x, y, tx, ty: math.degrees(math.atan2(ty - y, tx - x))

    # school yard: bench under the grove looking back at the courts, bin by the path
    s = _spot(sf, 5886.0, 3296.0, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z_at(*s), rot_to(s[0], s[1], 5868.0, 3296.0), 1.0
    s = _spot(sf, 5883.5, 3300.0, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z_at(*s), 0, 1.0

    # school south side (green by the trees): bike rack for the pupils + a bench
    s = _spot(sf, 5841.0, 3304.0, 3.0)
    if s:
        yield "furniture/bike_rack", s[0], s[1], z_at(*s), 5, 1.0
    s = _spot(sf, 5845.5, 3305.5, 3.0)
    if s:
        yield "furniture/bench", s[0], s[1], z_at(*s), rot_to(s[0], s[1], 5830.0, 3300.0), 1.0

    # tree grove on the Angel voyvoda footway: bench facing the street, bin beside it
    s = _spot(sf, 5886.2, 3314.6, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z_at(*s), rot_to(s[0], s[1], s[0], s[1] + 6.0), 1.0
    s = _spot(sf, 5889.5, 3314.0, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z_at(*s), 0, 1.0

    # bus stop on Prof. Ivan Shishmanov (shelter is placed by the furniture module): a bin
    s = _spot(sf, 5809.3, 3327.0, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z_at(*s), 0, 1.0

    # 8-storey point block on Angel voyvoda: bike rack at its foot
    s = _spot(sf, 5862.5, 3327.5, 3.0)
    if s:
        yield "furniture/bike_rack", s[0], s[1], z_at(*s), 90, 1.0