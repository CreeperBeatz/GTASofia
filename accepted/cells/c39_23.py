"""c39_23 - Suhata reka NW: Georgi Asparuhov (Gundi) memorial corner by the stadium and the
stadium entrance aprons. The statue itself is placed by the furniture module; this cell adds
the worn paving apron it stands on, benches for whoever comes to look, and a bin by the
south entrance. All sizes in metres; heights from ground(x, y)."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall

PATH_DZ = .18          # worn paving sits clearly above the yard patches (grass .06)
APRON_DZ = .08         # memorial apron: 2 cm over the grass, no flicker, statue still seated


def _cls(sf, x, y):
    for c, g in sf.items():
        if g.contains(Point(x, y)):
            return c
    return None


def _free(sf, x, y):
    """Where a person or a bench may stand: out of the traffic lanes, off built ground,
    off the playing pitch and off the stepped terraces on the slope."""
    from ks import roads as R
    if R.in_lane(x, y, .5):
        return False
    return _cls(sf, x, y) not in ("building", "carriageway", "tram_bed", "water", "cut",
                                  "pitch", "playground", "steps")


def _spot(sf, x, y, want=6.0):
    """Nearest standable spot within `want` m of (x, y)."""
    if _free(sf, x, y):
        return (x, y)
    for r in np.arange(1.0, want, .75):
        for a in range(0, 360, 30):
            xx, yy = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            if _free(sf, xx, yy):
                return (xx, yy)
    return None


# memorial statue position (D.points "memorial", Георги Аспарухов - Гунди)
MX, MY = 6005.88, 3016.21


def build(cell, m, lod):
    if lod:
        return                                        # nothing but near detail here
    cb = cell_box(cell)
    sf = surfaces(cell)
    # worn apron around the statue: a slightly irregular circle so it reads as real paving,
    # laid at apron level (2 cm over the grass) - the statue plinth stays seated in it
    r = rng(cell, "gundi")
    pts = []
    for a in range(0, 360, 24):
        rad = 3.1 + r.uniform(-.25, .3)
        pts.append((MX + rad * math.cos(math.radians(a)), MY + rad * math.sin(math.radians(a))))
    g = Polygon(pts).intersection(cb)
    if not g.is_empty and g.area > 1:
        m.drape("paving_slab", g, APRON_DZ, 2, "#d3cfc6")


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y, dz=.06: float(ground(x, y)) + dz
    rot_to = lambda x, y, tx, ty: math.degrees(math.atan2(ty - y, tx - x))

    # memorial: three iron benches in a rough arc facing the statue + an info board
    for ang in (195, 252, 312):
        a = math.radians(ang)
        s = _spot(sf, MX + 2.8 * math.cos(a), MY + 2.8 * math.sin(a), 3.0)
        if s:
            yield "furniture/bench_iron", s[0], s[1], z(*s, APRON_DZ), rot_to(s[0], s[1], MX, MY), 1.0
    s = _spot(sf, 6007.0, 3021.2, 3.0)
    if s:
        yield "furniture/info_board", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6010.5, 3024.0), 1.0

    # stadium south entrance (edge 3 @ 7.5 m, facing the approach road): bench + bin
    s = _spot(sf, 6091.3, 3011.3, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6092.4, 3013.8), 1.0
    s = _spot(sf, 6094.0, 3013.5, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z(*s, .06), 0, 1.0

    # stadium NW facade (edge 0, two entrances by the road): bench + bin in the yard strip
    s = _spot(sf, 6041.5, 3131.5, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6042.3, 3129.2), 1.0
    s = _spot(sf, 6044.0, 3132.5, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z(*s, .06), 0, 1.0

    # stadium ends of the long east facade: bench + bin in the yard corners, looking over the pitch
    s = _spot(sf, 6107.0, 3031.0, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6125.0, 3046.0), 1.0
    s = _spot(sf, 6105.2, 3032.8, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z(*s, .06), 0, 1.0
    s = _spot(sf, 6059.0, 3134.0, 3.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6080.0, 3112.0), 1.0
    s = _spot(sf, 6056.5, 3136.5, 3.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], z(*s, .06), 0, 1.0

    # south field corner by the first steps: a bench with a view over the pitch
    s = _spot(sf, 6126.0, 3019.0, 3.5)
    if s:
        yield "furniture/bench", s[0], s[1], z(*s, .06), rot_to(s[0], s[1], 6140.0, 3040.0), 1.0