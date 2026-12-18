"""c20_26: the blank lawns between blocks 56A and 57.

The map data has no paths here at all - only grass and yard - but every Sofia
block is crossed by worn desire lines: playground to pavement, entrances to
the yard road, and two little playgrounds with sand under the equipment.
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import ground, rng, surfaces

# ---------------------------------------------------------------- constants
# worn paths: polyline routes, metre widths
PATHS = [
    # big playground -> pavement across the yard road
    ([(2276.0, 3737.0), (2282.0, 3738.0), (2285.5, 3738.0)], 1.5),
    # big playground -> block 57 west entrance
    ([(2266.0, 3731.0), (2255.0, 3729.0), (2242.0, 3724.0), (2228.0, 3720.0),
      (2212.0, 3718.0), (2198.6, 3717.4)], 1.7),
    # block 56A entrance -> big playground
    ([(2263.3, 3758.2), (2266.0, 3752.0), (2268.0, 3744.0), (2270.5, 3740.6)], 1.4),
    # small playground -> block 57 south entrance
    ([(2228.8, 3683.5), (2226.0, 3690.0), (2222.0, 3700.0), (2221.6, 3709.5)], 1.4),
]
# sand discs under the playgrounds: centre, radius, set size
PLAYS = [((2228.8, 3679.0), 4.4, "small"), ((2270.3, 3735.0), 5.6, "big")]
# benches: position, what they look at
BENCHES = [((2266.5, 3731.5), (2270.3, 3735.0)),
           ((2223.0, 3712.0), (2198.6, 3717.4)),
           ((2231.0, 3680.5), (2228.8, 3679.0))]
CLOTHESLINE = ((2249.0, 3748.6), (2253.4, 3745.7))   # two posts, 5.3 m apart
SOIL_TINT = "#ddd7ca"                                  # dry dusty earth, light tint only
PATH_Z, SAND_Z = 0.10, 0.08                            # above yard (0.06), below 0.2

# ------------------------------------------------------- local helpers
_DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
       ("path_unpaved", .02), ("grass", .06), ("wood", .06), ("playground", .06),
       ("pitch", .06), ("flowerbed", .06), ("yard", .06))
_DZ = dict(_DZ)


def _cls(S, x, y):
    for k in ("building", "carriageway", "tram_bed", "water", "parking", "industrial") + tuple(_DZ):
        g = S.get(k)
        if g and g.contains(Point(x, y)):
            return k
    return "grass"


def _worn(S, routes):
    """Buffered polylines minus the building footprints, unioned."""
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    S = surfaces(cell)

    # worn desire lines: on the earth 10 cm up, across asphalt barely raised
    g = _worn(S, PATHS)
    if g is not None:
        hard = [S[k] for k in ("carriageway", "pavement", "path_paved", "tram_bed", "steps") if S.get(k) is not None]
        road = S.get("carriageway")
        if road is not None:
            m.drape("soil", g.intersection(road), 0.03, 2, SOIL_TINT)
        keep = g.difference(shapely.union_all(hard)) if hard else g
        if not keep.is_empty:
            m.drape("soil", keep, PATH_Z, 2, SOIL_TINT)

    # sand under each playground set
    b = S.get("building")
    for (cx, cy), rad, _size in PLAYS:
        disc = Point(cx, cy).buffer(rad, 20)
        if b is not None:
            disc = disc.difference(b.buffer(.3))
        m.drape("sand", disc, SAND_Z, 2)

    # one clothesline in the courtyard, as in every Sofia block
    (x0, y0), (x1, y1) = CLOTHESLINE
    za, zb, H = float(ground(x0, y0)), float(ground(x1, y1)), 2.3
    m.tube("wood", [(x0, y0, za - .05), (x0, y0, za + H)], .045, sides=6, color="#8a7a66")
    m.tube("wood", [(x1, y1, zb - .05), (x1, y1, zb + H)], .045, sides=6, color="#8a7a66")
    m.tube("metal", [(x0, y0, za + H), (x1, y1, zb + H)], .012, sides=4, color="#c9c9c6")


# ---------------------------------------------------------------- place
def place(cell):
    from ks import roads as RO
    S = surfaces(cell)
    r = rng(cell, "play")
    for (cx, cy), rad, size in PLAYS:
        items = ([("swing", -95), ("slide", 25), ("climbing_frame", 155), ("seesaw", 180)]
                 if size == "big" else [("swing", -90), ("slide", 60)])
        ring = 3.4 if size == "big" else 2.8
        for nm, ang in items:
            rr = 4.6 if nm == "seesaw" else ring
            a = math.radians(ang + r.uniform(-14, 14))
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            if _cls(S, x, y) in ("building", "carriageway", "pavement", "path_paved", "parking", "tram_bed") \
                    or RO.in_lane(x, y, .25):
                continue
            rot = math.degrees(math.atan2(cy - y, cx - x)) + r.uniform(-8, 8)
            yield "furniture/" + nm, x, y, float(ground(x, y)) + SAND_Z, rot, 1.0 if size == "big" else .85
    for (x, y), (fx, fy) in BENCHES:
        if RO.in_lane(x, y, .25):
            continue
        rot = math.degrees(math.atan2(fy - y, fx - x))
        yield "furniture/bench", x, y, float(ground(x, y)) + _DZ.get(_cls(S, x, y), .06), rot, .92 + .16 * rng(x, y, "b").random()