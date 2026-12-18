"""c-15_14: hillside village edge by the ring road. Orchard plots, yard sheds, two pools
behind the commercial plots, the car-service hall. Details: worn gravel paths from the
yards to the lanes, clothes lines between the sheds, wood stacks, benches by the pools.
Nothing new invented: only what the map already says is here (sheds, houses, pools,
commercial plots, orchard trees)."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied per cell)
def _box(cell, pad=6.0): return sbox(*D.cells[cell]["bounds"]).buffer(pad)

def _roads(cell):
    b = _box(cell)
    return [(R.line(r), r) for r in D.roads if R.line(r).intersects(b)]

def _free(cell, x, y, ok_cls=("grass", "yard", "bare", "industrial", "path_unpaved")):
    """Standing spot: not in a traffic lane, not inside a building, on open ground."""
    if R.in_lane(x, y, .3): return False
    for b in D.in_cell("buildings", cell):
        if shapely.Polygon(b["ring"]).buffer(-.3).contains(Point(x, y)): return False
    sf = surfaces(cell)
    for k in ok_cls:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return True
    return False

def _worn_paths(cell, m, lod):
    """Gravel footpaths people took from the house doors to the nearest lane."""
    if lod: return
    roads = _roads(cell)
    r = rng(cell, "paths")
    for b in D.in_cell("buildings", cell):
        poly = shapely.Polygon(b["ring"])
        c = poly.centroid
        best = None
        for ln, road in roads:
            q = ln.interpolate(ln.project(c))
            d = q.distance(c)
            if 4 < d < 90 and (best is None or d < best[0]): best = (d, q)
        if not best: continue
        d, q = best
        # start at the yard edge, not inside the house
        p0 = None
        for t in [i * .5 for i in range(1, int(d * 2))]:
            p = LineString([c, q]).interpolate(min(t, d))
            if not poly.buffer(.2).contains(p): p0 = p; break
        if p0 is None: continue
        ln = LineString([p0, q]).buffer(.55 + .25 * r.random(), cap_style=1, join_style=1)
        m.drape("gravel", ln, .02, 2, "#d9d5cc")

def _line(cell, m, x, y, ang, lod, r):
    """Clothes line: two posts, one wire, a couple of cloths."""
    if lod: return
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    p1 = (x - ca * 2.2, y - sa * 2.2); p2 = (x + ca * 2.2, y + sa * 2.2)
    if not (_free(cell, *p1) and _free(cell, *p2)): return
    z = ground(x, y)
    for p in (p1, p2):
        m.box("wood", (p[0], p[1], z + 1.05), (.07, .07, 2.1), math.degrees(math.atan2(sa, ca)), "#7a6a52")
    m.tube("rail", [(p1[0], p1[1], z + 2.0), (p2[0], p2[1], z + 2.0)], .012, 4, "#8b8b8b")
    for k in range(2):
        if r.random() < .7:
            u = .3 + .4 * k
            a = (p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u)
            b = (a[0] + ca * .8, a[1] + sa * .8)
            m.quad("fabric", (a[0], a[1], z + 1.9), (b[0], b[1], z + 1.9),
                   (b[0], b[1], z + 1.15), (a[0], a[1], z + 1.15),
                   r.choice(["#e8e4da", "#c9d3d6", "#d6c9c4"]))

def _stack(cell, m, x, y, lod, r):
    """A stack of firewood / boards by the shed."""
    if lod: return
    z = ground(x, y)
    for k in range(r.randint(3, 5)):
        bx, by = x + r.uniform(-.3, .3), y + r.uniform(-.3, .3)
        if not _free(cell, bx, by): continue
        m.box("wood", (bx, by, z + .25 + .5 * k * .5),
              (.5, .42, .5), r.uniform(0, 40), r.choice(["#8a7452", "#7a6547", "#937c58"]))

# ------------------------------------------------------------------ this cell
LINES = [(-4735, 1247, 20), (-4744, 1243, 100), (-4776, 1296, 60), (-4785, 1298, 10), (-4749, 1265, 80)]
STACKS = [(-4727, 1245), (-4752, 1258), (-4770, 1295)]

def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")
    _worn_paths(cell, m, lod)
    for x, y, a in LINES:
        if _free(cell, x, y): _line(cell, m, x, y, a, lod, r)
    for x, y in STACKS:
        if _free(cell, x, y): _stack(cell, m, x, y, lod, r)

def place(cell):
    sf = surfaces(cell)
    def z(x, y):
        for k in ("pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)): return ground(x, y) + .13
        return ground(x, y) + .02
    yield "furniture/bench", -4716, 1231, z(-4716, 1231), 225, 1.0
    yield "furniture/bench_iron", -4734, 1220, z(-4734, 1220), 300, 1.0
    yield "furniture/bin_steel", -4728, 1244, z(-4728, 1244), 0, 1.0
    yield "furniture/container", -4747, 1292, z(-4747, 1292), 25, 1.0
    yield "furniture/picnic_table", -4660, 1218, z(-4660, 1218), 15, 1.0