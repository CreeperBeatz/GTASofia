"""Cell c04_31 (Moderno predgradie south-west edge): the village lane of worn
dirt between the small houses south of the warehouses, a service track through
the commercial yard, a footpath through the planted belt east of it, the
courtyard behind бл. 6, clothes lines strung between the houses, concrete
aprons in front of the big warehouse doors and two transformer huts.
Nothing tall near a carriageway, nothing inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DIRT_Z = 0.075       # worn dirt above the 0.06 grass / 0.04 slab patches, below the 0.08 apron
GRASS_DZ = 0.06

# worn paths: polyline, width, material, tint
PATHS = [
    # the village lane along the little houses (south of the warehouses);
    # it stops short of the shed at -899,4618
    ([(-990, 4650), (-965, 4650), (-940, 4640), (-920, 4630), (-906, 4623), (-895, 4622)], 2.0, "soil", "#b0a48e"),
    # service track into the warehouse yard
    ([(-935, 4655), (-920, 4668), (-912, 4670)], 2.6, "gravel", "#a8a094"),
    # footpath through the planted belt east of the yard
    ([(-845, 4640), (-838, 4672), (-848, 4700), (-835, 4730), (-825, 4755)], 1.6, "soil", "#ac9f88"),
    ([(-838, 4672), (-855, 4680)], 1.4, "soil", "#b2a68f"),
    # courtyard behind бл. 6, kept clear of its walls
    ([(-948, 4756), (-938, 4761), (-925, 4762), (-912, 4760), (-905, 4758)], 1.8, "soil", "#b0a48e"),
]

CLOTHESLINES = [
    ((-928, 4616), (-923, 4613)),   # south row, between two houses
    ((-948, 4742), (-942, 4740)),   # north row, by the courtyard
    ((-915, 4762), (-908, 4760)),   # north row, east end
    ((-870, 4750), (-864, 4748)),   # by the planted belt
]

HUTS = [(-925, 4700), (-950, 4700)]          # transformer huts in the open yard

APRON_BUILDINGS = ("w182528983", "w166921295", "w166925087", "w316955284")   # concrete strip on their open long side

FABRIC = ("#bdb4a4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#c6c0ae")
PATCH_DARK = ("#a89c86", "#9d998f")
PATCH_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, r, keep_out=None, patches=True):
    """A worn path: the ribbon, then a few darker / lighter pours on top.
    keep_out: shapely geometry of building footprints; the ribbon is cut by it
    so no surface ever lands inside a wall."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if keep_out is not None and not keep_out.is_empty:
        g = g.difference(keep_out)
        if g.is_empty:
            return
    m.drape(mat, g, dz, 4, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 16))):
        p = line.interpolate(r.random() * line.length)
        s, a = r.uniform(0.9, 2.0), r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(PATCH_DARK) if r.random() < .6 else r.choice(PATCH_LIGHT))


def _clothesline(m, p0, p1, r):
    """Two poles, a sagging wire and a few sheets of laundry."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    z0 = ground(x0, y0) + GRASS_DZ
    z1 = ground(x1, y1) + GRASS_DZ
    H = 1.9
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + H)], 0.045, 5, "#6b4a33")
    n = 8
    pts = [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n, z0 + (z1 - z0) * t / n + H - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal_dark", pts, 0.012, 3)
    for t in (0.2, 0.42, 0.66):
        i = int(t * n)
        x, y, z = pts[i]
        wd = 0.7 if r.random() < .5 else 1.1
        a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
        dx, dy = math.cos(a) * wd / 2, math.sin(a) * wd / 2
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - 0.9), (x - dx, y - dy, z - 0.9), color=r.choice(FABRIC))


def _hut(m, x, y, r):
    """Small transformer / pump hut: concrete box, metal door, vent."""
    z = ground(x, y)
    w, d, h = 1.8, 1.3, 1.9
    a = r.uniform(0, math.pi)
    ca, sa = math.cos(a), math.sin(a)
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.prism("concrete", P, z, z + h, color="#a8a49a")
    # door on one side
    p, q = P[0], P[1]
    m.quad("metal", (p[0], p[1], z + .05), (q[0], q[1], z + .05), (q[0], q[1], z + 1.6), (p[0], p[1], z + 1.6), color="#7d8288")
    # vent louvres near the top
    m.quad("metal_dark", (p[0], p[1], z + 1.65), (q[0], q[1], z + 1.65), (q[0], q[1], z + 1.8), (p[0], p[1], z + 1.8), color="#4a4d50")


def _keep_out(cb):
    """Union of all building footprints touching the cell (with a 25 cm margin):
    nothing of mine may drape inside a wall."""
    x0, y0, x1, y1 = cb.bounds
    gs = []
    for b in D.by_id.values():
        xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
        if max(xs) < x0 - 2 or min(xs) > x1 + 2 or max(ys) < y0 - 2 or min(ys) > y1 + 2:
            continue
        gs.append(Polygon(b.ring))
    return shapely.union_all(gs).buffer(.25) if gs else shapely.GeometryCollection()


def _apron(m, b, cb):
    """3 m concrete strip in front of the longest open side of a warehouse that
    lies wholly inside this cell (aprons stop at the cell edge)."""
    x0, y0, x1, y1 = cb.bounds
    best = None
    for e in b.edges:
        if e["party"] >= .5:
            continue
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        L = math.dist(p, q)
        if L < 6:
            continue
        n = e["normal"]
        far = [(p[0] + n[0] * 3, p[1] + n[1] * 3), (q[0] + n[0] * 3, q[1] + n[1] * 3)]
        if not all(x0 + .3 <= fx <= x1 - .3 and y0 + .3 <= fy <= y1 - .3 for fx, fy in [*far, p, q]):
            continue
        if best is None or L > best[0]:
            best = (L, p, q, n)
    if best is None:
        return
    L, p, q, n = best
    ring = [p, q, (q[0] + n[0] * 3, q[1] + n[1] * 3), (p[0] + n[0] * 3, p[1] + n[1] * 3)]
    m.drape("concrete", shapely.Polygon(ring), 0.09, 4, "#9c988e")


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell)
    cb = cell_box(cell)
    keep = _keep_out(cb)
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, r, keep)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)
    for x, y in HUTS:
        _hut(m, x, y, r)
    for bid in APRON_BUILDINGS:
        b = D.by_id.get(bid)
        if b is not None:
            _apron(m, b, cb)


def _surf_z(cell, x, y):
    """ground + the height of the surface class it stands on."""
    S = surfaces(cell)
    for k in ("pavement", "path_paved", "parking"):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    r = rng(cell, "detail")
    # benches on the footpath through the planted belt and in the north courtyard
    yield "furniture/bench", -845.5, 4668.0, _surf_z(cell, -845.5, 4668.0), 250.0, 0.95
    yield "furniture/bench", -836.5, 4724.0, _surf_z(cell, -836.5, 4724.0), 65.0, 1.0
    yield "furniture/bench", -930.0, 4760.0, _surf_z(cell, -930.0, 4760.0), 155.0, 0.92
    # one steel bin where the lane meets the courtyard
    yield "furniture/bin_steel", -920.0, 4760.5, _surf_z(cell, -920.0, 4760.5), r.uniform(0, 360), 1.0