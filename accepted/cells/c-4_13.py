"""c-4_13 (бл. 509/510/512/513/515/516/517, градина, гаражи, Ovcha kupel north):
worn dirt door tracks from every slab and garage to the paved paths, the small
playground mapped at (-2447,1045) gets a sand pad with swing, slide, seesaw and
spring rider, soil flowerbeds along the kindergarten facade, two clothes lines
in the garage yards, benches and bins by the block doors."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "industrial")
DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
      "bare": .04, "industrial": .04, "parking": .0, "pitch": .02, "carriageway": .0}
SOIL_TINT, GRAVEL_TINT = "#cbb997", "#d5cfc2"
CLOTH = ["#b7c3cc", "#d7b6ad", "#93a08e", "#c9c2b2", "#7d8fa3", "#c8b87f", "#a8b0bc", "#c2a878"]

# slabs and garages whose longest free wall gets a worn door track
DOORS = ["w167325987", "w167325996", "w167325999", "w167325997", "w167326000",
         "w167326001", "w167325994", "w167325843", "m1742521085",
         "m1744421059", "m1749721070", "m1747821149", "m1748021129"]
# extra explicit tracks: (x, y, direction deg, max length, material, width)
TRACKS = [(-2560., 1104., 268., 12., "soil", 1.8),        # kindergarten -> paved path
          (-2447., 1052., 190., 10., "gravel", 1.8)]      # playground -> paved path
# soil flowerbeds along the kindergarten south facade: (x, y, radius)
BEDS = [(-2580., 1101., 1.8), (-2568., 1100., 1.6), (-2556., 1100., 1.8), (-2545., 1101., 1.5), (-2538., 1103., 1.4)]
# playground: centre, radii, rotation deg
PLAY = (-2447., 1044., 7., 5., -20.)
# clothes lines: (x, y, length, direction deg)
LINES = [(-2490., 1066., 7., 5.), (-2519., 1120., 6., 20.)]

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

def _clear(preps, inner, hs, posts, x, y, margin, want, bmargin=1.0):
    if not inner.contains(Point(x, y)): return False
    if _surf(preps, x, y) not in want: return False
    if R.in_lane(x, y, margin): return False
    p = Point(x, y)
    if any(g.distance(p) < bmargin for g in hs): return False
    return all(math.dist((x, y), t) > 1.3 for t in posts)

def _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, dz, tint):
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts, d = [(x, y)], 0.
    while d < maxl:
        x, y = x + dx * .9, y + dy * .9
        if not inner.contains(Point(x, y)): break
        if _surf(preps, x, y) not in WALK: break
        if R.in_lane(x, y, .2): break
        if any(g.distance(Point(x, y)) < 1.1 for g in hs): break
        pts.append((x, y)); d += .9
    if len(pts) < 3: return
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .025, 3., "#dad4c8")
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)

def _door_track(m, preps, inner, hs, bid, i, mat, width, maxl):
    """Worn track from the longest free wall of `bid`, trying the next walls too."""
    b = D.by_id.get(bid)
    if not b: return
    cands = sorted((e for e in b.edges if e["len"] > 5 and e["party"] < .5), key=lambda e: -e["len"])[:3]
    r = rng(bid, "track")
    for e in cands:
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        n = e["normal"]
        sx, sy = (p[0] + q[0]) / 2 + n[0] * 1.2, (p[1] + q[1]) / 2 + n[1] * 1.2
        if not inner.contains(Point(sx, sy)): continue
        if _surf(preps, sx, sy) not in WALK: continue
        _walk(m, preps, inner, hs, sx, sy, math.degrees(math.atan2(n[1], n[0])),
              maxl * r.uniform(.8, 1.1), mat, width, .06 if mat == "soil" else .05,
              SOIL_TINT if mat == "soil" else GRAVEL_TINT)
        return

def _bed(m, x, y, rad, r):
    n, a0, pts = 11, r.uniform(0, 2 * math.pi), []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad_i = rad * (1 + .3 * (r.random() * 2 - 1))
        pts.append((x + rad_i * math.cos(a), y + rad_i * math.sin(a) * .8))
    m.drape("soil", shapely.Polygon(pts), .05, 2., SOIL_TINT)

def _line(m, preps, inner, hs, posts, x, y, ln, ang, r):
    """Two posts, one sagging wire, a few cloths."""
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - dx * ln / 2, y - dy * ln / 2
    bx, by = x + dx * ln / 2, y + dy * ln / 2
    if not all(inner.contains(Point(px, py)) and _surf(preps, px, py) in WALK
               and not R.in_lane(px, py, .3) and all(g.distance(Point(px, py)) > 2.2 for g in hs)
               and all(math.dist((px, py), t) > 1.2 for t in posts)
               for px, py in ((ax, ay), (bx, by), (x, y))):
        return
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + 2.15)], .035, 5, "#4a4d50")
    H, sag = 2.05, .16
    def wz(t): return za + (zb - za) * t + H - sag * 4 * t * (1 - t)
    m.tube("metal_dark", [(ax + (bx - ax) * t / 6, ay + (by - ay) * t / 6, wz(t / 6)) for t in range(7)], .012, 4, "#55585c")
    for _ in range(r.randrange(2, 4)):
        t = r.uniform(.2, .8)
        px, py, z = ax + (bx - ax) * t, ay + (by - ay) * t, wz(t) - .03
        w, h = r.uniform(.7, 1.1), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (px - dx * w / 2, py - dy * w / 2, z); bq = (px + dx * w / 2, py + dy * w / 2, z)
        c = (bq[0], bq[1], z - h); d2 = (a[0], a[1], z - h)
        m.quad("fabric", a, bq, c, d2, color=col)

def build(cell, m, lod):
    if lod: return
    preps, inner, hs, posts = _ctx(cell)
    for i, bid in enumerate(DOORS):
        garage = bid.startswith("m")
        _door_track(m, preps, inner, hs, bid, i, "gravel" if garage else "soil",
                    2.6 if garage else 1.7, 7. if garage else 14.)
    for i, (x, y, ang, maxl, mat, width) in enumerate(TRACKS):
        _walk(m, preps, inner, hs, x, y, ang, maxl, mat, width, .05, GRAVEL_TINT if mat == "gravel" else SOIL_TINT)
    for i, (x, y, rad) in enumerate(BEDS):
        if _clear(preps, inner, hs, posts, x, y, .3, WALK):
            _bed(m, x, y, rad, rng(cell, i, "bed"))
    # sand playground pad
    cx, cy, rx, ry, ang = PLAY
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
             cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
            for t in (2 * math.pi * i / 16 for i in range(16))]
    g = shapely.Polygon(ring)
    m.drape("gravel", g.buffer(.8), .03, 2., GRAVEL_TINT)
    m.drape("sand", g, .05, 2., "#e8ddc4")
    for i, (x, y, ln, la) in enumerate(LINES):
        _line(m, preps, inner, hs, posts, x, y, ln, la, rng(cell, i, "line"))

def place(cell):
    preps, inner, hs, posts = _ctx(cell)
    def put(name, x, y, want, margin=.4, dz=None, rot=None, scale=1.0):
        if not _clear(preps, inner, hs, posts, x, y, margin, want): return
        z = ground(x, y) + (dz if dz is not None else DZ.get(_surf(preps, x, y), .06))
        if rot is None: rot = rng(name, x, y, "rot").uniform(0, 360)
        yield name, x, y, z, rot, scale
    # playground equipment on the sand pad
    cx, cy = PLAY[0], PLAY[1]
    for name, x, y, rot in (("furniture/swing", cx - 2., cy - 2., 160.), ("furniture/slide", cx + 4., cy + 3., -30.),
                            ("furniture/seesaw", cx - 5., cy + 4., 25.), ("furniture/spring_rider", cx + 3., cy - 3.5, 90.)):
        if inner.contains(Point(x, y)) and not R.in_lane(x, y, .3) and all(g.distance(Point(x, y)) > 1. for g in hs):
            yield name, x, y, ground(x, y) + .05, rot, 1.
    # benches: playground, block doors
    yield from put("furniture/bench", -2448., 1035., ("grass", "yard", "path_paved", "pavement"))
    yield from put("furniture/bench_iron", -2545., 1054., ("pavement", "path_paved"), dz=.13, rot=180.)
    yield from put("furniture/bench", -2560., 1160., WALK)
    yield from put("furniture/bench_iron", -2465., 1122., WALK)
    # bins
    yield from put("furniture/bin_steel", -2452., 1038., ("grass", "yard"))
    yield from put("furniture/bin_steel", -2540., 1053., ("pavement", "path_paved"), dz=.13)
    yield from put("furniture/bin_steel", -2530., 1160., WALK)
    yield from put("furniture/bin_steel", -2470., 1136., WALK)
    # shrubs: 509 south facade, kindergarten facade, playground edge
    for x in (-2570., -2558., -2546., -2534., -2522.):
        yield from put("trees/shrub", x, 1052., WALK, .5)
    for i, x in enumerate((-2575., -2562., -2550., -2542.)):
        yield from put("trees/shrub_b" if i % 2 else "trees/shrub", x, 1101.5, WALK, .5)
    for x, y in ((-2455., 1050.), (-2438., 1040.)):
        yield from put("trees/shrub", x, y, WALK, .5)