"""Zoo core, entrance end: the ticket kiosk, the bus stop and the benches are there already;
what is missing is the entrance itself - a paved forecourt in front of the kiosk, four raised
flower beds flanking the walk from the stop, and a shrub in each bed."""
import shapely
from ks import D, ground, rng, surfaces

PLAZA_Z = .15        # paving slab over grass/yard: the old pavement sits at .13
BED = (2.6, 1.2, .42)   # flower bed length, width, curb height


def _open(cell):
    s = surfaces(cell)
    g = shapely.Point(1e9, 1e9)
    for k in ("grass", "yard", "bare", "industrial"):
        if k in s: g = shapely.union_all([g, s[k]])
    return g


def _beds(cell):
    """Four raised beds flanking the walk from the bus stop to the ticket kiosk
    (all on mapped grass, clear of the kiosk walls and the carriageway west of it)."""
    r = rng(cell, "beds")
    return [(x + r.uniform(-.2, .2), y + r.uniform(-.2, .2), r.uniform(0, 90))
            for x, y in ((3284.0, -2152.0), (3286.8, -2149.0), (3285.2, -2141.5), (3287.6, -2137.5))]


def build(cell, m, lod):
    if lod > 1: return
    step = 5 if lod == 0 else 10
    open_g = _open(cell)
    k = D.by_id["w1174428962"].poly()
    # paved forecourt on the open ground east of the kiosk, between it and the bus stop
    fore = shapely.box(k.bounds[2] - 1, k.bounds[1] - 2, k.bounds[2] + 12, k.bounds[3] + 26).intersection(open_g)
    if not fore.is_empty: m.drape("paving_slab", fore, PLAZA_Z, step)
    # raised beds: concrete curb, soil inside, one shrub planted in each (placed below)
    L, W, H = BED
    for x, y, rot in _beds(cell):
        z = ground(x, y)
        ca = shapely.affinity.rotate(shapely.box(x - L / 2, y - W / 2, x + L / 2, y + W / 2), rot, origin=(x, y))
        ring = list(ca.exterior.coords)[:-1]
        if lod == 0:
            m.prism("concrete", ring, z - .05, z + H, [], color="#a5a199", top=False)
            m.polygon("soil", ring, z + H - .10, color="#6b5844")
        else:
            m.prism("concrete", ring, z - .05, z + H, [], color="#a5a199", top=False)


def place(cell):
    r = rng(cell, "shrub")
    for x, y, rot in _beds(cell):
        yield "trees/shrub", x + r.uniform(-.4, .4), y + r.uniform(-.4, .4), ground(x, y), r.uniform(0, 360), .75 + .2 * r.random()