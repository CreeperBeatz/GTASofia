"""c25_21 - Oborishte North-West, the streets around church Sveta Paraskeva (Tsar Simeon,
Georgi S. Rakovski, Georgi Benkovski, Budapest, 11-ti Avgust). Old central Sofia: villas and
small co-op blocks, a church yard with lawns and flower beds, the college yard with a small
playground, worn paths and a few benches the map data has no points for.
Everything is placed by hand from the frozen map; nothing new is invented."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

# --- ground classes that are open ground (props and paths may stand here)
OPEN = ("yard", "grass", "parking", "bare", "path_unpaved")
_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "parking": .0, "bare": .0, "path_unpaved": .02}

FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#a83a5a", "#c96a3b", "#c2b04a"]
GRAVEL = "#cfc8ba"


def _sf(cell):
    return surfaces(cell)


def _cls(cell, x, y):
    p = Point(x, y)
    for k in OPEN + ("pavement", "path_paved", "carriageway", "building"):
        g = _sf(cell).get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _open_union(cell):
    g = [ _sf(cell)[k] for k in OPEN + ("pavement",) if _sf(cell).get(k) is not None ]
    u = shapely.union_all(g) if g else shapely.Polygon()
    b = _sf(cell).get("building")
    if b is not None:
        u = u.difference(b)
    shapely.prepare(u)
    return u


def _z(cell, x, y, dz=.06):
    c = _cls(cell, x, y)
    return float(ground(x, y)) + (dz if c is None else _DZ.get(c, .06))


def _path(m, cell, pts, w=2.0):
    """Worn gravel path: buffer the line, keep only open ground, drape just above the yard."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(_open_union(cell))
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > .5:
            m.drape("gravel", q, .085, 2, GRAVEL)


def _bed(m, cell, x0, y0, x1, y1, r):
    """Flower bed: low kerb ring, soil, flower clumps. Clipped to open ground."""
    g = box(x0, y0, x1, y1).intersection(_open_union(cell))
    if g.is_empty or g.area < 4:
        return
    if g.geom_type != "Polygon":
        g = max(shapely.get_parts(g), key=lambda p: p.area)
    m.drape("soil", g, .09, 2)
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .17), (-.05, .17)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .06, caps=False, color="#b5ad9c")
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(int(g.area * 3)):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)):
            continue
        w, h = r.uniform(.28, .5), r.uniform(.16, .3)
        col = r.choice(FLOWERS)
        z = float(ground(cx, cy)) + .09
        for rot in (0, math.pi / 2):                       # two crossed quads: a clump of flowers
            ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            A, B = (cx - ca, cy - sa, z), (cx + ca, cy + sa, z)
            C, Dq = (cx + ca, cy + sa, z + h), (cx - ca, cy - sa, z + h)
            m.tri("plastic", [A, B, C, A, C, Dq, C, B, A, Dq, C, A], None, col)
    return g


def _line(m, x0, y0, x1, y1, n=2):
    """Clothes line: two poles and a couple of sagging lines between them."""
    z0 = float(ground(x0, y0)); z1 = float(ground(x1, y1))
    m.tube("wood", [(x0, y0, z0 + .05), (x0, y0, z0 + 1.9)], .035, 5)
    m.tube("wood", [(x1, y1, z1 + .05), (x1, y1, z1 + 1.9)], .035, 5)
    for k in range(1, n + 1):
        f = k / (n + 1)
        pts = []
        for t in (0, .25, .5, .75, 1.0):
            x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
            z = z0 + (z1 - z0) * t + 1.85 - .12 * math.sin(math.pi * t) * (1 - abs(f - .5))
            pts.append((x, y, z))
        m.tube("metal", pts, .008, 4, caps=False)


