"""c54_-10 - the wood wedge between bl.282 / 283 and the retail block west of it:
two worn dirt paths through the wood (from the house and from the shops towards the
mapped unpaved path), benches along the wood edge, bins at the path ends and by the
shops, waste containers at the back of the blocks, bike racks at the retail front."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "bare", "wood", "path_unpaved")


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    return sf, cls


_HS = {}
def _hs(cell):
    """Every building footprint near this cell (neighbours included), the way the
    checker sees them - geometry may not stand inside one of those."""
    if cell not in _HS:
        x0, y0, x1, y1 = cell_box(cell).bounds
        near = shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _HS[cell] = shapely.union_all(
            [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
            or [shapely.Point(1e9, 1e9)])
    return _HS[cell]


def _free(hs, x, y, gap=.4):
    return shapely.distance(hs, Point(x, y)) > gap


def _line(m, cls, pts, w=1.3, mat="soil", dz=.085):
    """A worn path along fixed points, only kept over soft ground, in contiguous runs."""
    runs, run = [], []
    for p in pts:
        if cls(*p) in SOFT: run.append(p)
        else:
            if len(run) > 1: runs.append(run)
            run = []
    if len(run) > 1: runs.append(run)
    for run in runs:
        g = shapely.LineString(run).buffer(w, cap_style=1, join_style=1)
        m.drape(mat, g, dz, 2.0, color="#c9bfa8")


def build(cell, m, lod):
    if lod: return                                    # only the near view gets the small stuff
    sf, cls = _site(cell)
    r = rng(cell, "wood")
    # worn path from the house towards the wood and the shops
    _line(m, cls, [(9070, -3497), (9072, -3486), (9078, -3474), (9086, -3466), (9098, -3462)])
    # worn path linking the retail front with the wood path
    _line(m, cls, [(9040, -3455), (9052, -3460), (9066, -3464), (9080, -3468), (9098, -3462)])


def place(cell):
    sf, cls = _site(cell)
    hs = _hs(cell)
    out = []

    def add(name, x, y, rot=0.0):
        c = cls(x, y)
        if c in _BLOCK or not _free(hs, x, y, .3): return
        if R.in_lane(x, y, .35):
            q = R.push_out(x, y, .7)
            if q is None: return
            x, y = q
        z = ground(x, y) + _DZ.get(cls(x, y), .02)
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), 1.0))

    r = rng(cell, "place")
    # benches along the wood edge, back to the wood
    for x, y, rot in ((9086.0, -3468.0, 10), (9120.0, -3462.0, -10), (9148.0, -3456.0, 15),
                      (9060.0, -3472.0, 80), (9105.0, -3465.0, 0)):
        add("furniture/bench_flat", x, y, rot + r.uniform(-6, 6))
    # bins at the ends of the paths and by the shops
    for x, y in ((9042.0, -3452.0), (9088.0, -3465.0), (9160.0, -3448.0)):
        add("furniture/bin_steel", x, y, r.uniform(0, 360))
    # waste containers at the back of the blocks
    for x, y, rot in ((9046.0, -3486.0, 90), (9152.0, -3438.0, 0)):
        add("furniture/container", x, y, rot + r.uniform(-4, 4))
    # bike racks at the retail front
    for x, y, rot in ((9016.0, -3452.0, 90), (9018.0, -3450.0, 90)):
        add("furniture/bike_rack", x, y, rot)
    return out