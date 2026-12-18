"""c20_27: around the DKTs 7 polyclinic, the tram stop and the TMI memorial.

Adds what the map data leaves empty: worn footpaths from the tram stop to the
polyclinic and to the Tsar Boris III memorial, a row of three flagpoles with
Bulgarian flags on the plaza at the north end, and benches by the memorial.
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import ground, rng, surfaces

# ---------------------------------------------------------------- constants
# flagpoles: x, y, height, direction the flag flies (deg)
FLAGPOLES = [((2260.6, 3978.1), 7.2, 205.0), ((2262.5, 3976.8), 7.2, 192.0), ((2264.0, 3975.7), 7.2, 180.0)]
FLAG_L, FLAG_BAND = 2.4, 0.5          # Bulgarian tricolour, 3:5, hung from the top
BULGARIAN = (("#e8e6e1", 0.0), ("#2f7d51", 1.0), ("#b23a30", 2.0))   # white / green / red
# worn paths: polyline routes
PATHS = [
    # tram stop -> DKTs 7 entrance
    ([(2276.8, 3892.5), (2262.0, 3890.5), (2248.0, 3890.0), (2235.0, 3890.5),
      (2222.0, 3890.8), (2216.0, 3891.2)], 1.8),
    # tram stop -> TMI memorial, crossing the yard road
    ([(2276.8, 3892.5), (2282.0, 3899.0), (2295.0, 3908.0), (2310.0, 3922.0),
      (2322.0, 3936.0), (2329.4, 3944.5)], 1.5),
]
# benches: position, what they look at
BENCHES = [((2326.0, 3943.0), (2328.6, 3945.8)), ((2331.0, 3943.0), (2328.6, 3945.8)),
           ((2279.5, 3891.0), (2276.8, 3892.5))]
SOIL_TINT = "#ddd7ca"
PATH_Z = 0.10                          # above yard/grass (0.06), below 0.2

_DZ = dict((("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
            ("path_unpaved", .02), ("grass", .06), ("wood", .06), ("playground", .06),
            ("pitch", .06), ("flowerbed", .06), ("yard", .06)))


def _cls(S, x, y):
    for k in ("building", "carriageway", "tram_bed", "water", "parking", "industrial") + tuple(_DZ):
        g = S.get(k)
        if g and g.contains(Point(x, y)):
            return k
    return "grass"


def _worn(S, routes):
    cut = S.get("building")
    out = []
    for r, w in routes:
        g = LineString(r).buffer(w / 2, cap_style=2, join_style=2)
        if cut is not None:
            g = g.difference(cut.buffer(.4))
        if not g.is_empty:
            out.append(g)
    if not out:
        return None
    g = shapely.union_all(out)
    return None if g.is_empty else g


def _flagpole(m, x, y, h, rot, r):
    """Silver pole on a concrete base, Bulgarian tricolour hanging from the top."""
    z = float(ground(x, y))
    m.tube("concrete", [(x, y, z - .02), (x, y, z + .3)], .13, sides=10, color="#b9b6ae")
    m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .045, sides=8, color="#d9d9d6")
    m.tube("metal", [(x, y, z + h), (x, y, z + h + .14)], .055, sides=8, color="#c9c9c6")
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)                 # flight direction
    sag = r.uniform(.12, .25)
    for color, i in BULGARIAN:
        zt = z + h - .2 - i * FLAG_BAND               # top edge of this band
        zb = zt - FLAG_BAND
        for t0, t1, d0, d1 in ((0.0, .55, 0.0, .3), (.55, 1.0, .3, 1.0)):
            p = lambda t, zz: (x + ux * FLAG_L * t + .05, y + uy * FLAG_L * t + .05, zz)
            m.quad("fabric", p(t0, zt - d0 * sag), p(t0, zb - d0 * sag),
                   p(t1, zb - d1 * sag), p(t1, zt - d1 * sag), color=color)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    S = surfaces(cell)
    r = rng(cell, "detail")

    g = _worn(S, PATHS)
    if g is not None:
        hard = [S[k] for k in ("carriageway", "pavement", "path_paved", "tram_bed", "steps") if S.get(k) is not None]
        road = S.get("carriageway")
        if road is not None:
            m.drape("soil", g.intersection(road), 0.03, 2, SOIL_TINT)
        keep = g.difference(shapely.union_all(hard)) if hard else g
        if not keep.is_empty:
            m.drape("soil", keep, PATH_Z, 2, SOIL_TINT)

    for (x, y), h, rot in FLAGPOLES:
        _flagpole(m, x, y, h, rot + r.uniform(-6, 6), r)


# ---------------------------------------------------------------- place
def place(cell):
    from ks import roads as RO
    S = surfaces(cell)
    for (x, y), (fx, fy) in BENCHES:
        if RO.in_lane(x, y, .25):
            continue
        rot = math.degrees(math.atan2(fy - y, fx - x))
        yield "furniture/bench", x, y, float(ground(x, y)) + _DZ.get(_cls(S, x, y), .06), rot, .92 + .16 * rng(x, y, "b").random()