def build(cell, m, lod):
    if lod:                       # lod 1: nothing, the props carry the place
        return
    r = rng(cell, "detail")
    # ---- church Sveta Paraskeva: worn paths, flower beds
    _path(m, cell, [(3326, 2659), (3324.5, 2650), (3322, 2644.5)], 2.2)          # from Tsar Simeon to the church door
    _path(m, cell, [(3283, 2608), (3295, 2614), (3306, 2620)], 1.8)              # south lawn, towards the church yard
    _bed(m, cell, 3327.5, 2651, 3333, 2657, r)                                   # east of the church
    _bed(m, cell, 3295, 2605, 3302, 2611, r)                                     # south lawn
    # ---- college yard: small playground (osm has leisure=playground here)
    g = box(3271.5, 2637, 3279.5, 2647).intersection(_open_union(cell))
    if not g.is_empty:
        m.drape("sand", g, .09, 2, "#dde2e0")
        ring = list(g.exterior.coords)
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)], ring, closed=True,
                z=lambda xs, ys: ground(xs, ys) + .0, caps=False, color="#c2bbac")
    # ---- worn paths between the big northern blocks and the service road
    _path(m, cell, [(3305, 2711), (3290, 2712), (3280, 2725), (3272.5, 2726)], 1.8)
    # ---- clothes lines in the house gardens
    _line(m, 3236, 2624, 3241.5, 2624, 2)
    _line(m, 3236, 2628.5, 3241.5, 2628.5, 1)
    _line(m, 3218, 2666, 3223, 2666, 1)


def place(cell):
    r = rng(cell, "props")
    U = _open_union(cell)

    def ok(x, y, lane_margin=.3):
        if not U.contains(Point(x, y)):
            return False
        if R.in_lane(x, y, lane_margin):
            q = R.push_out(x, y, .55)
            return q if q and U.contains(Point(*q)) else None
        return (x, y)

    def put(name, x, y, rot, sc=1.0, dz=None):
        p = ok(x, y)
        if not p:
            return
        if isinstance(p, tuple):
            x, y = p
        if dz is None:
            dz = _DZ.get(_cls(cell, x, y), .06)
        yield name, x, y, float(ground(x, y)) + dz, rot, sc

    # benches: on the church lawns, by the playground, in the big yard, by the parking court
    for x, y, rot in [(3327, 2647, 180), (3289, 2612, 90), (3274, 2635.3, 90), (3272, 2727, 0), (3220, 2665.5, 180), (3323.5, 2656.5, 250)]:
        yield from put("furniture/" + ("bench_iron" if r.random() < .5 else "bench"), x, y, rot, .92 + .16 * r.random())
    # bins
    for x, y in [(3324, 2657.5), (3281.5, 2641), (3270, 2631.5)]:
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))
    # group of waste containers by the service road, next to the parking entrance
    ca = math.radians(187)
    for i, (nm) in enumerate(("container", "container", "container_green")):
        x, y = 3329.5 + math.cos(ca) * 1.7 * i, 2712.5 + math.sin(ca) * 1.7 * i
        yield from put("furniture/" + nm, x, y, 187 + r.uniform(-4, 4), dz=0.0)
    yield from put("furniture/trashbag", 3331.4, 2711.2, r.uniform(0, 360), r.uniform(.8, 1.1), 0.0)
    # bollards at the foot of the private parking court (Benkovski 32-37),
    # along its east edge (court ring runs 3235.6,2673 -> 3234.2,2684.1)
    for x, y in ((3236.1, 2675), (3235.7, 2678), (3235.2, 2681)):
        yield from put("furniture/bollard", x, y, 0)
    # playground equipment on the sand bed (the point says leisure=playground)
    yield from put("furniture/swing", 3274, 2641, 0, .82, .09)
    yield from put("furniture/slide", 3277.5, 2644, 200, .82, .09)
    # shrubs in the flower beds and along the playground
    for x, y in [(3328.5, 2652.5), (3331.5, 2653), (3329, 2655.5), (3332, 2656),
                 (3296.5, 2606.5), (3299.5, 2607.5), (3301, 2610), (3297, 2610),
                 (3270.8, 2647.5), (3279.8, 2637.8), (3276, 2648.8)]:
        yield from put("trees/shrub", x, y, r.uniform(0, 360), r.uniform(.7, 1.0))