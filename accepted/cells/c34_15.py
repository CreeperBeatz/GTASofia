"""c34_15: the court / university block on buл. Евлоги и Христо Георгиеви 82.

The mapped facts do the heavy lifting (courthouse, two university buildings, the 1962
brick blocks on Cherkovna, guardhouses at the gate). This cell adds what the map cannot
know: the worn gravel of the gate yard and the back strips, brick-edged flower beds on
the courthouse courtyard facade, and the small street furniture that makes the gate
corner read as a waiting place (bollards, a bench, a bin, a bike rack).

Nothing here moves a building, a road or a mapped tree; everything stands on open
ground outside the traffic lanes.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c34_15"


def _sur(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    """Surface class under a point, priority order (paved first)."""
    pt = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "steps", "parking", "path_unpaved", "grass", "yard", "bare"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    return ground(x, y) + {"pavement": .13, "path_paved": .13, "steps": .13, "parking": .0,
                           "path_unpaved": .02, "grass": .06, "yard": .06, "bare": .06}.get(c, .06)


def _free(cell, x, y, gap=.5):
    """True where a small object may stand: no lane, no building, no mapped trunk."""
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


def _planter(m, sf, x, y, L=2.4, W=1.2, h=.45, rot=0.0):
    """A brick-edged flower bed with soil; the shrubs that fill it are props."""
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
    r = rng(cell, "c34_15")

    # ---- worn gravel where the gate yard's shortcuts cross the grass
    for g in ((5124, 1533), (5130, 1560), (5126, 1588)):
        if not _free(cell, *g):
            continue
        q = shapely.Point(*g).buffer(r.uniform(2.2, 3.4), resolution=8)
        for k in ("building", "carriageway", "pavement", "path_paved", "parking", "water"):
            gg = sf.get(k)
            if gg is not None and not gg.is_empty:
                q = q.difference(gg)
        if q.area > 4:
            m.drape("gravel", q, .07, step=2.0)

    if lod > 0:
        return

    # ---- flower beds on the courthouse courtyard facade, along the car park edge
    for (x, y) in ((5098.5, 1564.0), (5098.5, 1557.0)):
        if _free(cell, x, y, .8):
            _planter(m, sf, x, y, 2.4, 1.2, .5, 90)               # long axis north-south
            for i in range(4):                                    # shrubs inside
                u = -0.9 + i * .6
                _shrub_yields.append((x + u * math.cos(math.radians(90)), y + u * math.sin(math.radians(90))))


_shrub_yields = []                                                 # filled in build(), read by place()


def place(cell):
    sf = _sur(cell)
    r = rng(cell, "place15")
    _shrub_yields.clear()
    build(cell, _Dummy(), 0)                                       # rebuild so the shrub list is fresh
    for x, y in _shrub_yields:
        yield "trees/shrub_b", x, y, ground(x, y) + .38, r.uniform(0, 360), r.uniform(.3, .42)

    # bench, bin and bike rack on the yard corner beside the gate drive
    for (x, y, rot, nm) in ((5147.5, 1541.2, 180, "furniture/bench_iron"), (5146.0, 1543.5, 180, "furniture/bin_steel"),
                            (5143.0, 1546.0, 90, "furniture/bike_rack")):
        if _free(cell, x, y, .4):
            yield nm, x, y, _z(sf, x, y), rot + r.uniform(-3, 3), 1.0

    # bollards keeping the drive traffic off the bench corner
    for (x, y) in ((5142.0, 1541.5), (5144.5, 1541.5)):
        if _free(cell, x, y, .3):
            yield "furniture/bollard", x, y, ground(x, y) + .06, 0, 1.0


class _Dummy:
    """A mesh that throws geometry away: build() needs one to compute its shrub spots."""
    def __getattr__(s, k):
        return lambda *a, **kw: None