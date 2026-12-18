"""c34_16: the dense Oborishte south-east quarter (Sultan Tepe / Vasil Drumev / Cherkovna).

The map already has the 1943 wedge block with its eight shops, the garage rows and the
co-op housing. This cell adds the street life the map cannot store: brick planters and
shrubs along the market's Oborishte frontage, café tables and benches on the pavement
of cobbled Vasil Drumev, an info board and a postbox by the market, a bike rack and a
bin in the service yard, and worn gravel where the garage yards have been used hard.

Nothing moves a building, a road or a mapped tree; objects stay out of the lanes.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c34_16"


def _sur(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "steps", "parking", "path_unpaved", "grass", "yard", "bare", "carriageway"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    return ground(x, y) + {"pavement": .13, "path_paved": .13, "steps": .13, "parking": .0,
                           "path_unpaved": .02, "grass": .06, "yard": .06, "bare": .06, "carriageway": .0}.get(c, .06)


def _free(cell, x, y, gap=.5):
    if R.in_lane(x, y, gap):
        return False
    pt = shapely.Point(x, y)
    for b in D.in_cell("buildings", cell):
        if b.poly().contains(pt):
            return False
    for p in D.points.get("tree", []):
        if p["cell"] == cell and math.dist((p["x"], p["y"]), (x, y)) < 1.0:
            return False
    return True


def _planter(m, x, y, L=2.4, W=1.1, h=.5, rot=0.0):
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    inner = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-L / 2 + .12, -W / 2 + .12), (L / 2 - .12, -W / 2 + .12), (L / 2 - .12, W / 2 - .12), (-L / 2 + .12, W / 2 - .12))]
    m.polygon("soil", inner, z + h - .06)
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        m.quad("brick", (a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + h), (a[0], a[1], z + h))
    m.polygon("brick", ring, z + h, [inner])


def build(cell, m, lod):
    sf = _sur(cell)
    r = rng(cell, "c34_16")

    # ---- worn gravel in the garage yards between the rows
    for g in ((5012, 1720), (5112, 1725), (5118, 1750)):
        if not _free(cell, *g, gap=.2):
            continue
        q = shapely.Point(*g).buffer(r.uniform(3.0, 5.0), resolution=8)
        for k in ("building", "carriageway", "pavement", "path_paved", "water"):
            gg = sf.get(k)
            if gg is not None and not gg.is_empty:
                q = q.difference(gg)
        if q.area > 6:
            m.drape(r.choice(["gravel", "paving_slab"]), q, .07, step=2.0)

    if lod > 0:
        return

    # ---- brick planters along the market frontage on Oborishte (facade (5156,1776)->(5078,1789))
    line = shapely.LineString([(5156, 1776), (5078, 1789)])
    rot = math.degrees(math.atan2(1789 - 1776, 5078 - 5156))       # parallel to the facade
    for t in (12, 26, 40, 54, 68):
        p = line.interpolate(t).coords[0]
        nx, ny = .164, .986                                        # outwards, north towards Oborishte
        x, y = p[0] + nx * 2.2, p[1] + ny * 2.2
        if _free(cell, x, y, .6):
            _planter(m, x, y, 2.2, 1.0, .5, rot)
            for i in range(3):
                u = -0.7 + i * .7
                a = math.radians(rot)
                _shrubs.append((x + u * math.cos(a), y + u * math.sin(a)))

    # ---- a pair of planters framing the market corner at Cherkovna (facade (5154,1755)->(5156,1776))
    for t in (5, 15):
        p = shapely.LineString([(5154, 1755), (5156, 1776)]).interpolate(t).coords[0]
        x, y = p[0] + 2.0, p[1]
        if _free(cell, x, y, .6):
            _planter(m, x, y, 2.0, 1.0, .5, 0)
            for i in range(3):
                _shrubs.append((x - 0.6 + i * .6, y))


_shrubs = []


def place(cell):
    sf = _sur(cell)
    r = rng(cell, "place16")
    _shrubs.clear()
    build(cell, _Dummy(), 0)
    for x, y in _shrubs:
        yield "trees/shrub_b", x, y, ground(x, y) + .4, r.uniform(0, 360), r.uniform(.3, .42)

    # ---- cafe tables on the pavement of Vasil Drumev (west side, under the windows)
    for (x, y, rot) in ((5067.0, 1781.0, 20), (5068.0, 1790.0, 160)):
        if _free(cell, x, y, .35):
            yield "furniture/picnic_table", x, y, _z(sf, x, y), rot, 1.0
    for (x, y, rot, nm) in ((5074.0, 1775.0, 270, "furniture/bench_iron"), (5065.0, 1768.0, 90, "furniture/bench"),
                            (5130.0, 1758.0, 90, "furniture/bike_rack"), (5133.5, 1760.0, 90, "furniture/bin_steel")):
        if _free(cell, x, y, .35):
            yield nm, x, y, _z(sf, x, y), rot + r.uniform(-4, 4), 1.0

    # ---- info board + postbox on the Oborishte pavement by the market
    for (x, y, rot, nm) in ((5132.0, 1792.0, 190, "furniture/info_board"), (5104.0, 1796.0, 190, "furniture/postbox")):
        if _free(cell, x, y, .5):
            yield nm, x, y, _z(sf, x, y), rot, 1.0


class _Dummy:
    """A mesh that throws geometry away: build() needs one to compute its shrub spots."""
    def __getattr__(s, k):
        return lambda *a, **kw: None