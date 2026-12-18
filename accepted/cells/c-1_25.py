"""c-1_25: the industrial fringe south of bul. Д-р Дертлиев - workshops and warehouses on
service roads, the last village houses by the footway, the little fenced swimming pool in
the grass, and the steel pole at -1893, 3506.

Paths are worn from the real road network to the real doors; the pool keeps its pipe fence.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "parking": .0, "industrial": .06}
_GROUT = "#6d7073"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking"))
    free = U(("yard", "grass", "bare", "industrial", "wood")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _road_net(cell):
    """polyline of every mapped road / footway in the cell, for hanging paths off"""
    ls = []
    for r in D.roads:
        if r.get("cell") == cell or cell in (r.get("cells") or []):
            pts = r.get("pts") or []
            if len(pts) > 1: ls.append(LineString([(p[0], p[1]) for p in pts]))
    return shapely.union_all(ls) if ls else LineString()


def _nearest(net, x, y, maxd=30.0):
    """the point of the road net nearest to (x, y), if it is within maxd metres"""
    p = Point(x, y)
    if net.distance(p) > maxd: return None
    q = net.interpolate(net.project(p))
    return (q.x, q.y)


def _draped(m, free, a, b, w=1.0, mat="gravel", dz=.085):
    g = LineString([a, b]).buffer(w)
    g2 = g.intersection(free)
    if not g2.is_empty and g2.area > 4:
        m.drape(mat, g2, dz, 2.0)


def _pool_fence(m, cx, cy, r, gap_a0, gap_a1):
    """low pipe fence around the pool with one open gate; posts every ~1.6 m, two rails.
    Every post stands on its own ground height (the terrain falls to the south-east)."""
    n = max(12, round(2 * math.pi * r / 1.6))
    run = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        deg = math.degrees(a) % 360
        if gap_a0 <= deg <= gap_a1:
            if len(run) > 1: _fence_run(m, run)
            run = []
        else:
            run.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if len(run) > 1: _fence_run(m, run)


def _fence_run(m, run):
    zs = [ground(x, y) for x, y in run]
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(run, run[1:])):
        m.tube("metal_dark", [(x0, y0, zs[i] + 1.0), (x1, y1, zs[i + 1] + 1.0)], .035, 5, _GROUT)
        m.tube("metal_dark", [(x0, y0, zs[i] + .5), (x1, y1, zs[i + 1] + .5)], .03, 5, _GROUT)
    for i, (x, y) in enumerate(run):
        m.tube("metal_dark", [(x, y, zs[i]), (x, y, zs[i] + 1.05)], .045, 5, _GROUT)


def _steel_pole(m, x, y, h=9.0):
    z = ground(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + h)], .11, 8, "#8d9294")
    m.box("metal", (x, y, z + h - .5), (1.5, .12, .12), color="#7c8286")          # cross-arm
    for s in (-.6, .6):
        m.tube("metal_dark", [(x + s, y, z + h - .5), (x + s, y, z + h - .2)], .04, 5)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    net = _road_net(cell)

    # ---- worn paths from every mapped door to the nearest road (houses narrow, sheds wide)
    for b in D.in_cell("buildings", cell):
        cx = sum(p[0] for p in b["ring"]) / len(b["ring"])
        cy = sum(p[1] for p in b["ring"]) / len(b["ring"])
        kind = b.get("kind")
        w = .7 if kind in ("house", "yes") else 1.3
        q = _nearest(net, cx, cy, 26.0)
        if q: _draped(m, free, (cx, cy), q, w=w)

    # ---- the pool keeps a pipe fence; gate faces the houses to the north-east
    _pool_fence(m, -1898.8, 3582.5, 3.8, 20, 80)

    # ---- steel pole in the yard (mapped point)
    _steel_pole(m, -1893.2, 3506.1, 9.0)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def near(x, y, want=None, rad=4.0):
        """first free-ground point within rad metres of (x, y)"""
        if ok(x, y, want): return (x, y)
        for rr in (.8, 1.6, 2.4, 3.2, 4.0):
            for k in range(8):
                a = k * math.pi / 4
                px, py = x + rr * math.cos(a), y + rr * math.sin(a)
                if ok(px, py, want): return (px, py)
        return None
    # bins by the house row and beside the pool gate (off the concrete rim)
    for x, y in [(-1863.5, 3566.5), (-1871.0, 3573.5), (-1894.0, 3586.0)]:
        q = near(x, y)
        if q: out.append(("furniture/bin_steel", q[0], q[1], z(q[0], q[1]), 0, 1.0))
    # waste containers and bags around the big workshops
    for x, y, rot in [(-1890.0, 3456.0, 20), (-1911.5, 3472.0, -30)]:
        if ok(x, y, ("yard", "grass", "bare", "industrial")):
            out.append(("furniture/container", x, y, z(x, y), rot, 1.0))
    for x, y in [(-1891.5, 3454.5), (-1913.0, 3469.0), (-1875.0, 3447.0)]:
        if ok(x, y, ("yard", "grass", "bare", "industrial")):
            out.append(("furniture/trashbag", x, y, z(x, y), 15, 1.0))
    if ok(-1855.5, 3417.0, ("yard", "grass", "bare", "industrial")):
        out.append(("furniture/container_green", -1855.5, 3417.0, z(-1855.5, 3417.0), 70, 1.0))
    return out
