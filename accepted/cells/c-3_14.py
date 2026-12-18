"""c-3_14 (бл. 519 / бл. 54 tower / градина, Ovcha kupel north): worn dirt paths
between the 519 slab, the kindergarten and the tower, a small sand playground by
the kindergarten, informal soil flowerbeds at the entrances, shop-door stubs to
the avenue pavement, benches and bins by the bus shelter and the block doors."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "industrial")
# dz of the ground cover per surface class (metres above terrain)
DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
      "bare": .04, "industrial": .04, "parking": .0, "pitch": .02, "carriageway": .0}
# dusty, not orange: shared ground cover sits at dz .06 (grass/yard), so worn
# tracks and pads are laid at .08 - two clear cm above, no z-fighting
SOIL_TINT, GRAVEL_TINT = "#c7bfab", "#d8d4ca"

# worn paths: (x, y, direction deg, max length, material, width, dz, tint)
TRACKS = [
    (-2352., 1286., 265., 20., "soil", 1.5, .08, SOIL_TINT),      # 519 south door -> kindergarten yard
    (-2276., 1258., 250., 12., "soil", 1.4, .08, SOIL_TINT),      # tower west door -> paved path
    (-2318., 1238., 20., 9., "gravel", 1.5, .08, GRAVEL_TINT),    # kindergarten -> sand playground
    (-2347., 1381., 15., 6., "soil", 1.4, .08, SOIL_TINT),        # shop w424307453 -> avenue pavement
    (-2360., 1379., 262., 6., "soil", 1.4, .08, SOIL_TINT),       # shop w424307460 -> avenue pavement
    (-2284., 1370., 250., 9., "soil", 1.2, .08, SOIL_TINT),       # house w1447190897 west door
    (-2279., 1332., 255., 8., "soil", 1.2, .08, SOIL_TINT),       # house w424307443 -> gate
    (-2266., 1372., 300., 8., "soil", 1.2, .08, SOIL_TINT),       # house w1447190896 yard door
]
# informal soil flowerbeds: (x, y, radius)
BEDS = [(-2350., 1283., 2.2), (-2322., 1285., 1.8), (-2281., 1250., 1.8),
        (-2345., 1367., 1.6), (-2368., 1377., 1.6), (-2330., 1270., 1.5)]
# sand playground by the kindergarten: centre, radii, rotation deg
PLAY = (-2309., 1233., 6.5, 4.6, 15.)

_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = shapely.box(*D.cells[cell]["bounds"]).buffer(-2.5)
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        hs = [b.poly() for b in D.buildings if near.intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        posts = [(p["x"], p["y"]) for k in ("tree", "light_pole") for p in D.points.get(k, []) if p.get("cell") == cell]
        c = _C[cell] = (preps, inner, hs, posts)
    return c

def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None

def _clear(preps, inner, hs, posts, x, y, margin, want):
    if not inner.contains(Point(x, y)): return False
    if _surf(preps, x, y) not in want: return False
    if R.in_lane(x, y, margin): return False
    p = Point(x, y)
    if any(g.distance(p) < 1.0 for g in hs): return False
    return all(math.dist((x, y), t) > 1.3 for t in posts)

def _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, dz, tint, r):
    """Worn track walking `ang` degrees until it leaves the walkable ground;
    the centreline meanders so the strip never reads as a straight wedge."""
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    px, py = -dy, dx
    w1, w2 = r.uniform(.12, .2), r.uniform(.04, .08)
    f1, f2 = r.uniform(.7, 1.2), r.uniform(2.0, 3.2)
    p1, p2 = r.uniform(0, 2 * math.pi), r.uniform(0, 2 * math.pi)
    pts, bx, by, d = [(x, y)], x, y, 0.
    while d < maxl:
        d += .9; bx += dx * .9; by += dy * .9
        off = w1 * math.sin(f1 * d + p1) + w2 * math.sin(f2 * d + p2)
        x, y = bx + px * off, by + py * off
        if not inner.contains(Point(x, y)): break
        if _surf(preps, x, y) not in WALK: break
        if R.in_lane(x, y, .2): break
        if any(g.distance(Point(x, y)) < 1.1 for g in hs): break
        pts.append((x, y))
    if len(pts) < 3: return
    m.drape(mat, LineString(pts).buffer(width / 2, cap_style=1), dz, 2., tint)

def _bed(m, x, y, rad, r):
    """Soft noisy soil ellipse."""
    n, a0, pts = 11, r.uniform(0, 2 * math.pi), []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad_i = rad * (1 + .3 * (r.random() * 2 - 1))
        pts.append((x + rad_i * math.cos(a), y + rad_i * math.sin(a) * .8))
    m.drape("soil", shapely.Polygon(pts), .05, 2., SOIL_TINT)

def build(cell, m, lod):
    if lod: return
    preps, inner, hs, posts = _ctx(cell)
    for i, (x, y, ang, maxl, mat, width, dz, tint) in enumerate(TRACKS):
        _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, dz, tint, rng(cell, i, "track"))
    for i, (x, y, rad) in enumerate(BEDS):
        if _clear(preps, inner, hs, posts, x, y, .3, WALK):
            _bed(m, x, y, rad, rng(cell, i, "bed"))
    # sand playground: gravel halo then sand on top (2 cm apart, no flicker)
    cx, cy, rx, ry, ang = PLAY
    if all(_clear(preps, inner, hs, posts, cx + rx * math.cos(math.radians(ang + t)),
                  cy + ry * math.sin(math.radians(ang + t)), .3, WALK + ("pitch",)) for t in range(0, 360, 45)):
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                 cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                for t in (2 * math.pi * i / 14 for i in range(14))]
        g = shapely.Polygon(ring)
        m.drape("gravel", g.buffer(.8), .03, 2., GRAVEL_TINT)
        m.drape("sand", g, .05, 2., "#e8ddc4")

def place(cell):
    preps, inner, hs, posts = _ctx(cell)
    def put(name, x, y, want, margin=.4, dz=None, rot=None, scale=1.0):
        if not _clear(preps, inner, hs, posts, x, y, margin, want): return
        z = ground(x, y) + (dz if dz is not None else DZ.get(_surf(preps, x, y), .06))
        if rot is None: rot = rng(name, x, y, "rot").uniform(0, 360)
        yield name, x, y, z, rot, scale
    # benches: shelter side, block door, tower, pitch edge
    yield from put("furniture/bench_iron", -2351., 1350., ("pavement", "path_paved"), dz=.13, rot=200.)
    yield from put("furniture/bench", -2281., 1251., ("pavement", "path_paved", "grass", "yard"), rot=250.)
    yield from put("furniture/bench", -2288., 1255., ("grass", "yard", "pitch"), rot=300.)
    yield from put("furniture/bench_iron", -2349., 1366., ("pavement", "path_paved"), dz=.13, rot=20.)
    # bins
    yield from put("furniture/bin_steel", -2354., 1352., ("pavement", "path_paved"), dz=.13)
    yield from put("furniture/bin_steel", -2346., 1283., WALK)
    yield from put("furniture/bin_steel", -2279., 1249., WALK)
    # kindergarten north facade shrubs + tower base + block corners
    for i, x in enumerate((-2358., -2346., -2338., -2330., -2324.)):
        yield from put("trees/shrub" if i % 2 else "trees/shrub_b", x, 1267.5, WALK, .5)
    for x, y in ((-2270., 1242.), (-2258., 1242.), (-2246., 1243.), (-2386., 1290.), (-2374., 1287.), (-2330., 1292.)):
        yield from put("trees/shrub", x, y, WALK, .5)
    # playground equipment on the sand pad
    cx, cy = PLAY[0], PLAY[1]
    if all(inner.contains(Point(x, y)) and not R.in_lane(x, y, .3) and all(g.distance(Point(x, y)) > 1. for g in hs)
           for x, y in ((cx - 2.5, cy - 2.), (cx + 3.5, cy + 3.))):
        for name, x, y, rot in (("furniture/swing", cx - 2.5, cy - 2., 195.), ("furniture/slide", cx + 3.5, cy + 3., 15.)):
            yield name, x, y, ground(x, y) + .05, rot, 1.