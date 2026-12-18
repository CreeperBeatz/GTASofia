"""Cell c04_30 (Slivnica / Dertliev corner): worn dirt lanes in the courts of
the two four-storey brick blocks (Люлин 10 бл. 2 / бл. 3), clothes lines
between the houses on Майски ден, benches by the two bus stops on ул. Орион.
Nothing in a traffic lane, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DIRT_Z = 0.075       # worn dirt above the grass, below the pavement
GRASS_DZ = 0.06

# worn paths: polyline, width, material, tint
PATHS = [
    # court lane between бл. 2 and the houses to the south, ending at its wall
    ([(-912, 4459), (-905, 4461), (-902, 4459)], 1.8, "soil", "#b0a48e"),
    # court of бл. 3 towards the service road
    ([(-926, 4523), (-918, 4522), (-908, 4525)], 1.8, "soil", "#ac9f88"),
    # worn shortcut past the west end of the Billa shop
    ([(-866, 4552), (-864, 4547), (-858, 4543)], 1.6, "soil", "#b2a68f"),
]

CLOTHESLINES = [
    ((-908, 4459), (-902, 4458)),   # court of бл. 2
    ((-938, 4448), (-933, 4447)),   # open ground west of the Майски ден houses
    ((-918, 4522), (-912, 4523)),   # court of бл. 3
]

FABRIC = ("#bdb4a4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#c6c0ae")
PATCH_DARK = ("#a89c86", "#9d998f")
PATCH_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, r, keep_out=None, patches=True):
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
    for t in (0.25, 0.5, 0.75):
        i = int(t * n)
        x, y, z = pts[i]
        wd = 0.7 if r.random() < .5 else 1.1
        a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
        dx, dy = math.cos(a) * wd / 2, math.sin(a) * wd / 2
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - 0.9), (x - dx, y - dy, z - 0.9), color=r.choice(FABRIC))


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


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell)
    keep = _keep_out(cell_box(cell))
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, r, keep)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def _surf_z(cell, x, y):
    S = surfaces(cell)
    for k in ("pavement", "path_paved", "parking"):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _out(cell, x, y):
    """Nearest spot out of a traffic lane."""
    if R.in_lane(x, y):
        q = R.push_out(x, y, .55)
        if q is not None:
            return float(q[0]), float(q[1])
    return x, y


def place(cell):
    r = rng(cell, "detail")
    # benches at the two bus stops on ул. Орион (road_dir -124.3 / 143.6)
    x, y = _out(cell, -838.0, 4405.5)
    yield "furniture/bench", x, y, _surf_z(cell, x, y), 214.0, 1.0
    x, y = _out(cell, -858.5, 4511.0)
    yield "furniture/bench", x, y, _surf_z(cell, x, y), 33.0, 0.95
    # benches in the two block courts
    x, y = _out(cell, -904.0, 4460.0)
    yield "furniture/bench", x, y, _surf_z(cell, x, y), 190.0, 0.92
    x, y = _out(cell, -920.0, 4521.0)
    yield "furniture/bench", x, y, _surf_z(cell, x, y), 15.0, 1.0
    # bins by the stops and courts
    x, y = _out(cell, -834.5, 4406.0)
    yield "furniture/bin_steel", x, y, _surf_z(cell, x, y), r.uniform(0, 360), 1.0
    x, y = _out(cell, -924.0, 4526.0)
    yield "furniture/bin_steel", x, y, _surf_z(cell, x, y), r.uniform(0, 360), 1.0